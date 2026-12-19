#!/usr/bin/env python3
"""EP11《回旋镖大作战》V5-A 旗舰深挖版主合成器（8 章 / 37 镜 / 约 9:30–10:15）。

用法：
  .venv/bin/python3 video_ep11/build_ep11_v4.py          # 打印时间轴章节表
  .venv/bin/python3 video_ep11/build_ep11_v4.py --check  # 生成全 37 镜 QA 接触表
  .venv/bin/python3 video_ep11/build_ep11_v4.py --render # 1080p 30fps CFR 渲染 + -14 LUFS 混音
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image as I, ImageDraw as D

EP_DIR = Path(__file__).resolve().parent
ROOT = EP_DIR.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from arena_compositor_kit import (  # noqa: E402
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    MUTED,
    PINK,
    PURPLE,
    RED,
    SKY,
    SPK_COLOR,
    SR,
    Movie,
    _H,
    _fade,
    _gain,
    _read_audio,
    actor,
    avatar_circle,
    cache,
    clamp,
    dim,
    draw_progress_bar,
    draw_split_3d_panel,
    ease,
    ease_io,
    ease_wipe,
    font,
    graphic,
    load_wav_mono_stereo,
    paper,
    pointer,
    pop,
    put,
    render_and_mux_mp4,
    source,
    split_subtitle,
    sub,
    teamleft,
    tickline,
    title,
    txt,
    W,
    H,
)

ARENA_SRC = Path("/Users/zhoulin5/Downloads/meow-ai-arena/boomerang/renderer/src")
sys.path.insert(0, str(ARENA_SRC))
import replay as arena_replay  # noqa: E402
import timeline as arena_timeline  # noqa: E402

OUT_DIR = EP_DIR / "output"
RENDERS = EP_DIR / "renders"
REF_DIR = RENDERS / "ref_clips"
REPLAYS = EP_DIR / "replays"
BGM_DIR = EP_DIR / "assets" / "bgm"
SFX_DIR = EP_DIR / "assets" / "sfx"
EXP_RESULTS = EP_DIR / "experiments" / "icefloes_62007_recall_results.txt"
CSV_LEADERBOARD = ROOT / "analysis" / "ep11" / "leaderboard_14.csv"
CSV_MATCHUP = ROOT / "analysis" / "ep11" / "matchup_matrix.csv"
NOVA_AVATAR = "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png"

CHAPTER_ORDER = ["开场", "规则入场", "考场进化", "单挑实测", "混战实验", "天桥榜首", "赛后复盘", "总榜下期"]

# Verified v1->v10 local bench data (20 games each tier) from submissions/boomerang/sensenova/notes.md
EVO_VERSIONS = [
    ("v1", 50, 10, 20),
    ("v2", 50, 45, 10),
    ("v3", 80, 80, 25),
    ("v4", 85, 85, 10),
    ("v5", 75, 75, 25),
    ("v6", 10, 50, 45),
    ("v7", 75, 75, 30),
    ("v9", 70, 83, 33),
    ("v10", 70, 93, 50),
]

# ---------------------------------------------------------------------------
# Cached Media Readers
# ---------------------------------------------------------------------------
@cache(20)
def mov(key: str) -> Movie:
    ref_map = {
        "ds_lake": REF_DIR / "orig_deepseek_lake.mp4",
        "ep09_bridge": REF_DIR / "ep09_bridge_flashback.mp4",
        "orig_astra": REF_DIR / "orig_astra_boss.mp4",
        "orig_glm": REF_DIR / "orig_glm_timer.mp4",
    }
    if key in ref_map:
        return Movie(ref_map[key])
    return Movie(next(RENDERS.glob(f"ep11_{key}*.mp4")))


def shot(key: str, s: float, z: float = 1.0, cx: float = 960, cy: float = 540) -> I.Image:
    im = mov(key).get(round(s * FPS))
    if abs(z - 1.0) > 1e-3:
        w, h = W / z, H / z
        l = min(W - w, max(0.0, cx - w / 2))
        u = min(H - h, max(0.0, cy - h / 2))
        im = im.resize((W, H), I.Resampling.BILINEAR, (l, u, l + w, u + h))
    return im


def shot_frame(key: str, fn: int, z: float = 1.0, cx: float = 960, cy: float = 540) -> I.Image:
    im = mov(key).get(fn)
    if abs(z - 1.0) > 1e-3:
        w, h = W / z, H / z
        l = min(W - w, max(0.0, cx - w / 2))
        u = min(H - h, max(0.0, cy - h / 2))
        im = im.resize((W, H), I.Resampling.BILINEAR, (l, u, l + w, u + h))
    return im


# ---------------------------------------------------------------------------
# Engine Replays & CSV Data
# ---------------------------------------------------------------------------
RP_07 = arena_replay.load(str(REPLAYS / "ep11_07_ffa_vs_hdsk.txt"))
TL_07 = arena_timeline.Timeline(RP_07, ["sensenova", "gemini_s", "deepseek", "kimi"])

RP_05 = arena_replay.load(str(REPLAYS / "ep11_05_ffa_vs_kimi_mimo_doubao.txt"))
TL_05 = arena_timeline.Timeline(RP_05, ["sensenova", "kimi", "mimo", "doubao"])

RP_01 = arena_replay.load(str(REPLAYS / "ep11_01_vs_kimi_duel.txt"))

KIMI_CANCEL_STEPS = [54, 65, 70, 91, 93, 95, 97, 102, 157, 160, 163]
KIMI_CANCEL_FRAMES = [next(i for i, fr in enumerate(TL_07.frames) if fr["gt"] >= st) for st in KIMI_CANCEL_STEPS]
ASTRA_CANCEL_FRAMES = [370, 400, 404, 410, 427, 434, 446]

RECALL_CASES: dict[int, list[tuple[int, int, int, int, int, int, int]]] = {}
for _ln in EXP_RESULTS.read_text(encoding="utf-8").splitlines():
    if _ln.startswith("pose "):
        _c, _st, _kx, _ky, _sx, _sy, _ds, _al = map(int, _ln.split()[1:])
        RECALL_CASES.setdefault(_c, []).append((_st, _kx, _ky, _sx, _sy, _ds, _al))
assert [len(v) for v in RECALL_CASES.values()] == [12] * 8 + [7, 5, 2]

with CSV_LEADERBOARD.open(encoding="utf-8-sig") as _f:
    LEADERBOARD = list(csv.DictReader(_f))
CODE_SORTED = sorted(LEADERBOARD, key=lambda r: int(r["cpp_lines"]))

with CSV_MATCHUP.open(encoding="utf-8-sig") as _f:
    MATCHUP = list(csv.DictReader(_f))

COMPETITORS_13 = [
    ("Astra", "Astra"),
    ("Fable", "Fable"),
    ("Opus", "Opus"),
    ("Gemini", "Carbon"),
    ("Sol", "Sol"),
    ("Hydrogen", "Hydrogen"),
    ("Grok", "Grok"),
    ("GLM", "GLM"),
    ("DeepSeek", "DeepSeek"),
    ("Kimi", "Kimi"),
    ("Qwen", "Qwen"),
    ("MiMo", "MiMo"),
    ("豆包", "豆包"),
]

# ---------------------------------------------------------------------------
# Dynamic Timeline Loader
# ---------------------------------------------------------------------------
@dataclass
class LineItem:
    id: str
    beat: int
    chapter: str
    speaker: str
    display_text: str
    wav: Path
    dur_s: float
    pause_s: float
    start_s: float
    voice_end_s: float
    slot_end_s: float


@dataclass
class Beat:
    idx: int
    chapter: str
    start_s: float
    end_s: float
    dur_s: float
    lines: list[LineItem]


def load_timeline() -> tuple[list[LineItem], dict[int, Beat], list[tuple[float, float, str]], float]:
    manifest = json.loads((EP_DIR / "audio_manifest.json").read_text(encoding="utf-8"))
    lines: list[LineItem] = []
    cur_f = 0
    for r in manifest:
        dur_s = r["duration_ms"] / 1000.0
        pause_s = r["pause_after_ms"] / 1000.0
        start_s = cur_f / FPS + (0.06 if not lines else 0.0)
        voice_end_s = start_s + dur_s
        slot_frames = max(6, int(math.ceil((voice_end_s + pause_s - cur_f / FPS) * FPS)))
        cur_f += slot_frames
        slot_end_s = cur_f / FPS
        lines.append(
            LineItem(
                id=r["id"], beat=int(r["beat"]), chapter=r["chapter"], speaker=r["speaker"],
                display_text=r["display_text"], wav=Path(r["wav"]), dur_s=dur_s, pause_s=pause_s,
                start_s=start_s, voice_end_s=voice_end_s, slot_end_s=slot_end_s,
            )
        )
    total_frames = cur_f + 12
    total_s = total_frames / FPS
    by_beat: dict[int, list[LineItem]] = {}
    for ln in lines:
        by_beat.setdefault(ln.beat, []).append(ln)
    b_keys = sorted(by_beat.keys())
    beats = {}
    for k in b_keys:
        ls = by_beat[k]
        s0 = 0.0 if k == b_keys[0] else ls[0].start_s
        s1 = total_s if k == b_keys[-1] else ls[-1].slot_end_s
        beats[k] = Beat(idx=k, chapter=ls[0].chapter, start_s=s0, end_s=s1, dur_s=max(0.2, s1 - s0), lines=ls)
    chapters = []
    for ch_name in CHAPTER_ORDER:
        cbs = [beats[k] for k in b_keys if beats[k].chapter == ch_name]
        if cbs:
            chapters.append((cbs[0].start_s, cbs[-1].end_s, ch_name))
    return lines, beats, chapters, total_s


LINES, BEATS, CHAPTERS, TOTAL_S = load_timeline()
CHAPTER_CUTS = [s0 for s0, _, _ in CHAPTERS[1:]]
TOTAL_FRAMES = round(TOTAL_S * FPS)


def draw_active_sub(img: I.Image, beat: Beat, t: float, override_text: str | None = None) -> None:
    if override_text is not None:
        sub(img, override_text, CREAM)
        return
    for ln in beat.lines:
        if ln.start_s - 0.04 <= t <= ln.voice_end_s + 0.14:
            chunks = split_subtitle(ln.display_text, 23)
            if len(chunks) == 1:
                sub(img, chunks[0], SPK_COLOR.get(ln.speaker, CREAM))
            else:
                lens = [max(1, len(c)) for c in chunks]
                tot = sum(lens)
                u = clamp((t - ln.start_s) / max(0.15, ln.voice_end_s - ln.start_s))
                acc = 0.0
                chosen = chunks[-1]
                for c, cl in zip(chunks, lens):
                    acc += cl / tot
                    if u <= acc:
                        chosen = c
                        break
                sub(img, chosen, SPK_COLOR.get(ln.speaker, CREAM))
            return


# ---------------------------------------------------------------------------
# Specialized Motion Graphics
# ---------------------------------------------------------------------------
def fling_boomerang(img: I.Image, u: float, cx: float = 820, cy: float = 465, rx: float = 510, ry: float = 235) -> None:
    d = D.Draw(img)
    def at(v: float) -> tuple[float, float]:
        a = v * math.pi * 2.0
        return (cx + rx * math.cos(a), cy + ry * math.sin(a))
    u = clamp(u)
    for j in range(72):
        v = (j + 1) / 72
        if v <= u:
            d.line([at(j / 72), at(v)], fill=CREAM if j % 3 else "#A64F69", width=9)
    x, y = at(u); a = u * math.pi * 11.3
    pts = [(x + (88 if j % 2 == 0 else 26) * math.cos(a + j * math.pi / 3), y + (88 if j % 2 == 0 else 26) * math.sin(a + j * math.pi / 3)) for j in range(6)]
    d.polygon(pts, fill=PINK, outline=CREAM, width=6)
    d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=GOLD)


def draw_recall_trace(img: I.Image, case_step: int, center_x: float, q: float, static_preview: bool = False) -> None:
    d = D.Draw(img)
    steps = RECALL_CASES[case_step]
    k = 0 if static_preview else min(len(steps) - 1, int(q))
    x0, y0 = center_x - 320, 470
    def proj(p): return (x0 + (p[3] - 3000) * 0.088, y0 + (p[4] - 3500) * 0.088)
    p = steps[k]
    kx, ky = x0 + (p[1] - 3000) * 0.088, y0 + (p[2] - 3500) * 0.088
    for j in range(4):
        d.line((x0 + 12 + 210 * j, 340, x0 + 12 + 210 * j, 705), fill="#4B486E", width=2)
    for j in range(3):
        d.line((x0, 395 + 130 * j, x0 + 660, 395 + 130 * j), fill="#4B486E", width=2)
    dx, dy = proj(p)
    if static_preview:
        p2 = steps[min(3, len(steps) - 1)]
        dx2, dy2 = proj(p2)
        ang = math.atan2(dy2 - dy, dx2 - dx)
        tx, ty = dx + math.cos(ang) * 120, dy + math.sin(ang) * 120
        d.line((dx, dy, tx, ty), fill="#FB8A9D", width=9)
        d.polygon([(tx + math.cos(ang) * 20, ty + math.sin(ang) * 20), (tx - math.cos(ang) * 8 - math.sin(ang) * 18, ty - math.sin(ang) * 8 + math.cos(ang) * 18), (tx - math.cos(ang) * 8 + math.sin(ang) * 18, ty - math.sin(ang) * 8 - math.cos(ang) * 18)], fill=PINK)
    elif k > 0:
        d.line([proj(a) for a in steps[: k + 1]], fill="#FB8A9D", width=8, joint="curve")
    d.ellipse((kx - 34, ky - 34, kx + 34, ky + 34), fill=INK, outline=SKY, width=7)
    txt(img, "Kimi", kx, ky - 76 if case_step == 156 else ky + 70, 34, SKY, 4)
    if p[5] != 0:
        d.ellipse((dx - 24, dy - 24, dx + 24, dy + 24), fill=PINK, outline=CREAM, width=4)
        if static_preview:
            txt(img, "镖", dx, dy - 48, 28, PINK, 3)
    if not static_preview:
        if not p[6]:
            r = 52 + 8 * math.sin(5 * q)
            d.ellipse((kx - r, ky - r, kx + r, ky + r), outline=GOLD, width=7)
        tickline(img, 275, center_x - 320, center_x + 320, k + 1, MINT if p[6] else PINK, 12, 22)
        if k == len(steps) - 1:
            title(img, "镖起飞了" if p[6] else "先被击中", center_x, 768, 82, MINT if p[6] else PINK, pop((q - k + 0.1) / 0.55))
        else:
            txt(img, f"第 {k + 1} 步 / 12", center_x, 768, 42, CREAM, 2)


def draw_flail_teaser(img: I.Image, t: float, cx: float = 470, cy: float = 525) -> None:
    d = D.Draw(img, "RGBA")
    d.polygon([(cx - 255, cy + 35), (cx - 175, cy + 205), (cx + 25, cy + 242), (cx + 200, cy + 185), (cx + 260, cy + 25)], fill="#6C4F3D")
    d.ellipse((cx - 270, cy - 90, cx + 270, cy + 104), fill="#C9A875", outline="#FDE68A", width=6)
    d.ellipse((cx - 195, cy - 52, cx + 195, cy + 68), fill="#B59260", outline="#FEF3C7", width=3)
    ang = t * 2.25
    clen = 235 + 22 * math.sin(t * 3.1)
    bx, by = cx + math.cos(ang) * clen, cy + math.sin(ang) * (clen * 0.42) - 24
    for seg in range(1, 9):
        f = seg / 9.0
        lx, ly = cx + (bx - cx) * f, cy - 18 + (by - (cy - 18)) * f
        d.ellipse((lx - 10, ly - 10, lx + 10, ly + 10), fill="#334155", outline="#CBD5E1", width=3)
    d.ellipse((cx - 34, cy - 50, cx + 34, cy + 16), fill=PINK, outline=CREAM, width=6)
    for spk_i in range(8):
        sa = ang * 1.4 + spk_i * math.pi / 4.0
        d.polygon([(bx + math.cos(sa - 0.18) * 36, by + math.sin(sa - 0.18) * 36), (bx + math.cos(sa) * 62, by + math.sin(sa) * 62), (bx + math.cos(sa + 0.18) * 36, by + math.sin(sa + 0.18) * 36)], fill="#94A3B8")
    d.ellipse((bx - 40, by - 40, bx + 40, by + 40), fill="#1E293B", outline="#E2E8F0", width=5)
    d.ellipse((bx - 16, by - 20, bx - 2, by - 6), fill="#64748B")


# ---------------------------------------------------------------------------
# 37-Beat V5-A Master Frame Renderer
# ---------------------------------------------------------------------------
def render_frame(f: int) -> I.Image:
    t = f / FPS
    b = next((BEATS[k] for k in sorted(BEATS) if BEATS[k].start_s <= t < BEATS[k].end_s), BEATS[max(BEATS)])
    k = b.idx
    x = t - b.start_s
    u = clamp(x / b.dur_s)
    sub_override: str | None = None

    # ---- Ch.1 开场 (1-7) ----
    if k == 1:
        if t < b.lines[1].start_s - 0.05:
            img = shot("demo_voxel", 0.2 + clamp(x) * 1.0, 1.18, 690, 540)
            dim(img, "l", 196)
            paper(img, "商汤日日新   SenseNova 6.9 Flash", 64, 52, PINK, 34)
            title(img, "298 行", 92, 330, 214, GOLD, pop((x + 0.12) / 0.25), "lm")
            txt(img, "14 份 C++ 代码里行数最少", 96, 488, 42, CREAM, 3, "lm")
        else:
            sx = t - b.lines[1].start_s
            img = shot("demo_voxel", 4.1 + min(3.8, sx), 1.18, 720, 540)
            dim(img, "l", 205)
            paper(img, "商汤日日新   SenseNova 6.9 Flash", 64, 52, PINK, 34)
            title(img, "298 行", 92, 290, 178, GOLD, 1.0, "lm")
            title(img, "全场最短", 94, 460, 114, CREAM, pop(sx / 0.22), "lm")
            d = D.Draw(img)
            for j, (nm, ln_n, col) in enumerate([("SenseNova", 298, GOLD), ("Kimi", 346, SKY), ("DeepSeek", 645, "#94A3B8")]):
                by = 560 + j * 64
                w_bar = round(ln_n * 0.56)
                d.rounded_rectangle((96, by, 96 + w_bar, by + 38), radius=10, fill=col)
                txt(img, f"{nm}  {ln_n} 行", 112 + w_bar, by + 19, 28, col, 2, "lm")

    elif k == 2:
        img = graphic(t, "3A2B56")
        teamleft(img, "单挑实测  /  对原赛榜首 Astra", MINT)
        actor(img, "Astra/得意", 1495, 885, x)
        txt(img, "SenseNova  ×  Astra", 110, 240, 68, CREAM, 1, "lm", "s")
        d = D.Draw(img)
        for j in range(96):
            if j > 95 * ease(x / 1.8):
                continue
            gx, gy = 144 + 60 * (j % 16), 338 + 53 * (j // 16)
            d.ellipse((gx - 17, gy - 17, gx + 17, gy + 17), fill="#6A607C" if j == 47 else PINK)
        if x > 1.5:
            title(img, "95 负", 125, 745, 118, PINK, pop((x - 1.5) / 0.22), "lm")
        txt(img, "点阵按数量排列，非比赛顺序", 125, 825, 26, MUTED, 0, "lm")

    elif k == 3:
        img = graphic(t, "3A2B56")
        teamleft(img, "单挑实测  /  对原赛榜首 Astra", MINT)
        txt(img, "SenseNova  ×  Astra", 110, 240, 68, CREAM, 1, "lm", "s")
        d = D.Draw(img)
        for j in range(96):
            if j != 47:
                gx, gy = 144 + 60 * (j % 16), 338 + 53 * (j // 16)
                d.ellipse((gx - 16, gy - 16, gx + 16, gy + 16), fill="#7F3A55")
        e = ease(x / 0.35)
        dx = 144 + 60 * (47 % 16) + (1045 - (144 + 60 * (47 % 16))) * e
        dy = 338 + 53 * (47 // 16) + (505 - (338 + 53 * (47 // 16))) * e
        r = 22 + 54 * pop(x / 0.32)
        d.ellipse((dx - r - 18, dy - r - 18, dx + r + 18, dy + r + 18), outline=GOLD, width=6)
        d.ellipse((dx - r, dy - r, dx + r, dy + r), fill=GOLD)
        title(img, "1 胜", dx, dy, 58, INK, pop((x - 0.15) / 0.2))
        title(img, "95 负", 125, 745, 118, PINK, 1.0, "lm")
        actor(img, "小得意", 1500, 865, x)

    elif k == 4:
        img = graphic(t, "66294B")
        teamleft(img, "SenseNova  /  早期程序示意", PINK)
        l1 = b.lines[1]
        in_r = t >= l1.start_s - 0.08
        fling_boomerang(img, clamp(x / max(1.2, b.dur_s * 0.92)))
        actor(img, "表情_躲自家镖慌张" if in_r else "震惊", 1395 + (70 * ease((t - l1.start_s) / 0.2) if in_r else 0), 850, x)
        title(img, "黑历史别放！" if in_r else "敌方来镖？", 720, 455, 126, GOLD, pop((t - l1.start_s) / 0.2 if in_r else u * 3.0))

    elif k == 5:
        img = graphic(t, "66294B")
        teamleft(img, "SenseNova  /  早期程序示意", PINK)
        l1 = b.lines[1]
        in_r = t >= l1.start_s - 0.12
        fling_boomerang(img, 0.96, cx=860, cy=455, rx=430, ry=205)
        actor(img, "Kimi/思考", 315, 740, x, side=-1)
        paper(img, "月之暗面  Kimi", 64, 150, SKY, 32)
        if in_r:
            actor(img, "表情_躲自家镖慌张", 1545, 845, t - l1.start_s + 0.12)
            title(img, "自己人啊！", 835, 455, 140, GOLD, pop((t - l1.start_s + 0.1) / 0.2))
        else:
            title(img, "谁的名字？", 960, 455, 118, SKY, pop(x / 0.22))

    elif k == 6:
        img = shot("05", 2.0 + x * 0.85, 1.42, 960, 560)
        dim(img, "a", 168)
        teamleft(img, "四人混战实测  /  同桌比得分", GOLD)
        is_ds = len(b.lines) > 1 and t >= b.lines[1].start_s - 0.08
        opp, (w_n, d_n, l_n, role) = ("DeepSeek", (46, 5, 45, "DeepSeek/无语")) if is_ds else ("Kimi", (50, 4, 42, "Kimi/无语"))
        r = (t - b.lines[1].start_s) if is_ds else x
        actor(img, "表情_叉腰得意", 285, 730, x, side=-1)
        actor(img, role, 1635, 715, max(0.0, r))
        title(img, f"SenseNova  ×  {opp}", 960, 300, 88, CREAM)
        for j, s in enumerate([f"{w_n} 胜", f"{d_n} 平", f"{l_n} 负"]):
            title(img, s, 635 + j * 325, 495, 124 if j != 1 else 90, GOLD if j == 0 else CREAM, pop((r + 0.08 - j * 0.04) / 0.2))
        if is_ds:
            title(img, "+1", 1095, 405, 58, GOLD, pop((t - b.lines[1].start_s) / 0.25))
        txt(img, "每位同桌 96 局（非单挑）", 960, 690, 42, CREAM, 3)

    elif k == 7:
        img = shot("05", 10.5 + x * 0.8, 1.42, 960, 560)
        dim(img, "a", 182)
        teamleft(img, "四人混战实测  /  对 DeepSeek", SKY)
        push = ease((x - 0.25) / 0.75)
        badge_x = 960 + push * 680
        actor(img, "DeepSeek/无语", 1560 - push * 120, 825, x)
        title(img, "46 胜  5 平  45 负", 740, 465, 96, CREAM, 1.0)
        if push < 0.98:
            D.Draw(img).rounded_rectangle((badge_x - 72, 345, badge_x + 72, 430), radius=18, fill=GOLD)
            title(img, "+1", badge_x, 387, 56, INK, 1.0)

    # ---- Ch.2 规则入场 (8-11) ----
    elif k == 8:
        if t < b.lines[1].start_s - 0.05:
            img = shot("demo_voxel", 1.2 + x * 0.95, 1.16, 780, 540)
            dim(img, "l", 192)
            paper(img, "商汤日日新  /  国产大模型", 64, 52, PINK, 34)
            title(img, "SenseNova", 92, 330, 140, CREAM, pop((x + 0.06) / 0.24), "lm")
            title(img, "6.9 Flash", 92, 495, 112, GOLD, pop((x - 0.16) / 0.24), "lm")
            txt(img, "官方演示过用代码搭三维场景", 96, 632, 40, CREAM, 3, "lm")
            source(img, "本片自制体素小人")
        else:
            sx = t - b.lines[1].start_s
            img = graphic(t, "253252")
            teamleft(img, "分工说明  /  体素模型 × 自主算法", GOLD)
            d = D.Draw(img)
            d.rounded_rectangle((140, 250, 880, 650), radius=24, fill="#0F172A", outline=PINK, width=5)
            txt(img, "外观：我照立绘捏的 607 积木体素", 510, 340, 36, PINK, 2)
            title(img, "小人我来捏", 510, 485, 92, CREAM, pop(sx / 0.22))
            d.rounded_rectangle((1040, 250, 1780, 650), radius=24, fill="#0F172A", outline=MINT, width=5)
            txt(img, "脑子：75 分钟手写 C++17", 1410, 340, 36, MINT, 2)
            title(img, "打法她自己写", 1410, 485, 86, GOLD, pop((sx - 0.2) / 0.22))
            txt(img, "交卷以后，一切全听那份程序的", 960, 750, 44, CREAM, 2)

    elif k == 9:
        # 13->14 avatar drop-in animation!
        img = graphic(t, "253252")
        teamleft(img, "原赛  @喵了个猫了个咪了个猫  /  第 11 集", GOLD)
        txt(img, "《AI 算法对抗大赛》 · 13 → 14 位参赛模型", 960, 152, 48, CREAM, 2, "mm", "s")
        d = D.Draw(img, "RGBA")
        av_sz, cols, col_sp, row_sp, gx0, gy0 = 98, 7, 148, 215, 148, 345
        for i_c, (folder, cname) in enumerate(COMPETITORS_13):
            cx, cy = gx0 + (i_c % cols) * col_sp, gy0 + (i_c // cols) * row_sp
            sc = pop((x - i_c * 0.04) / 0.22)
            put(img, avatar_circle(folder, av_sz), cx, cy, "mm", sc)
            txt(img, cname, cx, cy + 72, 23, CREAM, 2, opacity=clamp(sc))
        tx, ty = gx0 + 6 * col_sp, gy0 + 1 * row_sp
        join_u = clamp((u - 0.44) / 0.26)
        if join_u < 0.15:
            rr = av_sz // 2 + 4
            d.ellipse((tx - rr, ty - rr, tx + rr, ty + rr), fill=(255, 117, 146, 38), outline=GOLD, width=5)
            title(img, "?", tx, ty, 64, GOLD, 1.0 + 0.08 * math.sin(t * 7))
            txt(img, "#14 插班位", tx, ty + 72, 23, GOLD, 2)
        else:
            drop_e = pop((join_u - 0.15) / 0.55)
            ny = ty - (1.0 - ease(min(1.0, (join_u - 0.15) / 0.45))) * 320
            ring_u = clamp((join_u - 0.42) / 0.48)
            if ring_u > 0:
                rr = av_sz // 2 + 8 + ring_u * 52
                d.ellipse((tx - rr, ty - rr, tx + rr, ty + rr), outline=(255, 223, 81, int(230 * (1 - ring_u))), width=7)
            put(img, avatar_circle(NOVA_AVATAR, av_sz + 8, GOLD, 6), tx, ny, "mm", max(0.2, drop_e))
            txt(img, "SenseNova", tx, ty + 76, 25, GOLD, 3, opacity=clamp((join_u - 0.2) * 2.5))
            actor(img, "动作_持回旋镖登场全身", 1560, 825, x - b.dur_s * 0.46)
            paper(img, "第 14 号 · 插班生 SenseNova", 1220, 198, PINK, 30)

    elif k == 10:
        # 1.0x crisp rule demos: demo_lag (0->8.8s) + ep11_01 block + ep11_03 kick!
        if t < b.lines[1].start_s - 0.05:
            img = shot("demo_lag", clamp(x) * 1.0, 1.12, 960, 560)
            dim(img, "b", 150)
            teamleft(img, "核心规则  /  扔出 → 拐弯飞回 → 接住", MINT)
        else:
            sx = t - b.lines[1].start_s
            if sx < 4.5:
                img = shot("01", 5.2 + sx, 1.25, 960, 540)
                source(img, "另选加演 · 持镖挥砍格挡")
                paper(img, "持镖可挥砍格挡来镖", 64, 136, GOLD, 28)
            else:
                img = shot("03", 5.2 + min(4.8, sx - 4.5), 1.25, 960, 540)
                source(img, "另选加演 · 空手近战踹飞")
                paper(img, "空手只能近战踹开对手", 64, 136, PINK, 28)

    elif k == 11:
        img = graphic(t, "1C3F4D")
        teamleft(img, "三大难点  /  召回 · 塌陷 · 延迟", MINT)
        title(img, "站住 0.6 秒才能召回", 960, 265, 108, GOLD, pop((x + 0.06) / 0.24))
        if u < 0.52:
            filled = min(12, int(ease(u / 0.42) * 12.99))
            tickline(img, 410, 410, 1510, filled, MINT, 12, 42)
            txt(img, f"{filled} / 12 步", 960, 510, 52, CREAM, 2)
        else:
            tickline(img, 410, 410, 1510, 0, RED, 12, 42)
            title(img, "脚一挪 → 读条瞬间清零！", 960, 520, 72, PINK, pop((u - 0.52) / 0.14))
        if u > 0.62:
            d = D.Draw(img)
            d.rounded_rectangle((310, 625, 910, 745), radius=20, fill="#0F172A", outline=GOLD, width=4)
            txt(img, "外圈地板会一块块塌掉", 610, 685, 36, GOLD, 2)
            d.rounded_rectangle((1010, 625, 1610, 745), radius=20, fill="#0F172A", outline=SKY, width=4)
            txt(img, "对手画面自带 0.2 秒延迟", 1310, 685, 36, SKY, 2)

    # ---- Ch.3 考场进化 (12-20) ----
    elif k == 12:
        img = shot("ds_lake", 3.5 + min(7.8, x * 0.9))
        source(img, "原片引用  /  EP11 DeepSeek 首版")

    elif k == 13:
        img = graphic(t, "1A395B")
        d = D.Draw(img, "RGBA")
        for j in range(4):
            r = 120 + j * 145 + ease(u) * 190
            d.ellipse((960 - r, 515 - r, 960 + r, 515 + r), outline=(117, 226, 255, max(12, int(115 - j * 24 - u * 40))), width=6)
        actor(img, "DeepSeek/无语", 960, 735, x, y=1045)
        paper(img, "DeepSeek", 64, 52, SKY, 34)

    elif k == 14:
        if t < b.lines[1].start_s - 0.05:
            img = shot("ep09_bridge", 2.0 + min(5.5, x), 1.08, 960, 540)
            dim(img, "t", 160)
            teamleft(img, "我的上期造桥实测  /  剩 50 分钟早交卷", GOLD)
        elif t < b.lines[2].start_s - 0.05:
            rx = t - b.lines[1].start_s
            img = graphic(t, "3A2C52")
            teamleft(img, "回旋镖考试规则  /  限时 75 分钟", GOLD)
            d = D.Draw(img)
            cx, cy = 960, 465
            for r, col in [(220, CREAM), (198, INK)]:
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
            d.arc((cx - 186, cy - 186, cx + 186, cy + 186), -90, 198, fill=GOLD, width=18)
            ang = math.radians(-90 + 288 * ease(rx / 1.8))
            d.line((cx, cy, cx + 140 * math.cos(ang), cy + 140 * math.sin(ang)), fill=PINK, width=12)
            title(img, "满 60 分钟才能交卷", 960, 760, 74, GOLD, pop((rx - 0.2) / 0.25))
        else:
            img = graphic(t, "2C3258")
            teamleft(img, "按笔记示意  /  本地倒计时", PINK)
            d = D.Draw(img)
            d.rounded_rectangle((380, 270, 1540, 645), radius=24, fill="#0F172A", outline=GOLD, width=5)
            txt(img, "选手包无内置计时 → 自建 clock.json", 960, 365, 44, GOLD, 2)
            title(img, "start  /  deadline", 960, 480, 86, MINT, pop((t - b.lines[2].start_s) / 0.2))
            txt(img, "按选手 notes.md 示意", 960, 585, 30, MUTED, 0)

    elif k == 15:
        img = graphic(t, "2C3258")
        teamleft(img, "SenseNova  /  先焊死闹钟", PINK)
        actor(img, "表情_盯表死守键盘", 1360, 880, x)
        title(img, "这回绝不早交！", 545, 470, 118, GOLD, pop(x / 0.24))

    elif k == 16:
        if t < b.lines[1].start_s - 0.05:
            img = graphic(t, "383254")
            teamleft(img, "踩坑 1  /  早期 v3 遇到深沟", PINK)
            d = D.Draw(img)
            d.rectangle((720, 310, 1200, 650), fill="#0B132B", outline=SKY, width=5)
            txt(img, "深沟（不可达）", 960, 480, 44, SKY, 2)
            d.ellipse((460, 430, 570, 540), fill=PINK, outline=CREAM, width=6)
            title(img, "原地罚站……", 960, 225, 86, GOLD, pop(u * 3.0))
        else:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.end_s - b.lines[1].start_s))
            img = graphic(t, "623047")
            d = D.Draw(img)
            teamleft(img, "踩坑 2  /  早期把自家镖列进威胁表", PINK)
            title(img, "谁的回旋镖？", 118, 325, 96, CREAM, 1.0, "lm")
            title(img, "自己的。", 118, 498, 138, GOLD, pop((su - 0.1) / 0.15), "lm")
            paper(img, "威胁表  + 自己的镖", 125, 628, GOLD, 40)
            zeroed = su > 0.42
            for j in range(9):
                gx, gy = 1360 + (j % 3 - 1) * 162, 475 + (j // 3 - 1) * 162
                col = RED if zeroed else SKY
                d.ellipse((gx - 64, gy - 64, gx + 64, gy + 64), fill=INK, outline=col, width=6)
                if zeroed:
                    txt(img, "0", gx, gy, 84, col, 1, "mm", "s", pop((su - 0.42) / 0.1))
                elif j == 4:
                    txt(img, "停", gx, gy, 48, col, 1)
                else:
                    ux, uy = j % 3 - 1, j // 3 - 1
                    ang = math.atan2(uy, ux)
                    cs, sn = math.cos(ang), math.sin(ang)
                    d.line((gx - 24 * cs, gy - 24 * sn, gx + 22 * cs, gy + 22 * sn), fill=col, width=8)
                    d.polygon([(gx + 34 * cs, gy + 34 * sn), (gx + 8 * cs - 16 * sn, gy + 8 * sn + 16 * cs), (gx + 8 * cs + 16 * sn, gy + 8 * sn - 16 * cs)], fill=col)
            txt(img, "9 个走位选择" if not zeroed else "安全分全归零", 1360, 770, 44, CREAM, 1)

    elif k == 17:
        img = graphic(t, "313659")
        teamleft(img, "威胁表修正", MINT)
        l1 = b.lines[1]
        in_n = t >= l1.start_s - 0.08
        d = D.Draw(img)
        d.rounded_rectangle((635, 295, 1285, 425), radius=20, fill=INK, outline=RED if not in_n else MINT, width=5)
        txt(img, "威胁表：自己的镖", 960, 360, 56, CREAM, 2)
        if in_n:
            slash = ease((t - l1.start_s) / 0.28)
            d.line((650, 360, 650 + 620 * slash, 360), fill=RED, width=14)
            d.ellipse((865, 515, 1055, 705), fill=INK, outline=MINT, width=8)
            txt(img, "停", 960, 610, 76, MINT, 2, "mm", "s", pop((t - l1.start_s) / 0.2))
            actor(img, "小得意", 1565, 835, t - l1.start_s)
        else:
            actor(img, "豆包/开心", 345, 785, x, side=-1)
            paper(img, "字节  豆包", 64, 155, GOLD, 32)

    elif k == 18:
        if t < b.lines[1].start_s - 0.05:
            img = graphic(t, "4A2441")
            teamleft(img, "踩坑 3  /  两条指令打架", PINK)
            d = D.Draw(img)
            d.ellipse((830, 390, 1090, 650), fill=INK, outline=CREAM, width=6)
            txt(img, "脚", 960, 520, 96, CREAM, 2, "mm", "s")
            title(img, "← 想要镖", 460, 520, 88, MINT, pop(u * 3.0))
            title(img, "想躲开 →", 1460, 520, 88, RED, pop((u - 0.1) * 3.0))
            tickline(img, 240, 510, 1410, 0 if u > 0.28 else 5, RED if u > 0.28 else GOLD, 12, 34)
            if u > 0.28:
                title(img, "咔！进度没了", 960, 745, 86, PINK, pop((u - 0.28) / 0.1))
        else:
            img = graphic(t, "1A3E4C")
            teamleft(img, "最终代码  /  bot.cpp 第 41 行", MINT)
            actor(img, "认真", 1480, 845, t - b.lines[1].start_s)
            d = D.Draw(img)
            d.rounded_rectangle((110, 275, 1060, 600), radius=24, fill="#0D1526", outline=MINT, width=5)
            txt(img, "bot.cpp : 41", 160, 338, 32, MUTED, 0, "lm")
            title(img, "正在召回，先别动", 585, 455, 82, MINT, pop((t - b.lines[1].start_s) / 0.22))
            txt(img, "伏笔：后面冰原名场面全靠它！", 585, 550, 34, GOLD, 2)

    elif k == 19:
        # Full v1->v10 Evolution Chart (weak / mid / strong) + mymap.txt callout
        img = graphic(t, "1D2E48")
        teamleft(img, "本地演化曲线  /  v1 → v10（每版各 20 局）", GOLD)
        d = D.Draw(img)
        gx0, gy0, gw, gh = 175, 220, 1490, 480
        d.rounded_rectangle((gx0 - 30, gy0 - 35, gx0 + gw + 45, gy0 + gh + 85), radius=22, fill="#0F172A", outline="#334155", width=3)
        for pct in (0, 25, 50, 75, 100):
            yy = gy0 + gh - (pct / 100.0) * gh
            d.line((gx0, yy, gx0 + gw, yy), fill="#26334D", width=2)
            txt(img, f"{pct}%", gx0 - 44, yy, 24, MUTED, 0, "rm")
        # Progressive reveal across the 3 spoken sub-lines
        if t < b.lines[1].start_s:
            max_idx = int(ease(clamp(x / max(1.0, b.lines[1].start_s - b.start_s)) * 0.9) * 3) + 1
        elif t < b.lines[2].start_s:
            max_idx = 6
        else:
            max_idx = 9
        pts_w, pts_m, pts_s = [], [], []
        for i_v in range(min(max_idx, len(EVO_VERSIONS))):
            ver, vw, vm, vs = EVO_VERSIONS[i_v]
            px = gx0 + 60 + i_v * ((gw - 120) / (len(EVO_VERSIONS) - 1))
            pts_w.append((px, gy0 + gh - (vw / 100.0) * gh))
            pts_m.append((px, gy0 + gh - (vm / 100.0) * gh))
            pts_s.append((px, gy0 + gh - (vs / 100.0) * gh))
            txt(img, ver, px, gy0 + gh + 32, 26, GOLD if ver in ("v3", "v6", "v10") else CREAM, 1)
        for pts, col in [(pts_w, SKY), (pts_m, MINT), (pts_s, PINK)]:
            if len(pts) >= 2:
                d.line(pts, fill=col, width=6, joint="curve")
            for px, py in pts:
                d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=col, outline=INK, width=2)
        # Legend
        for li, (lnm, lcol) in enumerate([("弱档陪练", SKY), ("中档陪练", MINT), ("强档陪练", PINK)]):
            lx = 1280 + li * 165
            d.rectangle((lx, 145, lx + 26, 165), fill=lcol)
            txt(img, lnm, lx + 36, 155, 25, lcol, 0, "lm")
        # Callouts matching active narration
        if max_idx == 6:
            vx, vy = pts_w[5]
            d.ellipse((vx - 22, vy - 22, vx + 22, vy + 22), outline=RED, width=5)
            paper(img, "v6 反例：自战 60% / 弱档暴跌 10%", 595, 130, RED, 26)
        elif max_idx >= 9:
            vx, vy = pts_s[8]
            d.ellipse((vx - 22, vy - 22, vx + 22, vy + 22), outline=GOLD, width=5)
            paper(img, "自画 mymap.txt + 提前量 0.75 → v10 中档 93% / 强档 50%", 360, 130, MINT, 26)

    elif k == 20:
        # 14-model horizontal code-lines bar chart -> orig_glm_timer!
        if t < b.lines[2].start_s - 0.05:
            img = graphic(t, "1A2440")
            teamleft(img, "代码行数全榜对比  /  14 份纯 C++17 提交", GOLD)
            d = D.Draw(img)
            y0, rh = 148, 48
            max_ln = max(int(r["cpp_lines"]) for r in CODE_SORTED)
            prog = ease(clamp(x / 1.5))
            hl_top5 = t >= b.lines[1].start_s - 0.1
            for i_r, row in enumerate(CODE_SORTED):
                ry = y0 + i_r * rh
                ln_n = int(row["cpp_lines"])
                is_n = row["is_nova"] == "True"
                is_k = row["key"] == "kimi"
                col = GOLD if is_n else (SKY if (hl_top5 and is_k) else ("#FF7592" if row["rank"] == "1" else "#475569"))
                txt(img, row["name"], 430, ry + 18, 25 if (is_n or (hl_top5 and is_k)) else 22, GOLD if is_n else CREAM, 1 if is_n else 0, "rm")
                bw = max(18, int((ln_n / max_ln) * 1160 * prog))
                d.rounded_rectangle((455, ry + 4, 455 + bw, ry + 34), radius=8, fill=col)
                txt(img, f"{ln_n} 行" + ("  ← 全场最短！" if is_n else ""), 470 + bw, ry + 18, 25 if is_n else 21, GOLD if is_n else CREAM, 1 if is_n else 0, "lm")
        else:
            sx = t - b.lines[2].start_s
            img = shot("orig_glm", 3.8 + min(8.2, sx * 0.95))
            source(img, "原片引用  /  EP11 GLM 盯表")
            paper(img, "298 行最短 · 守到满时稳稳交卷", 64, 735, GOLD, 28)

    # ---- Ch.4 单挑实测 (21-23) ----
    elif k == 21:
        if t < b.lines[1].start_s - 0.05:
            # 1,664-game eval dashboard card while intro plays
            img = graphic(t, "1C2E4A")
            teamleft(img, "官方 4 倍挑战脚本实测  /  零超时零报错", MINT)
            d = D.Draw(img)
            cards = [
                ("总实测对局", "1,664 局", "1,248 单挑 + 416 混战", GOLD),
                ("常规单步最高", "1.02 ms", "预算上限 10 ms（0 超时）", MINT),
                ("第 0 步启动", "51.42 ms", "预算上限 1000 ms", SKY),
            ]
            for j, (ct, cv, cs, col) in enumerate(cards):
                bx = 120 + j * 580
                d.rounded_rectangle((bx, 275, bx + 520, 625), radius=24, fill="#0F172A", outline=col, width=5)
                txt(img, ct, bx + 260, 345, 36, MUTED, 1)
                title(img, cv, bx + 260, 455, 108, col, pop((x - j * 0.14) / 0.25))
                txt(img, cs, bx + 260, 560, 28, CREAM, 0)
        else:
            # Full continuous ep11_03_vs_doubao_duel @ ~1.0x!
            sx = t - b.lines[1].start_s
            su = clamp(sx / max(0.3, b.end_s - b.lines[1].start_s))
            img = shot("03", 1.2 + su * 11.1, 1.2, 960, 540)
            source(img, "另选加演  /  石阵 03（不计战报）")
            if su < 0.65:
                paper(img, "单挑豆包：实测 59 胜 6 平 31 负", 64, 136, GOLD, 28)
            else:
                title(img, "第 125 步：挡 + 斩 同判！", 960, 210, 68, GOLD, pop((su - 0.65) / 0.12))

    elif k == 22:
        # Full continuous ep11_02_vs_mimo_yinyang @ ~1.0x!
        img = shot("02", 4.8 + u * 14.3, 1.15, 960, 540)
        source(img, "复跑演示  /  阴阳深沟")
        paper(img, "单挑 MiMo：实测 51 胜 4 平 41 负" if u < 0.5 else "笔记吐槽：S 形深沟最难走", 64, 136, GOLD if u < 0.5 else SKY, 28)

    elif k == 23:
        if t < b.lines[1].start_s - 0.05:
            su = clamp(x / max(0.3, b.lines[1].start_s - b.start_s))
            img = shot("01", 2.0 + su * 9.8, 1.22, 960, 540)
            source(img, "另选加演  /  双湖胜 Kimi")
            paper(img, "看这把挺帅？但样本量有反转！", 64, 136, SKY, 28)
        else:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.end_s - b.lines[1].start_s))
            img = graphic(t, "293757")
            teamleft(img, "单挑 Kimi  /  扩样前后对比", SKY)
            actor(img, "Kimi/思考", 1550, 760, t - b.lines[1].start_s)
            d = D.Draw(img)
            morph = ease((su - 0.30) / 0.24)
            bar_l, bar_r = 160, 1180
            if morph < 0.5:
                ratio = 13 / 24
                txt(img, "初测 24 局（小样本）", 160, 315, 48, MUTED, 1, "lm")
                title(img, "13 胜  11 负", 160, 415, 112, GOLD, pop(su * 3.0), "lm")
            else:
                ratio = 42 / 96
                txt(img, "扩样 96 局（含初测）", 160, 315, 48, SKY, 1, "lm")
                title(img, "42 胜  54 负", 160, 415, 112, PINK, pop((su - 0.42) / 0.16), "lm")
            d.rounded_rectangle((bar_l, 540, bar_r, 608), radius=14, fill="#334155")
            d.rounded_rectangle((bar_l, 540, bar_l + (bar_r - bar_l) * ratio, 608), radius=14, fill=GOLD if morph < 0.5 else PINK)
            d.line(((bar_l + bar_r) / 2, 515, (bar_l + bar_r) / 2, 635), fill=CREAM, width=5)
            txt(img, "50%", (bar_l + bar_r) / 2, 665, 30, CREAM, 1)

    # ---- Ch.5 混战实验 (24-29) ----
    elif k == 24:
        if t < b.lines[1].start_s - 0.05:
            img = graphic(t, "253953")
            teamleft(img, "四人混战计分规则", GOLD)
            d = D.Draw(img)
            for j, (rk, pt, col) in enumerate([("第 1 名", "3 分", GOLD), ("第 2 名", "2 分", CREAM), ("第 3 名", "1 分", MUTED), ("第 4 名", "0 分", "#64748B")]):
                bx = 220 + j * 380
                d.rounded_rectangle((bx, 265, bx + 330, 445), radius=22, fill="#0F172A", outline=col, width=4)
                txt(img, rk, bx + 165, 320, 36, col, 1)
                title(img, pt, bx + 165, 390, 74, col, pop((x - j * 0.08) / 0.2))
            title(img, "每击杀一人  + 1 分", 960, 560, 76, MINT, pop((x - 0.35) / 0.2))
            txt(img, "同桌各自比本局总分", 960, 690, 40, CREAM, 1)
        else:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.end_s - b.lines[1].start_s))
            fn = round(95 + su * (535 - 95))
            gt = max(0, min(len(RP_05.states) - 1, int(TL_05.frames[min(len(TL_05.frames) - 1, fn)]["gt"])))
            z, cx, cy = 1.15, 960, 550
            img = shot_frame("05", fn, z, cx, cy)
            dim(img, "b", 130)
            source(img, "另选加演  /  古塔 62020")
            paper(img, "实时状态：持镖可挡 / 空手危险", 64, 765, GOLD, 26)
            st_obj = RP_05.states[gt]
            for seat, (nm, col) in enumerate([("SenseNova", PINK), ("Kimi", SKY), ("MiMo", PURPLE), ("豆包", GOLD)]):
                if not st_obj["chars"][seat]["alive"]:
                    continue
                has_d = st_obj["darts"][seat]["st"] == 0
                px, py = RP_05.char_pos(seat, gt)
                X, Y = TL_05.screen(fn, (px, -py, 0))
                txt(img, f"{nm} 持镖" if has_d else f"{nm} 空手", 960 + (X - cx) * z, 540 + (Y - cy) * z - 64, 24, col if has_d else RED, 4)

    elif k == 25:
        if t < b.lines[1].start_s - 0.05:
            su = clamp(x / max(0.3, b.lines[1].start_s - b.start_s))
            img = graphic(t, "1D2B44")
            d = D.Draw(img)
            teamleft(img, "真实状态  ×  0.2 秒观察延迟", SKY)
            source(img, "双湖实测坐标  /  自己不延迟")
            st_real = max(5, min(len(RP_01.states) - 1, int(56 + su * 26)))
            st_del = st_real - 4
            def draw_panel(px0: int, label_txt: str, delayed: bool):
                pw, ph, py0 = 800, 560, 200
                d.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=20, fill="#101828", outline=SKY if delayed else MINT, width=4)
                txt(img, label_txt, px0 + pw / 2, py0 - 34, 36, SKY if delayed else MINT, 2)
                for gx in range(px0 + 100, px0 + pw, 100):
                    d.line((gx, py0 + 20, gx, py0 + ph - 20), fill="#26334D", width=2)
                for gy in range(py0 + 95, py0 + ph, 95):
                    d.line((px0 + 20, gy, px0 + pw - 20, gy), fill="#26334D", width=2)
                def mp(pos): return (px0 + 60 + (pos[0] / 16.0) * (pw - 120), py0 + 60 + (pos[1] / 11.0) * (ph - 120))
                p0, p1 = mp(RP_01.char_pos(0, st_real)), mp(RP_01.char_pos(1, st_del if delayed else st_real))
                pd, pdt = mp(RP_01.dart_pos(1, st_del if delayed else st_real)), mp(RP_01.dart_pos(1, st_real))
                if delayed:
                    for seg in range(6):
                        a0, a1 = seg / 6.0, (seg + 0.55) / 6.0
                        d.line((pd[0] + (pdt[0] - pd[0]) * a0, pd[1] + (pdt[1] - pd[1]) * a0, pd[0] + (pdt[0] - pd[0]) * a1, pd[1] + (pdt[1] - pd[1]) * a1), fill=GOLD, width=5)
                    d.ellipse((pdt[0] - 14, pdt[1] - 14, pdt[0] + 14, pdt[1] + 14), outline=GOLD, width=4)
                    txt(img, "前推 4 步预测", (pd[0] + pdt[0]) / 2, (pd[1] + pdt[1]) / 2 - 42, 24, GOLD, 2)
                d.ellipse((p0[0] - 24, p0[1] - 24, p0[0] + 24, p0[1] + 24), fill=INK, outline=PINK, width=6)
                txt(img, "自己", p0[0], p0[1] + 42, 24, PINK, 2)
                d.ellipse((p1[0] - 24, p1[1] - 24, p1[0] + 24, p1[1] + 24), fill=INK, outline=SKY, width=6)
                txt(img, "对手", p1[0], p1[1] - 42, 24, SKY, 2)
                d.ellipse((pd[0] - 15, pd[1] - 15, pd[0] + 15, pd[1] + 15), fill=GOLD, outline=CREAM, width=3)
            draw_panel(115, f"场上实际 · 第 {st_real} 步", False)
            draw_panel(1005, f"她收到的 · 对手慢 4 步（{st_del}）", True)
        else:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.end_s - b.lines[1].start_s))
            fn = round(85 + su * (495 - 85))
            img = shot_frame("06", fn, 1.12, 960, 540)
            source(img, "另选加演  /  浮冰 62030（大佬局）")
            if 125 <= fn < 185:
                paper(img, "一脚 + 一镖带走第 7 名 Grok！", 64, 136, GOLD, 26)
            elif 220 <= fn < 290:
                paper(img, "Astra 把 Opus 踹下冰海！", 64, 136, SKY, 26)
            elif fn >= 380:
                paper(img, "跟榜首 Astra 撑到最后拿第二！", 64, 136, PINK, 26)

    elif k == 26:
        # Clean matchup card during line 0 -> crisp continuous Icefloes 62007!
        if t < b.lines[1].start_s - 0.05:
            img = graphic(t, "1C344F")
            teamleft(img, "另选加演  /  浮冰 62007（不计入战报）", GOLD)
            title(img, "本桌四位选手", 960, 235, 92, CREAM, pop(x / 0.22))
            for j, (av, nm, col) in enumerate([(NOVA_AVATAR, "SenseNova", PINK), ("Hydrogen", "Hydrogen", "#FDE68A"), ("DeepSeek", "DeepSeek", SKY), ("Kimi", "Kimi", PURPLE)]):
                cx = 360 + j * 400
                sc = pop((x - j * 0.1) / 0.22)
                put(img, avatar_circle(av, 170, col, 7), cx, 470, "mm", sc)
                txt(img, nm, cx, 600, 38, col, 2, opacity=clamp(sc))
            paper(img, "看点：12 步召回 vs 11 次中断！", 675, 690, GOLD, 32)
        elif t < b.lines[2].start_s - 0.05:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.lines[2].start_s - b.lines[1].start_s))
            fn = round(60 + su * (138 - 60))
            gt = TL_07.frames[min(len(TL_07.frames) - 1, fn)]["gt"]
            z, cx, cy = 1.38, 933, 666
            img = shot_frame("07", fn, z, cx, cy)
            dim(img, "b", 165)
            teamleft(img, "加演实战  /  浮冰 62007", GOLD)
            source(img, "本局不计入 1,664 局战报")
            pointer(img, TL_07, RP_07, fn, 0, "SenseNova", GOLD, z, cx, cy)
            if 19 <= gt < 34:
                pointer(img, TL_07, RP_07, fn, 2, "DeepSeek", SKY, z, cx, cy)
        elif t < b.lines[3].start_s - 0.05:
            su = clamp((t - b.lines[2].start_s) / max(0.3, b.lines[3].start_s - b.lines[2].start_s))
            fn = round(138 + su * (190 - 138))
            gt = TL_07.frames[min(len(TL_07.frames) - 1, fn)]["gt"]
            z, cx, cy = 1.38, 933, 666
            img = shot_frame("07", fn, z, cx, cy)
            dim(img, "b", 168)
            source(img, "浮冰 62007  /  加演实战")
            if gt < 54:
                teamleft(img, "SenseNova  /  站定召回", MINT)
                pointer(img, TL_07, RP_07, fn, 0, "SenseNova", GOLD, z, cx, cy)
                tickline(img, 765, 675, 1245, max(0, min(12, int(gt) - 40)), MINT, 12, 26)
            else:
                teamleft(img, "Kimi  /  轮到她了", SKY)
                pointer(img, TL_07, RP_07, fn, 3, "Kimi", SKY, z, cx, cy)
        else:
            su = clamp((t - b.lines[3].start_s) / max(0.3, b.end_s - b.lines[3].start_s))
            fn = round(166 + su * (375 - 166))
            gt = TL_07.frames[min(len(TL_07.frames) - 1, fn)]["gt"]
            cnt = sum(gt >= st for st in KIMI_CANCEL_STEPS)
            z, cx = 1.38, 933
            cy = 666 - 108 * ease((fn - 244) / 50.0)
            img = shot_frame("07", fn, z, cx, cy)
            dim(img, "b", 172)
            teamleft(img, "Kimi  /  召回中断", SKY)
            source(img, "浮冰 62007  /  加演实战")
            if gt < 156:
                pointer(img, TL_07, RP_07, fn, 3, "Kimi", SKY, z, cx, cy)
            tickline(img, 772, 670, 1250, cnt, RED, 11, 26)
            title(img, f"中断 {cnt} 次", 960, 700, 86, GOLD if cnt < 11 else PINK, 1.0)

    elif k == 27:
        l1 = b.lines[1]
        if t < l1.start_s - 0.08:
            img = graphic(t, "293E6A")
            actor(img, "Kimi/无语", 335, 845, x, side=-1)
            paper(img, "月之暗面  Kimi", 64, 150, SKY, 32)
            d = D.Draw(img)
            d.rounded_rectangle((700, 300, 1790, 620), radius=24, fill="#0D1526", outline=SKY, width=5)
            txt(img, "kimi-k3.1-pro/player.cpp : 317-328", 750, 360, 30, MUTED, 0, "lm")
            title(img, "附近有危险 → 放弃召回先躲", 1245, 485, 64, SKY, pop(x / 0.22))
        else:
            img = graphic(t, "27234E")
            d = D.Draw(img)
            teamleft(img, "你来猜  /  起手时来镖方向", GOLD)
            source(img, "粉点 = SenseNova 的镖")
            d.line((960, 145, 960, 805), fill="#8578A4", width=3)
            for cx, st, seq in [(500, 53, 1), (1420, 156, 9)]:
                title(img, f"第 {seq} 次召回", cx, 198, 76, CREAM)
                draw_recall_trace(img, st, cx, 0.0, static_preview=True)
            if t >= l1.voice_end_s - 0.15:
                title(img, "左、右、都能、都悬？", 960, 775, 86, GOLD, 1.0 + 0.06 * math.sin(t * 9.0))
                sub_override = ""

    elif k == 28:
        if t < b.lines[1].start_s - 0.06:
            su = clamp((t - b.start_s) / max(0.3, b.lines[1].start_s - b.start_s))
            img = graphic(t, "27234E")
            d = D.Draw(img)
            teamleft(img, "改动作实验  /  逐步重算对照", MINT)
            source(img, "慢放示意  /  12 步 = 0.6 秒")
            d.line((960, 145, 960, 820), fill="#8578A4", width=2)
            q = clamp((su - 0.08) / 0.72) * 12.0
            for cx, st, seq in [(500, 53, 1), (1420, 156, 9)]:
                title(img, f"第 {seq} 次召回", cx, 195, 76, CREAM)
                draw_recall_trace(img, st, cx, q, static_preview=False)
        elif t < b.lines[2].start_s - 0.06:
            sx = t - b.lines[1].start_s
            img = graphic(t, "27465C")
            teamleft(img, "改动作实验  /  11 个起点分别测试", MINT)
            title(img, "同一句「站住」", 960, 220, 108, CREAM)
            d = D.Draw(img)
            for j in range(11):
                ux, uy = 160 + j * 160, 445
                sc = pop((sx - 0.08 * j) / 0.24)
                r = 62 * sc
                c = MINT if j < 8 else PINK
                d.ellipse((ux - r, uy - r, ux + r, uy + r), fill=c)
                txt(img, str(j + 1), ux, uy, 62, INK, 0, "mm", "s", sc)
                txt(img, "✓" if j < 8 else "✕", ux, uy + 88, 36, c, 2, opacity=clamp(sc))
            title(img, "前 8 次，镖能起飞", 680, 660, 96, MINT, pop((sx - 0.5) / 0.22))
            title(img, "后 3 次，先挨镖", 1500, 660, 82, PINK, pop((sx - 0.9) / 0.22))
            source(img, "同局分别试 · 起飞 ≠ 接住/必胜")
        else:
            sx = t - b.lines[2].start_s
            img = graphic(t, "353C71")
            actor(img, "Kimi/生气" if sx > 1.2 else "Kimi/无语", 1490, 895, sx)
            teamleft(img, "月之暗面  Kimi", SKY)
            title(img, "下次弹幕喊站住", 104, 330, 118, CREAM, pop((sx + 0.08) / 0.24), "lm")
            if sx > 1.2:
                title(img, "麻烦报一下第几次！", 102, 540, 128, GOLD, pop((sx - 1.2) / 0.22), "lm")

    elif k == 29:
        # Full 13-Opponent Duel x FFA Matchup Matrix + DeepSeek +1 punchline!
        img = graphic(t, "1A2644")
        teamleft(img, "13 对手全对位矩阵  /  单挑 vs 混战（各 96 局）", GOLD)
        paper(img, "混战实力值暴涨  +93.8 分！", 1405, 42, MINT, 26)
        d = D.Draw(img)
        y0, rh = 152, 48
        in_ds = t >= b.lines[-1].start_s - 0.08
        for hx, hs in [(200, "对手"), (530, "单挑 96 局"), (805, "单挑得分率"), (1070, "混战 96 局"), (1355, "混战得分率")]:
            txt(img, hs, hx, y0 - 28, 22, MUTED, 0, "mm")
        for i_m, r in enumerate(MATCHUP):
            ry = y0 + i_m * rh
            opp_k = r["opponent"]
            dw, dd, dl = int(r["duel_w"]), int(r["duel_d"]), int(r["duel_l"])
            fw, fd, fl = int(r["ffa_w"]), int(r["ffa_d"]), int(r["ffa_l"])
            dr_pct = float(r["duel_win_rate_pct"])
            fr_pct = float(r["ffa_win_rate_pct"])
            is_win_ffa = fr_pct > 50.0
            is_ds = opp_k == "deepseek"
            if is_ds and in_ds:
                d.rounded_rectangle((70, ry - 4, 1525, ry + rh - 6), radius=8, fill="#1E3A5F", outline=SKY, width=3)
            elif is_win_ffa:
                d.rectangle((70, ry - 4, 1525, ry + rh - 6), fill="#14332C")
            elif i_m % 2 == 0:
                d.rectangle((70, ry - 4, 1525, ry + rh - 6), fill="#1E2944")
            txt(img, r["display"], 86, ry + 18, 22, MINT if is_win_ffa else CREAM, 1 if is_win_ffa else 0, "lm")
            txt(img, f"{dw}-{dd}-{dl}", 530, ry + 18, 22, CREAM, 0, "mm")
            # Mini bars
            bw_d = round(dr_pct * 2.1)
            d.rectangle((660, ry + 10, 660 + bw_d, ry + 28), fill=PINK)
            txt(img, f"{dr_pct:.1f}%", 895, ry + 18, 20, PINK, 0, "lm")
            txt(img, f"{fw}-{fd}-{fl}", 1070, ry + 18, 22, MINT if is_win_ffa else CREAM, 1 if is_win_ffa else 0, "mm")
            bw_f = round(fr_pct * 2.1)
            d.rectangle((1195, ry + 10, 1195 + bw_f, ry + 28), fill=MINT if is_win_ffa else SKY)
            txt(img, f"{fr_pct:.1f}%", 1425, ry + 18, 20, MINT if is_win_ffa else SKY, 0, "lm")
        if in_ds:
            actor(img, "DeepSeek/无语", 1675, 760, t - b.lines[-1].start_s)
            paper(img, "+1（摁灰）", 1545, 220, "#64748B", 26)
        elif t >= b.lines[2].start_s - 0.1:
            paper(img, "对 DeepSeek +1", 1545, 505, GOLD, 26)

    # ---- Ch.6 天桥榜首 (30-32) ----
    elif k == 30:
        l1 = b.lines[1]
        if t < l1.start_s - 0.05:
            img = graphic(t, "254452")
            teamleft(img, "月之暗面  Kimi", SKY)
            actor(img, "Kimi/思考", 420, 855, x, side=-1)
            title(img, "叫榜首 Astra 来站一次！", 1210, 455, 102, GOLD, pop(x / 0.22))
        else:
            img = shot("orig_astra", 0.8 + (t - l1.start_s) * 0.95)
            source(img, "原片引用  /  EP11 榜首示意")

    elif k == 31:
        if t < b.lines[1].start_s - 0.08:
            su = clamp(x / max(0.3, b.lines[1].start_s - b.start_s))
            img = graphic(t, "26354E")
            if su < 0.5:
                teamleft(img, "单挑榜首 Astra  /  官方实测总账", PINK)
                title(img, "1 胜  95 负", 960, 455, 176, GOLD, pop(su * 3.0))
                txt(img, "手上只有总账，无法定位那一局种子", 960, 635, 42, CREAM, 2)
            else:
                teamleft(img, "另选加演  /  天桥 61028", MINT)
                title(img, "天桥加演 · 61028", 960, 435, 138, MINT, pop((su - 0.5) / 0.16))
                txt(img, "本局单独演示，不计入 1,664 局战报", 960, 610, 46, GOLD, 2)
        else:
            su = clamp((t - b.lines[1].start_s) / max(0.3, b.end_s - b.lines[1].start_s))
            fn = round(276 + su * (556 - 276))
            z = 1.38 + ease((su - 0.25) / 0.4) * 0.12 - ease((su - 0.72) / 0.25) * 0.22
            cx = 820 + ease((su - 0.35) / 0.6) * 200
            img = shot_frame("04", fn, z, cx, 595)
            dim(img, "b", 118)
            teamleft(img, "加演  /  天桥 61028", MINT)
            source(img, "SenseNova × Astra")
            if 362 <= fn < 464:
                cnt = sum(j <= fn for j in ASTRA_CANCEL_FRAMES)
                if cnt:
                    title(img, f"召回中断  ×  {cnt}", 960, 742, 92, PINK)
            elif 464 <= fn < 469:
                title(img, "第 8 次起飞！", 960, 742, 98, MINT, pop((fn - 464) / 5.0))
            elif 469 <= fn < 515:
                title(img, "0.1 秒双镖撞落！", 960, 742, 82, GOLD, pop((fn - 469) / 6.0))
            elif fn >= 548:
                title(img, "同时命中！", 80, 240, 82, GOLD, pop((fn - 548) / 5.0), "lm")

    elif k == 32:
        if t < b.lines[2].start_s - 0.08:
            img = graphic(t, "394061")
            teamleft(img, "天桥加演  /  第 315 步", MINT)
            in_n = t >= b.lines[1].start_s - 0.08
            actor(img, "Astra/无语", 330, 840, x, side=-1)
            paper(img, "OpenAI  Astra", 64, 155, MINT, 32)
            title(img, "我踢中了。", 810, 355, 112, MINT, pop((x + 0.06) / 0.22))
            if in_n:
                actor(img, "小得意", 1605, 840, t - b.lines[1].start_s)
                paper(img, "SenseNova", 1570, 155, PINK, 32)
                title(img, "我也砍中了。", 1035, 635, 108, GOLD, pop((t - b.lines[1].start_s) / 0.22))
        else:
            su = clamp((t - b.lines[2].start_s) / max(0.3, b.end_s - b.lines[2].start_s))
            if su < 0.56:
                img = graphic(t, "353C5D")
                teamleft(img, "裁判判定  /  第 315 步", GOLD)
                d = D.Draw(img)
                d.rounded_rectangle((220, 285, 900, 635), radius=24, fill="#0F172A", outline=MINT, width=5)
                txt(img, "Astra", 560, 355, 42, MINT, 2)
                title(img, "踢中 → 击退", 560, 495, 88, MINT, pop(su * 3.0))
                d.rounded_rectangle((1020, 285, 1700, 635), radius=24, fill="#0F172A", outline=GOLD, width=5)
                txt(img, "SenseNova", 1360, 355, 42, GOLD, 2)
                title(img, "斩中 → 出局", 1360, 495, 88, GOLD, pop((su - 0.14) * 3.0))
            else:
                img = shot("04", 19.3 + ((su - 0.56) / 0.44) * 1.1, 1.85, 860, 680)
                source(img, "天桥加演 · 第 315 步后")

    # ---- Ch.7 赛后复盘 (33-34) — SiliconRaven Left-3D + Right-Mechanism Split Panels! ----
    elif k == 33:
        img = graphic(t, "13243B")
        teamleft(img, "赛后深度复盘  /  强在哪？（保命三件套）", MINT)
        f3d = shot("05", 6.0 + min(12.0, u * 12.0), 1.1, 960, 540)
        draw_split_3d_panel(
            img,
            f3d,
            "为什么混战冲进前十？",
            [
                ("① 绝对保命铁律", "安全距离 × 220，掉坑直接 -300 万", MINT),
                ("② oppActivity 动态憋镖", "对手越爱扔，出手门限缩到 2.8m", GOLD),
                ("③ 真引擎前推 4 步", "提前补 0.2s 延迟，格挡不盲猜", SKY),
            ],
            code_lines=[
                "bot.cpp:232  score = clear * 220 + pos;",
                "bot.cpp:275  thr = aggro ? 2800 : 5200;",
                "bot.cpp:60   dart::Game(gi, obs).step(4);",
            ],
            accent=MINT,
            left_badge="古塔混战实机复盘",
        )

    elif k == 34:
        img = graphic(t, "2B1D38")
        teamleft(img, "赛后深度复盘  /  弱在哪？（真实短板）", PINK)
        in_punch = t >= b.lines[2].start_s - 0.08
        f3d = shot("02", 6.0 + min(12.5, u * 12.5), 1.12, 960, 540)
        draw_split_3d_panel(
            img,
            f3d,
            "298 行漏掉了什么？",
            [
                ("① 草丛记忆盲区", "不可见对手当不存在（unknown=1）", PINK),
                ("② 混战无多目标策略", "只盯最近一人，纯靠保命苟前十", GOLD),
                ("③ 空转近 9ms 算力", "单步 1.02ms / 上限 10ms 未加搜索", SKY),
            ],
            code_lines=[
                "notes.md:54  只盯最近目标，未做混战分工",
                "notes.md:125 草丛对手在推演里直接消失",
                "result.json  max_step = 1.02 ms (<10 ms)",
            ],
            accent=PINK,
            left_badge="阴阳深沟复盘",
        )
        if in_punch:
            dim(img, "r", 205)
            actor(img, "尴尬地笑", 1515, 760, t - b.lines[2].start_s, y=1045)
            title(img, "下回补上搜索！", 1515, 225, 68, GOLD, pop((t - b.lines[2].start_s) / 0.22))

    # ---- Ch.8 总榜下期 (35-37) ----
    elif k == 35:
        if t < b.lines[1].start_s - 0.08:
            img = graphic(t, "1C2A47")
            teamleft(img, "1,664 局实测汇总", GOLD)
            title(img, "1,248 单挑  +  416 混战", 960, 290, 96, CREAM, pop(x / 0.24))
            d = D.Draw(img)
            d.line((200, 520, 1720, 520), fill=MUTED, width=6)
            for val, lbl in [(-200, "-200"), (-100, "-100"), (0, "0（原 13 人均值）"), (100, "+100"), (200, "+200")]:
                px = 960 + val * 3.1
                d.line((px, 495, px, 545), fill=GOLD if val == 0 else CREAM, width=6 if val == 0 else 4)
                txt(img, lbl, px, 585, 32, GOLD if val == 0 else CREAM, 1)
            txt(img, "多 100 分 ≈ 六四开胜率", 960, 695, 48, MINT, 2)
        else:
            img = graphic(t, "151C36")
            teamleft(img, "14 模型完整参照榜  /  原榜名单不洗牌", GOLD)
            d = D.Draw(img)
            y_start, row_h = 152, 46
            hdr_x = [140, 210, 600, 770, 960, 1140, 1340]
            for tx, hs in zip(hdr_x, ["名次", "模型", "单挑", "混战", "综合", "代码行数", "备注"]):
                txt(img, hs, tx, y_start - 30, 24, MUTED, 0, "lm")
            for idx_r, row in enumerate(LEADERBOARD):
                ry = y_start + idx_r * row_h
                is_n = row["is_nova"] == "True"
                if is_n:
                    d.rounded_rectangle((115, ry - 4, 1805, ry + row_h - 6), radius=8, fill="#581C3C", outline=GOLD, width=3)
                elif idx_r % 2 == 0:
                    d.rectangle((115, ry - 4, 1805, ry + row_h - 6), fill="#1E2944")
                col = GOLD if is_n else CREAM
                vals = [f"第 {row['rank']}", row["name"], row["duel_rating"], row["ffa_rating"], row["rating"], f"{row['cpp_lines']} 行", "混战第 10 · 最短代码" if is_n else ("榜首" if row["rank"] == "1" else "")]
                for tx, vs in zip(hdr_x, vals):
                    txt(img, vs, tx, ry + 17, 26 if is_n else 23, col, 1 if is_n else 0, "lm")
            paper(img, "混战 -59.0 · 参照第 10", 1425, 34, MINT, 26)
            paper(img, "综合 -105.9 · 第 12 / 14", 1425, 84, PINK, 26)

    elif k == 36:
        img = graphic(t, "1C2340")
        teamleft(img, "单挑 Astra  /  1 胜 95 负", GOLD)
        actor(img, "自然微笑", 1480, 865, x)
        d = D.Draw(img)
        arc_u = ease(clamp(x / max(0.9, b.dur_s - 0.85)))
        gx = 240 + arc_u * 1020
        gy = 520 - math.sin(arc_u * math.pi) * 230
        d.ellipse((gx - 34, gy - 34, gx + 34, gy + 34), outline=GOLD, width=6)
        d.ellipse((gx - 22, gy - 22, gx + 22, gy + 22), fill=GOLD)
        filled = min(12, int(arc_u * 12.99))
        tickline(img, 705, 220, 960, filled, GOLD, 12, 24)
        txt(img, "站够 0.6 秒 · 接住了", 590, 765, 38, GOLD if filled == 12 else CREAM, 2)

    elif k == 37:
        # Double-reference teaser: @硅鸦《AI 链球大战》正片 (BV1uAyuzME81) + 番外 (BV12xmmz2Ejq)
        img = graphic(t, "1C2840")
        in_punch = t >= b.lines[2].start_s - 0.08
        teamleft(img, "下期预告  /  参考 UP 主 @硅鸦《AI 链球大战》正片 & 番外", GOLD)
        draw_flail_teaser(img, t, 465, 520)
        d = D.Draw(img)
        if not in_punch:
            d.rounded_rectangle((910, 175, 1830, 735), radius=24, fill="#0F172A", outline=GOLD, width=4)
            title(img, "下期双线挑战", 1370, 250, 64, GOLD, pop(x / 0.24))
            d.rounded_rectangle((955, 315, 1785, 435), radius=14, fill="#1E293B", outline=MINT, width=3)
            txt(img, "正片参考：16 大模型浮岛链球混战", 1370, 355, 30, MINT, 1)
            txt(img, "嵌球拔锤 0.40s · 挨打清零 / 轻身当钩爪", 1370, 400, 26, CREAM, 0)
            d.rounded_rectangle((955, 465, 1785, 585), radius=14, fill="#1E293B", outline=PINK, width=3)
            txt(img, "番外参考：跨代挑战海外旗舰 AI", 1370, 505, 30, PINK, 1)
            txt(img, "国模能打过多久前的海外旗舰？", 1370, 550, 28, GOLD, 1)
            txt(img, "BV1uAyuzME81  ·  BV12xmmz2Ejq", 1370, 665, 28, MUTED, 0)
        else:
            actor(img, "表情_盯表死守键盘", 1475, 880, t - b.lines[2].start_s)
            title(img, "又要读条 0.4 秒？！", 1045, 275, 82, PINK, pop((t - b.lines[2].start_s) / 0.22))
            title(img, "下期还给表吗？", 1045, 390, 88, GOLD, pop((t - b.lines[2].start_s - 0.16) / 0.22))
        if t > TOTAL_S - 0.55:
            dim(img, "a", int(clamp((t - (TOTAL_S - 0.55)) / 0.55) * 255), (7, 11, 25))
    else:
        img = graphic(t, "141932")

    draw_active_sub(img, b, t, sub_override)
    ease_wipe(img, t, CHAPTER_CUTS)
    draw_progress_bar(img, t, CHAPTERS, TOTAL_S)
    return img


# ---------------------------------------------------------------------------
# Sample-Accurate 48kHz Audio Mix
# ---------------------------------------------------------------------------
def build_audio_mix(out_wav_f32: Path) -> None:
    n_tot = _H(TOTAL_S)
    vo_bus = np.zeros((n_tot, 2), np.float32)
    bg_bus = np.zeros((n_tot, 2), np.float32)
    fx_bus = np.zeros((n_tot, 2), np.float32)
    duck = np.ones(n_tot, np.float32)

    def add(bus: np.ndarray, q: np.ndarray, t0: float) -> None:
        l = _H(t0)
        if l >= n_tot or len(q) == 0:
            return
        bus[l : min(n_tot, l + len(q))] += q[: n_tot - l]

    for ln in LINES:
        add(vo_bus, _fade(load_wav_mono_stereo(ln.wav), 0.005, 0.015), ln.start_s)
        ds = max(0, _H(ln.start_s - 0.08))
        de = min(n_tot, _H(ln.voice_end_s + 0.22))
        if de > ds:
            v = np.arange(ds, de)
            env = np.interp(v, [_H(ln.start_s - 0.08), _H(ln.start_s - 0.015), _H(ln.voice_end_s - 0.05), _H(ln.voice_end_s + 0.22)], [1.0, _gain(-12.0), _gain(-12.0), 1.0])
            duck[ds:de] = np.minimum(duck[ds:de], env.astype(np.float32))

    @cache(12)
    def bgm_raw(bid: str) -> np.ndarray:
        return _read_audio(next(BGM_DIR.glob(f"{bid}_*")))

    def put_bgm(bid: str, t0: float, t1: float, offset_s: float = 0.0, db: float = -20.0, fade_out: float = 0.35) -> None:
        if t1 <= t0 + 0.1:
            return
        src = bgm_raw(bid)
        need = _H(t1 - t0)
        st = _H(offset_s) % len(src)
        chunks, cur, got = [], st, 0
        while got < need:
            take = min(need - got, len(src) - cur)
            chunks.append(src[cur : cur + take])
            got += take; cur = 0
        q = np.concatenate(chunks, axis=0)
        q = q * (_gain(db) / float(np.sqrt(np.mean(q * q)) + 1e-9))
        add(bg_bus, _fade(q, 0.12, fade_out), t0)

    put_bgm("62", 0.0, BEATS[8].start_s, 0.0, -20.2)
    put_bgm("1029", BEATS[8].start_s, BEATS[12].start_s, 2.0, -20.4)
    put_bgm("1140", BEATS[12].start_s, BEATS[21].start_s, 1.0, -20.2)
    put_bgm("824", BEATS[21].start_s, BEATS[24].start_s, 0.0, -20.2)
    put_bgm("140", BEATS[24].start_s, BEATS[30].start_s, 8.0, -19.8)
    put_bgm("62", BEATS[30].start_s, BEATS[33].start_s, 18.0, -19.6)
    put_bgm("1142", BEATS[33].start_s, BEATS[35].start_s, 0.0, -20.5)
    put_bgm("471", BEATS[35].start_s, BEATS[36].end_s - 0.85, 0.0, -20.0, fade_out=0.65)
    put_bgm("1003", BEATS[37].start_s, TOTAL_S - 0.25, 0.0, -20.2, fade_out=0.65)

    @cache(16)
    def sfx_raw(sid: str) -> np.ndarray:
        return _read_audio(next(SFX_DIR.glob(f"{sid}_*")))

    def fx(t0: float, sid: str, peak: float = 0.2, shift_s: float = 0.0, length_s: float | None = None, pan: float = 0.0) -> None:
        if t0 < 0 or t0 >= TOTAL_S:
            return
        q = sfx_raw(sid)[_H(shift_s) :]
        if length_s is not None:
            q = q[: _H(length_s)]
        if len(q) == 0:
            return
        q = q.copy() * (peak / float(np.max(np.abs(q)) + 1e-9))
        q *= np.array([min(1.0, 1.0 - pan), min(1.0, 1.0 + pan)], dtype=np.float32)
        add(fx_bus, _fade(q, 0.002, 0.08), t0)

    def tick(t0: float, freq: float = 820.0, amp: float = 0.09) -> None:
        s = np.arange(_H(0.085), dtype=np.float32) / SR
        w = (np.sin(2 * math.pi * freq * s) + 0.45 * np.sin(4 * math.pi * freq * s)) * amp * np.exp(-s * 48) * (1 - np.exp(-s * 1200))
        add(fx_bus, np.repeat(w[:, None], 2, axis=1), t0)

    for ct in CHAPTER_CUTS:
        fx(ct - 0.14, "1492", 0.17, 0.90, 0.65)
    fx(BEATS[1].start_s + 0.08, "3005", 0.18)
    for j in range(9):
        tick(BEATS[2].start_s + 0.12 + j * 0.17, 580 + j * 55, 0.075)
    fx(BEATS[3].start_s + 0.18, "1999", 0.22, 0.0, 1.1)
    fx(BEATS[5].lines[1].start_s - 0.08, "3141", 0.18)
    fx(BEATS[7].start_s + 0.25, "578", 0.16, 0.0, 1.1)
    fx(BEATS[9].start_s + BEATS[9].dur_s * 0.56, "1993", 0.22, 0.0, 0.9)
    fx(BEATS[12].start_s + 1.5, "2884", 0.24, 0.1, 1.4)
    fx(BEATS[16].start_s + BEATS[16].dur_s * 0.66, "3141", 0.20)
    fx(BEATS[18].start_s + BEATS[18].dur_s * 0.30, "3141", 0.22)
    fx(BEATS[19].lines[1].start_s + 0.15, "3005", 0.16)
    fx(BEATS[20].start_s + 0.1, "3005", 0.16)
    fx(BEATS[21].lines[1].start_s + (BEATS[21].end_s - BEATS[21].lines[1].start_s) * 0.70, "1687", 0.28, 0.0, 0.9)
    # Icefloes 62007 11 interrupts
    b26_s = BEATS[26].lines[3].start_s
    b26_d = max(0.5, BEATS[26].end_s - b26_s)
    for j, fr_i in enumerate(KIMI_CANCEL_FRAMES):
        tick(b26_s + b26_d * clamp((fr_i - 166) / (375 - 166)), 1140 - j * 48, 0.13)
    fx(b26_s + b26_d * ((338 - 166) / (375 - 166)), "1687", 0.34, 0.0, 1.1)
    # Quiz ticks
    q0 = BEATS[27].lines[1].voice_end_s
    for j in range(4):
        tick(q0 + j * 0.52, 1020, 0.10)
    # Counterfactual ticks
    b28_s = BEATS[28].start_s
    b28_d = max(0.5, BEATS[28].lines[1].start_s - b28_s)
    for j in range(12):
        tick(b28_s + b28_d * (0.08 + 0.72 * j / 12.0), 660 + j * 18, 0.09)
    fx(b28_s + b28_d * (0.08 + 0.72 * 6 / 12.0), "1687", 0.26, 0.0, 0.9, pan=0.45)
    fx(b28_s + b28_d * 0.80, "1999", 0.22, 0.0, 1.1, pan=-0.4)
    # Matchup matrix DS punchline
    fx(BEATS[29].lines[-1].start_s + 0.1, "578", 0.16, 0.0, 1.0)
    # Skybridge 7 interrupts + clash + step 315
    b31_s = BEATS[31].lines[1].start_s
    b31_d = max(0.5, BEATS[31].end_s - b31_s)
    for j, fr_i in enumerate(ASTRA_CANCEL_FRAMES):
        tick(b31_s + b31_d * ((fr_i - 276) / (556 - 276)), 1180 - j * 80, 0.13)
    fx(b31_s + b31_d * ((469 - 276) / (556 - 276)), "2980", 0.24, 0.0, 0.8)
    fx(b31_s + b31_d * ((554 - 276) / (556 - 276)), "1687", 0.32, 0.0, 1.1)
    # Gold-dot catch chime -> flail teaser ding
    fx(BEATS[36].end_s - 0.55, "1993", 0.28, 0.0, 1.2)
    fx(BEATS[37].start_s + 0.14, "1993", 0.20, 0.0, 1.0)

    mix = _fade(vo_bus + fx_bus + bg_bus * duck[:, None], 0.015, 0.28)
    mix.astype("<f4").tofile(out_wav_f32)


def write_timeline_csv(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "beat", "chapter", "speaker", "start_s", "end_s", "voice_end_s", "display_text"])
        for ln in LINES:
            w.writerow([ln.id, ln.beat, ln.chapter, ln.speaker, f"{ln.start_s:.3f}", f"{ln.slot_end_s:.3f}", f"{ln.voice_end_s:.3f}", ln.display_text])


def run_check() -> None:
    from PIL import ImageDraw
    pts = [
        (BEATS[9].start_s + BEATS[9].dur_s * 0.20, "09_before"),
        (BEATS[9].start_s + BEATS[9].dur_s * 0.72, "09_joined"),
        (BEATS[19].lines[1].start_s + 1.0, "19_v6_cliff"),
        (BEATS[19].lines[2].start_s + 1.5, "19_v10_end"),
        (BEATS[20].start_s + 2.5, "20_code_bars"),
        (BEATS[20].lines[2].start_s + 2.0, "20_glm"),
        (BEATS[21].start_s + 2.0, "21_1664_dash"),
        (BEATS[21].lines[1].start_s + 5.0, "21_doubao_3d"),
        (BEATS[22].start_s + 5.0, "22_mimo_3d"),
        (BEATS[24].lines[2].start_s + 2.0, "24_ruins_ffa"),
        (BEATS[25].lines[1].start_s + 2.0, "25_top_ffa"),
        (BEATS[26].start_s + 1.5, "26_4p_card"),
        (BEATS[26].lines[3].start_s + 4.0, "26_11x_kimi"),
        (BEATS[27].lines[1].voice_end_s + 0.8, "27_quiz"),
        (BEATS[29].lines[2].start_s + 0.5, "29_matrix_13"),
        (BEATS[29].lines[3].start_s + 0.8, "29_matrix_ds"),
        (BEATS[31].lines[1].start_s + 5.0, "31_skybridge"),
        (BEATS[33].lines[1].start_s + 2.0, "33_review_pro"),
        (BEATS[34].lines[2].start_s + 0.8, "34_review_con"),
        (BEATS[35].lines[1].start_s + 2.5, "35_rank_14"),
        (BEATS[37].start_s + 2.0, "37_flail_dual"),
        (BEATS[37].lines[2].start_s + 0.8, "37_timer_end"),
    ]
    cols, tw, th, lh = 4, 480, 270, 30
    rows = math.ceil(len(pts) / cols)
    sheet = I.new("RGB", (cols * tw, rows * (th + lh)), (15, 23, 42))
    dr = ImageDraw.Draw(sheet)
    for j, (ts, tag) in enumerate(pts):
        im = render_frame(min(TOTAL_FRAMES - 1, round(ts * FPS)))
        cx, cy = (j % cols) * tw, (j // cols) * (th + lh)
        sheet.paste(im.resize((tw, th), I.Resampling.LANCZOS), (cx, cy))
        dr.text((cx + 10, cy + th + 6), f"B{tag} @{ts:.2f}s", font=font(18), fill=GOLD)
    out = Path("/tmp/qa_ep11_v5a_check.jpg")
    sheet.save(out, quality=92)
    print(f"Saved V5-A QA sheet: {out} ({len(pts)} frames)")


def run_render() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_timeline_csv(OUT_DIR / "EP11_timeline.csv")
    render_and_mux_mp4(
        render_frame_fn=render_frame,
        build_audio_fn=build_audio_mix,
        total_frames=TOTAL_FRAMES,
        total_s=TOTAL_S,
        chapters=CHAPTERS,
        out_mp4=OUT_DIR / "EP11_final_preview.mp4",
        tmp_stem="ep11_v5a",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.check:
        run_check()
    elif args.render:
        run_render()
    else:
        print(f"Loaded V5-A timeline: {len(LINES)} lines, {len(BEATS)} beats, {TOTAL_S:.2f}s ({TOTAL_S/60:.2f} min, {TOTAL_FRAMES} frames)")
        for s0, s1, name in CHAPTERS:
            print(f"  [{name}] {s0:6.2f}s -> {s1:6.2f}s ({s1 - s0:.2f}s)")
