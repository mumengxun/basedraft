#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 接口端到端测试
覆盖全部 API，含增删改查、编译、质检、导出、备份恢复、错误处理。
用法：python apitest.py [port]
"""
from __future__ import annotations

import json
import http.client
import sys
import urllib.error
import urllib.parse
import urllib.request

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
BASE = f"http://127.0.0.1:{PORT}"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
FAILS: list[str] = []
PASS = 0


def call(method: str, path: str, body: dict | None = None, raw: bytes | None = None,
         expect: int = 200, ctype: str = "application/json") -> dict:
    url = BASE + urllib.parse.quote(path, safe="/?=&")
    data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", ctype)
    try:
        with OPENER.open(req, timeout=20) as r:
            content = r.read()
            status = r.status
            ct = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        content = e.read()
        status = e.code
        ct = e.headers.get("Content-Type", "")
    if "application/json" in ct:
        try:
            payload = json.loads(content.decode("utf-8"))
        except Exception:
            payload = {"raw": content[:200].decode("utf-8", "replace")}
    else:
        payload = {"raw_text": content.decode("utf-8", "replace"), "content_type": ct,
                   "length": len(content)}
    if status != expect:
        FAILS.append(f"{method} {path} → {status}，期望 {expect}：{str(payload)[:300]}")
    return payload


def check(cond: bool, msg: str) -> None:
    global PASS
    if cond:
        PASS += 1
    else:
        FAILS.append(msg)
        print("  [FAIL]", msg)


def section(t: str) -> None:
    print(f"\n--- {t} ---")


def main() -> int:
    section("基础")
    h = call("GET", "/api/health")
    check(h.get("ok") is True, "health 返回 ok")
    check(h["data"]["counts"]["items"] >= 20, "有种子数据")
    base_counts = h["data"]["counts"]

    o = call("GET", "/api/overview")
    check(o["ok"] and "suggestions" in o["data"], "overview 有建议")
    check(len(o["data"]["counts"]["by_kind"]) == 8, "overview 覆盖 8 类条目")
    print("   建议：", [s["text"] for s in o["data"]["suggestions"]])

    st = call("GET", "/")
    check(st.get("raw_text", "").startswith("<!DOCTYPE") or st.get("ok") is not False,
          "静态首页可访问")

    section("上下文条目 CRUD")
    lst = call("GET", "/api/items")
    check(len(lst["data"]["items"]) >= 20, "列表非空")
    check(all("kind_label" in i for i in lst["data"]["items"]), "带类型中文名")

    created = call("POST", "/api/items", {
        "title": "测试条目 · 自动化", "kind": "fact", "body": "校验：测试值=42个\n这是自动化测试创建。",
        "tags": "测试", "priority": 5, "sensitivity": "internal"})
    check(created["ok"], "创建条目")
    iid = created["data"]["id"]

    got = call("GET", f"/api/items/{iid}")
    check(got["data"]["title"].startswith("测试条目"), "读取条目")
    check(len(got["data"]["versions"]) == 1, "有 1 个版本")

    upd = call("PUT", f"/api/items/{iid}", {"body": "校验：测试值=43个\n改过了。", "priority": 2})
    check(upd["data"]["priority"] == 2, "更新字段生效")
    got2 = call("GET", f"/api/items/{iid}")
    check(len(got2["data"]["versions"]) == 2, "修改后新增版本")

    dup = call("POST", f"/api/items/{iid}/duplicate")
    check(dup["data"]["status"] == "draft", "复制为草稿")

    arch = call("POST", f"/api/items/{iid}/archive")
    check(arch["data"]["status"] == "archived", "归档")
    arch2 = call("POST", f"/api/items/{iid}/archive")
    check(arch2["data"]["status"] == "active", "再点一次恢复")

    touch = call("POST", f"/api/items/{iid}/touch")
    check(touch["data"]["use_count"] >= 1, "使用计数")

    call("DELETE", f"/api/items/{iid}")
    call("DELETE", f"/api/items/{dup['data']['id']}")
    gone = call("GET", f"/api/items/{iid}", expect=404)
    check(gone.get("ok") is False, "删除后 404")

    bad = call("POST", "/api/items", {"title": ""}, expect=400)
    check(bad["error"]["code"] == "missing_title", "空标题被拒")

    section("上下文编译")
    cfg = [("proposal", "claude", 3000), ("copy", "doubao", 2000), ("analysis", "chatgpt", 8000),
           ("meeting", "workbuddy", 1000), ("email", "generic", 500)]
    for purpose, target, budget in cfg:
        r = call("POST", "/api/packs/compile",
                 {"purpose": purpose, "target": target, "token_budget": budget, "scope": "personal"})
        d = r["data"]
        check(d["tokens_used"] <= budget, f"编译 {purpose}/{target} 未超预算（{d['tokens_used']}/{budget}）")
        check(len(d["text"]) > 100, f"编译 {purpose} 有内容")
        check(len(d["selected"]) > 0, f"编译 {purpose} 选中条目")
    print("   示例输出前 120 字：", call("POST", "/api/packs/compile",
                                     {"purpose": "proposal", "target": "claude", "token_budget": 2000}
                                     )["data"]["text"][:120].replace("\n", " / "))

    excl = call("POST", "/api/packs/compile",
                {"purpose": "general", "token_budget": 4000, "exclude_ids": [lst["data"]["items"][0]["id"]]})
    check(lst["data"]["items"][0]["id"] not in excl["data"]["selected_ids"], "排除条目生效")

    saved = call("POST", "/api/packs", {"name": "自动化测试包", "compiled": "这是测试上下文。",
                                        "purpose": "general", "target": "generic",
                                        "token_budget": 4000, "item_ids": []})
    check(saved["data"]["tokens_used"] > 0, "保存上下文包")
    pk = call("GET", f"/api/packs/{saved['data']['id']}")
    check(pk["data"]["name"] == "自动化测试包", "读取上下文包")
    call("DELETE", f"/api/packs/{saved['data']['id']}")

    section("技能库")
    s = call("GET", "/api/skills")
    check(len(s["data"]["skills"]) >= 6, "技能列表")
    check(all(isinstance(x["examples"], list) for x in s["data"]["skills"]), "示例解析为数组")

    ns = call("POST", "/api/skills", {
        "name": "自动化测试技能", "when_to_use": "测试时使用", "body": "## 步骤\n1. 做一件事",
        "tags": "测试", "tools": ["claude", "chatgpt"], "examples": [{"input": "a", "output": "b"}],
        "minutes_saved": 30})
    check(ns["ok"], "创建技能")
    sid = ns["data"]["id"]
    check(ns["data"]["tools"] == ["claude", "chatgpt"], "工具列表解析")

    su = call("PUT", f"/api/skills/{sid}", {"body": "## 步骤\n1. 改了一件事", "note": "优化"})
    check(su["data"]["version"] == 2, "技能升级版本")
    sg = call("GET", f"/api/skills/{sid}")
    check(len(sg["data"]["versions"]) == 2, "保留两个版本")

    use = call("POST", f"/api/skills/{sid}/use")
    check(use["data"]["uses"] == 1, "记录使用")

    for fmt in ("agent-skills", "prompt", "json"):
        e = call("GET", f"/api/skills/{sid}/export?format={fmt}")
        txt = e.get("raw_text") or json.dumps(e, ensure_ascii=False)
        check(len(txt) > 50, f"导出 {fmt} 有内容")
        if fmt == "agent-skills":
            check(txt.startswith("---\nname: "), "SKILL.md 有 YAML frontmatter")
            check("description:" in txt.split("---")[1], "frontmatter 含 description")
            print("   导出的 SKILL.md 头部：")
            print("   " + "\n   ".join(txt.splitlines()[:8]))

    call("DELETE", f"/api/skills/{sid}")

    section("质检规则")
    r = call("GET", "/api/rules")
    check(len(r["data"]["rules"]) >= 30, "规则数量")
    check("claim" in r["data"]["groups"], "规则分组")
    nr = call("POST", "/api/rules", {"name": "测试禁用词", "category": "claim", "severity": "major",
                                     "kind": "keyword", "pattern": "绝对不行,万万不可",
                                     "message": "测试", "suggestion": "改"})
    rid = nr["data"]["id"]
    off = call("PUT", f"/api/rules/{rid}", {"enabled": False})
    check(off["data"]["enabled"] == 0, "停用自定义规则")
    call("DELETE", f"/api/rules/{rid}")
    protect = call("DELETE", "/api/rules/r_abs_01", expect=400)
    check(protect["error"]["code"] == "builtin", "内置规则不可删")

    section("交付质检")
    badcopy = ("在当今 AI 时代，我们是行业第一的服务商。\n"
               "单店加盟 16.8 万元，保证回本。\n"
               "联系电话 13812345678。\n"
               "[待补充] 具体政策。\n")
    rv = call("POST", "/api/review", {"title": "自动化-坏稿", "content": badcopy,
                                      "dtype": "copy", "source_tool": "claude", "save": True})
    d = rv["data"]
    check(d["verdict"] == "block", f"坏稿判定不可交付（实际 {d['verdict']}）")
    check(d["stats"]["blockers"] >= 3, f"阻断项 ≥3（{d['stats']['blockers']}）")
    check(d["deliverable_id"] is not None, "保存交付物")
    check(len(d["semantic_prompt"]) > 200, "生成复核提示词")
    names = {f["rule_name"] for f in d["findings"]}
    check("绝对化用语·最高级" in names, "命中绝对化")
    check("数字与事实库冲突" in names, "命中数字冲突")
    check("手机号泄露" in names, "命中手机号")
    check("占位符未替换" in names, "命中占位符")
    check(len(d.get("summary", "")) > 8, "返回结论摘要")

    good = ("## 结论\n\n三个项目都完成了阶段目标。\n\n"
            "## 数据\n\n山野 12 家门店，日均 180 杯。\n\n## 下一步\n\n11 月 3 日前交片。")
    rv2 = call("POST", "/api/review", {"title": "自动化-好稿", "content": good, "dtype": "doc", "save": True})
    check(rv2["data"]["verdict"] in ("pass", "review"), "好稿不误杀")
    check(rv2["data"]["stats"]["blockers"] == 0, "好稿无阻断")

    empty = call("POST", "/api/review", {"content": "  "}, expect=400)
    check(empty["error"]["code"] == "empty", "空稿被拒")

    dl = call("GET", "/api/deliverables")
    check(len(dl["data"]["deliverables"]) >= 5, "交付物列表")
    did = rv["data"]["deliverable_id"]
    dg = call("GET", f"/api/deliverables/{did}")
    check(len(dg["data"]["reviews"]) >= 1, "交付物带质检记录")
    hist = dg["data"]["reviews"][0]
    check(bool(hist.get("summary")), "历史质检保留结论摘要")
    check(len(hist.get("semantic_prompt") or "") > 100, "历史质检保留复核提示词")
    ship = call("POST", f"/api/deliverables/{did}/ship")
    check(ship["data"]["status"] == "shipped", "签收")
    call("DELETE", f"/api/deliverables/{did}")
    call("DELETE", f"/api/deliverables/{rv2['data']['deliverable_id']}")

    section("工作台账")
    lg = call("GET", "/api/ledger")
    check(len(lg["data"]["rows"]) >= 10, "台账列表")
    check(lg["data"]["stats"]["total_minutes"] > 0, "累计节省时间")
    check(len(lg["data"]["stats"]["by_tool"]) > 0, "按工具分布")
    before = lg["data"]["stats"]["total_minutes"]
    add = call("POST", "/api/ledger", {"task": "自动化测试任务", "tool": "claude",
                                       "minutes_saved": 33, "outcome": "success"})
    lg2 = call("GET", "/api/ledger")
    check(lg2["data"]["stats"]["total_minutes"] == before + 33, "节省时间累加正确")
    call("DELETE", f"/api/ledger/{add['data']['id']}")
    csv = call("GET", "/api/ledger/export")
    check("任务" in csv.get("raw_text", "") and "节省分钟" in csv.get("raw_text", ""), "CSV 表头正确")

    section("交接包")
    hs = call("GET", "/api/handoffs")
    check(len(hs["data"]["handoffs"]) >= 1, "交接包列表")
    items = call("GET", "/api/items")["data"]["items"][:3]
    nh = call("POST", "/api/handoffs", {
        "title": "自动化交接", "to_whom": "小林", "summary": "测试用交接。",
        "item_ids": [i["id"] for i in items], "deliverable_ids": [],
        "decisions": ["决定 A", "决定 B"], "todos": ["待办 1", "待办 2"]})
    md = nh["data"]["markdown"]
    for h2 in ("## 一句话现状", "## 关键事实", "## 已做的决策与理由", "## 待办与下一步", "## 禁区与注意事项"):
        check(h2 in md, f"交接文档含「{h2}」")
    hid = nh["data"]["id"]
    hg = call("GET", f"/api/handoffs/{hid}")
    check(hg["data"]["markdown"] == md, "交接文档读取稳定")
    exp = call("GET", f"/api/handoffs/{hid}/export")
    check(exp["length"] > 300, "交接包可下载")
    call("DELETE", f"/api/handoffs/{hid}")

    section("搜索与活动")
    se = call("GET", "/api/search?q=青禾")
    check(len(se["data"]["items"]) > 0, "搜索命中条目")
    se2 = call("GET", "/api/search?q=")
    check(se2["data"]["q"] == "", "空搜索返回空")
    ac = call("GET", "/api/activity")
    check(len(ac["data"]["activity"]) > 0, "活动流")

    section("备份 / 恢复")
    bk = call("GET", "/api/backup")
    check("tables" in bk["data"], "备份结构")
    n_items = len(bk["data"]["tables"]["items"])
    payload = bk["data"]
    no_confirm = call("POST", "/api/restore", {"payload": payload}, expect=400)
    check(no_confirm["error"]["code"] == "confirm_required", "恢复需要确认")
    rs = call("POST", "/api/restore", {"confirm": "RESTORE", "payload": payload})
    check(rs["ok"], "恢复成功")
    h2 = call("GET", "/api/health")
    check(h2["data"]["counts"]["items"] == n_items, f"恢复后条目数一致（{h2['data']['counts']['items']}）")

    section("本机访问保护")
    def raw_status(method: str, path: str, host: str, payload: dict | None = None,
                   origin: str | None = None) -> int:
        conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
        headers = {"Host": host}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if origin:
            headers["Origin"] = origin
        conn.request(method, path, body=body, headers=headers)
        r = conn.getresponse()
        r.read()
        conn.close()
        return r.status

    check(raw_status("GET", "/api/health", "evil.example") == 403, "伪造 Host 被拒")
    check(raw_status("GET", "/api/health", f"127.0.0.1:{PORT}") == 200, "本机 Host 放行")
    check(raw_status("POST", "/api/settings", f"127.0.0.1:{PORT}",
                     {"hourly_rate": 150}, "https://evil.example") == 403, "跨站 Origin 被拒")
    check(raw_status("POST", "/api/settings", f"127.0.0.1:{PORT}",
                     {"hourly_rate": 150}, f"http://127.0.0.1:{PORT}") == 200, "同源 Origin 放行")

    section("错误处理")
    call("GET", "/api/items/nonexistent", expect=404)
    call("GET", "/api/nope", expect=404)
    badjson = call("POST", "/api/items", raw=b"{not json", expect=400)
    check(badjson["error"]["code"] == "bad_json", "非法 JSON 被拒")
    trav = call("GET", "/../db.py", expect=403)
    check(trav["error"]["code"] == "forbidden", "路径穿越被拒")

    print(f"\n{'=' * 50}")
    print(f"通过 {PASS} 项，失败 {len(FAILS)} 项")
    if FAILS:
        for f in FAILS:
            print("  [FAIL]", f)
        return 1
    print("全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
