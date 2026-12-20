#!/usr/bin/env python3
"""AI 踢馆系列通用视觉动效与音视频主合成工具包（蒸馏自 EP11 V4/V5 风格）。

设计风格规范：
- 字体层级：得意黑（SmileySans-Oblique.otf）主标题/大数字 + PingFang 正文/单行字幕；
- 动态底图：深色斜向细网格 + 呼吸同心圆（随章节换主题色，告别静态死黑 PPT）；
- 角标系统：斜切平行四边形 paper() 章节/选手签，右上简洁来源签（另选加演 / 原片引用）；
- 无框立绘：art() 白色贴纸外发光描边 + 柔影，actor() 弹簧入场 + 轻盈呼吸浮停；
- 章节转场：三色斜切高速扫屏 ease_wipe() + 底部 4 帧 Q 版行走进度条；
- 安全字幕：单行自动按中文标点切分，y=910、下沿 <= 956px，严禁角色名前缀与触碰底部小人；
- 混音编码：48kHz 双声道 numpy 混音 + 人声 -12 dB 闪避 + 双遍 -14 LUFS loudnorm + H.264 tv/bt709 30/1 CFR。
"""
from __future__ import annotations

import functools as ft
import glob
import json
import math
import subprocess as sp
import wave
from pathlib import Path
from typing import Callable

import av
import numpy as np
from PIL import Image as I, ImageDraw as D, ImageFilter as Fl, ImageFont as F

ROOT = Path(__file__).resolve().parent.parent.parent
PINGFANG_PATH = sorted(
    glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang*.ttc")
)[0]
SMILEY_PATH = str(ROOT / "video_ep09/assets/fonts/SmileySans-Oblique.otf")
NOVA_DIR = ROOT / "art/sensenova-chan/06_视频立绘与表情"
GUEST_DIR = ROOT / "art/guest_expressions"
WALK_DIR = ROOT / "art/sensenova-chan/01_三视图/A04_Q版走路序列帧"

FPS = 30
SR = 48000
W, H = 1920, 1080

CREAM = "#FFFDFC"
GOLD = "#FFDF51"
PINK = "#FF7592"
SKY = "#75E2FF"
INK = "#141934"
RED = "#FF4266"
MINT = "#7BFFCC"
PURPLE = "#C8C4FF"
MUTED = "#94A3B8"

SPK_COLOR = {
    "旁白": CREAM,
    "SenseNova": "#FF95AE",
    "Kimi": SKY,
    "DeepSeek": SKY,
    "豆包": GOLD,
    "Astra": MINT,
    "Opus": PURPLE,
    "Grok": "#FCA5A5",
    "Hydrogen": "#FDE68A",
    "Fable": "#C4B5FD",
    "Sol": "#FDBA74",
    "混元": "#99F6E4",
}

cache = ft.lru_cache


# ---------------------------------------------------------------------------
# Easing Helpers
# ---------------------------------------------------------------------------
def clamp(v: float) -> float:
    return 1.0 if v > 1.0 else (0.0 if v < 0.0 else v)


def ease(v: float) -> float:
    u = 1.0 - clamp(v)
    return 1.0 - u * u * u


def ease_io(v: float) -> float:
    u = clamp(v)
    return u * u * (3.0 - 2.0 * u)


def pop(v: float) -> float:
    u = clamp(v) - 1.0
    return 1.0 + 2.7 * u * u * u + 1.7 * u * u


# ---------------------------------------------------------------------------
# Typography, Badges & Subtitles
# ---------------------------------------------------------------------------
@cache(160)
def font(size: int, style: str = "p") -> F.FreeTypeFont:
    if style == "s":
        return F.truetype(SMILEY_PATH, size, index=0)
    return F.truetype(PINGFANG_PATH, size, index=11)


@cache(640)
def label_img(
    s: str,
    h: int,
    c: str = CREAM,
    st: int = 0,
    style: str = "p",
    outline: str = INK,
    down: int = 0,
) -> I.Image:
    f = font(h, style)
    x0, y0, x1, y1 = f.getbbox(s)
    b = st + 4
    o = I.new("RGBA", (max(2, x1 - x0 + 2 * b), max(2, y1 - y0 + 2 * b + down)), (0, 0, 0, 0))
    d = D.Draw(o)
    if down:
        d.text((b - x0, b - y0 + down), s, font=f, fill=outline, stroke_width=st, stroke_fill=outline)
    d.text((b - x0, b - y0), s, font=f, fill=c, stroke_width=st, stroke_fill=outline)
    return o


