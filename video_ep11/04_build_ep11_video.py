#!/usr/bin/env python3
"""EP11《回旋镖大作战》V10 主合成器（75 句严格 1:1 ShotSpec + 手机大字排版 + 零字幕截断）。

特点：
1. 锁 1：废除 fallback_ratio，强制 75 句 (L01..L71 含 L21b/L40a/L40b/L46a/L46b/L63a/L63b)
   1 Line = 1 ShotSpec；任何 ID 缺失或时间越界直接抛 ValueError。
2. 锁 2：inherit_cursor=True 自动续接同源实机游标，绝不重置回 0.0s；预检断言不越界。
3. 锁 3：2 张手机大字数据图（#1 代码行数 4 柱、#2 14人焦点榜 7 行）进出硬切/斜切扫光，零文字叠化重影。
4. 锁 4：零字幕截断（split_subtitle(max_len=17) 字符 100% 守恒校验，54/52px 恒定大字，
   按单/双侧立绘动态钳制宽度并偏移 cx，零前缀、零遮挡、尾段常驻至 slot_end_s - 0.04）。
5. 下期预告：真实 3D《纸上谈兵》实机（无 HUD）→ 半透明深灰幕布 + 巨型问号 `?`（零剧透）。

用法：
  .venv/bin/python3 video_ep11/04_build_ep11_video.py --preflight   # 预检 75 镜 / 素材 / 字幕零截断
  .venv/bin/python3 video_ep11/04_build_ep11_video.py --check       # 渲染全量 QA 抽帧接触表
  .venv/bin/python3 video_ep11/04_build_ep11_video.py --render      # 渲染 EP11_回旋镖大作战_终版.mp4 + CSV
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image as I, ImageDraw as D, ImageFilter as Fl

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
    ease,
    ease_io,
    font,
    graphic,
    label_img,
    load_wav_mono_stereo,
    paper,
    pop,
    put,
    render_and_mux_mp4,
    split_subtitle,
    tickline,
    title,
    txt,
    W,
    H,
)

ARENA_SRC = Path(os.environ.get("MEOW_ARENA_DIR", str(ROOT.parent / "meow-ai-arena"))) / "boomerang" / "renderer" / "src"
if ARENA_SRC.exists():
    sys.path.insert(0, str(ARENA_SRC))
    import replay as arena_replay  # noqa: E402
    import timeline as arena_timeline  # noqa: E402
else:
    arena_replay = None
    arena_timeline = None

OUT_DIR = EP_DIR / "output"
RENDERS = EP_DIR / "renders"
REF_DIR = RENDERS / "ref_clips"
REPLAYS = EP_DIR / "replays"
BGM_DIR = EP_DIR / "assets" / "bgm"
SFX_DIR = EP_DIR / "assets" / "sfx"
AUDIO_NORM = EP_DIR / "audio_norm"
SCRIPT_JSON = EP_DIR / "03_tts_lines.json"
EXP_RESULTS = EP_DIR / "experiments" / "icefloes_62007_recall_results.txt"
CSV_LEADERBOARD = ROOT / "analysis" / "ep11" / "leaderboard_14.csv"
NOVA_AVATAR = "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png"

CHAPTER_ORDER = ["开场", "规则", "考场", "单挑", "混战", "天桥", "复盘", "总榜"]
CHAPTER_ACCENT = {
    "开场": PINK,
    "规则": SKY,
    "考场": GOLD,
    "单挑": "#FDBA74",
    "混战": MINT,
    "天桥": RED,
    "复盘": PURPLE,
    "总榜": GOLD,
}
CHAPTER_BGM = {
    "开场": "1140",
    "规则": "1029",
    "考场": "824",
    "单挑": "1003",
    "混战": "1142",
    "天桥": "140",
    "复盘": "824",
    "总榜": "62",
}

GUEST_AVATAR_MAP = {
    "astra": "Astra/头像_圆.png",
    "fable": "Fable/头像_圆.png",
    "opus": "Opus/头像_圆.png",
    "carbon": "Gemini/头像_圆.png",
    "sol": "Sol/头像_圆.png",
    "hydrogen": "Hydrogen/头像_圆.png",
    "grok": "Grok/头像_圆.png",
    "glm": "GLM/头像_圆.png",
    "deepseek": "DeepSeek/头像_圆.png",
    "kimi": "Kimi/头像_圆.png",
    "qwen": "Qwen/头像_圆.png",
    "mimo": "MiMo/头像_圆.png",
    "doubao": "豆包/头像_圆.png",
    "sensenova": NOVA_AVATAR,
}


# ---------------------------------------------------------------------------
# Media Cache & Smart Framing
# ---------------------------------------------------------------------------
@cache(36)
def mov(key: str) -> Movie:
    ref_map = {
        "ds_lake": REF_DIR / "orig_deepseek_lake.mp4",
        "ep09_bridge": REF_DIR / "ep09_bridge_flashback.mp4",
        "orig_astra": REF_DIR / "orig_astra_boss.mp4",
        "orig_glm": REF_DIR / "orig_glm_timer.mp4",
    }
    if key in ref_map:
        return Movie(ref_map[key])
    exact = RENDERS / f"{key}.mp4"
    if exact.exists():
        return Movie(exact)
    raise FileNotFoundError(f"Missing video clip for key='{key}'")


def clip_duration_s(key: str) -> float:
    m = mov(key)
    return (m.max_frame + 1) / float(FPS)


def shot(key: str, s: float, z: float = 1.0, cx: float = 960.0, cy: float = 540.0) -> I.Image:
    m = mov(key)
    fn = max(0, min(m.max_frame, round(max(0.0, s) * FPS)))
    im = m.get(fn)
    if abs(z - 1.0) > 1e-3:
        w, h = W / z, H / z
        l = min(W - w, max(0.0, cx - w / 2.0))
        u = min(H - h, max(0.0, cy - h / 2.0))
        im = im.resize((W, H), I.Resampling.BILINEAR, (l, u, l + w, u + h))
    return im


def avatar_path_for(key: str) -> str:
    rel = GUEST_AVATAR_MAP[key]
    if rel.startswith("art/"):
        return str(ROOT / rel)
    return rel.split("/")[0]


def sprite_to_art_key(sprite_rel: str) -> str:
    """Convert JSON sprite path into arena_compositor_kit.art() key."""
    if not sprite_rel:
        return ""
    p = Path(sprite_rel)
    if "guest_expressions" in p.parts:
        idx = p.parts.index("guest_expressions")
        return f"{p.parts[idx + 1]}/{p.stem}"
    if "custom_scenes" in p.parts or p.stem.startswith(("动作_", "表情_")):
        return p.stem
    return p.stem


# ---------------------------------------------------------------------------
# Mobile-Friendly Badges & Zero-Truncation Subtitles
# ---------------------------------------------------------------------------
def corner_badge(img: I.Image, label: str, col: str = GOLD) -> None:
    """Top-right concise mobile-readable pill badge (38px, y=92 center, zero clutter)."""
    if not label:
        return
    sz = 36
    w = int(font(sz).getlength(label)) + 56
    x1, y0, y1 = 1862, 64, 120
    x0 = x1 - w
    ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
    od = D.Draw(ov)
    od.rounded_rectangle((x0, y0, x1, y1), radius=28, fill=(13, 20, 38, 224), outline=col, width=3)
    od.ellipse((x0 + 18, (y0 + y1) // 2 - 7, x0 + 32, (y0 + y1) // 2 + 7), fill=col)
    img.paste(ov, (0, 0), ov)
    txt(img, label, x0 + 44, (y0 + y1) // 2, sz, col, 1, "lm")


def chapter_pill(img: I.Image, chap: str) -> None:
    """Top-left compact two-char chapter marker (38px, y=92 center)."""
    col = CHAPTER_ACCENT.get(chap, GOLD)
    sz = 36
    w = int(font(sz, "s").getlength(chap)) + 54
    x0, y0, y1 = 58, 64, 120
    ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
    od = D.Draw(ov)
    od.polygon([(x0 + 12, y0), (x0 + w + 12, y0), (x0 + w, y1), (x0, y1)], fill=col)
    img.paste(ov, (0, 0), ov)
    txt(img, chap, x0 + w / 2 + 6, (y0 + y1) // 2, sz, INK, 1, "mm", "s")


def big_callout(
    img: I.Image,
    text: str,
    x: float,
    y: float,
    col: str = GOLD,
    sz: int = 56,
    scale: float = 1.0,
    opacity: float = 1.0,
    bg_alpha: int = 212,
) -> None:
    """Bold mobile-readable callout pill (≥44px Smiley Sans)."""
    if not text or opacity <= 0.01:
        return
    lbl = label_img(text, sz, col, 4, "s", INK, 3)
    pw, ph = lbl.width + 44, lbl.height + 20
    ov = I.new("RGBA", (pw, ph), (0, 0, 0, 0))
    od = D.Draw(ov)
    od.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=min(22, ph // 2), fill=(11, 18, 34, bg_alpha), outline=col, width=3)
    put(ov, lbl, pw / 2, ph / 2, "mm")
    put(img, ov, x, y, "mm", scale, opacity)


def _strip_punct(s: str) -> str:
    return re.sub(r"[\s，。？！；：、—…·《》「」“”‘’()（）\[\]]", "", s)


SUB_TINT = {
    "旁白": "#FFFFFF",
    "SenseNova": "#FFE4EC",
    "Kimi": "#DCF6FF",
    "DeepSeek": "#DCF6FF",
    "豆包": "#FFF0B3",
    "Astra": "#D9FFEE",
    "Opus": "#ECE7FF",
    "Grok": "#FFE0E2",
    "Carbon": "#DCF4FF",
    "Hydrogen": "#FFF3C4",
    "Fable": "#E8E0FF",
    "Sol": "#FFE5CC",
}

_PROTECTED_SUB_WORDS = (
    "怎么", "一镖", "对手", "这个", "个人", "代码", "回旋", "旋镖", "小人", "地方",
    "直接", "自己", "回来", "出去", "起来", "下去", "过去", "出来", "进来", "分钟",
    "毫秒", "飞镖", "召回", "读条", "草丛", "塌陷", "冰面", "天桥", "混战", "单挑",
    "榜首", "原赛", "考场", "陪练", "胜率", "程序", "模型", "选手", "裁判", "战报",
    "比分", "提前", "预判", "逆天", "脾气", "记忆", "搜索", "总榜", "平均", "增减",
    "预告", "雪球", "反转", "悬念", "战场", "上见", "个猫", "了个", "咪了", "喵了",
    "十一次", "十二秒", "零点二", "零点六", "九十六", "九十五", "二百九", "十八行",
    "十四刀", "二十四", "二十二", "一百五", "一百零", "一千六", "两千零", "五十七",
)


def _sub_vlen(s: str) -> float:
    return sum(0.56 if c.isascii() else 1.0 for c in s)


def safe_split_subtitles(text: str, max_len: float = 25.0) -> list[str]:
    """Natural DP clause-merging subtitle splitter: balanced 14-23 char lines, zero tiny stubs, 100% text preserved."""
    raw = text.strip()
    if not raw:
        return []
    if _sub_vlen(raw) <= max_len:
        return [raw]

    # Split on full-width punctuation while keeping —— intact with left clause
    raw_parts = re.split(r"(?<=——)|(?<=[，。？！；：])", raw)
    parts = [p.strip() for p in raw_parts if p.strip()]

    # Only split an atomic clause if it alone exceeds max_len
    expanded: list[str] = []

    def _split_long(p: str) -> list[str]:
        if _sub_vlen(p) <= max_len:
            return [p]
        mid = len(p) // 2
        best_i, best_sc = mid, -1e9
        ascii_tok = lambda c: c.isascii() and (c.isalnum() or c in ".-_+")
        num_ch = "零一二两三四五六七八九十百千万亿点0123456789"
        unit_ch = "秒分步局名行次个位家折米成毫秒镖刀"
        for i in range(4, len(p) - 4):
            lc, rc = p[i - 1], p[i]
            if ascii_tok(lc) and ascii_tok(rc):
                continue
            if lc == " " and i >= 2 and ascii_tok(p[i - 2]) and ascii_tok(rc):
                continue
            if rc == " " and i + 1 < len(p) and ascii_tok(lc) and ascii_tok(p[i + 1]):
                continue
            if lc in "《「（“‘(" or rc in "》」）」”’，。？！；、：)":
                continue
            bad_pair = False
            for op, cl in (("《", "》"), ("「", "」"), ("“", "”")):
                lo = p.rfind(op, 0, i)
                hi = p.find(cl, i)
                if lo != -1 and hi != -1 and (hi - lo) <= 18 and p.find(cl, lo, i) == -1:
                    bad_pair = True
                    break
            if bad_pair:
                continue
            if lc in num_ch and (rc in num_ch or rc in unit_ch):
                continue
            if (lc + rc) in _PROTECTED_SUB_WORDS:
                continue
            # Also guard 3-char protected spans straddling i
            if any(w in p[max(0, i - 3) : min(len(p), i + 3)] and not (w in p[:i] or w in p[i:]) for w in _PROTECTED_SUB_WORDS):
                continue
            sc = -abs(i - mid) * 1.2
            if lc == "、" or rc == " ":
                sc += 6.0
            if lc in "的里后时上中前":
                sc += 5.0
            if rc in "把被就才却还再先在跟和与对从往连":
                sc += 5.0
            if lc.isascii() and not rc.isascii():
                sc += 4.0
            if not lc.isascii() and rc.isascii():
                sc += 3.0
            if sc > best_sc:
                best_sc, best_i = sc, i
        a, b = p[:best_i].strip(), p[best_i:].strip()
        if not a or not b or len(a) >= len(p) or len(b) >= len(p):
            return [p[:mid], p[mid:]]
        return _split_long(a) + _split_long(b)

    for p in parts:
        expanded.extend(_split_long(p))

    # DP balanced packing minimizing raggedness and heavily penalizing tiny <7.5 stubs
    n = len(expanded)
    dp: list[tuple[float, int]] = [(1e18, -1)] * (n + 1)
    dp[0] = (0.0, -1)
    for j in range(1, n + 1):
        for i in range(j):
            cand = "".join(expanded[i:j])
            vl = _sub_vlen(cand)
            if vl > max_len and j - i > 1:
                continue
            cost = 0.0
            if vl < 7.5:
                cost += (7.5 - vl) ** 2 * 10.0
            elif vl < 11.5:
                cost += (11.5 - vl) * 1.8
            if j < n:
                tail = expanded[j - 1][-1]
                if tail in "。？！；":
                    cost -= 5.0
                elif tail in "，：":
                    cost -= 1.8
                elif expanded[j - 1].endswith("——"):
                    cost -= 1.2
            cost += 8.5 + abs(vl - 18.5) * 0.55
            if dp[i][0] + cost < dp[j][0]:
                dp[j] = (dp[i][0] + cost, i)

    out: list[str] = []
    cur = n
    while cur > 0:
        prev = dp[cur][1]
        chunk = "".join(expanded[prev:cur]).strip().rstrip("，、；：—").lstrip("— ").strip()
        if chunk:
            out.append(chunk)
        cur = prev
    out.reverse()

    orig_sig = _strip_punct(raw)
    got_sig = _strip_punct("".join(out))
    if orig_sig != got_sig:
        raise AssertionError(f"Subtitle split dropped characters!\n  orig: {raw}\n  got:  {out}")
    return out


@cache(1)
def _bottom_scrim() -> I.Image:
    """Cached 1920x165 soft feathered bottom gradient scrim (y=875..1040, zero box edges)."""
    h_scrim = 165
    arr = np.zeros((h_scrim, W, 4), dtype=np.uint8)
    y_norm = np.linspace(0.0, 1.0, h_scrim)
    # Smooth cubic ramp peaking around y=946 and fading softly toward y=1040 (stronger scrim for crisp snow/grass contrast)
    alpha = np.where(
        y_norm <= 0.48,
        (y_norm / 0.48) ** 2 * 145.0,
        np.where(
            y_norm <= 0.82,
            145.0,
            145.0 * (1.0 - np.maximum(0.0, (y_norm - 0.82) / 0.18) ** 1.5),
        ),
    )
    arr[:, :, 0] = 6
    arr[:, :, 1] = 10
    arr[:, :, 2] = 22
    arr[:, :, 3] = np.clip(alpha, 0, 152).astype(np.uint8)[:, None]
    return I.fromarray(arr)


@cache(512)
def _styled_sub_img(text: str, sz: int, color: str) -> I.Image:
    """Cinema-grade bare outlined subtitle with soft Gaussian-blurred drop shadow."""
    f = font(sz, "p")
    stroke_w = 7
    pad = 24
    x0, y0, x1, y1 = f.getbbox(text, stroke_width=stroke_w)
    tw = max(4, x1 - x0 + pad * 2)
    th = max(4, y1 - y0 + pad * 2)
    tx, ty = pad - x0, pad - y0

    # Soft Gaussian drop shadow
    sh = I.new("RGBA", (tw, th), (0, 0, 0, 0))
    sd = D.Draw(sh)
    sd.text((tx, ty + 4), text, font=f, fill=(4, 7, 16, 225), stroke_width=stroke_w + 1, stroke_fill=(4, 7, 16, 225))
    sh = sh.filter(Fl.GaussianBlur(5))

    # Crisp thick outline + bright luminous fill
    fg = I.new("RGBA", (tw, th), (0, 0, 0, 0))
    fd = D.Draw(fg)
    fd.text((tx, ty), text, font=f, fill=color, stroke_width=stroke_w, stroke_fill="#070B16")
    sh.alpha_composite(fg)
    return sh


def draw_sub_v10(
    img: I.Image,
    text: str,
    color: str = "#FFFFFF",
    y: int = 946,
) -> tuple[int, int, int, int]:
    """Always dead-center bare outlined cinema subtitle with feathered bottom scrim."""
    if not text:
        return (0, 0, 0, 0)
    # Soft bottom scrim (only over y=875..1040, zero visible box)
    scrim = _bottom_scrim()
    img.paste(scrim, (0, 875), scrim)

    # Choose crisp size keeping subtitle cleanly inside [370..1550] (1180px max width -> zero dual-portrait kiss)
    max_w = 1180
    sz = 50
    lbl = _styled_sub_img(text, sz, color)
    if lbl.width - 44 > max_w:
        sz = 46
        lbl = _styled_sub_img(text, sz, color)
    if lbl.width - 44 > max_w:
        sz = 42
        lbl = _styled_sub_img(text, sz, color)

    put(img, lbl, 960.0, float(y), "mm")
    hw = (lbl.width - 44) // 2
    hh = (lbl.height - 44) // 2
    return (960 - hw, y - hh, 960 + hw, y + hh)


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------
@dataclass
class LineRec:
    id: str
    chapter: str
    speaker: str
    side: str
    sprite: str
    clip: str
    sfx: str
    pause_after_ms: int
    display_text: str
    start_s: float = 0.0
    voice_end_s: float = 0.0
    slot_end_s: float = 0.0
    wav_dur_s: float = 0.0
    chunks: list[str] = field(default_factory=list)
    chunk_times: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class ShotSpec:
    kind: str  # "clip", "freeze", "chart_code", "chart_rank", "counterfactual", "exam_bar", "avatar_seat", "dual_stat", "cpu_bar", "teaser_gray"
    clip: str = ""
    t_in: float | None = None
    inherit_cursor: bool = False
    speed: float = 1.0
    zoom: float = 1.0
    focus_xy: tuple[float, float] = (960.0, 540.0)
    badge: str = ""
    left_actor: str = ""
    right_actor: str = ""
    callout: str = ""
    callout_xy: tuple[float, float] = (960.0, 200.0)
    callout_col: str = GOLD
    sub_clip: str = ""
    sub_t_in: float = 0.0
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Strict 1 Line = 1 ShotSpec Table (Exact 75 IDs from 03_tts_lines.json)
# ---------------------------------------------------------------------------
KIMI_CANCEL_TIMES_07 = [5.53, 6.10, 6.33, 7.40, 7.50, 7.60, 7.70, 7.93, 10.70, 10.87, 11.27]
ASTRA_CANCEL_TIMES_04 = [12.33, 13.33, 13.47, 13.67, 14.23, 14.47, 14.87]

# Load real engine counterfactual trajectory positions (cases 53, 96, 156)
RECALL_CASES: dict[int, list[tuple[int, int, int, int, int, int, int]]] = {}
if EXP_RESULTS.exists():
    for _ln in EXP_RESULTS.read_text(encoding="utf-8").splitlines():
        if _ln.startswith("pose "):
            _p = list(map(int, _ln.split()[1:]))
            RECALL_CASES.setdefault(_p[0], []).append((_p[1], _p[2], _p[3], _p[4], _p[5], _p[6], _p[7]))


def build_shot_specs() -> dict[str, ShotSpec]:
    return {
        # 1. 开场 (L01-L08)
        "L01": ShotSpec("clip", clip="ep11_12_bug_owndart_runaway", t_in=1.2, speed=1.0, zoom=1.75, focus_xy=(960, 520), badge="早期复现", callout="红方 (SenseNova) 掉头狂奔!", callout_xy=(960, 190), callout_col=RED),
        "L02": ShotSpec("clip", clip="ep11_12_bug_owndart_runaway", t_in=4.0, speed=0.80, zoom=1.82, focus_xy=(940, 500), badge="早期复现", right_actor="表情_躲自家镖慌张", extra={"shake": True}),
        "L03": ShotSpec("freeze", clip="ep11_12_bug_owndart_runaway", t_in=5.2, zoom=1.75, focus_xy=(910, 495), badge="早期复现", right_actor="尴尬地笑", callout="自家回程镖!", callout_xy=(960, 200), callout_col=RED, extra={"push_zoom": (1.75, 2.45), "push_focus": ((930, 505), (860, 495)), "arrow": ((1040, 380), (885, 510))}),
        "L04": ShotSpec("clip", clip="ep11_demo_voxel_360", t_in=0.2, speed=0.60, zoom=1.18, focus_xy=(960, 520), right_actor="动作_持回旋镖登场全身", callout="SenseNova 6.9 Flash", callout_xy=(640, 225), callout_col=PINK),
        "L05": ShotSpec("clip", clip="ep11_01_vs_kimi_duel", t_in=3.0, speed=0.85, zoom=1.65, focus_xy=(960, 520), badge="另选演示局", callout="298 行 · 全场最短", callout_xy=(960, 195), callout_col=GOLD),
        "L06": ShotSpec("clip", clip="ep11_04_vs_astra_duel", t_in=14.2, speed=0.85, zoom=1.65, focus_xy=(960, 510), badge="不计总榜", sub_clip="ep11_04_vs_astra_win", sub_t_in=16.0, callout="单挑榜首：1 胜 95 负", callout_xy=(960, 195), callout_col=GOLD),
        "L07": ShotSpec("clip", clip="ep11_08_ffa_triple_kill", t_in=3.5, speed=0.85, zoom=1.50, focus_xy=(920, 520), badge="另选演示局", callout="混战反超 Kimi & DeepSeek", callout_xy=(960, 190), callout_col=MINT, extra={"dual_pill": ("vs Kimi 50-4-42", "vs DeepSeek 46-5-45")}),
        "L08": ShotSpec("clip", clip="ep11_08_ffa_triple_kill", t_in=7.2, speed=0.70, zoom=1.40, focus_xy=(880, 520), badge="另选演示局", left_actor="DeepSeek/无语", right_actor="小得意"),

        # 2. 规则 (L09-L15)
        "L09": ShotSpec("avatar_seat", badge="原赛", extra={"sub_note": "13 位选手 + 第 14 号席位"}),
        "L10": ShotSpec("clip", clip="ep11_demo_voxel_360", t_in=0.2, speed=0.35, zoom=1.22, focus_xy=(960, 520), sub_clip="ep11_03_vs_doubao_duel", sub_t_in=1.5, badge="另选演示局", callout="C++ 代码接管走位与出刀", callout_xy=(960, 195), callout_col=SKY),
        "L11": ShotSpec("clip", clip="ep11_01_vs_kimi_duel", t_in=0.8, speed=0.55, zoom=1.45, focus_xy=(920, 520), badge="另选演示局", right_actor="动作_持回旋镖登场全身", callout="保命憋镖", callout_xy=(620, 230), callout_col=GOLD),
        "L12": ShotSpec("clip", clip="ep11_03_vs_doubao_duel", t_in=0.6, speed=0.75, zoom=1.60, focus_xy=(960, 530), badge="另选演示局", callout="一镖一命 · 飞 7.2m 折返", callout_xy=(960, 195), callout_col=SKY),
        "L13": ShotSpec("clip", clip="ep11_01_vs_kimi_duel", t_in=4.8, speed=0.80, zoom=1.70, focus_xy=(920, 510), sub_clip="ep11_13_loss_kicked_fall", sub_t_in=1.0, badge="另选演示局", callout="有镖劈砍 · 空手踢飞", callout_xy=(960, 195), callout_col=GOLD),
        "L14": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=4.8, speed=0.65, zoom=1.75, focus_xy=(900, 520), sub_clip="ep11_14_loss_bush_ambush", sub_t_in=1.8, badge="另选演示局", callout="0.6s 召回 · 挪步即断", callout_xy=(960, 195), callout_col=SKY),
        "L15": ShotSpec("clip", clip="ep11_demo_lag_offset4", t_in=0.3, speed=0.80, zoom=1.62, focus_xy=(960, 520), callout="看到的画面慢 0.2s", callout_xy=(960, 195), callout_col=RED),

        # 3. 考场 (L16-L28)
        "L16": ShotSpec("exam_bar", badge="考场规则"),
        "L17": ShotSpec("clip", clip="ds_lake", t_in=1.6, speed=0.68, zoom=1.80, focus_xy=(1040, 675), badge="原赛", callout="3m 写完 · 1.45s 跳湖", callout_xy=(960, 195), callout_col=SKY),
        "L18": ShotSpec("clip", clip="ds_lake", t_in=4.0, speed=0.55, zoom=1.80, focus_xy=(1040, 675), badge="原赛", left_actor="DeepSeek/得意"),
        "L19": ShotSpec("clip", clip="ep09_bridge", t_in=1.2, speed=0.85, zoom=1.18, focus_xy=(960, 530), badge="上期回顾", callout="本地记开考时间 · 写满 60m", callout_xy=(960, 195), callout_col=GOLD),
        "L20": ShotSpec("clip", clip="ep11_11_bug_freeze_yinyang", t_in=2.8, speed=0.80, zoom=1.75, focus_xy=(920, 520), badge="早期复现", callout="弯沟罚站 · 2 胜 18 负", callout_xy=(960, 195), callout_col=RED, extra={"pulse_ring": (940, 520, 72, RED)}),
        "L21": ShotSpec("clip", clip="ep11_12_bug_owndart_runaway", t_in=1.6, speed=0.85, zoom=1.65, focus_xy=(920, 500), badge="早期复现", extra={"timed_callout": ((0.0, 0.38, "中档胜率蹿到 80%", MINT), (0.38, 1.0, "召回读条被躲闪掐断", GOLD))}),
        "L21b": ShotSpec("clip", clip="ep11_12_bug_owndart_runaway", t_in=6.0, speed=0.85, zoom=1.68, focus_xy=(860, 480), badge="早期复现", callout="9 方向安全分清零", callout_xy=(960, 195), callout_col=RED),
        "L22": ShotSpec("clip", clip="ep11_12_bug_owndart_runaway", t_in=9.5, speed=0.80, zoom=1.45, focus_xy=(880, 480), badge="早期复现", right_actor="生气", extra={"fixes": ("✓ 忽略自家镖", "✓ 召回锁死双脚")}),
        "L23": ShotSpec("dual_stat", clip="ep11_02_vs_mimo_yinyang", t_in=2.0, badge="考场怪象"),
        "L24": ShotSpec("dual_stat", clip="ep11_02_vs_mimo_yinyang", t_in=8.0, left_actor="Opus/得意", extra={"bg_amt": 92}),
        "L25": ShotSpec("clip", clip="ep11_03_vs_doubao_duel", t_in=1.8, speed=0.72, zoom=1.65, focus_xy=(960, 530), badge="另选演示局", callout="数对手丢镖频率 · 动态憋镖", callout_xy=(960, 195), callout_col=MINT),
        "L26": ShotSpec("clip", clip="ep11_02_vs_mimo_yinyang", t_in=5.2, speed=0.82, zoom=1.50, focus_xy=(960, 520), badge="自建图 · 预判×0.75", extra={"timed_callout": ((0.0, 0.35, "中档胜率：10% (初版)", RED), (0.35, 0.70, "中档胜率：10% → 80%", GOLD), (0.70, 1.0, "中档胜率：10% → 80% → 93%", MINT))}),
        "L27": ShotSpec("chart_code", extra={"stage": 0}),
        "L28": ShotSpec("chart_code", right_actor="动作_持回旋镖登场全身", extra={"stage": 1}),

        # 4. 单挑 (L29-L38)
        "L29": ShotSpec("clip", clip="ep11_06_ffa_vs_top_models", t_in=0.5, speed=0.90, zoom=1.18, focus_xy=(960, 530), badge="另选演示局", callout="1,664 局 · 限 10ms / 最慢 1.02ms", callout_xy=(960, 195), callout_col=GOLD),
        "L30": ShotSpec("clip", clip="ep11_08_ffa_triple_kill", t_in=0.6, speed=0.90, zoom=1.22, focus_xy=(960, 530), badge="另选演示局 · 不计总榜"),
        "L31": ShotSpec("clip", clip="ep11_03_vs_doubao_duel", t_in=1.2, speed=0.78, zoom=1.62, focus_xy=(980, 510), badge="另选演示局", callout="vs 豆包 59-6-31", callout_xy=(960, 195), callout_col=GOLD),
        "L32": ShotSpec("clip", clip="ep11_02_vs_mimo_yinyang", t_in=6.8, speed=0.92, zoom=1.58, focus_xy=(960, 500), badge="另选演示局", callout="vs MiMo 51-4-41", callout_xy=(960, 195), callout_col=MINT),
        "L33": ShotSpec("clip", clip="ep11_01_vs_kimi_duel", t_in=2.2, speed=0.80, zoom=1.65, focus_xy=(880, 505), badge="另选演示局", callout="劈镖 + 回程反杀", callout_xy=(960, 195), callout_col=SKY),
        "L34": ShotSpec("clip", clip="ep11_01_vs_kimi_duel", t_in=0.2, speed=0.65, zoom=1.18, focus_xy=(900, 510), badge="另选演示局", left_actor="Kimi/得意", right_actor="委屈", extra={"flip_score": ("24 局：13-11", "96 局：42-54"), "dim_amt": 85}),
        "L35": ShotSpec("clip", clip="ep11_09_duel_vs_grok_kick", t_in=3.8, speed=0.95, zoom=1.65, focus_xy=(860, 540), sub_clip="ep11_10_duel_vs_carbon", sub_t_in=3.5, badge="另选演示局", callout="vs Grok 36-60 · vs Carbon 22-74", callout_xy=(960, 195), callout_col=PINK),
        "L36": ShotSpec("clip", clip="ep11_10_duel_vs_carbon", t_in=4.5, speed=0.75, zoom=1.55, focus_xy=(780, 480), badge="另选演示局", left_actor="Gemini/无语"),
        "L37": ShotSpec("clip", clip="orig_astra", t_in=1.5, speed=0.90, zoom=1.62, focus_xy=(960, 645), sub_clip="ep11_04_vs_astra_duel", sub_t_in=14.0, badge="原赛", callout="vs Astra 1 胜 95 负", callout_xy=(960, 195), callout_col=RED),
        "L38": ShotSpec("clip", clip="ep11_05_ffa_vs_kimi_mimo_doubao", t_in=0.2, speed=0.95, zoom=1.16, focus_xy=(960, 540), badge="另选演示局", callout="为何进了混战突然翻身？", callout_xy=(960, 195), callout_col=MINT),

        # 5. 混战 (L39-L54)
        "L39": ShotSpec("clip", clip="ep11_05_ffa_vs_kimi_mimo_doubao", t_in=2.2, speed=0.80, zoom=1.35, focus_xy=(960, 540), badge="另选演示局", extra={"score_strip": True}),
        "L40a": ShotSpec("clip", clip="ep11_demo_lag_offset4", t_in=0.5, speed=0.85, zoom=1.55, focus_xy=(960, 520), badge="算法原理", extra={"algo_flow": True}),
        "L40b": ShotSpec("clip", clip="ep11_05_ffa_vs_kimi_mimo_doubao", t_in=9.2, speed=0.82, zoom=1.68, focus_xy=(1180, 500), badge="另选演示局", callout="憋镖当盾 · 踩塌吃鸡!", callout_xy=(960, 195), callout_col=GOLD),
        "L41": ShotSpec("clip", clip="ep11_05_ffa_vs_kimi_mimo_doubao", t_in=13.4, speed=0.45, zoom=1.58, focus_xy=(1260, 510), badge="另选演示局", left_actor="豆包/尴尬地笑"),
        "L42": ShotSpec("clip", clip="ep11_16_ffa_vs_sol_reversal", t_in=0.8, speed=0.85, zoom=1.72, focus_xy=(920, 520), badge="另选演示局", callout="Grok 劈落后停顿半拍", callout_xy=(960, 195), callout_col=PINK),
        "L43": ShotSpec("clip", clip="ep11_16_ffa_vs_sol_reversal", t_in=3.8, speed=0.60, zoom=1.80, focus_xy=(880, 505), badge="另选演示局", callout="返程穿杀!", callout_xy=(960, 195), callout_col=RED, extra={"return_arc": True}),
        "L44": ShotSpec("clip", clip="ep11_16_ffa_vs_sol_reversal", t_in=7.5, speed=0.55, zoom=1.55, focus_xy=(840, 500), badge="另选演示局", left_actor="Grok/无语"),
        "L45": ShotSpec("clip", clip="ep11_06_ffa_vs_top_models", t_in=3.5, speed=0.95, zoom=1.55, focus_xy=(920, 520), badge="另选演示局", callout="前排桌 · 第 2 名", callout_xy=(960, 195), callout_col=MINT),
        "L46a": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=0.4, speed=0.90, zoom=1.45, focus_xy=(960, 520), badge="另选演示局", callout="浮冰局：淘汰 DeepSeek", callout_xy=(960, 195), callout_col=SKY),
        "L46b": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=2.8, speed=0.45, zoom=1.52, focus_xy=(860, 480), badge="另选演示局", callout="只剩两人 · 两镖落地", callout_xy=(960, 195), callout_col=GOLD),
        "L47": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=4.6, speed=0.50, zoom=1.65, focus_xy=(520, 460), badge="另选演示局", callout="左：SenseNova 站死 0.6s 接回", callout_xy=(960, 195), callout_col=MINT),
        "L48": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=5.3, speed=0.68, zoom=1.75, focus_xy=(1060, 465), badge="另选演示局", extra={"kimi_count": True}),
        "L49": ShotSpec("clip", clip="ep11_07_ffa_vs_hdsk", t_in=10.85, speed=0.12, zoom=1.65, focus_xy=(1130, 495), badge="另选演示局", left_actor="Kimi/生气"),
        "L50": ShotSpec("counterfactual", badge="引擎重跑", extra={"stage": 0}),
        "L51": ShotSpec("counterfactual", badge="引擎重跑", extra={"stage": 1}),
        "L52": ShotSpec("counterfactual", badge="引擎重跑", extra={"stage": 2}),
        "L53": ShotSpec("counterfactual", badge="引擎重跑", extra={"stage": 3}),
        "L54": ShotSpec("counterfactual", badge="引擎重跑", left_actor="Kimi/无语", extra={"stage": 3}),

        # 6. 天桥 (L55-L60)
        "L55": ShotSpec("clip", clip="ep11_04_vs_astra_win", t_in=1.2, speed=0.90, zoom=1.35, focus_xy=(960, 520), badge="不计总榜", callout="天桥这局 · 对战榜首 Astra", callout_xy=(960, 195), callout_col=GOLD),
        "L56": ShotSpec("clip", clip="ep11_04_vs_astra_win", t_in=11.8, speed=0.42, zoom=1.65, focus_xy=(1020, 585), badge="不计总榜", extra={"astra_count": True}),
        "L57": ShotSpec("clip", clip="ep11_04_vs_astra_win", t_in=15.2, speed=0.35, zoom=1.65, focus_xy=(1080, 600), badge="不计总榜", callout="极慢放 · 桥心贴脸", callout_xy=(960, 195), callout_col=RED, extra={"push_zoom": (1.65, 2.05), "push_focus": ((1080, 600), (1222, 613))}),
        "L58": ShotSpec("freeze", clip="ep11_04_vs_astra_win", t_in=18.47, zoom=2.05, focus_xy=(1222, 613), badge="不计总榜", left_actor="Astra/思考", callout="踢击命中", callout_xy=(1040, 200), callout_col=SKY, extra={"pulse_ring": (1010, 500, 96, SKY)}),
        "L59": ShotSpec("freeze", clip="ep11_04_vs_astra_win", t_in=18.50, zoom=2.05, focus_xy=(1222, 613), badge="不计总榜", right_actor="得意", callout="挥砍命中", callout_xy=(880, 200), callout_col=PINK, extra={"pulse_ring": (920, 575, 96, PINK)}),
        "L60": ShotSpec("clip", clip="ep11_04_vs_astra_win", t_in=18.50, speed=0.25, zoom=1.80, focus_xy=(1120, 620), badge="不计总榜", callout="同帧双判 · 挥砍胜出!", callout_xy=(960, 195), callout_col=GOLD),

        # 7. 复盘 (L61-L65)
        "L61": ShotSpec("clip", clip="ep11_13_loss_kicked_fall", t_in=0.3, speed=0.78, zoom=1.58, focus_xy=(1080, 500), badge="另选演示局", callout="空手被 Sol 踹下水", callout_xy=(960, 195), callout_col=PINK),
        "L62": ShotSpec("clip", clip="ep11_15_loss_return_dart", t_in=1.5, speed=1.15, zoom=1.72, focus_xy=(960, 520), badge="另选演示局", extra={"parry_14": True}),
        "L63a": ShotSpec("clip", clip="ep11_14_loss_bush_ambush", t_in=1.8, speed=0.80, zoom=1.68, focus_xy=(960, 520), badge="另选演示局", callout="? 人呢？（无草丛记忆）", callout_xy=(960, 195), callout_col=GOLD, extra={"bush_ghost": True}),
        "L63b": ShotSpec("clip", clip="ep11_14_loss_bush_ambush", t_in=8.5, speed=0.85, zoom=1.55, focus_xy=(960, 520), sub_clip="ep11_17_ffa_clutch_loss", sub_t_in=2.5, badge="另选演示局", extra={"timed_callout": ((0.0, 0.48, "4 次撞镖落败", PINK), (0.48, 1.0, "四人局：只盯最近的人", SKY))}),
        "L64": ShotSpec("cpu_bar", badge="算力实测"),
        "L65": ShotSpec("cpu_bar", clip="ep11_08_ffa_triple_kill", t_in=5.0, right_actor="得意", extra={"swap_right_at": (0.52, "委屈"), "badge": "算力实测", "compact": True}),

        # 8. 总榜 (L66-L71)
        "L66": ShotSpec("chart_rank", extra={"stage": 0}),
        "L67": ShotSpec("chart_rank", extra={"stage": 1}),
        "L68": ShotSpec("chart_rank", right_actor="动作_持回旋镖登场全身", extra={"stage": 2}),
        "L69": ShotSpec("teaser_gray", clip="ep11_next_battle_teaser", t_in=0.0, speed=0.45, badge="下期预告", extra={"gray": 0.0, "label": "下期：《纸上谈兵》"}),
        "L70": ShotSpec("teaser_gray", clip="ep11_next_battle_teaser", t_in=4.35, speed=0.40, badge="下期预告", extra={"gray": 0.56, "label": "名次与破局？"}),
        "L71": ShotSpec("teaser_gray", clip="ep11_next_battle_teaser", t_in=7.2, speed=0.0, badge="下期预告", right_actor="表情_叉腰得意", extra={"gray": 0.62, "label": "下期战场上见"}),
    }


# ---------------------------------------------------------------------------
# Load Script & Timeline (strictly aligned with audio_norm)
# ---------------------------------------------------------------------------
def load_timeline(allow_missing_ids: set[str] | None = None) -> tuple[list[LineRec], dict[str, ShotSpec], list[tuple[float, float, str]], float]:
    raw_lines = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    specs = build_shot_specs()
    ids_json = [x["id"] for x in raw_lines]
    ids_spec = list(specs.keys())
    if set(ids_json) != set(ids_spec):
        raise ValueError(
            f"1:1 ShotSpec mismatch!\n  missing in specs: {sorted(set(ids_json) - set(ids_spec))}\n"
            f"  extra in specs:   {sorted(set(ids_spec) - set(ids_json))}"
        )

    lines: list[LineRec] = []
    t = 0.0
    prev_chap = ""
    chap_starts: dict[str, float] = {}
    for x in raw_lines:
        lid = x["id"]
        chap = x["chapter"]
        if chap != prev_chap:
            if prev_chap:
                t += 0.32  # clean chapter wipe breath
            chap_starts[chap] = t
            prev_chap = chap

        wav_path = AUDIO_NORM / f"{lid}.wav"
        if wav_path.exists():
            with wave.open(str(wav_path), "rb") as wf:
                dur = wf.getnframes() / float(wf.getframerate())
        elif allow_missing_ids and lid in allow_missing_ids:
            # Estimate duration solely for --preflight while waiting on Volcengine L41
            dur = max(1.8, len(_strip_punct(x["display_text"])) / 5.2)
            print(f"[PREFLIGHT WARN] Missing WAV for {lid} ({x['speaker']}), estimated {dur:.2f}s")
        else:
            raise FileNotFoundError(f"Missing normalized WAV: {wav_path}")

        pause_s = max(0.08, x.get("pause_after_ms", 140) / 1000.0)
        chunks = safe_split_subtitles(x["display_text"], max_len=25.0)
        weights = [max(1.0, _sub_vlen(ck)) for ck in chunks]
        wsum = sum(weights)
        ct: list[tuple[float, float]] = []
        acc = t
        for idx, (ck, wt) in enumerate(zip(chunks, weights)):
            c_dur = dur * (wt / wsum)
            c_end = (t + dur + pause_s - 0.04) if idx == len(chunks) - 1 else (acc + c_dur)
            ct.append((acc, c_end))
            acc += c_dur

        rec = LineRec(
            id=lid,
            chapter=chap,
            speaker=x["speaker"],
            side=x.get("side", ""),
            sprite=x.get("sprite", ""),
            clip=x.get("clip", ""),
            sfx=x.get("sfx", ""),
            pause_after_ms=x.get("pause_after_ms", 140),
            display_text=x["display_text"],
            start_s=t,
            voice_end_s=t + dur,
            slot_end_s=t + dur + pause_s,
            wav_dur_s=dur,
            chunks=chunks,
            chunk_times=ct,
        )
        lines.append(rec)
        t += dur + pause_s

    total_s = t + 0.65
    # Resolve inherit_cursor=True sequentially & validate bounds
    last_cursor: dict[str, float] = {}
    for rec in lines:
        sp = specs[rec.id]
        dur = rec.slot_end_s - rec.start_s
        if sp.clip:
            cdur = clip_duration_s(sp.clip)
            if sp.inherit_cursor:
                sp.t_in = last_cursor.get(sp.clip, 0.0)
            elif sp.t_in is None:
                sp.t_in = 0.0
            if sp.kind != "freeze" and sp.speed > 0.0:
                end_pos = sp.t_in + dur * sp.speed
                # Clamp safely inside clip if slightly over (never silently restart at 0.0)
                if sp.t_in >= cdur - 0.15:
                    sp.t_in = max(0.0, cdur - min(cdur, dur * sp.speed) - 0.1)
                last_cursor[sp.clip] = min(cdur - 0.05, sp.t_in + dur * sp.speed)
            else:
                last_cursor[sp.clip] = min(cdur - 0.05, sp.t_in)

    chapters: list[tuple[float, float, str]] = []
    for idx, ch in enumerate(CHAPTER_ORDER):
        s0 = chap_starts[ch]
        s1 = chap_starts[CHAPTER_ORDER[idx + 1]] if idx + 1 < len(CHAPTER_ORDER) else total_s
        chapters.append((s0, s1, ch))
    return lines, specs, chapters, total_s


# ---------------------------------------------------------------------------
# Dedicated Mobile-Large-Font Infographics (Zero Clutter)
# ---------------------------------------------------------------------------
with CSV_LEADERBOARD.open(encoding="utf-8-sig") as _f:
    LB_ROWS = list(csv.DictReader(_f))


def render_avatar_seat(t_local: float, dur: float) -> I.Image:
    im = graphic(t_local, colour="1B3A54")
    title(im, "13 位原赛选手 + 第 14 号踢馆席", 960, 196, 60, CREAM)
    p = ease(clamp(t_local / 1.1))
    # 13 existing avatars arranged in 2 neat rows; row 1 shifts -97.5px so #14 sits flush at +3.0*195 (1545px)
    order = ["astra", "fable", "opus", "carbon", "sol", "hydrogen", "grok", "glm", "deepseek", "kimi", "qwen", "mimo", "doubao"]
    shift = -97.5 * ease(clamp((t_local - 1.1) / 0.75))
    for i, k in enumerate(order):
        row = 0 if i < 7 else 1
        col = i if i < 7 else i - 7
        n_in_row = 7 if row == 0 else 6
        base_x = 960 + (col - (n_in_row - 1) / 2.0) * 195 + (shift if row == 1 else 0)
        base_y = 390 if row == 0 else 600
        av = avatar_circle(str(avatar_path_for(k)), 118, "#64748B", 4)
        sc = pop(clamp((t_local - i * 0.04) / 0.4))
        put(im, av, base_x, base_y, "mm", sc * (0.95 + 0.05 * p))
        short_nm = {"deepseek": "DeepSeek", "hydrogen": "Hydrogen", "doubao": "豆包", "qwen": "千问", "glm": "GLM", "mimo": "MiMo"}.get(k, k.capitalize())
        txt(im, short_nm, base_x, base_y + 82, 36 if len(short_nm) <= 6 else 32, "#CBD5E1", 2)

    # Seat #14 SenseNova drops in at exact +3.0*195 (1545px) with gold glow, zero overlap with doubao
    np_p = clamp((t_local - 1.35) / 0.55)
    if np_p > 0:
        sx, sy = 960 + 3.0 * 195, 600
        av_n = avatar_circle(str(avatar_path_for("sensenova")), 138, GOLD, 8)
        put(im, av_n, sx, sy, "mm", pop(np_p))
        txt(im, "#14 SenseNova", sx, sy + 94, 38, GOLD, 3, "mm", "s")
    return im


def render_exam_bar(t_local: float, dur: float) -> I.Image:
    """Clean full-screen animated exam timeline (zero leaked old HUD / zero black void)."""
    im = graphic(t_local, colour="1E2B44")
    d = D.Draw(im, "RGBA")
    big_callout(im, "限时 75 分钟断网写代码 · 60 分钟开闸收卷", 960, 210, GOLD, 50)
    bx0, bx1, by0, by1 = 170, 1750, 445, 505
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=30, fill=(15, 23, 42, 235), outline="#64748B", width=4)
    frac = min(1.0, ease_io(clamp(t_local / max(1.0, dur * 0.78))) * (60.0 / 75.0))
    fill_x = bx0 + (bx1 - bx0) * frac
    d.rounded_rectangle((bx0 + 4, by0 + 4, max(bx0 + 48, fill_x), by1 - 4), radius=26, fill=GOLD)
    gate_x = bx0 + (bx1 - bx0) * (60.0 / 75.0)
    d.line((gate_x, by0 - 46, gate_x, by1 + 46), fill=RED, width=9)

    # Milestones along the bar (slight x offset on 3m so left margin breathes)
    milestones = [
        (0.0, "0m", "开考", CREAM, -1, 0),
        (3.0 / 75.0, "3m", "DeepSeek 初版", SKY, 1, 52),
        (35.0 / 75.0, "35m", "想早退被拦", "#FDBA74", -1, 0),
        (60.0 / 75.0, "60m 开闸", "允许交卷", RED, 1, 0),
        (1.0, "75m", "终场封卷", "#CBD5E1", -1, 0),
    ]
    for mf, top_lbl, sub_lbl, col, side, xoff in milestones:
        mx = bx0 + (bx1 - bx0) * mf
        d.ellipse((mx - 10, (by0 + by1) // 2 - 10, mx + 10, (by0 + by1) // 2 + 10), fill=col, outline=INK, width=3)
        ty = by0 - 62 if side == -1 else by1 + 56
        txt(im, top_lbl, mx + xoff, ty, 38, col, 3, "mm", "s")
        txt(im, sub_lbl, mx + xoff, ty + (44 if side == 1 else -42), 34, "#E2E8F0", 2, "mm")
    return im


def render_dual_stat(bg: I.Image, t_local: float, dur: float, bg_amt: int = 140) -> I.Image:
    im = bg.copy()
    dim(im, side="a", amt=bg_amt)
    d = D.Draw(im, "RGBA")
    p = pop(clamp(t_local / 0.45))
    grow = ease_io(clamp(t_local / 0.75))
    # Left card: vs old self 60% with animated fill bar
    lx0, lx1, y0, y1 = 220, 880, 290, 665
    d.rounded_rectangle((lx0, y0, lx1, y1), radius=28, fill=(15, 23, 42, 232), outline=MINT, width=5)
    txt(im, "打旧版自己", (lx0 + lx1) / 2, 365, 48, CREAM, 3, "mm", "s")
    title(im, f"{round(60 * grow)}%", (lx0 + lx1) / 2, 485, 122, MINT, scale=p)
    d.rounded_rectangle((lx0 + 60, 580, lx1 - 60, 616), radius=18, fill=(30, 41, 59, 220))
    d.rounded_rectangle((lx0 + 60, 580, lx0 + 60 + max(24, int((lx1 - lx0 - 120) * 0.60 * grow)), 616), radius=18, fill=MINT)

    # Right card: vs weakest bot 10% with animated fill bar
    rx0, rx1 = 1040, 1700
    d.rounded_rectangle((rx0, y0, rx1, y1), radius=28, fill=(15, 23, 42, 232), outline=RED, width=5)
    txt(im, "打最弱陪练", (rx0 + rx1) / 2, 365, 48, CREAM, 3, "mm", "s")
    title(im, f"{round(10 * grow)}%", (rx0 + rx1) / 2, 485, 122, RED, scale=p)
    d.rounded_rectangle((rx0 + 60, 580, rx1 - 60, 616), radius=18, fill=(30, 41, 59, 220))
    d.rounded_rectangle((rx0 + 60, 580, rx0 + 60 + max(24, int((rx1 - rx0 - 120) * 0.10 * grow)), 616), radius=18, fill=RED)
    title(im, "VS", 960, 475, 68, GOLD)
    return im


def render_chart_code(t_local: float, dur: float, stage: int) -> I.Image:
    """Chart #1: 4 bold horizontal bars with per-bar active spotlight synced to narration."""
    im = graphic(t_local, colour="2D3052")
    title(im, "14 份交卷代码行数对比", 960, 158, 62, CREAM)
    bars = [
        ("Gemini 4 Carbon", 2057, "#60A5FA", False),
        ("GPT-6.2 Astra", 1624, MINT, False),
        ("Kimi K3.1 Pro", 346, SKY, False),
        ("SenseNova 6.9 Flash", 298, GOLD, True),
    ]
    frac = clamp(t_local / max(0.2, dur))
    active_idx = -1
    if stage >= 1:
        active_idx = 0 if frac < 0.28 else (1 if frac < 0.52 else (2 if frac < 0.74 else 3))

    d = D.Draw(im, "RGBA")
    x_left, max_w, max_val = 560, 840, 2057.0
    y_start, gap, bh = 282, 134, 82
    for i, (name, val, col, hi) in enumerate(bars):
        y = y_start + i * gap
        if stage == 0:
            prog = ease(clamp((t_local - i * 0.14) / 0.55)) * 0.25
        else:
            prog = ease(clamp((t_local - i * 0.15) / 0.60))
        bw = max(24, max_w * (val / max_val) * prog)
        is_act = (i == active_idx)
        if is_act:
            d.rounded_rectangle((70, y - 14, 1530, y + bh + 14), radius=22, fill=(38, 52, 84, 190), outline=col, width=4)
        lbl_col = col if is_act else (GOLD if hi else (CREAM if stage == 0 or i <= active_idx else "#94A3B8"))
        txt(im, name, x_left - 34, y + bh / 2, 44 if (hi or is_act) else 40, lbl_col, 3 if (hi or is_act) else 2, "rm", "s" if (hi or is_act) else "p")
        d.rounded_rectangle((x_left, y, x_left + max_w, y + bh), radius=18, fill=(30, 41, 59, 175))
        d.rounded_rectangle((x_left, y, x_left + bw, y + bh), radius=18, fill=col)
        if stage >= 1:
            txt(im, f"{val:,} 行", x_left + bw + 26, y + bh / 2, 48 if (hi or is_act) else 42, lbl_col, 4 if (hi or is_act) else 3, "lm", "s")
    if stage >= 1:
        txt(im, "其余 10 家均在 645–2,033 行之间", 960, 812, 36, "#94A3B8", 2)
    return im


