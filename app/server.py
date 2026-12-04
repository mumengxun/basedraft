#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 BaseDraft · 本地服务
零依赖：只用 Python 标准库。启动后浏览器打开 http://127.0.0.1:8770
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import socketserver
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

import db
from engine import compiler, exporters, review
from engine.tokens import count_tokens

APP_DIR = os.path.join(db.BASE_DIR, "app")
MAX_BODY = 12 * 1024 * 1024
KINDS = ["identity", "company", "project", "style", "fact", "decision", "glossary", "person"]
KIND_LABEL = compiler.KIND_LABEL
SENS_LABEL = {"public": "公开", "internal": "内部", "confidential": "机密", "secret": "绝密"}


# ---------------------------------------------------------------- 响应
class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class Resp:
    def __init__(self, body: bytes, ctype: str = "application/json; charset=utf-8",
                 status: int = 200, headers: dict | None = None):
        self.body = body
        self.ctype = ctype
        self.status = status
        self.headers = headers or {}


def ok(data: Any) -> Resp:
    return Resp(json.dumps({"ok": True, "data": data}, ensure_ascii=False).encode("utf-8"))


def fail(status: int, code: str, message: str) -> Resp:
    return Resp(json.dumps({"ok": False, "error": {"code": code, "message": message}},
                           ensure_ascii=False).encode("utf-8"), status=status)


def text_file(text: str, filename: str, ctype: str = "text/markdown; charset=utf-8") -> Resp:
    quoted = urllib.parse.quote(filename)
    return Resp(text.encode("utf-8"), ctype=ctype,
                headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"})


# ---------------------------------------------------------------- 路由表
ROUTES: list[tuple[str, re.Pattern, Callable]] = []


def route(method: str, pattern: str):
    def deco(fn: Callable):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn))
        return fn
    return deco


def _age_days(s: str) -> int:
    try:
        d = datetime.strptime((s or "")[:19], "%Y-%m-%d %H:%M:%S")
        return max(0, (datetime.now() - d).days)
    except Exception:
        return 0


def item_out(row: dict) -> dict:
    d = dict(row)
    d["kind_label"] = KIND_LABEL.get(d.get("kind"), d.get("kind"))
    d["sens_label"] = SENS_LABEL.get(d.get("sensitivity"), d.get("sensitivity"))
    d["tokens"] = count_tokens(d.get("body") or "")
    d["is_expired"] = bool(d.get("valid_to") and d["valid_to"] < db.today())
    d["age_days"] = _age_days(d.get("updated_at", ""))
    d["pinned"] = int(d.get("pinned") or 0)
    return d


def skill_out(row: dict) -> dict:
    d = dict(row)
    try:
        d["examples"] = json.loads(d.get("examples") or "[]")
    except Exception:
        d["examples"] = []
    try:
        d["tools"] = [t for t in str(d.get("tools") or "").split(",") if t.strip()]
    except Exception:
        d["tools"] = []
    d["roi_minutes"] = int(d.get("uses") or 0) * int(d.get("minutes_saved") or 0)
    return d


def _pick(body: dict, key: str, default=None):
    return body[key] if key in body and body[key] is not None else default


# ---------------------------------------------------------------- 健康与总览
@route("GET", r"/api/health")
def api_health(h, m, body):
    conn = db.connect()
    try:
        counts = {t: conn.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
                  for t in ("items", "skills", "packs", "deliverables", "reviews", "ledger", "handoffs", "rules")}
    finally:
        conn.close()
    size = os.path.getsize(db.DB_PATH) if os.path.exists(db.DB_PATH) else 0
    return ok({
        "app": db.APP_NAME, "version": db.APP_VERSION, "schema": db.SCHEMA_VERSION,
        "time": db.now(), "db_path": db.DB_PATH, "db_size": size,
        "counts": counts, "port": getattr(h.server, "port", 0),
        "mcp": os.path.join(db.BASE_DIR, "mcp_server.py"),
        "python": sys.executable,
    })


@route("GET", r"/api/overview")
def api_overview(h, m, body):
    conn = db.connect()
    try:
        items = [dict(r) for r in conn.execute("SELECT * FROM items").fetchall()]
        reviews = [dict(r) for r in conn.execute(
            "SELECT * FROM reviews ORDER BY created_at DESC LIMIT 40").fetchall()]
        activities = [dict(r) for r in conn.execute(
            "SELECT * FROM activity ORDER BY id DESC LIMIT 12").fetchall()]
        ledger = [dict(r) for r in conn.execute("SELECT * FROM ledger").fetchall()]
        pending = conn.execute("SELECT COUNT(*) c FROM deliverables WHERE status IN ('draft','reviewed')").fetchone()["c"]
    finally:
        conn.close()

    by_kind = {k: 0 for k in KINDS}
    for it in items:
        if it.get("status") == "active":
            by_kind[it["kind"]] = by_kind.get(it["kind"], 0) + 1
    active = sum(by_kind.values())

    cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    recent = [r for r in reviews if (r.get("created_at") or "") >= cutoff]
    pass_n = sum(1 for r in recent if r["verdict"] == "pass")
    pass_rate = round(pass_n / len(recent) * 100) if recent else 0

    blocker_counter: dict[str, int] = {}
    for r in recent:
        try:
            fs = json.loads(r.get("findings") or "[]")
        except Exception:
            fs = []
        for f in fs:
            if f.get("severity") == "blocker":
                blocker_counter[f.get("rule_name", "其他")] = blocker_counter.get(f.get("rule_name", "其他"), 0) + 1
    top_blockers = sorted(blocker_counter.items(), key=lambda x: -x[1])[:4]

    month = datetime.now().strftime("%Y-%m")
    month_minutes = sum(int(l.get("minutes_saved") or 0) for l in ledger if (l.get("created_at") or "").startswith(month))
    total_minutes = sum(int(l.get("minutes_saved") or 0) for l in ledger)

    suggestions = _suggestions(items)

    return ok({
        "counts": {
            "active_items": active, "by_kind": by_kind,
            "skills": conn_count("skills"),
            "packs": conn_count("packs"), "deliverables": conn_count("deliverables"),
            "handoffs": conn_count("handoffs"),
            "pending_deliverables": pending,
        },
        "quality": {"reviewed_30d": len(recent), "pass_rate": pass_rate, "top_blockers": top_blockers},
        "time_saved": {"month_minutes": month_minutes, "total_minutes": total_minutes},
        "suggestions": suggestions,
        "activity": activities,
        "health": {"db_size": os.path.getsize(db.DB_PATH) if os.path.exists(db.DB_PATH) else 0,
                   "mcp": os.path.exists(os.path.join(db.BASE_DIR, "mcp_server.py"))},
    })


