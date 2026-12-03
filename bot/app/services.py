"""Отправка уведомлений: заявка мастерам, ответ клиенту, статусы заказа, просьба об отзыве."""
from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InputMediaPhoto

from . import keyboards as kb
from . import texts
from .config import Config
from .db import Order, Repo, Request

log = logging.getLogger(__name__)


async def send_request_to_masters(bot: Bot, cfg: Config, repo: Repo, r: Request) -> int:
    """Фото альбомом + карточка с кнопками каждому мастеру. Возвращает число доставленных карточек."""
    sent = 0
    for mid in repo.admin_recipients():
        try:
            if len(r.photos) > 1:
                media = [InputMediaPhoto(media=f) for f in r.photos]
                media[0].caption = f"Заявка №{r.id}"
                await bot.send_media_group(mid, media)
            elif r.photos:
                await bot.send_photo(mid, r.photos[0], caption=f"Заявка №{r.id}")
            await bot.send_message(mid, texts.master_card(cfg, r), reply_markup=kb.request_actions(r))
            sent += 1
        except TelegramAPIError as e:  # мастер заблокировал бота и т.п.
            log.warning("request %s -> master %s failed: %s", r.id, mid, e)
    if not sent:
        log.warning("request %s: no master received it (ADMIN_IDS empty?)", r.id)
    return sent


async def notify_client(bot: Bot, uid: int | None, text: str, markup=None) -> bool:
    if not uid:
        return False
    try:
        await bot.send_message(uid, text, reply_markup=markup)
        return True
    except TelegramAPIError as e:
        log.warning("client %s notify failed: %s", uid, e)
        return False


async def send_order_status(bot: Bot, cfg: Config, o: Order) -> bool:
    """Клиенту: статус заказа. На «выдан» - просьба об отзыве с кнопками Яндекс/Google."""
    if o.status == "issued":
        return await notify_client(bot, o.user_id, texts.review_request(cfg, o), kb.review(cfg))
    markup = kb.ready_kb(cfg) if o.status == "ready" else None
    return await notify_client(bot, o.user_id, texts.client_order_status(cfg, o), markup)
