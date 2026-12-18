#!/usr/bin/env python3
"""V5.4 全片卡顿根治 + 分镜同步精准修复 + L7 小铁盒近景特写 + Grok 同构对比强化：
1. 彻底清除所有 ffmpeg setpts 减速造成的 9–20fps 抽帧卡顿，全部由 theater3d.js 原生 30fps 渲染；
2. 解决 21（L2 初稿炸裂未落在镜头内）、00a、11、22a、22b/24、28a、28b、32（Sol 3合1 30fps重制）、
   35（4窗消除1.10倍卡顿）、36a（L7 小铁盒车身近景特写）、36b/37（DS vs 小铁盒无空尾）、46（Opus砸断54杆卡准）；
3. 同步提取并写入 V5.4 全部新增镜头的精确物理音效事件到 physics_sfx_events.json。
"""
from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = Path(__file__).resolve().parent
REPLAY_DIR = EP_DIR / "replays"
RENDER_DIR = EP_DIR / "renders"
V54_TMP = RENDER_DIR / "v54_tmp"
GRID_DIR = RENDER_DIR / "l7_grid"

sys.path.insert(0, str(ROOT / "scripts" / "media"))
from render_data_cards import find_font  # noqa: E402


def find_renderer() -> Path:
    for p in (
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src/render3d.py",
    ):
        if str(p) and p.is_file():
            return p
    raise FileNotFoundError("未找到 meow-ai-arena render3d.py")


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("A12_BROWSER"):
        env["A12_BROWSER"] = "chromium"
    if not env.get("A12_FONT"):
        for cand in (
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ):
            if Path(cand).is_file():
                env["A12_FONT"] = cand
                break
    return env


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def dur_of(p: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)]
        ).strip()
    )


def render_single(
    renderer: Path,
    env: dict[str, str],
    clip_cfg: dict,
    out_mp4: Path,
    analysis: bool = False,
    force: bool = False,
):
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已渲染] {out_mp4.name}")
        return
    V54_TMP.mkdir(parents=True, exist_ok=True)
    tmp_cfg = V54_TMP / f"_cfg_{out_mp4.stem}.json"
    tmp_cfg.write_text(json.dumps([clip_cfg], ensure_ascii=False, indent=2), encoding="utf-8")
    cmd = [
        sys.executable, str(renderer),
        "--config", str(tmp_cfg),
        "--fps", "30",
        "--ss", "2",
        "-o", str(out_mp4),
    ]
    if analysis:
        cmd.append("--analysis")
    try:
        run(cmd, cwd=renderer.parent.parent, env=env)
    finally:
        tmp_cfg.unlink(missing_ok=True)


