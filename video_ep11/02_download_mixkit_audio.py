#!/usr/bin/env python3
"""第二步：下载或复用 Ep9 已下载的 Mixkit 官方 BGM 与音效素材。"""
import shutil
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
EP09_ASSETS = BASE_DIR.parent / "video_ep09" / "assets"
BGM_DIR = BASE_DIR / "assets" / "bgm"
SFX_DIR = BASE_DIR / "assets" / "sfx"

BGM_IDS = [1140, 1029, 1142, 62, 471]
SFX_IDS = [2918, 1492, 3005, 3141, 2958, 1538, 578, 2884, 1999, 1484, 1993, 1687, 2980]
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def fetch_or_reuse(url: str, dst: Path, reuse_src: Path):
    if dst.exists() and dst.stat().st_size > 0:
        print(f"[跳过] {dst.name}")
        return
    if reuse_src.exists() and reuse_src.stat().st_size > 0:
        shutil.copy2(reuse_src, dst)
        print(f"[复用 Ep9] {dst.name}")
        return
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dst.write_bytes(resp.read())
    print(f"[下载] {dst.name}")


def main():
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    for bid in BGM_IDS:
        fetch_or_reuse(
            f"https://assets.mixkit.co/music/{bid}/{bid}.mp3",
            BGM_DIR / f"mixkit_{bid}.mp3",
            EP09_ASSETS / "bgm" / f"mixkit_{bid}.mp3",
        )
    for sid in SFX_IDS:
        fetch_or_reuse(
            f"https://assets.mixkit.co/active_storage/sfx/{sid}/{sid}-preview.mp3",
            SFX_DIR / f"sfx_{sid}.mp3",
            EP09_ASSETS / "sfx" / f"sfx_{sid}.mp3",
        )
    print(f"\n✅ 音频素材已就绪：{BGM_DIR.parent}")


if __name__ == "__main__":
    main()
