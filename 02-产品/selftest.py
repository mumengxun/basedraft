#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 引擎自检
不依赖服务，直接验证数据层、编译器、质检引擎的核心正确性。
用法：python selftest.py
"""
from __future__ import annotations

import json
import sys

import db
from engine.compiler import compile_pack, score_item
from engine.review import analyze
from engine.tokens import count_tokens


def hr(t: str) -> None:
    print("\n" + "=" * 60)
    print(t)
    print("=" * 60)


def check(cond: bool, msg: str, fails: list) -> None:
    print(("  [PASS] " if cond else "  [FAIL] ") + msg)
    if not cond:
        fails.append(msg)


def main() -> int:
    fails: list[str] = []
    db.init_db()

    hr("1. 数据层")
    conn = db.connect()
    counts = {t: conn.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
              for t in ("items", "skills", "rules", "deliverables", "reviews", "packs", "ledger", "handoffs")}
    print("  ", counts)
    check(counts["items"] >= 25, f"上下文条目 {counts['items']} 条", fails)
    check(counts["skills"] >= 6, f"技能卡 {counts['skills']} 张", fails)
    check(counts["rules"] >= 30, f"质检规则 {counts['rules']} 条", fails)
    check(counts["packs"] >= 1, "至少有一个上下文包", fails)

    items = [dict(r) for r in conn.execute("SELECT * FROM items WHERE status='active'").fetchall()]
    rules = [dict(r) for r in conn.execute("SELECT * FROM rules WHERE enabled=1").fetchall()]

    hr("2. token 估算")
    print("   '你好世界' ->", count_tokens("你好世界"))
    print("   'hello world' ->", count_tokens("hello world"))
    check(count_tokens("你好世界") >= 4, "中文按字计 token", fails)
    check(2 <= count_tokens("hello world") <= 5, "英文按词近似", fails)

    hr("3. 上下文编译器")
    for purpose in ("proposal", "copy", "analysis", "meeting", "email", "general"):
        for target in ("generic", "claude", "chatgpt", "doubao", "workbuddy"):
            for budget in (1000, 2000, 4000, 8000):
                res = compile_pack(items, purpose=purpose, target=target, token_budget=budget)
                if res["tokens_used"] > budget:
                    check(False, f"{purpose}/{target}/{budget} 超预算 {res['tokens_used']}", fails)
                    break
            else:
                continue
            break
    print("   6 目的 × 5 目标 × 4 预算 = 120 组编译完成")
    check(True, "全部未超预算", fails)

    res = compile_pack(items, purpose="proposal", target="claude", token_budget=3000)
    check("# 项目背景" in res["text"], "claude 目标是 CLAUDE.md 风格", fails)
    check("【本次任务】" in res["text"] or "## 本次任务" in res["text"], "包含任务段", fails)
    check(res["tokens_used"] <= 3000, f"实际 {res['tokens_used']} ≤ 3000", fails)
    print("   选中", res["stats"]["selected"], "条（全文", res["stats"]["full"], "/ 摘要", res["stats"]["summary"], "）")

    # 敏感过滤
    res2 = compile_pack(items, purpose="general", target="generic", token_budget=8000,
                        scope="personal", allow_confidential=False)
    secret_titles = {i["title"] for i in items if i.get("sensitivity") in ("secret", "confidential")}
    leaked = [t for t in secret_titles if t in res2["text"]]
    check(not leaked, f"机密条目未被装包（泄漏：{leaked}）", fails)

    # 预算极小
    tiny = compile_pack(items, purpose="general", target="generic", token_budget=300)
    check(tiny["tokens_used"] <= 300, f"极小预算 300 也不超（实际 {tiny['tokens_used']}）", fails)

    hr("4. 质检引擎 · 应命中的问题")
    demo = next((d["content"] for d in
                 [dict(r) for r in conn.execute("SELECT content FROM deliverables WHERE title LIKE '%青禾教育%'").fetchall()]), "")
    r = analyze(demo, items=items, rules=rules, dtype="copy")
    print("   结论：", r["verdict"], r["score"], "分/100")
    print("   ", r["summary"])
    names = [f["rule_name"] for f in r["findings"]]
    for f in r["findings"][:14]:
        print(f"    [{f['severity']}] {f['rule_name']}｜{f['message'][:40]}")
    expect = {
        "占位符未替换": "占位",
        "绝对化用语·最高级": "行业第一",
        "手机号泄露": "手机号",
        "数字与事实库冲突": "18.8 万 vs 16.8 万",
        "断言缺少来源": "据行业报告",
        "空话套话": "高度重视",
    }
    for name, why in expect.items():
        check(name in names, f"命中「{name}」（{why}）", fails)
    check(r["verdict"] == "block", "结论为不可交付", fails)
    check(r["score"] < 60, f"分数偏低（{r['score']}）", fails)
    check(all(f["line"] >= 1 for f in r["findings"]), "所有问题都有行号", fails)
    check(len(r["semantic_prompt"]) > 200, "生成语义复核提示词", fails)

    hr("5. 质检引擎 · 干净稿不应误报")
    clean = ("## 结论\n\n三季度三个项目都完成了阶段目标。\n\n"
             "## 事实\n\n青禾项目 10 月 12 日完成拍摄，共 6 条素材。\n"
             "山野项目复购率 41%，数据来自门店系统。\n\n"
             "## 下一步\n\n11 月 3 日前交第一版成片。")
    r2 = analyze(clean, items=items, rules=rules, dtype="doc")
    print("   结论：", r2["verdict"], r2["score"], "分")
    for f in r2["findings"]:
        print(f"    [{f['severity']}] {f['rule_name']}｜{f['message'][:50]}")
    check(r2["verdict"] in ("pass", "review"), "干净稿不被判为不可交付", fails)
    check(r2["stats"]["blockers"] == 0, "干净稿无阻断项", fails)

    hr("6. 边界输入")
    for name, txt in [("空字符串", ""), ("只有空格", "   \n\n  "),
                      ("超长文本", "测试。" * 8000), ("特殊字符", "《》【】{{}}<>\\n\t%$#@!"),
                      ("纯英文", "This is a test. " * 200)]:
        try:
            rr = analyze(txt, items=items, rules=rules)
            check(True, f"{name} 不崩溃（{rr['verdict']}/{rr['score']}）", fails)
        except Exception as e:  # noqa: BLE001
            check(False, f"{name} 崩溃：{e}", fails)

    hr("7. 排序稳定性")
    scored = sorted(items, key=lambda i: -score_item(i, "proposal"))
    check(len(scored) == len(items), "打分覆盖全部条目", fails)
    check(scored[0]["kind"] in ("project", "fact", "decision"), "方案目的下项目/事实/决策优先", fails)

    hr("8. 项目隔离")
    qh = next((i for i in items if "青禾教育" in i["title"]), None)
    if qh:
        res = compile_pack(items=items, purpose="proposal", target="claude",
                           token_budget=3000, project_id=qh["id"])
        check("青禾" in res["text"], "选定项目会装入该项目", fails)
        check("山野" not in res["text"], "不会混入山野的内容", fails)
        check("远川" not in res["text"], "不会混入远川的内容", fails)
        check(any(d["reason"] == "与所选项目无关" for d in res["dropped"]), "被排除条目给出原因", fails)

    hr("结果")
    if fails:
        print(f"  {len(fails)} 项未通过：")
        for f in fails:
            print("   -", f)
        return 1
    print("  全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
