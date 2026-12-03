#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 导出器
把资产变成别的工具能直接吃的东西：Agent Skills 标准、通用提示词、交接文档、CSV、全量备份。
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime

from db import dumps

KIND_LABEL = {
    "identity": "身份", "company": "组织", "project": "项目", "style": "风格",
    "fact": "事实", "decision": "决策", "glossary": "术语", "person": "人物",
}
SENS_LABEL = {"public": "公开", "internal": "内部", "confidential": "机密", "secret": "绝密"}
VERDICT_LABEL = {"pass": "可交付", "review": "需复核", "block": "不可交付"}
DTYPE_LABEL = {"doc": "文档", "ppt": "演示文稿", "sheet": "表格", "email": "邮件",
               "copy": "文案", "script": "口播稿", "other": "稿件"}


def _yaml_str(s: str) -> str:
    s = (s or "").replace("\n", " ").strip()
    if not s:
        return '""'
    if re.search(r"[:#\[\]{}&*!|>'\"%@`]", s) or s.startswith(("-", "?", " ")):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def _slug(skill: dict) -> str:
    raw = (skill.get("slug") or "").strip().lower()
    if raw:
        raw = re.sub(r"[^a-z0-9-]+", "-", raw).strip("-")
        raw = re.sub(r"-{2,}", "-", raw)
        if raw:
            return raw[:64]
    return "skill-" + (skill.get("id") or "x")[-6:]


# ---------------------------------------------------------------- 技能导出
def skill_to_agent_skills(skill: dict) -> str:
    """Agent Skills 开放标准格式（SKILL.md + YAML frontmatter）"""
    name = _slug(skill)
    desc = (skill.get("when_to_use") or "").strip() or (skill.get("name") or "")
    lines = [
        "---",
        f"name: {_yaml_str(name)}",
        f"description: {_yaml_str(desc[:900])}",
        f"version: {skill.get('version', 1)}",
        "---",
        "",
        f"# {skill.get('name', '未命名技能')}",
        "",
    ]
    if skill.get("tags"):
        lines.append("> 标签：" + "、".join(t for t in str(skill["tags"]).replace("，", ",").split(",") if t.strip()))
        lines.append("")
    lines.append("## 何时使用")
    lines.append("")
    lines.append((skill.get("when_to_use") or "").strip() or "（未填写）")
    lines.append("")
    lines.append("## 怎么做")
    lines.append("")
    lines.append((skill.get("body") or "").strip() or "（未填写）")
    lines.append("")

    try:
        examples = json.loads(skill.get("examples") or "[]")
    except Exception:
        examples = []
    if examples:
        lines.append("## 示例")
        lines.append("")
        for i, ex in enumerate(examples, 1):
            lines.append(f"### 示例 {i}")
            lines.append("")
            lines.append("**输入**")
            lines.append("")
            lines.append("```")
            lines.append(str(ex.get("input", "")).strip())
            lines.append("```")
            lines.append("")
            lines.append("**输出**")
            lines.append("")
            lines.append("```")
            lines.append(str(ex.get("output", "")).strip())
            lines.append("```")
            lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"> 由「底稿 BaseDraft」导出 · {datetime.now().strftime('%Y-%m-%d')} · v{skill.get('version', 1)}")
    return "\n".join(lines)


def skill_to_prompt(skill: dict) -> str:
    parts = [
        f"【技能：{skill.get('name')}】",
        "",
        "什么时候用：",
        (skill.get("when_to_use") or "").strip(),
        "",
        "怎么做：",
        (skill.get("body") or "").strip(),
    ]
    try:
        examples = json.loads(skill.get("examples") or "[]")
    except Exception:
        examples = []
    if examples:
        parts += ["", "参考示例："]
        for ex in examples[:2]:
            parts += [f"输入：{ex.get('input', '')}", f"输出：{ex.get('output', '')}", ""]
    return "\n".join(parts).strip()