def conn_count(table: str) -> int:
    try:
        return db.query_one(f"SELECT COUNT(*) c FROM {table}")["c"]
    except Exception:
        return 0


def _suggestions(items: list[dict]) -> list[dict]:
    out = []
    stale = [i for i in items if i.get("status") == "active" and _age_days(i.get("updated_at", "")) > 90]
    if stale:
        out.append({"icon": "clock", "tone": "warn",
                    "text": f"有 {len(stale)} 条上下文超过 90 天没复核",
                    "detail": "过期的口径比没有口径更危险。建议今天花 10 分钟过一遍。",
                    "action": "vault", "filter": "stale"})

    expiring = [i for i in items if i.get("valid_to") and i["valid_to"] < db.today()]
    if expiring:
        out.append({"icon": "alert", "tone": "bad",
                    "text": f"有 {len(expiring)} 条上下文已经过期",
                    "detail": "编译时会被自动排除，别让 AI 用到旧数据。",
                    "action": "vault", "filter": "expired"})

    facts = [i for i in items if i.get("kind") == "fact"]
    no_check = [i for i in facts if "校验：" not in (i.get("body") or "") and "校验:" not in (i.get("body") or "")]
    if facts and len(no_check) > len(facts) * 0.5:
        out.append({"icon": "check", "tone": "info",
                    "text": f"{len(no_check)} 条事实还没登记「校验口径」",
                    "detail": "在正文末尾加一行「校验：营收=1.2亿元」，质检就能自动抓数字冲突。",
                    "action": "vault", "filter": "fact"})

    projects = [i for i in items if i.get("kind") == "project" and i.get("status") == "active"]
    if projects and not any("禁区" in (i.get("tags") or "") for i in items):
        out.append({"icon": "shield", "tone": "warn",
                    "text": "没有一个项目登记了「禁区」",
                    "detail": "AI 最容易踩的坑不是写错，是写了不该写的。给每个项目补一条禁区。",
                    "action": "vault", "filter": "project"})

    if not out:
        out.append({"icon": "spark", "tone": "ok",
                    "text": "上下文库状态良好",
                    "detail": "今天可以试试给新项目编译一个上下文包。",
                    "action": "compiler", "filter": ""})
    return out[:4]


# ---------------------------------------------------------------- 上下文条目
@route("GET", r"/api/items")
def api_items_list(h, m, body):
    qs = h.query
    sql = "SELECT * FROM items WHERE 1=1"
    args: list = []
    if qs.get("kind"):
        sql += " AND kind=?"
        args.append(qs["kind"])
    if qs.get("status"):
        sql += " AND status=?"
        args.append(qs["status"])
    if qs.get("scope"):
        sql += " AND scope=?"
        args.append(qs["scope"])
    if qs.get("q"):
        sql += " AND (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
        kw = f"%{qs['q']}%"
        args += [kw, kw, kw]
    sql += " ORDER BY pinned DESC, updated_at DESC"
    rows = db.query(sql, tuple(args))
    items = [item_out(r) for r in rows]
    if qs.get("filter") == "stale":
        items = [i for i in items if i["age_days"] > 90 and i["status"] == "active"]
    elif qs.get("filter") == "expired":
        items = [i for i in items if i["is_expired"]]
    return ok({"items": items, "total": len(items), "kinds": KIND_LABEL})


@route("POST", r"/api/items")
def api_items_create(h, m, body):
    title = (body.get("title") or "").strip()
    if not title:
        raise ApiError(400, "missing_title", "标题不能为空")
    kind = body.get("kind") or "fact"
    if kind not in KINDS:
        raise ApiError(400, "bad_kind", "未知的条目类型")
    iid = db.new_id("itm")
    ts = db.now()
    db.execute(
        "INSERT INTO items(id,kind,title,body,tags,scope,sensitivity,status,confidence,source,"
        "pinned,priority,valid_from,valid_to,use_count,created_at,updated_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (iid, kind, title, body.get("body") or "", body.get("tags") or "",
         body.get("scope") or "personal", body.get("sensitivity") or "internal",
         body.get("status") or "active", int(body.get("confidence") or 80),
         body.get("source") or "", 1 if body.get("pinned") else 0,
         int(body.get("priority") or 3), body.get("valid_from"), body.get("valid_to"),
         0, ts, ts),
    )
    db.execute("INSERT INTO item_versions(item_id,version,title,body,note,created_at) VALUES(?,?,?,?,?,?)",
               (iid, 1, title, body.get("body") or "", "创建", ts))
    db.log_activity("item", f"新增{KIND_LABEL.get(kind, '')}条目「{title}」", iid)
    return ok(item_out(db.query_one("SELECT * FROM items WHERE id=?", (iid,))))


@route("GET", r"/api/items/([\w]+)")
def api_item_get(h, m, body):
    iid = m.group(1)
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    versions = db.query("SELECT * FROM item_versions WHERE item_id=? ORDER BY version DESC", (iid,))
    out = item_out(row)
    out["versions"] = versions
    return ok(out)


