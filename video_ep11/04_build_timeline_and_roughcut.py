#!/usr/bin/env python3
"""第四步：生成第 11 集 SRT/双色 ASS 字幕、剪辑轨 CSV、4 条分轨、-14 LUFS 成品混音与 1080p 预览粗剪。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent / "scripts" / "media"))
from build_mix_and_roughcut import cli_main  # noqa: E402

if __name__ == "__main__":
    cli_main(BASE_DIR, "EP11")
