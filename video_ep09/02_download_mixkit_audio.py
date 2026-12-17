#!/usr/bin/env python3
"""第二步：按 meow-ai-arena/audio/music.md 的官方编号下载第 9 集所需 Mixkit BGM 与 SFX。"""
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "assets"
BGM_DIR = OUT_DIR / "bgm"
SFX_DIR = OUT_DIR / "sfx"

BGM_IDS = {
    1140: "Funkee_Monkeee_intro",
    1029: "Funky_Martian_main",
    1142: "Gummies_main2",
    62: "Bold_and_Brash_rank",
    471: "Rising_Forest_outro",
}

SFX_IDS = {
    2918: "whoosh_fast",
    578: "joke_drums",
    1492: "whoosh_soft",
    3005: "pop_bubble",
    2958: "collapse",
    3141: "wood_drop",
    1538: "car_pass",
    2182: "tension_hit",
    1999: "coin_win",
    1484: "engine_rev",
    1993: "coin_ding",
    2884: "water_splash",
    1687: "metal_impact",
    2980: "metal_clang",
}

HEADERS = {"User-Agent": "Mozilla/5.0"}


def download(url: str, dst: Path):
    if dst.exists() and dst.stat().st_size > 1024:
        print(f"[跳过] {dst.name}")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp, open(dst, "wb") as f:
            f.write(resp.read())
        print(f"[完成] {dst.name} ({dst.stat().st_size // 1024} KB)")
    except Exception as e:
        print(f"[失败] {url} -> {e}")


def main():
    for bid, label in BGM_IDS.items():
        download(f"https://assets.mixkit.co/music/{bid}/{bid}.mp3", BGM_DIR / f"{bid}_{label}.mp3")
    for sid, label in SFX_IDS.items():
        download(f"https://assets.mixkit.co/active_storage/sfx/{sid}/{sid}-preview.mp3", SFX_DIR / f"{sid}_{label}.mp3")
    print("\n✅ Mixkit 音频素材下载完毕。")


if __name__ == "__main__":
    main()
