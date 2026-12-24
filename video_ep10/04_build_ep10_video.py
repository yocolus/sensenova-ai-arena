#!/usr/bin/env python3
"""EP10《纸上谈兵 · 十号插班生》v11。复用实拍切片，按逐句音频合成九章。
预览使用 --preview-edge-tts --no-whisper 生成的 manifest，再执行本脚本 --render。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess as sp
import sys
from dataclasses import dataclass, field
from pathlib import Path

import av
import numpy as np
from PIL import Image as I, ImageDraw as D, ImageFilter as Fl, ImageFont as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
import arena_compositor_kit as K  # noqa: E402


@K.cache(160)
def _ep10_font(size: int, style: str = "p") -> F.FreeTypeFont:
    return F.truetype(K.PINGFANG_PATH, size, index=11 if style == "s" else 7)


@K.cache(640)
def _ep10_label_img(
    s: str,
    h: int,
    c: str = K.CREAM,
    st: int = 0,
    style: str = "p",
    outline: str = K.INK,
    down: int = 0,
) -> I.Image:
    f = _ep10_font(h, style)
    bold_st = 1 if (style == "s" and st == 0 and h >= 54) else 0
    eff_st = st if st > 0 else bold_st
    eff_outline = outline if st > 0 else c
    x0, y0, x1, y1 = f.getbbox(s, stroke_width=eff_st)
    b = eff_st + 4
    o = I.new("RGBA", (max(2, x1 - x0 + 2 * b), max(2, y1 - y0 + 2 * b + down)), (0, 0, 0, 0))
    d = D.Draw(o)
    if down:
        d.text((b - x0, b - y0 + down), s, font=f, fill=outline, stroke_width=eff_st, stroke_fill=outline)
    d.text((b - x0, b - y0), s, font=f, fill=c, stroke_width=eff_st, stroke_fill=eff_outline)
    return o


K.font = _ep10_font
K.label_img = _ep10_label_img

BASE = ROOT / "video_ep10"
CLIPS_DIR = BASE / "renders" / "clips"
REFS_DIR = BASE / "renders" / "refs"
TEASER_DIR = BASE / "renders" / "soccer_teaser_ep13"
LORD = "l4_voxel_ingame"
DAY = "teaser_03_ctl_vs_deepseek_day"
NIGHT = "teaser_02_civil_war_night"
NEW_CLIPS = {
    LORD: CLIPS_DIR / (LORD + ".mp4"),
    DAY: TEASER_DIR / (DAY + ".mp4"),
    NIGHT: TEASER_DIR / (NIGHT + ".mp4"),
}
TRAILER = "下期预告 | EP13 · 训练 AI 踢足球"
HUD_TOP = 240  # 0..222 留给实机比分、造价和血条
INK_V11 = (16, 23, 34)
PAPER = (246, 240, 223)
PAPER2 = (255, 251, 240)
BRASS = (242, 193, 78)
CINNABAR = (217, 67, 54)
TEAL = (45, 140, 140)
ASSETS = BASE / "assets"
OUT_DIR = BASE / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H, FPS, SR = K.W, K.H, K.FPS, K.SR
BOT_Y = 1042

# Palette
NAVY = "#101829"
PANEL = "#1B2842"
CREAM = "#F7F8FF"
GOLD = "#FFDE78"
PINK = "#FF7596"
MINT = "#76F1D2"
SKY = "#8CCAFF"
ORANGE = "#FFAF77"
PURPLE = "#C4B2FF"
MUTED = "#ADC0DB"
RED = "#FF5C77"

CHAPTERS = ["开场", "规则", "考场", "闯关", "单挑", "混战", "总榜", "番外", "预告"]
CH_SHORT = CHAPTERS
CH_ACCENT = {
    "开场": PINK,
    "规则": SKY,
    "考场": GOLD,
    "闯关": ORANGE,
    "单挑": PINK,
    "混战": MINT,
    "总榜": GOLD,
    "番外": PURPLE,
    "预告": MINT,
}

SUB_STYLE: dict[str, tuple[str, str]] = {
    "旁白": ("#FFFFFF", "#0A1022"),
    "SenseNova": ("#FFF7FA", "#B81D59"),
    "DeepSeek": ("#F5FAFF", "#1D4ED8"),
    "Kimi": ("#F2FFFD", "#0F766E"),
    "千问": ("#FAF5FF", "#6D28D9"),
    "文心": ("#F5F8FF", "#1E3A8A"),
    "豆包": ("#FFFBEB", "#B45309"),
    "Sol": ("#FFF7ED", "#C2410C"),
    "Fable": ("#FFF8F2", "#9A3412"),
    "Carbon": ("#FEFCE8", "#A16207"),
    "Hydrogen": ("#F0F9FF", "#0369A1"),
}

SPEAKER_ACCENT: dict[str, str] = {
    "SenseNova": PINK,
    "DeepSeek": SKY,
    "Kimi": MINT,
    "千问": PURPLE,
    "文心": SKY,
    "豆包": ORANGE,
    "Hydrogen": SKY,
}

BGM_MAP = {
    "action": "1003_Keep_the_Funk_ON_p2.mp3",
    "intro": "1140_Funkee_Monkeee_intro.mp3",
    "main": "1029_Funky_Martian_main.mp3",
    "main2": "1142_Gummies_main2.mp3",
    "cyber": "140_Cyberpunk_City_p2.mp3",
    "funk": "1003_Keep_the_Funk_ON_p2.mp3",
    "bob": "824_Bob_p2.mp3",
    "rank": "62_Bold_and_Brash_rank.mp3",
    "outro": "471_Rising_Forest_outro.mp3",
}

SFX_MAP = {
    "boom": "2958_collapse.mp3",
    "collapse": "2958_collapse.mp3",
    "pop": "3005_pop_bubble.mp3",
    "whoosh": "1492_whoosh_soft.mp3",
    "ding": "1993_coin_ding.mp3",
    "win": "1999_coin_win.mp3",
    "shutter": "2980_metal_clang.mp3",
    "impact": "1687_metal_impact.mp3",
    "wood": "3141_wood_drop.mp3",
    "water": "2884_water_splash.mp3",
}

PLAYERS_LEVELS = [
    ("GPT-6.2 Sol", 95.4, "5/5", False),
    ("Claude Fable", 91.2, "5/5", False),
    ("Gemini Carbon", 84.7, "5/5", False),
    ("Gemini Hydrogen", 77.7, "5/5", False),
    ("Qwen4-Max", 52.5, "3/5", False),
    ("DeepSeek-V4.1", 50.8, "3/5", False),
    ("文心 ERNIE 5.5", 40.5, "3/5", False),
    ("Kimi K3.1", 38.7, "3/5", False),
    ("SenseNova 6.9", 19.9, "2/5", True),
    ("Doubao Seed", 15.6, "1/5", False),
]

PLAYERS_DUEL = [
    ("GPT-6.2 Sol", 100.0, "32-0", False),
    ("Claude Fable", 85.9, "27-1-4", False),
    ("SenseNova 6.9", 65.3, "23-1-12", True),
    ("Gemini Hydrogen", 64.1, "20-1-11", False),
    ("Gemini Carbon", 59.4, "19-0-13", False),
    ("DeepSeek-V4.1", 50.0, "16-0-16", False),
    ("Qwen4-Max", 35.9, "11-1-20", False),
    ("Kimi K3.1", 29.7, "9-1-22", False),
    ("文心 ERNIE 5.5", 21.9, "7-0-25", False),
    ("Doubao Seed", 3.1, "1-0-31", False),
]

PLAYERS_TOTAL = [
    ("GPT-6.2 Sol", 89.9, False),
    ("Claude Fable", 83.4, False),
    ("Gemini Carbon", 71.3, False),
    ("Gemini Hydrogen", 68.8, False),
    ("DeepSeek-V4.1", 47.6, False),
    ("Qwen4-Max", 45.5, False),
    ("Kimi K3.1", 32.2, False),
    ("文心 ERNIE 5.5", 31.6, False),
    ("SenseNova 6.9", 31.1, True),
    ("Doubao Seed", 12.0, False),
]

PLAYERS_TOTAL_WITH_BONUS = [
    ("GPT-6.2 Sol", 89.9, 0),
    ("Claude Fable", 83.4, 0),
    ("Gemini Carbon", 71.3, 0),
    ("Gemini Hydrogen", 68.8, 0),
    ("DeepSeek-V4.1", 47.6, 0),
    ("Qwen4-Max", 45.5, 0),
    ("自走棋阵容", 32.8, 1),
    ("Kimi K3.1", 32.2, 0),
    ("文心 ERNIE 5.5", 31.6, 0),
    ("SenseNova 6.9", 31.1, 2),
    ("Doubao Seed", 12.0, 0),
]

PLAYERS_TOTAL_CEILING = [
    ("GPT-6.2 Sol", 89.9, 0),
    ("Claude Fable", 83.4, 0),
    ("Gemini Carbon", 71.3, 0),
    ("Gemini Hydrogen", 68.8, 0),
    ("SenseNova 6.9", 53.2, 3),
    ("DeepSeek-V4.1", 47.6, 0),
    ("Qwen4-Max", 45.5, 0),
    ("Kimi K3.1", 32.2, 0),
    ("文心 ERNIE 5.5", 31.6, 0),
    ("Doubao Seed", 12.0, 0),
]

SN_AVATAR_PATH = str(ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png")

MODEL_AVATAR = {
    "GPT-6.2 Sol": "Sol",
    "Claude Fable": "Fable",
    "Gemini Carbon": "Gemini",
    "Gemini Hydrogen": "Hydrogen",
    "Qwen4-Max": "Qwen",
    "DeepSeek-V4.1": "DeepSeek",
    "Kimi K3.1": "Kimi",
    "文心 ERNIE 5.5": "Ernie",
    "Doubao Seed": "豆包",
    "SenseNova 6.9": SN_AVATAR_PATH,
    "自走棋阵容": SN_AVATAR_PATH,
}


# ---------------------------------------------------------------------------
# Balanced DP Subtitle Splitter (100% character conservation)
# ---------------------------------------------------------------------------
_PROTECTED_SUB_WORDS = (
    "商汤小浣熊", "小浣熊", "二维码", "token", "Token", "单人赛", "双人赛", "十号插班生",
    "炮仗兵", "断龙桥", "碎石坡", "一线天", "镇山兽", "大块头", "自走棋",
    "火药桶", "拔炮台", "投石车", "长枪兵", "骑兵", "盾卫", "弓手",
    "雪球", "崖顶", "主帅", "沙洲", "樱花坡", "河心洲", "纸上谈兵",
    "全面战争模拟器", "喵了个猫", "传统艺能", "提前交卷", "极简打法",
    "追人追急眼", "追急眼", "按兵不动", "连番冲撞", "站定不动", "原地不动",
    "摁在", "守在", "顶箭", "二过一", "一控二", "脆皮", "团建", "卡坡", "挂机",
    "放回原榜", "倒数第二", "五家国产", "两位 Gemini", "红发卡", "大雪球",
    "清一色", "排排坐", "挤进前五", "打通一线天", "全歼守军", "掉回第七", "拿了第三",
    "后排安全线外", "SenseNova 6.9 Flash", "SenseNova", "DeepSeek", "Hydrogen", "Carbon",
    "Qwen4", "Flash", "Gemini", "Kimi", "ERNIE", "Doubao", "Sol", "Fable",
    "单挑", "混战", "闯关", "番外", "正式赛", "总榜", "代码", "模型", "选手",
    "裁判", "陪练", "程序", "预算", "比分", "原赛", "考场", "微操", "存档",
    "拔掉", "反被", "八把弓", "两把弓", "十把弓", "队伍", "输给", "打成", "拼出",
    "带 Flash 的", "SenseNova 这边", "输给 DeepSeek",
    "第三关", "第四关", "第五关", "第一关", "第二关", "第八名", "第一份", "第二份",
)


def _strip_punct(s: str) -> str:
    return re.sub(r"[\s，。？！；：、—…·《》「」“”‘’()（）\[\]\-]", "", s)


def _tidy_sub_spacing(s: str) -> str:
    """Display-only clean spacing between CJK and Latin/digits (no character loss)."""
    s = re.sub(r"([\u4e00-\u9fff])([A-Za-z0-9])", r"\1 \2", s)
    s = re.sub(r"([A-Za-z0-9%])([\u4e00-\u9fff])", r"\1 \2", s)
    s = re.sub(r" {2,}", " ", s)
    return s.strip()


def _sub_vlen(s: str) -> float:
    return sum(0.56 if c.isascii() else 1.0 for c in s)


def _sub_avail_width(sg: dict) -> float:
    sh: Shot = sg["shot"]
    side = sg["side"] if sg["sprite"] else "none"
    has_sb = bool(sh.side_board)
    y = subtitle_y(sh)
    left, right = 54.0, float(W - 54)
    if has_sb:
        left, right = (334.0, 1235.0) if y == 927 else (45.0, 1278.0)
    if side == "left":
        left = max(left, actor_extent(sg) + 14.0)
        if y == 927:
            right = 1580.0
    if side == "right":
        right = min(right, W - actor_extent(sg) - 14.0)
    return right - left


def _sub_max_len_for_avail(avail: float) -> float:
    if avail >= 1500:
        return 17.5
    if avail >= 1050:
        return 15.0
    return 14.0


def safe_split_subtitles(text: str, max_len: float = 15.0) -> list[str]:
    # A run, including a decimal separator, is an indivisible subtitle unit.
    numerals = "0-9０-９零〇一二两三四五六七八九十百千万亿壹贰叁肆伍陆柒捌玖拾佰仟"
    number = re.compile(rf"[{numerals}]+(?:[.．点:：∶,，][{numerals}]+)*")
    forbid_first = "，。、？！：；…—·∶,.?!:;)]}）》】」』”’％%～〜"
    open_pairs = [("《", "》"), ("“", "”"), ("「", "」"), ("『", "』")]
    raw = _tidy_sub_spacing(text).strip().lstrip(forbid_first).strip()
    if not raw:
        return []
    if _sub_vlen(raw) <= max_len:
        return [raw.strip("，、；：— ").strip()]

    def _locked_indices(p: str) -> set[int]:
        locked: set[int] = set()
        for match in number.finditer(p):
            locked.update(range(match.start() + 1, match.end()))
        for word in _PROTECTED_SUB_WORDS:
            for match in re.finditer(re.escape(word), p):
                locked.update(range(match.start() + 1, match.end()))
        # Lock full book titles 《...》 and short quoted phrases “...” / 「...」
        for lo, hi in open_pairs:
            pat = re.escape(lo) + r"[^" + re.escape(hi) + r"]+" + re.escape(hi)
            for match in re.finditer(pat, p):
                if _sub_vlen(match.group(0)) <= max_len + 1.5:
                    locked.update(range(match.start() + 1, match.end()))
        return locked

    # Keep closing punctuation with its sentence, even after repeated marks.
    def boundaries(p: str):
        locked = _locked_indices(p)
        for i in range(1, len(p)):
            left, right = p[:i].rstrip(), p[i:].lstrip()
            if (i in locked or not left or not right or right[0] in forbid_first
                    or left[-1] in "《「『（“‘(【["):
                continue
            yield i

    # Step 1: split strictly into complete sentences (never half-merge across 。？！；)
    sentences: list[str] = []
    s_start = 0
    for cut in boundaries(raw):
        if raw[cut - 1] in "。？！；" or (raw[cut - 1] in "”」』" and cut >= 2 and raw[cut - 2] in "。？！；"):
            seg = raw[s_start:cut].strip()
            if seg:
                sentences.append(seg)
            s_start = cut
    if raw[s_start:].strip():
        sentences.append(raw[s_start:].strip())

    def _split_clause_dp(sent: str) -> list[str]:
        sent_c = sent.strip()
        if not sent_c:
            return []
        if _sub_vlen(sent_c) <= max_len:
            return [sent_c.rstrip("，、；：—").lstrip("— ").strip()]

        parts: list[str] = []
        start = 0
        for cut in boundaries(sent_c):
            if sent_c[cut - 1] in "，：" or sent_c[:cut].endswith(("——", "……")):
                if sent_c[start:cut].strip():
                    parts.append(sent_c[start:cut].strip())
                start = cut
        if sent_c[start:].strip():
            parts.append(sent_c[start:].strip())

        expanded: list[str] = []
        ascii_tok = lambda c: c.isascii() and (c.isalnum() or c in ".-_+%")
        num_ch = "零一二两三四五六七八九十百千万亿点0123456789"
        unit_ch = "秒分步局名行次个位家折米成毫秒血块关炮马箭场胜平负票"
        no_before = set("的地得着过了在里外上下中前后呀呢吧吗啊么")
        no_after = set("的地得把被给跟和与从往对摁守将让替比像靠用连最")

        def _split_long(p: str) -> list[str]:
            p = p.strip()
            if _sub_vlen(p) <= max_len:
                return [p]
            mid = len(p) / 2.0
            best_i, best_sc = None, -1e9
            for i in boundaries(p):
                lc, rc = p[i - 1], p[i]
                if ascii_tok(lc) and ascii_tok(rc):
                    continue
                if lc == " " and i >= 2 and ascii_tok(p[i - 2]) and ascii_tok(rc):
                    continue
                if rc == " " and i + 1 < len(p) and ascii_tok(lc) and ascii_tok(p[i + 1]):
                    continue
                if lc in "《「（“‘(" or rc in "》」）」”’，。？！；、：)":
                    continue
                if lc in num_ch and (rc in num_ch or rc in unit_ch):
                    continue
                sc = -abs(i - mid) * 1.15
                if _sub_vlen(p[:i].strip()) < 3.5 or _sub_vlen(p[i:].strip()) < 3.5:
                    sc -= 18.0
                if rc in "《“「":
                    sc += 18.0
                if lc in "》”」":
                    sc += 14.0
                if lc == "、":
                    sc += 7.0
                if rc in no_before:
                    sc -= 16.0
                if lc in no_after:
                    sc -= 18.0
                if lc in "给打跟和与比让被把" and rc.isascii():
                    sc -= 20.0
                if lc in "时后上中前里":
                    sc += 4.5
                if rc in "把被就才却还再先在跟和与对从往连":
                    sc += 5.5
                if lc == " " and not (i >= 2 and ascii_tok(p[i - 2]) and ascii_tok(rc)):
                    sc += 3.0
                if sc > best_sc:
                    best_sc, best_i = sc, i
            if best_i is None:
                return [p]
            a, b = p[:best_i].strip(), p[best_i:].strip()
            return _split_long(a) + _split_long(b)

        for p in parts:
            expanded.extend(_split_long(p))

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
                if vl < 4.5:
                    cost += (5.0 - vl) ** 2 * 14.0
                elif vl < 7.5:
                    cost += (7.5 - vl) * 2.2
                if j < n:
                    tail = expanded[j - 1][-1]
                    if tail in "，：":
                        cost -= 2.4
                # Avoid leaving a lone English word/name as its own chunk when avoidable
                if re.fullmatch(r"[A-Za-z0-9.∶: %\-]+[。？！]?", cand.strip()):
                    cost += 22.0
                target_vl = min(13.2, max_len - 2.0)
                cost += 8.5 + abs(vl - target_vl) * 0.55
                if dp[i][0] + cost < dp[j][0]:
                    dp[j] = (dp[i][0] + cost, i)

        res: list[str] = []
        cur = n
        while cur > 0:
            prev = dp[cur][1]
            chunk = "".join(expanded[prev:cur]).strip().rstrip("，、；：—").lstrip("— ").strip()
            if chunk:
                res.append(chunk)
            cur = prev
        res.reverse()
        return res

    sent_groups = [_split_clause_dp(s) for s in sentences]

    # Step 2: only merge two COMPLETE short sentences (each is 1 chunk) if they fit comfortably together
    out: list[str] = []
    idx = 0
    while idx < len(sent_groups):
        grp = sent_groups[idx]
        if (len(grp) == 1 and idx + 1 < len(sent_groups) and len(sent_groups[idx + 1]) == 1):
            a = grp[0]
            b = sent_groups[idx + 1][0]
            merged = (a + b) if a.endswith(("。", "？", "！", "；", "”", "」")) else (a + " " + b)
            if _sub_vlen(merged) <= max_len and (min(_sub_vlen(a), _sub_vlen(b)) < 6.5):
                out.append(merged)
                idx += 2
                continue
        out.extend(grp)
        idx += 1

    out = [_tidy_sub_spacing(c) for c in out if c]
    if _strip_punct(raw) != _strip_punct("".join(out)):
        raise AssertionError(f"Subtitle split dropped characters!\n  orig: {raw}\n  got:  {out}")
    return out


@K.cache(512)
def _outlined_sub_img(text: str, sz: int, fill_c: str, stroke_c: str) -> I.Image:
    f = K.font(sz, "s")
    stroke_w = 5 if sz >= 56 else 4
    pad = 22
    x0, y0, x1, y1 = f.getbbox(text, stroke_width=stroke_w)
    tw = max(4, x1 - x0 + pad * 2)
    th = max(4, y1 - y0 + pad * 2)
    tx, ty = pad - x0, pad - y0

    sh = I.new("RGBA", (tw, th), (0, 0, 0, 0))
    sd = D.Draw(sh)
    sd.text((tx, ty + 3), text, font=f, fill=(4, 7, 16, 200), stroke_width=stroke_w + 1, stroke_fill=(4, 7, 16, 200))
    sh = sh.filter(Fl.GaussianBlur(3))

    fg = I.new("RGBA", (tw, th), (0, 0, 0, 0))
    fd = D.Draw(fg)
    fd.text((tx, ty), text, font=f, fill=fill_c, stroke_width=stroke_w, stroke_fill=stroke_c)
    sh.alpha_composite(fg)
    return sh


def draw_sub_v9(img: I.Image, text: str, speaker: str, y: int = 925, actor_side: str = "none", has_side_board: bool = False, actor_margin: float = 0) -> None:
    if not text:
        return
    fill_c, stroke_c = SUB_STYLE.get(speaker, SUB_STYLE["旁白"])
    # Float the original outlined captions within the free portion of the shot.
    left,right=54,W-54
    if has_side_board:
        left,right=(334,1235) if y==927 else (45,1278)
    if actor_side=="left":
        left=max(left,actor_margin+14)
        if y==927:right=1580
    if actor_side=="right":right=min(right,W-actor_margin-14)
    for sz in (60,58,56,54,52,50,48,46,44):
        lbl=_outlined_sub_img(text,sz,fill_c,stroke_c)
        if lbl.width<=right-left:break
    target=660 if has_side_board else 960
    if actor_side!="none" or has_side_board:
        target=.28*target+.72*(left+right)/2
    cx=max(left+lbl.width/2,min(target,right-lbl.width/2))
    K.put(img, lbl, cx, float(y), "mm")


# ---------------------------------------------------------------------------
# Basic Drawing Primitives
# ---------------------------------------------------------------------------
def _lbl(im: I.Image, s: str, x: float, y: float, h: int = 36, c: str = CREAM, anc: str = "mm", style: str = "p") -> None:
    K.txt(im, s, x, y, h, c, 0, anc, style)


SURFACE = (16, 22, 32)
LIGHT = (248, 251, 255)
DIM = (198, 210, 223)
BRAND_FILL = (218, 30, 58)    # #DA1E3A 商汤红（实心色块/进度条/焦点行）
BRAND_TEXT = (255, 78, 102)   # #FF4E66 提亮商汤红（深色底文字/描边对比度 ≥5.4:1）
AQUA = BRAND_TEXT
ALERT = (255, 184, 77)        # 暖琥珀黄，与商汤红品牌主色清晰区分（警示/失利/超时）
RULE = (80, 95, 111)


def _panel(w,h,r=23):
    patch=I.new("RGBA",(w+8,h+10))
    d=D.Draw(patch)
    d.rounded_rectangle((3,6,w+4,h+7),r,fill=(3,7,15,56))
    d.rounded_rectangle((0,0,w-1,h-1),r,fill=SURFACE+(235,),outline=(119,139,155,190),width=2)
    return patch,d


def _type(d,x,y,s,sz,col=LIGHT,anc="lm",width=2000,style="s"):
    while sz>18 and K.font(sz,style).getlength(s)>width:
        sz-=1
    d.text((round(x),round(y)-1),s,anchor=anc,font=K.font(sz,style),fill=col)


@K.cache(96)
def _tag(s,sz,alarm=False):
    accent=ALERT if alarm else BRAND_TEXT
    lead,sep,body=s.partition(" · ")
    if not sep: lead,body="",s
    if " | " in s: lead,body=s.split(" | ",1)
    prefix=round(K.font(sz,"s").getlength(lead))+39 if lead else 0
    h=sz+30
    w=prefix+round(K.font(sz,"s").getlength(body))+54
    patch,d=_panel(w,h,h//2)
    if lead:
        _type(d,26,h/2,lead,sz,accent)
        d.line((6+prefix,18,6+prefix,h-18),fill=RULE,width=2)
    _type(d,26+prefix,h/2,body,sz,LIGHT if lead else accent)
    return patch


def _pill_inline(im,text,x,y,col,bg_rgba=None,sz=34):
    tag=_tag(text,max(sz,34),col in (RED,PINK))
    K.put(im,tag,max(25,min(x,W-tag.width-18)),max(HUD_TOP,y),"lt")
    return tag.width


def soccer_banner(text):
    return _tag(text,36)


def draw_corner_tag(im,text,col,side="left",y0=HUD_TOP):
    tag=_tag(text,35)
    K.put(im,tag,36 if side=="left" else W-tag.width-30,max(HUD_TOP,y0),"lt")


@K.cache(6)
def opening_score(wins):
    panel,d=_panel(426,240)
    _type(d,26,36,"单挑",34,BRAND_TEXT)
    _type(d,397,36,"对阵五家国产",32,DIM,"rm")
    if wins==5:
        _type(d,213,116,"20 : 0",87,LIGHT,"mm")
    else:
        _type(d,213,116,"SenseNova",57,LIGHT,"mm")
    for j in range(5):
        x=24+77*j
        d.rounded_rectangle((x,176,x+69,219),11,fill=BRAND_FILL if wins>j else RULE)
        if wins>j:_type(d,x+34,197,"4:0",31,LIGHT,"mm")
    return panel


def draw_opening(im,sg,lt):
    alarm=sg["id"]=="L01"
    text=sg["shot"].corner_tag
    cue=next((t for t,_,c in sg["sub_spans"] if "先别急" in c),sg["dur_s"]*.6)
    tag=_tag(text.split(" · ")[0] if alarm and lt<cue else text,36,alarm)
    ease=K.ease(K.clamp((lt-(0 if alarm else .15))/.22))
    K.put(im,tag,36 if alarm else W-tag.width-30,HUD_TOP+12*(1-ease),"lt",opacity=ease)
    if alarm:return
    hit=next((t for t,_,c in sg["sub_spans"] if "五个" in c),sg["dur_s"]*.73)
    age=lt-max(0,hit-1.1)
    if age>=0:
        u=K.ease(K.clamp(age/.25))
        K.put(im,opening_score(min(5,max(0,int((age-.1)/.2)))),36,HUD_TOP+16*(1-u),"lt",opacity=u)


def draw_side_hud(im,hud,lt):
    age=lt-hud.get("delay",0)
    if age<0:return
    u=K.ease(K.clamp(age/.25))
    rows=hud.get("rows",[])[:3]
    hp=hud.get("hp_bar")
    w=max(412,hud.get("w",412))
    w=min(530,max(w,round(max([K.font(31,"s").getlength(s) for s,c in rows]+[0]))+48))
    h=155+len(rows)*43+(67 if hp else 0)
    pad=hud.get("pad",36)
    x=pad if hud.get("side","left")=="left" else W-pad-w
    panel,d=_panel(w,h)
    color=ALERT if hud.get("col")==RED else BRAND_TEXT
    bar_col=ALERT if hud.get("col")==RED else BRAND_FILL
    _type(d,24,37,hud.get("title",""),32,DIM,width=w-48)
    _type(d,24,100,hud.get("big",""),57,color,width=w-48)
    d.line((24,142,w-24,142),fill=RULE,width=2)
    y=149
    if hp:
        f=hp["start"]+(hp["end"]-hp["start"])*K.ease_io(K.clamp(age/hp["dur"]))
        d.rounded_rectangle((24,y+8,w-24,y+22),7,fill=RULE)
        d.rounded_rectangle((24,y+8,24+round((w-48)*f),y+22),7,fill=bar_col)
        _type(d,24,y+48,f"Boss  {round(4000*f)} / 4000",27,LIGHT)
        y+=67
    for text,c in rows:
        _type(d,24,y+21,text,32,LIGHT,width=w-48)
        y+=43
    K.put(im,panel,x,max(HUD_TOP,hud["y0"])+12*(1-u),"lt",opacity=u)


BOARD_NAMES = {
    "GPT-6.2 Sol": "Sol", "Claude Fable": "Fable", "Gemini Carbon": "Carbon",
    "Gemini Hydrogen": "Hydrogen", "Qwen4-Max": "千问", "DeepSeek-V4.1": "DeepSeek",
    "文心 ERNIE 5.5": "文心", "Kimi K3.1": "Kimi", "Doubao Seed": "豆包",
    "SenseNova 6.9": "SenseNova", "自走棋阵容": "自走棋试跑",
}


@K.cache(5)
def paper_board(kind: str) -> I.Image:
    """A 576 px inset. Keep the official result distinct from the two what-if comparisons."""
    w, h = 576, 720
    card,d=_panel(w,h,26)
    def label(x,y,text,size,color=LIGHT,anchor="lm"):
        _type(d,x,y,text,size,color,anchor)

    title, badge = {
        "levels": ("闯关榜", "权重 60%"),
        "duel_climb": ("单挑榜", "第 9 → 第 3"),
        "total": ("正式总榜", "共 545 场"),
        "bonus_insert": ("试跑参照榜", "高 1.7 分"),
        "ceiling": ("三份存档", "成绩对照"),
        "ceiling_rank": ("理论参照榜", "理论最佳 · 第 5"),
    }[kind]
    label(25,44,title,43)
    label(w-26,45,badge,32,BRAND_TEXT,"rm")
    d.line((23,85,w-23,85),fill=RULE,width=2)
    if kind=="ceiling":
        for y,tag,score,detail,col in [
            (244,"正式成绩","31.1 分","第 9 名  ·  距文心 0.5 分",LIGHT),
            (543,"三份存档的理论上限","53.2 分","取各项最佳  ·  可进前五",BRAND_TEXT)]:
            label(w/2,y-89,tag,35,DIM,"mm")
            label(w/2,y,score,78,col,"mm")
            label(w/2,y+86,detail,34,LIGHT,"mm")
        d.line((25,394,w-25,394),fill=RULE,width=2)
        return card

    if kind == "levels":
        rows = [(name, sc, 2 if sn else 0, won) for name, sc, won, sn in PLAYERS_LEVELS]
    elif kind == "duel_climb":
        rows = [(name, sc, 2 if sn else 0, "") for name, sc, _, sn in PLAYERS_DUEL]
    elif kind == "total":
        rows = [(name, sc, 2 if sn else 0, "") for name, sc, sn in PLAYERS_TOTAL]
    elif kind == "ceiling_rank":
        rows = [(name, sc, hi, "理论最佳" if hi == 3 else "") for name, sc, hi in PLAYERS_TOTAL_CEILING]
    else:
        # Replace the official entry in this hypothetical ten-player ranking.
        rows = [(name, sc, hi, "") for name, sc, hi in PLAYERS_TOTAL_WITH_BONUS if hi != 2]
    assert len(rows) == 10
    for i, (name, score, hi, note) in enumerate(rows):
        cy = 121 + i*62
        fg = LIGHT
        if hi:
            d.rounded_rectangle((13,cy-29,w-14,cy+29),13,fill=BRAND_FILL)
        elif i and not rows[i-1][2]:
            d.line((146,cy-31,w-25,cy-31),fill=(70,85,104,150))
        label(49,cy,str(i+1),34,fg if hi else DIM,"mm")
        avatar=K.avatar_circle(MODEL_AVATAR[name],46,"#FFFFFF" if hi else "#8293A8",2)
        card.alpha_composite(avatar,(80,cy-25))
        label(144,cy,BOARD_NAMES[name],33 if hi == 3 else 37,fg)
        if note:
            if hi == 3:
                bx0, bx1 = 342, 444
                d.rounded_rectangle((bx0, cy - 16, bx1, cy + 16), 8, fill=(132, 18, 36, 225), outline=(255, 255, 255, 220), width=1)
                label((bx0 + bx1) / 2.0, cy, note, 21, "#FFFFFF", "mm")
            else:
                label(415,cy,note,30,fg if hi else DIM,"rm")
        label(w-28,cy,f"{score:.1f}",40,fg,"rm")
    return card


def draw_side_board(im: I.Image, kind: str, lt: float) -> None:
    if kind == "ceiling":
        # 0..4.80s: show 53.2 ceiling card; 4.80..5.15s: shrink & slide right out;
        # 5.15..5.52s: pop in theoretical ranking board with SenseNova at #5.
        t_out0, t_out1 = 4.80, 5.15
        t_in0, t_in1 = 5.15, 5.52
        base_x = 1312.0
        if lt < t_out0:
            u = K.ease(K.clamp(lt / 0.34))
            K.put(im, paper_board("ceiling"), base_x, HUD_TOP + 20 * (1 - u), "lt", opacity=u)
        elif lt < t_out1:
            p = K.clamp((lt - t_out0) / (t_out1 - t_out0))
            ep = p * p * p
            sc = 1.0 - 0.20 * ep
            cx = base_x + 288.0 + 628.0 * ep
            cy = HUD_TOP + 360.0
            K.put(im, paper_board("ceiling"), cx, cy, "mm", scale=sc, opacity=1.0 - ep)
        else:
            u = K.ease(K.clamp((lt - t_in0) / (t_in1 - t_in0)))
            sc = 0.94 + 0.06 * u
            cx = base_x + 288.0 + 628.0 * (1.0 - u)
            cy = HUD_TOP + 360.0
            K.put(im, paper_board("ceiling_rank"), cx, cy, "mm", scale=sc, opacity=u)
        return
    u = K.ease(K.clamp(lt / 0.34))
    x = 1252 if kind=="duel_climb" else 1312
    K.put(im, paper_board(kind), x, HUD_TOP+20*(1-u), "lt", opacity=u)


def draw_progress_bar_v9(im: I.Image, t_s: float, ch_ranges: list[tuple[float, float, str]], total_s: float) -> None:
    d = D.Draw(im, "RGBA")
    d.rectangle((0, BOT_Y, W, H), fill=(10, 16, 30, 212))
    prog_u = max(0.0, min(1.0, t_s / max(1e-3, total_s)))
    px = round(W * prog_u)

    active_ch = ch_ranges[-1][2] if ch_ranges else CHAPTERS[0]
    for s0, s1, ch in ch_ranges:
        if s0 <= t_s <= s1:
            active_ch = ch
            break
    ac = BRAND_TEXT

    d.rectangle((0, BOT_Y, W, BOT_Y + 4), fill=(34, 50, 79, 235))
    if px > 0:
        d.rectangle((0, BOT_Y, px, BOT_Y + 4), fill=BRAND_FILL)

    for s0, s1, ch in ch_ranges:
        x0 = s0 / max(1e-3, total_s) * W
        x1 = s1 / max(1e-3, total_s) * W
        is_act = (ch == active_ch)
        if is_act:
            d.rectangle((round(x0 + 2), BOT_Y + 5, round(max(x0 + 10, x1 - 2)), H), fill=(28, 42, 70, 230))
        if x0 > 1:
            d.rectangle((round(x0), BOT_Y, round(x0) + 2, H), fill=(8, 13, 24, 235))
        lbl_col = ac if is_act else "#A6B8D4"
        f_sz = 23
        seg_w = max(12.0, x1 - x0 - 6)
        if K.font(f_sz, "s" if is_act else "p").getlength(ch) > seg_w:
            f_sz = 18
        _lbl(im, ch, (x0 + x1) / 2.0, 1063, f_sz, lbl_col, "mm", "s" if is_act else "p")

    K.put(im, K.chibi(int(t_s * 8) % 4), max(38, min(px, W - 38)), BOT_Y, "mb")


# ---------------------------------------------------------------------------
# Clip resolution (exact v11 assets, pre-cut replays and extended duels)
# ---------------------------------------------------------------------------
def _clip_path(name: str) -> Path | None:
    if name in NEW_CLIPS:
        target = NEW_CLIPS[name]
        return target if target.is_file() else None
    # Prefer existing extended duels
    for folder in (CLIPS_DIR, REFS_DIR):
        cand_full = folder / f"{name}_full.mp4"
        if cand_full.is_file():
            return cand_full
    for folder in (CLIPS_DIR, REFS_DIR):
        cand = folder / f"{name}.mp4"
        if cand.is_file():
            return cand
    return None


def probe_duration_s(path: Path) -> float:
    out = sp.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


class ClipReader:
    def __init__(self, path: Path):
        self.path = path
        self.c = av.open(str(path))
        self.s = self.c.streams.video[0]
        self.s.thread_type = "SLICE"
        self.it = None
        self.n = -1
        self.p: I.Image | None = None
        dur = float(self.s.duration * self.s.time_base) if self.s.duration else float(self.c.duration / 1e6)
        self.dur_s = dur
        self.max_frame = max(0, int(round(dur * FPS)) - 2)

    def get(self, idx: int) -> I.Image:
        fi = max(0, min(self.max_frame, int(idx)))
        if fi == self.n and self.p is not None:
            return self.p.copy()
        if self.it is None or fi < self.n or fi > self.n + 24:
            target = max(0, int(max(0.0, (fi - 2) / FPS) / self.s.time_base))
            self.c.seek(target, stream=self.s)
            self.it = self.c.decode(self.s)
        decoded = None
        for frame in self.it:
            fn = round(float(frame.time) * FPS) if frame.time is not None else fi
            self.n = fn
            decoded = frame
            if fn >= fi:
                break
        last = decoded.to_image() if decoded is not None else self.p
        if last is not None and last.size != (W, H):
            last = last.resize((W, H), I.Resampling.BILINEAR)
        if last is None:
            return I.new("RGB", (W, H), (16, 24, 41))
        self.p = last
        return self.p.copy()

    def close(self):
        try:
            self.c.close()
        except Exception:
            pass


CLIP_CACHE: dict[str, ClipReader] = {}


def get_clip(name: str, fallback: str = "") -> ClipReader:
    if name not in CLIP_CACHE:
        p = _clip_path(name)
        if p is None and fallback:
            p = _clip_path(fallback)
        if p is None:
            raise FileNotFoundError(f"Missing clip MP4: {name}.mp4")
        CLIP_CACHE[name] = ClipReader(p)
    return CLIP_CACHE[name]


def release_other_clips(keep: set[str]) -> None:
    for k in list(CLIP_CACHE.keys()):
        if k not in keep:
            CLIP_CACHE[k].close()
            del CLIP_CACHE[k]


def frame_in_viewport(raw: I.Image, zoom: float = 1.0, fx: float = 960.0, fy: float = 540.0) -> I.Image:
    if zoom <= 1.001:
        return raw.copy()
    cw = W / zoom
    ch = H / zoom
    x0 = max(0.0, min(W - cw, fx - cw / 2.0))
    y0 = max(0.0, min(H - ch, fy - ch / 2.0))
    return raw.resize((W, H), I.Resampling.BILINEAR, (x0, y0, x0 + cw, y0 + ch))


@K.cache(2)
def replay_mask(w: int, h: int) -> I.Image:
    mask = I.new("L", (w, h))
    D.Draw(mask).rounded_rectangle((0, 0, w-1, h-1), 20, fill=255)
    return mask


def replay_geometry(side_board=False):
    # Same 93.3% width with or without the floating ranking.
    return (64,16,1792,1008)


@K.cache(1)
def _glass():
    x,y,w,h=replay_geometry()
    plate=I.new("RGBA",(W,H))
    d=D.Draw(plate)
    for off,col in ((11,(5,9,16,105)),(7,(164,177,193,235)),(5,(20,26,38,255))):
        d.rounded_rectangle((x-off,y-off,x+w-1+off,y+h-1+off),31+off,fill=col)
    # Thin bevel, no broadcast hardware or ornamental labels.
    d.line((x+34,y-7,x+w-34,y-7),fill=(240,244,255,205),width=1)
    return plate


@K.cache(1)
def _bokeh_feather_mask(w: int, band_h: int, ramp_h: int) -> I.Image:
    """Vertical linear feather mask: 0 at top -> 255 at ramp_h -> 255 at bottom."""
    m = I.new("L", (w, band_h), 255)
    d = D.Draw(m)
    for y in range(min(ramp_h, band_h)):
        a = int(round(255 * (y / max(1, ramp_h - 1)) ** 1.15))
        d.line((0, y, w, y), fill=a)
    return m


@K.cache(1)
def _soft_bottom_shade(w: int, sh_h: int = 58) -> I.Image:
    """Very subtle transparent gradient at the bottom edge so borderless white subtitles pop."""
    ov = I.new("RGBA", (w, sh_h), (0, 0, 0, 0))
    d = D.Draw(ov)
    for y in range(sh_h):
        t = y / max(1, sh_h - 1)
        d.line((0, y, w, y), fill=(8, 12, 20, int(round(48 * (t ** 1.4)))))
    return ov


def ref_frame_in_viewport(raw,has_side_board=False,actor="none"):
    x,y,w,h=replay_geometry()
    assert w*9==h*16
    # Blur the source into the margins only. The video and its own HUD stay sharp.
    small=raw.resize((80,45),I.Resampling.BILINEAR).filter(Fl.GaussianBlur(5))
    small=I.blend(small,I.new("RGB",small.size,(14,23,38)),.53)
    bg=small.resize((W,H),I.Resampling.BILINEAR)
    plate=_glass()
    bg.paste(plate,(0,0),plate)
    tv=raw.resize((w,h),I.Resampling.LANCZOS)

    # Seamless live-background feathered bokeh erasure over original burned-in subtitle & thin footer (no black bar!)
    src_top = round(790 * h / H)
    src_bot = round(872 * h / H)
    dst_top = round(872 * h / H)
    paste_y = max(0, dst_top - 26)
    band_h = h - paste_y
    strip = tv.crop((0, src_top, w, src_bot)).transpose(I.Transpose.FLIP_TOP_BOTTOM)
    bokeh = strip.resize((w, band_h), I.Resampling.BILINEAR).filter(Fl.GaussianBlur(radius=18))
    tv.paste(bokeh, (0, paste_y), _bokeh_feather_mask(w, band_h, 44))
    tv.paste(_soft_bottom_shade(w, 58), (0, h - 58), _soft_bottom_shade(w, 58))

    # Compact sleek frosted replay tag (avoids subtitle, sprite, and side board)
    badge = _tag("原赛回放 · EP10", 26)
    if actor == "left" and has_side_board:
        bx, by = w - badge.width - 26, 20
    elif actor == "left":
        bx, by = w - badge.width - 26, h - badge.height - 20
    else:
        bx, by = 26, h - badge.height - 20
    tv.paste(badge, (bx, by), badge)
    bg.paste(tv,(x,y),replay_mask(w,h))
    return bg


def subtitle_y(sh):
    if sh.kind == "qr_outro":
        return 974
    return 927 if sh.clip.startswith("ref_") else 925


def eval_zoom_curve(curve: list[tuple[float, float, float, float]] | None, lt: float) -> tuple[float, float, float]:
    if not curve:
        return (1.0, 960.0, 540.0)
    if lt <= curve[0][0]:
        return curve[0][1], curve[0][2], curve[0][3]
    for i in range(len(curve) - 1):
        t0, z0, x0, y0 = curve[i]
        t1, z1, x1, y1 = curve[i + 1]
        if lt <= t1:
            u = K.ease_io((lt - t0) / max(1e-4, t1 - t0))
            return (z0 + (z1 - z0) * u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
    return curve[-1][1], curve[-1][2], curve[-1][3]


@K.cache(1)
def invite_card():
    """完整呈现商汤小浣熊邀请海报（1254×1254 原图不裁切），放大居中 + 商汤红描边。"""
    pw, ph = 808, 808
    inner = 792
    pad = (pw - inner) // 2
    card = I.new("RGBA", (pw + 12, ph + 14), (0, 0, 0, 0))
    d = D.Draw(card)
    d.rounded_rectangle((4, 8, pw + 6, ph + 10), 32, fill=(3, 7, 15, 118))
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 32, fill=SURFACE + (242,), outline=BRAND_FILL + (225,), width=3)
    with I.open(ASSETS / "raccoon-invitation.png") as source:
        poster = source.convert("RGBA").resize((inner, inner), I.Resampling.LANCZOS)
    mask = I.new("L", (inner, inner), 0)
    D.Draw(mask).rounded_rectangle((0, 0, inner - 1, inner - 1), 28, fill=255)
    card.paste(poster, (pad, pad), mask)
    return card


@K.cache(1)
def multi_model_banner():
    """L43 海报正上方极简毛玻璃多模型支持提示条，各模型名称按对应角色主题色着色。"""
    parts = [
        ("支持多模型：", "#E8EEF8", "p"),
        ("SenseNova", "#FF4E66", "s"),
        (" · ", "#94A3B8", "p"),
        ("DeepSeek", "#4DA3FF", "s"),
        (" · ", "#94A3B8", "p"),
        ("Kimi", "#FFFFFF", "s"),
        (" · ", "#94A3B8", "p"),
        ("MiniMax", "#FF9F43", "s"),
        (" 等最新模型", "#CBD5E1", "p"),
    ]
    sz = 27
    tw = sum(K.font(sz, st).getlength(tx) for tx, _, st in parts)
    pad_x = 28
    w = min(840, round(tw + pad_x * 2))
    if tw + pad_x * 2 > w:
        sz = 24
        tw = sum(K.font(sz, st).getlength(tx) for tx, _, st in parts)
        w = min(840, round(tw + pad_x * 2))
    h = 74
    card, d = _panel(w, h, 20)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 20, outline=BRAND_FILL + (215,), width=2)
    # Accent left pip matching SenseTime Red
    d.rounded_rectangle((12, 22, 16, h - 22), 2, fill=BRAND_FILL + (255,))
    cur_x = (w - tw) / 2.0 + 4
    cy = h / 2.0
    for tx, col, st in parts:
        f = K.font(sz, st)
        d.text((cur_x, cy), tx, font=f, fill=col, anchor="lm")
        cur_x += f.getlength(tx)
    return card


@K.cache(48)
def sticker_art(rel_path: str, h: int) -> I.Image:
    full_p = ROOT / rel_path
    a = I.open(full_p).convert("RGBA")
    bb = a.getbbox()
    if bb:
        a = a.crop(bb)
    sc = h / max(1, a.height)
    a = a.resize((max(2, round(a.width * sc)), h), I.Resampling.LANCZOS)
    pad = 22
    b = I.new("RGBA", (a.width + pad * 2, a.height + pad * 2), (0, 0, 0, 0))
    m = I.new("L", b.size, 0)
    m.paste(a.getchannel("A"), (pad + 2, pad + 6))
    b.paste((5, 8, 25, 168), mask=m.filter(Fl.GaussianBlur(9)))
    halo = m.filter(Fl.GaussianBlur(1.5)).point(lambda x: min(215, int(x * 3.0)))
    rim = I.new("RGBA", b.size, (0, 0, 0, 0))
    rim.paste((255, 255, 255, 220), (0, 0), halo)
    b.alpha_composite(rim, (-1, -3))
    b.alpha_composite(a, (pad, pad))
    return b


def actor_height(sg):
    return {"L02":650, "L08a":550, "L43":950, "L23":586, "L07":574, "L32":604}.get(sg["id"],560)


def actor_extent(sg):
    if not sg["sprite"]:return 0
    art=sticker_art(sg["sprite"],actor_height(sg))
    return max(256,art.width/2+7)+art.width*.51


def draw_actor(im: I.Image, sprite_rel: str, side: str, age_s: float, h: int = 440, bottom_y: int = BOT_Y) -> None:
    if not sprite_rel or side == "none":
        return
    a = sticker_art(sprite_rel, h)
    direction = 1 if side == "right" else -1
    edge = max(256, a.width/2 + 7)
    cx = W-edge if direction > 0 else edge
    ease = 1.0 - (1.0-K.clamp(age_s/0.27))**3
    breath = (1.0 + math.sin(2.7*age_s))*0.5
    # Anchor the artwork itself, excluding transparent padding. Never sink below the track.
    K.put(im, a, cx+direction*46*(1-ease), bottom_y+18,
          "mb", scale=0.965+0.035*ease+0.009*breath, opacity=ease)


# ---------------------------------------------------------------------------
# V11 Shot Specification (57 Lines, 100% Live Gameplay, Zero Full-Screen PPT)
# ---------------------------------------------------------------------------
@dataclass
class Shot:
    kind: str  # "clip", "split", "still_zoom", "qwen_t10", "teaser_cut", "qr_outro"
    clip: str = ""
    clip2: str = ""
    t_in: float = 0.0
    inherit: bool = False
    speed: float = 1.0
    fit_clip: bool = False  # If True, map slot smoothly across available clip length
    top_strip: str = ""
    corner_tag: str = ""
    corner_side: str = "left"
    side_board: str = ""
    hud: dict | None = None
    zoom_curve: list[tuple[float, float, float, float]] | None = None
    extra: dict = field(default_factory=dict)


def build_shots() -> dict[str, Shot]:
    shots = {
        # 01 开场
        "L01": Shot(
            "clip", "l5_bomber_selfwipe", t_in=1.0,
            corner_tag="开场不到 10 秒 · 自爆团灭", corner_side="left",
            extra={"t_end": 9.6},
        ),
        "L02": Shot(
            "still_zoom", "l5_bomber_selfwipe", t_in=9.6,
            extra={"z0": 1.02, "z1": 1.24, "f0": (960, 500), "f1": (960, 340)},
        ),
        "L03": Shot(
            "clip", "duel_sn_deepseek_sakura", t_in=14.0, fit_clip=True,
            corner_tag="10号 · SenseNova 6.9 Flash", corner_side="right",
        ),
        "L04": Shot("clip", "duel_sn_deepseek_sakura", inherit=True, fit_clip=True),

        # 02 规则 (TV回放框 · 原比例 · 1.0x 原速)
        "L05a": Shot(
            "clip", "ref_tabs_intro", t_in=0.0, speed=1.0,
        ),
        "L05b": Shot(
            "clip", "ref_tabs_intro", t_in=5.0, speed=1.0,
            hud={"delay": 0.4, "side": "right", "y0": HUD_TOP, "w": 360, "title": "计分权重 · 545 场", "big": "闯关 60%", "col": SKY, "rows": [("对抗 40%（单挑 + 混战）", CREAM), ("花得越少分越高", GOLD)]},
        ),
        "L06": Shot(
            "clip", "ref_flash_votes", t_in=0.0, speed=1.0,
            hud={"delay": 0.5, "side": "left", "y0": HUD_TOP, "w": 390, "title": "赛前原赛九家互投", "big": "9 票全投 Flash", "col": ORANGE, "rows": [("DeepSeek + 文心包揽全票", CREAM)]},
        ),
        "L07": Shot("clip", "ref_flash_votes", t_in=5.5, speed=1.0),

        # 03 考场 (L1-L4 正式版 2×2 四等分从 0s 起同步实机 · 1.0x 原速)
        "L08a": Shot(
            "quad", "l1_formal_full", t_in=0.0, speed=1.0,
            hud={"delay": 0.2, "side": "right", "y0": HUD_TOP, "w": 460, "title": "传统艺能 · 考场快表", "big": "16 → 87 分钟", "col": PINK, "rows": [("自己吓自己 4 回 · 剩 36 分钟交卷", GOLD), ("造桥早交 50 分钟 → 本期再犯", CREAM)]},
            extra={"quad_clips": ("l1_formal_full", "l2_formal_full", "l3_formal_start", "l4_formal_start")},
        ),
        "L09": Shot(
            "quad", "l1_formal_full", inherit=True, speed=1.0,
            extra={"quad_clips": ("l1_formal_full", "l2_formal_full", "l3_formal_start", "l4_formal_start")},
        ),

        # 04 闯关（L1+L2 同屏 · 1.0x 原生 30fps；L2 右屏炸桥后平滑右移至蓝方与蓝旗）
        "L10a": Shot(
            "split", "l1_formal_full", "l2_formal_bridge_blue", t_in=11.0,
            extra={"split_phase": 0},
        ),
        "L10b": Shot(
            "split", "l1_formal_full", "l2_formal_bridge_blue", inherit=True,
            extra={"split_phase": 1},
        ),
        "L11a": Shot(
            "clip", "l3_cav_catapults", t_in=1.0, fit_clip=True,
            corner_tag="L3 拔炮台 · 盾兵绕后试阵", corner_side="left",
        ),
        "L11b": Shot(
            "clip", "l3_cav_stuck", t_in=0.0, fit_clip=True,
            corner_tag="L3 西侧碎石坡 · 卡坡打转", corner_side="left",
            zoom_curve=[(0.0, 1.0, 960, 540), (1.4, 1.24, 620, 560), (6.0, 1.24, 620, 560)],
            hud={"delay": 1.0, "side": "right", "y0": HUD_TOP, "w": 360, "title": "骑兵卡坡", "big": "150 秒超时", "col": RED, "rows": [("爬不上去 · 0 分", RED)]},
        ),
        "L12": Shot(
            "clip", "l3_formal", t_in=0.0, fit_clip=True,
            corner_tag="L3 正式版 · 全步兵", corner_side="left",
            hud={"delay": 2.2, "side": "right", "y0": HUD_TOP, "w": 360, "title": "L3 正式", "big": "141.7 秒力竭", "col": RED, "rows": [("坡顶剩 14 敌 · 0 分", RED)]},
        ),
        "L13": Shot(
            "clip", LORD, t_in=0.0,
            corner_tag="L4 一线天 · 护送主帅", corner_side="left",
            extra={"second_clip": "l4_formal_snowball", "switch_at": 6.2},
        ),
        "L14": Shot(
            "clip", "l4_formal_end_lord", t_in=0.5, fit_clip=True,
            corner_tag="L4 正式残局", corner_side="left",
            hud={"delay": 1.2, "side": "right", "y0": HUD_TOP, "w": 360, "title": "主帅血条归零", "big": "68.4 秒阵亡", "col": RED, "rows": [("谷口剩 9 敌 · 0 分", RED)]},
        ),
        "L15a": Shot(
            "clip", "l5_formal", t_in=0.0, fit_clip=True,
            corner_tag="L5 镇山兽 · 14 枪 6 盾", corner_side="left",
        ),
        "L15b": Shot(
            "clip", "l5_formal_end", t_in=0.5,
            corner_tag="L5 镇山兽 · 残局", corner_side="left",
            hud={"delay": 0.3, "side": "right", "y0": HUD_TOP, "w": 370, "title": "镇山兽血量", "big": "-2670 血", "col": RED, "hp_bar": {"start": 1.0, "end": 1330 / 4000, "dur": 4.8}, "rows": [("36.8 秒团灭 · 剩 1330 血", RED)]},
            extra={"t_end": 8.0},
        ),
        "L16": Shot(
            "clip", "l5_formal", t_in=0.0, speed=1.0,
            side_board="levels",
        ),

        # 05 单挑（主菜 · 44% · >=1.0x 流畅原速无重复）
        "L17a": Shot(
            "clip", "duel_sn_deepseek_sakura", t_in=0.0, speed=2.0, fit_clip=True,
            corner_tag="单挑 · 90 秒 / 1000 预算", corner_side="left",
            hud={"delay": 0.6, "side": "left", "y0": HUD_TOP, "w": 420, "title": "全场人数最少阵", "big": "2 巨人 + 8 弓", "col": GOLD, "rows": [("仅花 940 块 · 留 60 不花", MINT)]},
        ),
        "L17b": Shot(
            "clip", "duel_sn_deepseek_sakura", inherit=True, speed=2.0, fit_clip=True,
            corner_tag="单挑 · 留 60 块不花", corner_side="left",
            hud={"delay": 0.0, "side": "left", "y0": HUD_TOP, "w": 420, "title": "自测补 2 把弓", "big": "90% → 80%", "col": ORANGE, "rows": [("陪练胜率反降 · 索性不买", CREAM)]},
        ),
        "L18": Shot(
            "clip", "duel_sn_deepseek_sakura", inherit=True, speed=2.0, fit_clip=True,
            corner_tag="完整对局 · vs DeepSeek（4:0）", corner_side="right",
        ),
        "L19": Shot(
            "clip", "duel_sn_deepseek_sakura", inherit=True, speed=2.0, fit_clip=True,
            hud={"delay": 0.2, "side": "right", "y0": HUD_TOP, "w": 430, "title": "对阵五家国产战绩", "big": "20 : 0 全胜", "col": GOLD, "rows": [("DeepSeek / 千问 / Kimi", MINT), ("豆包 / 文心 · 全 4:0", MINT)]},
        ),
        "L20": Shot(
            "clip", "duel_sn_qwen_sakura", t_in=0.0, speed=1.0,
            corner_tag="焦点完整局 · SenseNova（940）vs 千问（1000）", corner_side="left",
        ),
        "L21a": Shot(
            "qwen_t10", "duel_sn_qwen_sakura", t_in=10.0,
            extra={"phase": 0},
        ),
        "L21b": Shot(
            "qwen_t10", "duel_sn_qwen_sakura", t_in=10.0,
            corner_tag="29 秒清场 · 后排原地齐射", corner_side="left",
            extra={"phase": 1},
        ),
        "L22": Shot(
            "clip", "duel_sn_qwen_river_full", t_in=8.0, speed=1.35, fit_clip=True,
            corner_tag="河心洲 · 全场射箭数对比", corner_side="left",
            hud={"delay": 0.6, "side": "right", "y0": HUD_TOP, "w": 420, "title": "河心洲射箭数", "big": "145 vs 15 箭", "col": PINK, "rows": [("SenseNova 守后排 · 9.7× 火力", GOLD), ("千问忙着跑位抢圈", SKY)]},
        ),
        "L23": Shot("clip", "duel_sn_qwen_river_full", inherit=True, speed=1.35, fit_clip=True),
        "L24": Shot("clip", "duel_sn_qwen_river_full", inherit=True, speed=1.35, fit_clip=True),
        "L25a": Shot(
            "clip", "duel_sn_hydrogen_river", t_in=6.0, speed=1.55, fit_clip=False,
            corner_tag="河心洲硬仗 · vs Gemini Hydrogen", corner_side="left",
        ),
        "L25b": Shot(
            "clip", "duel_sn_hydrogen_river", inherit=True, speed=1.55, fit_clip=False,
            hud={"delay": 0.3, "side": "right", "y0": HUD_TOP, "w": 390, "title": "vs Gemini 姐妹", "big": "3 胜 1 平", "col": MINT, "rows": [("vs Hydrogen 2:2 平", SKY), ("vs Carbon 1-1-2", ORANGE)]},
        ),
        "L26": Shot("clip", "duel_sn_hydrogen_river", inherit=True, speed=1.55, fit_clip=False),
        "L27a": Shot(
            "clip", "duel_sn_hydrogen_river", inherit=True, speed=1.55, fit_clip=False,
            hud={"delay": 0.2, "side": "right", "y0": HUD_TOP, "w": 440, "title": "姐妹丢分账本", "big": "中下游失手", "col": ORANGE, "rows": [("Hydrogen 负千问 ×2", SKY), ("Carbon 负 DS ×2 · 文心 ×1", ORANGE)]},
        ),
        "L27b": Shot(
            "clip", "duel_sn_hydrogen_river", inherit=True, speed=1.55, fit_clip=False,
            hud={"delay": 0.0, "side": "right", "y0": HUD_TOP, "w": 440, "title": "SenseNova 稳扎稳打", "big": "对国产 20:0", "col": GOLD, "rows": [("一把没丢 · 积分压过双子", MINT)]},
        ),
        "L28a": Shot(
            "clip", "ref_sol_28archers", t_in=0.0, speed=1.0,
            corner_tag="顶流撞墙 · vs Sol（0:4）/ Fable（0:4）", corner_side="left",
        ),
        "L28b": Shot(
            "clip", "ref_sol_28archers", inherit=True, speed=1.0,
            corner_tag="Sol · 28 弓半圆火力网", corner_side="left",
        ),
        "L29": Shot(
            "clip", "ref_sol_28archers", t_in=7.0, speed=1.0,
            side_board="duel_climb",
        ),

        # 06 混战 (melee_sn_tide_full · 1.0x 原速不重复)
        "L30a": Shot(
            "clip", "melee_sn_tide_full", t_in=0.0, speed=1.0,
            corner_tag="四人混战 · 20 秒涨水踩水淘汰", corner_side="left",
        ),
        "L30b": Shot(
            "clip", "melee_sn_tide_full", inherit=True, speed=1.0,
            corner_tag="四人混战 · 504 场", corner_side="left",
            hud={"delay": 0.5, "side": "right", "y0": HUD_TOP, "w": 380, "title": "混战结算", "big": "22.2 分 · 第 7", "col": PINK, "rows": [("陪练无巨人 · 实战露馅", CREAM)]},
        ),
        "L31": Shot(
            "clip", "melee_sn_tide_full", inherit=True, speed=1.0,
            hud={"delay": 0.2, "side": "right", "y0": HUD_TOP, "w": 440, "title": "混战分水岭", "big": "前 6 全带巨人", "col": MINT, "rows": [("350 块巨人抗圈肉搏", MINT), ("7–9 无巨人：SN / 文心 / 豆包", ORANGE)]},
        ),
        "L32": Shot("clip", "ref_doubao_drown", t_in=3.8, speed=1.0),
        "L33": Shot(
            "clip", "ref_kimi_giant_drown", t_in=0.0, speed=1.0,
            hud={"delay": 0.3, "side": "left", "y0": HUD_TOP, "w": 390, "title": "Kimi · 混战垫底", "big": "11.4 分（#10）", "col": RED, "rows": [("巨人追人跳水 · 少豆包 0.7", GOLD)]},
        ),

        # 07 总榜 (接续 melee_sn_tide_full · 1.0x 原速不重复)
        "L34": Shot(
            "clip", "melee_sn_tide_full", t_in=28.0, speed=1.0,
            side_board="total",
        ),

        # 08 番外（bonus1/bonus2 加长版 · >=1.0x 单调不重复）
        "L35a": Shot(
            "clip", "bonus1_l3_autochess_full", t_in=0.0, speed=1.12, fit_clip=True,
            corner_tag="番外一 · 自走棋试跑",
        ),
        "L35b": Shot(
            "clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True,
            corner_tag="番外一 · 自走棋试跑",
        ),
        "L36a": Shot(
            "clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True,
            corner_tag="中路平推 · 不绕后不卡坡", corner_side="left",
        ),
        "L36b": Shot(
            "clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True,
            hud={"delay": 0.3, "side": "left", "y0": HUD_TOP, "w": 440, "title": "L3 拔炮台 · 全歼通关", "big": "365 块（81.7 秒）", "col": MINT, "rows": [("比总冠军 Sol（385）再省 20", GOLD)]},
        ),
        "L37": Shot("clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True),
        "L38a": Shot(
            "clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True,
            side_board="bonus_insert",
            extra={"force_xfade": True},
        ),
        "L38b": Shot(
            "clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True,
            side_board="bonus_insert",
        ),
        "L39": Shot("clip", "bonus1_l3_autochess_full", inherit=True, speed=1.12, fit_clip=True),
        "L40a": Shot(
            "clip", "ref_carbon_clock", t_in=0.0, speed=1.0,
            corner_tag="番外二 · 47 年坏表", corner_side="left",
            hud={"delay": 1.2, "side": "right", "y0": HUD_TOP, "w": 390, "title": "试跑计时器抽风", "big": "跳出 47 年！", "col": RED, "rows": [("原赛 Carbon 曾现场重写表", CREAM)]},
        ),
        "L40b": Shot(
            "clip", "bonus2_l4_snowball_full", t_in=0.0, speed=1.25, fit_clip=True,
            corner_tag="番外二 · L4 一线天", corner_side="left",
            hud={"delay": 1.0, "side": "left", "y0": HUD_TOP, "w": 430, "title": "盾卫正面抗箭 + 四雪球", "big": "330 块 · 96 分", "col": MINT, "rows": [("干净清光第四关一线天", GOLD)]},
        ),
        "L41": Shot(
            "clip", "bonus2_l4_snowball_full", inherit=True, speed=1.25, fit_clip=True,
            side_board="ceiling",
        ),

        # 09 预告（零剧透足球 + 半透明二维码，L41→L42 柔和 0.70s 溶解过场）
        "L42": Shot(
            "teaser_cut", DAY, NIGHT,
            top_strip=TRAILER,
            extra={"xfade_s": 0.70},
        ),
        "L43": Shot(
            "qr_outro", NIGHT,
            top_strip=TRAILER,
        ),
    }
    for sh in shots.values():
        if sh.hud:
            y = 274 if sh.clip.startswith("ref_") else HUD_TOP
            if sh.corner_tag and sh.corner_side == sh.hud["side"]:
                y += 72
            sh.hud["y0"] = y
    return shots


def _est_dur_s(text: str, is_char: bool) -> float:
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z0-9]+", text)) * 2
    syl = max(4, zh + en)
    return round(syl / (5.1 if is_char else 5.45), 2)


def load_manifest_or_estimate(shots: dict[str, Shot], allow_estimate: bool = False) -> tuple[list[dict], bool]:
    mpath = BASE / "audio_manifest.json"
    lines = json.loads((BASE / "03_tts_lines.json").read_text(encoding="utf-8"))
    if mpath.is_file():
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
        if ([x["id"] for x in manifest] == list(shots) == [x["id"] for x in lines]
                and all(all(m.get(key) == v for key, v in line.items()) for m, line in zip(manifest, lines))
                and len({m["audio_mode"] for m in manifest}) == 1):
            return manifest, False
    if not allow_estimate:
        raise SystemExit(
            "audio_manifest.json 与 v11 台词不匹配！请先运行：\n"
            "  .venv/bin/python3 video_ep10/03_generate_tts_and_normalize.py --preview-edge-tts --no-whisper\n"
            "（或传 --allow-estimate 仅跑分镜质检/预演）"
        )
    rows = lines
    est = []
    for r in rows:
        is_char = r["speaker"] != "旁白"
        est.append({
            **r,
            "wav": "",
            "duration_ms": int(round(_est_dur_s(r["tts_text"], is_char) * 1000)),
            "audio_mode": "estimate_only",
        })
    return est, True


def build_timeline(manifest: list[dict], shots: dict[str, Shot]):
    ids_m = [x["id"] for x in manifest]
    if set(ids_m) != set(shots.keys()):
        raise ValueError(
            f"ShotSpec mismatch! missing={sorted(set(ids_m) - set(shots.keys()))}, extra={sorted(set(shots.keys()) - set(ids_m))}"
        )

    segs = []
    cur_f = 0
    ch_bounds: dict[str, list[float]] = {}
    clip_cursors: dict[str, float] = {}

    for m in manifest:
        lid = m["id"]
        sh = shots[lid]
        dur_s = float(m["duration_ms"]) / 1000.0
        pause_s = float(m.get("pause_after_ms", 120)) / 1000.0
        seg_frames = max(18, round((dur_s + pause_s) * FPS))
        st_f = cur_f
        ed_f = st_f + seg_frames
        cur_f = ed_f
        slot_s = seg_frames / float(FPS)

        t_start = sh.t_in
        if sh.clip:
            if sh.inherit:
                t_start = clip_cursors.get(sh.clip, 0.0)
            if sh.kind in ("clip", "split", "quad"):
                clip_cursors[sh.clip] = t_start + slot_s * sh.speed
            elif sh.kind == "qwen_t10":
                clip_cursors[sh.clip] = 28.8

        ch = m["chapter"]
        ch_bounds.setdefault(ch, [st_f / FPS, ed_f / FPS])[1] = ed_f / FPS

        tmp_sg = {**m, "shot": sh}
        sub_avail = _sub_avail_width(tmp_sg)
        chunks = safe_split_subtitles(m["display_text"], max_len=_sub_max_len_for_avail(sub_avail))
        total_w = sum(max(1.0, _sub_vlen(c)) for c in chunks)
        sub_spans = []
        acc = 0.0
        for ci, c in enumerate(chunks):
            cw = max(1.0, _sub_vlen(c)) / total_w
            cd = dur_s * cw if ci < len(chunks) - 1 else max(0.25, dur_s - acc)
            # Keep spoken phrasing as the timing reference for score captions.
            if lid == "L03":
                c = c.replace("五个四比零，二十场", "五个 4∶0，20 场")
            sub_spans.append((acc, acc + cd, c))
            acc += cd

        segs.append({
            **m,
            "shot": sh,
            "t_start": t_start,
            "dur_s": dur_s,
            "slot_s": slot_s,
            "st_f": st_f,
            "ed_f": ed_f,
            "st_s": st_f / FPS,
            "ed_s": ed_f / FPS,
            "sub_spans": sub_spans,
            "chain_t_in": sh.t_in,
            "chain_offset": 0.0,
            "chain_total": slot_s,
        })

    # Precompute contiguous inherit=True chains on the same clip so fit_clip maps monotonically without wrap-around
    i = 0
    while i < len(segs):
        sh_i: Shot = segs[i]["shot"]
        if sh_i.kind == "clip" and sh_i.clip:
            j = i + 1
            while j < len(segs):
                sh_j: Shot = segs[j]["shot"]
                if sh_j.kind == "clip" and sh_j.clip == sh_i.clip and sh_j.inherit:
                    j += 1
                else:
                    break
            tot_chain = sum(segs[k]["slot_s"] for k in range(i, j))
            acc_chain = 0.0
            for k in range(i, j):
                segs[k]["chain_t_in"] = sh_i.t_in
                segs[k]["chain_offset"] = acc_chain
                segs[k]["chain_total"] = tot_chain
                acc_chain += segs[k]["slot_s"]
            i = j
        else:
            i += 1

    total_frames = cur_f + round(1.8 * FPS)
    total_s = total_frames / float(FPS)
    ch_ranges = [(ch_bounds[c][0], ch_bounds[c][1], c) for c in CHAPTERS if c in ch_bounds]
    if ch_ranges:
        ch_ranges[-1] = (ch_ranges[-1][0], total_s, ch_ranges[-1][2])
    return segs, ch_ranges, total_s, total_frames


def preflight(segs: list[dict], is_estimate: bool = False) -> None:
    errs = []
    durs: dict[str, float] = {}
    total_s = sum(sg["slot_s"] for sg in segs)

    for sg in segs:
        sh: Shot = sg["shot"]
        if not is_estimate:
            wp = Path(sg["wav"])
            if not wp.is_file():
                errs.append(f"{sg['id']}: missing wav {wp}")
        if sg["id"] in ("L07", "L23"):
            expected = "Ernie/新画风_无语.png" if sg["id"] == "L07" else "Qwen/大小姐_无语.png"
            if sg["sprite"] != "art/guest_expressions/" + expected:
                errs.append(f"unexpected guest sprite for {sg['id']}")
        if sg["id"] == "L13" and sg["dur_s"] <= 6.2:
            errs.append("L13 does not leave time for the snowball shot")
        if sh.hud and sh.hud["y0"] < HUD_TOP:
            errs.append(f"{sg['id']}: HUD collision")
        if sg["sprite"] and not (ROOT / sg["sprite"]).is_file():
            errs.append(f"{sg['id']}: missing sprite {sg['sprite']}")

        # Subtitle integrity & width check (zero split book titles/quotes, zero overflow)
        avail = _sub_avail_width(sg)
        fill_c, stroke_c = SUB_STYLE.get(sg["speaker"], SUB_STYLE["旁白"])
        for _, _, txt in sg["sub_spans"]:
            for lo, hi in (("《", "》"), ("“", "”"), ("「", "」")):
                if txt.count(lo) != txt.count(hi):
                    errs.append(f"{sg['id']}: unbalanced quote {lo}{hi} in subtitle: {txt!r}")
            lbl = _outlined_sub_img(txt, 44, fill_c, stroke_c)
            if lbl.width > avail:
                errs.append(f"{sg['id']}: subtitle overflow ({lbl.width}px > {avail:.0f}px @44px): {txt!r}")

        for cn in (sh.clip, sh.clip2, sh.extra.get("second_clip", ""), *sh.extra.get("quad_clips", ())):
            if not cn:
                continue
            p = _clip_path(cn)
            if p is None:
                errs.append(f"{sg['id']}: missing clip {cn}.mp4")
                continue
            if cn not in durs:
                # Only the prepared ref_* excerpts are consumed at composition time.
                durs[cn] = 0 if cn.startswith("ref_") else probe_duration_s(p)
                if cn == LORD and durs[cn] < 6.2:
                    errs.append("short snow-valley closeup")

    if not (ASSETS / "raccoon-invitation.png").is_file():
        errs.append("missing assets/raccoon-invitation.png")

    if errs:
        print("PREFLIGHT FAILED:")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)

    mode_tag = "ESTIMATE" if is_estimate else "MANIFEST"
    print(f"PREFLIGHT PASS [{mode_tag}]: {len(segs)} lines, {len(durs)} clips, speech slots={total_s:.1f}s")


@K.cache(1)
def _l2_blue_setup_img() -> I.Image:
    return I.open(CLIPS_DIR / "l2_blue_setup.png").convert("RGB").resize((W, H), I.Resampling.LANCZOS)


def render_base_scene(sg: dict, lt: float) -> I.Image:
    sh: Shot = sg["shot"]
    is_ref = bool(sh.clip and sh.clip.startswith("ref_"))

    if sh.kind == "quad":
        q_names = sh.extra["quad_clips"]
        q_labels = ("L1 草甸", "L2 断龙桥", "L3 拔炮台", "L4 一线天")
        q_pos = ((0, 0), (960, 0), (0, 540), (960, 540))
        q_tag_pos = ((14, 480), (974, 480), (14, 554), (974, 554))
        im = I.new("RGB", (W, H), (10, 16, 30))
        for qn, (qx, qy), ql, (tx, ty) in zip(q_names, q_pos, q_labels, q_tag_pos):
            cr_q = get_clip(qn)
            qt = min(cr_q.dur_s - 0.1, sg["t_start"] + lt * sh.speed)
            tile = cr_q.get(round(qt * FPS)).resize((960, 540), I.Resampling.BILINEAR)
            im.paste(tile, (qx, qy))
            badge = _tag(ql, 22)
            K.put(im, badge, tx, ty, "lt")
        d = D.Draw(im, "RGBA")
        d.rectangle((958, 0, 962, H), fill=SURFACE)
        d.rectangle((0, 538, W, 542), fill=SURFACE)
    elif sh.kind == "split":
        cr1 = get_clip(sh.clip)
        cr2 = get_clip(sh.clip2)
        phase = int(sh.extra.get("split_phase", 0))
        if phase == 0:
            # Left L1 starts as enemy cavalry charge into the mud swamp (t=3.0s).
            t1 = min(cr1.dur_s - 0.1, 3.0 + lt * 1.0)
            f1 = cr1.get(round(t1 * FPS))
            c1 = f1.crop((480, 0, 1440, H))
            # Right L2: first show blue-side SenseNova formation (l2_blue_setup.png) with gentle pan,
            # then smoothly dissolve (0.25s) into red-side running onto the bridge at lt=7.72s.
            def _blue_crop(u_pan: float) -> I.Image:
                blue = _l2_blue_setup_img()
                cx = round(780 - 140 * K.ease_io(K.clamp(u_pan)))
                return blue.crop((cx, 0, cx + 960, H))

            if lt < 7.47:
                c2 = _blue_crop(lt / 7.72)
            elif lt < 7.72:
                b_im = _blue_crop(lt / 7.72)
                r_im = cr2.get(0).crop((480, 0, 1440, H))
                c2 = I.blend(b_im, r_im, K.ease_io((lt - 7.47) / 0.25))
            else:
                t2 = min(cr2.dur_s - 0.1, (lt - 7.72) * 1.0)
                c2 = cr2.get(round(t2 * FPS)).crop((480, 0, 1440, H))
        else:
            # Left L1 continues 1.0x; right L2 continues seamlessly from 1.63s -> hits 7.58s boom at lt=5.95s ONCE.
            t1 = min(cr1.dur_s - 0.1, 12.4 + lt * 1.0)
            t2 = min(cr2.dur_s - 0.1, 1.63 + lt * 1.0)
            f1 = cr1.get(round(t1 * FPS))
            f2 = cr2.get(round(t2 * FPS))
            c1 = f1.crop((480, 0, 1440, H))
            c2 = f2.crop((480, 0, 1440, H))
        im = I.new("RGB", (W, H), (10, 16, 30))
        im.paste(c1, (0, 0))
        im.paste(c2, (960, 0))
        d = D.Draw(im, "RGBA")
        d.rectangle((957, 0, 963, H), fill=SURFACE)
        _pill_inline(im, "L1 草甸  ·  450 块", 36, HUD_TOP, MINT, sz=32)
        _pill_inline(im, "L2 断龙桥  ·  435 块", 996, HUD_TOP, GOLD, sz=32)
        if phase == 1 and lt >= 5.95:
            _pill_inline(im, "7.58 秒炸桥  ·  22 人坠崖", 996, 754, PINK, sz=33)
    elif sh.kind == "still_zoom":
        cr = get_clip(sh.clip)
        u = K.ease_io(K.clamp(lt / max(0.3, sg["dur_s"])))
        z0, z1 = sh.extra["z0"], sh.extra["z1"]
        (fx0, fy0), (fx1, fy1) = sh.extra["f0"], sh.extra["f1"]
        zc = z0 + (z1 - z0) * u
        im = frame_in_viewport(cr.get(round(sh.t_in * FPS)), zoom=zc, fx=fx0 + (fx1 - fx0) * u, fy=fy0 + (fy1 - fy0) * u)
    elif sh.kind == "qwen_t10":
        cr = get_clip(sh.clip)
        phase = int(sh.extra.get("phase", 0))
        if phase == 0:
            # Gentle living push-in on t=10.0s freeze + red highlight ring & arrow
            z_q = 1.0 + 0.08 * K.ease_io(min(1.0, lt / 3.2))
            im = frame_in_viewport(cr.get(300), zoom=z_q, fx=960.0, fy=450.0)
            ring_u = K.pop(min(1.0, lt / 0.42))
            rw = 230 * (0.3 + 0.7 * ring_u)
            rh = 84 * (0.3 + 0.7 * ring_u)
            D.Draw(im).ellipse((960 - rw, 428 - rh, 960 + rw, 428 + rh), outline=RED, width=7)
            _pill_inline(im, "第 10 秒 · 千问弓手收弓前压", 730, 250, RED, sz=30)
        else:
            # Play from t=10s through 29s finish smoothly
            span = max(0.5, sg["slot_s"])
            src_t = 10.0 + (19.0 * min(1.0, lt / span))
            im = frame_in_viewport(cr.get(round(src_t * FPS)), zoom=1.0)
            _pill_inline(im, "29 秒清场 · 后排 8 弓零位移", 36, 720, MINT, sz=26)
    elif sh.kind == "teaser_cut":
        half = sg["slot_s"] / 2.0
        cr = get_clip(sh.clip if lt < half else sh.clip2)
        local_t = lt if lt < half else lt - half
        # Show daylight then floodlights; leave the last night frame for the outro.
        im = cr.get(round((cr.max_frame-4)*min(1.0, local_t / half)))
    elif sh.kind == "qr_outro":
        cr = get_clip(sh.clip)
        raw = cr.get(cr.max_frame - 4)
        im = I.blend(raw, I.new("RGB", (W, H), (8, 13, 24)), 0.58*K.ease(min(1.0, lt/0.35)))
        # Larger, more centered invite poster + color-coded multi-model glass pill above it.
        u = K.ease(min(1.0, lt / 0.35))
        dx = 60 * (1.0 - u)
        px, py = 856, 114
        card = invite_card()
        K.put(im, card, round(px + dx), py, "lt", opacity=u)
        mm_bar = multi_model_banner()
        K.put(im, mm_bar, round(px + dx + 808 / 2.0), 26, "mt", opacity=u)
    else:
        # Standard live 16:9 gameplay clip (with optional second_clip switch)
        use_clip = sh.clip
        use_lt = lt
        use_t0 = sg["t_start"]
        sw = float(sh.extra.get("switch_at", 0.0))
        if sw > 0 and lt >= sw and sh.extra.get("second_clip"):
            use_clip = sh.extra["second_clip"]
            use_lt = lt - sw
            use_t0 = 0.0
        cr = get_clip(use_clip)
        t_end_cap = sh.extra.get("t_end")
        if t_end_cap is not None and sw == 0:
            eff_end = min(cr.dur_s - 0.1, float(t_end_cap))
            src_t = use_t0 + max(0.0, eff_end - use_t0) * min(1.0, use_lt / max(0.2, sg["slot_s"]))
        elif sw and lt >= sw:
            # Use the full avalanche, never seek beyond the 6.2 s hero closeup.
            span_s = max(1/FPS, sg["slot_s"] - sw)
            src_t = min(cr.dur_s-0.1, use_lt * (cr.dur_s-0.1) / span_s)
        elif sh.fit_clip and sw == 0:
            avail = max(0.5, cr.dur_s - 0.15)
            c_t0 = min(avail - 0.2, float(sg.get("chain_t_in", use_t0)))
            c_off = float(sg.get("chain_offset", 0.0))
            c_tot = max(0.2, float(sg.get("chain_total", sg["slot_s"])))
            if c_t0 + c_tot * sh.speed > avail:
                src_t = c_t0 + (avail - c_t0) * min(1.0, (c_off + use_lt) / c_tot)
            else:
                src_t = min(avail, c_t0 + (c_off + use_lt) * sh.speed)
        else:
            src_t = min(cr.dur_s - 0.1, use_t0 + use_lt * sh.speed)
        raw = cr.get(round(src_t * FPS))
        if is_ref and not sh.zoom_curve:
            im = ref_frame_in_viewport(raw, has_side_board=bool(sh.side_board), actor=sg["side"] if sg["sprite"] else "none")
        else:
            zc, fx, fy = eval_zoom_curve(sh.zoom_curve, lt)
            im = frame_in_viewport(raw, zoom=zc, fx=fx, fy=fy)

    if sh.top_strip:
        K.put(im, soccer_banner(sh.top_strip), 36, 30, "lt")
    if sg["id"] in ("L01", "L03"):
        draw_opening(im, sg, lt)
    elif sh.corner_tag:
        draw_corner_tag(im, sh.corner_tag, BRAND_TEXT,
                        side=sh.corner_side, y0=HUD_TOP)
    if sh.hud:
        draw_side_hud(im, dict(sh.hud,pad=92) if is_ref else sh.hud,lt)
    if sh.side_board:
        draw_side_board(im, sh.side_board, 1.0 if sg["id"]=="L38b" else lt)

    # Character sprite (clean bottom cinema subtitle carries dialogue without verbatim bubble duplication)
    if sg["sprite"]:
        act_h = actor_height(sg)
        draw_actor(im, sg["sprite"], sg["side"], lt, act_h)

    return im


def render_frame_factory(segs: list[dict], ch_ranges: list[tuple[float, float, str]], total_s: float, total_frames: int):
    seg_cursor = [0]
    previous_base = [None]
    XFADE_S = 0.18

    def render_frame(fi: int) -> I.Image:
        t_s = fi / float(FPS)
        ci = seg_cursor[0]
        while ci < len(segs) - 1 and fi >= segs[ci]["ed_f"]:
            ci += 1
        while ci > 0 and fi < segs[ci]["st_f"]:
            ci -= 1
        seg_cursor[0] = ci
        sg = segs[ci]
        sh: Shot = sg["shot"]
        lt = (fi - sg["st_f"]) / float(FPS)

        if fi == sg["st_f"]:
            release_other_clips({c for c in (sh.clip, sh.clip2, sh.extra.get("second_clip"), *sh.extra.get("quad_clips", ())) if c})
        im = render_base_scene(sg, lt)
        if fi == sg["ed_f"] - 1:
            previous_base[0] = im.copy()
        prev = segs[ci-1] if ci else None
        xf_s = float(sh.extra.get("xfade_s", XFADE_S))
        if (prev and lt < xf_s and previous_base[0] is not None and
                (sh.extra.get("force_xfade") or prev["chapter"] != sg["chapter"] or prev["shot"].clip != sh.clip)):
            im = I.blend(previous_base[0], im, K.ease_io(lt / xf_s))

        # Cinema subtitle
        sub_txt = ""
        for a_s, b_s, c_txt in sg["sub_spans"]:
            if a_s <= lt < b_s:
                sub_txt = c_txt
                break
        if sub_txt:
            draw_sub_v9(
                im, sub_txt, sg["speaker"],
                y=subtitle_y(sh),
                actor_side=sg["side"] if sg["sprite"] else "none",
                has_side_board=bool(sh.side_board), actor_margin=actor_extent(sg),
            )

        draw_progress_bar_v9(im, t_s, ch_ranges, total_s)

        fade_frames = 23 if sg["id"] == "L03" else 30
        if fi >= total_frames - fade_frames:
            u_f = K.ease_io(K.clamp((fi - (total_frames - fade_frames)) / (fade_frames-5)))
            im = I.blend(im, I.new("RGB", (W, H), (0, 0, 0)), u_f)
        return im

    return render_frame


def build_audio_mix(segs: list[dict], total_s: float, out_f32: Path) -> None:
    n_tot = K._H(total_s)
    vo = np.zeros((n_tot, 2), dtype=np.float32)
    sfx_bus = np.zeros((n_tot, 2), dtype=np.float32)
    bgm_bus = np.zeros((n_tot, 2), dtype=np.float32)

    for sg in segs:
        arr = K.load_wav_mono_stereo(Path(sg["wav"]))
        i0 = K._H(sg["st_s"])
        i1 = min(n_tot, i0 + len(arr))
        vo[i0:i1] += arr[: i1 - i0]

    sfx_cache: dict[str, np.ndarray] = {}
    for sg in segs:
        sk = sg.get("sfx")
        if not sk or sk not in SFX_MAP:
            continue
        sp_file = ASSETS / "sfx" / SFX_MAP[sk]
        if not sp_file.is_file():
            continue
        if sk not in sfx_cache:
            sfx_cache[sk] = K._read_audio(sp_file)[: K._H(2.2)]
        sa = sfx_cache[sk] * K._gain(-16.0 if sk in ("pop", "ding") else -13.5)
        offset = {"L01": sg["slot_s"] * (8.6-1.0)/(9.6-1.0), "L10b": 5.98}.get(sg["id"], 0.0)
        i0 = K._H(sg["st_s"] + offset)
        i1 = min(n_tot, i0 + len(sa))
        sfx_bus[i0:i1] += sa[: i1 - i0]

    bgm_runs: list[tuple[str, float, float]] = []
    for sg in segs:
        bk = sg.get("bgm") or "main"
        if bgm_runs and bgm_runs[-1][0] == bk:
            bgm_runs[-1] = (bk, bgm_runs[-1][1], sg["ed_s"])
        else:
            bgm_runs.append((bk, sg["st_s"], sg["ed_s"]))
    bgm_runs[-1] = (bgm_runs[-1][0], bgm_runs[-1][1], total_s)

    xf = 3.2
    win = K._H(0.4)
    for ri, (bk, r0, r1) in enumerate(bgm_runs):
        fn = BGM_MAP.get(bk)
        if not fn:
            continue
        bp = ASSETS / "bgm" / fn
        if not bp.is_file():
            continue
        raw_b = K._read_audio(bp)
        s_ext = max(0.0, r0 - (xf / 2 if ri > 0 else 0.0))
        e_ext = min(total_s, r1 + (xf / 2 if ri < len(bgm_runs) - 1 else 0.0))
        need = K._H(e_ext - s_ext)
        if len(raw_b) < need:
            raw_b = np.tile(raw_b, ((need // len(raw_b)) + 1, 1))
        seg_b = raw_b[:need].copy()
        mono_sq = np.mean(seg_b * seg_b, axis=1)
        cs = np.cumsum(np.insert(mono_sq, 0, 0.0))
        idx_hi = np.minimum(len(mono_sq), np.arange(len(mono_sq)) + win // 2)
        idx_lo = np.maximum(0, np.arange(len(mono_sq)) - win // 2)
        rms = np.sqrt(np.maximum(1e-6, (cs[idx_hi] - cs[idx_lo]) / np.maximum(1, idx_hi - idx_lo)))
        seg_b *= np.clip(np.median(rms) / rms, 0.45, 2.0)[:, None]
        seg_b *= K._gain(-19.5) / float(np.sqrt(np.mean(seg_b * seg_b)) + 1e-8)
        seg_b = K._fade(seg_b, xf if ri > 0 else 0.6, xf if ri < len(bgm_runs) - 1 else 2.0)
        i0 = K._H(s_ext)
        i1 = min(n_tot, i0 + len(seg_b))
        bgm_bus[i0:i1] += seg_b[: i1 - i0]

    vo_env = np.max(np.abs(vo), axis=1)
    is_sp = (vo_env > 0.01).astype(np.float32)
    ks = K._H(0.18)
    cs_v = np.cumsum(np.insert(is_sp, 0, 0.0))
    lo = np.maximum(0, np.arange(n_tot) - ks // 2)
    hi = np.minimum(n_tot, np.arange(n_tot) + ks // 2)
    duck = 1.0 - 0.52 * ((cs_v[hi] - cs_v[lo]) / np.maximum(1, hi - lo))
    mix = np.clip(vo + sfx_bus + bgm_bus * duck[:, None], -0.98, 0.98).astype(np.float32)
    mix[-SR:] *= np.linspace(1, 0, SR, dtype=np.float32)[:, None]
    mix[-round(0.2*SR):] = 0
    mix.tofile(str(out_f32))


def render_style_sample(segs, ch_ranges, total_s):
    """Short look review. No TTS, original timeline writes, or additional QA frames."""
    shots = {sg["id"]:sg for sg in segs}
    # Representative caption excerpts, with reading time independent of the old speech track.
    cuts = [
        ("L03", 5.25, 3.7, ("连碰五家国产。", "五个 4∶0，20 场，一局没丢。")),
        ("L05a", .8, 4.2, ("规则沿用喵了个猫开源的", "《AI 算法对抗大赛》")),
        ("L05b", 0, 3.0, ("她一个人要打满 545 场", "闯关占 60%")),
        ("L07", 0, 2.9, ("往里坐吧", "头一回见垫底还给配同桌的。")),
        ("L10b", 4.43, 3.4, ("一箭点爆火药桶", "整段桥面连着敌军一起掉下悬崖")),
        ("L13", 1.9, 3.3, ("看那枚红发卡", "主帅就是咱们的十号插班生。")),
        ("L15b", 0, 4.1, ("长枪阵爆发很猛", "打掉 2670 血")),
        ("L23", .0, 3.8, ("多买两把弓，怎么也该……", "等会儿，谁让你们往前跑的！")),
        ("L29", 0, 3.7, ("36 场单挑，23 胜，1 平，12 负。", "65.3 分，压过两位 Gemini")),
        ("L34", 5.5, 3.6, ("正式版 31.1 分", "离第八名文心，就差 0.5 分。")),
        ("L42", 0, 5.8, ("下期《训练 AI 踢足球》", "SenseNova 一控二", "能跟自己打出个二过一吗？")),
        ("L43", 0, 6.3, ("扫屏幕上的二维码", "注册商汤小浣熊就送免费 Token。", "那……下期，来看我踢球吧。")),
    ]
    plan=[]
    for lid, start, length, captions in cuts:
        count=round(length*FPS)
        for local in range(count):
            plan.append((shots[lid],start+local/FPS,local,count,captions))
    n=len(plan)
    tail=[None]
    def frame(fi):
        sg,lt,i,count,caps=plan[fi]
        sh=sg["shot"]
        if i==0:
            release_other_clips({sh.clip,sh.clip2,sh.extra.get("second_clip")})
        im=render_base_scene(sg,lt)
        if i<5 and tail[0] is not None and sg["id"] not in ("L05b","L43"):
            im=I.blend(tail[0],im,K.ease_io((i+1)/5))
        if i==count-1:
            tail[0]=im.copy()
        readable=count-(33 if sg["id"]=="L43" else 0)
        if i<readable:
            txt=caps[i*len(caps)//readable]
            draw_sub_v9(im,txt,sg["speaker"],subtitle_y(sh),
                        sg["side"] if sg["sprite"] else "none",bool(sh.side_board),actor_extent(sg))
        draw_progress_bar_v9(im,sg["st_s"]+lt,ch_ranges,total_s)
        if fi>=n-28:
            im=I.blend(im,I.new("RGB",(W,H)),K.ease_io(K.clamp((fi-n+28)/24)))
        return im
    def mix(path):
        audio=K._read_audio(ASSETS/"bgm"/BGM_MAP["main"],dur_s=n/FPS)
        assert len(audio)>=K._H(n/FPS)
        K._fade(audio[:K._H(n/FPS)],.28,1.65).tofile(str(path))
    K.render_and_mux_mp4(frame,mix,n,n/FPS,[(0,n/FPS,"美术小样")],
                         OUT_DIR/"EP10_v11_style_sample.mp4",tmp_stem="ep10_v11_style_sample")


def main() -> None:
    ap = argparse.ArgumentParser(description="EP10 v11 合成")
    ap.add_argument("--preflight", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--render", action="store_true")
    mode.add_argument("--style-sample", action="store_true", help="跨章节美术短样，无配音")
    mode.add_argument("--opening-sample", action="store_true", help="只合成 Edge 开场 L01 至 L03，保留全片章节进度")
    ap.add_argument("--allow-estimate", action="store_true")
    args = ap.parse_args()
    if not (args.render or args.opening_sample or args.style_sample):
        args.preflight = True

    shots = build_shots()
    manifest, is_est = load_manifest_or_estimate(shots, allow_estimate=(args.allow_estimate or not (args.render or args.opening_sample or args.style_sample)))
    segs, ch_ranges, total_s, total_frames = build_timeline(manifest, shots)

    if args.style_sample:
        if is_est: raise SystemExit("需要完整的预览时间线")
        render_style_sample(segs, ch_ranges, total_s)
        return
    if args.opening_sample:
        if is_est or len(segs) != 57 or any(sg["audio_mode"] != "preview_edge_tts" for sg in segs):
            raise SystemExit("开场小样只使用经验证的 Edge 音频。")
        opening = segs[:3]
        if [sg["id"] for sg in opening] != ["L01", "L02", "L03"]:
            raise SystemExit("开场顺序已变，请检查。")
        if opening[0]["quote_tag"] != opening[0]["shot"].corner_tag:
            raise SystemExit("开场角标与台词表不一致。")
        preflight(opening)
        # Preserve full-length chapter geometry. Keep the fade after the last word.
        n = opening[-1]["ed_f"] + FPS
        duration = n / FPS
        K.render_and_mux_mp4(
            render_frame_fn=render_frame_factory(opening, ch_ranges, total_s, n),
            build_audio_fn=lambda p: build_audio_mix(opening, duration, p),
            total_frames=n, total_s=duration, chapters=[(0.0, duration, "开场")],
            out_mp4=OUT_DIR / "EP10_preview_v11_opening_modern_edge.mp4",
            tmp_stem="ep10_preview_v11_opening_art_edge",
        )
        return
    if args.preflight:
        preflight(segs, is_estimate=is_est)
    if args.render:
        if is_est:
            raise SystemExit("正式渲染需要有效 audio_manifest.json，请先运行 03_generate_tts_and_normalize.py。")
        preflight(segs, is_estimate=False)
        modes = {r.get("audio_mode") for r in manifest}
        if modes not in ({"preview_edge_tts"}, {"final_paid"}):
            raise SystemExit("Expected a single valid voice track mode.")
        is_final_paid = modes == {"final_paid"}
        out_mp4 = OUT_DIR / ("EP10_纸上谈兵_终版.mp4" if is_final_paid else "EP10_preview_edge.mp4")
        tl_csv = OUT_DIR / ("EP10_timeline.csv" if is_final_paid else "EP10_preview_timeline.csv")
        with tl_csv.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "chapter", "speaker", "start_s", "end_s", "dur_s", "kind", "clip", "side_board", "display_text", "clip2", "switch_s", "in_frame", "out_frame_exclusive", "audio_mode"])
            for sg in segs:
                sh: Shot = sg["shot"]
                other = sh.clip2 or sh.extra.get("second_clip", "")
                switch = sg["slot_s"]/2 if sh.kind == "teaser_cut" else sh.extra.get("switch_at")
                w.writerow([sg["id"], sg["chapter"], sg["speaker"], f"{sg['st_s']:.3f}", f"{(sg['ed_s'] if sg is not segs[-1] else total_s):.3f}", f"{sg['dur_s']:.3f}", sh.kind, sh.clip, sh.side_board, sg["display_text"],
                            other, f"{sg['st_s']+switch:.3f}" if switch else "",
                            sg["st_f"], sg["ed_f"] if sg is not segs[-1] else total_frames, sg["audio_mode"]])
        rf = render_frame_factory(segs, ch_ranges, total_s, total_frames)
        K.render_and_mux_mp4(
            render_frame_fn=rf,
            build_audio_fn=lambda p: build_audio_mix(segs, total_s, p),
            total_frames=total_frames,
            total_s=total_s,
            chapters=ch_ranges,
            out_mp4=out_mp4,
            tmp_stem="ep10_final_v11" if is_final_paid else "ep10_preview_v11",
        )


if __name__ == "__main__":
    main()
