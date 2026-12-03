"""Мастер (ADMIN_IDS или /demo_admin в демо-режиме): ответы на заявки, заказы и их статусы."""
from __future__ import annotations

import re
from contextlib import suppress

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import BaseFilter, Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject

from .. import keyboards as kb
from .. import texts
from ..config import Config
from ..db import Repo
from ..services import notify_client, send_order_status
from ..states import MasterPrice, NewOrder

router = Router(name="master")


class IsMaster(BaseFilter):
    async def __call__(self, event: TelegramObject, repo: Repo) -> bool:
        user = getattr(event, "from_user", None)
        return bool(user and repo.is_admin(user.id))


router.message.filter(IsMaster())
router.callback_query.filter(IsMaster())


def parse_price(text: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d{1,2})?", text or "")
    if not m:
        return None
    v = float(m.group().replace(",", "."))
    return v if 0 < v < 100000 else None


async def _refresh_card(cq: CallbackQuery, cfg: Config, repo: Repo, rid: int) -> None:
    r = repo.get_request(rid)
    with suppress(TelegramBadRequest):
        await cq.message.edit_text(texts.master_card(cfg, r), reply_markup=None)


# ---------- заявки ----------
@router.message(Command("admin"))
async def admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("🛠 <b>Мастер</b>\nЗаявки с фото приходят сюда автоматически.", reply_markup=kb.admin_menu())


@router.callback_query(F.data.startswith("r:price:"))
async def req_price(cq: CallbackQuery, state: FSMContext, repo: Repo) -> None:
    r = repo.get_request(int(cq.data.rsplit(":", 1)[1]))
    if not r:
        await cq.answer("Заявка не найдена", show_alert=True)
        return
    await state.set_state(MasterPrice.amount)
    await state.update_data(rid=r.id, card_chat=cq.message.chat.id, card_id=cq.message.message_id)
    await cq.message.answer(texts.ask_exact_price(r))
    await cq.answer()


@router.message(StateFilter(MasterPrice.amount), F.text)
async def req_price_value(message: Message, state: FSMContext, bot: Bot, cfg: Config, repo: Repo) -> None:
    value = parse_price(message.text)
    if value is None:
        await message.answer("Нужна цена числом, например <code>35</code>.")
        return
    data = await state.get_data()
    await state.clear()
    r = repo.set_request_status(data["rid"], "priced", price=value)
    ok = await notify_client(bot, r.user_id, texts.client_exact_price(cfg, r), kb.after_request())
    with suppress(TelegramBadRequest):
        await bot.edit_message_text(texts.master_card(cfg, r), chat_id=data["card_chat"], message_id=data["card_id"])
    await message.answer(("✅ Клиенту отправлено" if ok else "⚠️ Клиенту не доставлено") + f": {texts.money(value)} BYN.\n"
                         "Когда принесёт обувь - /new.", reply_markup=kb.admin_menu())


@router.callback_query(F.data.startswith("r:live:") | F.data.startswith("r:ok:"))
async def req_live_ok(cq: CallbackQuery, bot: Bot, cfg: Config, repo: Repo) -> None:
    _, action, rid = cq.data.split(":")
    status = "live" if action == "live" else "accepted"
    r = repo.set_request_status(int(rid), status)
    text = texts.client_live(cfg, r) if status == "live" else texts.client_accepted(cfg, r)
    ok = await notify_client(bot, r.user_id, text, kb.after_request())
    await _refresh_card(cq, cfg, repo, r.id)
    await cq.answer("Клиенту отправлено" if ok else "Клиенту не доставлено")


# ---------- заказы ----------
@router.message(Command("new"))
@router.callback_query(F.data == "n:start")
async def new_order(event: Message | CallbackQuery, state: FSMContext, cfg: Config, repo: Repo) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    await state.clear()
    reqs = repo.recent_requests()
    await msg.answer("➕ <b>Новый заказ</b>\nЧья обувь? Выберите заявку или без заявки.",
                     reply_markup=kb.new_order_pick(cfg.prices, reqs))
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.callback_query(F.data.startswith("n:r:"))
async def new_order_req(cq: CallbackQuery, state: FSMContext, cfg: Config, repo: Repo) -> None:
    rid = int(cq.data.rsplit(":", 1)[1])
    r = repo.get_request(rid) if rid else None
    suggest = None
    if r:
        p = cfg.prices
        suggest = f"{p.problem_title(r.problem)}, {p.type_title(r.shoe_type).lower()}"
        price = r.price if r.price is not None else r.est_max
        await state.update_data(rid=r.id, uid=r.user_id, name=r.client_name, phone=r.client_phone,
                                suggest=suggest, suggest_price=price)
    else:
        await state.update_data(rid=None, uid=None, name="", phone="", suggest=None, suggest_price=None)
    await state.set_state(NewOrder.title)
    await cq.message.answer("Что делаем? Напишите коротко" + (" или нажмите кнопку." if suggest else "."),
                            reply_markup=kb.new_order_title(suggest))
    await cq.answer()


