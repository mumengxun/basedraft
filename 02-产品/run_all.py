#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 全量测试编排
在独立测试库上跑：数据层自检 → 起临时服务 → 接口测试 → MCP 测试。
正式数据 (data/base.db) 不会被写入一行。
用法：python run_all.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
TEST_DB = os.path.join(BASE, "data", "test.db")
PORT = 8771


def cleanup_db():
    for suffix in ("", "-wal", "-shm"):
        p = TEST_DB + suffix
        if os.path.exists(p):
            os.remove(p)


def wait_health(timeout=20):
    url = f"http://127.0.0.1:{PORT}/api/health"
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def run(name, cmd):
    print("\n" + "=" * 60)
    print(f"▶ {name}")
    print("=" * 60)
    r = subprocess.run(cmd, cwd=BASE)
    return r.returncode == 0


def main():
    env = dict(os.environ)
    env["BASEDRAFT_DB"] = TEST_DB
    cleanup_db()

    ok_all = True
    # 1) 数据层 + 引擎（会自动建库播种）
    p = subprocess.run([sys.executable, "selftest.py"], cwd=BASE, env=env)
    ok_all &= (p.returncode == 0)

    # 2) 临时服务
    srv = subprocess.Popen([sys.executable, "server.py", "--no-browser", "--port", str(PORT)],
                           cwd=BASE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_health():
            print("[FAIL] 临时服务未启动")
            return 1
        # 3) 接口
        p = subprocess.run([sys.executable, "apitest.py", str(PORT)], cwd=BASE, env=env)
        ok_all &= (p.returncode == 0)
        # 4) MCP
        p = subprocess.run([sys.executable, "mcp_test.py"], cwd=BASE, env=env)
        ok_all &= (p.returncode == 0)
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()
        cleanup_db()

    print("\n" + "=" * 60)
    print("全量测试结果：", "全部通过" if ok_all else "有失败项，请查看上面输出")
    print("=" * 60)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
