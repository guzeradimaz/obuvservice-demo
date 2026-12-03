"""Точка входа. `python -m app.main` - запуск, `python -m app.main --check` - сухая проверка без токена."""
from __future__ import annotations

import asyncio
import logging
import sys
import tempfile

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from .config import Config, load_config
from .db import Repo
from .handlers import client, demo, estimate, master

log = logging.getLogger("obuvservice")


def build_dispatcher(cfg: Config, repo: Repo) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp["cfg"] = cfg
    dp["repo"] = repo
    # порядок важен: демо и мастер раньше общих клиентских обработчиков (в client есть fallback на любой текст)
    dp.include_routers(demo.router, master.router, estimate.router, client.router)
    return dp


async def set_commands(bot: Bot, cfg: Config) -> None:
    cmds = [
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="estimate", description="Оценить ремонт по фото"),
        BotCommand(command="price", description="Прайс"),
        BotCommand(command="status", description="Статус заказа"),
        BotCommand(command="address", description="Как нас найти"),
    ]
    if cfg.demo_mode:
        cmds += [
            BotCommand(command="demo", description="Демо-команды"),
            BotCommand(command="demo_admin", description="Режим мастера вкл/выкл"),
            BotCommand(command="demo_ready", description="Заказ готов"),
            BotCommand(command="demo_reset", description="Сбросить мои данные"),
        ]
    await bot.set_my_commands(cmds)


def check() -> int:
    """Импорт всех модулей, конфиг, прайс, БД во временной папке, сборка диспетчера. Без сети и токена."""
    cfg = load_config()
    with tempfile.TemporaryDirectory() as tmp:
        repo = Repo(cfg, f"{tmp}/check.db")
        build_dispatcher(cfg, repo)
        p = cfg.prices
        combos = sum(1 for t in p.shoe_types for pr in p.problems if p.estimate(t, pr))
        r = repo.add_request(1, "shoes", "heel", ["photo-id"], "check")
        o = repo.add_order("check", 10, "сегодня", user_id=1, request_id=r.id)
        repo.set_order_status(o.id, "ready")
        print(f"OK: items={len(p.items)} types={len(p.shoe_types)} problems={len(p.problems)} "
              f"estimates={combos} admins={len(cfg.admin_ids)} demo_mode={cfg.demo_mode} "
              f"token={'set' if cfg.token else 'missing'}")
    return 0


async def run() -> None:
    cfg = load_config()
    if not cfg.token:
        sys.exit("BOT_TOKEN не задан. Скопируйте .env.example в .env и вставьте токен от @BotFather.")
    if not cfg.admin_ids and not cfg.demo_mode:
        log.warning("ADMIN_IDS пуст: заявки некому получать")
    repo = Repo(cfg)
    bot = Bot(cfg.token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher(cfg, repo)
    await set_commands(bot, cfg)
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if "--check" in sys.argv:
        sys.exit(check())
    asyncio.run(run())


if __name__ == "__main__":
    main()
