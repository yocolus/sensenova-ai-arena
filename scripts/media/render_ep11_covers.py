#!/usr/bin/env python3
"""生成 EP11《回旋镖大作战》电影海报级高冲击 B 站 16:9 封面 + 手机缩略图/4:3 安全区 QA 图。

视觉设计（短大字 + 强电影光效）：
- 晚霞天桥 18.55s 碰撞高光实机底图（裁净 HUD，强景深 + 左侧柔焦压暗 + 右中金色高光保留）
- 多层二次元海报 VFX：径向速度线 + 多层发光绯金回旋镖月牙残影弧 + 飘浮金色火星余烬
- 大幅慌张 SenseNova（脸、耳与红金三叶镖超清放大，暖金逆光 + 白色贴纸描边）
- 极短超大号立体字（全部严格处于 4:3 安全区 x ∈ [265..1075] 内）：
    自己人啊!
    躲自家镖?!
"""
from __future__ import annotations

import base64
import io
import math
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
EP_DIR = ROOT / "video_ep11"
RENDERS = EP_DIR / "renders"
OUT_DIR = EP_DIR / "output"
TMP_DIR = RENDERS / "_cover_tmp"


def _extract_frame_b64(mp4_name: str, t_s: float) -> str:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    dst = TMP_DIR / f"{Path(mp4_name).stem}_{t_s:.2f}.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{t_s:.2f}", "-i", str(RENDERS / mp4_name),
        "-vframes", "1", "-vf", "crop=iw:ih-150:0:150", "-q:v", "2", str(dst),
    ], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(dst.read_bytes()).decode("ascii")


