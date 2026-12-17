#!/usr/bin/env python3
"""第二步：使用共享 Mixkit 缓存复用/下载第 11 集 BGM 与 SFX（100% 命中 EP09 共享文件）。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from mixkit_assets import ensure_mixkit_assets  # noqa: E402

BGM_IDS = [1140, 1029, 1142, 62, 471, 140, 824, 1003]
SFX_IDS = [2918, 1492, 3005, 3141, 2958, 1538, 578, 2884, 1999, 1484, 1993, 1687, 2980]


def main():
    stats = ensure_mixkit_assets(
        BASE_DIR / "assets",
        BGM_IDS,
        SFX_IDS,
        peer_assets_dirs=[ROOT / "video_ep09" / "assets"],
    )
    print(f"\n✅ EP11 Mixkit 音频素材就绪: {stats}")
    if stats["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
