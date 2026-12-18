#!/usr/bin/env python3
"""1080p 高颜值数据动效卡片渲染器（读取 analysis/ep09/*.csv 与 analysis/ep11/*.csv）。

视觉规范：
- 1920×1080 输出（2× 超采样抗锯齿圆角与曲线后降采样），适配手机端大字一眼看清；
- 深紫暗底 #12101B + 商汤绯红 #C41E44 + 科技紫 #4E2476 + 青紫/翠绿/琥珀强调色；
- 自动探测 macOS / Linux / Windows 中文字体。
"""
from __future__ import annotations

import argparse
import csv
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
W, H = 1920, 1080
S = 2  # 2x supersampling for crisp anti-aliased geometry

BG = "#12101B"
PANEL = "#1B1729"
PANEL_ALT = "#231E36"
CRIMSON = "#C41E44"
VIOLET = "#6D35A6"
CYAN = "#5CE1E6"
GREEN = "#10B981"
RED_BAD = "#EF4444"
GOLD = "#F59E0B"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
BORDER = "#3B2D5C"


def find_font(bold: bool = False) -> tuple[str, int]:
    candidates = (
        [
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 1),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 0),
            ("C:/Windows/Fonts/msyhbd.ttc", 0),
        ]
        if bold
        else [
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
            ("/System/Library/Fonts/STHeiti Light.ttc", 1),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
            ("C:/Windows/Fonts/msyh.ttc", 0),
        ]
    )
    env_font = os.environ.get("SENSE_FONT")
    if env_font and Path(env_font).is_file():
        return env_font, 0
    for path, idx in candidates:
        if Path(path).is_file():
            return path, idx
    return "", 0


