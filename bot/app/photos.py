"""Сбор фото от клиента. Альбом из 3 фото приходит тремя апдейтами почти одновременно:
копим file_id в памяти и отвечаем один раз, когда поток фото затих (debounce)."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable


class PhotoBuffer:
    def __init__(self, max_photos: int = 3):
        self.max = max_photos
        self._items: dict[int, list[str]] = {}
        self._timers: dict[int, asyncio.Task] = {}

    def add(self, uid: int, file_id: str) -> int:
        """Добавить фото. Лишние сверх лимита игнорируются. Возвращает сколько фото сейчас."""
        items = self._items.setdefault(uid, [])
        if len(items) < self.max and file_id not in items:
            items.append(file_id)
        return len(items)

    def get(self, uid: int) -> list[str]:
        return list(self._items.get(uid, []))

    def full(self, uid: int) -> bool:
        return len(self._items.get(uid, [])) >= self.max

    def clear(self, uid: int) -> list[str]:
        t = self._timers.pop(uid, None)
        if t and not t.done() and t is not asyncio.current_task():
            t.cancel()
        return self._items.pop(uid, [])

    def debounce(self, uid: int, delay: float, fn: Callable[[], Awaitable[None]]) -> None:
        """Запустить fn через delay секунд; новый вызов для того же uid отменяет предыдущий."""
        old = self._timers.pop(uid, None)
        if old and not old.done():
            old.cancel()

        async def run() -> None:
            try:
                await asyncio.sleep(delay)
            except asyncio.CancelledError:
                return
            if self._timers.get(uid) is asyncio.current_task():
                self._timers.pop(uid, None)
            await fn()

        self._timers[uid] = asyncio.create_task(run())
