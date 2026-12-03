#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 BaseDraft · 数据层
零依赖 SQLite。所有写操作即时提交，WAL 模式，单文件可备份。
"""
from __future__ import annotations

import json
import os
import random
import sqlite3
import string
from datetime import datetime, timedelta
from typing import Any, Iterable

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
# 允许用环境变量指向另一个库（跑测试时不污染正式数据）
DB_PATH = os.environ.get("BASEDRAFT_DB") or os.path.join(DATA_DIR, "base.db")

APP_NAME = "底稿 BaseDraft"
APP_VERSION = "0.1.0"
SCHEMA_VERSION = 1


# ---------------------------------------------------------------- 基础工具
def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def new_id(prefix: str) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return prefix + "_" + "".join(random.choice(alphabet) for _ in range(10))


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def loads(text: str | None, default: Any = None) -> Any:
    if not text:
        return default if default is not None else []
    try:
        return json.loads(text)
    except Exception:
        return default if default is not None else []


def connect() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=8000")
    return conn


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict]:
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- 建表
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
  key   TEXT PRIMARY KEY,
  value TEXT
);

CREATE TABLE IF NOT EXISTS items (
  id          TEXT PRIMARY KEY,
  kind        TEXT NOT NULL,
  title       TEXT NOT NULL,
  body        TEXT NOT NULL DEFAULT '',
  tags        TEXT NOT NULL DEFAULT '',
  scope       TEXT NOT NULL DEFAULT 'personal',
  sensitivity TEXT NOT NULL DEFAULT 'internal',
  status      TEXT NOT NULL DEFAULT 'active',
  confidence  INTEGER NOT NULL DEFAULT 80,
  source      TEXT NOT NULL DEFAULT '',
  pinned      INTEGER NOT NULL DEFAULT 0,
  priority    INTEGER NOT NULL DEFAULT 3,
  valid_from  TEXT,
  valid_to    TEXT,
  use_count   INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT,
  updated_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_items_kind ON items(kind);
CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
CREATE INDEX IF NOT EXISTS idx_items_updated ON items(updated_at);

CREATE TABLE IF NOT EXISTS item_versions (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id    TEXT NOT NULL,
  version    INTEGER NOT NULL,
  title      TEXT,
  body       TEXT,
  note       TEXT,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_itemver_item ON item_versions(item_id);

CREATE TABLE IF NOT EXISTS packs (
  id           TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  purpose      TEXT NOT NULL DEFAULT 'general',
  target       TEXT NOT NULL DEFAULT 'generic',
  token_budget INTEGER NOT NULL DEFAULT 4000,
  tokens_used  INTEGER NOT NULL DEFAULT 0,
  item_ids     TEXT NOT NULL DEFAULT '[]',
  compiled     TEXT NOT NULL DEFAULT '',
  notes        TEXT NOT NULL DEFAULT '',
  created_at   TEXT,
  updated_at   TEXT
);

CREATE TABLE IF NOT EXISTS skills (
  id            TEXT PRIMARY KEY,
  name          TEXT NOT NULL,
  slug          TEXT NOT NULL DEFAULT '',
  when_to_use   TEXT NOT NULL DEFAULT '',
  body          TEXT NOT NULL DEFAULT '',
  examples      TEXT NOT NULL DEFAULT '[]',
  tags          TEXT NOT NULL DEFAULT '',
  tools         TEXT NOT NULL DEFAULT '',
  status        TEXT NOT NULL DEFAULT 'active',
  version       INTEGER NOT NULL DEFAULT 1,
  rating        INTEGER NOT NULL DEFAULT 0,
  uses          INTEGER NOT NULL DEFAULT 0,
  minutes_saved INTEGER NOT NULL DEFAULT 20,
  created_at    TEXT,
  updated_at    TEXT
);

CREATE TABLE IF NOT EXISTS skill_versions (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  skill_id   TEXT NOT NULL,
  version    INTEGER NOT NULL,
  body       TEXT,
  note       TEXT,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_skillver_skill ON skill_versions(skill_id);

CREATE TABLE IF NOT EXISTS rules (
  id         TEXT PRIMARY KEY,
  name       TEXT NOT NULL,
  category   TEXT NOT NULL,
  severity   TEXT NOT NULL DEFAULT 'minor',
  kind       TEXT NOT NULL,
  pattern    TEXT NOT NULL DEFAULT '',
  message    TEXT NOT NULL DEFAULT '',
  suggestion TEXT NOT NULL DEFAULT '',
  enabled    INTEGER NOT NULL DEFAULT 1,
  builtin    INTEGER NOT NULL DEFAULT 1,
  created_at TEXT
);

CREATE TABLE IF NOT EXISTS deliverables (
  id          TEXT PRIMARY KEY,
  title       TEXT NOT NULL,
  dtype       TEXT NOT NULL DEFAULT 'doc',
  source_tool TEXT NOT NULL DEFAULT 'manual',
  content     TEXT NOT NULL DEFAULT '',
  status      TEXT NOT NULL DEFAULT 'draft',
  last_score  INTEGER,
  created_at  TEXT,
  updated_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_deliv_created ON deliverables(created_at);

CREATE TABLE IF NOT EXISTS reviews (
  id             TEXT PRIMARY KEY,
  deliverable_id TEXT,
  verdict        TEXT NOT NULL,
  score          INTEGER NOT NULL,
  findings       TEXT NOT NULL DEFAULT '[]',
  stats          TEXT NOT NULL DEFAULT '{}',
  summary        TEXT NOT NULL DEFAULT '',
  semantic_prompt TEXT NOT NULL DEFAULT '',
  created_at     TEXT
);
CREATE INDEX IF NOT EXISTS idx_reviews_deliv ON reviews(deliverable_id);

CREATE TABLE IF NOT EXISTS ledger (
  id             TEXT PRIMARY KEY,
  task           TEXT NOT NULL,
  tool           TEXT NOT NULL DEFAULT '',
  pack_id        TEXT,
  skill_id       TEXT,
  deliverable_id TEXT,
  minutes_saved  INTEGER NOT NULL DEFAULT 0,
  outcome        TEXT NOT NULL DEFAULT 'success',
  note           TEXT NOT NULL DEFAULT '',
  created_at     TEXT
);
CREATE INDEX IF NOT EXISTS idx_ledger_created ON ledger(created_at);

CREATE TABLE IF NOT EXISTS handoffs (
  id             TEXT PRIMARY KEY,
  title          TEXT NOT NULL,
  to_whom        TEXT NOT NULL DEFAULT '',
  summary        TEXT NOT NULL DEFAULT '',
  item_ids       TEXT NOT NULL DEFAULT '[]',
  deliverable_ids TEXT NOT NULL DEFAULT '[]',
  decisions      TEXT NOT NULL DEFAULT '[]',
  todos          TEXT NOT NULL DEFAULT '[]',
  markdown       TEXT NOT NULL DEFAULT '',
  created_at     TEXT
);

CREATE TABLE IF NOT EXISTS activity (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  ts      TEXT,
  kind    TEXT,
  message TEXT,
  ref     TEXT
);
CREATE INDEX IF NOT EXISTS idx_activity_ts ON activity(ts);
"""


