#!/usr/bin/env python3
"""共享 Mixkit BGM / SFX 资产管理：统一命名 {id}_{label}.mp3 并跨集复用 assets_shared/mixkit/。"""
from __future__ import annotations

import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SHARED_DIR = ROOT / "assets_shared" / "mixkit"

BGM_CATALOG = {
    1140: ("Funkee_Monkeee_intro", "Funkee Monkeee", "Michael Ramir C."),
    1029: ("Funky_Martian_main", "Funky Martian", "Michael Ramir C."),
    1142: ("Gummies_main2", "Gummies", "Michael Ramir C."),
    62: ("Bold_and_Brash_rank", "Bold and Brash", "Ahjay Stelino"),
    471: ("Rising_Forest_outro", "Rising Forest", "Diego Nava"),
    140: ("Cyberpunk_City_p2", "Cyberpunk City", "Alejandro Magana (A. M.)"),
    824: ("Bob_p2", "Bob", "Michael Ramir C."),
    1003: ("Keep_the_Funk_ON_p2", "Keep the Funk ON", "Michael Ramir C."),
}

SFX_CATALOG = {
    2918: ("whoosh_fast", "Epic movie trailer whoosh impact"),
    578: ("joke_drums", "Joke drums"),
    1492: ("whoosh_soft", "Cinematic whoosh fast transition"),
    3005: ("pop_bubble", "Explainer video pops whoosh light pop"),
    2958: ("collapse", "Collapsing structure"),
    3141: ("wood_drop", "Small wood plank pile drop"),
    1538: ("car_pass", "Fast car drive by"),
    2182: ("tension_hit", "Wood hard hit"),
    1999: ("coin_win", "Gold coin prize"),
    1484: ("engine_rev", "Speeding swoosh"),
    1993: ("coin_ding", "Clinking coins"),
    2884: ("water_splash", "Funny cartoon splash"),
    1687: ("metal_impact", "Dramatic metal explosion impact"),
    2980: ("metal_clang", "Factory metal hard hit"),
    2945: ("twig_break", "Twig breaking"),
    2943: ("branch_break", "Tree branch brake"),
    1311: ("water_splash_real", "Water splash"),
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def find_existing(kind: str, item_id: int, label: str, extra_dirs: list[Path] | None = None) -> Path | None:
    sub = "bgm" if kind == "bgm" else "sfx"
    canonical = f"{item_id}_{label}.mp3"
    legacy = f"{'mixkit' if kind == 'bgm' else 'sfx'}_{item_id}.mp3"
    search_dirs = [SHARED_DIR / sub]
    if extra_dirs:
        search_dirs.extend(d / sub for d in extra_dirs)
    for d in search_dirs:
        for name in (canonical, legacy):
            p = d / name
            if p.is_file() and p.stat().st_size > 1024:
                return p
    return None


def _download_file(url: str, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    if len(data) <= 1024:
        raise RuntimeError(f"下载内容异常过小 ({len(data)} bytes): {url}")
    dst.write_bytes(data)


def ensure_mixkit_assets(
    ep_assets_dir: Path,
    bgm_ids: list[int],
    sfx_ids: list[int],
    peer_assets_dirs: list[Path] | None = None,
) -> dict:
    (SHARED_DIR / "bgm").mkdir(parents=True, exist_ok=True)
    (SHARED_DIR / "sfx").mkdir(parents=True, exist_ok=True)
    (ep_assets_dir / "bgm").mkdir(parents=True, exist_ok=True)
    (ep_assets_dir / "sfx").mkdir(parents=True, exist_ok=True)

    search_dirs = [ep_assets_dir] + (peer_assets_dirs or [])
    stats = {"reused": 0, "downloaded": 0, "failed": 0}

    for kind, ids, catalog in (("bgm", bgm_ids, BGM_CATALOG), ("sfx", sfx_ids, SFX_CATALOG)):
        for mid in ids:
            label = catalog[mid][0]
            fname = f"{mid}_{label}.mp3"
            shared_dst = SHARED_DIR / kind / fname
            ep_dst = ep_assets_dir / kind / fname

            if ep_dst.is_file() and ep_dst.stat().st_size > 1024:
                if not shared_dst.is_file():
                    shutil.copy2(ep_dst, shared_dst)
                print(f"[跳过] {kind}/{fname}")
                stats["reused"] += 1
                continue

            src = find_existing(kind, mid, label, search_dirs)
            if src is not None:
                if not shared_dst.is_file():
                    shutil.copy2(src, shared_dst)
                shutil.copy2(shared_dst, ep_dst)
                print(f"[复用共享缓存] {kind}/{fname} <- {src}")
                stats["reused"] += 1
                continue

            url = (
                f"https://assets.mixkit.co/music/{mid}/{mid}.mp3"
                if kind == "bgm"
                else f"https://assets.mixkit.co/active_storage/sfx/{mid}/{mid}-preview.mp3"
            )
            try:
                _download_file(url, shared_dst)
                shutil.copy2(shared_dst, ep_dst)
                print(f"[下载] {kind}/{fname} ({shared_dst.stat().st_size // 1024} KB)")
                stats["downloaded"] += 1
            except Exception as e:
                print(f"[失败] {url} -> {e}")
                stats["failed"] += 1

    return stats