def circle_avatar(rel_path: str, size: int, border_rgb: tuple[int, int, int]) -> Image.Image:
    im = Image.open(ROOT / rel_path).convert("RGBA")
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        im = im.crop(((w - side) // 2, max(0, int(h * 0.04)), (w - side) // 2 + side, max(0, int(h * 0.04)) + side))
    im = im.resize((size - 4, size - 4), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size - 4, size - 4), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 5, size - 5], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse([0, 0, size - 1, size - 1], fill=(15, 23, 42, 255), outline=(*border_rgb, 255), width=3)
    out.paste(im, (2, 2), mask)
    return out


def make_clean_split_frame(
    kicker: str,
    left_title: str,
    left_metric: str,
    left_avatar: str,
    left_rgb: tuple[int, int, int],
    right_title: str,
    right_metric: str,
    right_avatar: str,
    right_rgb: tuple[int, int, int],
    out_png: Path,
    with_vs: bool = False,
):
    W, H = 1920, 1080
    vw, vh = 936, 526
    lx, rx, vy = 18, 966, 238

    bg = Image.new("RGBA", (W, H), (10, 14, 24, 255))
    punch = Image.new("L", (W, H), 255)
    pm = ImageDraw.Draw(punch)
    pm.rounded_rectangle([lx, vy, lx + vw, vy + vh], radius=16, fill=0)
    pm.rounded_rectangle([rx, vy, rx + vw, vy + vh], radius=16, fill=0)
    bg.putalpha(punch)

    d = ImageDraw.Draw(bg)
    p_bold, idx_bold = find_font(True)
    p_reg, idx_reg = find_font(False)
    f_kicker = ImageFont.truetype(p_bold, 26, index=idx_bold)
    f_title = ImageFont.truetype(p_bold, 36, index=idx_bold)
    f_metric = ImageFont.truetype(p_reg, 27, index=idx_reg)
    f_vs = ImageFont.truetype(p_bold, 30, index=idx_bold)

    d.rectangle([28, 36, 36, 74], fill=(245, 196, 81, 255))
    d.text((52, 55), kicker, fill=(241, 245, 249, 250), font=f_kicker, anchor="lm")

    for x0, title, metric, av_rel, col in (
        (lx, left_title, left_metric, left_avatar, left_rgb),
        (rx, right_title, right_metric, right_avatar, right_rgb),
    ):
        av = circle_avatar(av_rel, 74, col)
        bg.alpha_composite(av, (x0 + 8, vy - 102))
        d.text((x0 + 96, vy - 82), title, fill=(255, 255, 255, 255), font=f_title, anchor="lm")
        d.text((x0 + 96, vy - 40), metric, fill=(*col, 255), font=f_metric, anchor="lm")
        d.rectangle([x0, vy - 8, x0 + vw, vy - 4], fill=(*col, 225))
        d.rounded_rectangle([x0 - 2, vy - 2, x0 + vw + 2, vy + vh + 2], radius=18, outline=(*col, 185), width=3)

    d.line([(W // 2, vy), (W // 2, vy + vh)], fill=(250, 204, 21, 140), width=3)
    if with_vs:
        d.ellipse([W // 2 - 36, vy - 122, W // 2 + 36, vy - 50], fill=(190, 18, 60, 255), outline=(250, 204, 21, 255), width=4)
        d.text((W // 2, vy - 86), "VS", fill=(255, 255, 255, 255), font=f_vs, anchor="mm")
    bg.save(out_png)


def make_floating_badge(
    text: str,
    bg_rgb: tuple[int, int, int],
    fg_rgb: tuple[int, int, int],
    out_png: Path,
    rotate_deg: float = 0.0,
    font_size: int = 30,
    outline_rgb: tuple[int, int, int] | None = None,
):
    p_bold, idx_bold = find_font(True)
    font = ImageFont.truetype(p_bold, font_size, index=idx_bold)
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    tw = int(ImageDraw.Draw(dummy).textlength(text, font=font))
    bw, bh = tw + 40, font_size + 24
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(
        [0, 0, bw - 1, bh - 1],
        radius=12,
        fill=(*bg_rgb, 240),
        outline=((*outline_rgb, 255) if outline_rgb else None),
        width=(3 if outline_rgb else 0),
    )
    d.text((bw // 2, bh // 2), text, fill=(*fg_rgb, 255), font=font, anchor="mm")
    if abs(rotate_deg) > 0.1:
        im = im.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True)
    im.save(out_png)


def make_tag_overlay(text: str, accent_rgb: tuple[int, int, int], out_png: Path, sub_text: str = ""):
    p_bold, idx_bold = find_font(True)
    p_reg, idx_reg = find_font(False)
    f_main = ImageFont.truetype(p_bold, 30, index=idx_bold)
    f_sub = ImageFont.truetype(p_reg, 21, index=idx_reg)
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tw = int(d.textlength(text, font=f_main))
    sw = int(d.textlength(sub_text, font=f_sub)) if sub_text else 0
    bw = max(tw, sw) + 52
    bh = 86 if sub_text else 56
    bx, by = 32, 98
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12, fill=(10, 14, 24, 218), outline=(*accent_rgb, 200), width=2)
    d.rectangle([bx, by + 10, bx + 6, by + bh - 10], fill=(*accent_rgb, 255))
    if sub_text:
        d.text((bx + 26, by + 27), text, fill=(255, 255, 255, 255), font=f_main, anchor="lm")
        d.text((bx + 26, by + 62), sub_text, fill=(*accent_rgb, 255), font=f_sub, anchor="lm")
    else:
        d.text((bx + 26, by + bh // 2), text, fill=(255, 255, 255, 255), font=f_main, anchor="lm")
    im.save(out_png)


def build_base_3d_clips(renderer: Path, env: dict[str, str], force: bool = False):
    # 1. 00a Cold open L2 boom (slot 3.22s)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_sensenova_fail_collapse.json").resolve()),
        "t0": 0.25, "t1": 2.35, "title": "", "sub": "",
        "build": False, "speed": 0.85,
        "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.5},
        "slow": [{"a": 0.78, "b": 1.48, "rate": 0.36, "zoom": 0.72}],
        "cam": {
            "fill": 0.88, "push": 0.14,
            "shake": [{"t": 0.80, "amp": 0.85, "dur": 0.55, "freq": 26}],
        },
        "flash": [{"t": 0.80, "dur": 0.16, "a": 0.72, "color": "#fff5e0"}],
        "hud": False, "bg": "canyon",
    }, RENDER_DIR / "clip_cold_l2_boom_v54.mp4", force=force)

    # 2. 11 L1 fail collapse (slot 9.25s, native 30fps without setpts*1.52)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L1_sensenova_fail_collapse.json").resolve()),
        "t0": 0.0, "t1": 5.4, "title": "", "sub": "",
        "build": {"pre": 4.4, "dist0": 2.0, "pitch0": 0.70, "yaw0": -0.58, "tags": True},
        "speed": 0.92,
        "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.4},
        "slow": [{"a": 1.05, "b": 1.95, "rate": 0.40, "zoom": 0.74}],
        "cam": {
            "fill": 0.84, "push": 0.08,
            "keys": [{"t": 0.0, "yaw": -0.22, "pitch": 0.18}, {"t": 5.4, "yaw": 0.10, "pitch": 0.14}],
            "shake": [{"t": 1.10, "amp": 0.32, "dur": 0.42, "freq": 22}],
        },
        "hud": True, "bg": "river",
    }, RENDER_DIR / "clip00a_L1_fail_collapse_v54.mp4", force=force)

    # 3. 21 L2 fail collapse (slot 11.76s, native 30fps; 1.13s 14-bar explosion lands cleanly inside 7.5-9.5s!)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_sensenova_fail_collapse.json").resolve()),
        "t0": 0.0, "t1": 4.8, "title": "", "sub": "",
        "build": {"pre": 5.0, "dist0": 2.3, "pitch0": 0.70, "yaw0": -0.60, "tags": False},
        "speed": 0.88,
        "breakGlow": {"color": "#ffd040", "dur": 0.48, "k": 3.8},
        "slow": [{"a": 0.74, "b": 1.50, "rate": 0.34, "zoom": 0.72}],
        "cam": {
            "fill": 0.86, "push": 0.08,
            "keys": [{"t": 0.0, "yaw": -0.22, "pitch": 0.18}, {"t": 4.8, "yaw": 0.10, "pitch": 0.13}],
            "shake": [{"t": 0.80, "amp": 0.55, "dur": 0.55, "freq": 24}],
        },
        "flash": [{"t": 0.80, "dur": 0.16, "a": 0.60, "color": "#fff5e0"}],
        "hud": True, "bg": "canyon",
    }, RENDER_DIR / "clip00b_L2_fail_collapse_v54.mp4", force=force)

    # 4. 22b + 24 L2 SenseNova canyon van (slot 8.92 + 3.23 = 12.15s, no empty bridge wait!)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_sensenova_s2.json").resolve()),
        "t0": 1.4, "t1": 11.1, "title": "", "sub": "",
        "build": False, "speed": 0.74, "slow": False,
        "cam": {
            "fill": 0.76, "push": 0.06,
            "track": {"v": 0, "t0": 3.0, "t1": 9.0, "w": 0.65, "wy": 0.18},
            "keys": [
                {"t": 1.4, "tx": 17.5, "yaw": 0.14, "pitch": 0.18},
                {"t": 7.8, "tx": 15.0, "yaw": -0.05, "pitch": 0.15},
                {"t": 11.1, "tx": 10.0, "yaw": -0.18, "pitch": 0.14},
            ],
        },
        "hud": True, "bg": "canyon",
    }, RENDER_DIR / "clip02_L2_canyon_van_v54.mp4", force=force)

    # 5. 28b L4 SenseNova flip (slot 7.81s, 30fps live flip through entire slot, zero frozen tail)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L4_sensenova_flip.json").resolve()),
        "t0": 0.0, "t1": 5.8, "title": "", "sub": "",
        "build": False, "speed": 0.72,
        "breakGlow": {"color": "#ffd040", "dur": 0.55, "k": 3.5},
        "slow": [{"a": 1.95, "b": 3.45, "rate": 0.42, "zoom": 0.76}],
        "cam": {
            "fill": 0.84, "push": 0.10,
            "keys": [
                {"t": 0.0, "yaw": 0.24, "pitch": 0.22},
                {"t": 3.4, "yaw": -0.04, "pitch": 0.14},
                {"t": 5.8, "yaw": -0.14, "pitch": 0.16},
            ],
            "shake": [{"t": 2.10, "amp": 0.68, "dur": 0.48, "freq": 22}],
        },
        "flash": [{"t": 2.10, "dur": 0.15, "a": 0.62, "color": "#e0f2fe"}],
        "hud": True, "bg": "bay",
    }, RENDER_DIR / "clip_l4_sn_flip_vs_sol_v54.mp4", force=force)

    # 6. 46 L7 main analysis (slot 10.44s, Opus smash lands cleanly at 6.5-10.3s!)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_def_sensenova_vs_opus_main.json").resolve()),
        "t0": 0.4, "t1": 9.8, "title": "", "sub": "",
        "build": False, "speed": 0.78,
        "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.5},
        "sabHi": True,
        "slow": [{"a": 5.55, "b": 6.80, "rate": 0.55, "zoom": 0.82}],
        "cam": {
            "fill": 0.86, "push": 0.08,
            "keys": [
                {"t": 0.4, "yaw": -0.14, "pitch": 0.18},
                {"t": 5.8, "yaw": 0.0, "pitch": 0.12},
                {"t": 9.8, "yaw": 0.14, "pitch": 0.14},
            ],
        },
        "hud": True, "bg": "bay",
    }, RENDER_DIR / "clip06_L7_main_analysis_v54.mp4", analysis=True, force=force)


