"""SQLite-хранилище: клиенты, заявки на оценку по фото, заказы."""
from __future__ import annotations

import json
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import Config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT, phone TEXT, username TEXT,
    demo_admin INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    client_name TEXT, client_phone TEXT, username TEXT,
    shoe_type TEXT NOT NULL, problem TEXT NOT NULL,
    photos TEXT NOT NULL DEFAULT '[]',
    comment TEXT,
    est_min REAL, est_max REAL,
    status TEXT NOT NULL DEFAULT 'new',      -- new | priced | live | accepted
    price REAL,
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    request_id INTEGER,
    client_name TEXT, client_phone TEXT,
    title TEXT NOT NULL,
    price REAL,
    ready_by TEXT,
    status TEXT NOT NULL DEFAULT 'accepted', -- accepted | work | ready | issued
    token TEXT NOT NULL UNIQUE,              -- для ссылки t.me/<bot>?start=o_<token>
    created TEXT NOT NULL,
    updated TEXT NOT NULL
);
"""

FMT = "%Y-%m-%dT%H:%M"
ORDER_STATUSES = ("accepted", "work", "ready", "issued")
REQUEST_STATUSES = ("new", "priced", "live", "accepted")


@dataclass
class Request:
    id: int
    user_id: int
    client_name: str
    client_phone: str
    username: str
    shoe_type: str
    problem: str
    photos: list[str]
    comment: str
    est_min: float | None
    est_max: float | None
    status: str
    price: float | None
    created: datetime

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "Request":
        return cls(r["id"], r["user_id"], r["client_name"] or "", r["client_phone"] or "", r["username"] or "",
                   r["shoe_type"], r["problem"], json.loads(r["photos"]), r["comment"] or "",
                   r["est_min"], r["est_max"], r["status"], r["price"], datetime.strptime(r["created"], FMT))


@dataclass
class Order:
    id: int
    user_id: int | None
    request_id: int | None
    client_name: str
    client_phone: str
    title: str
    price: float | None
    ready_by: str
    status: str
    token: str

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "Order":
        return cls(r["id"], r["user_id"], r["request_id"], r["client_name"] or "", r["client_phone"] or "",
                   r["title"], r["price"], r["ready_by"] or "", r["status"], r["token"])


class Repo:
    def __init__(self, cfg: Config, path: str | None = None):
        self.cfg = cfg
        path = path or cfg.db_path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def _now(self) -> str:
        return self.cfg.now().strftime(FMT)

    # ---------- users ----------
    def ensure_user(self, uid: int, username: str | None = None) -> None:
        self.conn.execute("INSERT OR IGNORE INTO users(id, username, created) VALUES (?,?,?)", (uid, username, self._now()))
        if username:
            self.conn.execute("UPDATE users SET username=? WHERE id=?", (username, uid))
        self.conn.commit()

    def get_user(self, uid: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

    def update_user(self, uid: int, **fields) -> None:
        if not fields:
            return
        cols = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE users SET {cols} WHERE id=?", (*fields.values(), uid))
        self.conn.commit()

    def is_admin(self, uid: int) -> bool:
        if uid in self.cfg.admin_ids:
            return True
        if not self.cfg.demo_mode:
            return False
        row = self.get_user(uid)
        return bool(row and row["demo_admin"])

    def admin_recipients(self) -> list[int]:
        ids = set(self.cfg.admin_ids)
        if self.cfg.demo_mode:
            ids |= {r["id"] for r in self.conn.execute("SELECT id FROM users WHERE demo_admin=1")}
        return sorted(ids)

    # ---------- requests ----------
    def add_request(self, user_id: int, shoe_type: str, problem: str, photos: list[str], comment: str = "",
                    client_name: str = "", client_phone: str = "", username: str = "") -> Request:
        est = self.cfg.prices.estimate(shoe_type, problem)
        cur = self.conn.execute(
            "INSERT INTO requests(user_id, client_name, client_phone, username, shoe_type, problem, photos, comment,"
            " est_min, est_max, created) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (user_id, client_name, client_phone, username, shoe_type, problem, json.dumps(photos[: self.cfg.max_photos]),
             comment, est.min if est else None, est.max if est else None, self._now()),
        )
        self.conn.commit()
        return self.get_request(cur.lastrowid)

    def get_request(self, rid: int) -> Request | None:
        r = self.conn.execute("SELECT * FROM requests WHERE id=?", (rid,)).fetchone()
        return Request.from_row(r) if r else None

    def set_request_status(self, rid: int, status: str, price: float | None = None) -> Request:
        if status not in REQUEST_STATUSES:
            raise ValueError(status)
        if price is not None:
            self.conn.execute("UPDATE requests SET status=?, price=? WHERE id=?", (status, price, rid))
        else:
            self.conn.execute("UPDATE requests SET status=? WHERE id=?", (status, rid))
        self.conn.commit()
        return self.get_request(rid)

    def recent_requests(self, limit: int = 5) -> list[Request]:
        """Свежие заявки без заказа: из них мастер создаёт заказ при приёмке."""
        rows = self.conn.execute(
            "SELECT * FROM requests WHERE id NOT IN (SELECT request_id FROM orders WHERE request_id IS NOT NULL)"
            " ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [Request.from_row(r) for r in rows]

    def last_request_of(self, uid: int) -> Request | None:
        r = self.conn.execute("SELECT * FROM requests WHERE user_id=? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        return Request.from_row(r) if r else None

    # ---------- orders ----------
    def add_order(self, title: str, price: float | None, ready_by: str, user_id: int | None = None,
                  request_id: int | None = None, client_name: str = "", client_phone: str = "") -> Order:
        now = self._now()
        cur = self.conn.execute(
            "INSERT INTO orders(user_id, request_id, client_name, client_phone, title, price, ready_by, token, created, updated)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (user_id, request_id, client_name, client_phone, title, price, ready_by, secrets.token_urlsafe(6), now, now),
        )
        self.conn.commit()
        if request_id:
            self.set_request_status(request_id, "accepted")
        return self.get_order(cur.lastrowid)

    def get_order(self, oid: int) -> Order | None:
        r = self.conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        return Order.from_row(r) if r else None

    def order_by_token(self, token: str) -> Order | None:
        r = self.conn.execute("SELECT * FROM orders WHERE token=?", (token,)).fetchone()
        return Order.from_row(r) if r else None

    def bind_order(self, oid: int, uid: int) -> Order:
        self.conn.execute("UPDATE orders SET user_id=? WHERE id=?", (uid, oid))
        self.conn.commit()
        return self.get_order(oid)

    def set_order_status(self, oid: int, status: str) -> Order:
        if status not in ORDER_STATUSES:
            raise ValueError(status)
        self.conn.execute("UPDATE orders SET status=?, updated=? WHERE id=?", (status, self._now(), oid))
        self.conn.commit()
        return self.get_order(oid)

    def active_orders(self) -> list[Order]:
        rows = self.conn.execute("SELECT * FROM orders WHERE status!='issued' ORDER BY id").fetchall()
        return [Order.from_row(r) for r in rows]

    def orders_of(self, uid: int, include_issued: bool = False) -> list[Order]:
        q = "SELECT * FROM orders WHERE user_id=?" + ("" if include_issued else " AND status!='issued'") + " ORDER BY id DESC"
        return [Order.from_row(r) for r in self.conn.execute(q, (uid,)).fetchall()]

    # ---------- demo ----------
    def reset_user(self, uid: int) -> None:
        self.conn.execute("DELETE FROM orders WHERE user_id=?", (uid,))
        self.conn.execute("DELETE FROM requests WHERE user_id=?", (uid,))
        self.conn.execute("UPDATE users SET demo_admin=0, name=NULL, phone=NULL WHERE id=?", (uid,))
        self.conn.commit()
