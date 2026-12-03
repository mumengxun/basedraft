#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 BaseDraft · MCP 服务（stdio）
让 Claude Desktop / Claude Code / Cursor 等直接读取你的上下文、技能，并调用质检引擎。
零依赖，纯标准库。协议：JSON-RPC 2.0，逐行传输（兼容 Content-Length 头）。
"""
from __future__ import annotations

import json
import sys
import traceback
from typing import Any

import db
from engine.compiler import compile_pack
from engine.review import analyze

SERVER_NAME = "basedraft"
SERVER_VERSION = "0.1.0"
PROTOCOL = "2024-11-05"

TOOLS = [
    {
        "name": "search_context",
        "description": "在用户的「底稿」上下文库里搜索条目（身份、组织、项目、事实、决策、风格、术语、人物）。写任何涉及用户背景的内容前，先调用它。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "关键词，如「青禾 加盟」「我的写作风格」"},
                "kind": {"type": "string", "description": "可选，限定类型：identity/company/project/fact/decision/style/glossary/person"},
                "limit": {"type": "integer", "description": "返回条数，默认 8"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_context_pack",
        "description": "获取一段已经按目的和 token 预算编译好的上下文包，可直接作为工作背景。适合在开始一个任务前调用一次。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "purpose": {"type": "string", "enum": ["proposal", "copy", "analysis", "meeting", "email", "general"],
                            "description": "任务目的：写方案/写文案/做分析/开会/回邮件/通用"},
                "target": {"type": "string", "enum": ["generic", "claude", "chatgpt", "doubao", "workbuddy"]},
                "token_budget": {"type": "integer", "description": "token 预算，默认 3000"},
                "scope": {"type": "string", "enum": ["personal", "team", "org"]},
            },
            "required": ["purpose"],
        },
    },
    {
        "name": "list_skills",
        "description": "列出用户沉淀的技能卡（可复用的工作方法）。当任务看起来有成熟套路时，先查有没有对应技能。",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "可选关键词"}},
        },
    },
    {
        "name": "get_skill",
        "description": "按名称或 ID 取一张技能卡的完整内容（何时使用 + 具体步骤 + 示例）。",
        "inputSchema": {
            "type": "object",
            "properties": {"name_or_id": {"type": "string"}},
            "required": ["name_or_id"],
        },
    },
    {
        "name": "check_deliverable",
        "description": "把一段准备交付的稿子送进底稿质检引擎，返回结论、分数与逐条问题。生成长文之后、交给用户之前调用它做自检。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "待检查的全文"},
                "title": {"type": "string"},
                "dtype": {"type": "string", "enum": ["doc", "ppt", "sheet", "email", "copy", "script", "other"]},
            },
            "required": ["content"],
        },
    },
]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def rpc_result(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def rpc_error(id_, code, message):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def text_result(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}]}


# ---------------------------------------------------------------- 工具实现
def tool_search_context(args: dict) -> str:
    q = (args.get("query") or "").strip()
    kind = args.get("kind")
    limit = int(args.get("limit") or 8)
    sql = "SELECT * FROM items WHERE status='active'"
    params: list[Any] = []
    if kind:
        sql += " AND kind=?"
        params.append(kind)
    if q:
        sql += " AND (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
        kw = f"%{q}%"
        params += [kw, kw, kw]
    sql += " ORDER BY pinned DESC, priority DESC, updated_at DESC LIMIT ?"
    params.append(max(1, min(30, limit)))
    rows = db.query(sql, tuple(params))
    if not rows:
        return f"没有找到与「{q}」相关的上下文条目。"
    out = [f"找到 {len(rows)} 条："]
    for r in rows:
        out.append(f"\n## [{r['kind']}] {r['title']}\n{r['body']}\n（敏感级：{r['sensitivity']}｜更新：{r['updated_at']}）")
    return "\n".join(out)


def tool_get_context_pack(args: dict) -> str:
    items = db.query("SELECT * FROM items")
    res = compile_pack(
        items=items,
        purpose=args.get("purpose") or "general",
        target=args.get("target") or "claude",
        token_budget=int(args.get("token_budget") or 3000),
        scope=args.get("scope") or "personal",
    )
    return res["text"] + f"\n\n---\n（已用 {res['tokens_used']} tokens，包含 {res['stats']['selected']} 条上下文）"


def tool_list_skills(args: dict) -> str:
    q = (args.get("query") or "").strip()
    sql = "SELECT * FROM skills WHERE status='active'"
    params: list[Any] = []
    if q:
        sql += " AND (name LIKE ? OR when_to_use LIKE ? OR tags LIKE ?)"
        kw = f"%{q}%"
        params += [kw, kw, kw]
    sql += " ORDER BY rating DESC, uses DESC LIMIT 30"
    rows = db.query(sql, tuple(params))
    if not rows:
        return "还没有技能卡。"
    return "\n".join(f"- {r['name']}（v{r['version']}，用过 {r['uses']} 次）：{r['when_to_use']}" for r in rows)


def tool_get_skill(args: dict) -> str:
    key = (args.get("name_or_id") or "").strip()
    row = db.query_one("SELECT * FROM skills WHERE id=? OR name=?", (key, key))
    if not row:
        rows = db.query("SELECT * FROM skills WHERE name LIKE ? LIMIT 1", (f"%{key}%",))
        row = rows[0] if rows else None
    if not row:
        return f"没有找到技能「{key}」。可以先 list_skills 看看有哪些。"
    try:
        examples = json.loads(row.get("examples") or "[]")
    except Exception:
        examples = []
    parts = [f"# {row['name']}（v{row['version']}）", f"\n## 何时使用\n{row['when_to_use']}", f"\n## 怎么做\n{row['body']}"]
    if examples:
        parts.append("\n## 示例")
        for ex in examples:
            parts.append(f"输入：{ex.get('input', '')}\n输出：{ex.get('output', '')}")
    return "\n".join(parts)


def tool_check_deliverable(args: dict) -> str:
    content = args.get("content") or ""
    if not content.strip():
        return "内容为空，无法检查。"
    items = db.query("SELECT * FROM items")
    rules = db.query("SELECT * FROM rules WHERE enabled=1")
    res = analyze(content, items=items, rules=rules, dtype=args.get("dtype") or "doc")
    lines = [f"结论：{res['verdict']}｜{res['score']} 分｜{res['summary']}", ""]
    if not res["findings"]:
        lines.append("没有发现问题。")
    for f in res["findings"][:30]:
        lines.append(f"- [{f['severity']}] {f['rule_name']}（第 {f['line']} 行）：{f['message']}\n  原文：{f['evidence']}\n  改法：{f['suggestion']}")
    lines.append("\n## 建议交给人类复核的提示词\n" + res["semantic_prompt"][:1200])
    return "\n".join(lines)


HANDLERS = {
    "search_context": tool_search_context,
    "get_context_pack": tool_get_context_pack,
    "list_skills": tool_list_skills,
    "get_skill": tool_get_skill,
    "check_deliverable": tool_check_deliverable,
}


# ---------------------------------------------------------------- 协议
def handle(msg: dict) -> dict | None:
    method = msg.get("method")
    id_ = msg.get("id")
    is_notification = "id" not in msg

    if method == "initialize":
        return rpc_result(id_, {
            "protocolVersion": msg.get("params", {}).get("protocolVersion") or PROTOCOL,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })

    if method in ("notifications/initialized", "initialized"):
        return None

    if method == "ping":
        return rpc_result(id_, {})

    if method == "tools/list":
        return rpc_result(id_, {"tools": TOOLS})

    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        fn = HANDLERS.get(name)
        if not fn:
            return rpc_error(id_, -32601, f"未知工具：{name}")
        try:
            text = fn(args)
            return rpc_result(id_, text_result(text))
        except Exception as e:  # noqa: BLE001
            log(traceback.format_exc())
            return rpc_error(id_, -32000, f"工具执行失败：{type(e).__name__}: {e}")

    if method in ("resources/list",):
        return rpc_result(id_, {"resources": []})

    if method in ("prompts/list",):
        return rpc_result(id_, {"prompts": []})

    if is_notification:
        return None
    return rpc_error(id_, -32601, f"未实现的方法：{method}")


def read_message(stream):
    """逐行 JSON；同时兼容 Content-Length 头。"""
    line = stream.readline()
    if not line:
        return None
    line = line.decode("utf-8").strip()
    if not line:
        return None
    if line.lower().startswith("content-length:"):
        try:
            length = int(line.split(":", 1)[1].strip())
        except ValueError:
            return None
        # 读完剩余头
        while True:
            h = stream.readline()
            if not h or h.strip() == b"":
                break
        body = stream.read(length)
        return json.loads(body.decode("utf-8"))
    return json.loads(line)


def main():
    db.init_db()
    log(f"[basedraft] MCP server started · db={db.DB_PATH}")
    out = sys.stdout.buffer
    while True:
        try:
            msg = read_message(sys.stdin.buffer)
        except Exception:
            break
        if msg is None:
            break
        try:
            resp = handle(msg)
        except Exception as e:  # noqa: BLE001
            log(traceback.format_exc())
            resp = rpc_error(msg.get("id"), -32603, f"内部错误：{e}")
        if resp is not None:
            data = json.dumps(resp, ensure_ascii=False).encode("utf-8") + b"\n"
            out.write(data)
            out.flush()


if __name__ == "__main__":
    main()
