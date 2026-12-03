"""Сквозной сценарий через настоящий Dispatcher aiogram с подменённой сессией (без сети):
клиент -> фото -> заявка мастеру -> точная цена -> заказ -> «готово» -> отзыв."""
import asyncio
import itertools
from datetime import datetime

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import (
    AnswerCallbackQuery,
    EditMessageText,
    GetMe,
    SendMediaGroup,
    SendMessage,
    SendPhoto,
)
from aiogram.types import CallbackQuery, Chat, Contact, Message, PhotoSize, Update, User

from app.handlers import client, demo, estimate, master
from app.main import build_dispatcher
from tests.conftest import ADMIN

CLIENT = 555
_ids = itertools.count(1)


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        chat_id = getattr(method, "chat_id", 0) or 0
        msg = Message(message_id=next(_ids), date=datetime.now(), chat=Chat(id=chat_id, type="private"),
                      text=getattr(method, "text", None))
        if isinstance(method, GetMe):
            return User(id=1, is_bot=True, first_name="Bot", username="obuvservice_bot")
        if isinstance(method, SendMediaGroup):
            return [msg for _ in method.media]
        if isinstance(method, (SendMessage, SendPhoto, EditMessageText)):
            return msg
        return True

    async def stream_content(self, *a, **kw):  # pragma: no cover
        yield b""

    async def close(self):
        pass


def user(uid, name="Анна"):
    return User(id=uid, is_bot=False, first_name=name, username=f"u{uid}")


def msg(uid, text=None, **kw):
    return Message(message_id=next(_ids), date=datetime.now(), chat=Chat(id=uid, type="private"),
                   from_user=user(uid), text=text, **kw)


def cb(uid, data):
    return CallbackQuery(id=str(next(_ids)), from_user=user(uid), chat_instance="x", data=data,
                         message=msg(uid, "кнопки"))


@pytest.fixture
def env(cfg, repo, monkeypatch):
    monkeypatch.setattr(estimate, "DEBOUNCE_SEC", 0.01)
    for r in (client.router, demo.router, estimate.router, master.router):
        r._parent_router = None  # модульные роутеры: отвязать от диспетчера прошлого теста
    session = FakeSession()
    bot = Bot("42:TEST", session=session)
    dp = build_dispatcher(cfg, repo)

    async def feed(ev, wait=0.03):
        upd = Update(update_id=next(_ids), **({"message": ev} if isinstance(ev, Message) else {"callback_query": ev}))
        await dp.feed_update(bot, upd)
        await asyncio.sleep(wait)  # дать отработать debounce фото

    return session, feed


def sent(session, chat_id=None):
    return [c for c in session.calls if isinstance(c, (SendMessage, SendMediaGroup, SendPhoto))
            and (chat_id is None or c.chat_id == chat_id)]


def texts_to(session, chat_id):
    return [c.text for c in session.calls if isinstance(c, SendMessage) and c.chat_id == chat_id]