def build_l2_grok_compare_v54(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l2_compare_grok_vs_sn_v54.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    grok_raw = V54_TMP / "l2_grok_v54_raw.mp4"
    sn_raw = V54_TMP / "l2_sn_v54_raw.mp4"
    cam = {
        "fill": 0.94, "push": 0.05,
        "keys": [{"t": 1.4, "yaw": -0.12, "pitch": 0.11}, {"t": 11.1, "yaw": 0.12, "pitch": 0.10}],
    }
    for rep_name, dst in (("L2_grok_s2.json", grok_raw), ("L2_sensenova_s2.json", sn_raw)):
        render_single(renderer, env, {
            "file": str((REPLAY_DIR / rep_name).resolve()),
            "t0": 1.4, "t1": 11.1, "title": "", "sub": "",
            "build": False, "speed": 0.68, "slow": False,
            "cam": cam, "hud": True, "bg": "canyon",
        }, dst, force=force)

    ov_png = V54_TMP / "ov_l2_grok_vs_sn_v54.png"
    make_clean_split_frame(
        kicker="第 2 关  同构对比 · 57 节点双层短木桁架",
        left_title="Grok 4.7",
        left_metric="底弦钢索  ¥15,450  排名 #5",
        left_avatar="art/guest_expressions/Grok/头像.png",
        left_rgb=(250, 204, 21),
        right_title="SenseNova 6.9 Flash",
        right_metric="底弦钢杆  ¥17,828  国产 #1",
        right_avatar="art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
        right_rgb=(251, 113, 133),
        out_png=ov_png,
        with_vs=True,
    )
    ptr_grok = V54_TMP / "ptr_grok_cable.png"
    ptr_sn = V54_TMP / "ptr_sn_steel.png"
    b_grok = V54_TMP / "badge_grok_997_v54.png"
    b_sn = V54_TMP / "badge_sn_839_v54.png"
    make_floating_badge("▲ 底弦换钢索 ¥70/m", (113, 63, 18), (254, 240, 138), ptr_grok, font_size=26, outline_rgb=(250, 204, 21))
    make_floating_badge("▲ 底弦用钢杆 ¥160/m", (136, 19, 55), (254, 205, 211), ptr_sn, font_size=26, outline_rgb=(251, 113, 133))
    make_floating_badge("极限受力 99.7%", (185, 28, 28), (255, 255, 255), b_grok, rotate_deg=-3.0, font_size=28)
    make_floating_badge("余量稳健 83.9%", (5, 150, 105), (255, 255, 255), b_sn, rotate_deg=-3.0, font_size=28)

    d_use = min(dur_of(grok_raw), dur_of(sn_raw), 14.20)
    fc = (
        "color=c=#0A0E18:s=1920x1080:r=30[base];"
        "[0:v]scale=936:526,fps=30[vl];"
        "[1:v]scale=936:526,fps=30[vr];"
        "[base][vl]overlay=18:238:shortest=1[b1];"
        "[b1][vr]overlay=966:238:shortest=1[b2];"
        "[b2][2:v]overlay=0:0:shortest=1[b3];"
        "[b3][3:v]overlay=390:774:enable='gte(t,4.2)':shortest=1[b4];"
        "[b4][4:v]overlay=1288:774:enable='gte(t,4.2)':shortest=1[b5];"
        "[b5][5:v]overlay=620:678:enable='gte(t,6.8)':shortest=1[b6];"
        "[b6][6:v]overlay=1568:678:enable='gte(t,6.8)':shortest=1[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(grok_raw), "-i", str(sn_raw),
        "-loop", "1", "-i", str(ov_png),
        "-loop", "1", "-i", str(ptr_grok),
        "-loop", "1", "-i", str(ptr_sn),
        "-loop", "1", "-i", str(b_grok),
        "-loop", "1", "-i", str(b_sn),
        "-filter_complex", fc, "-map", "[v]",
        "-t", f"{d_use:.2f}", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_sol_l4_v54(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l4_sol_hydraulic_v54.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    seg_a = V54_TMP / "sol_l4_a.mp4"
    seg_b = V54_TMP / "sol_l4_b.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L4_sol_s1.json").resolve()),
        "t0": 0.6, "t1": 7.0, "title": "", "sub": "",
        "build": False, "speed": 1.25, "slow": False,
        "cam": {"fill": 0.82, "push": 0.05, "keys": [{"t": 0.6, "yaw": -0.20, "pitch": 0.22}, {"t": 7.0, "yaw": -0.02, "pitch": 0.18}]},
        "hud": True, "bg": "bay",
    }, seg_a, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L4_sol_s1.json").resolve()),
        "t0": 15.8, "t1": 23.0, "title": "", "sub": "",
        "build": False, "speed": 2.25, "slow": False,
        "cam": {"fill": 0.82, "push": 0.04, "keys": [{"t": 15.8, "yaw": 0.02, "pitch": 0.17}, {"t": 23.0, "yaw": 0.20, "pitch": 0.18}]},
        "hud": True, "bg": "bay",
    }, seg_b, force=force)

    fc = (
        "[0:v]trim=0:4.95,setpts=PTS-STARTPTS,fps=30,settb=1/30[va];"
        "[1:v]trim=0:3.00,setpts=PTS-STARTPTS,fps=30,settb=1/30[vb];"
        "[va][vb]xfade=transition=fade:duration=0.25:offset=4.70,fps=30[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-i", str(seg_a), "-i", str(seg_b),
        "-filter_complex", fc, "-map", "[v]", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_sol_jumps_3in1_v54(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_sol_jumps_3in1_v54.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    s1 = V54_TMP / "sol_jump_l2_raw.mp4"
    s2 = V54_TMP / "sol_jump_l5_raw.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_sol_jump_s2.json").resolve()),
        "t0": 2.9, "t1": 9.8, "title": "", "sub": "",
        "build": False, "speed": 1.15,
        "slow": [{"a": 7.4, "b": 9.0, "rate": 0.72, "zoom": 0.86}],
        "cam": {"fill": 0.84, "push": 0.06, "keys": [{"t": 2.9, "yaw": 0.16, "pitch": 0.18}, {"t": 9.8, "yaw": -0.14, "pitch": 0.14}]},
        "hud": True, "bg": "canyon",
    }, s1, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L5_sol_jump_s2.json").resolve()),
        "t0": 6.8, "t1": 10.6, "title": "", "sub": "",
        "build": False, "speed": 1.16,
        "slow": [{"a": 8.2, "b": 9.5, "rate": 0.76, "zoom": 0.86}],
        "cam": {"fill": 0.84, "push": 0.06, "keys": [{"t": 6.8, "yaw": -0.16, "pitch": 0.18}, {"t": 10.6, "yaw": 0.12, "pitch": 0.15}]},
        "hud": True, "bg": "bay",
    }, s2, force=force)

    ov1 = V54_TMP / "ov_sol_l2.png"
    ov2 = V54_TMP / "ov_sol_l5.png"
    make_tag_overlay("GPT-6.2 Sol · 第 2 关断口飞车", (52, 211, 153), ov1, "抽掉对岸路面 · 面包车硬飞过峡谷")
    make_tag_overlay("GPT-6.2 Sol · 第 5 关抠路面蹦河", (52, 211, 153), ov2, "悬索下垂 · 车辆腾空蹦过断口")

    ref_l4 = RENDER_DIR / "ref_clips" / "ref_sol_jump_l4_ramp_clean.mp4"
    fc = (
        "[0:v]trim=0:5.65,setpts=PTS-STARTPTS,fps=30[v1a];"
        "[v1a][3:v]overlay=0:0:shortest=1,settb=1/30[v1];"
        "[1:v]trim=0:2.75,setpts=PTS-STARTPTS,fps=30[v2a];"
        "[v2a][4:v]overlay=0:0:shortest=1,settb=1/30[v2];"
        "[2:v]trim=1.55:5.10,setpts=PTS-STARTPTS,minterpolate=fps=30:mi_mode=blend,scale=1920:1080,fps=30,settb=1/30[v3];"
        "[v1][v2]xfade=transition=fade:duration=0.22:offset=5.43[m1];"
        "[m1][v3]xfade=transition=fade:duration=0.22:offset=7.96,fps=30[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(s1), "-i", str(s2), "-i", str(ref_l4),
        "-loop", "1", "-t", "5.70", "-i", str(ov1),
        "-loop", "1", "-t", "2.80", "-i", str(ov2),
        "-filter_complex", fc, "-map", "[v]", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_l7_break_4grid_v54(force: bool = False):
    out = RENDER_DIR / "clip_l7_break_4grid_v54.mp4"
    if not force and out.is_file() and out.stat().st_size > 80_000:
        print(f"[跳过已合成] {out.name}")
        return
    g4 = RENDER_DIR / "clip_l7_break_4grid.mp4"
    op = GRID_DIR / "break_opus.mp4"
    p_bold, idx_bold = find_font(True)
    f_hdr = ImageFont.truetype(p_bold, 30, index=idx_bold)

    ring_b = V54_TMP / "ring_break_opus_v54.png"
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([964, 102, 1858, 502], radius=16, outline=(250, 204, 21, 255), width=10)
    im.save(ring_b)

    zoom_ov = V54_TMP / "zoom_ov_opus_v54.png"
    iz = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dz = ImageDraw.Draw(iz)
    dz.rectangle([38, 38, 46, 82], fill=(249, 115, 22, 255))
    dz.text((62, 60), "全屏特写  Claude Opus 5.5 液压重锤", fill=(255, 255, 255, 255), font=f_hdr, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    iz.save(zoom_ov)

    # Pure 1.0x 30fps segments (zero setpts slowdown!) totaling 11.85s >= 11.67s
    fc = (
        "[0:v]split=4[g1][g2][g3][g4];"
        "[g1]trim=0.65:2.60,setpts=PTS-STARTPTS,fps=30[p1];"      # 1.95s
        "[g2]trim=2.60:3.17,setpts=PTS-STARTPTS,fps=30[p2a];"     # 0.57s -> 2.52s
        "[p2a][2:v]overlay=0:0:shortest=1[p2];"
        "[1:v]trim=4.65:6.73,setpts=PTS-STARTPTS,scale=1920:1080,fps=30[p3a];"  # 2.08s -> 4.60s
        "[p3a][3:v]overlay=0:0:shortest=1[p3];"
        "[g3]trim=5.35:7.15,setpts=PTS-STARTPTS,fps=30[p4];"      # 1.80s -> 6.40s
        "[g4]trim=7.15:12.60,setpts=PTS-STARTPTS,fps=30[p5];"     # 5.45s -> 11.85s
        "[p1][p2][p3][p4][p5]concat=n=5:v=1:a=0,fps=30[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(g4), "-i", str(op),
        "-loop", "1", "-t", "0.60", "-i", str(ring_b),
        "-loop", "1", "-t", "2.15", "-i", str(zoom_ov),
        "-filter_complex", fc, "-map", "[v]", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out),
    ])


