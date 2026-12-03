"""Оценка ремонта по фото: тип обуви → проблема → 1-3 фото → комментарий → контакт → заявка мастеру."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from .. import keyboards as kb
from .. import texts
from ..config import Config
from ..db import Repo
from ..photos import PhotoBuffer
from ..services import send_request_to_masters
from ..states import Estimate

router = Router(name="estimate")
BUFFER = PhotoBuffer()
DEBOUNCE_SEC = 1.2


@router.message(Command("estimate"))
@router.callback_query(F.data == "m:est")
async def est_start(event: Message | CallbackQuery, state: FSMContext, cfg: Config) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    BUFFER.clear(event.from_user.id)
    await state.clear()
    await state.set_state(Estimate.type)
    await msg.answer(texts.ask_type(), reply_markup=kb.shoe_types(cfg.prices))
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.callback_query(F.data.startswith("e:t:"))
async def est_type(cq: CallbackQuery, state: FSMContext, cfg: Config) -> None:
    type_id = cq.data.split(":", 2)[2]
    if type_id not in cfg.prices.shoe_types:
        await cq.answer("Неизвестный тип", show_alert=True)
        return
    await state.update_data(type=type_id)
    await state.set_state(Estimate.problem)
    await cq.message.answer(texts.ask_problem(cfg.prices, type_id), reply_markup=kb.problems(cfg.prices))
    await cq.answer()


@router.callback_query(F.data.startswith("e:p:"))
async def est_problem(cq: CallbackQuery, state: FSMContext, cfg: Config) -> None:
    data = await state.get_data()
    problem = cq.data.split(":", 2)[2]
    if "type" not in data or problem not in cfg.prices.problems:
        await cq.answer("Начните заново", show_alert=True)
        return
    BUFFER.max = cfg.max_photos
    BUFFER.clear(cq.from_user.id)
    await state.update_data(problem=problem)
    await state.set_state(Estimate.photos)
    await cq.message.answer(texts.ask_photos(cfg.prices, data["type"], problem, cfg.max_photos),
                            reply_markup=kb.photos_step(False))
    await cq.answer()


@router.message(StateFilter(Estimate.photos), F.photo)
async def est_photo(message: Message, state: FSMContext, cfg: Config) -> None:
    uid = message.from_user.id
    BUFFER.add(uid, message.photo[-1].file_id)

    async def ack() -> None:
        n = len(BUFFER.get(uid))
        if BUFFER.full(uid):
            await _to_comment(message, state)
        else:
            await message.answer(texts.photos_got(n, cfg.max_photos), reply_markup=kb.photos_step(True))

    BUFFER.debounce(uid, DEBOUNCE_SEC, ack)


@router.message(StateFilter(Estimate.photos))
async def est_photo_wrong(message: Message) -> None:
    await message.answer("Нужно фото 📷 (не файлом). Или «Нет фото под рукой».", reply_markup=kb.photos_step(False))


@router.callback_query(StateFilter(Estimate.photos), F.data == "e:next")
async def est_next(cq: CallbackQuery, state: FSMContext) -> None:
    await _to_comment(cq.message, state, uid=cq.from_user.id)
    await cq.answer()


async def _to_comment(msg: Message, state: FSMContext, uid: int | None = None) -> None:
    uid = uid or msg.from_user.id
    await state.update_data(photos=BUFFER.clear(uid))
    await state.set_state(Estimate.comment)
    await msg.answer(texts.ask_comment(), reply_markup=kb.skip_comment())


@router.callback_query(StateFilter(Estimate.comment), F.data == "e:skip")
async def est_skip(cq: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(comment="")
    await _to_contact(cq.message, state)
    await cq.answer()


@router.message(StateFilter(Estimate.comment), F.text)
async def est_comment(message: Message, state: FSMContext) -> None:
    await state.update_data(comment=message.text[:300])
    await _to_contact(message, state)


async def _to_contact(msg: Message, state: FSMContext) -> None:
    await state.set_state(Estimate.contact)
    await msg.answer(texts.ask_contact(), reply_markup=kb.contact_kb())


@router.message(StateFilter(Estimate.contact), F.contact)
async def est_contact(message: Message, state: FSMContext, bot: Bot, cfg: Config, repo: Repo) -> None:
    c = message.contact
    name = " ".join(x for x in (c.first_name, c.last_name) if x)
    await _submit(message, state, bot, cfg, repo, name=name, phone=c.phone_number)


@router.message(StateFilter(Estimate.contact), F.text)
async def est_no_contact(message: Message, state: FSMContext, bot: Bot, cfg: Config, repo: Repo) -> None:
    await _submit(message, state, bot, cfg, repo, name=message.from_user.full_name, phone="")


async def _submit(message: Message, state: FSMContext, bot: Bot, cfg: Config, repo: Repo, name: str, phone: str) -> None:
    data = await state.get_data()
    await state.clear()
    if "type" not in data or "problem" not in data:
        await message.answer("Что-то пошло не так, начнём заново.", reply_markup=ReplyKeyboardRemove())
        await message.answer(texts.ask_type(), reply_markup=kb.shoe_types(cfg.prices))
        return
    uid = message.from_user.id
    repo.ensure_user(uid, message.from_user.username)
    repo.update_user(uid, name=name, phone=phone or None)
    r = repo.add_request(uid, data["type"], data["problem"], data.get("photos", []), data.get("comment", ""),
                         client_name=name, client_phone=phone, username=message.from_user.username or "")
    await message.answer("Принято 👍", reply_markup=ReplyKeyboardRemove())
    await message.answer(texts.request_sent(cfg.prices, r), reply_markup=kb.after_request())
    await send_request_to_masters(bot, cfg, repo, r)
