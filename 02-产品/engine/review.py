#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 交付质检引擎
设计原则：本地只做确定性检查，每条结论都能解释、能定位、能给出改法。
语义层面的判断不在这里假装完成，而是生成一段「复核提示词」交给用户自己的 AI。
"""
from __future__ import annotations

import re
from typing import Any

from engine.tokens import char_stats

SEVERITY_WEIGHT = {"blocker": 18, "major": 7, "minor": 3, "info": 1}
SEVERITY_ORDER = {"blocker": 0, "major": 1, "minor": 2, "info": 3}

DTYPE_LABEL = {
    "doc": "文档", "ppt": "演示文稿", "sheet": "表格", "email": "邮件",
    "copy": "文案", "script": "口播稿", "other": "稿件",
}

_NUM_RE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*(万亿|亿|万|千)?\s*"
    r"(万元|亿元|元|家|个|人|杯|%|天|周|月|年|次|台|套|件|条|公里|km|所|名|位)?"
)
_MULT = {"万亿": 1e12, "亿": 1e8, "万": 1e4, "千": 1e3, None: 1.0}


# ---------------------------------------------------------------- 工具
def _normalize(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", text)
    return text


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _para_of(text: str, offset: int) -> int:
    return len(re.findall(r"\n\s*\n", text[:offset])) + 1


def _snippet(text: str, start: int, end: int, pad: int = 26) -> str:
    a = max(0, start - pad)
    b = min(len(text), end + pad)
    s = text[a:b].replace("\n", " ").strip()
    return ("…" if a > 0 else "") + s + ("…" if b < len(text) else "")


def _clip(s: str, n: int = 160) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n] + "…"


def _parse_number(raw: str, mult: str | None, unit: str | None) -> tuple[float, str]:
    try:
        v = float(raw) * _MULT.get(mult, 1.0)
    except Exception:
        v = 0.0
    return v, (unit or "")


def _extract_checks(item_body: str) -> list[tuple[str, float, str, str]]:
    """从事实条目里读 `校验：key=value；key2=value2`"""
    out = []
    for line in (item_body or "").splitlines():
        line = line.strip()
        if not line.startswith("校验：") and not line.startswith("校验:"):
            continue
        payload = line.split("：", 1)[-1] if "：" in line else line.split(":", 1)[-1]
        for pair in re.split(r"[；;]", payload):
            if "=" not in pair:
                continue
            k, v = pair.split("=", 1)
            k = k.strip()
            m = _NUM_RE.search(v.strip())
            if not k or not m:
                continue
            val, unit = _parse_number(m.group(1), m.group(2), m.group(3))
            out.append((k, val, unit, v.strip()))
    return out


def _jaccard(a: str, b: str) -> float:
    def grams(s: str) -> set[str]:
        s = re.sub(r"\s+", "", s)
        return {s[i:i + 2] for i in range(max(0, len(s) - 1))}
    ga, gb = grams(a), grams(b)
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / len(ga | gb)


# ---------------------------------------------------------------- 规则执行
def _mk(rule: dict, text: str, start: int, end: int, *, evidence: str | None = None,
        message: str | None = None) -> dict:
    return {
        "rule_id": rule["id"],
        "rule_name": rule["name"],
        "category": rule["category"],
        "severity": rule["severity"],
        "message": message or rule.get("message", ""),
        "suggestion": rule.get("suggestion", ""),
        "evidence": evidence if evidence is not None else _snippet(text, start, end),
        "offset": start,
        "line": _line_of(text, start),
        "paragraph": _para_of(text, start),
    }


def _run_regex(rule: dict, text: str) -> list[dict]:
    pattern = rule.get("pattern") or ""
    if not pattern:
        return []
    flags = re.I if re.search(r"[A-Za-z]", pattern) else 0
    try:
        rx = re.compile(pattern, flags)
    except re.error:
        return []
    out = []
    for i, m in enumerate(rx.finditer(text)):
        if i >= 40:
            break
        if m.group(0).strip() == "":
            continue
        out.append(_mk(rule, text, m.start(), m.end()))
    return out


def _run_keyword(rule: dict, text: str) -> list[dict]:
    kws = [k.strip() for k in (rule.get("pattern") or "").split(",") if k.strip()]
    out = []
    lower = text.lower()
    for kw in kws:
        kwl = kw.lower()
        start = 0
        hit = 0
        while hit < 12:
            idx = lower.find(kwl, start)
            if idx < 0:
                break
            out.append(_mk(rule, text, idx, idx + len(kw), evidence=_snippet(text, idx, idx + len(kw))))
            start = idx + len(kw)
            hit += 1
    return out


def _run_density(rule: dict, text: str) -> list[dict]:
    kws = [k.strip() for k in (rule.get("pattern") or "").split(",") if k.strip()]
    if not text:
        return []
    total = 0
    first_pos = None
    hits: list[str] = []
    for kw in kws:
        c = text.count(kw)
        if c:
            total += c
            hits.append(f"{kw}×{c}")
            if first_pos is None:
                first_pos = text.find(kw)
    if not total:
        return []
    per_k = total / max(1, len(text) / 1000)
    if per_k < 2.0:
        return []
    sev = "major" if per_k >= 4.0 else "minor"
    pos = first_pos if first_pos is not None else 0
    f = _mk(rule, text, pos, pos + 4,
            evidence=f"每千字 {per_k:.1f} 个黑话：" + "、".join(hits[:8]))
    f["severity"] = sev
    f["message"] = f"黑话密度 {per_k:.1f}/千字，读起来像模板"
    return [f]


def _run_structure(rule: dict, text: str) -> list[dict]:
    param = (rule.get("pattern") or "").strip()
    out: list[dict] = []

    if param.startswith("paragraph_len:"):
        limit = int(param.split(":")[1])
        pos = 0
        for para in re.split(r"(\n\s*\n)", text):
            if para.strip() and not re.fullmatch(r"\s*\n\s*", para):
                if len(para) > limit:
                    out.append(_mk(rule, text, pos, pos + min(len(para), 40),
                                   evidence=f"该段 {len(para)} 字：" + _clip(para, 60)))
            pos += len(para)

    elif param.startswith("no_heading:"):
        limit = int(param.split(":")[1])
        if len(re.sub(r"\s", "", text)) > limit and not re.search(r"(?m)^\s{0,3}#{1,4}\s+\S", text):
            out.append(_mk(rule, text, 0, 10, evidence=f"全文 {len(text)} 字，无小标题"))

    elif param == "list_mix":
        styles = set()
        if re.search(r"(?m)^\s*[-*]\s+", text):
            styles.add("-")
        if re.search(r"(?m)^\s*\d+[.、]\s*", text):
            styles.add("1.")
        if "•" in text:
            styles.add("•")
        if len(styles) >= 2:
            first = re.search(r"(?m)^\s*(?:[-*]|\d+[.、]|•)\s+", text)
            pos = first.start() if first else 0
            out.append(_mk(rule, text, pos, pos + 3, evidence="混用了：" + " ".join(sorted(styles))))

    elif param.startswith("sentence_len:"):
        limit = int(param.split(":")[1])
        pos = 0
        for sent in re.split(r"([。！？!?\n])", text):
            if sent and sent not in "。！？!?\n" and len(sent) > limit:
                out.append(_mk(rule, text, pos, pos + min(len(sent), 30),
                               evidence=f"{len(sent)} 字：" + _clip(sent, 50)))
            pos += len(sent)

    elif param == "cjk_latin_space":
        bad = list(re.finditer(r"[\u4e00-\u9fa5][A-Za-z0-9]|[A-Za-z0-9][\u4e00-\u9fa5]", text))
        if len(bad) > 8:
            out.append(_mk(rule, text, bad[0].start(), bad[0].end() + 1,
                           evidence=f"共 {len(bad)} 处，例如：" + _snippet(text, bad[0].start(), bad[0].end())))

    elif param == "halfwidth_in_cjk":
        bad = list(re.finditer(r"[\u4e00-\u9fa5][,.;:!?][\u4e00-\u9fa5]", text))
        if len(bad) >= 3:
            out.append(_mk(rule, text, bad[0].start(), bad[0].end(),
                           evidence=f"共 {len(bad)} 处半角标点"))

    elif param == "empty_section":
        lines = text.split("\n")
        pos = 0
        for i, line in enumerate(lines):
            if re.match(r"^\s{0,3}#{1,4}\s+\S", line):
                nxt = ""
                for j in range(i + 1, min(i + 4, len(lines))):
                    if lines[j].strip():
                        nxt = lines[j].strip()
                        break
                if not nxt or re.match(r"^\s{0,3}#{1,4}\s+\S", nxt):
                    out.append(_mk(rule, text, pos, pos + len(line), evidence=line.strip()))
            pos += len(line) + 1
    return out


def _run_duplicate(rule: dict, text: str) -> list[dict]:
    try:
        threshold = float(rule.get("pattern") or "0.72")
    except ValueError:
        threshold = 0.72
    paras = [p for p in re.split(r"\n\s*\n", text) if len(re.sub(r"\s", "", p)) > 40]
    out = []
    for i in range(len(paras) - 1):
        sim = _jaccard(paras[i], paras[i + 1])
        if sim >= threshold:
            pos = text.find(paras[i + 1])
            out.append(_mk(rule, text, max(0, pos), max(0, pos) + 40,
                           evidence=f"相似度 {sim:.0%}：" + _clip(paras[i + 1], 60)))
    return out


def _run_citation(rule: dict, text: str) -> list[dict]:
    out = []
    for m in re.finditer(r"据[^。；\n]{0,26}?(显示|统计|报道|预测|数据|报告)", text):
        para_start = text.rfind("\n\n", 0, m.start()) + 2
        para_end = text.find("\n\n", m.end())
        para = text[para_start: para_end if para_end > 0 else len(text)]
        has_source = bool(re.search(r"(19|20)\d{2}|《[^》]+》|https?://|研究院|研究中心|统计局|协会|多鲸|艾瑞|QuestMobile", para))
        if not has_source:
            out.append(_mk(rule, text, m.start(), m.end(),
                           message="出现「据…」但同段没有年份、机构或链接"))
        if len(out) >= 10:
            break
    return out


def _run_glossary(rule: dict, text: str, items: list[dict]) -> list[dict]:
    out = []
    for it in items:
        if it.get("kind") != "glossary":
            continue
        for line in (it.get("body") or "").splitlines():
            if "=>" not in line:
                continue
            correct, wrongs = line.split("=>", 1)
            correct = correct.strip()
            for wrong in [w.strip() for w in re.split(r"[,，]", wrongs) if w.strip()]:
                start = 0
                while len(out) < 30:
                    idx = text.find(wrong, start)
                    if idx < 0:
                        break
                    out.append(_mk(rule, text, idx, idx + len(wrong),
                                   message=f"「{wrong}」应写作「{correct}」",
                                   evidence=_snippet(text, idx, idx + len(wrong))))
                    start = idx + len(wrong)
    return out


def _run_factcheck(rule: dict, text: str, items: list[dict]) -> list[dict]:
    out = []
    for it in items:
        if it.get("kind") != "fact":
            continue
        checks = _extract_checks(it.get("body") or "")
        for key, val, unit, raw in checks:
            for m in re.finditer(re.escape(key), text):
                window = text[max(0, m.start() - 18): m.end() + 22]
                nm = _NUM_RE.search(window)
                if not nm:
                    continue
                tval, tunit = _parse_number(nm.group(1), nm.group(2), nm.group(3))
                if not tunit or not unit:
                    continue
                if tunit != unit:
                    continue
                if abs(tval - val) > max(0.001, abs(val) * 0.005):
                    fmt = lambda v: f"{v:g}"
                    out.append(_mk(
                        rule, text, m.start(), m.end(),
                        message=f"「{key}」写作 {fmt(tval)}{tunit}，事实库登记为 {fmt(val)}{unit}",
                        evidence=_snippet(text, m.start() - 10, m.end() + 14),
                    ))
                    break
    return out


# ---------------------------------------------------------------- 主入口
def analyze(text: str, items: list[dict] | None = None, rules: list[dict] | None = None,
            dtype: str = "doc") -> dict[str, Any]:
    text = _normalize(text)
    items = items or []
    rules = [r for r in (rules or []) if r.get("enabled", 1)]
    stats = char_stats(text)
    findings: list[dict] = []

    for rule in rules:
        kind = rule.get("kind")
        try:
            if kind == "regex":
                findings += _run_regex(rule, text)
            elif kind == "keyword":
                findings += _run_keyword(rule, text)
            elif kind == "density":
                findings += _run_density(rule, text)
            elif kind == "structure":
                findings += _run_structure(rule, text)
            elif kind == "duplicate":
                findings += _run_duplicate(rule, text)
            elif kind == "citation":
                findings += _run_citation(rule, text)
            elif kind == "glossary":
                findings += _run_glossary(rule, text, items)
            elif kind == "factcheck":
                findings += _run_factcheck(rule, text, items)
        except Exception:
            continue

    # 归并：同一规则在同一行重复命中，合成一条（保留次数），避免清单变成复读机
    merged: list[dict] = []
    index: dict[tuple, dict] = {}
    for f in findings:
        k = (f["rule_id"], f["line"])
        if k in index:
            index[k]["count"] = index[k].get("count", 1) + 1
            continue
        f["count"] = 1
        index[k] = f
        merged.append(f)
    uniq = merged
    uniq.sort(key=lambda f: (SEVERITY_ORDER.get(f["severity"], 9), f["offset"]))
    uniq = uniq[:120]

    # 评分：同类问题越多边际影响越小，避免一票压成 0 分看不出梯度
    by_sev = {k: sum(1 for f in uniq if f["severity"] == k) for k in SEVERITY_WEIGHT}
    penalty = sum(SEVERITY_WEIGHT[k] * (by_sev[k] ** 0.85) for k in by_sev)
    score = max(8, min(100, round(100 - penalty)))

    blockers = sum(1 for f in uniq if f["severity"] == "blocker")
    majors = sum(1 for f in uniq if f["severity"] == "major")
    minors = sum(1 for f in uniq if f["severity"] == "minor")
    infos = sum(1 for f in uniq if f["severity"] == "info")

    if not text.strip():
        verdict, score = "block", 0
        uniq.insert(0, {
            "rule_id": "r_empty", "rule_name": "空稿", "category": "structure",
            "severity": "blocker", "message": "内容为空，无法质检", "suggestion": "先粘贴或上传稿件",
            "evidence": "", "offset": 0, "line": 1, "paragraph": 1,
        })
        blockers = 1
    elif blockers > 0:
        verdict = "block"
    elif score >= 85:
        verdict = "pass"
    else:
        verdict = "review"

    by_cat: dict[str, int] = {}
    for f in uniq:
        by_cat[f["category"]] = by_cat.get(f["category"], 0) + 1

    label = DTYPE_LABEL.get(dtype, "稿件")
    stats.update({
        "blockers": blockers, "majors": majors, "minors": minors, "infos": infos,
        "issues": len(uniq), "by_category": by_cat,
        "rules_checked": len(rules),
        "ai_tone_index": min(100, round(_ai_tone_score(text))),
        "verdict": verdict,
    })

    return {
        "verdict": verdict,
        "score": score,
        "findings": uniq,
        "stats": stats,
        "semantic_prompt": _semantic_prompt(text, items, uniq, label),
        "summary": _summary_line(verdict, score, blockers, majors, label),
    }


def _ai_tone_score(text: str) -> float:
    markers = ["赋能", "抓手", "闭环", "颗粒度", "拉通", "对齐", "沉淀", "复用", "组合拳",
               "护城河", "底层逻辑", "顶层设计", "方法论", "范式", "跃迁", "生态位",
               "在当今", "随着", "值得注意的是", "综上所述", "首先", "其次", "最后"]
    if not text:
        return 0
    hits = sum(text.count(m) for m in markers)
    return min(100, hits / max(1, len(text) / 1000) * 9)


def _summary_line(verdict: str, score: int, blockers: int, majors: int, label: str) -> str:
    if verdict == "pass":
        return f"这份{label}可以交付。{score} 分，没有阻断项。"
    if verdict == "block":
        return f"这份{label}现在不能发。{blockers} 个阻断项，{majors} 个主要问题，{score} 分。"
    return f"这份{label}建议再核一遍。{majors} 个主要问题，{score} 分。"


def _semantic_prompt(text: str, items: list[dict], findings: list[dict], label: str) -> str:
    facts = []
    for it in items:
        if it.get("kind") == "fact" and it.get("status") == "active":
            first = (it.get("body") or "").splitlines()[0] if it.get("body") else ""
            facts.append(f"- {it.get('title')}：{_clip(first, 90)}")
        if len(facts) >= 10:
            break
    issues = "\n".join(
        f"- [{f['severity']}] {f['message']}｜原文：{_clip(f['evidence'], 60)}"
        for f in findings[:12]
    ) or "- （本地未发现问题）"

    return (
        f"你是一位严格的审稿人。下面是一份待交付的{label}，请只做三件事：\n"
        "1. 找出所有事实性断言，逐条标注【有依据 / 无依据 / 与已知事实冲突】；\n"
        "2. 找出逻辑跳跃、前后矛盾、以及读者会追问但文中没回答的地方；\n"
        "3. 找出不符合下列已知事实与口径的表述。\n\n"
        "【已知事实】\n" + ("\n".join(facts) if facts else "（未登记）") + "\n\n"
        "【本地质检已发现】\n" + issues + "\n\n"
        "【待审文本】\n" + text.strip()[:6000] + "\n\n"
        "输出一张表：问题 | 位置原文 | 原因 | 修改建议。不要重写全文。"
    )
