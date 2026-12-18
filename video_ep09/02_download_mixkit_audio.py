#!/usr/bin/env python3
"""第二步：使用共享 Mixkit 缓存下载第 9 集 BGM 与 SFX（含 P2 纯享版放克曲目）。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from mixkit_assets import ensure_mixkit_assets  # noqa: E402

BGM_IDS = [1140, 1029, 1142, 62, 471, 140, 824, 1003]
SFX_IDS = [2918, 578, 1492, 3005, 2958, 3141, 1538, 2182, 1999, 1484, 1993, 2884, 1687, 2980, 2945, 2943, 1311]


def main():
    stats = ensure_mixkit_assets(
        BASE_DIR / "assets",
        BGM_IDS,
        SFX_IDS,
        peer_assets_dirs=[ROOT / "video_ep11" / "assets"],
    )
    print(f"\n✅ EP09 Mixkit 音频素材就绪: {stats}")
    if stats["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