def build_l7_ironbox_closeup_v54(renderer: Path, env: dict[str, str], force: bool = False):
    """36a (slot 8.06s): L7 ¥943 小铁盒车身近景追踪特写 (0-4.5s) -> 平滑切全景过岸 (4.5-8.8s)。"""
    out = RENDER_DIR / "clip07b_L7_atk_quiet_cross_v54.mp4"
    if not force and out.is_file() and out.stat().st_size > 80_000:
        print(f"[跳过已合成] {out.name}")
        return
    close_raw = V54_TMP / "l7_ironbox_close_raw.mp4"
    wide_raw = V54_TMP / "l7_ironbox_wide_raw.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json").resolve()),
        "t0": 0.8, "t1": 3.4, "title": "", "sub": "",
        "build": False, "speed": 0.56, "slow": False, "sabHi": True,
        "cam": {
            "smooth": 0.25, "tz": 0.0,
            "track": {"v": 0, "t0": 0.5, "t1": 3.8, "w": 1.0, "wy": 0.9, "dy": 0.12, "ramp": 0.05},
            "keys": [
                {"t": 0.8, "dist": 5.4, "yaw": -0.34, "pitch": 0.14},
                {"t": 2.1, "dist": 4.7, "yaw": 0.04, "pitch": 0.11},
                {"t": 3.4, "dist": 6.2, "yaw": 0.24, "pitch": 0.14},
            ],
        },
        "hud": True, "bg": "bay",
    }, close_raw, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json").resolve()),
        "t0": 3.1, "t1": 7.5, "title": "", "sub": "",
        "build": False, "speed": 0.95, "slow": False, "sabHi": True,
        "cam": {
            "fill": 0.80, "push": 0.06,
            "keys": [{"t": 3.1, "yaw": -0.10, "pitch": 0.16}, {"t": 7.5, "yaw": 0.18, "pitch": 0.13}],
        },
        "hud": True, "bg": "bay",
    }, wide_raw, force=force)

    ov_box = V54_TMP / "ov_l7_ironbox.png"
    make_tag_overlay("车身特写 · ¥943 小铁盒", (251, 113, 133), ov_box, "6 根钢杆 · 359 kg · 10 m/s 均速过桥")
    d_close = min(dur_of(close_raw), 4.64)
    offset = round(d_close - 0.25, 3)
    fc = (
        f"[0:v]trim=0:{d_close:.2f},setpts=PTS-STARTPTS,fps=30[ca];"
        f"[ca][2:v]overlay=0:0:enable='between(t,0.35,{max(0.5, d_close - 0.35):.2f})':shortest=1,settb=1/30[c1];"
        f"[1:v]fps=30,settb=1/30[w1];"
        f"[c1][w1]xfade=transition=fade:duration=0.25:offset={offset:.3f},fps=30[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(close_raw), "-i", str(wide_raw),
        "-loop", "1", "-t", f"{d_close + 0.1:.2f}", "-i", str(ov_box),
        "-filter_complex", fc, "-map", "[v]", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out),
    ])


