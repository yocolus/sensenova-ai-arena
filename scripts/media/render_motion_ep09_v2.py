#!/usr/bin/env python3
"""生成 EP09 V2 全部 6 张高质感 1080p 30fps 动效/梗图卡片（纯 Pillow + FFmpeg 管线，零多余文字，预留人物与字幕安全区）。"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "video_ep09" / "cards_rendered"
CARDS_RAW = ROOT / "video_ep09" / "cards_raw"

sys.path.insert(0, str(ROOT / "scripts" / "media"))
from render_data_cards import find_font  # noqa: E402

W, H, FPS = 1920, 1080, 30


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _ease_pop(x: float) -> float:
    x = max(0.0, min(1.0, x))
    if x < 0.7:
        return 1.06 * _ease_out(x / 0.7)
    return 1.06 - 0.06 * ((x - 0.7) / 0.3)


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    fp, idx = find_font(bold)
    sz = max(8, int(size))
    return ImageFont.truetype(fp, sz, index=idx) if fp else ImageFont.load_default()


def _radial_bg(top_rgb: tuple[int, int, int], center_rgb: tuple[int, int, int]) -> Image.Image:
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W * 0.5) / (W * 0.65)
    dy = (yy - H * 0.42) / (H * 0.65)
    dist = np.clip(np.sqrt(dx * dx + dy * dy), 0.0, 1.0)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(center_rgb[c] * (1.0 - dist) + top_rgb[c] * dist, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    # subtle grid lines
    arr[::90, :, :3] = np.clip(arr[::90, :, :3].astype(np.int16) + 7, 0, 255).astype(np.uint8)
    arr[:, ::90, :3] = np.clip(arr[:, ::90, :3].astype(np.int16) + 7, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def _encode_frames(out_mp4: Path, dur_s: float, draw_fn) -> None:
    n_frames = int(round(dur_s * FPS))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for fi in range(n_frames):
            t = fi / float(FPS)
            frame = draw_fn(t, fi)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {out_mp4}")
    print(f"✅ Rendered {out_mp4.name} ({dur_s:.1f}s, {n_frames}f)")


def _draw_tilted_sticker(text: str, angle: float, bg: tuple[int, int, int], fg: tuple[int, int, int], border: tuple[int, int, int], fnt) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    tw = int(ImageDraw.Draw(dummy).textlength(text, font=fnt))
    bw, bh = tw + 44, 58
    box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=14, fill=(*bg, 245), outline=(*border, 255), width=3)
    bd.text((bw // 2, bh // 2), text, fill=(*fg, 255), font=fnt, anchor="mm")
    return box.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)


def render_debut_v2() -> None:
    bg = _radial_bg((12, 10, 24), (44, 18, 42))
    spr = Image.open(ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_安全帽登场全身.png").convert("RGBA")
    th = 860
    tw = int(round(spr.width * th / spr.height))
    spr_s = spr.resize((tw, th), Image.Resampling.LANCZOS)

    f_tag = _font(28)
    f_title = _font(64)
    f_sub = _font(36)
    f_meta = _font(26)

    def draw(t: float, _fi: int) -> Image.Image:
        im = bg.copy()
        d = ImageDraw.Draw(im)
        p1 = _ease_out(t / 0.55)
        # Diagonal crimson-gold accent slash (properly composited)
        ov_s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov_s).polygon([(0, 820), (1920, 420), (1920, 490), (0, 890)], fill=(196, 30, 68, 52))
        im.alpha_composite(ov_s)
        d = ImageDraw.Draw(im)

        sx = int(round(290 - (1.0 - p1) * 140))
        sy = int(round(88 + math.sin(t * 2.8) * 4))
        im.alpha_composite(spr_s, (sx, sy))

        # Right sleek nameplate card (original ref_03 style)
        p2 = _ease_out((t - 0.15) / 0.5)
        cx = int(round(840 + (1.0 - p2) * 110))
        d.rounded_rectangle([cx, 220, cx + 880, 690], radius=28, fill=(14, 17, 29, 228), outline=(225, 29, 72, 230), width=3)
        d.rounded_rectangle([cx + 42, 268, cx + 382, 316], radius=22, fill=(196, 30, 68, 255))
        d.text((cx + 212, 292), "SenseNova 踢馆挑战 · 01", fill=(255, 255, 255, 255), font=f_tag, anchor="mm")

        d.text((cx + 44, 385), "日日新 SenseNova 6.9", fill=(255, 255, 255, 255), font=f_title, anchor="lm")
        d.text((cx + 44, 465), "商汤科技 · Flash（小浣熊客户端）", fill=(253, 224, 71, 255), font=f_sub, anchor="lm")

        d.line([(cx + 44, 525), (cx + 830, 525)], fill=(255, 255, 255, 45), width=2)
        d.text((cx + 44, 575), "2026-12-14 发布  |  翻牌补考原赛 第 9 集《造桥大赛》", fill=(203, 213, 225, 245), font=f_meta, anchor="lm")
        d.text((cx + 44, 628), "同口径 Linux 物理引擎 · 不改裁判 · 不看对手源码", fill=(110, 231, 183, 245), font=f_meta, anchor="lm")
        return im

    _encode_frames(OUT_DIR / "card_ep09_debut_v2.mp4", 6.0, draw)


def render_clock_panic_v2() -> None:
    bg = _radial_bg((10, 13, 24), (28, 18, 36))
    f_lbl = _font(32)
    f_big = _font(132)
    f_mid = _font(42)
    f_sm = _font(28)

    def draw(t: float, _fi: int) -> Image.Image:
        im = bg.copy()
        d = ImageDraw.Draw(im)
        # Keep right side (x>1500, y>600) & bottom rail clear for Nova corner portrait + subtitles
        if t < 5.5:
            pulse = 0.5 + 0.5 * math.sin(t * 9.0)
            border = (248, 113, 113, int(190 + 65 * pulse))
            d.rounded_rectangle([310, 160, 1450, 740], radius=32, fill=(32, 12, 20, 235), outline=border, width=4)
            d.rounded_rectangle([670, 200, 1090, 254], radius=24, fill=(185, 28, 28, 255))
            d.text((880, 227), "脑内倒计时警报", fill=(255, 255, 255, 255), font=f_lbl, anchor="mm")
            d.text((880, 415), "03:00", fill=(254, 202, 202, 255), font=f_big, anchor="mm")
            d.text((880, 560), "未调用 date · 纯靠跑脚本次数心算", fill=(252, 165, 165, 245), font=f_mid, anchor="mm")
            d.text((880, 645), "→ 紧急中止后三关，四分钟糊出 943 元小铁盒", fill=(226, 232, 240, 225), font=f_sm, anchor="mm")
        else:
            p = _ease_pop((t - 5.5) / 0.45)
            d.rounded_rectangle([310, 160, 1450, 740], radius=32, fill=(10, 28, 24, 235), outline=(52, 211, 153, 240), width=4)
            d.rounded_rectangle([650, 200, 1110, 254], radius=24, fill=(5, 150, 105, 255))
            d.text((880, 227), "实际系统时间真相", fill=(255, 255, 255, 255), font=f_lbl, anchor="mm")
            d.text((880, 390), "实走 19 分钟", fill=(167, 243, 208, 255), font=_font(int(88 * p)), anchor="mm")
            d.text((880, 520), "还剩整整 70 分钟！", fill=(253, 224, 71, 255), font=_font(int(64 * p)), anchor="mm")
            d.text((880, 640), "白慌一场 · 第 1 次自己吓交卷", fill=(203, 213, 225, 230), font=f_sm, anchor="mm")
        return im

    _encode_frames(OUT_DIR / "card_clock_panic_v2.mp4", 11.0, draw)


def render_cot_zh_v2() -> None:
    bg = _radial_bg((11, 15, 26), (22, 24, 46))
    f_hdr = _font(36)
    f_qt = _font(44)
    f_card_t = _font(34)
    f_card_b = _font(30)

    def draw(t: float, _fi: int) -> Image.Image:
        im = bg.copy()
        d = ImageDraw.Draw(im)
        if t < 5.0:
            p = _ease_out(t / 0.4)
            y0 = int(round(200 + (1.0 - p) * 30))
            d.rounded_rectangle([240, y0, 1680, y0 + 490], radius=28, fill=(17, 24, 39, 240), outline=(245, 196, 81, 220), width=3)
            d.rounded_rectangle([290, y0 + 40, 640, y0 + 92], radius=18, fill=(245, 196, 81, 255))
            d.text((465, y0 + 66), "交卷笔记 · 中文原话", fill=(17, 24, 39, 255), font=f_hdr, anchor="mm")
            d.text((290, y0 + 160), "第 4 关连改三版全部 3 秒翻水后：", fill=(148, 163, 184, 240), font=f_card_b, anchor="lm")

            # Yellow highlighter sweep properly composited + bright high-contrast ink!
            hl = _ease_out((t - 0.55) / 1.1)
            hl_w = int(round(470 * hl))
            if hl_w > 0:
                ov_h = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov_h).rounded_rectangle([286, y0 + 284, 286 + hl_w, y0 + 350], radius=10, fill=(250, 204, 21, 235))
                im.alpha_composite(ov_h)
                d = ImageDraw.Draw(im)
            d.text((290, y0 + 245), "“怀疑液压杆在高刚度约束下的行为，", fill=(248, 250, 252, 255), font=f_qt, anchor="lm")
            txt_hl_col = (17, 24, 39, 255) if hl_w > 80 else (253, 224, 71, 255)
            d.text((290, y0 + 318), "与文档描述不一致。”", fill=txt_hl_col, font=f_qt, anchor="lm")
        else:
            dt = t - 5.0
            d.rounded_rectangle([220, 120, 1700, 770], radius=28, fill=(17, 24, 39, 240), outline=(56, 189, 248, 210), width=3)
            d.rounded_rectangle([270, 160, 700, 212], radius=18, fill=(14, 165, 233, 255))
            d.text((485, 186), "第 6 关思考链 · 中文摘录", fill=(255, 255, 255, 255), font=f_hdr, anchor="mm")

            p1 = _ease_out(dt / 0.45)
            x1 = int(round(270 - (1.0 - p1) * 80))
            d.rounded_rectangle([x1, 255, x1 + 1380, 440], radius=20, fill=(30, 41, 59, 235), outline=(52, 211, 153, 210), width=2)
            d.text((x1 + 36, 310), "脑洞 ①：航道留 6 米断口，让卡车直接飞过去？", fill=(167, 243, 208, 255), font=f_card_t, anchor="lm")
            d.text((x1 + 36, 380), "（真有选手靠跳台/抠路面飞过去过！）", fill=(203, 213, 225, 235), font=f_card_b, anchor="lm")

            p2 = _ease_out((dt - 1.2) / 0.45)
            x2 = int(round(270 + (1.0 - p2) * 80))
            d.rounded_rectangle([x2, 475, x2 + 1380, 660], radius=20, fill=(30, 41, 59, 235), outline=(248, 113, 113, 210), width=2)
            d.text((x2 + 36, 530), "脑洞 ②：把桥修在水底下？", fill=(254, 202, 202, 255), font=f_card_t, anchor="lm")
            d.text((x2 + 36, 600), "→ 反应过来“水下车会判落水”，当场放弃", fill=(203, 213, 225, 235), font=f_card_b, anchor="lm")
        return im

    _encode_frames(OUT_DIR / "card_cot_zh_v2.mp4", 11.0, draw)


def render_price_meme_v2() -> None:
    bg = _radial_bg((11, 14, 24), (24, 22, 44))
    ds_chibi = Image.open(CARDS_RAW / "deepseek_rice_chibi.png").convert("RGBA")
    ds_chibi.thumbnail((360, 410), Image.Resampling.LANCZOS)
    ds_big = Image.open(CARDS_RAW / "deepseek_rice_chibi.png").convert("RGBA")
    ds_big.thumbnail((390, 430), Image.Resampling.LANCZOS)

    rac = Image.open(CARDS_RAW / "raccoon_invitation.png").convert("RGBA")
    rac_rs = rac.resize((440, 440), Image.Resampling.LANCZOS)
    mask_rac = Image.new("L", (440, 440), 0)
    ImageDraw.Draw(mask_rac).rounded_rectangle([0, 0, 439, 439], radius=28, fill=255)
    rac_round = Image.new("RGBA", (440, 440), (0, 0, 0, 0))
    rac_round.paste(rac_rs, (0, 0), mask_rac)

    f_hdr = _font(44)
    f_sub = _font(28)
    f_price = _font(118)
    f_st = _font(32)
    st_free = _draw_tilted_sticker("纯属自用 · 绝无恰饭", -6.0, (6, 95, 70), (255, 255, 255), (110, 231, 183), f_st)
    st_rent = _draw_tilted_sticker("广告位火热招租", 5.5, (180, 83, 9), (254, 243, 199), (253, 224, 71), f_st)

    def draw(t: float, _fi: int) -> Image.Image:
        # Leave y=620..1040 cleanly open on left/right for dual banter sprites!
        im = bg.copy()
        d = ImageDraw.Draw(im)
        bob = int(round(math.sin(t * 5.0) * 6))
        if t < 5.0:
            # Beat 1: Day Peak / Night Valley + Big-Appetite DeepSeek Chibi
            d.rounded_rectangle([320, 72, 930, 560], radius=26, fill=(120, 53, 15, 190), outline=(251, 191, 36, 240), width=3)
            d.text((625, 155), "白天 · 梁文峰", fill=(254, 240, 138, 255), font=f_hdr, anchor="mm")
            d.text((625, 220), "算力拥堵 · 费率高", fill=(253, 230, 138, 220), font=f_sub, anchor="mm")

            d.rounded_rectangle([990, 72, 1600, 560], radius=26, fill=(30, 27, 75, 215), outline=(96, 165, 250, 240), width=3)
            d.text((1295, 155), "晚上 · 梁文谷", fill=(191, 219, 254, 255), font=f_hdr, anchor="mm")
            d.text((1295, 220), "夜深错峰 · 打折香", fill=(147, 197, 253, 220), font=f_sub, anchor="mm")

            # Center overlapping big-appetite DeepSeek chibi + pill
            im.alpha_composite(ds_chibi, (960 - ds_chibi.width // 2, 170 + bob))
            d.rounded_rectangle([710, 584, 1210, 628], radius=22, fill=(15, 23, 42, 235), outline=(96, 165, 250, 200), width=2)
            d.text((960, 606), "原赛第 26 分钟看错表 · 54 分钟早退", fill=(224, 242, 254, 255), font=_font(22), anchor="mm")
        elif t < 9.5:
            # Beat 2: Giant Appetite 4000w tokens -> Only $0.33 (三毛三)!
            dt = t - 5.0
            p = _ease_pop(dt / 0.45)
            d.rounded_rectangle([350, 82, 1570, 575], radius=30, fill=(15, 23, 42, 235), outline=(56, 189, 248, 230), width=3)
            im.alpha_composite(ds_big, (410, 115 + bob))
            d.text((1170, 185), "原赛狂吞 4,000 万 Token", fill=(186, 230, 253, 245), font=_font(36), anchor="mm")
            d.text((1170, 325), "$0.33", fill=(253, 224, 71, 255), font=_font(int(118 * p)), anchor="mm")
            d.rounded_rectangle([980, 440, 1360, 504], radius=26, fill=(37, 99, 235, 255))
            d.text((1170, 472), "折合人民币 · 三毛三", fill=(255, 255, 255, 255), font=_font(30), anchor="mm")
        else:
            # Beat 3: User's raccoon-invitation.png poster + "纯属自用 · 绝无恰饭" + "广告位火热招租"
            dt = t - 9.5
            p = _ease_out(dt / 0.4)
            d.rounded_rectangle([340, 74, 1580, 594], radius=30, fill=(17, 16, 34, 238), outline=(225, 29, 72, 225), width=3)
            im.alpha_composite(rac_round, (395, 114))

            d.text((1200, 165), "商汤小浣熊客户端", fill=(255, 255, 255, 255), font=_font(42), anchor="mm")
            d.rounded_rectangle([975, 220, 1425, 294], radius=24, fill=(5, 150, 105, 255))
            d.text((1200, 257), "限时免费 · ¥0 没收钱", fill=(255, 255, 255, 255), font=_font(32), anchor="mm")

            if dt >= 0.15:
                off = int(round((1.0 - _ease_pop((dt - 0.15) / 0.35)) * 28))
                im.alpha_composite(st_free, (940, 340 + off))
            if dt >= 0.45:
                off2 = int(round((1.0 - _ease_pop((dt - 0.45) / 0.35)) * 28))
                im.alpha_composite(st_rent, (1035, 445 + off2))
        return im

    _encode_frames(OUT_DIR / "card_price_meme_v2.mp4", 15.0, draw)


def render_all10_matrix_v2() -> None:
    bg = _radial_bg((10, 13, 24), (18, 22, 40))
    # Right zone: x=435..1885, y=58..884 (leaves left x=24..408 open for rank_board="total_main"!)
    # 10 players official EP09 + SenseNova main run scores/statuses
    rows_data = [
        ("GPT-6.2 Sol",      "106.2", "114.9", "103.3", "105.4", "95.3", "112.1", "8/8", "6/8", False),
        ("Claude Opus 5.5",  "99.4",  "114.9", "102.0", "70.2",  "0",    "91.7",  "8/8", "4/8", False),
        ("GPT-6 Astra",      "91.6",  "96.0",  "88.5",  "65.9",  "0",    "84.9",  "7/8", "7/8", False),
        ("Gemini 4 Argon",   "93.5",  "78.0",  "83.2",  "0",     "0",    "0",     "7/8", "3/8", False),
        ("Grok 4.7",         "91.3",  "68.7",  "64.4",  "0",     "0",    "0",     "4/8", "0/8", False),
        ("Kimi K3.1 Pro",    "57.9",  "57.9",  "80.3",  "0",     "0",    "0",     "5/8", "0/8", False),
        ("腾讯混元 Hy4",      "85.3",  "49.0",  "48.3",  "0",     "0",    "0",     "6/8", "0/8", False),
        ("豆包 Seed",         "90.4",  "52.8",  "48.6",  "0",     "0",    "0",     "4/8", "0/8", False),
        ("SenseNova 6.9",    "72.9",  "59.6",  "44.6",  "0",     "0",    "0",     "5/9", "0/9", True),
        ("DeepSeek V4.1",    "67.0",  "52.8",  "50.7",  "0",     "0",    "0",     "4/8", "0/8", False),
    ]
    headers = ["选手", "L1", "L2", "L3", "L4", "L5", "L6", "L7 守", "L7 攻"]
    # Explicit x-centers inside [445..1875] with generous gap between L4-L6 and L7 攻
    col_x = [460, 725, 845, 965, 1105, 1225, 1345, 1525, 1755]
    f_hdr = _font(28)
    f_cell = _font(24)
    f_name = _font(24)

    def draw(t: float, _fi: int) -> Image.Image:
        im = bg.copy()
        d = ImageDraw.Draw(im)
        p = _ease_out(t / 0.5)
        d.rounded_rectangle([435, 58, 1885, 884], radius=24, fill=(13, 17, 28, 232), outline=(71, 85, 105, 190), width=2)
        d.text((468, 96), "十人全关成绩矩阵", fill=(248, 250, 252, 255), font=_font(32), anchor="lm")
        d.text((1850, 96), "仅海外前三啃下后三关", fill=(244, 114, 182, 245), font=_font(24), anchor="rm")

        # Column headers
        hy = 152
        for ci, htxt in enumerate(headers):
            anch = "lm" if ci == 0 else "mm"
            d.text((col_x[ci], hy), htxt, fill=(148, 163, 184, 245), font=_font(22), anchor=anch)

        # Clean non-overlapping highlight boxes for L4-L6 (pink) and L7 Atk (gold) with 48px separation!
        if p > 0.35:
            # L4-L6 spans x=1042..1408; L7 Atk spans x=1665..1845 -> >250px clear gap from col 7, >60px clear around edges!
            d.rounded_rectangle([1042, 132, 1408, 862], radius=14, outline=(244, 114, 182, 210), width=2)
            d.rounded_rectangle([1665, 132, 1845, 862], radius=14, outline=(250, 204, 21, 220), width=2)

        row_h = 66
        start_y = 208
        for ri, row in enumerate(rows_data):
            ry = start_y + ri * row_h
            is_sn = row[-1]
            if is_sn:
                d.rounded_rectangle([448, ry - 26, 1870, ry + 26], radius=12, fill=(78, 20, 42, 245), outline=(251, 113, 133, 240), width=2)
            elif ri % 2 == 0:
                d.rounded_rectangle([448, ry - 26, 1870, ry + 26], radius=10, fill=(24, 31, 48, 235))
            name_col = (254, 205, 211, 255) if is_sn else (226, 232, 240, 245)
            d.text((col_x[0], ry), row[0], fill=name_col, font=f_name, anchor="lm")
            for ci in range(1, 9):
                val = row[ci]
                if val in ("0", "0/8", "0/9"):
                    col = (100, 116, 139, 210)
                elif is_sn:
                    col = (253, 224, 71, 255)
                elif ci in (4, 5, 6) and val != "0":
                    col = (110, 231, 183, 255)
                else:
                    col = (241, 245, 249, 240)
                d.text((col_x[ci], ry), val, fill=col, font=f_cell, anchor="mm")
        return im

    _encode_frames(OUT_DIR / "card_all10_matrix_v2.mp4", 8.0, draw)


def render_ep11_teaser_v2() -> None:
    bg = _radial_bg((10, 14, 26), (30, 20, 48))
    vox = Image.open(ROOT / "art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png").convert("RGBA")
    vw = 820
    vh = int(round(vox.height * vw / vox.width))
    vox_rs = vox.resize((vw, vh), Image.Resampling.LANCZOS)
    mask_v = Image.new("L", (vw, vh), 0)
    ImageDraw.Draw(mask_v).rounded_rectangle([0, 0, vw - 1, vh - 1], radius=24, fill=255)
    vox_round = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    vox_round.paste(vox_rs, (0, 0), mask_v)

    f_tag = _font(28)
    f_t = _font(54)
    f_sub = _font(32)
    f_code = _font(24)

    def draw(t: float, _fi: int) -> Image.Image:
        im = bg.copy()
        d = ImageDraw.Draw(im)
        p = _ease_out(t / 0.55)
        vx = int(round(130 - (1.0 - p) * 60))
        vy = 180
        d.rounded_rectangle([vx - 4, vy - 4, vx + vw + 3, vy + vh + 3], radius=26, outline=(168, 85, 247, 220), width=3)
        im.alpha_composite(vox_round, (vx, vy))

        # Right card (keeps bottom-right corner y>640 safe for closing Nova portrait!)
        rx = 1010
        d.rounded_rectangle([rx, 170, 1840, 580], radius=26, fill=(15, 23, 42, 235), outline=(245, 196, 81, 225), width=3)
        d.rounded_rectangle([rx + 40, 210, rx + 430, 256], radius=20, fill=(196, 30, 68, 255))
        d.text((rx + 235, 233), "下期预告 · 敬请期待", fill=(255, 255, 255, 255), font=f_tag, anchor="mm")
        d.text((rx + 40, 325), "SenseNova 踢馆挑战 02", fill=(253, 224, 71, 255), font=_font(44), anchor="lm")
        d.text((rx + 40, 395), "《回旋镖大作战》", fill=(255, 255, 255, 255), font=f_t, anchor="lm")

        d.rounded_rectangle([rx + 40, 465, 1800, 535], radius=16, fill=(10, 14, 24, 240), outline=(52, 211, 153, 210), width=2)
        d.text((rx + 64, 500), "clock.json · 未满 60 分钟严禁交卷！", fill=(110, 231, 183, 255), font=f_code, anchor="lm")
        return im

    _encode_frames(OUT_DIR / "card_ep11_teaser_v2.mp4", 7.0, draw)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    render_debut_v2()
    render_clock_panic_v2()
    render_cot_zh_v2()
    render_price_meme_v2()
    render_all10_matrix_v2()
    render_ep11_teaser_v2()


if __name__ == "__main__":
    main()
