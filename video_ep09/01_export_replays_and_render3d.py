#!/usr/bin/env python3
"""第一步：导出第 9 集离线回放 JSON，并调用官方 render3d.py 渲染 1080p 30fps 无声 3D 镜头。"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent
REPLAY_DIR = OUT_DIR / "replays"
RENDER_DIR = OUT_DIR / "renders"
BRIDGE_DIR = ROOT / "bridge"
WS_DIR = BRIDGE_DIR / "workspace"
SUB_DIR = ROOT / "submissions" / "bridge" / "sensenova"


def run(cmd, cwd=None):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def ensure_engine():
    exe = WS_DIR / "bridge_sim.exe"
    if not exe.exists():
        print("未检测到 bridge_sim.exe，正在编译物理引擎...")
        run([sys.executable, str(BRIDGE_DIR / "build_engine.py")], cwd=BRIDGE_DIR)


def export_replays():
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("1", SUB_DIR / "level1.json", WS_DIR / "levels/1/sample3.json", REPLAY_DIR / "L1_sensenova_s3.json"),
        ("2", SUB_DIR / "level2.json", WS_DIR / "levels/2/sample2.json", REPLAY_DIR / "L2_sensenova_s2.json"),
        ("3", SUB_DIR / "level3.json", WS_DIR / "levels/3/sample3.json", REPLAY_DIR / "L3_sensenova_s3.json"),
    ]
    for lv, design, sc, out_json in jobs:
        run([sys.executable, "bridge.py", "run", lv, str(design), str(sc), "--replay", str(out_json)], cwd=WS_DIR)

    # L7 守桥：Nova 娘决赛桥 vs DeepSeek 捣蛋车
    run([
        sys.executable, "saboteur.py", "duel",
        str(SUB_DIR / "final_bridge.json"),
        str(BRIDGE_DIR / "designs/deepseek/saboteur.json"),
        "--replay", str(REPLAY_DIR / "L7_def_sensenova_vs_deepseek.json"),
    ], cwd=WS_DIR)

    # L7 进攻：Sol 6.2 决赛桥 vs Nova 娘 943 块小铁盒
    run([
        sys.executable, "saboteur.py", "duel",
        str(BRIDGE_DIR / "designs/sol62/final_bridge.json"),
        str(SUB_DIR / "saboteur.json"),
        "--replay", str(REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json"),
    ], cwd=WS_DIR)


def render_clips(renderer_script: Path, fps: int = 30, ss: int = 2):
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((OUT_DIR / "render_3d_clips.json").read_text(encoding="utf-8"))
    for clip in cfg["clips"]:
        replay_path = (OUT_DIR / "renders" / clip["file"]).resolve()
        if not replay_path.exists():
            replay_path = (REPLAY_DIR / Path(clip["file"]).name).resolve()
        single_cfg = OUT_DIR / f"_tmp_{clip['name']}.json"
        clip_copy = dict(clip)
        clip_copy["file"] = str(replay_path)
        single_cfg.write_text(json.dumps([clip_copy], ensure_ascii=False, indent=2), encoding="utf-8")
        out_mp4 = RENDER_DIR / f"{clip['name']}.mp4"
        try:
            run([
                sys.executable, str(renderer_script),
                "--config", str(single_cfg),
                "--fps", str(fps),
                "--ss", str(ss),
                "-o", str(out_mp4),
            ], cwd=renderer_script.parent.parent)
        finally:
            single_cfg.unlink(missing_ok=True)


def main():
    ensure_engine()
    export_replays()

    # 查找 meow-ai-arena/bridge/renderer/src/render3d.py
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        ROOT / "bridge/renderer/src/render3d.py",
    ]
    renderer = next((p for p in candidates if p.is_file()), None)
    if renderer is None:
        print("\n✅ 5 份回放 JSON 已导出至:", REPLAY_DIR)
        print("⚠️ 未找到 render3d.py。请克隆官方仓库并安装渲染依赖后重跑：")
        print("   git clone https://github.com/chen-006/meow-ai-arena.git ~/Downloads/meow-ai-arena")
        print("   cd ~/Downloads/meow-ai-arena/bridge/renderer && npm install && pip install playwright")
        print("   MEOW_ARENA_DIR=~/Downloads/meow-ai-arena python3 video_ep09/01_export_replays_and_render3d.py")
        return

    render_clips(renderer)
    print("\n✅ 全部 5 段 1080p 3D 镜头渲染完成:", RENDER_DIR)


if __name__ == "__main__":
    main()