def skill_to_json(skill: dict) -> str:
    return json.dumps(skill, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 交接包
def handoff_to_markdown(h: dict, items: list[dict], deliverables: list[dict]) -> str:
    now = (h.get("created_at") or "")[:10] or datetime.now().strftime("%Y-%m-%d")
    L: list[str] = []
    L.append(f"# 交接：{h.get('title') or '未命名事项'}")
    L.append("")
    L.append(f"- **交接给**：{h.get('to_whom') or '—'}")
    L.append(f"- **生成时间**：{now}")
    L.append(f"- **由**：「底稿 BaseDraft」自动整理")
    L.append("")
    L.append("## 一句话现状")
    L.append("")
    L.append((h.get("summary") or "（未填写）").strip())
    L.append("")

    by_kind: dict[str, list[dict]] = {}
    for it in items:
        by_kind.setdefault(it.get("kind", "fact"), []).append(it)

    if by_kind.get("project") or by_kind.get("company"):
        L.append("## 背景与目标")
        L.append("")
        for it in by_kind.get("project", []) + by_kind.get("company", []):
            L.append(f"### {it.get('title')}")
            L.append("")
            L.append((it.get("body") or "").strip())
            L.append("")

    L.append("## 关键事实（接手前必须知道）")
    L.append("")
    if by_kind.get("fact"):
        for it in by_kind["fact"]:
            L.append(f"- **{it.get('title')}**：{(it.get('body') or '').strip().splitlines()[0] if (it.get('body') or '').strip() else ''}")
    else:
        L.append("- 本次交接没有勾选事实条目。接手前请先向交接人确认关键数字与口径。")
    L.append("")

    if by_kind.get("person"):
        L.append("## 相关人物")
        L.append("")
        for it in by_kind["person"]:
            L.append(f"- **{it.get('title')}**：{(it.get('body') or '').strip().splitlines()[0] if (it.get('body') or '').strip() else ''}")
        L.append("")

    decisions = h.get("decisions") or []
    if isinstance(decisions, str):
        try:
            decisions = json.loads(decisions)
        except Exception:
            decisions = [decisions]
    L.append("## 已做的决策与理由")
    L.append("")
    if decisions:
        for d in decisions:
            L.append(f"- {str(d).strip()}")
    else:
        L.append("- （未填写）")
    L.append("")

    if by_kind.get("decision"):
        L.append("### 来自上下文库的决策记录")
        L.append("")
        for it in by_kind["decision"]:
            L.append(f"- **{it.get('title')}**：{(it.get('body') or '').strip()}")
        L.append("")

    L.append("## 产出物清单")
    L.append("")
    if deliverables:
        for d in deliverables:
            L.append(f"- **{d.get('title')}**（{DTYPE_LABEL.get(d.get('dtype'), '稿件')}，"
                     f"{VERDICT_LABEL.get(d.get('status'), d.get('status'))}，质检 {d.get('last_score') or '—'} 分）")
    else:
        L.append("- （暂无）")
    L.append("")

    todos = h.get("todos") or []
    if isinstance(todos, str):
        try:
            todos = json.loads(todos)
        except Exception:
            todos = [todos]
    L.append("## 待办与下一步")
    L.append("")
    if todos:
        for i, t in enumerate(todos, 1):
            L.append(f"{i}. {str(t).strip()}")
    else:
        L.append("1. （未填写）")
    L.append("")

    if by_kind.get("glossary"):
        L.append("## 术语（别写错）")
        L.append("")
        for it in by_kind["glossary"]:
            body = (it.get("body") or "").strip().splitlines()
            L.append(f"- {body[0] if body else it.get('title')}")
        L.append("")

    L.append("## 禁区与注意事项")
    L.append("")
    forbidden = [it for it in items if "禁区" in (it.get("tags") or "") or it.get("kind") == "constraint"]
    if forbidden:
        for it in forbidden:
            L.append(f"- **{it.get('title')}**：{(it.get('body') or '').strip()}")
    else:
        L.append("- 未登记的禁区。接手后请先与交接人确认「哪些话不能说」。")
    L.append("")
    L.append("## 接手后的第一个动作")
    L.append("")
    L.append("把上面「关键事实」逐条核对一遍，有疑问的当场问，不要默认。")
    L.append("")
    L.append("---")
    L.append(f"*本文件由底稿 BaseDraft 生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
    return "\n".join(L)


# ---------------------------------------------------------------- 台账 CSV
def ledger_to_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["时间", "任务", "使用工具", "节省分钟", "结果", "备注"])
    outcome_label = {"success": "成功", "rework": "返工", "fail": "失败"}
    for r in rows:
        w.writerow([r.get("created_at", ""), r.get("task", ""), r.get("tool", ""),
                    r.get("minutes_saved", 0), outcome_label.get(r.get("outcome"), r.get("outcome")),
                    r.get("note", "")])
    return "\ufeff" + buf.getvalue()  # BOM，Excel 打开不乱码


# ---------------------------------------------------------------- 全量备份
BACKUP_TABLES = ["meta", "items", "item_versions", "packs", "skills", "skill_versions",
                 "rules", "deliverables", "reviews", "ledger", "handoffs", "activity"]


def backup_dict(conn) -> dict:
    out = {
        "app": "底稿 BaseDraft",
        "version": 1,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tables": {},
    }
    for t in BACKUP_TABLES:
        try:
            out["tables"][t] = [dict(r) for r in conn.execute(f"SELECT * FROM {t}").fetchall()]
        except Exception:
            out["tables"][t] = []
    return out