def build_l7_ds_vs_sn_v54(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l7_ds_vs_sn_saboteur_v54.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    ds_raw = V54_TMP / "l7_ds_sab_v54_raw.mp4"
    sn_raw = V54_TMP / "l7_sn_sab_v54_raw.mp4"
    cam = {
        "fill": 0.86, "push": 0.06,
        "track": {"v": 0, "t0": 0.5, "t1": 6.4, "w": 0.72, "wy": 0.22},
        "keys": [{"t": 0.4, "yaw": -0.16, "pitch": 0.18}, {"t": 6.7, "yaw": 0.16, "pitch": 0.14}],
    }
    for rep_name, dst in (("L7_deepseek_bridge_and_sab.json", ds_raw), ("L7_atk_sol62_vs_sensenova.json", sn_raw)):
        render_single(renderer, env, {
            "file": str((REPLAY_DIR / rep_name).resolve()),
            "t0": 0.4, "t1": 6.7, "title": "", "sub": "",
            "build": False, "speed": 0.48, "sabHi": True, "slow": False,
            "cam": cam, "hud": True, "bg": "bay",
        }, dst, force=force)

    ov_png = V54_TMP / "ov_l7_ds_vs_sn_v54.png"
    make_clean_split_frame(
        kicker="第 7 关  省钱不加分双雄",
        left_title="DeepSeek V4.1 Flash",
        left_metric="守桥 ¥19,339   捣蛋车 ¥3,507   2,494 kg",
        left_avatar="art/guest_expressions/DeepSeek/头像.png",
        left_rgb=(59, 130, 246),
        right_title="SenseNova 6.9 Flash",
        right_metric="捣蛋车 ¥943   359 kg   6 根钢杆",
        right_avatar="art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
        right_rgb=(251, 113, 133),
        out_png=ov_png,
        with_vs=True,
    )
    b_ds = V54_TMP / "badge_ds_nobonus_v54.png"
    b_sn = V54_TMP / "badge_sn_943_v54.png"
    make_floating_badge("原赛名梗  这关省钱 0 加分", (37, 99, 235), (255, 255, 255), b_ds, rotate_deg=-2.5, font_size=28)
    make_floating_badge("5.6 秒平稳过岸  0 损伤", (190, 24, 93), (255, 255, 255), b_sn, rotate_deg=-2.5, font_size=28)

    d_use = min(dur_of(ds_raw), dur_of(sn_raw), 12.90)
    fc = (
        "color=c=#0A0E18:s=1920x1080:r=30[base];"
        "[0:v]scale=936:526,fps=30[vl];"
        "[1:v]scale=936:526,fps=30[vr];"
        "[base][vl]overlay=18:238:shortest=1[b1];"
        "[b1][vr]overlay=966:238:shortest=1[b2];"
        "[b2][2:v]overlay=0:0:shortest=1[b3];"
        "[b3][3:v]overlay=390:690:enable='gte(t,2.0)':shortest=1[b4];"
        "[b4][4:v]overlay=994:690:enable='gte(t,4.0)':shortest=1[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(ds_raw), "-i", str(sn_raw),
        "-loop", "1", "-i", str(ov_png),
        "-loop", "1", "-i", str(b_ds),
        "-loop", "1", "-i", str(b_sn),
        "-filter_complex", fc, "-map", "[v]",
        "-t", f"{d_use:.2f}", "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def extract_and_merge_v54_sfx():
    """提取所有 V5.4 新剪辑镜头的精准物理碎裂/落水音效落点并合并入 physics_sfx_events.json。"""
    from playwright.sync_api import sync_playwright

    renderer = find_renderer()
    here = renderer.parent
    three_dir = Path(os.environ.get("A12_THREE_DIR") or (here.parent / "node_modules" / "three"))
    origin = "http://bridge3d.local"

    def serve(route):
        path = unquote(urlparse(route.request.url).path)
        if path == "/font/main":
            route.fulfill(status=404, body="no font")
            return
        elif path.startswith("/three/"):
            fp = (three_dir / path[len("/three/"):]).resolve()
            if not str(fp).startswith(str(three_dir.resolve())):
                fp = None
        else:
            fp = (here / (path.lstrip("/") or "theater3d.html")).resolve()
            if not str(fp).startswith(str(here.resolve())):
                fp = None
        if not fp or not fp.is_file():
            route.fulfill(status=404, body="not found")
            return
        ct = "text/javascript" if str(fp).endswith(".js") else (mimetypes.guess_type(str(fp))[0] or "application/octet-stream")
        route.fulfill(status=200, body=fp.read_bytes(), headers={"Content-Type": ct})

    MAT_ORDER = ("road", "wood", "steel", "cable", "spring", "hydraulic")
    specs = [
        ("clip_cold_l2_boom_v54", "L2_sensenova_fail_collapse.json", {
            "t0": 0.25, "t1": 2.35, "build": False, "speed": 0.85,
            "slow": [{"a": 0.78, "b": 1.48, "rate": 0.36, "zoom": 0.72}], "hud": False, "bg": "canyon",
        }),
        ("clip00a_L1_fail_collapse_v54", "L1_sensenova_fail_collapse.json", {
            "t0": 0.0, "t1": 5.4, "build": {"pre": 4.4}, "speed": 0.92,
            "slow": [{"a": 1.05, "b": 1.95, "rate": 0.40, "zoom": 0.74}], "hud": False, "bg": "river",
        }),
        ("clip00b_L2_fail_collapse_v54", "L2_sensenova_fail_collapse.json", {
            "t0": 0.0, "t1": 4.8, "build": {"pre": 5.0}, "speed": 0.88,
            "slow": [{"a": 0.74, "b": 1.50, "rate": 0.34, "zoom": 0.72}], "hud": False, "bg": "canyon",
        }),
        ("clip_l4_sn_flip_vs_sol_v54", "L4_sensenova_flip.json", {
            "t0": 0.0, "t1": 5.8, "build": False, "speed": 0.72,
            "slow": [{"a": 1.95, "b": 3.45, "rate": 0.42, "zoom": 0.76}], "hud": False, "bg": "bay",
        }),
        ("clip06_L7_main_analysis_v54", "L7_def_sensenova_vs_opus_main.json", {
            "t0": 0.4, "t1": 9.8, "build": False, "speed": 0.78,
            "slow": [{"a": 5.55, "b": 6.80, "rate": 0.55, "zoom": 0.82}], "hud": False, "bg": "bay",
        }),
    ]

    phys_path = RENDER_DIR / "physics_sfx_events.json"
    phys_map = json.loads(phys_path.read_text(encoding="utf-8")) if phys_path.is_file() else {}
    if "clip_l7_break_4grid" in phys_map:
        phys_map["clip_l7_break_4grid_v54"] = phys_map["clip_l7_break_4grid"]

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 640, "height": 360}, device_scale_factor=1)
        pg.route(origin + "/**", serve)
        pg.goto(f"{origin}/theater3d.html?ss=1&fps=30&ao=0")
        pg.wait_for_function("window.THEATER3D && window.THEATER3D.ready", timeout=60000)

        for cname, rep_file, cfg in specs:
            rep = json.loads((REPLAY_DIR / rep_file).read_text(encoding="utf-8"))
            cfg_full = dict(cfg)
            cfg_full["replay"] = rep
            info = pg.evaluate("p => THEATER3D.setProgram(p)", {"fade": 0, "clips": [cfg_full]})
            cmeta = info["clips"][0]
            t0, t1, vdur = float(cmeta["t0"]), float(cmeta["t1"]), float(cmeta["vdur"])
            members = rep.get("members", [])
            evs = []
            twig_alt = 0
            for ev_str in rep.get("events", []):
                parts = str(ev_str).split()
                if len(parts) < 3 or parts[1] != "BREAK":
                    continue
                sim_t = float(parts[0])
                if not (t0 - 0.05 <= sim_t <= t1 + 0.05):
                    continue
                mid = int(parts[2])
                mat = "wood"
                if 0 <= mid < len(members):
                    me = members[mid]
                    if isinstance(me, dict):
                        mat = me.get("mat", "wood")
                    elif isinstance(me, (list, tuple)) and len(me) >= 3:
                        mv = me[2]
                        mat = MAT_ORDER[mv] if isinstance(mv, int) and 0 <= mv < len(MAT_ORDER) else str(mv)
                fr = int(pg.evaluate(f"THEATER3D.frameOf(0, {sim_t})"))
                vid_s = round(max(0.0, min(vdur - 0.05, fr / 30.0)), 3)
                if mat in ("steel", "hydraulic"):
                    sfx_id = 2980
                else:
                    sfx_id = 2945 if (twig_alt % 2 == 0) else 2943
                    twig_alt += 1
                evs.append({"t_s": vid_s, "kind": f"break_{mat}", "sfx": sfx_id, "vol_db": -9})

            evs.sort(key=lambda e: e["t_s"])
            dedup = []
            last_t = -10.0
            for e in evs:
                if e["t_s"] - last_t >= 0.14:
                    dedup.append(e)
                    last_t = e["t_s"]
            phys_map[cname] = dedup
            print(f"[SFX] {cname}: vdur={vdur:.2f}s, events={len(dedup)}, first={dedup[:3]}")
        br.close()

    phys_path.write_text(json.dumps(phys_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    V54_TMP.mkdir(parents=True, exist_ok=True)
    renderer = find_renderer()
    env = build_env()

    build_base_3d_clips(renderer, env, force=args.force)
    build_l2_grok_compare_v54(renderer, env, force=args.force)
    build_sol_l4_v54(renderer, env, force=args.force)
    build_sol_jumps_3in1_v54(renderer, env, force=args.force)
    build_l7_break_4grid_v54(force=args.force)
    build_l7_ironbox_closeup_v54(renderer, env, force=args.force)
    build_l7_ds_vs_sn_v54(renderer, env, force=args.force)
    extract_and_merge_v54_sfx()
    print("\n✅ V5.4 全部原生 30fps 镜头渲染与 SFX 提取完成！")


if __name__ == "__main__":
    main()
