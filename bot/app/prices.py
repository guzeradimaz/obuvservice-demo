"""Прайс и оценка ремонта. Чистая логика без Telegram: тот же расчёт, что в веб-эмуляторе (public/bot)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Item:
    id: str
    cat: str
    name: str
    problem: str
    types: tuple[str, ...]
    min: float
    max: float | None
    term: str


@dataclass(frozen=True)
class Estimate:
    min: float
    max: float
    items: tuple[Item, ...]

    @property
    def term(self) -> str:
        """Срок самой дешёвой подходящей позиции: с неё начинается вилка."""
        return self.items[0].term

    def term_for(self, price: float) -> str:
        """Срок позиции, в чью вилку попала точная цена мастера (иначе ближайшей по краю)."""
        hit = [i for i in self.items if i.min <= price <= (i.max if i.max is not None else price)]
        if hit:
            return hit[-1].term
        return self.items[0].term if price < self.min else self.items[-1].term


class Prices:
    def __init__(self, data: dict):
        self.raw = data
        self.currency: str = data.get("currency", "BYN")
        self.note: str = data.get("note", "")
        self.shoe_types: dict[str, dict] = {t["id"]: t for t in data["shoe_types"]}
        self.problems: dict[str, dict] = {p["id"]: p for p in data["problems"]}
        self.categories: dict[str, dict] = {c["id"]: c for c in data["categories"]}
        self.items: list[Item] = [
            Item(i["id"], i["cat"], i["name"], i["problem"], tuple(i["types"]), i["min"], i["max"], i["term"])
            for i in data["items"]
        ]
        self._validate()

    @classmethod
    def load(cls, path: str | Path) -> "Prices":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def _validate(self) -> None:
        for it in self.items:
            if it.cat not in self.categories:
                raise ValueError(f"prices.json: {it.id}: неизвестная категория {it.cat}")
            if it.problem not in self.problems:
                raise ValueError(f"prices.json: {it.id}: неизвестная проблема {it.problem}")
            bad = set(it.types) - set(self.shoe_types)
            if bad:
                raise ValueError(f"prices.json: {it.id}: неизвестные типы обуви {bad}")
            if it.max is not None and it.max < it.min:
                raise ValueError(f"prices.json: {it.id}: max < min")

    def type_title(self, type_id: str) -> str:
        t = self.shoe_types.get(type_id)
        return t["title"] if t else type_id

    def type_label(self, type_id: str) -> str:
        t = self.shoe_types.get(type_id)
        return f'{t["emoji"]} {t["title"]}' if t else type_id

    def problem_title(self, problem_id: str) -> str:
        p = self.problems.get(problem_id)
        return p["title"] if p else problem_id

    def estimate(self, type_id: str, problem_id: str) -> Estimate | None:
        """Вилка цен по типу обуви и проблеме. None - нужна оценка мастера (нет позиции или «Другое»)."""
        if problem_id == "other":
            return None
        found = [i for i in self.items if i.problem == problem_id and type_id in i.types and i.max is not None]
        if not found:
            return None
        found.sort(key=lambda i: (i.min, i.max))
        return Estimate(min(i.min for i in found), max(i.max for i in found), tuple(found))

    def by_category(self) -> list[tuple[dict, list[Item]]]:
        out = []
        for cid, cat in self.categories.items():
            items = [i for i in self.items if i.cat == cid]
            if items:
                out.append((cat, items))
        return out


def money(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else f"{v:.2f}".replace(".", ",")


def price_range(it: Item) -> str:
    if it.max is None:
        return f"от {money(it.min)}"
    if it.max == it.min:
        return money(it.min)
    return f"{money(it.min)}-{money(it.max)}"
