"""Загрузка config.json, prices.json и переменных окружения."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .prices import Prices

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Мини-загрузчик .env без внешних зависимостей (не перезаписывает уже заданные переменные)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Config:
    raw: dict
    shop: dict
    reviews: dict
    tz: ZoneInfo
    prices: Prices
    max_photos: int
    ready_options: list[str]
    # окружение
    token: str = ""
    admin_ids: set[int] = field(default_factory=set)
    demo_mode: bool = False
    db_path: str = "data/obuvservice.db"

    def now(self) -> datetime:
        return datetime.now(self.tz).replace(tzinfo=None, second=0, microsecond=0)


def load_config(path: str | Path | None = None, env_file: str | Path | None = None,
                prices_path: str | Path | None = None) -> Config:
    _load_dotenv(Path(env_file) if env_file else BASE_DIR / ".env")
    path = Path(path or os.getenv("CONFIG_PATH") or BASE_DIR / "config.json")
    prices_path = Path(prices_path or os.getenv("PRICES_PATH") or BASE_DIR / "prices.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    admin_ids = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x}
    return Config(
        raw=data,
        shop=data["shop"],
        reviews=data["reviews"],
        tz=ZoneInfo(data.get("timezone", "Europe/Minsk")),
        prices=Prices.load(prices_path),
        max_photos=int(data.get("max_photos", 3)),
        ready_options=list(data.get("ready_options", ["Сегодня", "Завтра"])),
        token=os.getenv("BOT_TOKEN", ""),
        admin_ids=admin_ids,
        demo_mode=os.getenv("DEMO_MODE", "0") == "1",
        db_path=os.getenv("DB_PATH", str(BASE_DIR / "data" / "obuvservice.db")),
    )