def put(
    img: I.Image,
    o: I.Image,
    x: float,
    y: float,
    a: str = "mm",
    scale: float = 1.0,
    opacity: float = 1.0,
) -> None:
    if scale <= 0.01 or opacity <= 0.01:
        return
    if abs(scale - 1.0) > 1e-3:
        o = o.resize((max(1, round(o.width * scale)), max(1, round(o.height * scale))), I.Resampling.BICUBIC)
    if opacity < 0.995:
        o = o.copy()
        o.putalpha(o.getchannel("A").point(lambda u: int(u * opacity)))
    px = round(x - o.width * {"l": 0.0, "m": 0.5, "r": 1.0}[a[0]])
    py = round(y - o.height * {"t": 0.0, "m": 0.5, "b": 1.0}[a[1]])
    img.paste(o, (px, py), o)


def txt(
    img: I.Image,
    s: str,
    x: float,
    y: float,
    h: int,
    c: str = CREAM,
    st: int = 0,
    a: str = "mm",
    style: str = "p",
    scale: float = 1.0,
    down: int = 0,
    opacity: float = 1.0,
) -> None:
    if not s:
        return
    put(img, label_img(s, h, c, st, style, INK, down), x, y, a, scale, opacity)


def title(
    img: I.Image,
    s: str,
    x: float,
    y: float,
    h: int,
    c: str = CREAM,
    scale: float = 1.0,
    a: str = "mm",
    opacity: float = 1.0,
) -> None:
    txt(img, s, x, y, h, c, max(4, int(h / 23)), a, "s", scale, max(3, h // 28), opacity)


def paper(img: I.Image, s: str, x: float, y: float, col: str = GOLD, sz: int = 34) -> None:
    w = font(sz).getlength(s) + 46
    d = D.Draw(img)
    d.polygon([(x + 10, y), (x + w + 10, y), (x + w, y + sz + 22), (x, y + sz + 22)], fill=col)
    txt(img, s, x + w / 2 + 5, y + sz / 2 + 11, sz, INK, 1)


def teamleft(img: I.Image, tag: str, col: str = GOLD) -> None:
    paper(img, tag, 64, 48, col, 32)


def source(img: I.Image, s: str = "另选对局演示") -> None:
    txt(img, s, 1858, 68, 29, CREAM, 4, "rm")


def split_subtitle(text: str, max_len: int = 24) -> list[str]:
    """Split long spoken sentences into clean single-line subtitle chunks.

    Uses visual width (ASCII=0.55, CJK=1.0) and guards against breaking:
    - inside ASCII words, numbers, spaces between ASCII tokens (e.g. SenseNova 6.9 Flash)
    - between Chinese numerals and immediate units/counters (e.g. 零点二/秒, 十二/步, 分钟, 毫秒)
    - inside short paired 《...》, 「...」, or “...” spans
    - leaving opening quotes/brackets dangling at line end or closing marks at line start
    """
    s = text.strip()

    def _vlen(text_s: str) -> float:
        return sum(0.55 if c.isascii() else 1.0 for c in text_s)

    if _vlen(s) <= max_len:
        return [s]

    def _bad_boundary(text_s: str, idx: int) -> bool:
        if idx <= 2 or idx >= len(text_s) - 2:
            return True
        left_ch, right_ch = text_s[idx - 1], text_s[idx]
        ascii_token = lambda c: c.isascii() and (c.isalnum() or c in ".-_+")
        if ascii_token(left_ch) and ascii_token(right_ch):
            return True
        if left_ch == " " and idx >= 2 and ascii_token(text_s[idx - 2]) and ascii_token(right_ch):
            return True
        if right_ch == " " and idx + 1 < len(text_s) and ascii_token(left_ch) and ascii_token(text_s[idx + 1]):
            return True
        if left_ch in "《「（“‘(" or right_ch in "》」）」”’，。？！；、：)":
            return True
        for op, cl in (("《", "》"), ("「", "」"), ("“", "”")):
            lo = text_s.rfind(op, 0, idx)
            hi = text_s.find(cl, idx)
            if lo != -1 and hi != -1 and (hi - lo) <= 18:
                if text_s.find(cl, lo, idx) == -1:
                    return True
        num_chars = "零一二两三四五六七八九十百千万亿点0123456789"
        unit_chars = "秒分步局名行次个位家折米成毫秒"
        if left_ch in num_chars and (right_ch in num_chars or right_ch in unit_chars):
            return True
        if (left_ch + right_ch) in ("分钟", "毫秒", "代码", "个猫", "了个", "咪了", "硅鸦"):
            return True
        if left_ch == "、" and idx >= 2 and text_s[idx - 2] in num_chars and right_ch in num_chars:
            return True
        return False

    puncs = "，。？！；：—"
    mid = len(s) // 2
    best = -1
    for i, ch in enumerate(s):
        if ch in puncs and 4 <= i <= len(s) - 4:
            if not _bad_boundary(s, i + 1):
                if best == -1 or abs(i - mid) < abs(best - mid):
                    best = i
    if best == -1:
        for i, ch in enumerate(s):
            if ch == "、" and 4 <= i <= len(s) - 4 and not _bad_boundary(s, i + 1):
                if best == -1 or abs(i - mid) < abs(best - mid):
                    best = i
    if best != -1:
        a = s[: best + 1].rstrip("，、；—：")
        b = s[best + 1 :].lstrip("— ")
        if a and b:
            return split_subtitle(a, max_len) + split_subtitle(b, max_len)

    cut = mid
    for delta in range(len(s)):
        found = False
        for cand in (mid - delta, mid + delta):
            if 3 <= cand <= len(s) - 3 and not _bad_boundary(s, cand):
                cut = cand
                found = True
                break
        if found:
            break
    a = s[:cut].strip()
    b = s[cut:].strip()
    if a and b and len(a) < len(s) and len(b) < len(s):
        return split_subtitle(a, max_len) + split_subtitle(b, max_len)
    return [s[:mid], s[mid:]]


def sub(img: I.Image, s: str, c: str = CREAM, y: int = 910, cx: float = 960.0) -> None:
    """Draw single-line subtitle with a sleek dark semi-transparent rounded-pill backdrop.

    - Strictly NO speaker name prefix or avatar tag (honors series visual rule).
    - Guarantees 100% readability over bright snow/grass/sand 3D footage.
    - Supports `cx` shift so subtitles never collide with left/right character portraits.
    """
    if not s:
        return
    sz = 50 if len(s) <= 19 else (44 if len(s) <= 24 else 38)
    lbl = label_img(s, sz, c, 4, "p", INK, 2)
    pad_x, pad_y = 30, 12
    pill_w = lbl.width + pad_x * 2
    pill_h = lbl.height + pad_y * 2
    cx = max(44.0 + pill_w / 2.0, min(W - 44.0 - pill_w / 2.0, cx))
    x0 = round(cx - pill_w / 2.0)
    y0 = round(y - pill_h / 2.0)
    x1 = x0 + pill_w
    y1 = y0 + pill_h
    ov = I.new("RGBA", (W, H), (0, 0, 0, 0))
    od = D.Draw(ov)
    od.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=min(24, pill_h // 2),
        fill=(11, 18, 34, 212),
        outline=(255, 255, 255, 36),
        width=2,
    )
    img.paste(ov, (0, 0), ov)
    put(img, lbl, cx, y, "mm")


# ---------------------------------------------------------------------------
# Character Art & Avatar Helpers
# ---------------------------------------------------------------------------
@cache(64)
def art(key: str, h: int, border: bool = True) -> I.Image:
    if "/" in key:
        p = GUEST_DIR / (key + ".png")
    elif key.startswith(("动作_", "表情_")):
        p = NOVA_DIR / "custom_scenes" / (key + ".png")
    else:
        p = NOVA_DIR / "expressions/SenseNova" / (key + ".png")
    o = I.open(p).convert("RGBA")
    bb = o.getbbox()
    if bb:
        o = o.crop(bb)
    o = o.resize((max(1, round(o.width * h / o.height)), h), I.Resampling.LANCZOS)
    if not border:
        return o
    pad = 38
    s = I.new("RGBA", (o.width + pad * 2, o.height + pad * 2), (0, 0, 0, 0))
    mask = I.new("L", s.size, 0)
    mask.paste(o.getchannel("A"), (pad, pad))
    halo = mask.filter(Fl.GaussianBlur(4.5)).point(lambda x: min(253, int(x * 4.2)))
    sh = halo.filter(Fl.GaussianBlur(12))
    s.paste((12, 10, 33, 140), (0, 8), sh)
    s.paste((255, 255, 255, 246), (0, 0), halo)
    s.alpha_composite(o, (pad, pad))
    return s


@cache(48)
def avatar_circle(folder_or_path: str, size: int = 104, border_col: str = CREAM, border_w: int = 5) -> I.Image:
    """Build a crisp circular avatar from either a guest folder name or a direct image path."""
    p_direct = Path(folder_or_path)
    if not p_direct.is_absolute():
        p_direct = ROOT / folder_or_path
    if p_direct.is_file():
        fp = p_direct
        is_full = False
    else:
        dpath = GUEST_DIR / folder_or_path
        fp = None
        is_full = False
        for fname in ("头像_圆.png", "头像.png", "常态.png"):
            cand = dpath / fname
            if cand.is_file():
                fp = cand
                is_full = fname == "常态.png"
                break
        if fp is None:
            raise FileNotFoundError(f"Avatar not found: {folder_or_path}")

    im = I.open(fp).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if is_full:
        sz = min(im.width, int(im.height * 0.56))
        cx = im.width // 2
        im = im.crop((max(0, cx - sz // 2), 0, min(im.width, cx + sz // 2), sz))
    side = max(im.width, im.height)
    sq = I.new("RGBA", (side, side), (26, 32, 58, 255))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    sq = sq.resize((size, size), I.Resampling.LANCZOS)
    mask = I.new("L", (size, size), 0)
    D.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = I.new("RGBA", (size + border_w * 2, size + border_w * 2), (0, 0, 0, 0))
    D.Draw(out).ellipse((0, 0, size + border_w * 2 - 1, size + border_w * 2 - 1), fill=border_col)
    out.paste(sq, (border_w, border_w), mask)
    return out


def actor(img: I.Image, key: str, x: float, h: int, t: float, y: float = 1085, side: int = 1) -> None:
    t = max(0.0, t)
    px = x + (1.0 - ease(t / 0.24)) * 155 * side
    py = y + 36 + 135 * (1.0 - pop(t / 0.26)) + 4.5 * math.sin(t * 3.4)
    put(img, art(key, h), px, py, "mb")


# ---------------------------------------------------------------------------
# Animated Backdrops, Wipes & Progress Bar
# ---------------------------------------------------------------------------
@cache(24)
def wash(side: str, amt: int) -> I.Image:
    x = np.linspace(0, 1, W)
    y = np.linspace(0, 1, H)
    if side == "r":
        a = np.tile(np.clip((x - 0.30) * 1.75, 0, 1), (H, 1))
    elif side == "l":
        a = np.tile(np.clip((0.70 - x) * 1.80, 0, 1), (H, 1))
    elif side == "b":
        a = np.tile(np.clip((y - 0.45) * 2.0, 0, 1)[:, None], (1, W))
    elif side == "t":
        a = np.tile(np.clip((0.30 - y) * 3.3, 0, 1)[:, None], (1, W))
    else:
        a = np.ones((H, W))
    return I.fromarray((amt * a).astype("uint8"))


def dim(img: I.Image, side: str = "a", amt: int = 158, color: tuple[int, int, int] = (11, 16, 41)) -> None:
    img.paste(color, (0, 0, W, H), wash(side, amt))


@cache(24)
def grad_bg(a_hex: str, b_hex: str) -> I.Image:
    m = np.linspace(0, 1, H)[:, None] * 0.42 + np.linspace(0, 1, W)[None, :] * 0.58
    va = np.array([int(a_hex[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)
    vb = np.array([int(b_hex[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)
    return I.fromarray((va + (vb - va) * m[..., None]).astype("uint8"))


def graphic(t: float, colour: str = "3B2454") -> I.Image:
    img = grad_bg("12172D", colour).copy()
    d = D.Draw(img, "RGBA")
    off = (t * 16.0) % 90.0
    for x in range(-260, 2400, 90):
        k = x + off
        d.line((k, 0, k - 250, H), fill=(255, 255, 255, 10), width=2)
    for y in range(0, H, 90):
        d.line((0, y, W, y), fill=(255, 255, 255, 10), width=2)
    for k in range(3):
        r = 250 + 235 * k + 24 * math.sin(t * 1.2 + k)
        d.ellipse((960 - r, 515 - r, 960 + r, 515 + r), outline=(255, 241, 249, 20), width=3)
    return img


@cache(4)
def chibi(n: int) -> I.Image:
    a = I.open(WALK_DIR / f"walk_{n + 1:02d}.png").convert("RGBA")
    bb = a.getbbox()
    if bb:
        a = a.crop(bb)
    a.thumbnail((76, 64), I.Resampling.LANCZOS)
    return a


def draw_progress_bar(img: I.Image, t: float, chapters: list[tuple[float, float, str]], total_s: float) -> None:
    d = D.Draw(img)
    d.rectangle((0, 1041, W, H), fill=INK)
    z = round(W * clamp(t / max(0.1, total_s)))
    d.rectangle((0, 1041, z, 1046), fill=PINK)
    for s0, s1, name in chapters:
        x0 = round(W * s0 / total_s)
        x1 = round(W * s1 / total_s)
        hot = s0 <= t < s1
        if hot:
            d.rectangle((x0, 1047, x1, H), fill="#8A2445")
        d.rectangle((x0, 1041, x0 + 3, H), fill="#080E21")
        txt(img, name, (x0 + x1) // 2, 1063, 22, GOLD if hot else "#CBD5E1")
    put(img, chibi(int(t * 8) % 4), max(38, min(z, W - 38)), 1041, "mb")


def ease_wipe(img: I.Image, t: float, cuts: list[float]) -> None:
    for cut in cuts:
        if -0.13 <= t - cut < 0.13:
            v = (t - cut) / 0.13
            d = D.Draw(img)
            for off, hw, col in [(150, 130, GOLD), (0, 1160, INK), (-55, 920, "#EC305D")]:
                x = 960 + v * 2540 + off
                d.polygon([(x - hw + 150, 0), (x + hw + 150, 0), (x + hw - 150, H), (x - hw - 150, H)], fill=col)


# ---------------------------------------------------------------------------
# Safe PyAV Frame Reader & Engine Overlays
# ---------------------------------------------------------------------------
class Movie:
    def __init__(self, path: Path):
        self.path = path
        self.c = av.open(str(path))
        self.s = self.c.streams.video[0]
        self.s.thread_type = "SLICE"
        self.it = None
        self.n = -1
        self.p: I.Image | None = None
        dur = float(self.s.duration * self.s.time_base) if self.s.duration else float(self.c.duration / 1e6)
        self.max_frame = max(0, int(round(dur * FPS)) - 2)

    def get(self, idx: int) -> I.Image:
        n = max(0, min(self.max_frame, int(idx)))
        if n == self.n and self.p is not None:
            return self.p.copy()
        if self.it is None or n < self.n or n > self.n + 16:
            self.c.seek(max(0, int(n / FPS / self.s.time_base)), stream=self.s)
            self.it = self.c.decode(self.s)
        last_img = self.p
        for frame in self.it:
            fn = round(frame.time * FPS)
            self.n = fn
            last_img = frame.to_image()
            if fn >= n:
                break
        if last_img is None:
            return I.new("RGB", (W, H), (11, 16, 41))
        self.p = last_img
        return self.p.copy()


def tickline(img: I.Image, y: float, left: float, right: float, num: int, fill: str, sz: int = 12, h: int = 22) -> None:
    d = D.Draw(img)
    w = (right - left) / sz
    for k in range(sz):
        c = fill if k < num else "#475569"
        d.rounded_rectangle((left + k * w, y, left + (k + 1) * w - 6, y + h), radius=max(3, h // 4), fill=c)


def pointer(img: I.Image, tl_obj, rp_obj, fn: int, seat: int, name: str, col: str, z: float, cx: float, cy: float) -> None:
    fn = max(0, min(len(tl_obj.frames) - 1, int(fn)))
    gt = tl_obj.frames[fn]["gt"]
    x, y = rp_obj.char_pos(seat, gt)
    X, Y = tl_obj.screen(fn, (x, -y, 0))
    X = 960 + (X - cx) * z
    Y = 540 + (Y - cy) * z
    d = D.Draw(img)
    w = 88 + 6 * math.sin(fn / 4.0)
    for sz_w, c in [(9, INK), (5, col)]:
        d.arc((X - w, Y - w * 0.52, X + w, Y + w * 0.52), -21, 201, fill=c, width=sz_w)
    txt(img, name, X, Y + 94, 38, col, 5)


def draw_split_3d_panel(
    img: I.Image,
    frame_3d: I.Image,
    right_title: str,
    bullets: list[tuple[str, str, str]],
    code_lines: list[str] | None = None,
    accent: str = MINT,
    left_badge: str = "",
    active_idx: int | None = None,
    active_code_idx: int | None = None,
) -> None:
    """SiliconRaven-inspired (BV1uAyuzME81) left-3D + right-mechanism/code split review panel.

    When `active_idx` (0..len(bullets)-1) is provided, progressively highlights the active bullet
    while dimming future/inactive bullets for beat-by-beat visual binding.
    """
    d = D.Draw(img)
    lx0, ly0, lw, lh = 56, 148, 1068, 600
    d.rounded_rectangle((lx0 - 5, ly0 - 5, lx0 + lw + 5, ly0 + lh + 5), radius=20, fill="#0D1426", outline=accent, width=4)
    crop = frame_3d.resize((lw, lh), I.Resampling.BILINEAR)
    img.paste(crop, (lx0, ly0))
    if left_badge:
        paper(img, left_badge, lx0 + 18, ly0 + 18, GOLD, 24)

    rx0, ry0, rw, rh = 1156, 148, 708, 600
    d.rounded_rectangle((rx0, ry0, rx0 + rw, ry0 + rh), radius=22, fill="#0F172A", outline=accent, width=4)
    title(img, right_title, rx0 + 34, ry0 + 52, 46, accent, 1.0, "lm")
    d.line((rx0 + 30, ry0 + 96, rx0 + rw - 30, ry0 + 96), fill="#334155", width=3)

    by = ry0 + 132
    for idx_b, (tag, body, col) in enumerate(bullets):
        if active_idx is None:
            fill_c, out_c, out_w, tag_c, body_c = "#1E293B", col, 3, col, CREAM
        elif idx_b == active_idx:
            fill_c, out_c, out_w, tag_c, body_c = "#243552", col, 5, col, CREAM
        elif idx_b < active_idx:
            fill_c, out_c, out_w, tag_c, body_c = "#152033", "#475569", 2, col, "#CBD5E1"
        else:
            fill_c, out_c, out_w, tag_c, body_c = "#0D1424", "#273449", 2, "#64748B", "#64748B"
        d.rounded_rectangle((rx0 + 28, by, rx0 + rw - 28, by + 98), radius=14, fill=fill_c, outline=out_c, width=out_w)
        if active_idx is not None and idx_b == active_idx:
            d.rounded_rectangle((rx0 + 28, by + 12, rx0 + 38, by + 86), radius=4, fill=col)
        txt(img, tag, rx0 + 52, by + 28, 27, tag_c, 1 if (active_idx is None or idx_b == active_idx) else 0, "lm")
        txt(img, body, rx0 + 52, by + 66, 22, body_c, 0, "lm")
        by += 112

    if code_lines:
        cy = min(ry0 + rh - 108, by + 6)
        d.rounded_rectangle((rx0 + 28, cy, rx0 + rw - 28, ry0 + rh - 22), radius=12, fill="#080D1A", outline="#475569", width=2)
        for idx, cl in enumerate(code_lines[:3]):
            if active_code_idx is not None and idx == active_code_idx:
                d.rounded_rectangle((rx0 + 34, cy + 10 + idx * 27, rx0 + rw - 34, cy + 36 + idx * 27), radius=6, fill="#1E293B")
                txt(img, "▸ " + cl, rx0 + 44, cy + 23 + idx * 27, 20, GOLD, 1, "lm")
            else:
                col_c = "#475569" if active_code_idx is not None else "#93C5FD"
                txt(img, ("  " + cl) if active_code_idx is not None else cl, rx0 + 44, cy + 23 + idx * 27, 20, col_c, 0, "lm")


def showcase_badge(img: I.Image, label: str = "加演局 · 不计总榜") -> None:
    """Consistent compact top-right corner badge for showcase matches (replaces repetitive spoken disclaimers)."""
    d = D.Draw(img, "RGBA")
    w = int(font(24).getlength(label)) + 54
    x1, y0, y1 = 1862, 46, 92
    x0 = x1 - w
    d.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=(15, 23, 42, 210), outline=(255, 223, 81, 220), width=2)
    d.ellipse((x0 + 16, y0 + 17, x0 + 28, y0 + 29), fill=GOLD)
    txt(img, label, x0 + 38, (y0 + y1) // 2, 24, GOLD, 1, "lm")


# ---------------------------------------------------------------------------
# Audio Helpers & Two-Pass Muxing
# ---------------------------------------------------------------------------
def _H(t: float) -> int:
    return max(0, round(t * SR))


def _gain(db: float) -> float:
    return 10.0 ** (db / 20.0)


def _read_audio(path: Path, start_s: float = 0.0, dur_s: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start_s:.4f}", "-i", str(path)]
    if dur_s is not None and dur_s > 0:
        cmd += ["-t", f"{dur_s:.4f}"]
    cmd += ["-ar", str(SR), "-ac", "2", "-f", "f32le", "-"]
    raw = sp.check_output(cmd)
    return np.frombuffer(raw, "<f4").reshape((-1, 2)).copy()


def _fade(arr: np.ndarray, fi: float, fo: float) -> np.ndarray:
    n = len(arr)
    if n == 0:
        return arr
    a = min(n, _H(fi))
    b = min(n, _H(fo))
    if a > 0:
        arr[:a] *= np.linspace(0.0, 1.0, a)[:, None]
    if b > 0:
        arr[n - b :] *= np.linspace(1.0, 0.0, b)[:, None]
    return arr


def load_wav_mono_stereo(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)[:, None] / 32768.0
    return np.repeat(q, 2, axis=1)


def write_ffmeta(path: Path, chapters: list[tuple[float, float, str]], total_ms: int) -> None:
    lines = [";FFMETADATA1", ""]
    for idx, (s0, s1, name) in enumerate(chapters):
        st_ms = max(0, min(total_ms - 1, round(s0 * 1000)))
        en_ms = total_ms if idx == len(chapters) - 1 else min(total_ms, round(s1 * 1000))
        lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={st_ms}", f"END={max(st_ms + 1, en_ms)}", f"title={name}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def render_and_mux_mp4(
    render_frame_fn: Callable[[int], I.Image],
    build_audio_fn: Callable[[Path], None],
    total_frames: int,
    total_s: float,
    chapters: list[tuple[float, float, str]],
    out_mp4: Path,
    tmp_stem: str = "arena_render",
) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    raw_v = Path(f"/tmp/{tmp_stem}_raw.mp4")
    raw_a = Path(f"/tmp/{tmp_stem}_mix.f32")
    ffmeta = Path(f"/tmp/{tmp_stem}_chapters.ffmeta")

    print(f"Rendering {total_frames} frames ({total_s:.2f}s = {total_s/60:.2f} min) @ {W}x{H} {FPS}fps...")
    proc = sp.Popen(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-an", "-c:v", "libx264", "-crf", "17", "-preset", "fast",
            "-r", str(FPS), "-fps_mode", "cfr",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-video_track_timescale", "30000",
            str(raw_v),
        ],
        stdin=sp.PIPE,
    )
    assert proc.stdin is not None
    for f in range(total_frames):
        if f % 450 == 0:
            print(f"  frame {f}/{total_frames} ({f * 100.0 / total_frames:.1f}%)", flush=True)
        proc.stdin.write(render_frame_fn(f).tobytes())
    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg video encode failed"

    print("Building 48kHz audio mix...")
    build_audio_fn(raw_a)

    v_dur_s = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw_v)], text=True).strip())
    write_ffmeta(ffmeta, chapters, int(round(v_dur_s * 1000)))

    n_tot = _H(total_s)
    prefix = ["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw_a)]
    filt1 = "loudnorm=I=-14:TP=-1.6:LRA=11:print_format=json"
    p1 = sp.run(prefix + ["-af", filt1, "-f", "null", "-"], capture_output=True, text=True, check=True)
    stats = json.JSONDecoder().raw_decode(p1.stderr[p1.stderr.rindex("{") :])[0]
    filt2 = (
        f"loudnorm=I=-14:TP=-1.6:LRA=11"
        f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}:linear=true,aresample={SR},atrim=end_sample={n_tot}"
    )

    sp.run(
        prefix
        + [
            "-v", "error", "-y",
            "-i", str(raw_v),
            "-i", str(ffmeta),
            "-af", filt2,
            "-map", "1:v:0", "-map", "0:a:0", "-map_metadata", "2",
            "-c:v", "copy", "-video_track_timescale", "30000",
            "-c:a", "aac", "-b:a", "256k", "-ar", str(SR),
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    for tmp in (raw_v, raw_a, ffmeta):
        tmp.unlink(missing_ok=True)
    print(f"✅ Rendered: {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")