def test_full_flow(env, repo):
    session, feed = env

    async def scenario():
        await feed(msg(CLIENT, "/start"))
        assert "Пришлите фото обуви" in texts_to(session, CLIENT)[-1]

        await feed(cb(CLIENT, "m:est"))
        await feed(cb(CLIENT, "e:t:shoes"))
        await feed(cb(CLIENT, "e:p:heel"))
        assert "от 15 до 80 BYN" in texts_to(session, CLIENT)[-1]

        photo = [PhotoSize(file_id="ph1", file_unique_id="u1", width=10, height=10)]
        await feed(msg(CLIENT, photo=photo))
        assert "Фото: 1 из 3" in texts_to(session, CLIENT)[-1]
        await feed(cb(CLIENT, "e:next"))
        await feed(msg(CLIENT, "каблук отвалился"))
        await feed(msg(CLIENT, contact=Contact(phone_number="+375290000001", first_name="Анна")))
        assert "Заявка №1 у мастера" in texts_to(session, CLIENT)[-1]

        # мастер получил фото и карточку с кнопками
        to_admin = sent(session, ADMIN)
        assert isinstance(to_admin[0], SendPhoto) and to_admin[0].photo == "ph1"
        assert "Заявка №1" in to_admin[1].text and "каблук отвалился" in to_admin[1].text
        assert repo.get_request(1).client_phone == "+375290000001"

        # точная цена
        await feed(cb(ADMIN, "r:price:1"))
        await feed(msg(ADMIN, "35"))
        assert "Точная цена: <b>35 BYN</b>" in texts_to(session, CLIENT)[-1]
        assert repo.get_request(1).status == "priced"

        # приёмка: заказ из заявки
        await feed(cb(ADMIN, "n:start"))
        await feed(cb(ADMIN, "n:r:1"))
        await feed(cb(ADMIN, "n:t"))
        await feed(cb(ADMIN, "n:p"))
        await feed(cb(ADMIN, "n:d:1"))
        o = repo.orders_of(CLIENT)[0]
        assert o.price == 35 and o.ready_by == "завтра" and o.title == "Ремонт каблука, туфли"
        assert "Заказ №1 принят" in texts_to(session, CLIENT)[-1]

        await feed(cb(ADMIN, "o:work:1"))
        assert "в работе" in texts_to(session, CLIENT)[-1]
        await feed(cb(ADMIN, "o:ready:1"))
        assert "можно забирать" in texts_to(session, CLIENT)[-1]
        await feed(cb(ADMIN, "o:issued:1"))
        last = [c for c in session.calls if isinstance(c, SendMessage) and c.chat_id == CLIENT][-1]
        urls = [b.url for row in last.reply_markup.inline_keyboard for b in row if b.url]
        assert any("yandex" in u for u in urls) and any("google" in u for u in urls)

    asyncio.run(scenario())


def test_album_of_three_moves_on_once(env, repo):
    session, feed = env

    async def scenario():
        await feed(cb(CLIENT, "e:t:boots"))
        await feed(cb(CLIENT, "e:p:zipper"))
        before = len(texts_to(session, CLIENT))
        for i in range(3):
            p = [PhotoSize(file_id=f"p{i}", file_unique_id=f"u{i}", width=10, height=10)]
            ev = msg(CLIENT, photo=p, media_group_id="g1")
            await feed(ev, wait=0)  # альбом: апдейты идут подряд
        await asyncio.sleep(0.05)
        new = texts_to(session, CLIENT)[before:]
        assert len(new) == 1 and "добавить" in new[0]      # сразу шаг комментария, без спама

    asyncio.run(scenario())


def test_non_admin_cannot_price(env, repo):
    session, feed = env
    repo.add_request(CLIENT, "shoes", "tips", [])

    async def scenario():
        await feed(cb(777, "r:price:1"))
        await feed(msg(777, "1"))
        assert repo.get_request(1).status == "new"

    asyncio.run(scenario())


def test_demo_admin_and_ready(env, repo):
    session, feed = env

    async def scenario():
        await feed(msg(CLIENT, "/demo_admin"))
        assert repo.is_admin(CLIENT)
        await feed(msg(CLIENT, "/demo_ready"))
        assert "можно забирать" in texts_to(session, CLIENT)[-1]
        await feed(msg(CLIENT, "/demo_reset"))
        assert not repo.is_admin(CLIENT) and repo.orders_of(CLIENT, True) == []

    asyncio.run(scenario())


def test_status_lookup_by_number(env, repo):
    session, feed = env
    repo.add_order("Набойки", 12, "сегодня")

    async def scenario():
        await feed(cb(CLIENT, "m:status"))
        await feed(msg(CLIENT, "заказ 1"))
        t = texts_to(session, CLIENT)[-1]
        assert "№1" in t and "Принят" in t

    asyncio.run(scenario())


def test_deep_link_binds_order(env, repo):
    session, feed = env
    o = repo.add_order("Молния", 40, "завтра")

    async def scenario():
        await feed(msg(CLIENT, f"/start o_{o.token}"))
        assert repo.get_order(o.id).user_id == CLIENT
        assert "Статусы придут сюда" in texts_to(session, CLIENT)[-1]

    asyncio.run(scenario())
