#!/usr/bin/env python3
"""第三步：生成第 11 集 EP14 工业级配音（旁白 Charon + SenseNova 及客串 AI 娘独立女声，强制禁用降速违禁词）。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent / "scripts" / "media"))
from tts_pipeline import cli_main  # noqa: E402

if __name__ == "__main__":
    cli_main(BASE_DIR)