@route("PUT", r"/api/items/([\w]+)")
def api_item_update(h, m, body):
    iid = m.group(1)
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    fields = ["title", "body", "tags", "scope", "sensitivity", "status", "source",
              "confidence", "priority", "valid_from", "valid_to"]
    sets, args = [], []
    for f in fields:
        if f in body:
            sets.append(f"{f}=?")
            args.append(body[f])
    if "pinned" in body:
        sets.append("pinned=?")
        args.append(1 if body["pinned"] else 0)
    if not sets:
        return ok(item_out(row))
    ts = db.now()
    sets.append("updated_at=?")
    args.append(ts)
    args.append(iid)
    db.execute(f"UPDATE items SET {', '.join(sets)} WHERE id=?", tuple(args))

    changed = (body.get("body") is not None and body.get("body") != row["body"]) or \
              (body.get("title") is not None and body.get("title") != row["title"])
    if changed:
        ver = (db.query_one("SELECT MAX(version) v FROM item_versions WHERE item_id=?", (iid,)) or {"v": 0})["v"] or 0
        db.execute("INSERT INTO item_versions(item_id,version,title,body,note,created_at) VALUES(?,?,?,?,?,?)",
                   (iid, ver + 1, body.get("title", row["title"]), body.get("body", row["body"]),
                    body.get("note") or "修改", ts))
    db.log_activity("item", f"更新条目「{body.get('title', row['title'])}」", iid)
    return ok(item_out(db.query_one("SELECT * FROM items WHERE id=?", (iid,))))


@route("DELETE", r"/api/items/([\w]+)")
def api_item_delete(h, m, body):
    iid = m.group(1)
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    db.execute("DELETE FROM item_versions WHERE item_id=?", (iid,))
    db.execute("DELETE FROM items WHERE id=?", (iid,))
    db.log_activity("item", f"删除条目「{row['title']}」", iid)
    return ok({"deleted": iid})


@route("POST", r"/api/items/([\w]+)/archive")
def api_item_archive(h, m, body):
    iid = m.group(1)
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    new_status = "active" if row["status"] == "archived" else "archived"
    db.execute("UPDATE items SET status=?, updated_at=? WHERE id=?", (new_status, db.now(), iid))
    db.log_activity("item", f"{'恢复' if new_status == 'active' else '归档'}条目「{row['title']}」", iid)
    return ok(item_out(db.query_one("SELECT * FROM items WHERE id=?", (iid,))))


@route("POST", r"/api/items/([\w]+)/duplicate")
def api_item_duplicate(h, m, body):
    iid = m.group(1)
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    nid = db.new_id("itm")
    ts = db.now()
    db.execute(
        "INSERT INTO items(id,kind,title,body,tags,scope,sensitivity,status,confidence,source,"
        "pinned,priority,valid_from,valid_to,use_count,created_at,updated_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (nid, row["kind"], row["title"] + "（副本）", row["body"], row["tags"], row["scope"],
         row["sensitivity"], "draft", row["confidence"], row["source"], 0, row["priority"],
         row["valid_from"], row["valid_to"], 0, ts, ts),
    )
    db.execute("INSERT INTO item_versions(item_id,version,title,body,note,created_at) VALUES(?,?,?,?,?,?)",
               (nid, 1, row["title"] + "（副本）", row["body"], "复制自 " + iid, ts))
    return ok(item_out(db.query_one("SELECT * FROM items WHERE id=?", (nid,))))


@route("POST", r"/api/items/([\w]+)/touch")
def api_item_touch(h, m, body):
    iid = m.group(1)
    db.execute("UPDATE items SET use_count=use_count+1 WHERE id=?", (iid,))
    row = db.query_one("SELECT * FROM items WHERE id=?", (iid,))
    if not row:
        raise ApiError(404, "not_found", "条目不存在")
    return ok({"use_count": row["use_count"]})


# ---------------------------------------------------------------- 上下文包
@route("GET", r"/api/packs")
def api_packs_list(h, m, body):
    rows = db.query("SELECT * FROM packs ORDER BY updated_at DESC")
    for r in rows:
        try:
            r["item_ids"] = json.loads(r.get("item_ids") or "[]")
        except Exception:
            r["item_ids"] = []
    return ok({"packs": rows})


@route("POST", r"/api/packs/compile")
def api_packs_compile(h, m, body):
    items = db.query("SELECT * FROM items")
    budget = int(body.get("token_budget") or 4000)
    budget = max(300, min(32000, budget))
    res = compiler.compile_pack(
        items=items,
        purpose=body.get("purpose") or "general",
        target=body.get("target") or "generic",
        token_budget=budget,
        scope=body.get("scope") or "personal",
        include_ids=body.get("include_ids") or [],
        exclude_ids=body.get("exclude_ids") or [],
        allow_confidential=bool(body.get("allow_confidential", True)),
        project_id=body.get("project_id") or None,
    )
    res["purposes"] = compiler.PURPOSES
    res["targets"] = compiler.TARGETS
    return ok(res)


@route("POST", r"/api/packs")
def api_packs_save(h, m, body):
    name = (body.get("name") or "").strip() or "未命名上下文包"
    text = (body.get("compiled") or "").strip()
    item_ids = body.get("item_ids") or []
    if not text:
        items = db.query("SELECT * FROM items")
        res = compiler.compile_pack(items, purpose=body.get("purpose") or "general",
                                    target=body.get("target") or "generic",
                                    token_budget=int(body.get("token_budget") or 4000),
                                    scope=body.get("scope") or "personal",
                                    allow_confidential=bool(body.get("allow_confidential", True)))
        text = res["text"]
        item_ids = res["selected_ids"]
    pid = db.new_id("pak")
    ts = db.now()
    db.execute(
        "INSERT INTO packs(id,name,purpose,target,token_budget,tokens_used,item_ids,compiled,notes,created_at,updated_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (pid, name, body.get("purpose") or "general", body.get("target") or "generic",
         int(body.get("token_budget") or 4000), count_tokens(text),
         db.dumps(item_ids), text, body.get("notes") or "", ts, ts),
    )
    db.log_activity("pack", f"保存上下文包「{name}」", pid)
    return ok({"id": pid, "tokens_used": count_tokens(text)})


@route("GET", r"/api/packs/([\w]+)")
def api_pack_get(h, m, body):
    row = db.query_one("SELECT * FROM packs WHERE id=?", (m.group(1),))
    if not row:
        raise ApiError(404, "not_found", "上下文包不存在")
    return ok(row)


@route("DELETE", r"/api/packs/([\w]+)")
def api_pack_delete(h, m, body):
    pid = m.group(1)
    db.execute("DELETE FROM packs WHERE id=?", (pid,))
    return ok({"deleted": pid})