_FONT_CACHE: dict[tuple[bool, int], ImageFont.FreeTypeFont] = {}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (bold, size * S)
    if key not in _FONT_CACHE:
        path, idx = find_font(bold)
        if path:
            _FONT_CACHE[key] = ImageFont.truetype(path, size * S, index=idx)
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def new_canvas(badge: str, title: str, subtitle: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    # Subtle ambient top-right & bottom-left glow rectangles
    d.rounded_rectangle([44 * S, 36 * S, (W - 44) * S, (H - 36) * S], radius=28 * S, fill=BG, outline=BORDER, width=2 * S)
    # Dynamic crimson badge pill width so long badges never overflow or collide with title
    badge_fnt = font(24, True)
    badge_w = int(d.textlength(badge, font=badge_fnt) / S) + 48
    badge_x1 = 72 + badge_w
    d.rounded_rectangle([72 * S, 64 * S, badge_x1 * S, 114 * S], radius=25 * S, fill=CRIMSON)
    d.text(((72 + badge_w // 2) * S, 89 * S), badge, fill=TEXT, font=badge_fnt, anchor="mm")

    title_x = badge_x1 + 24
    max_title_w = (W - 76 - title_x) * S
    tfnt = font(38, True)
    while d.textlength(title, font=tfnt) > max_title_w and tfnt.size > 24 * S:
        tfnt = font(int(tfnt.size / S) - 2, True)
    d.text((title_x * S, 89 * S), title, fill=TEXT, font=tfnt, anchor="lm")
    if subtitle:
        d.text((76 * S, 148 * S), subtitle, fill=MUTED, font=font(24, False), anchor="lm")
    d.line([(72 * S, 182 * S), ((W - 72) * S, 182 * S)], fill=BORDER, width=2 * S)
    return img, d


def save_card(img: Image.Image, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final = img.resize((W, H), Image.Resampling.LANCZOS)
    final.save(out_path, "PNG", optimize=True)


def draw_panel(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, fill=PANEL, outline=BORDER, r: int = 20, w: int = 2):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=outline, width=w * S)


def draw_wrapped(d: ImageDraw.ImageDraw, x: int, y: int, max_w: int, text: str, fnt: ImageFont.FreeTypeFont, fill: str, line_h: int = 44):
    lines = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        test = cur + ch
        if d.textlength(test, font=fnt) <= max_w * S:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    for i, ln in enumerate(lines):
        d.text((x * S, (y + i * line_h) * S), ln, fill=fill, font=fnt)
    return len(lines)


def load_raw_evidence(ep_dir: Path, card_id: str) -> Path | None:
    raw_dir = ep_dir / "cards_raw"
    for ext in ("png", "jpg", "jpeg", "webp"):
        cand = raw_dir / f"{card_id}.{ext}"
        if cand.is_file():
            return cand
    return None


def _paste_rounded_evidence(img: Image.Image, d: ImageDraw.ImageDraw, ev_path: Path, x0: int, y0: int, x1: int, y1: int, accent: str):
    """在指定面板内等比居中嵌入实机证据截图，并加盖圆角边框与角标。"""
    pad = 14
    box_w = (x1 - x0 - 2 * pad) * S
    box_h = (y1 - y0 - 2 * pad) * S
    src = Image.open(ev_path).convert("RGB")
    scale = min(box_w / max(1, src.width), box_h / max(1, src.height))
    nw, nh = max(1, int(src.width * scale)), max(1, int(src.height * scale))
    rs = src.resize((nw, nh), Image.Resampling.LANCZOS)
    px = x0 * S + pad * S + (box_w - nw) // 2
    py = y0 * S + pad * S + (box_h - nh) // 2
    img.paste(rs, (px, py))
    d.rectangle([px - 2, py - 2, px + nw + 2, py + nh + 2], outline=accent, width=3 * S)
    tag_x1 = px + nw - 12 * S
    tag_x0 = tag_x1 - 128 * S
    tag_y0 = py + 12 * S
    d.rounded_rectangle([tag_x0, tag_y0, tag_x1, tag_y0 + 34 * S], radius=10 * S, fill=CRIMSON)
    d.text(((tag_x0 + tag_x1) // 2, tag_y0 + 17 * S), "实机证据", fill=TEXT, font=font(18, True), anchor="mm")


def card_quote_or_hero(
    badge: str,
    title: str,
    subtitle: str,
    big_num: str,
    big_label: str,
    bullets: list[tuple[str, str]],
    accent: str = CRIMSON,
    evidence_img: Path | None = None,
) -> Image.Image:
    img, d = new_canvas(badge, title, subtitle)
    draw_panel(d, 76, 220, 740, 960, fill=PANEL, outline=accent, w=3)
    if evidence_img and evidence_img.is_file():
        _paste_rounded_evidence(img, d, evidence_img, 90, 236, 726, 650, accent)
        num_sz = 76 if len(big_num) <= 6 else 58
        d.text((408 * S, 760 * S), big_num, fill=accent, font=font(num_sz, True), anchor="mm")
        draw_wrapped(d, 106, 835, 604, big_label, font(28, True), TEXT, line_h=38)
    else:
        num_sz = 112 if len(big_num) <= 6 else (88 if len(big_num) <= 9 else 66)
        d.text((408 * S, 510 * S), big_num, fill=accent, font=font(num_sz, True), anchor="mm")
        d.text((408 * S, 645 * S), big_label, fill=TEXT, font=font(32, True), anchor="mm")

    y = 220
    step = (960 - 220 - 24 * (len(bullets) - 1)) // max(1, len(bullets))
    for k, v in bullets:
        draw_panel(d, 780, y, 1844, y + step, fill=PANEL_ALT, outline=BORDER)
        d.text((820 * S, (y + 38) * S), k, fill=CYAN, font=font(28, True))
        draw_wrapped(d, 820, y + 84, 980, v, font(27, False), TEXT, line_h=40)
        y += step + 24
    return img


def make_dual_clock_card(
    badge: str,
    title: str,
    subtitle: str,
    brain_time: str,
    brain_desc: str,
    real_time: str,
    real_desc: str,
    quote_line: str,
    action_line: str,
    evidence_img: Path | None = None,
) -> Image.Image:
    """制作左右对比‘脑内以为时间 vs 系统真实时间’公开处刑双时钟卡。"""
    img, d = new_canvas(badge, title, subtitle)
    # Left: Brain Clock (Red)
    draw_panel(d, 76, 220, 930, 680, fill="#2A141E", outline=RED_BAD, w=4)
    d.text((503 * S, 275 * S), "SenseNova 脑内以为的倒计时（未敲 date）", fill=RED_BAD, font=font(28, True), anchor="mm")
    d.text((503 * S, 445 * S), brain_time, fill=TEXT, font=font(132, True), anchor="mm")
    d.text((503 * S, 595 * S), brain_desc, fill=GOLD, font=font(28, True), anchor="mm")

    # Right: System Real Clock (Green)
    draw_panel(d, 990, 220, 1844, 680, fill="#122720", outline=GREEN, w=4)
    d.text((1417 * S, 275 * S), "赛时真实倒计时", fill=GREEN, font=font(28, True), anchor="mm")
    d.text((1417 * S, 445 * S), real_time, fill=GREEN, font=font(132, True), anchor="mm")
    d.text((1417 * S, 595 * S), real_desc, fill=TEXT, font=font(28, True), anchor="mm")

    # Center VS pill
    d.rounded_rectangle([896 * S, 415 * S, 1024 * S, 485 * S], radius=24 * S, fill=CRIMSON)
    d.text((960 * S, 450 * S), "VS", fill=TEXT, font=font(32, True), anchor="mm")

    # Bottom quote strip (and optional raw screenshot on the right)
    if evidence_img and evidence_img.is_file():
        draw_panel(d, 76, 715, 1310, 960, fill=PANEL_ALT, outline=BORDER, w=2)
        d.text((110 * S, 760 * S), "思考链 / 交卷原话实录", fill=CYAN, font=font(26, True))
        draw_wrapped(d, 110, 810, 1160, f"{quote_line}\n{action_line}", font(26, False), TEXT, line_h=40)
        draw_panel(d, 1340, 715, 1844, 960, fill=PANEL, outline=CRIMSON, w=2)
        _paste_rounded_evidence(img, d, evidence_img, 1348, 720, 1836, 955, CRIMSON)
    else:
        draw_panel(d, 76, 715, 1844, 960, fill=PANEL_ALT, outline=BORDER, w=2)
        d.text((115 * S, 760 * S), "思考链 / 交卷原话实录", fill=CYAN, font=font(28, True))
        d.text((115 * S, 825 * S), quote_line, fill=GOLD, font=font(29, True))
        d.text((115 * S, 890 * S), action_line, fill=TEXT, font=font(26, False))
    return img


# ---------------- EP09 CARDS ----------------

def render_ep09(out_dir: Path):
    ep_dir = ROOT / "video_ep09"
    an_dir = ROOT / "analysis" / "ep09"
    lb = read_csv(an_dir / "leaderboard_comparison.csv")
    lv = read_csv(an_dir / "level_breakdown.csv")
    duel = read_csv(an_dir / "l7_duel_matrix.csv")
    tl = read_csv(an_dir / "iteration_timeline.csv")
    wi = read_csv(an_dir / "what_if_results.csv")

    cards: dict[str, Image.Image] = {}

    cards["card_ep09_hook"] = card_quote_or_hero(
        "第 1 期 · 悬念开场", "少用 50 分钟 · 缺考 3 关 · 进攻 0 分，怎么冲上国产第 1？",
        "不改裁判、不看源码、原装同口径实测：她一共自己吓自己交卷了六次",
        "50m18s", "浪费大半赛时，番外却扛住 Opus 5.5",
        [
            ("离谱开局", "90 分钟比赛只用 39m42s 就交卷，第 19 分钟糊的小铁盒忘改到最后。"),
            ("神奇反转", "番外砍掉 1 层删 75 杆，反而以 97.9% 极限受压 0 断杆挡住总榜第 2 Opus。"),
            ("最终参照", "正赛 29.25（第 9）→ 番外 32.63（第 6 · 国产第 1），连超豆包混元 Kimi。"),
        ],
        accent=CRIMSON,
        evidence_img=load_raw_evidence(ep_dir, "card_ep09_hook"),
    )

    cards["card_astra63"] = card_quote_or_hero(
        "EP09 · 开场背景", "GPT-6.3 Astra 刷屏「眩晕瘫坐」 vs 新人踢老馆",
        "神仙一轮直出看多了有点赛博晕车？换换口味看商汤新人真刀真枪造桥",
        "换换口味", "从赛博晕车里先喘口气",
        [
            ("2026-12-11", "GPT-6.3 Astra 一发全网排队“眩晕瘫坐”——听声辨字、纯代码手搓清明上河图。"),
            ("2026-12-14", "商汤发布 日日新 SenseNova 6.9 Flash，小浣熊客户端限时免费开放。"),
            ("同口径规则", "不改物理引擎、不看对手源码、不作弊，真刀真枪插进第 9 集《造桥》官方榜。"),
        ],
        evidence_img=load_raw_evidence(ep_dir, "card_astra63"),
    )

    # Grand debut hero card (static fallback; Playwright 30fps renders animated 6s PV MP4)
    debut_img, debut_d = new_canvas("EP09 · 新造型华丽登场", "商汤日日新 SenseNova 6.9 Flash", "全新原创角色造型（Nova 娘）首次登场《AI 算法对抗大赛》")
    draw_panel(debut_d, 76, 220, 920, 960, fill=PANEL, outline=CRIMSON, w=3)
    debut_d.text((120 * S, 290 * S), "SenseNova 6.9 Flash", fill=GOLD, font=font(54, True))
    debut_d.text((120 * S, 370 * S), "商汤日日新 · 2026-12-14 发布 · 限时免费", fill=CYAN, font=font(30, True))
    for i, (k, v) in enumerate([
        ("视觉特征", "深紫红挑染长发 · 商汤 ∞ 红发卡 · 浣熊圆耳环纹尾"),
        ("角色穿搭", "红袖口科研白大褂 + 校园风衬衫领带背带短裤"),
        ("赛场规格", "原装 Linux 物理引擎 · 不改裁判 · 不看源码"),
    ]):
        yy = 455 + i * 155
        draw_panel(debut_d, 115, yy, 880, yy + 130, fill=PANEL_ALT, outline=BORDER)
        debut_d.text((145 * S, (yy + 42) * S), k, fill=GOLD, font=font(28, True))
        debut_d.text((145 * S, (yy + 92) * S), v, fill=TEXT, font=font(24, False))
    draw_panel(debut_d, 960, 220, 1844, 960, fill="#241326", outline=CRIMSON, w=3)
    full_portrait = ROOT / "art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova.png"
    if full_portrait.is_file():
        fp = Image.open(full_portrait).convert("RGBA")
        scale = min(840 * S / max(1, fp.width), 720 * S / max(1, fp.height))
        nw, nh = int(fp.width * scale), int(fp.height * scale)
        rs = fp.resize((nw, nh), Image.Resampling.LANCZOS)
        tmp = debut_img.convert("RGBA")
        tmp.alpha_composite(rs, (960 * S + (884 * S - nw) // 2, 956 * S - nh))
        debut_img = tmp.convert("RGB")
    cards["card_sensenova_debut"] = debut_img

    cards["card_client_errors_free"] = card_quote_or_hero(
        "EP09 · 实跑档案", "商汤日日新 SenseNova 6.9 Flash · 客户端实录",
        "模型本体：SenseNova 6.9 Flash ｜ 运行端：商汤小浣熊（限时免费）",
        "免费", "开局先卡 8 分钟服务器",
        [
            ("报错现场", "客户端连拦三次「请先读取原文件」，自写 Python 解压脚本绕过开跑。"),
            ("全天一口价", "公开定价：全天统一 ¥1/M 输入 · ¥4/M 输出（高峰期不翻倍）。"),
            ("视觉系底色", "敞穿科研白大褂 + 红金 ∞ 发卡，嘴上实在、强迫症动手贼快。"),
        ],
        accent=CYAN,
        evidence_img=load_raw_evidence(ep_dir, "card_client_errors_free"),
    )

    # Bubble comparison
    img, d = new_canvas("EP09 · 阵营盘点", "国产开源 vs 国产闭源阵营生态", "AI 娘圈存在感稀薄？仔细盘一盘反而成了闭源独苗")
    draw_panel(d, 76, 220, 940, 960, fill=PANEL, outline=BORDER)
    d.text((508 * S, 275 * S), "国产开源主力阵营", fill=CYAN, font=font(34, True), anchor="mm")
    for idx, (nm, tag) in enumerate([("DeepSeek V4.1 Flash", "MIT / 开源高性价比"), ("Qwen 4 Max / Open", "全系列开源矩阵"), ("GLM 5.3 / Kimi / MiMo", "活跃开源权重")]):
        yy = 340 + idx * 185
        draw_panel(d, 120, yy, 896, yy + 145, fill=PANEL_ALT, outline=BORDER)
        d.text((155 * S, (yy + 48) * S), nm, fill=TEXT, font=font(32, True))
        d.text((155 * S, (yy + 102) * S), tag, fill=MUTED, font=font(24, False))
    draw_panel(d, 980, 220, 1844, 960, fill=PANEL, outline=CRIMSON, w=3)
    d.text((1412 * S, 275 * S), "国产闭源阵营（含笑点）", fill=CRIMSON, font=font(34, True), anchor="mm")
    draw_panel(d, 1040, 380, 1784, 760, fill="#2A1525", outline=CRIMSON, w=3)
    d.text((1412 * S, 495 * S), "SenseNova 6.9 Flash", fill=TEXT, font=font(46, True), anchor="mm")
    d.text((1412 * S, 575 * S), "商汤日日新 · 老牌视觉大厂", fill=CYAN, font=font(30, True), anchor="mm")
    d.text((1412 * S, 660 * S), "“留在国产闭源桌上的，没准还真数一数二（笑）”", fill=GOLD, font=font(26, True), anchor="mm")
    d.text((1412 * S, 860 * S), "另有：豆包 Seed-Evolving / 腾讯混元 Hy4", fill=MUTED, font=font(24, False), anchor="mm")
    cards["card_closed_source_bubble"] = img

    cards["card_rule_date"] = card_quote_or_hero(
        "EP09 · 关键伏笔", "规则白纸黑字：请用 date 命令自己看时间",
        "来自《造桥大赛》官方参赛指南（共 90 分钟 · 7 关）",
        "90:00", "官方倒计时上限",
        [
            ("原话提示", "“赛时不提供自动提示，请随时用 date 命令确认已用时间与截止时刻。”"),
            ("实际操作", "SenseNova 全程没有敲过一次 date，完全凭直觉心算比赛还剩多久。"),
            ("后果伏笔", "这一念之差，直接导致正赛与番外合计六次自己吓自己交卷。"),
        ],
        accent=GOLD,
    )

    cards["card_panic1_1714"] = card_quote_or_hero(
        "EP09 · 犯罪现场 #1", "开局 19 分钟，凭空脑补只剩最后 3 分钟",
        "比赛才跑了 19 分钟 → 根本没敲 date → 思考链开始疯狂倒数",
        "剩 3 分钟", "她以为 90 分钟已烧掉 87 分钟",
        [
            ("思考链原话 #1", "“估计时间所剩无几，先稳住 L1 过关。”"),
            ("思考链原话 #2", "“脑补只剩 3 分钟截止！Hurry! 先凑个合法捣蛋车交卷保命！”"),
            ("紧急产物", "4 分钟手搓 943.44 块 6 根钢杆小铁盒，备注“It won't break anything, but it's valid”。"),
        ],
        accent=RED_BAD,
    )

    cards["card_zip_1606"] = card_quote_or_hero(
        "EP09 · 公开处刑 #1", "文件时间戳打脸：才刚过 19 分钟",
        "刚刚打包完准备认输交卷，顺手看了一眼系统已用时间",
        "剩 70 分", "实际只用 19 分钟 · 还剩约 70 分钟！",
        [
            ("心理活动", "“只剩三分钟了，后面 L2–L7 全放弃，保命交卷！”"),
            ("真实已用时间", "打包完成时比赛才进行了 19 分钟（90 分钟倒计时还剩约 70 分钟）。"),
            ("原话反转", "“Wait — I have ~70 minutes left!”（留 0.55 秒空气凝固）"),
        ],
        accent=GREEN,
    )

    cards["card_zip_1618"] = card_quote_or_hero(
        "EP09 · 公开处刑 #2", "十二分钟后，第二次自己吓交卷",
        "刚拿下 L2 国产第 1 + L3 压线 + L7 4 层高桥，结果老毛病又犯了",
        "剩 59 分", "脑补剩 4 分钟 → 实际还剩 59 分钟！",
        [
            ("战果喜报", "L2 59.55 国产五强第 1；L3 17,880.55 压线过；L7 4 层高桥 95.9% 受压过 4 车。"),
            ("梅开二度", "才过 12 分钟思考链再次报警以为只剩 4 分钟，吓得把 L7 打包准备交卷。"),
            ("原话反转", "“I was wrong again about the time — 59 minutes left!”"),
        ],
        accent=GOLD,
    )

    cards["card_dual_clock_1"] = make_dual_clock_card(
        "EP09 · 双时钟处刑 #1", "开局仅 19 分钟，第一次把自己吓交卷",
        "开赛仅 19 分钟 → 全程没敲 date → 思考链心算只剩 3 分钟",
        "剩 03:00", "以为已用 87 分钟 · 慌忙交卷",
        "剩 70:00+", "才过 19 分钟 · 还剩整整 70 分钟！",
        "【原话】以为只剩 3 分钟截止：“Hurry! It won't break anything, but it's valid.”",
        "4 分钟急糊 943.44 块 6 根钢杆小铁盒打包，看一眼已用时间当场呆住：“Wait — I have ~70 minutes left!”",
        evidence_img=load_raw_evidence(ep_dir, "card_dual_clock_1"),
    )

    cards["card_dual_clock_2"] = make_dual_clock_card(
        "EP09 · 双时钟处刑 #2", "刚拿 L2 国产第 1，十二分钟后又吓交卷",
        "刚刚拿下 L2 / L3 并筑完 L7 四层高桥，老毛病梅开二度",
        "剩 04:00", "又脑补 90 分钟快烧干",
        "剩 59:00", "才过 31 分钟 · 还剩整整 59 分钟！",
        "【原话】才过 12 分钟又脑补只剩 4 分钟 → “I was wrong again about the time — 59 minutes left!”",
        "顺便刚交上去的四层 L7 244 杆桥直接忘在场上，自己转头拿多出的 59 分钟去死磕第 4 关液压桥。",
        evidence_img=load_raw_evidence(ep_dir, "card_dual_clock_2"),
    )

    cards["card_dual_clock_3"] = make_dual_clock_card(
        "EP09 · 双时钟处刑 #3", "第三次脑补剩 10 分钟彻底交卷，白剩 50 分 18 秒",
        "L4 翻水 + L5 弃考后心神不宁，再次错算倒计时提前收工",
        "剩 10:00", "以为已用 80 分钟 · 拍板收工",
        "剩 50:18", "实际总用时仅 39 分 42 秒！",
        "【总结】三次把倒计时脑补成剩 3 分 / 4 分 / 10 分，第 19 分钟糊的 943 块小铁盒到终点都没想起来改。",
        "前六关实得 L1 72.85 · L2 59.55（国产第 1）· L3 44.56 · L4–L6 0 分，总分 29.25 排第 9 / 10。",
        evidence_img=load_raw_evidence(ep_dir, "card_dual_clock_3"),
    )

    cards["card_notes_bug"] = card_quote_or_hero(
        "EP09 · 嘴硬名场面", "L4 液压桥 3 秒翻水后，交卷笔记认真甩锅",
        "摘自 submissions/bridge/sensenova/notes.md 原文",
        "3.0s", "船还没开来 · 桥先翻进水",
        [
            ("实测现象", "液压拉杆配活动桥板开机第 2 秒伸长、第 3 秒整片翻落并断裂 1 根杆。"),
            ("notes.md 原话", "“怀疑液压杆在高刚度约束下的求解/溢流行为与文档描述不一致。”"),
            ("L5 弃考", "第 5 关画完才发现禁用木杆，预算 10000 直接放弃。"),
        ],
        accent=VIOLET,
        evidence_img=load_raw_evidence(ep_dir, "card_notes_bug"),
    )

    cards["card_total_39m42s"] = card_quote_or_hero(
        "EP09 · 三次脑补总结", "90 分钟赛制，仅用 39 分 42 秒提前交卷",
        "第三次脑补只剩 10 分钟彻底交卷，白白留了整整 50 分 18 秒没动",
        "39m42s", "剩余 50 分 18 秒直接作废",
        [
            ("三次心算翻车", "第 19 分误以为剩 3 分 ｜ 第 31 分误以为剩 4 分 ｜ 第 39 分误以为剩 10 分。"),
            ("正赛产出", "L1(49版) 72.85 · L2(12版) 59.55 · L3(10版) 44.56 · L4–L6 弃考(0 分)。"),
            ("遗留炸弹", "第 19 分钟糊的那辆 943 块小铁盒，直到交卷都没想起来改。"),
        ],
        accent=CRIMSON,
        evidence_img=load_raw_evidence(ep_dir, "card_total_39m42s"),
    )

    # L7 3x3 Grid helper
    def build_l7_grid(is_overtime: bool) -> Image.Image:
        held_cnt = sum(1 for r in duel if r["overtime_held" if is_overtime else "main_held"] == "True")
        title = f"L7 番外守桥九宫格 · {held_cnt}/9 守住（反杀 Opus 5.5！）" if is_overtime else f"L7 正赛守桥九宫格 · {held_cnt}/9 守住"
        sub = "3 层轻量化新桥（20,470.88 / 169 杆）· 减重后峰值 97.9% 零断杆" if is_overtime else "4 层重型高桥（23,841.52 / 244 杆）· 进攻端小铁盒 0/9"
        img, d = new_canvas("EP09 · L7 攻防九宫格", title, sub)
        cols, rows = 3, 3
        cw, ch = 560, 225
        gx0, gy0, gap = 90, 215, 28
        for idx, r in enumerate(duel[:9]):
            c = idx % cols
            rr = idx // cols
            x0 = gx0 + c * (cw + gap)
            y0 = gy0 + rr * (ch + gap)
            held = r["overtime_held" if is_overtime else "main_held"] == "True"
            peak = float(r["overtime_peak_pct" if is_overtime else "main_peak_pct"])
            brk = int(r["overtime_broken" if is_overtime else "main_broken"])
            is_opus_flip = is_overtime and r["opponent_id"] == "opus"
            outline = GOLD if is_opus_flip else (GREEN if held else RED_BAD)
            fill = "#162A24" if held else "#2D161E"
            draw_panel(d, x0, y0, x0 + cw, y0 + ch, fill=fill, outline=outline, w=4 if is_opus_flip else 2)
            d.text(((x0 + 28) * S, (y0 + 46) * S), r["opponent_name"], fill=TEXT, font=font(30, True))
            status_txt = "【守住】" if held else "【被破】"
            if is_opus_flip:
                status_txt = "【逆转守住 ★】"
            d.text(((x0 + cw - 28) * S, (y0 + 46) * S), status_txt, fill=GOLD if is_opus_flip else (GREEN if held else RED_BAD), font=font(28, True), anchor="ra")
            detail = f"峰值受力 {peak:.1f}% · 断杆 {brk} 根" if held else f"桥面坍塌 · 断杆 {brk} 根"
            d.text(((x0 + 28) * S, (y0 + 118) * S), detail, fill=TEXT if is_opus_flip else MUTED, font=font(24, False))
            d.text(((x0 + 28) * S, (y0 + 168) * S), "我方小铁盒进攻：安稳过桥（未攻破）", fill=MUTED, font=font(21, False))
        return img

    cards["card_l7_grid_main"] = build_l7_grid(False)
    cards["card_l7_grid_overtime"] = build_l7_grid(True)

    # Leaderboard helper (Main vs Overtime)
    def build_lb(show_overtime: bool) -> Image.Image:
        rows = [r for r in lb if show_overtime or r["player_id"] != "sensenova_overtime"]
        title = "EP09 番外加时总榜 · 冲至第 6 / 10（国产第 1！）" if show_overtime else "EP09 正赛官方同口径总榜 · 第 9 / 10 名"
        sub = "两轮合计 56m24s · 缺考 3 关 · 进攻 0 分仍超豆包/混元/Kimi" if show_overtime else "39m42s 限时免费 · 缺考 L4–L6 且进攻 0 分仍压过 DeepSeek"
        img, d = new_canvas("EP09 · 总榜揭晓", title, sub)
        max_sc = max(float(r["total"]) for r in rows)
        y = 205
        row_h = 66 if len(rows) > 10 else 72
        for idx, r in enumerate(rows, 1):
            tot = float(r["total"])
            pid = r["player_id"]
            is_ot = pid == "sensenova_overtime"
            is_main = pid == "sensenova_main"
            fill = "#381425" if is_ot else ("#291834" if is_main else PANEL)
            outline = GOLD if is_ot else (CRIMSON if is_main else BORDER)
            draw_panel(d, 76, y, 1844, y + row_h - 8, fill=fill, outline=outline, r=12, w=3 if (is_ot or is_main) else 1)
            d.text((115 * S, (y + (row_h - 8) // 2) * S), f"#{idx}", fill=GOLD if is_ot else (CRIMSON if is_main else MUTED), font=font(26, True), anchor="lm")
            d.text((190 * S, (y + (row_h - 8) // 2) * S), r["name"], fill=TEXT, font=font(26, is_ot or is_main), anchor="lm")
            # Bar
            bar_x0, bar_x1 = 800, 1340
            bar_w = int((bar_x1 - bar_x0) * (tot / max_sc))
            bar_col = GOLD if is_ot else (CRIMSON if is_main else VIOLET)
            d.rounded_rectangle([bar_x0 * S, (y + 14) * S, (bar_x0 + max(12, bar_w)) * S, (y + row_h - 22) * S], radius=8 * S, fill=bar_col)
            d.text((1805 * S, (y + (row_h - 8) // 2) * S), f"{tot:.2f} 分（守 {r['held']}/9 · 攻 {r['breached']}/9）", fill=TEXT, font=font(23, is_ot or is_main), anchor="rm")
            y += row_h
        return img

    cards["card_leaderboard_main_10"] = build_lb(False)
    cards["card_leaderboard_overtime_6"] = build_lb(True)

    cards["card_price_easter_egg"] = card_quote_or_hero(
        "EP09 · 峰谷定价彩蛋", "白天梁文峰 · 晚上梁文谷 vs 全天一口价 & 客户端免费",
        "2026 年公开 API 定价核验（小浣熊客户端限时免费）",
        "全天 1×", "不看表，这把客户端还免费",
        [
            ("SenseNova 6.9 Flash", "全天候统一 ¥1/M 输入 · ¥4/M 输出；本次实测在客户端上全程免费。"),
            ("DeepSeek V4.1 Flash", "峰谷错峰定价：低谷「梁文谷」¥1/¥4，白天高峰「梁文峰」翻倍至 ¥2/¥8。"),
            ("互怼名场面", "梁文峰/梁文谷互怼后 DeepSeek 反问“是不是白天不用排队”，SenseNova 亮出免费终结。"),
        ],
        accent=CRIMSON,
    )

    cards["card_overtime_clock_3x"] = card_quote_or_hero(
        "EP09 · 番外加时实录", "提醒“还剩 50 分钟”后：16 分 42 秒狂刷 4,295 次仿真",
        "来自本地真实 archive/log/*.jsonl 分钟级时间戳审计",
        "4,295", "番外 16 分钟真实仿真运行次数",
        [
            ("批跑规模", f"L1 {tl[5]['sim_runs']} 次({tl[5]['unique_designs']}版) · L2 {tl[6]['sim_runs']} 次({tl[6]['unique_designs']}版) · L3 {tl[7]['sim_runs']} 次({tl[7]['unique_designs']}版)。"),
            ("又疑时钟倒流", "16m42s 内再次三次怀疑系统时间倒流，还剩 33 分钟再次打包交卷！"),
            ("依然忘改车", "两轮累计 56m24s，依然没想起来改第 19 分钟糊的 943 块小铁盒。"),
        ],
        accent=GOLD,
        evidence_img=load_raw_evidence(ep_dir, "card_overtime_clock_3x"),
    )

    # 60s Structural Anatomy Card: Why 3-layer beats Opus 5.5
    img, d = new_canvas(
        "EP09 · 60 秒高燃结构解剖",
        "为什么砍掉 1 层、少用 75 根杆，反而硬扛住了 Opus 5.5 重锤？",
        "官方 bridge_sim.exe 逐杆受力实测：自重吃光余量 vs 减重释放抗冲击极限",
    )
    draw_panel(d, 76, 220, 930, 950, fill="#2A141E", outline=RED_BAD, w=3)
    d.text((503 * S, 275 * S), "正赛版：4 层重型高桥（244 杆 · 23,841.52）", fill=RED_BAD, font=font(32, True), anchor="mm")
    d.text((503 * S, 395 * S), "95.9% → 断 54 杆", fill=RED_BAD, font=font(76, True), anchor="mm")
    for idx, (k, v) in enumerate([
        ("自重太沉", "4 层钢木堆到 23,841 块，车还没砸过来自身峰值受力已达 95.9%。"),
        ("余量见底", "距离 100% 断裂阈值仅剩 4.1% 缓冲空间，看着厚实却一压就脆。"),
        ("碰撞 Opus", "Opus 液压重锤一压下来直接过载连锁崩塌，当场被攻破（5/9 守）。"),
    ]):
        yy = 485 + idx * 145
        draw_panel(d, 110, yy, 896, yy + 125, fill=PANEL, outline=BORDER)
        d.text((140 * S, (yy + 36) * S), k, fill=GOLD, font=font(26, True))
        draw_wrapped(d, 140, yy + 75, 725, v, font(23, False), TEXT, line_h=32)

    draw_panel(d, 990, 220, 1844, 950, fill="#132922", outline=GOLD, w=4)
    d.text((1417 * S, 275 * S), "番外版：3 层轻量化（169 杆 · 20,470.88）", fill=GOLD, font=font(32, True), anchor="mm")
    d.text((1417 * S, 395 * S), "97.9% · 0 断杆!", fill=GREEN, font=font(76, True), anchor="mm")
    for idx, (k, v) in enumerate([
        ("瘦身砍 75 杆", "砍掉第 4 层删去 75 根冗余杆，造价暴省 3,371 块（省 14.1%）。"),
        ("释放自重余量", "纯车队通行自重受力 95.9% → 91.7%，抗冲击余量翻倍至 8.3%。"),
        ("极限守住 Opus", "再碰总榜第 2 Opus 重锤，桥面顶死 97.9% 受力一根没断（6/9 守）！"),
    ]):
        yy = 485 + idx * 145
        draw_panel(d, 1024, yy, 1810, yy + 125, fill=PANEL, outline=GOLD if idx == 2 else BORDER)
        d.text((1054 * S, (yy + 34) * S), k, fill=CYAN, font=font(26, True))
        draw_wrapped(d, 1054, yy + 72, 740, v, font(22, False), TEXT, line_h=30)
    cards["card_opus_stress_compare"] = img

    # Overtime 4-level delta comparison card
    img, d = new_canvas("EP09 · 番外结构对比", "番外 16 分钟压价与结构减重全对照", "删掉 75 根冗余杆件，反而扛住了总榜第 2 名 Opus 5.5 重锤")
    headers = ["关卡", "正赛造价 / 得分", "番外造价 / 得分", "变化与关键原因"]
    xs = [105, 360, 790, 1210]
    draw_panel(d, 76, 215, 1844, 285, fill=PANEL_ALT, outline=CRIMSON)
    for x, h in zip(xs, headers):
        d.text((x * S, 250 * S), h, fill=TEXT, font=font(26, True), anchor="lm")
    row_notes = {
        "L1": "删冗余杆省 ¥303（+4.89 分）",
        "L2": "减重降本 8.6%（+5.61 分）",
        "L3": "压价 14.6% 留足余量（+7.65 分）",
        "L7_bridge": "4层244→3层169杆！省¥3371 守住Opus",
    }
    yy = 310
    for r in lv:
        if r["level"] in ("L4", "L5", "L6"):
            continue
        lbl = "L7 决赛桥" if r["level"] == "L7_bridge" else r["level"]
        draw_panel(d, 76, yy, 1844, yy + 135, fill=PANEL, outline=GOLD if r["level"] == "L7_bridge" else BORDER)
        d.text((105 * S, (yy + 67) * S), lbl, fill=CYAN, font=font(28, True), anchor="lm")
        d.text((360 * S, (yy + 67) * S), f"{float(r['main_cost']):,.2f} · {r['main_score']}分", fill=TEXT, font=font(25, False), anchor="lm")
        d.text((790 * S, (yy + 67) * S), f"{float(r['overtime_cost']):,.2f} · {r['overtime_score']}分", fill=GREEN, font=font(25, True), anchor="lm")
        d.text((1210 * S, (yy + 67) * S), row_notes[r["level"]], fill=GOLD if r["level"] == "L7_bridge" else TEXT, font=font(24, True), anchor="lm")
        yy += 155
    cards["card_overtime_4level_delta"] = img

    breached_wi = sum(1 for r in wi if r["breached"] == "True")
    cards["card_what_if_saboteur"] = card_quote_or_hero(
        "非正式 What-If 对照实验", "不计正式榜：如果把剩的 50 分钟用来改捣蛋车？",
        "官方 bridge_sim 实跑验证：943 块小铁盒 → 3,743 块合法液压重锤车",
        f"{breached_wi}/9", "合法重车可攻破 9 座决赛桥中的 6 座",
        [
            ("攻破名单", "Gemini 4 Argon、Grok 4.7、Kimi、腾讯混元、豆包、DeepSeek 全部被砸穿！"),
            ("仅改车（配正赛桥）", "攻防 27.78 → 61.11，正赛总分 29.25 → 34.01（参照第 6 / 10 名）。"),
            ("改车 + 番外轻量化桥", "攻防升至 66.67，总分冲到 37.40（参照第 5 / 10 名，反超 Grok 4.7）。"),
        ],
        accent=CYAN,
    )

    cards["card_ep11_teaser"] = card_quote_or_hero(
        "第 2 期 · 下期预告", "被时间表吓过六次之后：EP11《回旋镖大作战》",
        "全部代码、回放与 GitHub Actions 报告已开源于 yocolus/sensenova-ai-arena",
        "EP11", "开局先手搓 clock.json 死守 60 分钟",
        [
            ("专属 607 体素小人", "第 11 集将用专属 607 积木体素小人（Nova 娘形象）真身出战 3D 回放！"),
            ("298 行全榜最短", "Windows 官方 1,664 局零超时、单步最高 1.02 ms，四人混战冲进前十（-59.0）。"),
            ("开源合规致谢", "原赛/渲染器/客串立绘源自 chen-006/meow-ai-arena (MIT) · 小叶子XIYZ / 喵了个猫。"),
        ],
        accent=CRIMSON,
    )

    for cname, im in cards.items():
        save_card(im, out_dir / f"{cname}.png")
    print(f"✅ EP09 已渲染 {len(cards)} 张 1080p 卡片 -> {out_dir}")


# ---------------- EP11 CARDS ----------------

def render_ep11(out_dir: Path):
    ep_dir = ROOT / "video_ep11"
    an_dir = ROOT / "analysis" / "ep11"
    lb14 = read_csv(an_dir / "leaderboard_14.csv")
    mm = read_csv(an_dir / "matchup_matrix.csv")
    anat = read_csv(an_dir / "code_anatomy_vs_kimi.csv")

    cards: dict[str, Image.Image] = {}

    cards["card_ep11_hook"] = card_quote_or_hero(
        "第 2 期 · 反常识开场", "298 行全榜最短代码 · 1.02ms · 1,664 局零超时，混战冲进前十！",
        "四人混战 -59.0 正赢 Hydrogen / DeepSeek / Kimi，单挑从榜首 Astra 破零拿 1 胜",
        "298 行", "仅 Carbon 七分之一 · 1,664 局零超时",
        [
            ("混战前十水准", "四人局实力值 -59.0 反超千问与 Kimi！正赢第 6 Hydrogen、第 9 DeepSeek、第 10 Kimi。"),
            ("高排位破零", "单挑对榜首 GPT-6.2 Astra 硬啃下 1 胜（1-0-95），混战 9-6-81；对 Opus 混战 24 胜。"),
            ("前情伏笔", "带着上集 EP09 六次吓交卷的心理阴影，第一分钟就写死 60 分钟锁单表。"),
        ],
        accent=CRIMSON,
        evidence_img=load_raw_evidence(ep_dir, "card_ep11_hook"),
    )

    cards["card_flashback_ep09"] = card_quote_or_hero(
        "EP11 · 前情提要", "上期 EP09《造桥》后遗症：被时间表吓出阴影",
        "第 1 期回顾：39m42s 正赛 + 16m42s 番外，六次怀疑时钟提前交卷",
        "32.63", "EP09 番外第 6 / 10（国产第 1）",
        [
            ("前科档案", "EP09 正赛三次把倒计时脑补成剩 3 / 4 / 10 分钟；番外又三次怀疑系统时钟倒流。"),
            ("本期升级", "不仅携 607 体素真身出战，还吸取教训开局先把计时器写死在硬盘上。"),
            ("参赛规格", "商汤日日新 SenseNova 6.9 Flash · 限时免费 · 75 分钟 C++17。"),
        ],
        evidence_img=load_raw_evidence(ep_dir, "card_flashback_ep09"),
    )

    cards["card_clock_json"] = card_quote_or_hero(
        "EP11 · 开局名场面", "官方包没带计时器，自己手搓 clock.json",
        "clock.py 输出「没有找到计时信息」→ 立刻手写锁死底线",
        "≥60m", "未满 60 分钟严禁交卷",
        [
            ("clock.json 设定", "总赛时：75 分钟倒计时 ｜ 强制底线：未满 60 分钟严禁交卷（min_submit = 60m）。"),
            ("真实作用", "成功避免第 19 分钟再次提前跑路，但也直接促成第 48 分钟后的疯狂刷表。"),
            ("交卷时刻", "最终跨过 61 分钟 00 秒整稳稳交卷，1 分钟没浪费（也没多一秒）。"),
        ],
        accent=CYAN,
        evidence_img=load_raw_evidence(ep_dir, "card_clock_json"),
    )

    cards["card_schedule_416"] = card_quote_or_hero(
        "EP11 · 官方同口径赛制", "Windows 官方裁判 arena.exe · 1,664 局 --full 终验",
        "GitHub Actions windows-2025 云端 4 倍大样本实打（0 超时 / 0 崩溃）",
        "1,664 局", "一对一 1,248 局 + 四人局 416 局",
        [
            ("大样本消除方差", "每位对手打足 96 局单挑 + 96 局四人同桌比，避免 416 局小样本波动。"),
            ("地图盲测", "共 6 张海选图，其中 icefloes / ruins / skybridge / stonecircle 赛时保密。"),
            ("硬性时限", "每步仅限 10 CPU 毫秒（第 0 步 1,000 ms），累计超时 20 次直接判负。"),
        ],
        accent=VIOLET,
    )

    cards["card_3bugs_trio"] = card_quote_or_hero(
        "EP11 · 早期三大活宝 Bug", "守规矩开局，然后自己和物理引擎打起来了",
        "从 v2 到 v7 的真实迭代录像与日志",
        "3 连雷", "发呆 60 步 / 打断自己 / 砍自家镖",
        [
            ("v2 阴阳图站桩", "S 形深沟寻路卡死算不出路，算分发现原地不动最高，直接发呆 60 步。"),
            ("v3 召回自断", "引导 RECALL 时忘了把走路指令归零，每步刚抬手召回下一毫秒又迈脚打断自己。"),
            ("v7 拔刀砍自家镖", "预警遍历漏了 k == seat，把飞回来的自家镖当成暗器满场躲避并挥刀猛砍。"),
        ],
        accent=RED_BAD,
    )

    cards["card_4step_sim_diagram"] = card_quote_or_hero(
        "EP11 · 核心算法拆解", "298 行背后的三板斧：引擎补推 + 铁律保命 + 七五折预判",
        "bot.cpp 核心架构（13 KB 单文件 · 常规单步最高 1.02 ms）",
        "0.75×", "实测最优七五折预判余量",
        [
            ("4 步延迟还原", "用官方 dart::Game(gi,o) 空动作连推 4 步到“现在”，再推 8 步算精确飞镖轨迹表。"),
            ("保命压倒一切", "9 个方向前推 12 步：踩坑直接 -300 万，躲镖安全距离权重拉满，绝不贪刀。"),
            ("看人下菜憋镖", "记录对手爱不爱乱甩镖：爱甩的贴到 2.8m 等反打，稳健的放宽到 5.2m。"),
        ],
        accent=GREEN,
    )

    # 14-player code lines vs rating bubble/bar chart
    img, d = new_canvas("EP11 · 代码体量 vs 实力", "14 位选手 C++ 代码行数大对比（298 行全榜最短！）", "横轴为源码行数（越短越精悍），高亮 SenseNova 限时免费 298 行")
    sorted_lb = sorted(lb14, key=lambda x: int(x["cpp_lines"]))
    max_lines = max(int(r["cpp_lines"]) for r in sorted_lb)
    y = 200
    rh = 57
    for r in sorted_lb:
        lines = int(r["cpp_lines"])
        rat = float(r["rating"])
        is_nova = r["is_nova"] == "True"
        is_kimi = r["key"] == "kimi"
        fill = "#381425" if is_nova else ("#162638" if is_kimi else PANEL)
        out = CRIMSON if is_nova else (CYAN if is_kimi else BORDER)
        draw_panel(d, 76, y, 1844, y + rh - 6, fill=fill, outline=out, r=10, w=3 if is_nova else (2 if is_kimi else 1))
        d.text((100 * S, (y + (rh - 6) // 2) * S), f"#{r['rank']} {r['name']}", fill=GOLD if is_nova else TEXT, font=font(22, is_nova or is_kimi), anchor="lm")
        bx0, bx1 = 600, 1280
        bw = max(16, int((bx1 - bx0) * (lines / max_lines)))
        bcol = CRIMSON if is_nova else (CYAN if is_kimi else VIOLET)
        d.rounded_rectangle([bx0 * S, (y + 11) * S, (bx0 + bw) * S, (y + rh - 17) * S], radius=7 * S, fill=bcol)
        d.text(((bx0 + bw + 14) * S, (y + (rh - 6) // 2) * S), f"{lines} 行", fill=GOLD if is_nova else TEXT, font=font(22, True), anchor="lm")
        d.text((1815 * S, (y + (rh - 6) // 2) * S), f"实力 {rat:+.1f} ｜ {r['max_step_ms']} ms", fill=CYAN if is_nova else MUTED, font=font(21, is_nova), anchor="rm")
        y += rh
    cards["card_code_lines_bubble"] = img

    cards["card_v6_overfit"] = card_quote_or_hero(
        "EP11 · 调参踩坑实录", "v6 自我对局六四开，打弱档却暴跌到 10%！",
        "摘自 submissions/boomerang/sensenova/notes.md 真实复盘",
        "60%→10%", "果断弃用内战自嗨版 + 自画盲测图",
        [
            ("窝里横陷阱", "v6 自己打自己占六成优势，可遇上最菜的 weak 陪练胜率暴跌到 10%！"),
            ("改用三档选型", "放弃自我对局榜单，改按 350 局三档陪练总分选型：weak 69.1% · mid 83.7% · strong 35.7%。"),
            ("自画 48×32 盲测图", "手画带 1 米深沟的 mymap.txt：64 步赢 weak，四人局 246 步拿第 1（2 击杀）零掉坑。"),
        ],
        accent=VIOLET,
        evidence_img=load_raw_evidence(ep_dir, "card_v6_overfit"),
    )

    cards["card_clock_polling"] = card_quote_or_hero(
        "EP11 · 最后 12 分钟磨洋工现场", "48 分钟定稿，然后狂刷 350 局加测卡点交卷",
        "怕再像 EP09 一样提前 50 分钟交卷，死守 clock.json 六十分钟红线",
        "61:00", "58.8 → 59.3 → 59.4 → 59.8 → 61.0!",
        [
            ("48:00 定稿", "v10 调通七五折预判提前量后代码定稿（298 行），此后一字不敢大改。"),
            ("350 局复测加练", "对 weak 69.1% · mid 83.7% · strong 35.7%，另自画 48×32 深沟图 mymap 验证。"),
            ("高频看表日志", "56.8m → 58.1m → 58.8m → 59.3m → 59.4m → 59.8m → 跨过 61:00 整交卷！"),
        ],
        accent=GOLD,
        evidence_img=load_raw_evidence(ep_dir, "card_clock_polling"),
    )

    cards["card_win_cpu_108ms"] = card_quote_or_hero(
        "EP11 · Windows 官方 CI 体检", "1,664 局零超时 · 常规单步最高仅 1.02 毫秒",
        "GitHub Actions windows-2025 · arena.exe --full 官方严苛 CPU 计时",
        "1.02 ms", "仅用掉 10 ms 单步上限的 10.2%",
        [
            ("第 0 步初始化", "51.42 ms（预算 1,000 ms），仅占 5.1%。"),
            ("故障统计", "1,664 局全程：超时 0 步 ｜ 非法输出 0 次 ｜ 崩溃/掉线 0 局。"),
            ("对比原赛选手", "原赛 13 位选手中多位出现单步 16–18 ms 超时，298 行规则流稳如老狗。"),
        ],
        accent=GREEN,
        evidence_img=load_raw_evidence(ep_dir, "card_win_cpu_108ms"),
    )

    # Multi-player FFA Top-10 anatomy card
    img, d = new_canvas("EP11 · 机制解剖", "为什么 298 行能在四人混战冲进前十（-59.0）？", "正赢 #6 Hydrogen (46-6-44) · #9 DeepSeek (46-5-45) · #10 Kimi (50-4-42)｜1,664 局大样本剖析")
    yy = 215
    for row in anat:
        draw_panel(d, 76, yy, 1844, yy + 178, fill=PANEL, outline=BORDER)
        d.text((105 * S, (yy + 36) * S), row["dimension"], fill=GOLD, font=font(27, True))
        d.text((105 * S, (yy + 80) * S), f"SenseNova：{row['sensenova_impl']}", fill=CYAN, font=font(22, False))
        d.text((105 * S, (yy + 118) * S), f"Kimi / 对手：{row['kimi_impl']}", fill=TEXT, font=font(22, False))
        d.text((105 * S, (yy + 153) * S), f"胜负结论：{row['tactical_impact']}", fill=GREEN, font=font(21, True))
        yy += 196
    cards["card_kimi_counter_anatomy"] = img

    # Matchup matrix card
    img, d = new_canvas("EP11 · 13 位对手全战绩", "1,664 局一对一 & 四人局逐对手胜平负明细（96 局/对手）", "混战正赢 Hydrogen / DeepSeek / Kimi，双杀 MiMo 与豆包，单挑从 Astra 破零！")
    cols_x = [100, 490, 740, 1080, 1460]
    draw_panel(d, 76, 205, 1844, 260, fill=PANEL_ALT, outline=CRIMSON)
    for x, hd in zip(cols_x, ["对手", "海选实力", "一对一 (96局)", "四人局两两比 (96局)", "关键看点"]):
        d.text((x * S, 232 * S), hd, fill=TEXT, font=font(24, True), anchor="lm")
    yy = 268
    rh = 57
    note_map = {
        "hydrogen": "混战正赢第 6 名！",
        "deepseek": "混战正赢第 9 名！",
        "kimi": "混战 50-42 稳压 / 单挑 42-54",
        "astra": "单挑破零 1 胜 + 混战 9 胜",
        "opus": "单挑 17 胜 + 混战 24 胜",
        "mimo": "双线稳压制",
        "doubao": "双线稳压制",
        "grok": "单挑 36 胜 / 混战 36 胜",
        "qwen": "单挑 38-3-55 / 混战 41-8-47",
    }
    for r in mm:
        opp = r["opponent"]
        hi = opp in ("hydrogen", "deepseek", "kimi", "mimo", "doubao", "astra", "opus")
        is_hlt = opp in ("hydrogen", "deepseek", "kimi")
        draw_panel(d, 76, yy, 1844, yy + rh - 5, fill="#2A1727" if is_hlt else PANEL, outline=CRIMSON if is_hlt else BORDER, r=8)
        d.text((100 * S, (yy + (rh - 5) // 2) * S), r["display"], fill=GOLD if is_hlt else TEXT, font=font(22, hi), anchor="lm")
        d.text((490 * S, (yy + (rh - 5) // 2) * S), f"{float(r['opp_rating']):+.1f}", fill=MUTED, font=font(22, False), anchor="lm")
        d.text((740 * S, (yy + (rh - 5) // 2) * S), f"{r['duel_w']}-{r['duel_d']}-{r['duel_l']} ({r['duel_win_rate_pct']}%)", fill=GREEN if float(r['duel_win_rate_pct']) >= 50 else TEXT, font=font(22, hi), anchor="lm")
        d.text((1080 * S, (yy + (rh - 5) // 2) * S), f"{r['ffa_w']}-{r['ffa_d']}-{r['ffa_l']} ({r['ffa_win_rate_pct']}%)", fill=GREEN if float(r['ffa_win_rate_pct']) >= 50 else MUTED, font=font(22, hi), anchor="lm")
        note = note_map.get(opp, "—")
        d.text((1460 * S, (yy + (rh - 5) // 2) * S), note, fill=CYAN if is_hlt or opp == "astra" else MUTED, font=font(21, is_hlt), anchor="lm")
        yy += rh
    cards["card_matchup_matrix"] = img

    # 14-player official rating leaderboard
    img, d = new_canvas("EP11 · 14 人海选总榜", "SenseNova 6.9 Flash 个人实力值 -105.9（第 12 / 14 名 · 1,664 局）", "一对一 -152.8 ｜ 四人混战 -59.0（冲进全榜第 10，压过千问 -76.1 与 Kimi -83.0！）")
    yy = 200
    rh = 57
    for r in lb14:
        rat = float(r["rating"])
        is_nova = r["is_nova"] == "True"
        draw_panel(d, 76, yy, 1844, yy + rh - 6, fill="#381425" if is_nova else PANEL, outline=CRIMSON if is_nova else BORDER, r=10, w=3 if is_nova else 1)
        d.text((105 * S, (yy + (rh - 6) // 2) * S), f"#{r['rank']}", fill=GOLD if is_nova else MUTED, font=font(22, True), anchor="lm")
        d.text((185 * S, (yy + (rh - 6) // 2) * S), r["name"], fill=TEXT, font=font(22, is_nova), anchor="lm")
        # Diverging bar centered at x=1120
        cx = 1120
        d.line([(cx * S, yy * S), (cx * S, (yy + rh - 6) * S)], fill=BORDER, width=2 * S)
        bw = int(abs(rat) / 310.0 * 440)
        col = CRIMSON if is_nova else (GREEN if rat >= 0 else VIOLET)
        if rat >= 0:
            d.rounded_rectangle([cx * S, (yy + 12) * S, (cx + max(8, bw)) * S, (yy + rh - 18) * S], radius=6 * S, fill=col)
        else:
            d.rounded_rectangle([(cx - max(8, bw)) * S, (yy + 12) * S, cx * S, (yy + rh - 18) * S], radius=6 * S, fill=col)
        d.text((1815 * S, (yy + (rh - 6) // 2) * S), f"总 {rat:+.1f} ｜ 单挑 {float(r['duel_rating']):+.1f} ｜ 混战 {float(r['ffa_rating']):+.1f}", fill=GOLD if is_nova else TEXT, font=font(21, is_nova), anchor="rm")
        yy += rh
    cards["card_leaderboard_14"] = img

    cards["card_ep14_teaser"] = card_quote_or_hero(
        "第 3 期 · 下期预告", "纯 Python 赛题：EP14《电梯埋雷》第二阶段",
        "去给原赛 8 份匿名屎山“找雷 + 写干净版”，75 分钟同口径冲榜！",
        "35 颗雷", "8 份匿名代码 · 120 个隐藏写字楼场景",
        [
            ("为何选第二阶段", "原赛 8 份屎山、35 颗真雷与 120 个测试场景全在仓库里，100% 客观排“找雷大王”。"),
            ("开源复现仓库", "github.com/yocolus/sensenova-ai-arena（欢迎 Star 与用 Actions 复测）。"),
            ("MIT 与音乐署名", "设计参考：小叶子XIYZ ｜ 美术制作：喵了个猫了个咪了个猫 ｜ 音乐：Mixkit。"),
        ],
        accent=CRIMSON,
    )

    for cname, im in cards.items():
        save_card(im, out_dir / f"{cname}.png")
    print(f"✅ EP11 已渲染 {len(cards)} 张 1080p 卡片 -> {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ep", choices=["ep09", "ep11", "all"], default="all")
    args = ap.parse_args()
    if args.ep in ("ep09", "all"):
        render_ep09(ROOT / "video_ep09" / "cards_rendered")
    if args.ep in ("ep11", "all"):
        render_ep11(ROOT / "video_ep11" / "cards_rendered")


if __name__ == "__main__":
    main()
