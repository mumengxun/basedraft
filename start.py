#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BaseDraft cross-platform launcher.

Usage:
    python start.py [--no-browser] [--port 8770]

The launcher only checks the Python version and project layout, then hands
control to 02-产品/server.py. It has no third-party dependencies.
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(ROOT, "02-产品")


def main() -> int:
    if sys.version_info < (3, 10):
        print("BaseDraft needs Python 3.10 or newer.")
        print("Current: %s" % sys.version.split()[0])
        return 1
    server = os.path.join(APP_DIR, "server.py")
    if not os.path.isfile(server):
        print("Project layout is incomplete: 02-产品/server.py was not found.")
        print("Please run this file from the repository root.")
        return 1
    os.chdir(APP_DIR)
    try:
        return subprocess.call([sys.executable, "server.py", *sys.argv[1:]])
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
