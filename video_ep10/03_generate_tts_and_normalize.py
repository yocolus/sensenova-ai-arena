#!/usr/bin/env python3
"""生成 EP10《纸上谈兵》配音（审片期仅用 --preview-edge-tts 零额度预览）。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent / "scripts" / "media"))
from tts_pipeline import cli_main  # noqa: E402

if __name__ == "__main__":
    cli_main(BASE_DIR)
