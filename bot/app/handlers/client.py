"""Клиент: /start, меню, прайс, статус заказа, как нас найти."""
from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import keyboards as kb
from .. import texts
from ..config import Config
from ..db import Repo
from ..states import StatusLookup

router = Router(name="client")


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, state: FSMContext, cfg: Config, repo: Repo) -> None:
    await state.clear()
    uid = message.from_user.id
    repo.ensure_user(uid, message.from_user.username)
    arg = (command.args or "").strip()
    if arg.startswith("o_"):
        o = repo.order_by_token(arg[2:])
        if o and (o.user_id in (None, uid)):
            o = repo.bind_order(o.id, uid)
            await message.answer(texts.client_order_status(cfg, o) + "\n\n🔔 Статусы придут сюда.",
                                 reply_markup=kb.back_to_menu())
            return
    await message.answer(texts.welcome(cfg), reply_markup=kb.main_menu())


@router.callback_query(F.data == "m:home")
async def home(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cq.message.answer(texts.menu_short(), reply_markup=kb.main_menu())
    await cq.answer()


@router.message(Command("price"))
@router.callback_query(F.data == "m:price")
async def price(event: Message | CallbackQuery, cfg: Config) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    await msg.answer(texts.price_list(cfg), reply_markup=kb.ik([[kb.B(text="📷 Оценить по фото", callback_data="m:est")], [kb.HOME]]))
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.message(Command("address"))
@router.callback_query(F.data == "m:find")
async def find(event: Message | CallbackQuery, cfg: Config) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    await msg.answer(texts.contacts(cfg), reply_markup=kb.find_us(cfg))
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.message(Command("status"))
@router.callback_query(F.data == "m:status")
async def status(event: Message | CallbackQuery, state: FSMContext, cfg: Config, repo: Repo) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    orders = repo.orders_of(event.from_user.id)
    await msg.answer(texts.my_orders(cfg, orders), reply_markup=kb.back_to_menu())
    if not orders:
        await state.set_state(StatusLookup.number)
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.message(StateFilter(StatusLookup.number), F.text)
async def status_by_number(message: Message, state: FSMContext, cfg: Config, repo: Repo) -> None:
    m = re.search(r"\d+", message.text)
    o = repo.get_order(int(m.group())) if m else None
    if not o:
        await message.answer("Заказ с таким номером не найден. Проверьте квитанцию.", reply_markup=kb.back_to_menu())
        return
    await state.clear()
    # без привязки показываем только статус, без имени и телефона
    await message.answer(texts.order_status_line(cfg, o), reply_markup=kb.back_to_menu())


@router.message(F.text)
async def fallback(message: Message) -> None:
    await message.answer("Я понимаю кнопки 🙂", reply_markup=kb.main_menu())