async def _ask_price(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.set_state(NewOrder.price)
    await msg.answer("Цена, BYN? Числом.", reply_markup=kb.new_order_price(data.get("suggest_price")))


@router.callback_query(StateFilter(NewOrder.title), F.data == "n:t")
async def new_order_title_btn(cq: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.update_data(title=data.get("suggest") or "Ремонт")
    await _ask_price(cq.message, state)
    await cq.answer()


@router.message(StateFilter(NewOrder.title), F.text)
async def new_order_title_text(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text[:80])
    await _ask_price(message, state)


async def _ask_ready(msg: Message, state: FSMContext, cfg: Config) -> None:
    await state.set_state(NewOrder.ready)
    await msg.answer("Когда будет готово?", reply_markup=kb.new_order_ready(cfg))


@router.callback_query(StateFilter(NewOrder.price), F.data == "n:p")
async def new_order_price_btn(cq: CallbackQuery, state: FSMContext, cfg: Config) -> None:
    data = await state.get_data()
    await state.update_data(price=data.get("suggest_price"))
    await _ask_ready(cq.message, state, cfg)
    await cq.answer()


@router.message(StateFilter(NewOrder.price), F.text)
async def new_order_price_text(message: Message, state: FSMContext, cfg: Config) -> None:
    value = parse_price(message.text)
    if value is None:
        await message.answer("Нужна цена числом, например <code>35</code>.")
        return
    await state.update_data(price=value)
    await _ask_ready(message, state, cfg)


@router.callback_query(StateFilter(NewOrder.ready), F.data.startswith("n:d:"))
async def new_order_ready(cq: CallbackQuery, state: FSMContext, bot: Bot, cfg: Config, repo: Repo) -> None:
    i = int(cq.data.rsplit(":", 1)[1])
    ready = cfg.ready_options[i] if 0 <= i < len(cfg.ready_options) else cfg.ready_options[0]
    data = await state.get_data()
    await state.clear()
    o = repo.add_order(data["title"], data.get("price"), ready.lower(), user_id=data.get("uid"),
                       request_id=data.get("rid"), client_name=data.get("name", ""), client_phone=data.get("phone", ""))
    await cq.message.answer(texts.order_card(cfg, o), reply_markup=kb.order_actions(o))
    if o.user_id:
        await send_order_status(bot, cfg, o)
    else:
        me = await bot.get_me()
        await cq.message.answer(texts.order_bind_link(o, me.username))
    await cq.answer()


@router.message(Command("orders"))
@router.callback_query(F.data == "o:list")
async def orders(event: Message | CallbackQuery, repo: Repo) -> None:
    msg = event.message if isinstance(event, CallbackQuery) else event
    active = repo.active_orders()
    await msg.answer(f"🧾 <b>Заказы в работе: {len(active)}</b>" if active else "Активных заказов нет.",
                     reply_markup=kb.orders_list(active))
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.callback_query(F.data.startswith("o:show:"))
async def order_show(cq: CallbackQuery, cfg: Config, repo: Repo) -> None:
    o = repo.get_order(int(cq.data.rsplit(":", 1)[1]))
    if not o:
        await cq.answer("Не найден", show_alert=True)
        return
    await cq.message.answer(texts.order_card(cfg, o), reply_markup=kb.order_actions(o))
    await cq.answer()


@router.callback_query(F.data.regexp(r"^o:(work|ready|issued):\d+$"))
async def order_status(cq: CallbackQuery, bot: Bot, cfg: Config, repo: Repo) -> None:
    _, status, oid = cq.data.split(":")
    o = repo.set_order_status(int(oid), status)
    ok = await send_order_status(bot, cfg, o)
    with suppress(TelegramBadRequest):
        await cq.message.edit_text(texts.order_card(cfg, o), reply_markup=kb.order_actions(o))
    await cq.answer("Клиент уведомлён" if ok else "Клиента нет в боте")
