#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 上下文编译器
把一屋子零散条目，编译成一段任何 AI 都吃得下、且不超预算的开场白。
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

from engine.tokens import count_tokens, first_sentence, truncate_to_tokens

PURPOSES = {
    "proposal": {"label": "写方案", "hint": "请先复述你对以上背景的理解（不超过 5 条），等我确认后再动笔写方案。"},
    "copy": {"label": "写文案", "hint": "请先给 3 个不同角度的标题或开头，不要直接写全文。"},
    "analysis": {"label": "做分析", "hint": "请先列出你的分析框架和数据缺口，等我确认后再展开。"},
    "meeting": {"label": "开会/沟通", "hint": "请基于以上背景，列出 5 个我这次必须问清楚的问题。"},
    "email": {"label": "回邮件", "hint": "请先判断这封邮件该不该发、发给谁，再起草正文。"},
    "general": {"label": "通用", "hint": "请阅读以上背景，然后等我下达具体任务。"},
}

TARGETS = {
    "generic": {"label": "通用（任何 AI）"},
    "claude": {"label": "Claude / CLAUDE.md"},
    "chatgpt": {"label": "ChatGPT 自定义指令"},
    "doubao": {"label": "豆包"},
    "workbuddy": {"label": "WorkBuddy / 桌面 Agent"},
}

# 目的 × 条目类型的相关度
TYPE_WEIGHT = {
    "proposal": {"identity": 0, "company": 1, "project": 2, "style": 1, "fact": 2, "decision": 2, "glossary": 1, "person": 1},
    "copy":     {"identity": 0, "company": 1, "project": 2, "style": 2, "fact": 2, "decision": 0, "glossary": 1, "person": 0},
    "analysis": {"identity": 0, "company": 1, "project": 2, "style": 0, "fact": 2, "decision": 1, "glossary": 2, "person": 0},
    "meeting":  {"identity": 1, "company": 1, "project": 2, "style": 0, "fact": 1, "decision": 2, "glossary": 1, "person": 2},
    "email":    {"identity": 1, "company": 1, "project": 1, "style": 2, "fact": 1, "decision": 1, "glossary": 0, "person": 1},
    "general":  {"identity": 1, "company": 1, "project": 1, "style": 1, "fact": 1, "decision": 1, "glossary": 1, "person": 1},
}

SECTION_ORDER = ["identity", "company", "project", "fact", "decision", "style", "glossary", "person"]
SECTION_TITLE = {
    "identity": "关于我",
    "company": "我所在的组织",
    "project": "当前项目",
    "fact": "必须遵守的事实与口径",
    "decision": "已定的决策（不要推翻）",
    "style": "表达风格",
    "glossary": "术语表（请严格使用以下写法）",
    "person": "相关人物",
}
KIND_LABEL = {
    "identity": "身份", "company": "组织", "project": "项目", "style": "风格",
    "fact": "事实", "decision": "决策", "glossary": "术语", "person": "人物",
}
SCOPE_RANK = {"personal": 0, "team": 1, "org": 2}
SENS_RANK = {"public": 0, "internal": 1, "confidential": 2, "secret": 3}


