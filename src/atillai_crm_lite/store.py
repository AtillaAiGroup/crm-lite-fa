"""Core CRM logic and SQLite storage.

Customers move through a small Persian pipeline; each customer can carry
notes and dated follow-up reminders. Everything lives in one SQLite file.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

STAGES: tuple[str, ...] = ("سرنخ", "در حال مذاکره", "پیشنهاد", "برنده", "از دست رفته")
OPEN_STAGES: tuple[str, ...] = STAGES[:3]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS customers(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT DEFAULT '',
  email TEXT DEFAULT '', company TEXT DEFAULT '', stage TEXT NOT NULL DEFAULT 'سرنخ',
  value_toman INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT (date('now')));
CREATE TABLE IF NOT EXISTS notes(
  id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (date('now')));
CREATE TABLE IF NOT EXISTS followups(
  id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  title TEXT NOT NULL, due_date TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (date('now')));
"""


@dataclass(frozen=True)
class Customer:
    id: int; name: str; phone: str; email: str; company: str
    stage: str; value_toman: int; created_at: str


@dataclass(frozen=True)
class Note:
    id: int; customer_id: int; body: str; created_at: str


@dataclass(frozen=True)
class FollowUp:
    id: int; customer_id: int; customer_name: str; title: str
    due_date: str; done: bool

    def is_overdue(self, today: date | None = None) -> bool:
        return not self.done and self.due_date < (today or date.today()).isoformat()