def init_db(with_seed: bool = True) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        # 轻量迁移：老库补列，不丢数据
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(reviews)").fetchall()}
        for col, ddl in (("summary", "TEXT NOT NULL DEFAULT ''"),
                         ("semantic_prompt", "TEXT NOT NULL DEFAULT ''")):
            if col not in cols:
                conn.execute(f"ALTER TABLE reviews ADD COLUMN {col} {ddl}")
        hcols = {r["name"] for r in conn.execute("PRAGMA table_info(handoffs)").fetchall()}
        if "markdown" not in hcols:
            conn.execute("ALTER TABLE handoffs ADD COLUMN markdown TEXT NOT NULL DEFAULT ''")
        cur = conn.execute("SELECT value FROM meta WHERE key='schema_version'")
        row = cur.fetchone()
        if row is None:
            conn.execute("INSERT INTO meta(key,value) VALUES('schema_version',?)", (str(SCHEMA_VERSION),))
            conn.execute("INSERT INTO meta(key,value) VALUES('app_name',?)", (APP_NAME,))
            conn.execute("INSERT INTO meta(key,value) VALUES('app_version',?)", (APP_VERSION,))
            conn.execute("INSERT INTO meta(key,value) VALUES('created_at',?)", (now(),))
            conn.execute("INSERT INTO meta(key,value) VALUES('hourly_rate',?)", ("150",))
            conn.execute("INSERT INTO meta(key,value) VALUES('owner_name',?)", ("我",))
        conn.commit()
        count = conn.execute("SELECT COUNT(*) AS c FROM items").fetchone()["c"]
        if with_seed and count == 0:
            from seed import seed_all  # 延迟导入，避免循环
            seed_all(conn)
            conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------- 通用查询
def query(sql: str, args: tuple = ()) -> list[dict]:
    conn = connect()
    try:
        return rows_to_dicts(conn.execute(sql, args).fetchall())
    finally:
        conn.close()


def query_one(sql: str, args: tuple = ()) -> dict | None:
    conn = connect()
    try:
        row = conn.execute(sql, args).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def execute(sql: str, args: tuple = ()) -> int:
    conn = connect()
    try:
        cur = conn.execute(sql, args)
        conn.commit()
        return cur.lastrowid or cur.rowcount
    finally:
        conn.close()


def get_meta(key: str, default: str = "") -> str:
    row = query_one("SELECT value FROM meta WHERE key=?", (key,))
    return row["value"] if row else default


def set_meta(key: str, value: str) -> None:
    execute(
        "INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )


def log_activity(kind: str, message: str, ref: str = "") -> None:
    execute("INSERT INTO activity(ts,kind,message,ref) VALUES(?,?,?,?)", (now(), kind, message, ref))


def days_ago(n: int) -> str:
    return (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d %H:%M:%S")