# ---------------------------------------------------------------- 技能
@route("GET", r"/api/skills")
def api_skills_list(h, m, body):
    sql = "SELECT * FROM skills WHERE 1=1"
    args: list = []
    if h.query.get("status"):
        sql += " AND status=?"
        args.append(h.query["status"])
    if h.query.get("q"):
        sql += " AND (name LIKE ? OR when_to_use LIKE ? OR body LIKE ? OR tags LIKE ?)"
        kw = f"%{h.query['q']}%"
        args += [kw, kw, kw, kw]
    sql += " ORDER BY rating DESC, uses DESC, updated_at DESC"
    rows = db.query(sql, tuple(args))
    return ok({"skills": [skill_out(r) for r in rows]})


@route("POST", r"/api/skills")
def api_skill_create(h, m, body):
    name = (body.get("name") or "").strip()
    if not name:
        raise ApiError(400, "missing_name", "技能名称不能为空")
    sid = db.new_id("skl")
    ts = db.now()
    db.execute(
        "INSERT INTO skills(id,name,slug,when_to_use,body,examples,tags,tools,status,version,"
        "rating,uses,minutes_saved,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sid, name, body.get("slug") or "", body.get("when_to_use") or "", body.get("body") or "",
         db.dumps(body.get("examples") or []), body.get("tags") or "",
         ",".join(body.get("tools") or []) if isinstance(body.get("tools"), list) else (body.get("tools") or ""),
         body.get("status") or "draft", 1, int(body.get("rating") or 0), 0,
         int(body.get("minutes_saved") or 20), ts, ts),
    )
    db.execute("INSERT INTO skill_versions(skill_id,version,body,note,created_at) VALUES(?,?,?,?,?)",
               (sid, 1, body.get("body") or "", "创建", ts))
    db.log_activity("skill", f"新增技能「{name}」", sid)
    return ok(skill_out(db.query_one("SELECT * FROM skills WHERE id=?", (sid,))))


@route("GET", r"/api/skills/([\w]+)")
def api_skill_get(h, m, body):
    sid = m.group(1)
    row = db.query_one("SELECT * FROM skills WHERE id=?", (sid,))
    if not row:
        raise ApiError(404, "not_found", "技能不存在")
    out = skill_out(row)
    out["versions"] = db.query("SELECT * FROM skill_versions WHERE skill_id=? ORDER BY version DESC", (sid,))
    return ok(out)


@route("PUT", r"/api/skills/([\w]+)")
def api_skill_update(h, m, body):
    sid = m.group(1)
    row = db.query_one("SELECT * FROM skills WHERE id=?", (sid,))
    if not row:
        raise ApiError(404, "not_found", "技能不存在")
    fields = ["name", "slug", "when_to_use", "body", "tags", "status", "minutes_saved", "rating"]
    sets, args = [], []
    for f in fields:
        if f in body:
            sets.append(f"{f}=?")
            args.append(body[f])
    if "examples" in body:
        sets.append("examples=?")
        args.append(db.dumps(body["examples"]))
    if "tools" in body:
        sets.append("tools=?")
        args.append(",".join(body["tools"]) if isinstance(body["tools"], list) else body["tools"])
    if not sets:
        return ok(skill_out(row))
    ts = db.now()
    bump = body.get("body") is not None and body.get("body") != row["body"]
    if bump:
        sets.append("version=version+1")
    sets.append("updated_at=?")
    args.append(ts)
    args.append(sid)
    db.execute(f"UPDATE skills SET {', '.join(sets)} WHERE id=?", tuple(args))
    if bump:
        newrow = db.query_one("SELECT * FROM skills WHERE id=?", (sid,))
        db.execute("INSERT INTO skill_versions(skill_id,version,body,note,created_at) VALUES(?,?,?,?,?)",
                   (sid, newrow["version"], body.get("body") or "", body.get("note") or "修改", ts))
    db.log_activity("skill", f"更新技能「{body.get('name', row['name'])}」", sid)
    return ok(skill_out(db.query_one("SELECT * FROM skills WHERE id=?", (sid,))))


@route("DELETE", r"/api/skills/([\w]+)")
def api_skill_delete(h, m, body):
    sid = m.group(1)
    db.execute("DELETE FROM skill_versions WHERE skill_id=?", (sid,))
    db.execute("DELETE FROM skills WHERE id=?", (sid,))
    return ok({"deleted": sid})


@route("POST", r"/api/skills/([\w]+)/use")
def api_skill_use(h, m, body):
    sid = m.group(1)
    row = db.query_one("SELECT * FROM skills WHERE id=?", (sid,))
    if not row:
        raise ApiError(404, "not_found", "技能不存在")
    db.execute("UPDATE skills SET uses=uses+1, updated_at=? WHERE id=?", (db.now(), sid))
    db.log_activity("skill", f"使用技能「{row['name']}」", sid)
    return ok({"uses": row["uses"] + 1})


@route("GET", r"/api/skills/([\w]+)/export")
def api_skill_export(h, m, body):
    sid = m.group(1)
    row = db.query_one("SELECT * FROM skills WHERE id=?", (sid,))
    if not row:
        raise ApiError(404, "not_found", "技能不存在")
    fmt = h.query.get("format") or "agent-skills"
    if fmt == "prompt":
        txt = exporters.skill_to_prompt(row)
        return text_file(txt, f"{row['name']}.txt", "text/plain; charset=utf-8")
    if fmt == "json":
        txt = exporters.skill_to_json(skill_out(row))
        return text_file(txt, f"{row['slug'] or row['id']}.json", "application/json; charset=utf-8")
    txt = exporters.skill_to_agent_skills(row)
    return text_file(txt, "SKILL.md")


# ---------------------------------------------------------------- 规则
@route("GET", r"/api/rules")
def api_rules_list(h, m, body):
    rows = db.query("SELECT * FROM rules ORDER BY builtin DESC, category, id")
    groups: dict[str, list] = {}
    for r in rows:
        groups.setdefault(r["category"], []).append(r)
    return ok({"rules": rows, "groups": groups,
               "categories": {
                   "placeholder": "占位残留", "claim": "绝对化与承诺", "privacy": "隐私泄漏",
                   "number": "数字与事实", "source": "来源与引用", "term": "术语一致",
                   "aitd": "AI 味", "structure": "结构与排版", "punct": "标点",
                   "duplication": "重复", "empty": "空话"}})


