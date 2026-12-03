"""Все тексты бота. Коротко: не больше 3-4 строк на сообщение, HTML-разметка."""
from __future__ import annotations

from html import escape

from .config import Config
from .db import Order, Request
from .prices import Estimate, Prices, money, price_range

STATUS_ORDER = {
    "accepted": "🧾 Принят",
    "work": "🔧 В работе",
    "ready": "✅ Готово, можно забирать",
    "issued": "📦 Выдан",
}
STATUS_REQUEST = {
    "new": "🆕 ждёт ответа",
    "priced": "💬 цена отправлена",
    "live": "👀 нужно посмотреть вживую",
    "accepted": "✅ принято",
}


def welcome(cfg: Config) -> str:
    s = cfg.shop
    return (f"<b>{escape(s['name'])}</b> · {escape(s['tagline'])}\n"
            "Пришлите фото обуви - назовём цену и срок.\n"
            f"📍 {escape(s['address'])}")


def menu_short() -> str:
    return "Чем помочь?"


def ask_type() -> str:
    return "<b>Что ремонтируем?</b>"


def ask_problem(p: Prices, type_id: str) -> str:
    return f"{escape(p.type_label(type_id))}\n<b>Что случилось?</b>"


def estimate_lines(p: Prices, est: Estimate | None) -> str:
    """«Примерно от X до Y BYN, срок N» + до 3 позиций прайса."""
    if est is None:
        return "Цену назовёт мастер по фото, обычно в течение часа."
    head = f"Примерно <b>от {money(est.min)} до {money(est.max)} {p.currency}</b>"
    if len(est.items) == 1:
        return f"{head}, срок {escape(est.term)}."
    rows = [f"· {escape(i.name)}: {price_range(i)}, {escape(i.term)}" for i in est.items[:3]]
    return head + "\n" + "\n".join(rows)


def ask_photos(p: Prices, type_id: str, problem_id: str, max_photos: int) -> str:
    est = p.estimate(type_id, problem_id)
    return (f"{escape(p.type_title(type_id))} · {escape(p.problem_title(problem_id))}\n"
            f"{estimate_lines(p, est)}\n\n"
            f"📷 Пришлите 1-{max_photos} фото поломки: мастер назовёт точную цену.")


def photos_got(n: int, max_photos: int) -> str:
    return f"📷 Фото: {n} из {max_photos}. Можно ещё или нажмите «Дальше»."


def ask_comment() -> str:
    return "Что-нибудь добавить? Например: «к пятнице» или «каблук шатается».\nИли «Пропустить»."


def ask_contact() -> str:
    return "<b>Куда прислать ответ мастера?</b>\nСюда, в Telegram. Телефон - по желанию."


def request_sent(p: Prices, r: Request) -> str:
    est = p.estimate(r.shoe_type, r.problem)
    return (f"✅ <b>Заявка №{r.id} у мастера</b>\n"
            f"{estimate_lines(p, est)}\n"
            "Точную цену пришлём сюда.")


def master_card(cfg: Config, r: Request) -> str:
    p = cfg.prices
    est = "-" if r.est_min is None else f"{money(r.est_min)}-{money(r.est_max)} {p.currency}"
    who = escape(r.client_name or "клиент")
    if r.client_phone:
        who += f", {escape(r.client_phone)}"
    if r.username:
        who += f", @{escape(r.username)}"
    lines = [
        f"🆕 <b>Заявка №{r.id}</b> · оценка по фото",
        f"{escape(p.type_label(r.shoe_type))} · {escape(p.problem_title(r.problem))}",
        f"Бот назвал: {est}",
    ]
    if r.comment:
        lines.append(f"💬 {escape(r.comment)}")
    if not r.photos:
        lines.append("📷 без фото")
    lines.append(f"👤 {who}")
    if r.status != "new":
        extra = f": {money(r.price)} {p.currency}" if r.status == "priced" and r.price is not None else ""
        lines.append(f"<b>{STATUS_REQUEST[r.status]}{extra}</b>")
    return "\n".join(lines)


def ask_exact_price(r: Request) -> str:
    return f"Заявка №{r.id}. Напишите точную цену числом, например <code>35</code>."