class CrmStore:
    """SQLite-backed CRM store. ``path=':memory:'`` works for tests."""

    def __init__(self, path: str | Path = "crm-lite.db") -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.executescript(_SCHEMA)
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    # -- customers ------------------------------------------------------
    def add_customer(self, name: str, phone: str = "", email: str = "",
                     company: str = "", stage: str = "سرنخ", value_toman: int = 0) -> Customer:
        name = name.strip()
        if not name:
            raise ValueError("نام مشتری الزامی است")
        if stage not in STAGES:
            raise ValueError(f"مرحله نامعتبر: {stage} (گزینه‌ها: {'، '.join(STAGES)})")
        if value_toman < 0:
            raise ValueError("مبلغ معامله نمی‌تواند منفی باشد")
        cur = self._db.execute(
            "INSERT INTO customers(name,phone,email,company,stage,value_toman) VALUES(?,?,?,?,?,?)",
            (name, phone.strip(), email.strip(), company.strip(), stage, int(value_toman)))
        self._db.commit()
        return self.get_customer(int(cur.lastrowid))

    def get_customer(self, customer_id: int) -> Customer:
        row = self._db.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
        if row is None:
            raise KeyError(f"مشتری {customer_id} یافت نشد")
        return Customer(**dict(row))

    def list_customers(self, search: str = "", stage: str = "") -> list[Customer]:
        sql, args = "SELECT * FROM customers WHERE 1=1", []
        if search.strip():
            sql += " AND (name LIKE ? OR company LIKE ? OR phone LIKE ? OR email LIKE ?)"
            args += [f"%{search.strip()}%"] * 4
        if stage:
            if stage not in STAGES:
                raise ValueError(f"مرحله نامعتبر: {stage}")
            sql += " AND stage=?"; args.append(stage)
        rows = self._db.execute(sql + " ORDER BY id DESC", args).fetchall()
        return [Customer(**dict(r)) for r in rows]

    def update_stage(self, customer_id: int, stage: str) -> Customer:
        if stage not in STAGES:
            raise ValueError(f"مرحله نامعتبر: {stage}")
        self.get_customer(customer_id)
        self._db.execute("UPDATE customers SET stage=? WHERE id=?", (stage, customer_id))
        self._db.commit()
        return self.get_customer(customer_id)

    def delete_customer(self, customer_id: int) -> None:
        self.get_customer(customer_id)
        self._db.execute("DELETE FROM customers WHERE id=?", (customer_id,))
        self._db.commit()

    # -- notes & follow-ups ---------------------------------------------
    def add_note(self, customer_id: int, body: str) -> Note:
        if not body.strip():
            raise ValueError("متن یادداشت خالی است")
        self.get_customer(customer_id)
        cur = self._db.execute("INSERT INTO notes(customer_id,body) VALUES(?,?)",
                               (customer_id, body.strip()))
        self._db.commit()
        row = self._db.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return Note(**dict(row))

    def list_notes(self, customer_id: int) -> list[Note]:
        self.get_customer(customer_id)
        rows = self._db.execute(
            "SELECT * FROM notes WHERE customer_id=? ORDER BY id DESC", (customer_id,)).fetchall()
        return [Note(**dict(r)) for r in rows]

    def add_followup(self, customer_id: int, title: str, due_date: str) -> FollowUp:
        if not title.strip():
            raise ValueError("عنوان پیگیری خالی است")
        date.fromisoformat(due_date)  # raises ValueError on a bad date
        self.get_customer(customer_id)
        cur = self._db.execute(
            "INSERT INTO followups(customer_id,title,due_date) VALUES(?,?,?)",
            (customer_id, title.strip(), due_date))
        self._db.commit()
        return self._followup(int(cur.lastrowid))

    def _followup(self, followup_id: int) -> FollowUp:
        row = self._db.execute(
            "SELECT f.id,f.customer_id,c.name AS customer_name,f.title,f.due_date,f.done "
            "FROM followups f JOIN customers c ON c.id=f.customer_id WHERE f.id=?",
            (followup_id,)).fetchone()
        if row is None:
            raise KeyError(f"پیگیری {followup_id} یافت نشد")
        d = dict(row); d["done"] = bool(d["done"])
        return FollowUp(**d)

    def list_followups(self, overdue_only: bool = False, today: date | None = None,
                       include_done: bool = False) -> list[FollowUp]:
        sql = ("SELECT f.id,f.customer_id,c.name AS customer_name,f.title,f.due_date,f.done "
               "FROM followups f JOIN customers c ON c.id=f.customer_id WHERE 1=1")
        args: list[object] = []
        if not include_done:
            sql += " AND f.done=0"
        if overdue_only:
            sql += " AND f.done=0 AND f.due_date<?"
            args.append((today or date.today()).isoformat())
        rows = self._db.execute(sql + " ORDER BY f.due_date, f.id", args).fetchall()
        return [FollowUp(**{**dict(r), "done": bool(r["done"])}) for r in rows]

    def overdue_followups(self, today: date | None = None) -> list[FollowUp]:
        return self.list_followups(overdue_only=True, today=today)

    def complete_followup(self, followup_id: int) -> FollowUp:
        self._followup(followup_id)
        self._db.execute("UPDATE followups SET done=1 WHERE id=?", (followup_id,))
        self._db.commit()
        return self._followup(followup_id)

    # -- dashboard --------------------------------------------------------
    def stats(self, today: date | None = None) -> dict[str, object]:
        today = today or date.today()
        by_stage = {s: 0 for s in STAGES}
        for row in self._db.execute("SELECT stage, COUNT(*) n FROM customers GROUP BY stage"):
            by_stage[row["stage"]] = row["n"]
        pipeline = self._db.execute(
            f"SELECT COALESCE(SUM(value_toman),0) v FROM customers WHERE stage IN ({','.join('?' * len(OPEN_STAGES))})",
            OPEN_STAGES).fetchone()["v"]
        won = self._db.execute(
            "SELECT COALESCE(SUM(value_toman),0) v FROM customers WHERE stage='برنده'").fetchone()["v"]
        return {
            "total_customers": sum(by_stage.values()), "by_stage": by_stage,
            "pipeline_value_toman": int(pipeline), "won_value_toman": int(won),
            "overdue": len(self.overdue_followups(today)),
            "due_today": sum(1 for f in self.list_followups(today=today)
                             if f.due_date == today.isoformat()),
            "open_followups": len(self.list_followups(today=today)),
        }

    def seed_demo(self, today: date | None = None) -> int:
        """Insert demo customers (only into an empty database). Returns rows added."""
        if self.list_customers():
            return 0
        today = today or date.today()
        samples = [
            ("سارا محمدی", "09120000001", "sara@example.ir", "فروشگاه آفتاب", "سرنخ", 15_000_000,
             "از اینستاگرام آشنا شد؛ به سامانه فروش علاقه‌مند است.", "تماس معرفی", -2),
            ("رضا کریمی", "09120000002", "", "شرکت پارس‌تک", "در حال مذاکره", 85_000_000,
             "جلسه اول برگزار شد؛ نسخه آزمایشی خواست.", "ارسال نسخه آزمایشی", 0),
            ("مریم احمدی", "09120000003", "maryam@example.ir", "کلینیک مهر", "پیشنهاد", 42_000_000,
             "پیشنهاد قیمت ارسال شد.", "پیگیری پیشنهاد قیمت", 3),
            ("علی رضایی", "09120000004", "", "رستوران سنتی نقش‌جهان", "برنده", 28_000_000,
             "قرارداد امضا شد.", "تحویل و آموزش", 7),
        ]
        for name, phone, email, company, stage, value, note, title, offset in samples:
            c = self.add_customer(name, phone, email, company, stage, value)
            self.add_note(c.id, note)
            self.add_followup(c.id, title, (today + timedelta(days=offset)).isoformat())
        return len(samples)