def _trimmed_b64(rel_path: str, max_h: int = 1160, crop_top_frac: float | None = None) -> str:
    im = Image.open(ROOT / rel_path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if crop_top_frac is not None and 0.2 < crop_top_frac < 1.0:
        im = im.crop((0, 0, im.width, int(round(im.height * crop_top_frac))))
    if im.height > max_h:
        nw = int(round(im.width * max_h / im.height))
        im = im.resize((nw, max_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _font_b64(rel_path: str) -> str:
    data = (ROOT / rel_path).read_bytes()
    return "data:font/otf;base64," + base64.b64encode(data).decode("ascii")


def _speedlines_svg() -> str:
    cx, cy = 1280, 420
    parts = []
    for i in range(44):
        ang = (i / 44.0) * math.pi * 2.0
        r_in = 360 + (i % 4) * 70
        r_out = 1380
        w = 2.0 + (i % 3) * 1.8
        op = 0.08 if i % 2 else 0.16
        x1, y1 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x2, y2 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        col = "#FFE8A3" if i % 3 == 0 else "#FF6B8A"
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w:.1f}" stroke-opacity="{op:.2f}"/>')
    return "\n".join(parts)


def _embers_svg() -> str:
    pts = [
        (330, 210, 8, "#FFE135", 0.9), (460, 145, 5, "#FFFFFF", 0.8), (640, 260, 6, "#FF7592", 0.85),
        (880, 175, 10, "#FFE135", 0.92), (1020, 310, 6, "#FFFFFF", 0.85), (1120, 140, 9, "#FF5A79", 0.88),
        (360, 865, 7, "#FFE135", 0.8), (590, 920, 11, "#FF7592", 0.78), (790, 840, 6, "#FFFFFF", 0.88),
        (960, 905, 8, "#FFE135", 0.85), (1140, 820, 5, "#FFD166", 0.82), (1560, 165, 9, "#FFE135", 0.92),
        (1620, 345, 6, "#FFFFFF", 0.86), (1490, 250, 5, "#FF7592", 0.9),
    ]
    return "\n".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" fill-opacity="{o}"/>'
        for x, y, r, c, o in pts
    )


def build_html(bg_3d: str, spr_nova: str, smiley_b64: str) -> str:
    speedlines = _speedlines_svg()
    embers = _embers_svg()
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{
  font-family: "SmileySans";
  src: url("{smiley_b64}") format("opentype");
  font-weight: 100 900;
  font-style: normal;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1920px; height: 1080px; overflow: hidden;
  font-family: "SmileySans", "PingFang SC", "Noto Sans SC", sans-serif;
  -webkit-font-smoothing: antialiased;
  background: #0D0B1D;
}}
.canvas {{
  position: relative; width: 1920px; height: 1080px; overflow: hidden;
  background: #140D24;
}}
.bg-3d {{
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
  object-position: center 46%;
  transform: scale(1.09);
  filter: saturate(1.42) contrast(1.14) brightness(0.88);
}}
.bg-bokeh {{
  position: absolute; left: 0; top: 0; width: 58%; height: 100%; z-index: 2;
  backdrop-filter: blur(5px);
  -webkit-mask-image: linear-gradient(90deg, rgba(0,0,0,1) 0%, rgba(0,0,0,0.9) 55%, rgba(0,0,0,0) 100%);
  mask-image: linear-gradient(90deg, rgba(0,0,0,1) 0%, rgba(0,0,0,0.9) 55%, rgba(0,0,0,0) 100%);
}}
.veil {{
  position: absolute; inset: 0; z-index: 3;
  background:
    radial-gradient(circle at 70% 42%, rgba(255,196,61,0.30) 0%, rgba(255,70,115,0.22) 32%, transparent 64%),
    linear-gradient(95deg, rgba(11,12,28,0.86) 0%, rgba(24,11,34,0.62) 42%, rgba(22,10,24,0.12) 72%, rgba(16,10,26,0.34) 100%),
    linear-gradient(180deg, rgba(12,10,26,0.30) 0%, rgba(0,0,0,0) 35%, rgba(10,9,24,0.45) 100%);
}}
.vfx-svg {{
  position: absolute; inset: 0; width: 1920px; height: 1080px; z-index: 4; pointer-events: none;
}}
.char-aura {{
  position: absolute; right: 120px; bottom: -20px; width: 880px; height: 980px; border-radius: 50%; z-index: 5;
  background: radial-gradient(circle, rgba(255,223,81,0.42) 0%, rgba(255,77,109,0.30) 42%, transparent 72%);
}}
.char-stage {{
  position: absolute; right: 118px; bottom: -56px; width: 780px; height: 1150px;
  display: flex; align-items: flex-end; justify-content: center; z-index: 6;
}}
.char-stage img {{
  max-height: 1140px; width: auto; object-fit: contain;
  filter:
    drop-shadow(0 0 6px rgba(255,255,255,0.98))
    drop-shadow(0 0 14px rgba(255,232,163,0.90))
    drop-shadow(0 24px 44px rgba(0,0,0,0.75));
}}
.copy-box {{
  position: absolute; left: 296px; top: 300px; width: 840px; z-index: 8;
  transform: rotate(-3deg);
}}
.hero-wrap {{
  position: relative;
  display: inline-block;
  white-space: nowrap;
  isolation: isolate;
}}
.hero-stroke {{
  position: relative; z-index: 1;
  font-size: 262px; font-weight: 900; line-height: 0.98; letter-spacing: -2px;
  white-space: nowrap;
  color: #0B0F24;
  -webkit-text-stroke: 32px #0B0F24;
  text-shadow: 0 16px 0 #881337, 0 28px 50px rgba(0,0,0,0.95);
}}
.hero-fill {{
  position: absolute; inset: 0; z-index: 2;
  font-size: 262px; font-weight: 900; line-height: 0.98; letter-spacing: -2px;
  white-space: nowrap;
  background: linear-gradient(180deg, #FFFFFF 0%, #FFF7D1 46%, #FFD43B 82%, #F59E0B 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}}
.hero-accent {{
  position: relative;
  font-size: 142px; font-weight: 900; line-height: 1.08; letter-spacing: 3px;
  color: #FFE135;
  white-space: nowrap;
  margin-top: 34px;
  margin-left: 16px;
  paint-order: stroke fill;
  -webkit-text-stroke: 22px #0B0F24;
  text-shadow: 0 11px 0 #4C0519, 0 22px 42px rgba(0,0,0,0.92);
}}
.hero-accent .cyan {{ color: #67E8F9; }}
.hero-accent .red {{ color: #FF5A79; }}
</style></head>
<body><div class="canvas">
  <img class="bg-3d" src="{bg_3d}" />
  <div class="bg-bokeh"></div>
  <div class="veil"></div>

  <svg class="vfx-svg" viewBox="0 0 1920 1080" fill="none">
    <defs>
      <filter id="glowWide" x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="16" result="b"/>
        <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="glowSoft" x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="6"/>
      </filter>
      <linearGradient id="arcGrad" x1="1500" y1="180" x2="220" y2="760" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#FFE135" stop-opacity="0.98"/>
        <stop offset="48%" stop-color="#FF3D68" stop-opacity="0.92"/>
        <stop offset="100%" stop-color="#FF7592" stop-opacity="0.0"/>
      </linearGradient>
    </defs>

    <!-- Radial anime speedlines -->
    {speedlines}

    <!-- Sweeping luminous crimson-gold energy crescent flowing from boomerang -->
    <path d="M 1420 195 C 990 12, 340 125, 225 565 C 165 785, 345 965, 760 950 C 445 910, 315 745, 365 550 C 455 215, 975 110, 1420 195 Z"
          fill="url(#arcGrad)" filter="url(#glowWide)" opacity="0.88"/>
    <path d="M 1420 195 C 960 28, 355 155, 255 565"
          stroke="#FFF7D1" stroke-width="10" stroke-linecap="round" opacity="0.90" filter="url(#glowSoft)"/>

    <!-- Floating embers -->
    {embers}
  </svg>

  <div class="char-aura"></div>

  <div class="char-stage">
    <img src="{spr_nova}" />
  </div>

  <div class="copy-box">
    <div class="hero-wrap">
      <div class="hero-stroke">自己人啊!</div>
      <div class="hero-fill">自己人啊!</div>
    </div>
    <div class="hero-accent"><span class="red">躲</span><span class="cyan">自家镖</span>?!</div>
  </div>
</div></body></html>"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bg_3d = _extract_frame_b64("ep11_04_vs_astra_win.mp4", 18.55)
    spr_nova = _trimmed_b64(
        "art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_躲自家镖慌张.png",
        max_h=1160,
        crop_top_frac=0.80,
    )
    smiley_b64 = _font_b64("video_ep09/assets/fonts/SmileySans-Oblique.otf")

    html = build_html(bg_3d, spr_nova, smiley_b64)
    out_p = OUT_DIR / "EP11_cover_16x9.png"
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.evaluate("() => document.fonts.ready")
        pg.wait_for_timeout(180)
        pg.screenshot(path=str(out_p), type="png")
        br.close()

    full = Image.open(out_p).convert("RGB")
    safe = full.copy()
    sd = ImageDraw.Draw(safe)
    for y in range(0, 1080, 28):
        sd.line([(240, y), (240, min(1080, y + 14))], fill=(56, 189, 248), width=5)
        sd.line([(1680, y), (1680, min(1080, y + 14))], fill=(56, 189, 248), width=5)
    mobile_thumb = full.resize((320, 180), Image.Resampling.LANCZOS)
    qa = Image.new("RGB", (1920, 1080 + 230), (15, 23, 42))
    qa.paste(safe, (0, 0))
    qa.paste(mobile_thumb, (40, 1105))
    qa.paste(full.crop((240, 0, 1680, 1080)).resize((240, 180), Image.Resampling.LANCZOS), (400, 1105))
    qa.save("/tmp/qa_ep11_cover_mobile.jpg", quality=92)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"✅ Generated cinematic EP11 cover: {out_p} and mobile QA: /tmp/qa_ep11_cover_mobile.jpg")


if __name__ == "__main__":
    main()
