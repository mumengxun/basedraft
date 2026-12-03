#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""底稿 · 全量测试编排
在独立测试库上跑：数据层自检 → 起临时服务 → 接口测试 → MCP 测试。
正式数据 (data/base.db) 不会被写入一行。
用法：python run_all.py
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
TEST_DB = os.path.join(BASE, "data", "test.db")
SERVER_LOG = os.path.join(BASE, "data", "server-test.log")


def pick_port() -> int:
    """Ask the OS for a free loopback port instead of assuming 8771."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def cleanup_db():
    for suffix in ("", "-wal", "-shm"):
        p = TEST_DB + suffix
        if os.path.exists(p):
            os.remove(p)


def wait_health(port: int, timeout=25):
    url = f"http://127.0.0.1:{port}/api/health"
    # Hosted macOS runners may export HTTP_PROXY; never send loopback traffic through it.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with opener.open(url, timeout=2) as r:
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
    env["PYTHONUNBUFFERED"] = "1"
    cleanup_db()

    ok_all = True
    # 1) 数据层 + 引擎（会自动建库播种）
    p = subprocess.run([sys.executable, "selftest.py"], cwd=BASE, env=env)
    ok_all &= (p.returncode == 0)

    # 2) 临时服务：让系统分配空闲端口，避免 8771 被占用时误判
    port = pick_port()
    print(f"\n临时服务端口：{port}")
    log = open(SERVER_LOG, "wb")
    srv = subprocess.Popen([sys.executable, "server.py", "--no-browser", "--port", str(port)],
                           cwd=BASE, env=env, stdout=log, stderr=log)
    try:
        if not wait_health(port):
            print("[FAIL] 临时服务未启动")
            try:
                log.flush()
                with open(SERVER_LOG, "r", encoding="utf-8", errors="replace") as f:
                    print(f.read()[-3000:])
            except Exception:
                pass
            return 1
        # 3) 接口
        p = subprocess.run([sys.executable, "apitest.py", str(port)], cwd=BASE, env=env)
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
        log.close()
        cleanup_db()
        if os.path.exists(SERVER_LOG):
            os.remove(SERVER_LOG)

    print("\n" + "=" * 60)
    print("全量测试结果：", "全部通过" if ok_all else "有失败项，请查看上面输出")
    print("=" * 60)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