def _freshness(updated_at: str) -> float:
    try:
        d = datetime.strptime((updated_at or "")[:19], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return 0.0
    days = (datetime.now() - d).days
    if days <= 30:
        return 1.0
    if days <= 90:
        return 0.3
    if days <= 180:
        return -0.2
    return -1.0


def score_item(item: dict, purpose: str) -> float:
    w = TYPE_WEIGHT.get(purpose, TYPE_WEIGHT["general"]).get(item.get("kind"), 1)
    s = 3.0 * w
    s += 1.2 * (int(item.get("priority", 3)) - 3)
    s += 1.5 * int(item.get("pinned", 0) or 0)
    s += 1.0 * (int(item.get("confidence", 80)) - 70) / 30
    s += 0.8 * _freshness(item.get("updated_at", ""))
    s += 0.6 * min(int(item.get("use_count", 0)) / 10, 1.0)
    return round(s, 3)


def _render_item(item: dict) -> str:
    body = (item.get("body") or "").strip()
    title = item.get("title") or "未命名"
    if item.get("kind") == "glossary":
        return f"- {body.splitlines()[0] if body else title}"
    lines = body.splitlines()
    if not lines:
        return f"- **{title}**"
    if len(lines) == 1:
        return f"- **{title}**：{lines[0].strip()}"
    head = lines[0].strip()
    rest = [ln.rstrip() for ln in lines[1:] if ln.strip()]
    out = [f"- **{title}**：{head}"]
    out += [f"  {ln}" for ln in rest]
    return "\n".join(out)


def _render_summary(item: dict) -> str:
    title = item.get("title") or "未命名"
    s = first_sentence(item.get("body") or "", 70)
    return f"- **{title}**（摘要）：{s}"


def _tags_of(item: dict) -> set[str]:
    raw = str(item.get("tags") or "").replace("，", ",")
    return {t.strip() for t in raw.split(",") if t.strip()}


def compile_pack(items: list[dict], purpose: str = "general", target: str = "generic",
                 token_budget: int = 4000, scope: str = "personal",
                 include_ids: list[str] | None = None,
                 exclude_ids: list[str] | None = None,
                 allow_confidential: bool = True,
                 project_id: str | None = None) -> dict:
    purpose = purpose if purpose in PURPOSES else "general"
    target = target if target in TARGETS else "generic"
    include_ids = set(include_ids or [])
    exclude_ids = set(exclude_ids or [])
    max_scope = SCOPE_RANK.get(scope, 0)
    today = datetime.now().strftime("%Y-%m-%d")

    project = next((i for i in items if i.get("id") == project_id), None)
    project_tags = _tags_of(project) if project else set()
    if project:
        include_ids.add(project["id"])

    cands, dropped = [], []
    for it in items:
        iid = it.get("id")
        if iid in exclude_ids:
            dropped.append({"id": iid, "title": it.get("title"), "reason": "手动排除"})
            continue
        status = it.get("status", "active")
        expired = bool(it.get("valid_to") and it["valid_to"] < today)
        if iid not in include_ids:
            if status != "active":
                dropped.append({"id": iid, "title": it.get("title"), "reason": "非生效状态"})
                continue
            if expired:
                dropped.append({"id": iid, "title": it.get("title"), "reason": "已过期"})
                continue
            if SCOPE_RANK.get(it.get("scope", "personal"), 0) > max_scope:
                dropped.append({"id": iid, "title": it.get("title"), "reason": "超出所选范围"})
                continue
            sens = it.get("sensitivity", "internal")
            if sens == "secret" or (sens == "confidential" and not allow_confidential):
                dropped.append({"id": iid, "title": it.get("title"), "reason": "敏感级限制"})
                continue
            # 选了项目后：属于别的客户的条目直接排除，避免张冠李戴
            if project_tags and iid != project["id"]:
                other_clients = {t for t in _tags_of(it) if t.startswith("客户")}
                if other_clients and not (other_clients & project_tags):
                    dropped.append({"id": iid, "title": it.get("title"), "reason": "与所选项目无关"})
                    continue
        cands.append(it)

    scored = []
    for it in cands:
        sc = score_item(it, purpose)
        if project_tags and (_tags_of(it) & project_tags):
            sc += 6.0
        scored.append((sc, it))
    scored.sort(key=lambda x: -x[0])

    reserve = max(160, int(token_budget * 0.08))
    usable = max(200, token_budget - reserve)
    used = 0
    selected: list[dict] = []
    sections: dict[str, list[str]] = {k: [] for k in SECTION_ORDER}

    header = _header(target, purpose)
    used += count_tokens(header)
    footer = _footer(target, purpose)
    used += count_tokens(footer)

    for sc, it in scored:
        full = _render_item(it)
        cost = count_tokens(full)
        if used + cost <= usable:
            sections.setdefault(it.get("kind", "fact"), []).append(full)
            used += cost
            selected.append({"id": it["id"], "title": it.get("title"), "mode": "full",
                             "score": sc, "tokens": cost, "kind": it.get("kind")})
        else:
            summ = _render_summary(it)
            scost = count_tokens(summ)
            if used + scost <= usable:
                sections.setdefault(it.get("kind", "fact"), []).append(summ)
                used += scost
                selected.append({"id": it["id"], "title": it.get("title"), "mode": "summary",
                                 "score": sc, "tokens": scost, "kind": it.get("kind")})
            else:
                dropped.append({"id": it["id"], "title": it.get("title"), "reason": "超出 token 预算"})

    # 组装
    parts = [header]
    sec_titles = _section_titles(target)
    for kind in SECTION_ORDER:
        block = sections.get(kind) or []
        if not block:
            continue
        parts.append(sec_titles.get(kind, SECTION_TITLE[kind]))
        parts.append("\n".join(block))
    parts.append(footer)
    text = "\n\n".join(p.strip() for p in parts if p.strip())

    if count_tokens(text) > token_budget:
        text = truncate_to_tokens(text, token_budget)

    return {
        "text": text,
        "tokens_used": count_tokens(text),
        "token_budget": token_budget,
        "selected": selected,
        "selected_ids": [s["id"] for s in selected],
        "dropped": dropped[:40],
        "purpose": purpose,
        "target": target,
        "scope": scope,
        "project": ({"id": project["id"], "title": project.get("title")} if project else None),
        "coverage": {k: len(v) for k, v in sections.items() if v},
        "stats": {
            "candidates": len(items),
            "considered": len(cands),
            "selected": len(selected),
            "full": sum(1 for s in selected if s["mode"] == "full"),
            "summary": sum(1 for s in selected if s["mode"] == "summary"),
        },
    }


def _header(target: str, purpose: str) -> str:
    label = PURPOSES[purpose]["label"]
    if target == "claude":
        return ("# 项目背景（CLAUDE.md）\n\n"
                "> 本文件由「底稿 BaseDraft」编译生成，用于让我快速进入你的工作上下文。\n"
                "> 请把以下内容当作长期有效的事实与约束，而不是一次性提示。")
    if target == "chatgpt":
        return ("以下是我的长期背景与工作口径。请在后续所有回答中始终遵守，"
                "不要重复向我确认已经写在这里的信息。")
    if target == "doubao":
        return "【背景资料】请先读完以下内容，再按我的要求做事。"
    if target == "workbuddy":
        return ("【工作上下文】以下是本任务的背景、事实与禁区。执行前请先对齐，"
                "与以下事实冲突的内容一律以以下内容为准。")
    return f"以下是我的背景资料。我这次要做的是：{label}。"


def _footer(target: str, purpose: str) -> str:
    hint = PURPOSES[purpose]["hint"]
    constraint = ("【约束】凡与以上事实冲突的内容，以以上事实为准；"
                  "不确定的信息请直接问我，不要编造。引用数据请标注来源与年份。")
    if target == "claude":
        return f"## 本次任务\n\n{hint}\n\n{constraint}"
    return f"【本次任务】\n{hint}\n\n{constraint}"


def _section_titles(target: str) -> dict:
    if target == "claude":
        return {k: "## " + v for k, v in SECTION_TITLE.items()}
    return {k: "【" + v + "】" for k, v in SECTION_TITLE.items()}


def item_preview(item: dict) -> dict:
    """给 UI 用的轻量对象"""
    return {
        "id": item.get("id"),
        "kind": item.get("kind"),
        "kind_label": KIND_LABEL.get(item.get("kind"), item.get("kind")),
        "title": item.get("title"),
        "excerpt": first_sentence(item.get("body") or "", 80),
        "sensitivity": item.get("sensitivity"),
        "priority": item.get("priority"),
        "pinned": item.get("pinned"),
        "tokens": count_tokens(_render_item(item)),
        "score": score_item(item, "general"),
    }
