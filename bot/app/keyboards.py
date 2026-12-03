"""Клавиатуры. Callback-данные - короткие строки с префиксами (лимит Telegram 64 байта).

m:*   главное меню клиента        e:*   оценка по фото
r:*   действия мастера по заявке  o:*   статусы заказа
n:*   создание заказа (/new)
"""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton as B,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from .config import Config
from .db import Order, Request
from .prices import Prices, money


def ik(rows: list[list[B]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


def chunks(items: list, n: int) -> list[list]:
    return [items[i:i + n] for i in range(0, len(items), n)]


HOME = B(text="← В меню", callback_data="m:home")


def main_menu() -> InlineKeyboardMarkup:
    return ik([
        [B(text="📷 Оценить ремонт", callback_data="m:est")],
        [B(text="📋 Прайс", callback_data="m:price"), B(text="🧾 Статус заказа", callback_data="m:status")],
        [B(text="📍 Как нас найти", callback_data="m:find")],
    ])


def back_to_menu() -> InlineKeyboardMarkup:
    return ik([[HOME]])


def shoe_types(p: Prices) -> InlineKeyboardMarkup:
    btns = [B(text=f'{t["emoji"]} {t["title"]}', callback_data=f"e:t:{tid}") for tid, t in p.shoe_types.items()]
    rows = chunks(btns[:4], 2) + [btns[4:]] if len(btns) > 4 else chunks(btns, 2)
    rows.append([HOME])
    return ik(rows)


def problems(p: Prices) -> InlineKeyboardMarkup:
    btns = [B(text=pr["title"], callback_data=f"e:p:{pid}") for pid, pr in p.problems.items()]
    rows = chunks(btns, 2)
    rows.append([B(text="← Назад", callback_data="m:est")])
    return ik(rows)


def photos_step(has_photos: bool) -> InlineKeyboardMarkup:
    if has_photos:
        return ik([[B(text="Дальше →", callback_data="e:next")]])
    return ik([[B(text="Нет фото под рукой", callback_data="e:next")]])


def skip_comment() -> InlineKeyboardMarkup:
    return ik([[B(text="Пропустить", callback_data="e:skip")]])


ANSWER_HERE = "💬 Ответьте здесь, в Telegram"


def contact_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Отправить номер", request_contact=True)], [KeyboardButton(text=ANSWER_HERE)]],
        resize_keyboard=True, one_time_keyboard=True,
    )


def after_request() -> InlineKeyboardMarkup:
    return ik([[B(text="📍 Как нас найти", callback_data="m:find"), HOME]])


def find_us(cfg: Config) -> InlineKeyboardMarkup:
    s = cfg.shop
    return ik([
        [B(text="Яндекс Карты", url=s["maps"]["yandex"]), B(text="Google Карты", url=s["maps"]["google"])],
        [B(text="Instagram", url=s["instagram"])],
        [HOME],
    ])


def review(cfg: Config) -> InlineKeyboardMarkup:
    return ik([
        [B(text="⭐ Отзыв в Яндексе", url=cfg.reviews["yandex"])],
        [B(text="⭐ Отзыв в Google", url=cfg.reviews["google"])],
        [HOME],
    ])


def ready_kb(cfg: Config) -> InlineKeyboardMarkup:
    return ik([[B(text="📍 Как нас найти", callback_data="m:find")], [HOME]])


# ---------- master ----------
def request_actions(r: Request) -> InlineKeyboardMarkup:
    return ik([
        [B(text="💬 Точная цена: ___ BYN", callback_data=f"r:price:{r.id}")],
        [B(text="👀 Нужно посмотреть вживую", callback_data=f"r:live:{r.id}")],
        [B(text="✅ Принято", callback_data=f"r:ok:{r.id}")],
    ])


def order_actions(o: Order) -> InlineKeyboardMarkup:
    nxt = {
        "accepted": [("🔧 В работе", "work"), ("✅ Готово", "ready")],
        "work": [("✅ Готово", "ready")],
        "ready": [("📦 Выдан", "issued")],
        "issued": [],
    }[o.status]
    rows = [[B(text=t, callback_data=f"o:{st}:{o.id}") for t, st in nxt]] if nxt else []
    rows.append([B(text="🧾 Все заказы", callback_data="o:list")])
    return ik(rows)


def admin_menu() -> InlineKeyboardMarkup:
    return ik([
        [B(text="➕ Новый заказ", callback_data="n:start")],
        [B(text="🧾 Заказы в работе", callback_data="o:list")],
    ])


def orders_list(orders: list[Order]) -> InlineKeyboardMarkup:
    rows = [[B(text=f"№{o.id} · {o.title[:28]}", callback_data=f"o:show:{o.id}")] for o in orders[:15]]
    rows.append([B(text="➕ Новый заказ", callback_data="n:start")])
    return ik(rows)


def new_order_pick(p: Prices, reqs: list[Request]) -> InlineKeyboardMarkup:
    rows = [[B(text=f"№{r.id} {r.client_name or 'клиент'} · {p.type_title(r.shoe_type)}, {p.problem_title(r.problem).lower()}"[:60],
               callback_data=f"n:r:{r.id}")] for r in reqs]
    rows.append([B(text="✍️ Без заявки", callback_data="n:r:0")])
    return ik(rows)


def new_order_title(suggest: str | None) -> InlineKeyboardMarkup | None:
    return ik([[B(text=f"Как в заявке: {suggest}"[:60], callback_data="n:t")]]) if suggest else None


def new_order_price(price: float | None) -> InlineKeyboardMarkup | None:
    return ik([[B(text=f"{money(price)} BYN", callback_data="n:p")]]) if price is not None else None


def new_order_ready(cfg: Config) -> InlineKeyboardMarkup:
    return ik(chunks([B(text=t, callback_data=f"n:d:{i}") for i, t in enumerate(cfg.ready_options)], 2))
