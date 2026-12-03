"""Демо-команды для показа владельцу с одного аккаунта. Работают только при DEMO_MODE=1."""
from __future__ import annotations

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from .. import keyboards as kb
from .. import texts
from ..config import Config
from ..db import Repo
from ..services import send_order_status

router = Router(name="demo")

HELP = (
    "<b>Демо-команды</b>\n"
    "/demo_admin - режим мастера вкл/выкл: заявки придут вам же\n"
    "/demo_ready - ваш заказ «Готово, можно забирать»\n"
    "/demo_issued - заказ выдан: просьба об отзыве\n"
    "/demo_reset - удалить свои заявки и заказы\n"
    "/new, /orders - мастер (после /demo_admin)"
)


async def _guard(message: Message, repo: Repo, cfg: Config) -> bool:
    if not cfg.demo_mode:
        await message.answer("Демо-команды выключены (DEMO_MODE=0).")
        return False
    repo.ensure_user(message.from_user.id, message.from_user.username)
    return True


@router.message(Command("demo"))
async def demo_help(message: Message, cfg: Config, repo: Repo) -> None:
    if await _guard(message, repo, cfg):
        await message.answer(HELP)


@router.message(Command("demo_admin"))
async def demo_admin(message: Message, cfg: Config, repo: Repo) -> None:
    if not await _guard(message, repo, cfg):
        return
    uid = message.from_user.id
    new = 0 if repo.get_user(uid)["demo_admin"] else 1
    repo.update_user(uid, demo_admin=new)
    if new:
        await message.answer("🛠 Режим мастера включён. Заявки с фото придут сюда же.", reply_markup=kb.admin_menu())
    else:
        await message.answer("Режим мастера выключен, вы снова клиент.", reply_markup=kb.main_menu())


def _demo_order(repo: Repo, cfg: Config, uid: int):
    """Последний активный заказ клиента; если нет - создаём из последней заявки (или условный)."""
    orders = repo.orders_of(uid)
    if orders:
        return orders[0]
    r = repo.last_request_of(uid)
    p = cfg.prices
    if r:
        title = f"{p.problem_title(r.problem)}, {p.type_title(r.shoe_type).lower()}"
        price = r.price if r.price is not None else r.est_max
        return repo.add_order(title, price, "сегодня", user_id=uid, request_id=r.id,
                              client_name=r.client_name, client_phone=r.client_phone)
    est = p.estimate("shoes", "heel")
    return repo.add_order("Ремонт каблука, туфли (демо)", est.min if est else None, "сегодня", user_id=uid)


@router.message(Command("demo_ready"))
async def demo_ready(message: Message, bot: Bot, cfg: Config, repo: Repo) -> None:
    if not await _guard(message, repo, cfg):
        return
    o = _demo_order(repo, cfg, message.from_user.id)
    o = repo.set_order_status(o.id, "ready")
    await send_order_status(bot, cfg, o)


@router.message(Command("demo_issued"))
async def demo_issued(message: Message, bot: Bot, cfg: Config, repo: Repo) -> None:
    if not await _guard(message, repo, cfg):
        return
    o = _demo_order(repo, cfg, message.from_user.id)
    o = repo.set_order_status(o.id, "issued")
    await send_order_status(bot, cfg, o)


@router.message(Command("demo_reset"))
async def demo_reset(message: Message, state: FSMContext, cfg: Config, repo: Repo) -> None:
    if not await _guard(message, repo, cfg):
        return
    await state.clear()
    repo.reset_user(message.from_user.id)
    await message.answer("Сброшено: ваши заявки и заказы удалены, режим мастера выключен.\n" + texts.welcome(cfg),
                         reply_markup=kb.main_menu())
