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
        ("1", EXTRA_DESIGNS / "L1_e7c51d151702.json", WS_DIR / "levels/1/sample1.json", REPLAY_DIR / "L1_sensenova_fail_collapse.json"),
        ("2", EXTRA_DESIGNS / "L2_bb015ffadf65.json", WS_DIR / "levels/2/sample1.json", REPLAY_DIR / "L2_sensenova_fail_collapse.json"),
        ("3", EXTRA_DESIGNS / "L3_654d9fcb8688.json", WS_DIR / "levels/3/sample1.json", REPLAY_DIR / "L3_sensenova_fail_rush_chaos.json"),
        ("2", SUB_OVERTIME / "level2.json", WS_DIR / "levels/2/sample2.json", REPLAY_DIR / "L2_overtime_s2.json"),
        ("4", BRIDGE_DIR / "designs/kimi/level4.json", WS_DIR / "levels/4/sample1.json", REPLAY_DIR / "L4_cameo_kimi_drawbridge.json"),
    ]
    duel_jobs = [
        (SUB_MAIN / "final_bridge.json", BRIDGE_DIR / "designs/deepseek/saboteur.json", REPLAY_DIR / "L7_def_sensenova_vs_deepseek.json"),
        (SUB_MAIN / "final_bridge.json", BRIDGE_DIR / "designs/opus/saboteur.json", REPLAY_DIR / "L7_def_sensenova_vs_opus_main.json"),
        (BRIDGE_DIR / "designs/sol62/final_bridge.json", SUB_MAIN / "saboteur.json", REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json"),
        (SUB_OVERTIME / "final_bridge.json", BRIDGE_DIR / "designs/opus/saboteur.json", REPLAY_DIR / "L7_overtime_def_vs_opus.json"),
        (BRIDGE_DIR / "designs/hunyuan/final_bridge.json", BRIDGE_DIR / "designs/opus/saboteur.json", REPLAY_DIR / "L7_cameo_hunyuan_vs_opus.json"),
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
                sys.executable, "bridge.py", "duel",
                str(bridge_p), str(sab_p),
                "--replay", str(out_json), "--no-archive",
            ], cwd=WS_DIR)


def find_renderer() -> Path | None:
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src/render3d.py",
        ROOT / "bridge/renderer/src/render3d.py",
    ]
    return next((p for p in candidates if str(p) and p.is_file()), None)


def render_clips(renderer_script: Path, fps: int = 30, ss: int = 2, dry_run: bool = False, force: bool = False):
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((OUT_DIR / "render_clips.json").read_text(encoding="utf-8"))
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("A12_BROWSER"):
        env["A12_BROWSER"] = "chromium"
    if not env.get("A12_FONT"):
        for cand_font in (
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ):
            if Path(cand_font).is_file():
                env["A12_FONT"] = cand_font
                break

    for clip in cfg["clips"]:
        replay_name = Path(clip["file"]).name
        replay_path = (REPLAY_DIR / replay_name).resolve()
        clip_copy = dict(clip)
        use_analysis = bool(clip_copy.pop("analysis", False))
        clip_name = clip_copy.pop("name")
        clip_copy["file"] = str(replay_path)
        out_mp4 = RENDER_DIR / f"{clip_name}.mp4"

        if not force and not dry_run and out_mp4.is_file() and out_mp4.stat().st_size > 50_000:
            print(f"[跳过已渲染] {out_mp4.name}")
            continue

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
            print(">>", " ".join(str(c) for c in cmd))
            subprocess.run(cmd, cwd=renderer_script.parent.parent, env=env, check=True)
        finally:
            single_cfg.unlink(missing_ok=True)