@route("POST", r"/api/rules")
def api_rule_create(h, m, body):
    name = (body.get("name") or "").strip()
    pattern = (body.get("pattern") or "").strip()
    if not name or not pattern:
        raise ApiError(400, "missing", "规则名和匹配内容都不能为空")
    rid = db.new_id("rul")
    db.execute(
        "INSERT INTO rules(id,name,category,severity,kind,pattern,message,suggestion,enabled,builtin,created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (rid, name, body.get("category") or "claim", body.get("severity") or "major",
         body.get("kind") or "keyword", pattern, body.get("message") or name,
         body.get("suggestion") or "按团队规范修改", 1, 0, db.now()),
    )
    db.log_activity("rule", f"新增质检规则「{name}」", rid)
    return ok(db.query_one("SELECT * FROM rules WHERE id=?", (rid,)))


@route("PUT", r"/api/rules/([\w]+)")
def api_rule_update(h, m, body):
    rid = m.group(1)
    row = db.query_one("SELECT * FROM rules WHERE id=?", (rid,))
    if not row:
        raise ApiError(404, "not_found", "规则不存在")
    sets, args = [], []
    for f in ["name", "category", "severity", "kind", "pattern", "message", "suggestion"]:
        if f in body:
            sets.append(f"{f}=?")
            args.append(body[f])
    if "enabled" in body:
        sets.append("enabled=?")
        args.append(1 if body["enabled"] else 0)
    if not sets:
        return ok(row)
    args.append(rid)
    db.execute(f"UPDATE rules SET {', '.join(sets)} WHERE id=?", tuple(args))
    return ok(db.query_one("SELECT * FROM rules WHERE id=?", (rid,)))


@route("DELETE", r"/api/rules/([\w]+)")
def api_rule_delete(h, m, body):
    rid = m.group(1)
    row = db.query_one("SELECT * FROM rules WHERE id=?", (rid,))
    if not row:
        raise ApiError(404, "not_found", "规则不存在")
    if row["builtin"]:
        raise ApiError(400, "builtin", "内置规则不能删除，可以停用")
    db.execute("DELETE FROM rules WHERE id=?", (rid,))
    return ok({"deleted": rid})


# ---------------------------------------------------------------- 质检
@route("POST", r"/api/review")
def api_review(h, m, body):
    content = body.get("content") or ""
    if not content.strip():
        raise ApiError(400, "empty", "请先粘贴或上传要质检的稿件")
    if len(content) > 400_000:
        raise ApiError(413, "too_long", "稿件超过 40 万字，请分段质检")
    items = db.query("SELECT * FROM items")
    rules = db.query("SELECT * FROM rules WHERE enabled=1")
    dtype = body.get("dtype") or "doc"
    res = review.analyze(content, items=items, rules=rules, dtype=dtype)

    deliverable_id = None
    review_id = None
    if body.get("save", True):
        deliverable_id = body.get("deliverable_id")
        title = (body.get("title") or "").strip() or (content.strip().splitlines()[0][:40] + "…")
        ts = db.now()
        if deliverable_id and db.query_one("SELECT id FROM deliverables WHERE id=?", (deliverable_id,)):
            db.execute("UPDATE deliverables SET title=?, dtype=?, source_tool=?, content=?, status=?, last_score=?, updated_at=? WHERE id=?",
                       (title, dtype, body.get("source_tool") or "manual", content,
                        "passed" if res["verdict"] == "pass" else "reviewed", res["score"], ts, deliverable_id))
        else:
            deliverable_id = db.new_id("dlv")
            db.execute(
                "INSERT INTO deliverables(id,title,dtype,source_tool,content,status,last_score,created_at,updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?)",
                (deliverable_id, title, dtype, body.get("source_tool") or "manual", content,
                 "passed" if res["verdict"] == "pass" else "reviewed", res["score"], ts, ts),
            )
        review_id = db.new_id("rev")
        db.execute("INSERT INTO reviews(id,deliverable_id,verdict,score,findings,stats,summary,semantic_prompt,created_at)"
                   " VALUES(?,?,?,?,?,?,?,?,?)",
                   (review_id, deliverable_id, res["verdict"], res["score"],
                    db.dumps(res["findings"]), db.dumps(res["stats"]),
                    res.get("summary", ""), res.get("semantic_prompt", ""), ts))
        db.log_activity("review", f"质检「{title}」：{res['summary']}", deliverable_id)

    res["deliverable_id"] = deliverable_id
    res["review_id"] = review_id
    return ok(res)


@route("GET", r"/api/deliverables")
def api_deliverables(h, m, body):
    rows = db.query("SELECT * FROM deliverables ORDER BY created_at DESC")
    for r in rows:
        rv = db.query_one("SELECT verdict,score,created_at FROM reviews WHERE deliverable_id=? ORDER BY created_at DESC LIMIT 1", (r["id"],))
        r["verdict"] = rv["verdict"] if rv else None
        r["chars"] = len(r.get("content") or "")
    return ok({"deliverables": rows})


@route("GET", r"/api/deliverables/([\w]+)")
def api_deliverable_get(h, m, body):
    did = m.group(1)
    row = db.query_one("SELECT * FROM deliverables WHERE id=?", (did,))
    if not row:
        raise ApiError(404, "not_found", "交付物不存在")
    row["reviews"] = db.query("SELECT * FROM reviews WHERE deliverable_id=? ORDER BY created_at DESC", (did,))
    for r in row["reviews"]:
        try:
            r["findings"] = json.loads(r.get("findings") or "[]")
            r["stats"] = json.loads(r.get("stats") or "{}")
        except Exception:
            pass
    return ok(row)


