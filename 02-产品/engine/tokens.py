#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · token 估算
不调用任何 tokenizer，用字符分布做近似：CJK 约 1.05 token/字，拉丁约 3.6 字符/token。
误差 ±10%，用于预算控制足够。中文办公场景下比"字符数/4"的粗估准得多。
"""
from __future__ import annotations

import math
import re

_CJK = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
_LATIN_WORD = re.compile(r"[A-Za-z]+")
_WS = re.compile(r"\s+")


def count_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = len(_CJK.findall(text))
    other = len(text) - cjk
    # 英文单词比逐字符更省 token；按 4.2 字符/token 近似
    return max(1, math.ceil(cjk * 1.05 + other / 3.6))


def char_stats(text: str) -> dict:
    if not text:
        return {"chars": 0, "cjk": 0, "words": 0, "paragraphs": 0, "sentences": 0,
                "read_minutes": 0, "tokens": 0}
    cjk = len(_CJK.findall(text))
    words = len(_LATIN_WORD.findall(text)) + cjk
    paragraphs = len([p for p in re.split(r"\n\s*\n", text) if p.strip()])
    sentences = len([s for s in re.split(r"[。！？!?；;\n]+", text) if s.strip()])
    return {
        "chars": len(text),
        "cjk": cjk,
        "words": words,
        "paragraphs": paragraphs,
        "sentences": sentences,
        # 中文阅读速度约 400 字/分钟
        "read_minutes": max(1, round(len(text) / 400, 1)),
        "tokens": count_tokens(text),
    }


def truncate_to_tokens(text: str, budget: int) -> str:
    """按预算截断，尽量在句号处断开。"""
    if count_tokens(text) <= budget:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count_tokens(text[:mid]) <= budget:
            lo = mid
        else:
            hi = mid - 1
    cut = text[:lo]
    for sep in ("。", "；", "\n", "，", " "):
        idx = cut.rfind(sep)
        if idx > len(cut) * 0.6:
            return cut[: idx + 1].rstrip() + "…"
    return cut.rstrip() + "…"


def first_sentence(text: str, limit: int = 90) -> str:
    text = _WS.sub(" ", (text or "").strip())
    m = re.match(r"(.{10,}?)[。！？!?\n]", text)
    s = m.group(1) if m else text
    return s[:limit].rstrip() + ("…" if len(s) > limit else "")
