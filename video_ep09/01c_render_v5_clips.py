#!/usr/bin/env python3
"""V5.2 专属 3D 镜头渲染与合成脚本：
1. clip_l2_compare_grok_vs_sn_v5.mp4  —— L2 同思路双胞胎桥（Grok 4.7 底弦钢索 vs SenseNova 底弦钢杆）
2. clip_l4_sol_hydraulic_v5.mp4       —— L4 原赛冠军 Sol 液压开合桥完整示范
3. clip_l4_sn_flip_vs_sol_v5.mp4      —— L4 SenseNova 3 秒翻水（提前 1s 慢放）+ 结尾 Sol 对比定格
4. clip_l5_l6_terrain_v5.mp4          —— L5 禁木旧码头实景 + L6 航道实景（河面动态发光虚线：飞车弧线 / 水下红叉）
5. clip_l7_ds_vs_sn_saboteur_v5.mp4   —— L7 DeepSeek 守桥+捣蛋车过桥 vs SenseNova 943 元小铁盒同步过桥
6. clip_l7_pass_5grid_v5.mp4          —— L7 五窗守住 + 黄圈高亮放大全屏
7. clip_l7_break_4grid_v5.mp4         —— L7 四窗攻破：1.8s 全貌 → 黄圈 Opus → 全屏慢放腰斩 → 拉回四窗看塌海
8. clip_ending_bay_sunset_v5.mp4      —— 结尾 22s 暖色夕阳海湾远景环绕（供原版全身立绘与 2.5s 渐弱收尾使用）
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = Path(__file__).resolve().parent
REPLAY_DIR = EP_DIR / "replays"
RENDER_DIR = EP_DIR / "renders"
V5_TMP = RENDER_DIR / "v5_tmp"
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


def render_single(renderer: Path, env: dict[str, str], clip_cfg: dict, out_mp4: Path, force: bool = False):
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已渲染] {out_mp4.name}")
        return
    V5_TMP.mkdir(parents=True, exist_ok=True)
    tmp_cfg = V5_TMP / f"_cfg_{out_mp4.stem}.json"
    tmp_cfg.write_text(json.dumps([clip_cfg], ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        run([
            sys.executable, str(renderer),
            "--config", str(tmp_cfg),
            "--fps", "30",
            "--ss", "2",
            "-o", str(out_mp4),
        ], cwd=renderer.parent.parent, env=env)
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
):
    """极简编辑风双窗分屏底框（无居中方块盒、无括号中点堆砌、大留白 + 顶部干净排版）。"""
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
    f_kicker = ImageFont.truetype(p_bold, 24, index=idx_bold)
    f_title = ImageFont.truetype(p_bold, 34, index=idx_bold)
    f_metric = ImageFont.truetype(p_reg, 26, index=idx_reg)

    # Top subtle editorial kicker (left-aligned clean accent bar, NO rounded box!)
    d.rectangle([28, 38, 36, 72], fill=(245, 196, 81, 255))
    d.text((52, 55), kicker, fill=(226, 232, 240, 240), font=f_kicker, anchor="lm")

    # Left & Right clean editorial headers directly above each 3D viewport
    for x0, title, metric, av_rel, col in (
        (lx, left_title, left_metric, left_avatar, left_rgb),
        (rx, right_title, right_metric, right_avatar, right_rgb),
    ):
        av = circle_avatar(av_rel, 64, col)
        bg.alpha_composite(av, (x0 + 6, vy - 96))
        d.text((x0 + 84, vy - 78), title, fill=(255, 255, 255, 255), font=f_title, anchor="lm")
        d.text((x0 + 84, vy - 40), metric, fill=(*col, 255), font=f_metric, anchor="lm")
        # Thin accent underline right above viewport
        d.rectangle([x0, vy - 8, x0 + vw, vy - 4], fill=(*col, 220))
        d.rounded_rectangle([x0 - 2, vy - 2, x0 + vw + 2, vy + vh + 2], radius=18, outline=(*col, 175), width=3)

    # Clean center vertical hairline
    d.line([(W // 2, vy), (W // 2, vy + vh)], fill=(148, 163, 184, 70), width=2)
    bg.save(out_png)


def make_floating_badge(text: str, bg_rgb: tuple[int, int, int], fg_rgb: tuple[int, int, int], out_png: Path, rotate_deg: float = 0.0, font_size: int = 34):
    p_bold, idx_bold = find_font(True)
    font = ImageFont.truetype(p_bold, font_size, index=idx_bold)
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    tw = int(ImageDraw.Draw(dummy).textlength(text, font=font))
    bw, bh = tw + 44, font_size + 24
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=10, fill=(*bg_rgb, 236))
    d.text((bw // 2, bh // 2), text, fill=(*fg_rgb, 255), font=font, anchor="mm")
    if abs(rotate_deg) > 0.1:
        im = im.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True)
    im.save(out_png)


def build_l2_compare(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l2_compare_grok_vs_sn_v5.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    grok_raw = V5_TMP / "l2_grok_raw.mp4"
    sn_raw = V5_TMP / "l2_sn_raw.mp4"
    cam = {
        "fill": 0.88,
        "push": 0.04,
        "keys": [
            {"t": 0.0, "yaw": -0.14, "pitch": 0.16},
            {"t": 9.5, "yaw": 0.14, "pitch": 0.14},
        ],
    }
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_grok_s2.json").resolve()),
        "t0": 0.0, "t1": 9.5, "title": "", "sub": "",
        "build": False, "speed": 0.78, "slow": False,
        "cam": cam, "hud": True, "bg": "canyon",
    }, grok_raw, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L2_sensenova_s2.json").resolve()),
        "t0": 0.0, "t1": 9.5, "title": "", "sub": "",
        "build": False, "speed": 0.78, "slow": False,
        "cam": cam, "hud": True, "bg": "canyon",
    }, sn_raw, force=force)

    ov_png = V5_TMP / "ov_l2_grok_vs_sn.png"
    make_clean_split_frame(
        kicker="第 2 关  同款 57 节点双层短木桁架",
        left_title="Grok 4.7",
        left_metric="底弦钢索  ¥15,450  排名 #5",
        left_avatar="art/guest_expressions/Grok/头像.png",
        left_rgb=(250, 204, 21),
        right_title="SenseNova 6.9 Flash",
        right_metric="底弦钢杆  ¥17,828  国产 #1",
        right_avatar="art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
        right_rgb=(251, 113, 133),
        out_png=ov_png,
    )
    b_grok = V5_TMP / "badge_grok_997.png"
    b_sn = V5_TMP / "badge_sn_839.png"
    make_floating_badge("极限受力 99.7%", (185, 28, 28), (255, 255, 255), b_grok, rotate_deg=-3.0, font_size=30)
    make_floating_badge("余量稳健 83.9%", (5, 150, 105), (255, 255, 255), b_sn, rotate_deg=-3.0, font_size=30)

    fc = (
        "color=c=#0A0E18:s=1920x1080:r=30[base];"
        "[0:v]scale=936:526,fps=30[vl];"
        "[1:v]scale=936:526,fps=30[vr];"
        "[base][vl]overlay=18:238:shortest=1[b1];"
        "[b1][vr]overlay=966:238:shortest=1[b2];"
        "[b2][2:v]overlay=0:0:shortest=1[b3];"
        "[b3][3:v]overlay=620:670:enable='gte(t,5.8)':shortest=1[b4];"
        "[b4][4:v]overlay=1568:670:enable='gte(t,5.8)':shortest=1[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(grok_raw), "-i", str(sn_raw),
        "-loop", "1", "-i", str(ov_png),
        "-loop", "1", "-i", str(b_grok),
        "-loop", "1", "-i", str(b_sn),
        "-filter_complex", fc, "-map", "[v]",
        "-t", "12.0", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_l4_clips(renderer: Path, env: dict[str, str], force: bool = False):
    sol_mp4 = RENDER_DIR / "clip_l4_sol_hydraulic_v5.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L4_sol_s1.json").resolve()),
        "t0": 1.2, "t1": 22.8, "title": "", "sub": "",
        "build": False, "speed": 2.0, "slow": False,
        "cam": {
            "fill": 0.82, "push": 0.06,
            "keys": [
                {"t": 1.2, "yaw": -0.20, "pitch": 0.22},
                {"t": 11.5, "yaw": 0.06, "pitch": 0.16},
                {"t": 22.8, "yaw": 0.20, "pitch": 0.18},
            ],
        },
        "hud": True, "bg": "bay",
    }, sol_mp4, force=force)

    out_sn = RENDER_DIR / "clip_l4_sn_flip_vs_sol_v5.mp4"
    if not force and out_sn.is_file() and out_sn.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_sn.name}")
        return

    sn_raw = V5_TMP / "l4_sn_flip_raw.mp4"
    # Render 0.4s -> 5.0s with slowmo starting at t=1.55 (0.55s before BREAK@2.10, synced ~1.0s before "翻进了水里")
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L4_sensenova_flip.json").resolve()),
        "t0": 0.4, "t1": 4.9, "title": "", "sub": "",
        "build": False, "speed": 0.72,
        "breakGlow": {"color": "#ffd040", "dur": 0.55, "k": 3.5},
        "slow": [{"a": 1.60, "b": 3.10, "rate": 0.38, "zoom": 0.76}],
        "cam": {
            "fill": 0.84, "push": 0.10,
            "keys": [
                {"t": 0.4, "yaw": 0.24, "pitch": 0.22},
                {"t": 3.2, "yaw": -0.04, "pitch": 0.14},
                {"t": 4.9, "yaw": -0.14, "pitch": 0.16},
            ],
            "shake": [{"t": 2.10, "amp": 0.68, "dur": 0.48, "freq": 22}],
        },
        "flash": [{"t": 2.10, "dur": 0.15, "a": 0.62, "color": "#e0f2fe"}],
        "hud": True, "bg": "bay",
    }, sn_raw, force=force)

    # Extract iconic Sol-lifted frame (at video t=5.2s -> sim t=11.6s when ship glides under!) & SenseNova-flipped frame
    sol_still = V5_TMP / "l4_sol_lifted.png"
    sn_still = V5_TMP / "l4_sn_flipped.png"
    run(["ffmpeg", "-y", "-v", "error", "-ss", "5.2", "-i", str(sol_mp4), "-frames:v", "1", str(sol_still)])
    run(["ffmpeg", "-y", "-v", "error", "-ss", "6.2", "-i", str(sn_raw), "-frames:v", "1", str(sn_still)])

    # Compose crisp side-by-side comparison still (last 2.5s of clip)
    split_img = Image.new("RGBA", (1920, 1080), (10, 14, 24, 255))
    im_l = Image.open(sol_still).convert("RGBA").resize((936, 526), Image.Resampling.LANCZOS)
    im_r = Image.open(sn_still).convert("RGBA").resize((936, 526), Image.Resampling.LANCZOS)
    split_img.paste(im_l, (18, 238))
    split_img.paste(im_r, (966, 238))
    ov_l4 = V5_TMP / "ov_l4_split.png"
    make_clean_split_frame(
        kicker="第 4 关  过船活动桥对比",
        left_title="GPT-6.2 Sol",
        left_metric="船笛触发  液压抬桥  ¥11,712",
        left_avatar="art/guest_expressions/Sol/头像_圆.png",
        left_rgb=(52, 211, 153),
        right_title="SenseNova 6.9 Flash",
        right_metric="开机 3 秒整扇翻水",
        right_avatar="art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
        right_rgb=(248, 113, 113),
        out_png=ov_l4,
    )
    split_img.alpha_composite(Image.open(ov_l4).convert("RGBA"))
    split_still_png = V5_TMP / "l4_split_freeze.png"
    split_img.convert("RGB").save(split_still_png)

    # Concat: 7.4s live flip + 0.3s fade into 2.8s comparison freeze = 10.2s
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(sn_raw),
        "-loop", "1", "-t", "3.0", "-i", str(split_still_png),
        "-filter_complex",
        "[0:v]trim=0:7.4,setpts=PTS-STARTPTS,fps=30[v0];"
        "[1:v]fps=30[v1];"
        "[v0][v1]xfade=transition=slideleft:duration=0.32:offset=7.08[v]",
        "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_sn),
    ])


def build_l5_l6_terrain(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l5_l6_terrain_v5.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return

    l5_raw = V5_TMP / "l5_terrain_raw.mp4"
    l6_raw = V5_TMP / "l6_terrain_raw.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L5_terrain_empty.json").resolve()),
        "t0": 0.0, "t1": 2.5, "title": "", "sub": "",
        "build": False, "speed": 0.48, "slow": False,
        "cam": {
            "fill": 0.78, "push": 0.06,
            "keys": [
                {"t": 0.0, "yaw": -0.22, "pitch": 0.26},
                {"t": 2.5, "yaw": 0.14, "pitch": 0.20},
            ],
        },
        "hud": False, "bg": "canyon",
    }, l5_raw, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L6_terrain_empty.json").resolve()),
        "t0": 7.8, "t1": 17.5, "title": "", "sub": "",
        "build": False, "speed": 0.85, "slow": False,
        "cam": {
            "fill": 0.76, "push": 0.05,
            "keys": [
                {"t": 7.8, "yaw": -0.18, "pitch": 0.24},
                {"t": 17.5, "yaw": 0.18, "pitch": 0.18},
            ],
        },
        "hud": False, "bg": "bay",
    }, l6_raw, force=force)

    # Create clean transparent blueprint annotations drawn directly over the live 3D scene (NO dark center box!)
    p_bold, idx_bold = find_font(True)
    f_big = ImageFont.truetype(p_bold, 54, index=idx_bold)
    f_mid = ImageFont.truetype(p_bold, 34, index=idx_bold)

    # L5 transparent overlay: bold slanted stamp "第 5 关 禁用木杆  弃考"
    ov_l5 = V5_TMP / "ov_l5_ban.png"
    im5 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d5 = ImageDraw.Draw(im5)
    # Clean top-left title tag without clutter
    d5.rectangle([42, 48, 50, 98], fill=(248, 113, 113, 255))
    d5.text((66, 72), "第 5 关  老码头深坑", fill=(255, 255, 255, 255), font=f_mid, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    # Tilted stamp
    st = Image.new("RGBA", (540, 130), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([8, 8, 532, 122], radius=16, fill=(127, 29, 29, 215), outline=(252, 165, 165, 255), width=6)
    sd.text((270, 65), "禁用木杆  直接弃考", fill=(255, 255, 255, 255), font=f_big, anchor="mm")
    st_rot = st.rotate(-8, resample=Image.Resampling.BICUBIC, expand=True)
    im5.alpha_composite(st_rot, (960 - st_rot.width // 2, 260))
    im5.save(ov_l5)

    # L6 overlay 1: Glowing dashed jump arc over the 3D bay gap
    ov_l6_jump = V5_TMP / "ov_l6_jump.png"
    im6a = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    da = ImageDraw.Draw(im6a)
    da.rectangle([42, 48, 50, 98], fill=(56, 189, 248, 255))
    da.text((66, 72), "第 6 关  36 米双礁航道", fill=(255, 255, 255, 255), font=f_mid, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    # Parabolic dashed arc across gap x=620..1300
    pts = []
    for i in range(65):
        u = i / 64.0
        x = 620 + u * 680
        y = 520 - 4 * 170 * u * (1 - u)
        pts.append((x, y))
    for i in range(0, len(pts) - 2, 2):
        da.line([pts[i], pts[i + 1]], fill=(14, 165, 233, 120), width=14)
        da.line([pts[i], pts[i + 1]], fill=(125, 211, 252, 255), width=6)
    # Arrowhead at right end
    da.polygon([(1308, 526), (1276, 502), (1288, 536)], fill=(125, 211, 252, 255))
    da.text((960, 295), "脑洞 1  留 6 米断口飞车过去", fill=(224, 242, 254, 255), font=f_mid, anchor="mm", stroke_width=5, stroke_fill=(12, 74, 110, 235))
    im6a.save(ov_l6_jump)

    # L6 overlay 2: Glowing red dashed underwater bridge line + red X "判落水"
    ov_l6_sub = V5_TMP / "ov_l6_sub.png"
    im6b = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    db = ImageDraw.Draw(im6b)
    pts2 = []
    for i in range(61):
        u = i / 60.0
        x = 560 + u * 800
        y = 560 + 4 * 125 * u * (1 - u)
        pts2.append((x, y))
    for i in range(0, len(pts2) - 2, 2):
        db.line([pts2[i], pts2[i + 1]], fill=(220, 38, 38, 120), width=14)
        db.line([pts2[i], pts2[i + 1]], fill=(252, 165, 165, 255), width=6)
    # Bold red X at mid underwater
    cx, cy = 960, 685
    db.line([(cx - 34, cy - 34), (cx + 34, cy + 34)], fill=(239, 68, 68, 255), width=12)
    db.line([(cx + 34, cy - 34), (cx - 34, cy + 34)], fill=(239, 68, 68, 255), width=12)
    db.text((960, 755), "脑洞 2  水下修桥  直接判落水", fill=(254, 202, 202, 255), font=f_mid, anchor="mm", stroke_width=5, stroke_fill=(127, 29, 29, 240))
    im6b.save(ov_l6_sub)

    # Composite: 4.9s L5 -> 0.4s fade into 11.1s L6 = 15.6s
    fc = (
        "[0:v]trim=0:4.9,setpts=PTS-STARTPTS,fps=30[v5a];"
        "[2:v]format=rgba,fade=t=in:st=0.5:d=0.25:alpha=1[o5];"
        "[v5a][o5]overlay=0:0:shortest=1[v5];"
        "[1:v]trim=0:11.1,setpts=PTS-STARTPTS,fps=30[v6a];"
        "[3:v]format=rgba,fade=t=in:st=0.8:d=0.35:alpha=1[o6a];"
        "[4:v]format=rgba,fade=t=in:st=4.6:d=0.35:alpha=1[o6b];"
        "[v6a][o6a]overlay=0:0:enable='gte(t,0.8)':shortest=1[v6b];"
        "[v6b][o6b]overlay=0:0:enable='gte(t,4.6)':shortest=1[v6];"
        "[v5][v6]xfade=transition=fade:duration=0.4:offset=4.5[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(l5_raw), "-i", str(l6_raw),
        "-loop", "1", "-t", "5.0", "-i", str(ov_l5),
        "-loop", "1", "-t", "11.2", "-i", str(ov_l6_jump),
        "-loop", "1", "-t", "11.2", "-i", str(ov_l6_sub),
        "-filter_complex", fc, "-map", "[v]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_l7_ds_vs_sn(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_l7_ds_vs_sn_saboteur_v5.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return

    ds_raw = V5_TMP / "l7_ds_sab_raw.mp4"
    sn_raw = V5_TMP / "l7_sn_sab_raw.mp4"
    cam = {
        "fill": 0.86, "push": 0.06,
        "track": {"v": 0, "t0": 0.5, "t1": 6.4, "w": 0.72, "wy": 0.22},
        "keys": [
            {"t": 0.2, "yaw": -0.16, "pitch": 0.18},
            {"t": 7.8, "yaw": 0.16, "pitch": 0.14},
        ],
    }
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_deepseek_bridge_and_sab.json").resolve()),
        "t0": 0.2, "t1": 7.8, "title": "", "sub": "",
        "build": False, "speed": 0.56, "sabHi": True, "slow": False,
        "cam": cam, "hud": True, "bg": "bay",
    }, ds_raw, force=force)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_atk_sol62_vs_sensenova.json").resolve()),
        "t0": 0.2, "t1": 7.8, "title": "", "sub": "",
        "build": False, "speed": 0.56, "sabHi": True, "slow": False,
        "cam": cam, "hud": True, "bg": "bay",
    }, sn_raw, force=force)

    ov_png = V5_TMP / "ov_l7_ds_vs_sn.png"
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
    )
    b_ds = V5_TMP / "badge_ds_nobonus.png"
    b_sn = V5_TMP / "badge_sn_943.png"
    make_floating_badge("原赛名梗  这关省钱 0 加分", (37, 99, 235), (255, 255, 255), b_ds, rotate_deg=-2.5, font_size=28)
    make_floating_badge("5.6 秒平稳过岸  0 损伤", (190, 24, 93), (255, 255, 255), b_sn, rotate_deg=-2.5, font_size=28)

    fc = (
        "color=c=#0A0E18:s=1920x1080:r=30[base];"
        "[0:v]scale=936:526,fps=30[vl];"
        "[1:v]scale=936:526,fps=30[vr];"
        "[base][vl]overlay=18:238:shortest=1[b1];"
        "[b1][vr]overlay=966:238:shortest=1[b2];"
        "[b2][2:v]overlay=0:0:shortest=1[b3];"
        "[b3][3:v]overlay=44:690:enable='gte(t,2.0)':shortest=1[b4];"
        "[b4][4:v]overlay=994:690:enable='gte(t,4.0)':shortest=1[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(ds_raw), "-i", str(sn_raw),
        "-loop", "1", "-i", str(ov_png),
        "-loop", "1", "-i", str(b_ds),
        "-loop", "1", "-i", str(b_sn),
        "-filter_complex", fc, "-map", "[v]",
        "-t", "13.4", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_l7_zoom_grids(force: bool = False):
    """把现有的 5 窗 / 4 窗升级为原片同款「全貌 → 黄圈圈中 → 全屏放大看细节 → 拉回多窗」。"""
    pass_v5 = RENDER_DIR / "clip_l7_pass_5grid_v5.mp4"
    break_v5 = RENDER_DIR / "clip_l7_break_4grid_v5.mp4"
    pass_v4 = RENDER_DIR / "clip_l7_pass_5grid.mp4"
    break_v4 = RENDER_DIR / "clip_l7_break_4grid.mp4"
    p_bold, idx_bold = find_font(True)
    f_hdr = ImageFont.truetype(p_bold, 30, index=idx_bold)

    if force or not (pass_v5.is_file() and pass_v5.stat().st_size > 100_000):
        # Pass 5-grid: 0..8.4s full 5-grid overview -> 8.4..9.0s yellow ring on top-left DeepSeek -> 9.0..12.2s full-screen pass_deepseek -> 12.2..15.2s back to 5-grid
        ring_p = V5_TMP / "ring_pass_ds.png"
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Top-left cell in 5-grid is roughly x=22..634, y=132..486
        d.rounded_rectangle([18, 128, 640, 490], radius=16, outline=(250, 204, 21, 255), width=9)
        im.save(ring_p)

        zoom_ov_p = V5_TMP / "zoom_ov_pass_ds.png"
        iz = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        dz = ImageDraw.Draw(iz)
        dz.rectangle([38, 38, 46, 82], fill=(16, 185, 129, 255))
        dz.text((62, 60), "特写  DeepSeek 捣蛋车撞击  0 断杆", fill=(255, 255, 255, 255), font=f_hdr, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
        iz.save(zoom_ov_p)

        ds_pane = GRID_DIR / "pass_deepseek.mp4"
        fc = (
            "[0:v]split=3[g1][g2][g3];"
            "[g1]trim=0:8.3,setpts=PTS-STARTPTS,fps=30[p1];"
            "[g2]trim=8.3:9.0,setpts=PTS-STARTPTS,fps=30[p2a];"
            "[p2a][2:v]overlay=0:0:shortest=1[p2];"
            "[1:v]trim=2.8:6.0,setpts=PTS-STARTPTS,scale=1920:1080,fps=30[p3a];"
            "[p3a][3:v]overlay=0:0:shortest=1[p3];"
            "[g3]trim=10.5:14.8,setpts=PTS-STARTPTS,fps=30[p4];"
            "[p1][p2][p3][p4]concat=n=4:v=1:a=0[v]"
        )
        run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(pass_v4), "-i", str(ds_pane),
            "-loop", "1", "-t", "0.75", "-i", str(ring_p),
            "-loop", "1", "-t", "3.25", "-i", str(zoom_ov_p),
            "-filter_complex", fc, "-map", "[v]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            str(pass_v5),
        ])

    if force or not (break_v5.is_file() and break_v5.stat().st_size > 100_000):
        # Break 4-grid: 0..1.7s full 2x2 overview -> 1.7..2.35s bright gold ring on top-right Opus -> 2.35..6.85s full-screen break_opus.mp4 (synced to "腰斩砸断"!) -> 6.85..14.0s pull back to 2x2 4-grid as Sol/Astra/Gemini convoys collapse!
        ring_b = V5_TMP / "ring_break_opus.png"
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Top-right cell in 2x2 4-grid (hugs actual Opus pane tightly)
        d.rounded_rectangle([964, 102, 1858, 502], radius=16, outline=(250, 204, 21, 255), width=10)
        im.save(ring_b)

        zoom_ov_b = V5_TMP / "zoom_ov_break_opus.png"
        iz = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        dz = ImageDraw.Draw(iz)
        dz.rectangle([38, 38, 46, 82], fill=(249, 115, 22, 255))
        dz.text((62, 60), "全屏特写  Claude Opus 5.5 液压重锤", fill=(255, 255, 255, 255), font=f_hdr, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
        iz.save(zoom_ov_b)

        opus_pane = GRID_DIR / "break_opus.mp4"
        # Probe duration of break_v4 and break_opus to avoid out-of-range trim
        def dur(p):
            return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)]).strip())
        d_b4 = dur(break_v4)
        d_op = dur(opus_pane)
        op_s = max(0.0, min(2.0, d_op - 4.8))
        op_e = min(d_op, op_s + 4.5)
        tail_s = max(0.0, min(5.6, d_b4 - 6.8))
        tail_e = min(d_b4, tail_s + 7.2)

        fc = (
            f"[0:v]split=3[g1][g2][g3];"
            f"[g1]trim=0:1.7,setpts=PTS-STARTPTS,fps=30[p1];"
            f"[g2]trim=1.7:2.35,setpts=PTS-STARTPTS,fps=30[p2a];"
            f"[p2a][2:v]overlay=0:0:shortest=1[p2];"
            f"[1:v]trim={op_s:.2f}:{op_e:.2f},setpts=PTS-STARTPTS,scale=1920:1080,fps=30[p3a];"
            f"[p3a][3:v]overlay=0:0:shortest=1[p3];"
            f"[g3]trim={tail_s:.2f}:{tail_e:.2f},setpts=PTS-STARTPTS,fps=30[p4];"
            f"[p1][p2][p3][p4]concat=n=4:v=1:a=0[v]"
        )
        run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(break_v4), "-i", str(opus_pane),
            "-loop", "1", "-t", "0.70", "-i", str(ring_b),
            "-loop", "1", "-t", f"{op_e - op_s + 0.1:.2f}", "-i", str(zoom_ov_b),
            "-filter_complex", fc, "-map", "[v]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            str(break_v5),
        ])


def build_ending_sunset(renderer: Path, env: dict[str, str], force: bool = False):
    out_mp4 = RENDER_DIR / "clip_ending_bay_sunset_v5.mp4"
    if not force and out_mp4.is_file() and out_mp4.stat().st_size > 100_000:
        print(f"[跳过已合成] {out_mp4.name}")
        return
    raw_mp4 = V5_TMP / "ending_bay_raw.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L7_overtime_def_vs_opus.json").resolve()),
        "t0": 11.2, "t1": 23.2, "title": "", "sub": "",
        "build": False, "speed": 0.54, "slow": False,
        "cam": {
            "fill": 0.72, "push": -0.05,
            "keys": [
                {"t": 11.2, "yaw": -0.24, "pitch": 0.22},
                {"t": 23.2, "yaw": 0.24, "pitch": 0.16},
            ],
        },
        "hud": False, "bg": "bay",
    }, raw_mp4, force=force)

    # Apply subtle warm golden-hour color grade + gentle left/right cinematic vignette
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_mp4),
        "-vf", "colorbalance=rs=0.08:gs=0.02:bs=-0.06:rm=0.04:gm=0.01:bm=-0.04,eq=contrast=1.04:saturation=1.08:brightness=-0.03,fps=30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    renderer = find_renderer()
    env = build_env()
    V5_TMP.mkdir(parents=True, exist_ok=True)
    build_l2_compare(renderer, env, force=args.force)
    build_l4_clips(renderer, env, force=args.force)
    build_l5_l6_terrain(renderer, env, force=args.force)
    build_l7_ds_vs_sn(renderer, env, force=args.force)
    build_l7_zoom_grids(force=args.force)
    build_ending_sunset(renderer, env, force=args.force)
    print("\n✅ 全部 V5.2 专属 3D 镜头渲染与合成完成！")


if __name__ == "__main__":
    main()