def _make_split_overlay(
    left_tag: str,
    left_sub: str,
    right_tag: str,
    right_sub: str,
    out_png: Path,
):
    """生成 1920×1080 极简分屏遮罩（全桥完整无裁切 932×524 双视口 + 顶栏对比，无底部冗余总结条）。"""
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, str(ROOT / "scripts/media"))
    from render_data_cards import find_font

    W, H = 1920, 1080
    vw, vh = 932, 524
    lx, rx, vy = 20, 968, 240

    bg = Image.new("RGBA", (W, H), (11, 15, 26, 255))
    punch = Image.new("L", (W, H), 255)
    pm = ImageDraw.Draw(punch)
    pm.rounded_rectangle([lx, vy, lx + vw - 1, vy + vh - 1], radius=14, fill=0)
    pm.rounded_rectangle([rx, vy, rx + vw - 1, vy + vh - 1], radius=14, fill=0)
    bg.putalpha(punch)

    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(bg)
    d = ImageDraw.Draw(im)

    p_b, i_b = find_font(True)
    f_t = ImageFont.truetype(p_b, 30, index=i_b) if p_b else ImageFont.load_default()
    f_s = ImageFont.truetype(p_b, 21, index=i_b) if p_b else ImageFont.load_default()
    f_vs = ImageFont.truetype(p_b, 28, index=i_b) if p_b else ImageFont.load_default()

    # Viewport borders & 4px center gold divider
    d.rounded_rectangle([lx - 2, vy - 2, lx + vw + 1, vy + vh + 1], radius=15, outline=(251, 113, 133, 210), width=2)
    d.rounded_rectangle([rx - 2, vy - 2, rx + vw + 1, vy + vh + 1], radius=15, outline=(245, 196, 81, 220), width=2)
    d.rectangle([958, vy, 961, vy + vh], fill=(245, 196, 81, 240))

    # Left crimson header card (y=124..216)
    d.rounded_rectangle([20, 124, 908, 216], radius=16, fill=(28, 12, 22, 232), outline=(251, 113, 133, 240), width=2)
    d.text((44, 152), left_tag, fill=(253, 164, 175, 255), font=f_t, anchor="lm")
    d.text((44, 189), left_sub, fill=(226, 232, 240, 235), font=f_s, anchor="lm")

    # Right emerald-gold header card (y=124..216)
    d.rounded_rectangle([1012, 124, 1900, 216], radius=16, fill=(10, 32, 26, 232), outline=(245, 196, 81, 245), width=2)
    d.text((1876, 152), right_tag, fill=(253, 224, 71, 255), font=f_t, anchor="rm")
    d.text((1876, 189), right_sub, fill=(167, 243, 208, 245), font=f_s, anchor="rm")

    # Center VS emblem
    d.ellipse([920, 130, 1000, 210], fill=(196, 30, 68, 255), outline=(245, 196, 81, 255), width=4)
    d.text((960, 170), "VS", fill=(255, 255, 255, 255), font=f_vs, anchor="mm")

    im.save(out_png)


def build_split_screens(force: bool = False):
    """基于同帧起跑的正赛/加时赛对 Opus 渲染结果，自动合成完整无裁切双视口 1920×1080 左右同步分屏成片。"""
    pairs = [
        (
            RENDER_DIR / "clip06_L7_main_analysis_v4.mp4",
            RENDER_DIR / "clip10_L7_overtime_vs_opus_analysis.mp4",
            RENDER_DIR / "clip_split_opus_analysis.mp4",
            1.0,
            "正赛 · 4 层 244 杆",
            "23,842 元 · 自重 96%",
            "加时赛 · 3 层 169 杆",
            "20,471 元 · 省 3,371 元",
        ),
        (
            RENDER_DIR / "clip06b_L7_main_vs_opus_sync.mp4",
            RENDER_DIR / "clip09b_L7_overtime_vs_opus_sync.mp4",
            RENDER_DIR / "clip_split_opus_slowmo.mp4",
            1.0,
            "正赛 4 层重桥",
            "断 54 根 · 失守",
            "加时赛 3 层新桥",
            "97.9% · 0 断杆",
        ),
    ]
    for left_mp4, right_mp4, out_mp4, speed_factor, lt, ls, rt, rs in pairs:
        if not left_mp4.is_file() or not right_mp4.is_file():
            continue
        if not force and out_mp4.is_file() and out_mp4.stat().st_size > 50_000:
            print(f"[跳过已合成分屏] {out_mp4.name}")
            continue
        ov_png = RENDER_DIR / f"_tmp_ov_{out_mp4.stem}.png"
        _make_split_overlay(lt, ls, rt, rs, ov_png)
        pts_expr = f"setpts=PTS/{speed_factor:.3f}" if speed_factor < 0.99 else "null"
        fc = (
            f"[0:v]{pts_expr},scale=932:524[L];"
            f"[1:v]{pts_expr},scale=932:524[R];"
            f"[2:v][L]overlay=x=20:y=240:shortest=1[ML];"
            f"[ML][R]overlay=x=968:y=240:shortest=1[MR];"
            f"[MR][3:v]overlay=0:0:shortest=1,fps=30,format=yuv420p[V]"
        )
        try:
            run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(left_mp4), "-i", str(right_mp4),
                "-f", "lavfi", "-t", "20", "-i", "color=c=#0B0F1A:s=1920x1080:r=30",
                "-loop", "1", "-i", str(ov_png),
                "-filter_complex", fc, "-map", "[V]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                "-movflags", "+faststart", str(out_mp4),
            ])
        finally:
            ov_png.unlink(missing_ok=True)
        print(f"✅ 已合成左右同步分屏: {out_mp4.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-render", action="store_true", help="仅导出 9 份回放 JSON，不调用 render3d.py")
    ap.add_argument("--dry-run", action="store_true", help="检查路径、配置与参数但不执行耗时仿真或渲染")
    ap.add_argument("--force", action="store_true", help="强制重渲已存在的 MP4")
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

    render_clips(renderer, fps=args.fps, ss=args.ss, dry_run=args.dry_run, force=args.force)
    if not args.dry_run:
        build_split_screens(force=args.force)
    print("\n✅ 全部第 9 集 1080p 3D 镜头与左右同步分屏处理完成:", RENDER_DIR)


if __name__ == "__main__":
    main()