@route("POST", r"/api/deliverables/([\w]+)/ship")
def api_deliverable_ship(h, m, body):
    did = m.group(1)
    row = db.query_one("SELECT * FROM deliverables WHERE id=?", (did,))
    if not row:
        raise ApiError(404, "not_found", "交付物不存在")
    db.execute("UPDATE deliverables SET status='shipped', updated_at=? WHERE id=?", (db.now(), did))
    db.log_activity("deliver", f"「{row['title']}」已签收", did)
    return ok({"id": did, "status": "shipped"})


@route("DELETE", r"/api/deliverables/([\w]+)")
def api_deliverable_delete(h, m, body):
    did = m.group(1)
    db.execute("DELETE FROM reviews WHERE deliverable_id=?", (did,))
    db.execute("DELETE FROM deliverables WHERE id=?", (did,))
    return ok({"deleted": did})


@route("GET", r"/api/reviews/([\w]+)")
def api_review_get(h, m, body):
    row = db.query_one("SELECT * FROM reviews WHERE id=?", (m.group(1),))
    if not row:
        raise ApiError(404, "not_found", "质检记录不存在")
    try:
        row["findings"] = json.loads(row.get("findings") or "[]")
        row["stats"] = json.loads(row.get("stats") or "{}")
    except Exception:
        pass
    return ok(row)


# ---------------------------------------------------------------- 台账
@route("GET", r"/api/ledger")
def api_ledger(h, m, body):
    rows = db.query("SELECT * FROM ledger ORDER BY created_at DESC")
    skills = {s["id"]: s["name"] for s in db.query("SELECT id,name FROM skills")}
    for r in rows:
        r["skill_name"] = skills.get(r.get("skill_id"), "")
    month = datetime.now().strftime("%Y-%m")
    month_rows = [r for r in rows if (r.get("created_at") or "").startswith(month)]
    by_tool: dict[str, int] = {}
    by_skill: dict[str, int] = {}
    for r in rows:
        mins = int(r.get("minutes_saved") or 0)
        by_tool[r.get("tool") or "未标注"] = by_tool.get(r.get("tool") or "未标注", 0) + mins
        if r.get("skill_name"):
            by_skill[r["skill_name"]] = by_skill.get(r["skill_name"], 0) + mins
    rework = sum(1 for r in rows if r.get("outcome") == "rework")
    rate = float(db.get_meta("hourly_rate", "150"))
    total = sum(int(r.get("minutes_saved") or 0) for r in rows)
    return ok({
        "rows": rows,
        "stats": {
            "month_minutes": sum(int(r.get("minutes_saved") or 0) for r in month_rows),
            "month_count": len(month_rows),
            "total_minutes": total,
            "total_hours": round(total / 60, 1),
            "money": round(total / 60 * rate),
            "hourly_rate": rate,
            "rework_rate": round(rework / len(rows) * 100) if rows else 0,
            "by_tool": sorted([{"name": k, "minutes": v} for k, v in by_tool.items()], key=lambda x: -x["minutes"]),
            "by_skill": sorted([{"name": k, "minutes": v} for k, v in by_skill.items()], key=lambda x: -x["minutes"])[:6],
        },
    })


@route("POST", r"/api/ledger")
def api_ledger_add(h, m, body):
    task = (body.get("task") or "").strip()
    if not task:
        raise ApiError(400, "missing", "任务名不能为空")
    lid = db.new_id("led")
    db.execute(
        "INSERT INTO ledger(id,task,tool,pack_id,skill_id,deliverable_id,minutes_saved,outcome,note,created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        (lid, task, body.get("tool") or "", body.get("pack_id"), body.get("skill_id"),
         body.get("deliverable_id"), int(body.get("minutes_saved") or 0),
         body.get("outcome") or "success", body.get("note") or "", db.now()),
    )
    if body.get("skill_id"):
        db.execute("UPDATE skills SET uses=uses+1 WHERE id=?", (body["skill_id"],))
    db.log_activity("ledger", f"记一笔：{task}，节省 {body.get('minutes_saved') or 0} 分钟", lid)
    return ok({"id": lid})


@route("DELETE", r"/api/ledger/([\w]+)")
def api_ledger_delete(h, m, body):
    lid = m.group(1)
    db.execute("DELETE FROM ledger WHERE id=?", (lid,))
    return ok({"deleted": lid})


@route("GET", r"/api/ledger/export")
def api_ledger_export(h, m, body):
    rows = db.query("SELECT * FROM ledger ORDER BY created_at DESC")
    return text_file(exporters.ledger_to_csv(rows), "底稿-工作台账.csv", "text/csv; charset=utf-8")


# ---------------------------------------------------------------- 交接包
@route("GET", r"/api/handoffs")
def api_handoffs(h, m, body):
    rows = db.query("SELECT * FROM handoffs ORDER BY created_at DESC")
    for r in rows:
        for f in ("item_ids", "deliverable_ids", "decisions", "todos"):
            try:
                r[f] = json.loads(r.get(f) or "[]")
            except Exception:
                r[f] = []
    return ok({"handoffs": rows})


@route("POST", r"/api/handoffs")
def api_handoff_create(h, m, body):
    title = (body.get("title") or "").strip()
    if not title:
        raise ApiError(400, "missing", "交接事项不能为空")
    hid = db.new_id("hof")
    db.execute(
        "INSERT INTO handoffs(id,title,to_whom,summary,item_ids,deliverable_ids,decisions,todos,created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?)",
        (hid, title, body.get("to_whom") or "", body.get("summary") or "",
         db.dumps(body.get("item_ids") or []), db.dumps(body.get("deliverable_ids") or []),
         db.dumps(body.get("decisions") or []), db.dumps(body.get("todos") or []), db.now()),
    )
    row = db.query_one("SELECT * FROM handoffs WHERE id=?", (hid,))
    md = _handoff_md(row)
    db.log_activity("handoff", f"生成交接包「{title}」", hid)
    return ok({"id": hid, "markdown": md, "handoff": _handoff_out(row)})


def _handoff_out(row: dict) -> dict:
    out = dict(row)
    for f in ("item_ids", "deliverable_ids", "decisions", "todos"):
        try:
            out[f] = json.loads(out.get(f) or "[]")
        except Exception:
            out[f] = []
    return out


