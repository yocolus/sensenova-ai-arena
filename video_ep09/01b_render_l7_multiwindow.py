#!/usr/bin/env python3
"""导出 SenseNova 正赛第 7 关全部 9 场防守回放，并渲染合成单屏多窗口对比镜头：
1. clip_l7_pass_5grid.mp4  —— 守住组 5 窗同屏（DeepSeek / 豆包 / Grok / 混元 / Kimi，全部 0 断杆）
2. clip_l7_break_4grid.mp4 —— 攻破组 2×2 四窗同屏（Sol / Opus / Astra / Gemini，带同步高光慢放）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent
REPLAY_DIR = OUT_DIR / "replays"
RENDER_DIR = OUT_DIR / "renders"
GRID_DIR = RENDER_DIR / "l7_grid"
BRIDGE_DIR = ROOT / "bridge"
WS_DIR = BRIDGE_DIR / "workspace"
SUB_MAIN = ROOT / "submissions" / "bridge" / "sensenova"

def _find_renderer() -> Path:
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src/render3d.py",
        ROOT / "bridge/renderer/src/render3d.py",
    ]
    for p in candidates:
        if str(p) and p.is_file():
            return p
    raise FileNotFoundError("❌ 未找到 meow-ai-arena 渲染器 render3d.py，请设置 MEOW_ARENA_DIR")


def _build_env() -> dict[str, str]:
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
    return env


MAT_ORDER = ("road", "wood", "steel", "cable", "spring", "hydraulic")

PASS_GROUP = [
    ("deepseek", "DeepSeek", (59, 130, 246), "art/guest_expressions/DeepSeek/头像.png"),
    ("doubao", "豆包", (245, 158, 11), "art/guest_expressions/豆包/常态.png"),
    ("grok", "Grok 4.7", (234, 179, 8), "art/guest_expressions/Grok/头像.png"),
    ("hunyuan", "腾讯混元", (16, 185, 129), "art/guest_expressions/混元/头像_圆.png"),
    ("kimi", "Kimi K3.1", (56, 189, 248), "art/guest_expressions/Kimi/头像.png"),
]

BREAK_GROUP = [
    ("sol62", "GPT-6.2 Sol", (34, 197, 94), "art/guest_expressions/Sol/头像_圆.png"),
    ("opus", "Claude Opus 5.5", (249, 115, 22), "art/guest_expressions/Opus/头像.png"),
    ("astra", "GPT-6 Astra", (20, 184, 166), "art/guest_expressions/Astra/头像_圆.png"),
    ("gemini", "Gemini 4", (139, 92, 246), "art/guest_expressions/Gemini/头像.png"),
]


def _find_font(bold: bool = True) -> tuple[str | None, int]:
    cands = (
        [
            ("/System/Library/Fonts/PingFang.ttc", 2),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 1),
        ]
        if bold
        else [
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
        ]
    )
    for fp, idx in cands:
        if Path(fp).is_file():
            return fp, idx
    return None, 0


def _circle_avatar(path: Path, size: int, border_rgb: tuple[int, int, int]) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    # Crop upper square centered nicely for portrait-type avatars
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        x0 = (w - side) // 2
        y0 = max(0, int(h * 0.04))
        im = im.crop((x0, y0, x0 + side, y0 + side))
    im = im.resize((size - 6, size - 6), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size - 6, size - 6), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 7, size - 7], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse([0, 0, size - 1, size - 1], fill=(15, 23, 42, 255), outline=(*border_rgb, 255), width=3)
    out.paste(im, (3, 3), mask)
    return out


def _draw_tilted_stamp(text: str, fg: tuple[int, int, int], bg: tuple[int, int, int], border: tuple[int, int, int], font) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dummy)
    tw = int(dd.textlength(text, font=font))
    pad_x, pad_y = 14, 7
    bw, bh = tw + pad_x * 2, 34
    box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=8, fill=(*bg, 232), outline=(*border, 255), width=2)
    bd.text((bw // 2, bh // 2), text, fill=(*fg, 255), font=font, anchor="mm")
    return box.rotate(6, resample=Image.Resampling.BICUBIC, expand=True)


def export_all_9_duels():
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for opp, _, _, _ in PASS_GROUP + BREAK_GROUP:
        out_json = REPLAY_DIR / f"L7_def_sn_vs_{opp}.json"
        sab_p = BRIDGE_DIR / "designs" / opp / "saboteur.json"
        if not out_json.is_file() or out_json.stat().st_size < 10_000:
            subprocess.run(
                [
                    sys.executable,
                    "bridge.py",
                    "duel",
                    str(SUB_MAIN / "final_bridge.json"),
                    str(sab_p),
                    "--replay",
                    str(out_json),
                    "--no-archive",
                ],
                cwd=WS_DIR,
                check=True,
            )
        rep = json.loads(out_json.read_text(encoding="utf-8"))
        n_brk = 0
        for ev in rep.get("events", []):
            parts = str(ev).split()
            if len(parts) >= 3 and parts[1] == "BREAK":
                n_brk += 1
        counts[opp] = n_brk
        print(f"  [L7 回放] vs {opp:10s} -> {n_brk} 根断杆")
    return counts


def _probe_duration(mp4: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
        text=True,
    ).strip()
    return float(out)


def _make_phase_pill_png(out_png: Path, text: str, w: int, h: int):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fp_b, idx_b = _find_font(True)
    font = ImageFont.truetype(fp_b, 17, index=idx_b) if fp_b else ImageFont.load_default()
    tw = int(d.textlength(text, font=font))
    pw, ph = tw + 24, 28
    px, py = (w - pw) // 2, 10
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(153, 27, 27, 225), outline=(252, 165, 165, 255), width=2)
    d.text((px + pw // 2, py + ph // 2), text, fill=(254, 226, 226, 255), font=font, anchor="mm")
    im.save(out_png)


def _make_standalone_stamp_png(out_png: Path, text: str, is_pass: bool):
    fp_b, idx_b = _find_font(True)
    f_stamp = ImageFont.truetype(fp_b, 20, index=idx_b) if fp_b else ImageFont.load_default()
    if is_pass:
        st = _draw_tilted_stamp(text, (167, 243, 208), (6, 78, 59), (52, 211, 153), f_stamp)
    else:
        st = _draw_tilted_stamp(text, (254, 202, 202), (127, 29, 29), (248, 113, 113), f_stamp)
    st.save(out_png)


def render_subclips(renderer: Path, fps: int = 30, ss: int = 1, force: bool = False):
    GRID_DIR.mkdir(parents=True, exist_ok=True)
    env = _build_env()

    def _render_seg(out_mp4: Path, cfg_payload: dict) -> Path:
        cfg_path = GRID_DIR / f"_tmp_{out_mp4.stem}.json"
        cfg_path.write_text(json.dumps({"fade": 0, "clips": [cfg_payload]}, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            subprocess.run(
                [sys.executable, str(renderer), "--config", str(cfg_path), "--fps", str(fps), "--ss", str(ss), "-o", str(out_mp4)],
                env=env,
                check=True,
            )
        finally:
            cfg_path.unlink(missing_ok=True)
        return out_mp4

    def _concat_two_phase(
        opp: str,
        prefix: str,
        cfg_a: dict,
        cfg_b: dict,
        transition: str,
        fade_dur: float,
        target_dur: float,
        phase_b_pill: str | None = None,
    ) -> Path:
        out_mp4 = GRID_DIR / f"{prefix}_{opp}.mp4"
        if not force and out_mp4.is_file() and out_mp4.stat().st_size > 50_000:
            print(f"[跳过子窗] {out_mp4.name}")
            return out_mp4
        seg_a = _render_seg(GRID_DIR / f"_segA_{prefix}_{opp}.mp4", cfg_a)
        seg_b = _render_seg(GRID_DIR / f"_segB_{prefix}_{opp}.mp4", cfg_b)
        dur_a = _probe_duration(seg_a)
        offset = max(0.2, round(dur_a - fade_dur, 3))
        if phase_b_pill:
            pill_png = GRID_DIR / f"_pill_{prefix}_{opp}.png"
            _make_phase_pill_png(pill_png, phase_b_pill, 1280, 720)
            fc = (
                f"[0:v]fps={fps},setpts=PTS-STARTPTS[va];"
                f"[1:v]fps={fps},setpts=PTS-STARTPTS[vb];"
                f"[va][vb]xfade=transition={transition}:duration={fade_dur}:offset={offset}[xm];"
                f"[2:v]scale=1920:1080[pl];"
                f"[xm][pl]overlay=0:0:enable='gte(t,{offset + fade_dur * 0.5:.2f})',"
                f"tpad=stop_mode=clone:stop_duration=2.0,trim=duration={target_dur:.2f},fps={fps},format=yuv420p[vout]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(seg_a), "-i", str(seg_b), "-loop", "1", "-i", str(pill_png),
                "-filter_complex", fc, "-map", "[vout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out_mp4),
            ]
            try:
                subprocess.run(cmd, check=True)
            finally:
                pill_png.unlink(missing_ok=True)
        else:
            fc = (
                f"[0:v]fps={fps},setpts=PTS-STARTPTS[va];"
                f"[1:v]fps={fps},setpts=PTS-STARTPTS[vb];"
                f"[va][vb]xfade=transition={transition}:duration={fade_dur}:offset={offset},"
                f"tpad=stop_mode=clone:stop_duration=2.0,trim=duration={target_dur:.2f},fps={fps},format=yuv420p[vout]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(seg_a), "-i", str(seg_b),
                "-filter_complex", fc, "-map", "[vout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out_mp4),
            ]
            subprocess.run(cmd, check=True)
        seg_a.unlink(missing_ok=True)
        seg_b.unlink(missing_ok=True)
        return out_mp4

    pass_files = {}
    for opp, _, _, _ in PASS_GROUP:
        rep_str = str((REPLAY_DIR / f"L7_def_sn_vs_{opp}.json").resolve())
        cfg_a = {
            "file": rep_str,
            "t0": 0.8,
            "t1": 7.2,
            "title": "",
            "sub": "",
            "build": False,
            "slow": False,
            "cam": {"fill": 0.88, "keys": [{"t": 0.8, "yaw": -0.14, "pitch": 0.13}, {"t": 7.2, "yaw": 0.0, "pitch": 0.10}]},
            "hud": True,
            "bg": "bay",
        }
        cfg_b = {
            "file": rep_str,
            "t0": 14.0,
            "t1": 22.0,
            "title": "",
            "sub": "",
            "build": False,
            "slow": False,
            "cam": {"fill": 0.88, "keys": [{"t": 14.0, "yaw": 0.0, "pitch": 0.10}, {"t": 22.0, "yaw": 0.14, "pitch": 0.13}]},
            "hud": True,
            "bg": "bay",
        }
        pass_files[opp] = _concat_two_phase(opp, "pass", cfg_a, cfg_b, transition="fade", fade_dur=0.25, target_dur=14.00)

    break_specs = {
        "sol62":  (16.4, 21.3, [{"a": 17.0, "b": 19.8, "rate": 0.45}]),
        "astra":  (17.2, 22.2, [{"a": 17.9, "b": 20.8, "rate": 0.45}]),
        "gemini": (17.2, 22.0, [{"a": 17.9, "b": 20.6, "rate": 0.45}]),
    }
    break_files = {}
    for opp, _, _, _ in BREAK_GROUP:
        rep_str = str((REPLAY_DIR / f"L7_def_sn_vs_{opp}.json").resolve())
        if opp == "opus":
            out_mp4 = GRID_DIR / f"break_{opp}.mp4"
            if not force and out_mp4.is_file() and out_mp4.stat().st_size > 50_000:
                print(f"[跳过子窗] {out_mp4.name}")
                break_files[opp] = out_mp4
                continue
            raw_opus = _render_seg(
                GRID_DIR / "_raw_break_opus.mp4",
                {
                    "file": rep_str,
                    "t0": 2.8,
                    "t1": 12.2,
                    "title": "",
                    "sub": "",
                    "build": False,
                    "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.5},
                    "sabHi": True,
                    "slow": [{"a": 5.45, "b": 9.40, "rate": 0.48}],
                    "cam": {"fill": 0.92, "keys": [{"t": 2.8, "yaw": -0.14, "pitch": 0.13}, {"t": 6.8, "yaw": 0.0, "pitch": 0.09}, {"t": 12.2, "yaw": 0.12, "pitch": 0.13}]},
                    "hud": True,
                    "bg": "bay",
                },
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(raw_opus),
                    "-vf", f"tpad=stop_mode=clone:stop_duration=2.0,trim=duration=12.60,fps={fps},format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out_mp4),
                ],
                check=True,
            )
            raw_opus.unlink(missing_ok=True)
            break_files[opp] = out_mp4
        else:
            b_t0, b_t1, b_slow = break_specs[opp]
            cfg_a = {
                "file": rep_str,
                "t0": 1.8,
                "t1": 6.0,
                "title": "",
                "sub": "",
                "build": False,
                "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.5},
                "sabHi": True,
                "slow": False,
                "cam": {"fill": 0.92, "keys": [{"t": 1.8, "yaw": -0.12, "pitch": 0.12}, {"t": 6.0, "yaw": 0.05, "pitch": 0.10}]},
                "hud": True,
                "bg": "bay",
            }
            cfg_b = {
                "file": rep_str,
                "t0": b_t0,
                "t1": b_t1,
                "title": "",
                "sub": "",
                "build": False,
                "breakGlow": {"color": "#ffd040", "dur": 0.45, "k": 3.5},
                "sabHi": True,
                "slow": b_slow,
                "cam": {"fill": 0.92, "keys": [{"t": b_t0, "yaw": -0.10, "pitch": 0.12}, {"t": (b_t0 + b_t1) * 0.5, "yaw": 0.0, "pitch": 0.08}, {"t": b_t1, "yaw": 0.12, "pitch": 0.13}]},
                "hud": True,
                "bg": "bay",
            }
            break_files[opp] = _concat_two_phase(
                opp, "break", cfg_a, cfg_b, transition="fadewhite", fade_dur=0.20, target_dur=12.60, phase_b_pill="车队上桥 · 塌陷慢放"
            )
    return pass_files, break_files


def _build_grid_overlay_png(
    out_png: Path,
    header_title: str,
    header_badge: str,
    header_accent: tuple[int, int, int],
    slots: list[tuple[int, int, int, int, str, tuple[int, int, int], Path]],
):
    """生成 1920×1080 透明遮罩层：暗深蓝背景底、圆角窗口镂空、顶部标题条、每窗左下头像胶囊（状态章改为踩点动态弹入）。"""
    W, H = 1920, 1080
    bg = Image.new("RGBA", (W, H), (13, 17, 28, 255))
    mask_punch = Image.new("L", (W, H), 255)
    pm = ImageDraw.Draw(mask_punch)
    for x, y, w, h, *_ in slots:
        pm.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=16, fill=0)
    bg.putalpha(mask_punch)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.alpha_composite(bg)
    d = ImageDraw.Draw(ov)

    fp_b, idx_b = _find_font(True)
    f_hdr = ImageFont.truetype(fp_b, 28, index=idx_b) if fp_b else ImageFont.load_default()
    f_sub = ImageFont.truetype(fp_b, 20, index=idx_b) if fp_b else ImageFont.load_default()
    f_pill = ImageFont.truetype(fp_b, 21, index=idx_b) if fp_b else ImageFont.load_default()

    # Header
    d.rounded_rectangle([32, 20, 32 + 12, 58], radius=4, fill=(*header_accent, 255))
    d.text((56, 39), header_title, fill=(248, 250, 252, 255), font=f_hdr, anchor="lm")
    bw = int(d.textlength(header_badge, font=f_sub)) + 30
    d.rounded_rectangle([1920 - 36 - bw, 22, 1920 - 36, 56], radius=17, fill=(*header_accent, 40), outline=(*header_accent, 210), width=2)
    d.text((1920 - 36 - bw // 2, 39), header_badge, fill=(*header_accent, 255), font=f_sub, anchor="mm")

    for x, y, w, h, label, col, av_path in slots:
        d.rounded_rectangle([x - 2, y - 2, x + w + 1, y + h + 1], radius=17, outline=(*col, 175), width=2)
        pill_x, pill_y = x + 14, y + h - 50
        txt_w = int(d.textlength(label, font=f_pill))
        pw = 44 + txt_w + 18
        d.rounded_rectangle([pill_x, pill_y, pill_x + pw, pill_y + 38], radius=19, fill=(11, 15, 25, 228), outline=(*col, 215), width=2)
        if av_path.is_file():
            av = _circle_avatar(av_path, 38, col)
            ov.alpha_composite(av, (pill_x, pill_y))
        d.text((pill_x + 46, pill_y + 19), label, fill=(248, 250, 252, 255), font=f_pill, anchor="lm")

    ov.save(out_png)


def compose_multi_grids(pass_files: dict[str, Path], break_files: dict[str, Path], counts: dict[str, int]):
    # 1. Pass 5-grid
    w5, h5 = 584, 328
    pos5 = [(60, 88), (668, 88), (1276, 88), (364, 444), (972, 444)]
    slots5 = []
    stamp5_png = GRID_DIR / "stamp_pass_shared.png"
    _make_standalone_stamp_png(stamp5_png, "0 断杆 · 守住", is_pass=True)
    st_w5, st_h5 = Image.open(stamp5_png).size
    for (opp, label, col, av_rel), (sx, sy) in zip(PASS_GROUP, pos5):
        slots5.append((sx, sy, w5, h5, f"{label} 的车", col, ROOT / av_rel))

    ov5 = GRID_DIR / "overlay_pass_5grid.png"
    _build_grid_overlay_png(
        ov5,
        "第 7 关防守 · 守住组 5 窗同屏（全部 0 断杆）",
        "正赛 4 层桁架 · 5 / 9 守住",
        (52, 211, 153),
        slots5,
    )

    out5 = RENDER_DIR / "clip_l7_pass_5grid.mp4"
    dur5 = min(_probe_duration(pass_files[opp]) for opp, *_ in PASS_GROUP)
    cmd5 = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{dur5:.2f}", "-i", "color=c=#0D111C:s=1920x1080:r=30"]
    fc5 = []
    cur = "[0:v]"
    for idx, (opp, _, _, _) in enumerate(PASS_GROUP, start=1):
        cmd5 += ["-i", str(pass_files[opp])]
        sx, sy = pos5[idx - 1]
        fc5.append(f"[{idx}:v]scale={w5}:{h5}[v{idx}]")
        nxt = f"[c{idx}]"
        fc5.append(f"{cur}[v{idx}]overlay=x={sx}:y={sy}:shortest=1{nxt}")
        cur = nxt
    ov_idx = len(PASS_GROUP) + 1
    cmd5 += ["-loop", "1", "-i", str(ov5)]
    fc5.append(f"{cur}[{ov_idx}:v]overlay=0:0:shortest=1[ov5]")
    cur = "[ov5]"
    cmd5 += ["-loop", "1", "-i", str(stamp5_png)]
    st_idx = ov_idx + 1
    for i, (sx, sy) in enumerate(pos5):
        nxt = f"[s{i}]" if i < len(pos5) - 1 else "[vfinal]"
        fc5.append(f"{cur}[{st_idx}:v]overlay=x={sx + w5 - st_w5 - 12}:y={sy + h5 - st_h5 - 10}:enable='gte(t,11.00)':shortest=1{nxt}")
        cur = nxt
    fc5.append("[vfinal]format=yuv420p[vout]")
    cmd5 += ["-filter_complex", ";".join(fc5), "-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out5)]
    subprocess.run(cmd5, check=True)
    print(f"✅ 已合成 5 窗守住组: {out5} ({dur5:.2f}s)")

    # 2. Break 2x2 4-grid
    w4, h4 = 696, 391
    pos4 = [(232, 82), (992, 82), (232, 496), (992, 496)]
    pop_times = {"sol62": 5.60, "opus": 4.90, "astra": 5.40, "gemini": 5.40}
    slots4 = []
    stamp4_paths = []
    for (opp, label, col, av_rel), (sx, sy) in zip(BREAK_GROUP, pos4):
        n_brk = counts.get(opp, 0)
        slots4.append((sx, sy, w4, h4, f"{label} 液压重车", col, ROOT / av_rel))
        sp = GRID_DIR / f"stamp_break_{opp}.png"
        _make_standalone_stamp_png(sp, f"断 {n_brk} 根 · 攻破", is_pass=False)
        stamp4_paths.append((opp, sx, sy, sp, Image.open(sp).size, pop_times[opp]))

    ov4 = GRID_DIR / "overlay_break_4grid.png"
    _build_grid_overlay_png(
        ov4,
        "第 7 关防守 · 攻破组 4 窗同屏（坍塌瞬时慢放）",
        "右岸暗伤 → 车队压塌",
        (248, 113, 113),
        slots4,
    )

    out4 = RENDER_DIR / "clip_l7_break_4grid.mp4"
    dur4 = min(_probe_duration(break_files[opp]) for opp, *_ in BREAK_GROUP)
    cmd4 = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{dur4:.2f}", "-i", "color=c=#0D111C:s=1920x1080:r=30"]
    fc4 = []
    cur = "[0:v]"
    for idx, (opp, _, _, _) in enumerate(BREAK_GROUP, start=1):
        cmd4 += ["-i", str(break_files[opp])]
        sx, sy = pos4[idx - 1]
        fc4.append(f"[{idx}:v]scale={w4}:{h4}[v{idx}]")
        nxt = f"[c{idx}]"
        fc4.append(f"{cur}[v{idx}]overlay=x={sx}:y={sy}:shortest=1{nxt}")
        cur = nxt
    ov_idx4 = len(BREAK_GROUP) + 1
    cmd4 += ["-loop", "1", "-i", str(ov4)]
    fc4.append(f"{cur}[{ov_idx4}:v]overlay=0:0:shortest=1[ov4]")
    cur = "[ov4]"
    for i, (opp, sx, sy, sp, (stw, sth), pt) in enumerate(stamp4_paths):
        in_i = ov_idx4 + 1 + i
        cmd4 += ["-loop", "1", "-i", str(sp)]
        nxt = f"[b{i}]" if i < len(stamp4_paths) - 1 else "[vfinal]"
        fc4.append(f"{cur}[{in_i}:v]overlay=x={sx + w4 - stw - 12}:y={sy + h4 - sth - 10}:enable='gte(t,{pt:.2f})':shortest=1{nxt}")
        cur = nxt
    fc4.append("[vfinal]format=yuv420p[vout]")
    cmd4 += ["-filter_complex", ";".join(fc4), "-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out4)]
    subprocess.run(cmd4, check=True)
    print(f"✅ 已合成 4 窗攻破组: {out4} ({dur4:.2f}s)")


def append_break_grid_sfx():
    """提取攻破组 4 窗的同步物理断裂音效（含 Phase A + Phase B）写入 physics_sfx_events.json 供混音使用。"""
    import mimetypes
    from urllib.parse import unquote, urlparse
    sys.path.insert(0, str(ROOT / "scripts" / "media"))
    from extract_physics_sfx_events import _find_theater3d_dir
    from playwright.sync_api import sync_playwright

    here = _find_theater3d_dir()
    renderer_root = here.parent
    three_dir = Path(os.environ.get("A12_THREE_DIR") or (renderer_root / "node_modules" / "three"))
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
            route.fulfill(status=404, body="not found " + path)
            return
        ct = "text/javascript" if str(fp).endswith(".js") else (mimetypes.guess_type(str(fp))[0] or "application/octet-stream")
        route.fulfill(status=200, body=fp.read_bytes(), headers={"Content-Type": ct})

    break_specs = {
        "sol62":  (16.4, 21.3, [{"a": 17.0, "b": 19.8, "rate": 0.45}]),
        "astra":  (17.2, 22.2, [{"a": 17.9, "b": 20.8, "rate": 0.45}]),
        "gemini": (17.2, 22.0, [{"a": 17.9, "b": 20.6, "rate": 0.45}]),
    }

    all_evs = []
    twig_alt = 0
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 640, "height": 360}, device_scale_factor=1)
        pg.route(origin + "/**", serve)
        pg.goto(f"{origin}/theater3d.html?ss=1&fps=30&ao=0")
        pg.wait_for_function("window.THEATER3D && window.THEATER3D.ready", timeout=60000)

        def _collect_seg(rep: dict, seg_cfg: dict, vid_offset: float):
            nonlocal twig_alt
            info = pg.evaluate("p => THEATER3D.setProgram(p)", {"fade": 0, "clips": [seg_cfg]})
            vdur = float(info["clips"][0]["vdur"])
            t0 = float(seg_cfg["t0"])
            t1 = float(seg_cfg["t1"])
            members = rep.get("members", [])
            for ev_str in rep.get("events", []):
                parts = str(ev_str).split()
                if len(parts) < 3 or parts[1] != "BREAK":
                    continue
                sim_t = float(parts[0])
                if not (t0 - 0.05 <= sim_t <= t1 + 0.05):
                    continue
                fr = int(pg.evaluate(f"THEATER3D.frameOf(0, {sim_t})"))
                if fr < 0:
                    continue
                vid_s = round(vid_offset + max(0.0, min(vdur - 0.05, fr / 30.0)), 3)
                mid = int(parts[2])
                mat = "wood"
                if 0 <= mid < len(members):
                    m_entry = members[mid]
                    if isinstance(m_entry, dict):
                        mat = m_entry.get("mat", "wood")
                    elif isinstance(m_entry, (list, tuple)) and len(m_entry) >= 3:
                        mv = m_entry[2]
                        mat = MAT_ORDER[mv] if isinstance(mv, int) and 0 <= mv < len(MAT_ORDER) else str(mv)
                if mat in ("steel", "hydraulic"):
                    sfx_id = 2980
                else:
                    sfx_id = 2945 if (twig_alt % 2 == 0) else 2943
                    twig_alt += 1
                all_evs.append({"t_s": vid_s, "kind": f"break_{mat}", "sfx": sfx_id, "vol_db": -9})
            return vdur

        for opp, _, _, _ in BREAK_GROUP:
            rep = json.loads((REPLAY_DIR / f"L7_def_sn_vs_{opp}.json").read_text(encoding="utf-8"))
            if opp == "opus":
                _collect_seg(
                    rep,
                    {"t0": 2.8, "t1": 12.2, "build": False, "slow": [{"a": 5.45, "b": 9.40, "rate": 0.48}], "hud": False, "bg": "bay", "replay": rep},
                    0.0,
                )
            else:
                dur_a = _collect_seg(
                    rep,
                    {"t0": 1.8, "t1": 6.0, "build": False, "slow": False, "hud": False, "bg": "bay", "replay": rep},
                    0.0,
                )
                b_t0, b_t1, b_slow = break_specs[opp]
                _collect_seg(
                    rep,
                    {"t0": b_t0, "t1": b_t1, "build": False, "slow": b_slow, "hud": False, "bg": "bay", "replay": rep},
                    max(0.0, dur_a - 0.20),
                )
        br.close()

    all_evs.sort(key=lambda e: e["t_s"])
    dedup = []
    last_t = -10.0
    for e in all_evs:
        if e["t_s"] - last_t >= 0.14:
            dedup.append(e)
            last_t = e["t_s"]

    phys_path = RENDER_DIR / "physics_sfx_events.json"
    phys_map = json.loads(phys_path.read_text(encoding="utf-8")) if phys_path.is_file() else {}
    phys_map["clip_l7_break_4grid"] = dedup
    phys_path.write_text(json.dumps(phys_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✅ 已写入 clip_l7_break_4grid 物理碎裂音效 {len(dedup)} 个落点")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ss", type=int, default=1)
    args = ap.parse_args()

    renderer = _find_renderer()
    counts = export_all_9_duels()
    pass_files, break_files = render_subclips(renderer, fps=30, ss=args.ss, force=args.force)
    compose_multi_grids(pass_files, break_files, counts)
    append_break_grid_sfx()


if __name__ == "__main__":
    main()
