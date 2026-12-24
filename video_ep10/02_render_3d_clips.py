#!/usr/bin/env python3
"""批量调用原仓 battle/renderer/src/make_video.py 渲染 EP10 全部 1080p 30fps 3D 实机片段（断点续渲）。"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAKE_VIDEO = Path(os.environ.get("MEOW_ARENA_DIR", str(ROOT.parent / "meow-ai-arena"))) / "battle" / "renderer" / "src" / "make_video.py"
REPLAYS = ROOT / "video_ep10" / "replays"
CLIPS = ROOT / "video_ep10" / "renders" / "clips"
WORK = ROOT / "video_ep10" / "renders" / "_work"
LORD_JSON = ROOT / "art" / "sensenova-chan" / "05_体素小人" / "sensenova_voxel.json"

REAL_FONT = sorted(glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang*.ttc"))[0]

JOBS = [
    # (out_name, replay_name, t_from, t_to, names, use_lord)
    ("l1_formal", "l1_formal", 10, 25, "SenseNova,守军", False),
    ("l2_formal", "l2_formal", 5, 20, "SenseNova,守军", False),
    ("l3_cav_stuck", "l3_cav_stuck", 134, 150, "SenseNova,守军", False),
    ("l3_formal", "l3_formal", 128, 142, "SenseNova,守军", False),
    ("l4_lord_showcase", "l4_formal", 2, 16, "SenseNova,守军", True),
    ("l4_formal_snowball", "l4_formal", 27, 39, "SenseNova,守军", True),
    ("l4_formal_end", "l4_formal", 58, 69, "SenseNova,守军", True),
    ("l5_formal", "l5_formal", 6, 18, "SenseNova,镇山兽", False),
    ("l5_formal_end", "l5_formal", 27, 37, "SenseNova,镇山兽", False),
    ("bonus1_l3_autochess", "bonus1_l3_autochess", 66, 82, "纯自走棋版,守军", False),
    ("bonus2_l4_snowball", "bonus2_l4_snowball", 5, 30, "番外二,守军", True),
    ("duel_sn_qwen_sakura", "duel_sn_qwen_sakura", 0, 30, "SenseNova,Qwen4", False),
    ("duel_sn_qwen_river", "duel_sn_qwen_river", 12, 24, "SenseNova,Qwen4", False),
    ("duel_qwen_river_zone", "duel_sn_qwen_river", 55, 66, "SenseNova,Qwen4", False),
    ("duel_sn_deepseek_sakura", "duel_sn_deepseek_sakura", 14, 25, "SenseNova,DeepSeek", False),
    ("duel_sn_hydrogen_river", "duel_sn_hydrogen_river", 78, 90, "SenseNova,Hydrogen", False),
    ("melee_sn_tide", "melee_sn_tide", 36, 51, "SenseNova,Sol,Hydrogen,豆包", False),
]


def main() -> None:
    CLIPS.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["A12_FONT"] = REAL_FONT
    env["A12_WORK"] = str(WORK)

    t_all = time.time()
    for idx, (out_name, rp_name, t0, t1, names, use_lord) in enumerate(JOBS, 1):
        out_mp4 = CLIPS / f"{out_name}.mp4"
        if out_mp4.is_file() and out_mp4.stat().st_size > 200_000:
            print(f"[{idx}/{len(JOBS)}] SKIP cached {out_mp4.name}", flush=True)
            continue
        rp_path = REPLAYS / f"{rp_name}.wrp"
        cmd = [
            sys.executable, str(MAKE_VIDEO), str(rp_path),
            "-o", str(out_mp4),
            "--from", str(t0), "--to", str(t1),
            "--procs", "5", "--samples", "6",
            "--names", names,
        ]
        if use_lord:
            cmd += ["--lord", str(LORD_JSON)]
        print(f"[{idx}/{len(JOBS)}] RENDER {out_name} ({t0}->{t1}s, lord={use_lord})...", flush=True)
        ts = time.time()
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"  FAIL {out_name}: {(r.stdout + r.stderr)[-800:]}", flush=True)
            raise SystemExit(1)
        print(f"  [OK] {out_mp4.name} ({out_mp4.stat().st_size / 1e6:.1f} MB) in {time.time() - ts:.1f}s", flush=True)

    print(f"ALL {len(JOBS)} CLIPS DONE in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