def _handoff_md(row: dict) -> str:
    """交接文档一旦生成就固化，之后条目再改也不影响历史交接包。"""
    if row.get("markdown"):
        return row["markdown"]
    items = []
    ids = json.loads(row.get("item_ids") or "[]")
    if ids:
        marks = ",".join("?" * len(ids))
        items = db.query(f"SELECT * FROM items WHERE id IN ({marks})", tuple(ids))
    dids = json.loads(row.get("deliverable_ids") or "[]")
    dels = []
    if dids:
        marks = ",".join("?" * len(dids))
        dels = db.query(f"SELECT * FROM deliverables WHERE id IN ({marks})", tuple(dids))
    md = exporters.handoff_to_markdown(row, items, dels)
    if row.get("id"):
        db.execute("UPDATE handoffs SET markdown=? WHERE id=?", (md, row["id"]))
        row["markdown"] = md
    return md


@route("GET", r"/api/handoffs/([\w]+)")
def api_handoff_get(h, m, body):
    row = db.query_one("SELECT * FROM handoffs WHERE id=?", (m.group(1),))
    if not row:
        raise ApiError(404, "not_found", "交接包不存在")
    out = _handoff_out(row)
    out["markdown"] = _handoff_md(row)
    return ok(out)


@route("GET", r"/api/handoffs/([\w]+)/export")
def api_handoff_export(h, m, body):
    row = db.query_one("SELECT * FROM handoffs WHERE id=?", (m.group(1),))
    if not row:
        raise ApiError(404, "not_found", "交接包不存在")
    return text_file(_handoff_md(row), f"交接-{row['title']}.md")


@route("DELETE", r"/api/handoffs/([\w]+)")
def api_handoff_delete(h, m, body):
    hid = m.group(1)
    db.execute("DELETE FROM handoffs WHERE id=?", (hid,))
    return ok({"deleted": hid})


# ---------------------------------------------------------------- 搜索 / 活动
@route("GET", r"/api/search")
def api_search(h, m, body):
    q = (h.query.get("q") or "").strip()
    if not q:
        return ok({"items": [], "skills": [], "deliverables": [], "q": ""})
    kw = f"%{q}%"
    items = db.query("SELECT * FROM items WHERE title LIKE ? OR body LIKE ? OR tags LIKE ? ORDER BY pinned DESC, updated_at DESC LIMIT 20", (kw, kw, kw))
    skills = db.query("SELECT * FROM skills WHERE name LIKE ? OR when_to_use LIKE ? OR tags LIKE ? LIMIT 10", (kw, kw, kw))
    dels = db.query("SELECT id,title,dtype,status,last_score,created_at FROM deliverables WHERE title LIKE ? OR content LIKE ? LIMIT 10", (kw, kw))
    return ok({"items": [item_out(i) for i in items], "skills": [skill_out(s) for s in skills],
               "deliverables": dels, "q": q})


@route("GET", r"/api/activity")
def api_activity(h, m, body):
    return ok({"activity": db.query("SELECT * FROM activity ORDER BY id DESC LIMIT 40")})


# ---------------------------------------------------------------- 设置
@route("GET", r"/api/settings")
def api_settings_get(h, m, body):
    return ok({
        "hourly_rate": int(float(db.get_meta("hourly_rate", "150"))),
        "owner": db.get_meta("owner", ""),
    })


@route("POST", r"/api/settings")
def api_settings_set(h, m, body):
    if "hourly_rate" in body:
        try:
            rate = int(float(body["hourly_rate"]))
        except (TypeError, ValueError):
            raise ApiError(400, "bad_rate", "时薪必须是数字")
        if rate < 0 or rate > 100000:
            raise ApiError(400, "bad_rate", "时薪超出合理范围")
        db.set_meta("hourly_rate", str(rate))
    if "owner" in body:
        db.set_meta("owner", str(body["owner"])[:40])
    return ok({"hourly_rate": int(float(db.get_meta("hourly_rate", "150")))})


# ---------------------------------------------------------------- 备份 / 恢复
@route("GET", r"/api/backup")
def api_backup(h, m, body):
    conn = db.connect()
    try:
        data = exporters.backup_dict(conn)
    finally:
        conn.close()
    if h.query.get("download"):
        return text_file(json.dumps(data, ensure_ascii=False, indent=2),
                         f"底稿备份-{datetime.now().strftime('%Y%m%d-%H%M')}.json",
                         "application/json; charset=utf-8")
    return ok(data)


@route("POST", r"/api/restore")
def api_restore(h, m, body):
    if (body.get("confirm") or "") != "RESTORE":
        raise ApiError(400, "confirm_required", "恢复会覆盖现有全部数据，需要在 confirm 字段传入 RESTORE")
    payload = body.get("payload") or {}
    tables = payload.get("tables") or {}
    if not isinstance(tables, dict) or "items" not in tables:
        raise ApiError(400, "bad_payload", "备份文件格式不正确")
    conn = db.connect()
    try:
        cur = conn.cursor()
        for t in reversed(exporters.BACKUP_TABLES):
            cur.execute(f"DELETE FROM {t}")
        for t, rows in tables.items():
            if t not in exporters.BACKUP_TABLES or not rows:
                continue
            cols = list(rows[0].keys())
            placeholders = ",".join("?" * len(cols))
            sql = f"INSERT INTO {t}({','.join(cols)}) VALUES({placeholders})"
            for r in rows:
                cur.execute(sql, tuple(r.get(c) for c in cols))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise ApiError(400, "restore_failed", f"恢复失败：{e}")
    finally:
        conn.close()
    db.log_activity("system", "从备份恢复数据", "")
    return ok({"restored": True, "tables": list(tables.keys())})


