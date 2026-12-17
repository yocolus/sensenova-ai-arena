#!/usr/bin/env python3
"""第一步：跨平台检测/编译造桥引擎，导出第 9 集 9 份离线回放 JSON（含 L4 翻水与番外加时），并按需调用 render3d.py 出片。"""
from __future__ import annotations

import argparse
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
SUB_MAIN = ROOT / "submissions" / "bridge" / "sensenova"
SUB_OVERTIME = ROOT / "submissions" / "bridge" / "sensenova_overtime"
EXTRA_DESIGNS = OUT_DIR / "extra_designs"


def run(cmd, cwd=None):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def engine_runnable(exe_path: Path) -> bool:
    if not exe_path.is_file():
        return False
    try:
        r = subprocess.run([str(exe_path)], input="", capture_output=True, text=True, timeout=5)
        return r.returncode in (0, 1, 2)
    except OSError:
        return False


def ensure_engine(dry_run: bool = False):
    env_sim = os.environ.get("BRIDGE_SIM")
    exe = Path(env_sim) if env_sim else (WS_DIR / "bridge_sim.exe")
    if engine_runnable(exe):
        print(f"[引擎就绪] {exe}")
        return
    if dry_run:
        print(f"[DRY-RUN] 引擎未就绪或非当前平台二进制，实跑时将编译：{exe}")
        return
    print("未检测到当前平台可执行的 bridge_sim.exe，正在调用 build_engine.py 编译物理内核...")
    run([sys.executable, str(BRIDGE_DIR / "build_engine.py")], cwd=BRIDGE_DIR)


def export_replays(dry_run: bool = False):
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    run_jobs = [
        ("1", SUB_MAIN / "level1.json", WS_DIR / "levels/1/sample3.json", REPLAY_DIR / "L1_sensenova_s3.json"),
        ("2", SUB_MAIN / "level2.json", WS_DIR / "levels/2/sample2.json", REPLAY_DIR / "L2_sensenova_s2.json"),
        ("3", SUB_MAIN / "level3.json", WS_DIR / "levels/3/sample3.json", REPLAY_DIR / "L3_sensenova_s3.json"),
        ("4", EXTRA_DESIGNS / "L4_920bc9dd07bb.json", WS_DIR / "levels/4/sample1.json", REPLAY_DIR / "L4_sensenova_flip.json"),
        ("2", SUB_OVERTIME / "level2.json", WS_DIR / "levels/2/sample2.json", REPLAY_DIR / "L2_overtime_s2.json"),
    ]
    duel_jobs = [
        (SUB_MAIN / "final_bridge.json", BRIDGE_DIR / "designs/deepseek/saboteur.json", REPLAY_DIR / "L7_def_sensenova_vs_deepseek.json"),
        (SUB_MAIN / "final_bridge.json", BRIDGE_DIR / "designs/opus/saboteur.json", REPLAY_DIR / "L7_def_sensenova_vs_opus_main.json"),
        (BRIDGE_DIR / "designs/sol62/final_bridge.json", SUB_MAIN / "saboteur.json", REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json"),
        (SUB_OVERTIME / "final_bridge.json", BRIDGE_DIR / "designs/opus/saboteur.json", REPLAY_DIR / "L7_overtime_def_vs_opus.json"),
    ]

    for lv, design, sc, out_json in run_jobs:
        if not design.is_file():
            raise FileNotFoundError(f"缺少设计文件: {design}")
        if dry_run:
            print(f"[DRY-RUN] bridge.py run {lv} {design.name} -> {out_json.name}")
        else:
            # L4 翻水测试预期会失败(退出码 3)，只要写出 replay JSON 即算导出成功
            cmd = [sys.executable, "bridge.py", "run", lv, str(design), str(sc), "--replay", str(out_json), "-q"]
            print(">>", " ".join(str(c) for c in cmd))
            r = subprocess.run(cmd, cwd=WS_DIR)
            if r.returncode not in (0, 3) or not out_json.is_file():
                raise RuntimeError(f"导出回放失败 (rc={r.returncode}): {out_json}")

    for bridge_p, sab_p, out_json in duel_jobs:
        if not bridge_p.is_file() or not sab_p.is_file():
            raise FileNotFoundError(f"缺少攻防文件: {bridge_p} / {sab_p}")
        if dry_run:
            print(f"[DRY-RUN] saboteur.py duel {bridge_p.parent.name} vs {sab_p.parent.name} -> {out_json.name}")
        else:
            run([
                sys.executable, "saboteur.py", "duel",
                str(bridge_p), str(sab_p),
                "--replay", str(out_json), "-q",
            ], cwd=WS_DIR)


def find_renderer() -> Path | None:
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src/render3d.py",
        ROOT / "bridge/renderer/src/render3d.py",
    ]
    return next((p for p in candidates if str(p) and p.is_file()), None)


def render_clips(renderer_script: Path, fps: int = 30, ss: int = 2, dry_run: bool = False):
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((OUT_DIR / "render_3d_clips.json").read_text(encoding="utf-8"))
    for clip in cfg["clips"]:
        replay_name = Path(clip["file"]).name
        replay_path = (REPLAY_DIR / replay_name).resolve()
        clip_copy = dict(clip)
        use_analysis = bool(clip_copy.pop("analysis", False))
        clip_name = clip_copy.pop("name")
        clip_copy["file"] = str(replay_path)
        out_mp4 = RENDER_DIR / f"{clip_name}.mp4"

        cmd = [
            sys.executable, str(renderer_script),
            "--config", str(OUT_DIR / f"_tmp_{clip_name}.json"),
            "--fps", str(fps),
            "--ss", str(ss),
            "-o", str(out_mp4),
        ]
        if use_analysis:
            cmd.append("--analysis")

        if dry_run:
            print(f"[DRY-RUN] render3d {clip_name} (analysis={use_analysis}) -> {out_mp4.name}")
            continue

        if not replay_path.is_file():
            raise FileNotFoundError(f"找不到回放 JSON: {replay_path}")
        single_cfg = OUT_DIR / f"_tmp_{clip_name}.json"
        single_cfg.write_text(json.dumps([clip_copy], ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            run(cmd, cwd=renderer_script.parent.parent)
        finally:
            single_cfg.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-render", action="store_true", help="仅导出 9 份回放 JSON，不调用 render3d.py")
    ap.add_argument("--dry-run", action="store_true", help="检查路径、配置与参数但不执行耗时仿真或渲染")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--ss", type=int, default=2)
    args = ap.parse_args()

    ensure_engine(dry_run=args.dry_run)
    export_replays(dry_run=args.dry_run)

    if args.skip_render:
        print(f"\n✅ 已导出全部 9 份回放 JSON 至: {REPLAY_DIR}")
        return

    renderer = find_renderer()
    if renderer is None:
        print("\n✅ 9 份回放 JSON 已就绪:", REPLAY_DIR)
        print("⚠️ 未找到 meow-ai-arena/bridge/renderer/src/render3d.py，跳过 3D MP4 渲染。")
        print("   如需出 3D 视频，请克隆官方渲染器并设置 MEOW_ARENA_DIR 后重跑。")
        return

    render_clips(renderer, fps=args.fps, ss=args.ss, dry_run=args.dry_run)
    print("\n✅ 全部 10 段第 9 集 1080p 3D 镜头处理完成:", RENDER_DIR)


if __name__ == "__main__":
    main()