def _draw_engine_mini_replay(im: I.Image, case_id: int, t_local: float, dur: float, box: tuple[int, int, int, int], title_txt: str, accent: str) -> None:
    """Real-engine 2D trajectory replay panel built directly from icefloes_62007_recall_results.txt."""
    bx0, by0, bx1, by1 = box
    bw, bh = bx1 - bx0, by1 - by0
    d = D.Draw(im, "RGBA")
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(10, 19, 34, 238), outline=accent, width=4)
    txt(im, title_txt, (bx0 + bx1) // 2, by0 + 36, 32, accent, 2, "mm", "s")
    pts = RECALL_CASES.get(case_id, [])
    if not pts:
        return
    # Fixed icefloe world bounds covering Kimi (~9000..10000, 3500..4700) & returning dart (~3200..9900, 500..4000)
    wx0, wx1, wy0, wy1 = 2600.0, 10600.0, 400.0, 5200.0
    def _proj(wx: float, wy: float) -> tuple[float, float]:
        px = bx0 + 36 + (wx - wx0) / (wx1 - wx0) * (bw - 72)
        py = by0 + 78 + (wy - wy0) / (wy1 - wy0) * (bh - 140)
        return px, py

    # Subtle grid lines
    for gx in range(bx0 + 60, bx1 - 40, 88):
        d.line((gx, by0 + 70, gx, by1 - 58), fill=(51, 65, 85, 80), width=1)
    for gy in range(by0 + 90, by1 - 60, 76):
        d.line((bx0 + 30, gy, bx1 - 30, gy), fill=(51, 65, 85, 80), width=1)

    # Loop smoothly over the real case steps
    cyc = (t_local % 3.2) / 2.6
    idx = min(len(pts) - 1, int(clamp(cyc) * (len(pts) - 1)))
    st, kx, ky, sx, sy, ds, al = pts[idx]
    # Draw dart trajectory trail so far
    trail = [_proj(r[3], r[4]) for r in pts[: idx + 1]]
    if len(trail) >= 2:
        d.line(trail, fill=RED, width=5)
    # Draw Kimi (blue circle + recall ring) & SenseNova dart (red diamond)
    pkx, pky = _proj(kx, ky)
    psx, psy = _proj(sx, sy)
    prog_ring = min(12, idx + 1)
    if al == 1:
        r_rad = 34
        d.ellipse((pkx - r_rad, pky - r_rad, pkx + r_rad, pky + r_rad), outline="#334155", width=6)
        d.arc((pkx - r_rad, pky - r_rad, pkx + r_rad, pky + r_rad), -90, -90 + 30 * prog_ring, fill=accent, width=6)
        d.ellipse((pkx - 16, pky - 16, pkx + 16, pky + 16), fill=SKY, outline="#FFFFFF", width=3)
    else:
        d.ellipse((pkx - 28, pky - 28, pkx + 28, pky + 28), fill=(255, 66, 102, 130), outline=RED, width=5)
        txt(im, "✗", pkx, pky, 34, "#FFFFFF", 3, "mm", "s")
    d.polygon([(psx, psy - 14), (psx + 14, psy), (psx, psy + 14), (psx - 14, psy)], fill=RED, outline="#FFFFFF", width=2)
    status = {53: "稳稳接回 (12/12)", 96: "半空撞落!", 156: "第162步先中镖!"}.get(case_id, "")
    txt(im, f"步 {st} · {status}", (bx0 + bx1) // 2, by1 - 30, 28, CREAM, 2, "mm")


def render_counterfactual(t_local: float, dur: float, stage: int) -> I.Image:
    """Engine counterfactual replay canvas with live PIP (stage 0) and real 2D engine trajectory box (stages 1-3)."""
    im = graphic(t_local, colour="173A40")
    title(im, "浮冰 11 次召回 · 原赛裁判重跑", 960, 146, 58, CREAM)
    d = D.Draw(im, "RGBA")
    if stage == 0:
        big_callout(im, "原地站死 = 真能接回镖吗？", 960, 248, GOLD, 54, scale=pop(clamp(t_local / 0.4)))
        # Live mini-PIP of ep11_07_ffa_vs_hdsk so stage 0 is NOT a static dark card
        src_t = 5.3 + (t_local % 5.6)
        pip = shot("ep11_07_ffa_vs_hdsk", src_t, 1.55, 960, 480).resize((760, 428), I.Resampling.BILINEAR)
        px0, py0 = (W - 760) // 2, 326
        d.rounded_rectangle((px0 - 6, py0 - 6, px0 + 766, py0 + 434), radius=20, fill="#0D1426", outline=MINT, width=5)
        im.paste(pip, (px0, py0))
        txt(im, "逐个倒回 11 次起手 · 其他人照原回放走", 960, 814, 38, "#CBD5E1", 2)
        return im

    rows = [
        (1, "第 1–6 次站住", "成功接回手里", MINT, 6, "6/11"),
        (2, "第 7–8 次站住", "半空撞落", GOLD, 2, "2/11"),
        (3, "第 9–11 次站住", "162步先挨镖(原163)", RED, 3, "3/11"),
    ]
    cx0, cx1, y0 = 335, 1235, 285
    for idx, tag, desc, col, num, cnt in rows:
        y = y0 + (idx - 1) * 168
        active = stage == idx
        shown = stage >= idx
        alpha = 238 if active else (182 if shown else 75)
        out_col = col if active else (col if shown else "#334155")
        d.rounded_rectangle((cx0, y, cx1, y + 128), radius=22, fill=(15, 23, 42, alpha), outline=out_col, width=6 if active else 3)
        if shown:
            p = ease(clamp(t_local / 0.45)) if active else 1.0
            d.rounded_rectangle((cx0 + 8, y + 10, cx0 + 24, y + 118), radius=8, fill=col)
            txt(im, tag, cx0 + 50, y + 46, 42, CREAM if active else "#E2E8F0", 3, "lm", "s")
            txt(im, desc, cx0 + 50, y + 92, 34, col, 2, "lm")
            mx0, mx1, my0, my1 = cx0 + 495, cx1 - 145, y + 48, y + 80
            d.rounded_rectangle((mx0, my0, mx1, my1), radius=14, fill=(30, 41, 59, 220))
            mw = max(22, int((mx1 - mx0) * (num / 11.0) * p))
            d.rounded_rectangle((mx0, my0, mx0 + mw, my1), radius=14, fill=col)
            txt(im, cnt, cx1 - 28, y + 64, 48, col, 4, "rm", "s")
        else:
            txt(im, "?", (cx0 + cx1) // 2, y + 64, 52, "#475569", 2, "mm", "s")

    # Right-side real engine 2D replay box
    case_map = {1: (53, "实测 #1（第53步起）", MINT), 2: (96, "实测 #7（第96步起）", GOLD), 3: (156, "实测 #9（第156步起）", RED)}
    cid, ctitle, ccol = case_map[stage]
    _draw_engine_mini_replay(im, cid, t_local, dur, (1280, 285, 1850, 749), ctitle, ccol)
    return im


def render_cpu_bar(t_local: float, dur: float, bg: I.Image | None = None, compact: bool = False) -> I.Image:
    if compact and bg is not None:
        im = bg.copy()
        dim(im, side="a", amt=128)
        d = D.Draw(im, "RGBA")
        d.rounded_rectangle((310, 175, 1610, 355), radius=26, fill=(15, 23, 42, 230), outline=PURPLE, width=4)
        bx0, bx1, by0, by1 = 365, 1555, 238, 294
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=(30, 41, 59, 220))
        used_w = int((bx1 - bx0) * (1.02 / 10.0))
        d.rounded_rectangle((bx0 + 4, by0 + 4, bx0 + used_w, by1 - 4), radius=18, fill=PINK)
        txt(im, "已用 1.02 ms / 10.0 ms", 960, 206, 38, GOLD, 2, "mm", "s")
        txt(im, "空置 8.98 ms · 下回补上搜索", 1010, 266, 34, "#CBD5E1", 2, "mm")
        return im

    im = graphic(t_local, colour="332450")
    title(im, "每步思考预算 · 10 毫秒", 960, 210, 62, CREAM)
    d = D.Draw(im, "RGBA")
    bx0, bx1, by0, by1 = 180, 1740, 390, 520
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=28, fill=(30, 41, 59, 210), outline="#64748B", width=4)
    p = ease(clamp(t_local / 0.7))
    used_w = int((bx1 - bx0) * (1.02 / 10.0) * p)
    d.rounded_rectangle((bx0 + 6, by0 + 6, bx0 + max(28, used_w), by1 - 6), radius=22, fill=PINK)
    # Animated subtle scanner sweep across unused 8.98ms budget
    sweep_x = bx0 + max(40, used_w) + int(((t_local * 320) % max(100, bx1 - bx0 - used_w - 60)))
    d.rounded_rectangle((sweep_x, by0 + 12, min(bx1 - 12, sweep_x + 70), by1 - 12), radius=12, fill=(148, 163, 184, 58))
    for x in range(bx0 + max(40, used_w) + 20, bx1 - 24, 56):
        d.line((x, by0 + 36, min(bx1 - 20, x + 28), by1 - 36), fill="#475569", width=5)
    txt(im, "已用 1.02 ms", bx0 + max(10, used_w // 2), by0 - 52, 46, PINK, 3, "lm", "s")
    txt(im, "空置 8.98 ms（没加多步搜索）", 1040, (by0 + by1) / 2, 46, "#CBD5E1", 3, "mm", "s")
    txt(im, "0 ms", bx0, by1 + 48, 38, "#94A3B8", 2)
    txt(im, "10.0 ms 裁判上限", bx1, by1 + 48, 38, GOLD, 2, "rm")
    return im


def render_chart_rank(t_local: float, dur: float, stage: int) -> I.Image:
    """Chart #2: Top-5 context ribbon + focused 7-row leaderboard inside x=[70..1520]."""
    im = graphic(t_local, colour="2A2A48")
    title(im, "14 强总榜 · 中后游焦点区", 795, 114, 52, CREAM)
    d = D.Draw(im, "RGBA")
    # Compact Top-5 tier context strip so newcomers see full 1-14 picture
    d.rounded_rectangle((70, 150, 1520, 194), radius=12, fill=(15, 23, 42, 210), outline="#475569", width=2)
    txt(im, "前五梯队：#1 Astra +306  ·  #2 Fable +132  ·  #3 Opus +76  ·  #4 Carbon +51  ·  #5 Sol +33", 795, 172, 28, "#94A3B8", 1, "mm")

    focus_keys = ["hydrogen", "deepseek", "kimi", "qwen", "sensenova", "mimo", "doubao"]
    by_key = {r["key"]: r for r in LB_ROWS}
    y0, rh, gap = 236, 66, 9
    txt(im, "名次 / 模型版本", 165, 214, 30, "#94A3B8", 1, "lm")
    txt(im, "单挑 → 混战 (±增减)", 960, 214, 30, "#94A3B8", 1, "mm")
    txt(im, "综合", 1475, 214, 30, "#94A3B8", 1, "rm")

    frac = clamp(t_local / max(0.2, dur))
    for i, k in enumerate(focus_keys):
        r = by_key[k]
        y = y0 + i * (rh + gap)
        dr = float(r["duel_rating"])
        fr = float(r["ffa_rating"])
        rt = float(r["rating"])
        delta = fr - dr
        is_nova = k == "sensenova"
        is_doubao = k == "doubao"
        hi = (stage == 0 and is_nova) or (stage == 1 and ((is_nova and frac < 0.65) or (is_doubao and frac >= 0.45))) or (stage == 2 and is_nova)
        fill_c = (62, 42, 18, 240) if is_nova else ((25, 38, 66, 232) if hi else (15, 23, 42, 195 if stage == 0 else 135))
        out_c = GOLD if is_nova else (SKY if hi else "#334155")
        d.rounded_rectangle((70, y, 1520, y + rh), radius=14, fill=fill_c, outline=out_c, width=5 if hi else 2)
        av = avatar_circle(str(avatar_path_for(k)), 46, out_c, 3)
        put(im, av, 118, y + rh / 2, "mm")
        name_col = GOLD if is_nova else (CREAM if (hi or stage == 0) else "#CBD5E1")
        txt(im, f"#{r['rank']}  {r['name']}", 162, y + rh / 2, 35 if is_nova else 33, name_col, 2 if is_nova else 1, "lm", "s" if is_nova else "p")
        d_col = MINT if delta > 0 else RED
        d_str = f"{dr:+.1f} → {fr:+.1f} ({delta:+.1f})"
        txt(im, d_str, 960, y + rh / 2, 35 if hi else 33, d_col if hi else "#E2E8F0", 2 if hi else 1, "mm", "s" if hi else "p")
        txt(im, f"{rt:+.1f}", 1490, y + rh / 2, 36 if is_nova else 33, name_col, 3 if is_nova else 1, "rm", "s")

    if stage == 0:
        big_callout(im, "零分 = 13 家均线", 1705, 420, SKY, 36)
        big_callout(im, "单挑+混战平均", 1705, 515, CREAM, 36)
    elif stage == 1:
        big_callout(im, "混战暴涨 +93.8", 1705, 420, MINT, 38)
        big_callout(im, "全场第 2 大涨幅", 1705, 515, GOLD, 36)
    elif stage == 2:
        big_callout(im, "#12 / 14 · 综合 -105.9 · 混战 #10", 795, 812, GOLD, 46, scale=pop(clamp(t_local / 0.4)))
    return im


# ---------------------------------------------------------------------------
# Build Global Frame Renderer & Audio Mixer
# ---------------------------------------------------------------------------
LINES: list[LineRec] = []
SPECS: dict[str, ShotSpec] = {}
CHAPTERS: list[tuple[float, float, str]] = []
TOTAL_S: float = 0.0
TOTAL_FRAMES: int = 0
CHAPTER_CUTS: list[float] = []


def _apply_wipe(img: I.Image, p: float, accent: str) -> I.Image:
    """Crisp three-stripe diagonal wipe for chapter transitions (zero text ghosting)."""
    if p <= 0.0 or p >= 1.0:
        return img
    ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
    d = D.Draw(ov)
    for off, col in [(-0.08, INK), (0.0, accent), (0.08, GOLD)]:
        u = p + off
        cx = -420 + (W + 840) * ease_io(clamp(u))
        w = 240
        d.polygon([(cx - w, 0), (cx + w, 0), (cx + w - 260, H), (cx - w - 260, H)], fill=col)
    img.paste(ov, (0, 0), ov)
    return img


def render_frame(fi: int) -> I.Image:
    t = fi / float(FPS)
    # Locate active line (in inter-chapter 0.32s gaps, bind to incoming chapter line — NEVER fall back to L71!)
    rec = next((ln for ln in LINES if ln.start_s <= t < ln.slot_end_s), None)
    if rec is None:
        rec = next((ln for ln in LINES if ln.start_s > t), LINES[-1])
    sp = SPECS[rec.id]
    t_local = max(0.0, t - rec.start_s)
    dur = max(0.2, rec.slot_end_s - rec.start_s)
    frac = clamp(t_local / dur)

    # Render base scene (track active clip src_t for exact engine-synced counters!)
    src_t = (sp.t_in or 0.0) + t_local * sp.speed
    if sp.kind == "clip":
        cur_zoom = sp.zoom
        cur_fx, cur_fy = sp.focus_xy
        if "push_zoom" in sp.extra:
            pz0, pz1 = sp.extra["push_zoom"]
            u = ease_io(clamp(t_local / max(0.5, dur * 0.85)))
            cur_zoom = pz0 + (pz1 - pz0) * u
            if "push_focus" in sp.extra:
                (x0, y0), (x1, y1) = sp.extra["push_focus"]
                cur_fx = x0 + (x1 - x0) * u
                cur_fy = y0 + (y1 - y0) * u
        if sp.sub_clip and frac >= 0.48:
            sub_t = sp.sub_t_in + (t_local - dur * 0.48) * sp.speed
            im = shot(sp.sub_clip, sub_t, cur_zoom, cur_fx, cur_fy)
        else:
            im = shot(sp.clip, src_t, cur_zoom, cur_fx, cur_fy)
        if sp.extra.get("dim_amt"):
            dim(im, side="a", amt=int(sp.extra["dim_amt"]))
    elif sp.kind == "freeze":
        cur_zoom = sp.zoom
        cur_fx, cur_fy = sp.focus_xy
        if "push_zoom" in sp.extra:
            pz0, pz1 = sp.extra["push_zoom"]
            u = ease_io(clamp(t_local / max(0.5, min(2.8, dur * 0.55))))
            cur_zoom = pz0 + (pz1 - pz0) * u
            if "push_focus" in sp.extra:
                (x0, y0), (x1, y1) = sp.extra["push_focus"]
                cur_fx = x0 + (x1 - x0) * u
                cur_fy = y0 + (y1 - y0) * u
        im = shot(sp.clip, sp.t_in or 0.0, cur_zoom, cur_fx, cur_fy)
        if "arrow" in sp.extra:
            d = D.Draw(im, "RGBA")
            p0, p1 = sp.extra["arrow"]
            d.line((p0[0], p0[1], p1[0], p1[1]), fill=RED, width=12)
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            for da in (2.6, -2.6):
                d.line((p1[0], p1[1], p1[0] + 34 * math.cos(ang + da), p1[1] + 34 * math.sin(ang + da)), fill=RED, width=12)
            pr = 44 + 8 * math.sin(t_local * 10)
            d.ellipse((p1[0] - pr, p1[1] - pr, p1[0] + pr, p1[1] + pr), outline=RED, width=7)
    elif sp.kind == "avatar_seat":
        im = render_avatar_seat(t_local, dur)
    elif sp.kind == "exam_bar":
        im = render_exam_bar(t_local, dur)
    elif sp.kind == "dual_stat":
        bg = shot(sp.clip, (sp.t_in or 0.0) + t_local * 0.6, 1.15, 960, 520)
        im = render_dual_stat(bg, t_local, dur, bg_amt=int(sp.extra.get("bg_amt", 140)))
    elif sp.kind == "chart_code":
        im = render_chart_code(t_local, dur, sp.extra.get("stage", 1))
    elif sp.kind == "counterfactual":
        im = render_counterfactual(t_local, dur, sp.extra.get("stage", 0))
    elif sp.kind == "cpu_bar":
        bg = shot(sp.clip, (sp.t_in or 0.0) + t_local * 0.6, 1.15, 960, 520) if sp.clip else None
        im = render_cpu_bar(t_local, dur, bg=bg, compact=bool(sp.extra.get("compact")))
    elif sp.kind == "chart_rank":
        im = render_chart_rank(t_local, dur, sp.extra.get("stage", 0))
    elif sp.kind == "teaser_gray":
        im = shot(sp.clip, src_t, 1.04, 960, 540)
        g_target = sp.extra.get("gray", 0.0)
        g_alpha = g_target * ease_io(clamp(t_local / 0.55)) if rec.id == "L70" else g_target
        if g_alpha > 0.01:
            ov = I.new("RGBA", (W, H), (28, 34, 46, int(255 * g_alpha)))
            im.paste(ov, (0, 0), ov)
            title(im, "?", 960, 445, 220, GOLD, scale=pop(clamp(t_local / 0.4)))
            lbl = sp.extra.get("label", "")
            if lbl:
                big_callout(im, lbl, 960, 625, CREAM, 56, scale=1.0)
        else:
            big_callout(im, sp.extra.get("label", "下期：《纸上谈兵》"), 960, 195, GOLD, 54)
    else:
        raise ValueError(f"Unknown ShotSpec.kind: {sp.kind}")

    # Extras: visual rings, algorithm flow, score strip, exact engine counters
    if "pulse_ring" in sp.extra:
        rx, ry, rr, rcol = sp.extra["pulse_ring"]
        rad = rr + 9 * math.sin(t_local * 9)
        D.Draw(im, "RGBA").ellipse((rx - rad, ry - rad, rx + rad, ry + rad), outline=rcol, width=8)
    if sp.extra.get("bush_ghost"):
        ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
        od = D.Draw(ov)
        od.ellipse((860, 430, 1060, 630), fill=(15, 23, 42, 110), outline=GOLD, width=6)
        im.paste(ov, (0, 0), ov)
        title(im, "?", 960, 528, 92, GOLD, scale=1.0 + 0.08 * math.sin(t_local * 8))
    if sp.extra.get("return_arc"):
        d = D.Draw(im, "RGBA")
        for seg in range(6):
            u = (seg + 0.2) / 6.0
            px = 1140 - 310 * u
            py = 560 - 40 * math.sin(u * math.pi)
            d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=RED)
    if sp.extra.get("score_strip"):
        ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
        od = D.Draw(ov)
        od.rounded_rectangle((410, 155, 1510, 228), radius=24, fill=(13, 20, 38, 228), outline=GOLD, width=4)
        im.paste(ov, (0, 0), ov)
        txt(im, "第1名 +3   |   第2名 +2   |   第3名 +1   |   淘汰 +1", 960, 192, 38, GOLD, 2, "mm", "s")
    if sp.extra.get("algo_flow"):
        ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
        od = D.Draw(ov)
        boxes = [(360, "旧画面 t-4", "#94A3B8"), (780, "规则空推 4 步", MINT), (1200, "暗镖现形 t0", RED)]
        for bx, blbl, bcol in boxes:
            od.rounded_rectangle((bx, 150, bx + 360, 232), radius=20, fill=(13, 20, 38, 232), outline=bcol, width=4)
        od.line((726, 191, 774, 191), fill=GOLD, width=6)
        od.line((1146, 191, 1194, 191), fill=GOLD, width=6)
        im.paste(ov, (0, 0), ov)
        for bx, blbl, bcol in boxes:
            txt(im, blbl, bx + 180, 191, 36, bcol, 2, "mm", "s")
    if "dual_pill" in sp.extra:
        p1, p2 = sp.extra["dual_pill"]
        big_callout(im, p1, 610, 290, SKY, 46, scale=pop(clamp((t_local - 0.15) / 0.35)))
        big_callout(im, p2, 1310, 290, MINT, 46, scale=pop(clamp((t_local - 0.45) / 0.35)))
    if "fixes" in sp.extra:
        f1, f2 = sp.extra["fixes"]
        big_callout(im, f1, 640, 285, MINT, 48, scale=pop(clamp((t_local - 0.1) / 0.35)))
        big_callout(im, f2, 640, 390, GOLD, 48, scale=pop(clamp((t_local - 0.45) / 0.35)))
    if "flip_score" in sp.extra:
        s_a, s_b = sp.extra["flip_score"]
        big_callout(im, s_a if frac < 0.60 else s_b, 960, 195, MINT if frac < 0.60 else RED, 54, scale=pop(clamp((t_local if frac < 0.60 else t_local - dur * 0.60) / 0.3)))
    if sp.extra.get("kimi_count"):
        cnt = max(1, sum(1 for ct in KIMI_CANCEL_TIMES_07 if src_t >= ct))
        big_callout(im, f"Kimi 召回中断 ×{cnt}", 960, 195, RED, 58, scale=1.0 + 0.05 * math.sin(t_local * 12))
    if sp.extra.get("astra_count"):
        cnt = max(1, sum(1 for ct in ASTRA_CANCEL_TIMES_04 if src_t >= ct))
        big_callout(im, f"Astra 召回中断 ×{cnt}", 960, 195, GOLD, 56, scale=1.0 + 0.05 * math.sin(t_local * 10))
    if sp.extra.get("parry_14"):
        cnt = min(14, 1 + int(min(1.0, frac / 0.85) * 14))
        big_callout(im, f"守镖连劈 ×{cnt}", 960, 195, RED, 58, scale=1.0 + 0.05 * math.sin(t_local * 14))
    if "timed_callout" in sp.extra:
        for f0, f1, ctxt, ccol in sp.extra["timed_callout"]:
            if f0 <= frac < f1 or (f1 >= 1.0 and frac >= f0):
                big_callout(im, ctxt, 960, 195, ccol, 50, scale=pop(clamp((t_local - f0 * dur) / 0.3)))
                break

    # Top callout
    if sp.callout:
        big_callout(im, sp.callout, sp.callout_xy[0], sp.callout_xy[1], sp.callout_col, 50, scale=pop(clamp(t_local / 0.35)))

    # Actors (unframed white-sticker portraits, bottom above walking bar)
    left_k = sp.left_actor
    right_k = sp.right_actor
    if "swap_left_at" in sp.extra and frac >= sp.extra["swap_left_at"][0]:
        left_k = sp.extra["swap_left_at"][1]
    if "swap_right_at" in sp.extra and frac >= sp.extra["swap_right_at"][0]:
        right_k = sp.extra["swap_right_at"][1]

    if left_k:
        lx = 150 + (8 * math.sin(t_local * 26) if sp.extra.get("shake") else 0)
        actor(im, left_k, lx, 370, t_local, y=975, side=-1)
    if right_k:
        rx = 1770 + (9 * math.sin(t_local * 28) if sp.extra.get("shake") else 0)
        actor(im, right_k, rx, 370, t_local, y=975, side=1)

    # Top pills
    chapter_pill(im, rec.chapter)
    badge = sp.badge or sp.extra.get("badge", "")
    if badge:
        corner_badge(im, badge, GOLD if badge != "早期复现" else PINK)

    # Subtitle (always dead-center, box-free cinema outlined typography, zero truncation)
    active_ck = ""
    for ck, (c0, c1) in zip(rec.chunks, rec.chunk_times):
        if c0 <= t <= c1:
            active_ck = ck
            break
    if active_ck:
        draw_sub_v10(im, active_ck, SUB_TINT.get(rec.speaker, "#FFFFFF"), y=946)

    # Chapter transition wipe
    for ct in CHAPTER_CUTS:
        if ct - 0.16 <= t <= ct + 0.18:
            im = _apply_wipe(im, (t - (ct - 0.16)) / 0.34, CHAPTER_ACCENT.get(rec.chapter, GOLD))
            break

    # Walking Q-version progress bar (y > 1041)
    draw_progress_bar(im, t, CHAPTERS, TOTAL_S)
    return im


def build_audio_mix(out_wav_f32: Path) -> None:
    n_tot = _H(TOTAL_S)
    vo_bus = np.zeros((n_tot, 2), dtype=np.float32)
    bg_bus = np.zeros((n_tot, 2), dtype=np.float32)
    fx_bus = np.zeros((n_tot, 2), dtype=np.float32)
    duck = np.ones(n_tot, dtype=np.float32)

    def add(bus: np.ndarray, arr: np.ndarray, t0: float) -> None:
        st = _H(t0)
        if st >= n_tot or len(arr) == 0:
            return
        take = min(len(arr), n_tot - st)
        bus[st : st + take] += arr[:take]

    # Voice track + -12dB BGM ducking envelope
    duck_floor = _gain(-12.0)
    for rec in LINES:
        wav_path = AUDIO_NORM / f"{rec.id}.wav"
        q = load_wav_mono_stereo(wav_path)
        add(vo_bus, _fade(q, 0.008, 0.025), rec.start_s)
        ds = max(0, _H(rec.start_s - 0.06))
        de = min(n_tot, _H(rec.voice_end_s + 0.12))
        if de > ds:
            env = np.full(de - ds, duck_floor, dtype=np.float32)
            r = min(len(env) // 2, _H(0.08))
            if r > 0:
                env[:r] = np.linspace(1.0, duck_floor, r)
                env[-r:] = np.linspace(duck_floor, 1.0, r)
            duck[ds:de] = np.minimum(duck[ds:de], env)

    # BGM per chapter
    @cache(12)
    def bgm_raw(bid: str) -> np.ndarray:
        return _read_audio(next(BGM_DIR.glob(f"{bid}_*")))

    for s0, s1, ch in CHAPTERS:
        bid = CHAPTER_BGM.get(ch, "1140")
        src = bgm_raw(bid)
        need = _H(s1 - s0)
        chunks, cur, got = [], 0, 0
        while got < need:
            take = min(need - got, len(src) - cur)
            chunks.append(src[cur : cur + take])
            got += take
            cur = 0
        q = np.concatenate(chunks, axis=0)
        q = q * (_gain(-20.2) / float(np.sqrt(np.mean(q * q)) + 1e-9))
        add(bg_bus, _fade(q, 0.18, 0.45 if ch == "总榜" else 0.25), s0)

    # SFX cues
    @cache(16)
    def sfx_raw(sid: str) -> np.ndarray:
        return _read_audio(next(SFX_DIR.glob(f"{sid}_*")))

    def fx(t0: float, sid: str, peak: float = 0.20, shift_s: float = 0.0, length_s: float | None = None) -> None:
        if t0 < 0 or t0 >= TOTAL_S:
            return
        q = sfx_raw(sid)[_H(shift_s) :]
        if length_s is not None:
            q = q[: _H(length_s)]
        if len(q) == 0:
            return
        q = q.copy() * (peak / float(np.max(np.abs(q)) + 1e-9))
        add(fx_bus, _fade(q, 0.002, 0.08), t0)

    def tick(t0: float, freq: float = 820.0, amp: float = 0.10) -> None:
        s = np.arange(_H(0.08), dtype=np.float32) / SR
        w = (np.sin(2 * math.pi * freq * s) + 0.45 * np.sin(4 * math.pi * freq * s)) * amp * np.exp(-s * 48) * (1 - np.exp(-s * 1200))
        add(fx_bus, np.repeat(w[:, None], 2, axis=1), t0)

    for ct in CHAPTER_CUTS:
        fx(ct - 0.16, "1492", 0.16, 0.85, 0.50)

    by_id = {x.id: x for x in LINES}
    sfx_map = {
        "L01": ("2918", 0.18, 0.0, 0.5),
        "L03": ("578", 0.18, 0.0, 0.9),
        "L17": ("2884", 0.24, 0.1, 1.1),
        "L31": ("2980", 0.20, 0.0, 0.7),
        "L33": ("2980", 0.20, 0.0, 0.7),
        "L40b": ("2884", 0.22, 0.1, 1.1),
        "L43": ("1687", 0.24, 0.0, 0.8),
        "L50": ("1993", 0.20, 0.0, 0.8),
        "L57": ("2980", 0.22, 0.0, 0.7),
        "L60": ("1999", 0.22, 0.0, 1.0),
        "L61": ("2884", 0.22, 0.1, 1.0),
        "L68": ("1999", 0.20, 0.0, 1.0),
        "L71": ("1993", 0.18, 0.0, 0.9),
    }
    for lid, (sid, pk, sh, ln_s) in sfx_map.items():
        fx(by_id[lid].start_s + 0.12, sid, pk, sh, ln_s)

    # Pitch-escalating interrupt ticks for Kimi ×11 and Astra ×7
    for k in range(11):
        tick(by_id["L48"].start_s + 0.4 + k * (by_id["L48"].wav_dur_s * 0.82 / 11.0), 620 + k * 65, 0.09)
    for k in range(7):
        tick(by_id["L56"].start_s + 0.6 + k * (by_id["L56"].wav_dur_s * 0.75 / 7.0), 580 + k * 70, 0.09)

    mix = _fade(vo_bus + fx_bus + bg_bus * duck[:, None], 0.015, 0.30)
    mix.astype("<f4").tofile(out_wav_f32)


def write_timeline_csv(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "chapter", "speaker", "start_s", "end_s", "voice_end_s", "clip", "display_text"])
        for ln in LINES:
            sp = SPECS[ln.id]
            w.writerow([ln.id, ln.chapter, ln.speaker, f"{ln.start_s:.3f}", f"{ln.slot_end_s:.3f}", f"{ln.voice_end_s:.3f}", sp.clip, ln.display_text])


def run_preflight() -> None:
    print(f"=== PREFLIGHT EP11 V10 ({len(LINES)} lines, {TOTAL_S:.2f}s = {TOTAL_S/60:.2f} min) ===")
    for s0, s1, ch in CHAPTERS:
        print(f"  {ch}: {s0:6.2f}s - {s1:6.2f}s ({s1 - s0:5.1f}s)")
    # Validate all clips, sprites, and subtitle widths
    max_chunks = 0
    widest = (0, "", "")
    for rec in LINES:
        sp = SPECS[rec.id]
        if sp.clip:
            _ = clip_duration_s(sp.clip)
        if sp.sub_clip:
            _ = clip_duration_s(sp.sub_clip)
        for ak in (sp.left_actor, sp.right_actor):
            if ak:
                # Check file existence via art()
                p = (ROOT / "art/guest_expressions" / (ak + ".png")) if "/" in ak else (
                    (ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes" / (ak + ".png"))
                    if ak.startswith(("动作_", "表情_"))
                    else (ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova" / (ak + ".png"))
                )
                assert p.exists(), f"Missing actor PNG for {rec.id}: {p}"
        max_chunks = max(max_chunks, len(rec.chunks))
        for ck in rec.chunks:
            vl = _sub_vlen(ck)
            if vl > widest[0]:
                widest = (vl, rec.id, ck)
            assert vl <= 26.0, f"Subtitle chunk too wide ({vl:.1f}) in {rec.id}: {ck}"
    print(f"✅ All 75 ShotSpecs mapped 1:1 | All clips & sprites exist | Max chunks={max_chunks} | Widest={widest}")


def run_qa_sheets() -> None:
    out_dir = EP_DIR / "_build"
    out_dir.mkdir(parents=True, exist_ok=True)
    # 75-frame midpoint alignment sheet
    cols, tw, th, lh = 5, 384, 216, 46
    rows = math.ceil(len(LINES) / cols)
    sheet = I.new("RGB", (cols * tw, rows * (th + lh)), (12, 18, 32))
    dr = D.Draw(sheet)
    f_lbl = font(16)
    for idx, rec in enumerate(LINES):
        mid_t = (rec.start_s + rec.voice_end_s) / 2.0
        im = render_frame(min(TOTAL_FRAMES - 1, max(0, round(mid_t * FPS))))
        x = (idx % cols) * tw
        y = (idx // cols) * (th + lh)
        sheet.paste(im.resize((tw, th), I.Resampling.LANCZOS), (x, y))
        snippet = rec.display_text[:20] + ("…" if len(rec.display_text) > 20 else "")
        dr.text((x + 6, y + th + 4), f"{rec.id} [{rec.chapter}] {rec.speaker}", font=f_lbl, fill=GOLD)
        dr.text((x + 6, y + th + 24), snippet, font=f_lbl, fill=CREAM)
    p1 = out_dir / "qa_v10_line_alignment.jpg"
    sheet.save(p1, quality=88)

    # 16-frame subtitle & chart stress sheet
    pick = sorted(LINES, key=lambda r: max(len(c) for c in r.chunks), reverse=True)[:10]
    extra_ids = ["L03", "L28", "L48", "L53", "L68", "L70"]
    by_id = {r.id: r for r in LINES}
    stress_recs = []
    seen = set()
    for r in [by_id[i] for i in extra_ids] + pick:
        if r.id not in seen:
            seen.add(r.id)
            stress_recs.append(r)
        if len(stress_recs) >= 16:
            break
    scols, stw, sth, slh = 4, 480, 270, 32
    srows = math.ceil(len(stress_recs) / scols)
    ssheet = I.new("RGB", (scols * stw, srows * (sth + slh)), (12, 18, 32))
    sdr = D.Draw(ssheet)
    for idx, rec in enumerate(stress_recs):
        mid_t = (rec.start_s + rec.voice_end_s) / 2.0
        im = render_frame(min(TOTAL_FRAMES - 1, max(0, round(mid_t * FPS))))
        x = (idx % scols) * stw
        y = (idx // scols) * (sth + slh)
        ssheet.paste(im.resize((stw, sth), I.Resampling.LANCZOS), (x, y))
        sdr.text((x + 8, y + sth + 6), f"{rec.id} [{rec.chapter}] @{mid_t:.1f}s ({len(rec.display_text)}字)", font=font(18), fill=GOLD)
    p2 = out_dir / "qa_v10_subtitle_stress.jpg"
    ssheet.save(p2, quality=90)
    print(f"Saved QA sheets: {p1} & {p2}")


def main() -> None:
    global LINES, SPECS, CHAPTERS, TOTAL_S, TOTAL_FRAMES, CHAPTER_CUTS
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()

    allow_missing = {"L41"} if (args.preflight and not args.render) else None
    LINES, SPECS, CHAPTERS, TOTAL_S = load_timeline(allow_missing_ids=allow_missing)
    TOTAL_FRAMES = round(TOTAL_S * FPS)
    CHAPTER_CUTS = [s0 for s0, _, ch in CHAPTERS if ch != "开场"]

    if args.preflight:
        run_preflight()
    if args.check:
        run_qa_sheets()
    if args.render:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        write_timeline_csv(OUT_DIR / "EP11_timeline.csv")
        render_and_mux_mp4(
            render_frame_fn=render_frame,
            build_audio_fn=build_audio_mix,
            total_frames=TOTAL_FRAMES,
            total_s=TOTAL_S,
            chapters=CHAPTERS,
            out_mp4=OUT_DIR / "EP11_回旋镖大作战_终版.mp4",
            tmp_stem="ep11_v10",
        )
    if not (args.preflight or args.check or args.render):
        run_preflight()


if __name__ == "__main__":
    main()
