#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP 服务端到端测试：起子进程 → 走真实 stdio 协议 → 校验五个工具。"""
from __future__ import annotations

import json
import subprocess
import sys

PASS = 0
FAIL = 0


def check(name: str, cond: bool, extra: str = ""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}  {extra}")


class Client:
    def __init__(self):
        self.p = subprocess.Popen(
            [sys.executable, "mcp_server.py"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.i = 0

    def call(self, method: str, params: dict | None = None, notify: bool = False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.i += 1
            msg["id"] = self.i
        self.p.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
        self.p.stdin.flush()
        if notify:
            return None
        line = self.p.stdout.readline()
        return json.loads(line.decode("utf-8"))

    def tool(self, name: str, args: dict):
        r = self.call("tools/call", {"name": name, "arguments": args})
        content = r.get("result", {}).get("content", [])
        return content[0]["text"] if content else "", r

    def close(self):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def main():
    print("=" * 56)
    print("MCP 服务测试")
    print("=" * 56)
    c = Client()
    try:
        r = c.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "test", "version": "0"}})
        check("initialize 返回 serverInfo", r["result"]["serverInfo"]["name"] == "basedraft")
        check("协议版本回显", r["result"]["protocolVersion"] == "2024-11-05")
        c.call("notifications/initialized", notify=True)

        r = c.call("ping")
        check("ping 可用", r.get("result") == {})

        r = c.call("tools/list")
        tools = r["result"]["tools"]
        names = {t["name"] for t in tools}
        check("暴露 5 个工具", len(tools) == 5, str(names))
        check("工具名齐全", names == {"search_context", "get_context_pack", "list_skills",
                                      "get_skill", "check_deliverable"})
        check("每个工具都有 inputSchema", all("inputSchema" in t for t in tools))

        text, _ = c.tool("search_context", {"query": "青禾", "limit": 5})
        check("search_context 命中青禾", "青禾" in text and "找到" in text, text[:80])
        text, _ = c.tool("search_context", {"query": "不存在的关键词xyz"})
        check("search_context 空结果有提示", "没有找到" in text)

        text, _ = c.tool("get_context_pack", {"purpose": "proposal", "token_budget": 1200})
        check("get_context_pack 输出 CLAUDE.md", "CLAUDE.md" in text)
        check("get_context_pack 遵守预算", "1200" in text or "tokens" in text)

        text, _ = c.tool("list_skills", {})
        check("list_skills 列出技能", "招商文案五段式" in text)

        text, _ = c.tool("get_skill", {"name_or_id": "招商文案五段式"})
        check("get_skill 返回步骤", "五段" in text and "何时使用" in text)
        text, _ = c.tool("get_skill", {"name_or_id": "不存在的技能"})
        check("get_skill 找不到有提示", "没有找到" in text)

        text, _ = c.tool("check_deliverable", {
            "title": "MCP 测试稿", "dtype": "copy",
            "content": "我们是行业第一，保证 90 天回本。电话 13812345678。",
        })
        check("check_deliverable 判为退回", "结论：block" in text)
        check("check_deliverable 有逐条问题", "改法" in text)
        check("check_deliverable 给复核提示词", "复核" in text or "审稿人" in text)

        r = c.call("no/such/method", {})
        check("未知方法返回 -32601", r.get("error", {}).get("code") == -32601)
    finally:
        c.close()

    print("-" * 56)
    print(f"通过 {PASS} · 失败 {FAIL}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