def client_exact_price(cfg: Config, r: Request) -> str:
    p = cfg.prices
    est = p.estimate(r.shoe_type, r.problem)
    term = f", срок {escape(est.term_for(r.price))}" if est else ""
    return (f"💬 <b>Мастер посмотрел фото</b> (заявка №{r.id})\n"
            f"Точная цена: <b>{money(r.price)} {p.currency}</b>{term}.\n"
            f"Приносите: {escape(cfg.shop['address'])}.")


def client_live(cfg: Config, r: Request) -> str:
    return (f"👀 <b>Мастеру нужно посмотреть вживую</b> (заявка №{r.id})\n"
            "По фото не видно всего. Оценка на месте бесплатно.\n"
            f"📍 {escape(cfg.shop['address'])}")


def client_accepted(cfg: Config, r: Request) -> str:
    p = cfg.prices
    rng = "" if r.est_min is None else f" Цена как в оценке: {money(r.est_min)}-{money(r.est_max)} {p.currency}."
    return (f"✅ <b>Мастер принял заявку №{r.id}</b>.{rng}\n"
            f"Ждём вас: {escape(cfg.shop['address'])}.")


def order_card(cfg: Config, o: Order) -> str:
    price = f"{money(o.price)} {cfg.prices.currency}" if o.price is not None else "по факту"
    who = escape(o.client_name or "клиент") + (f", {escape(o.client_phone)}" if o.client_phone else "")
    bot = "" if o.user_id else "\n⚠️ Клиент ещё не в боте"
    return (f"🧾 <b>Заказ №{o.id}</b> · {STATUS_ORDER[o.status]}\n"
            f"{escape(o.title)} · {price}\n"
            f"Готовность: {escape(o.ready_by)} · 👤 {who}{bot}")


def client_order_status(cfg: Config, o: Order) -> str:
    """Уведомление клиенту при смене статуса."""
    s = cfg.shop
    if o.status == "accepted":
        price = f" · {money(o.price)} {cfg.prices.currency}" if o.price is not None else ""
        return (f"🧾 <b>Заказ №{o.id} принят</b>\n{escape(o.title)}{price}\n"
                f"Готовность: {escape(o.ready_by)}. Напишем, когда будет готово.")
    if o.status == "work":
        return f"🔧 <b>Заказ №{o.id} в работе</b>\nГотовность: {escape(o.ready_by)}."
    if o.status == "ready":
        return (f"✅ <b>Заказ №{o.id} готов, можно забирать</b>\n"
                f"📍 {escape(s['address'])}\n🕘 {escape(s['hours'])}")
    return f"📦 Заказ №{o.id} выдан. Спасибо!"


def order_status_line(cfg: Config, o: Order) -> str:
    return f"№{o.id} · {escape(o.title)} · <b>{STATUS_ORDER[o.status]}</b>"


def my_orders(cfg: Config, orders: list[Order]) -> str:
    if not orders:
        return "Активных заказов нет.\nВведите номер с квитанции - покажу статус."
    return "<b>Ваши заказы</b>\n" + "\n".join(order_status_line(cfg, o) for o in orders)


def review_request(cfg: Config, o: Order) -> str:
    return (f"Спасибо, что выбрали {escape(cfg.shop['name'])}!\n"
            "Если всё понравилось, оставьте пару слов на картах. Это очень помогает.")


def price_list(cfg: Config) -> str:
    p = cfg.prices
    parts = ["<b>Прайс, BYN</b> (примерно)"]
    for cat, items in p.by_category():
        parts.append(f"\n<b>{escape(cat['title'])}</b>")
        parts += [f"· {escape(i.name)}: {price_range(i)}" for i in items]
    parts.append(f"\n<i>{escape(p.note)}</i>")
    return "\n".join(parts)


def contacts(cfg: Config) -> str:
    s = cfg.shop
    return (f"📍 <b>{escape(s['address'])}</b>\n"
            f"🕘 {escape(s['hours'])}\n"
            f"📞 {escape(s['phone'])}")


def order_bind_link(o: Order, bot_username: str) -> str:
    return (f"Клиента нет в боте. Отправьте ему ссылку, по ней придут статусы заказа №{o.id}:\n"
            f"https://t.me/{bot_username}?start=o_{o.token}")