# ---------------------------------------------------------------- HTTP Handler
class Handler(BaseHTTPRequestHandler):
    server_version = "BaseDraft/0.1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 简化日志
        sys.stdout.write("  %s %s\n" % (self.command, self.path))

    def _local_request(self) -> bool:
        """只接受本机 Host / Origin，挡住 DNS rebinding 与跨站请求。"""
        port = getattr(self.server, "port", 0)
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        if port == 80:
            hosts |= {"127.0.0.1", "localhost", "[::1]"}
        if (self.headers.get("Host") or "").strip().lower() not in hosts:
            return False
        origin = (self.headers.get("Origin") or "").strip().rstrip("/").lower()
        if origin:
            origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}", f"http://[::1]:{port}"}
            if port == 80:
                origins |= {"http://127.0.0.1", "http://localhost", "http://[::1]"}
            if origin not in origins:
                return False
        return True

    # ---- 解析
    def _parse(self):
        parsed = urllib.parse.urlparse(self.path)
        self.path_only = parsed.path
        self.query = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        self.body = {}
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ApiError(413, "too_large", "请求体过大")
        if length:
            raw = self.rfile.read(length)
            ctype = self.headers.get("Content-Type") or ""
            if "application/json" in ctype or raw.strip().startswith(b"{"):
                try:
                    self.body = json.loads(raw.decode("utf-8"))
                except Exception:
                    raise ApiError(400, "bad_json", "请求体不是合法 JSON")

    def _send(self, resp: Resp):
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.ctype)
        self.send_header("Content-Length", str(len(resp.body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for k, v in resp.headers.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(resp.body)

    def _dispatch(self, method: str):
        if not self._local_request():
            self._send(fail(403, "forbidden", "只允许从本机访问"))
            return
        try:
            self._parse()
        except ApiError as e:
            self._send(fail(e.status, e.code, e.message))
            return
        path = self.path_only
        if not path.startswith("/api/"):
            self._serve_static(path)
            return
        for m_method, rx, fn in ROUTES:
            if m_method != method:
                continue
            m = rx.match(path)
            if m:
                try:
                    self._send(fn(self, m, self.body))
                except ApiError as e:
                    self._send(fail(e.status, e.code, e.message))
                except Exception as e:  # noqa: BLE001
                    traceback.print_exc()
                    self._send(fail(500, "internal", f"服务内部错误：{type(e).__name__}"))
                return
        self._send(fail(404, "not_found", f"接口不存在：{method} {path}"))

    # ---- 静态文件
    def _serve_static(self, path: str):
        if path in ("/", ""):
            path = "/index.html"
        rel = urllib.parse.unquote(path.lstrip("/"))
        full = os.path.normpath(os.path.join(APP_DIR, rel))
        if not full.startswith(os.path.normpath(APP_DIR)):
            self._send(fail(403, "forbidden", "禁止访问"))
            return
        if not os.path.isfile(full):
            if "." not in rel:
                full = os.path.join(APP_DIR, "index.html")
            else:
                self._send(fail(404, "not_found", "文件不存在"))
                return
        ctype, _ = mimetypes.guess_type(full)
        if full.endswith(".js"):
            ctype = "text/javascript; charset=utf-8"
        elif full.endswith(".css"):
            ctype = "text/css; charset=utf-8"
        elif full.endswith(".html"):
            ctype = "text/html; charset=utf-8"
        elif full.endswith(".svg"):
            ctype = "image/svg+xml"
        ctype = ctype or "application/octet-stream"
        try:
            with open(full, "rb") as f:
                data = f.read()
            self._send(Resp(data, ctype=ctype))
        except Exception:
            self._send(fail(500, "read_error", "文件读取失败"))

    def do_GET(self):
        self._dispatch("GET")

    def do_HEAD(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")


class LocalHTTPServer(ThreadingHTTPServer):
    """Bind without HTTPServer.server_bind's reverse-DNS lookup.

    socket.getfqdn("127.0.0.1") can block for tens of seconds on some
    networks (notably macOS runners).  The UI only needs a loopback name.
    """

    daemon_threads = True

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = host
        self.server_port = port


def find_port(preferred: int) -> int:
    for p in range(preferred, preferred + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise SystemExit("找不到可用端口")


def already_running() -> int | None:
    """读 port.txt 并探活；确认是本产品才返回端口，避免误判别人的服务。"""
    path = os.path.join(db.DATA_DIR, "port.txt")
    try:
        with open(path, encoding="utf-8") as f:
            port = int(f.read().strip())
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                f"http://127.0.0.1:{port}/api/health", timeout=1.2) as r:
            payload = json.loads(r.read().decode("utf-8"))
        if payload.get("ok") and (payload.get("data") or {}).get("app") == db.APP_NAME:
            return port
    except Exception:
        return None
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="BaseDraft local server")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--reset", action="store_true", help="wipe and rebuild the database (destructive)")
    args = ap.parse_args()

    if args.reset:
        for suffix in ("", "-wal", "-shm"):
            p = db.DB_PATH + suffix
            if os.path.exists(p):
                os.remove(p)

    # 防止重复双击开出多个实例、互相覆盖 pid/port
    if not args.reset and args.port == 8770:
        live = already_running()
        if live:
            url = f"http://127.0.0.1:{live}/"
            print(f"  BaseDraft is already running: {url}")
            if not args.no_browser:
                webbrowser.open(url)
            return

    db.init_db()
    port = find_port(args.port)

    httpd = LocalHTTPServer(("127.0.0.1", port), Handler)
    httpd.port = port  # type: ignore[attr-defined]

    os.makedirs(db.DATA_DIR, exist_ok=True)
    with open(os.path.join(db.DATA_DIR, "port.txt"), "w", encoding="utf-8") as f:
        f.write(str(port))
    with open(os.path.join(db.DATA_DIR, "server.pid"), "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    url = f"http://127.0.0.1:{port}/"
    print("")
    print("  ┌──────────────────────────────────────────┐")
    print("  │  BaseDraft                               │")
    print("  │  Context and delivery governance for AI  │")
    print("  └──────────────────────────────────────────┘")
    print(f"   Address: {url}")
    print(f"   Database: {db.DB_PATH}")
    print("   Close this window or press Ctrl+C to quit")
    print("")
    if not args.no_browser:
        threading.Timer(0.9, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    finally:
        httpd.server_close()
        pid_path = os.path.join(db.DATA_DIR, "server.pid")
        try:
            with open(pid_path, encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(pid_path)
        except Exception:
            pass


if __name__ == "__main__":
    main()
