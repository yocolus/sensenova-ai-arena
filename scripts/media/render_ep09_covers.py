#!/usr/bin/env python3
"""生成 3 版「零方框极简高冲击」B 站 16:9 封面与手机双列缩略图预检：
设计规范：
- 全画幅彻底零矩形框 / 零圆角胶囊 / 零圆圈边框（完全靠立体强描边 + 渐变压暗保证对比度）；
- 仅保留 4 层纯视觉要素：
  1. 半透 3D 造桥实机底图（裁掉游戏边角 HUD，桥体与重车清晰可见）；
  2. 左上角无框透明哭泣 Opus + 裂纹闪电线 + 纯描边文字「Opus 拆桥梦碎」；
  3. 中心左侧超大号 4:3 安全区纯描边金字「国模第一？」+ 单行重点色副标；
  4. 右侧大幅透明立绘（白色贴纸边缘高光，叉腰得意 / 最萌开心 / 安全帽全身）。
"""
from __future__ import annotations

import base64
import io
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
EP_DIR = ROOT / "video_ep09"
RENDERS = EP_DIR / "renders"
OUT_DIR = EP_DIR / "output"
TMP_DIR = RENDERS / "_cover_tmp"


def _extract_frame_b64(mp4_name: str, t_s: float) -> str:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    dst = TMP_DIR / f"{Path(mp4_name).stem}_{t_s:.2f}.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{t_s:.2f}", "-i", str(RENDERS / mp4_name),
        "-vframes", "1", "-vf", "crop=iw:ih-120:0:120", "-q:v", "2", str(dst),
    ], check=True)
    return "data:image/jpeg;base64," + base64.b64encode(dst.read_bytes()).decode("ascii")


def _trimmed_b64(rel_path: str, max_h: int = 1040, crop_top_frac: float | None = None) -> str:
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


def _build_common_css(smiley_b64: str) -> str:
    return f"""
@font-face {{
  font-family: "SmileySans";
  src: url("{smiley_b64}") format("opentype");
  font-weight: 100 900;
  font-style: normal;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1920px; height: 1080px; overflow: hidden;
  font-family: "SmileySans", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
  background: #0B0D1C;
}}
.canvas {{
  position: relative; width: 1920px; height: 1080px; overflow: hidden;
  background: linear-gradient(125deg, #0D1025 0%, #19112E 52%, #291025 100%);
}}
.bg-3d {{
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
  object-position: center 55%;
  transform: scale(1.06);
  filter: saturate(1.25) contrast(1.08);
}}
.veil-left {{
  position: absolute; inset: 0; z-index: 2;
  background:
    linear-gradient(96deg, rgba(10,12,26,0.84) 0%, rgba(15,14,32,0.58) 44%, rgba(12,12,24,0.16) 78%, rgba(12,10,20,0.34) 100%),
    linear-gradient(180deg, rgba(10,12,24,0.40) 0%, rgba(10,12,24,0.0) 35%, rgba(10,12,24,0.30) 100%);
}}
.char-aura {{
  position: absolute; right: 60px; bottom: 0; width: 880px; height: 920px; border-radius: 50%; z-index: 3;
  background: radial-gradient(circle, rgba(244,63,94,0.34) 0%, rgba(251,191,36,0.14) 48%, transparent 74%);
}}
.sticker {{
  filter:
    drop-shadow(0 0 4px rgba(255,255,255,0.98))
    drop-shadow(0 0 9px rgba(255,255,255,0.92))
    drop-shadow(0 16px 32px rgba(0,0,0,0.72));
}}
.stroke-sub {{
  paint-order: stroke fill;
  -webkit-text-stroke: 17px #0A0D18;
  text-shadow: 0 9px 0 #0A0D18, 0 16px 30px rgba(0,0,0,0.90);
}}
.stroke-shatter {{
  paint-order: stroke fill;
  -webkit-text-stroke: 14px #1C050A;
  text-shadow: 0 7px 0 #7F1D1D, 0 14px 26px rgba(0,0,0,0.90);
}}
.opus-float {{
  position: absolute; left: 262px; top: 28px; z-index: 6;
  display: flex; align-items: center; gap: 18px;
}}
.opus-spr-wrap {{
  position: relative; width: 288px; height: 288px;
  display: flex; align-items: center; justify-content: center;
}}
.opus-spr-wrap img {{
  position: relative; height: 284px; width: auto; z-index: 2;
  filter: drop-shadow(0 0 4px rgba(255,255,255,0.96)) drop-shadow(0 14px 28px rgba(0,0,0,0.82));
}}
.shatter-svg {{
  position: absolute; inset: -20px; width: 328px; height: 328px; z-index: 3; pointer-events: none;
}}
.opus-title {{
  font-family: "SmileySans", "PingFang SC", "Hiragino Sans GB", sans-serif;
  font-size: 92px; font-weight: 900; line-height: 1.04; letter-spacing: 2px;
  color: #FFE4E6;
  transform: rotate(-3deg);
}}
.opus-title .accent {{ color: #FF5A79; }}
.opus-sub-bare {{
  font-family: "SmileySans", "PingFang SC", "Hiragino Sans GB", sans-serif;
  margin-top: 26px;
  font-size: 50px; font-weight: 900; letter-spacing: 1px; color: #FDBA74;
  paint-order: stroke fill; -webkit-text-stroke: 10px #0A0D18;
  text-shadow: 0 5px 14px rgba(0,0,0,0.88);
}}
.copy-box {{
  position: absolute; left: 262px; top: 344px; width: 960px; z-index: 7;
}}
.hero-q {{
  font-family: "SmileySans", "PingFang SC", "Hiragino Sans GB", sans-serif;
  position: relative; display: inline-block;
  font-size: 214px; font-weight: 900; line-height: 1.02; letter-spacing: 2px;
  white-space: nowrap;
  background: linear-gradient(180deg, #FFF9C4 0%, #FFE135 50%, #F59E0B 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}}
.hero-q::before {{
  content: attr(data-text);
  position: absolute; inset: 0; z-index: -1;
  -webkit-text-stroke: 24px #0A0D18;
  text-shadow: 0 13px 0 #7F1D1D, 0 22px 44px rgba(0,0,0,0.92);
  -webkit-text-fill-color: #0A0D18;
}}
.sub-hook {{
  font-family: "SmileySans", "PingFang SC", "Hiragino Sans GB", sans-serif;
  margin-top: 22px;
  font-size: 108px; font-weight: 900; line-height: 1.12; letter-spacing: 2px; color: #FFFFFF;
  white-space: nowrap;
}}
.c-red {{ color: #FF5A79; }}
.c-cyan {{ color: #38BDF8; }}
.c-gold {{ color: #FFE135; }}
.char-stage {{
  position: absolute; right: 128px; bottom: -26px; width: 730px; height: 1010px;
  display: flex; align-items: flex-end; justify-content: center; z-index: 6;
}}
.char-stage img {{
  max-height: 980px; width: auto; object-fit: contain;
}}
"""


COMMON_CSS = ""

SHATTER_SVG = """
<svg class="shatter-svg" viewBox="0 0 264 264" fill="none">
  <path d="M132 10 L122 50 L144 72" stroke="#FDE047" stroke-width="4.5" stroke-opacity="0.88" stroke-linecap="round"/>
  <path d="M242 82 L202 102 L188 122" stroke="#FFFFFF" stroke-width="3.5" stroke-opacity="0.78" stroke-linecap="round"/>
  <path d="M20 96 L58 112 L70 132" stroke="#FDE047" stroke-width="4" stroke-opacity="0.82" stroke-linecap="round"/>
</svg>
"""


def html_cover_smug_opus(bg_3d: str, spr_nova: str, spr_opus_cry: str, css: str = COMMON_CSS) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="canvas">
  <img class="bg-3d" style="opacity:0.58;" src="{bg_3d}" />
  <div class="veil-left"></div>
  <div class="char-aura"></div>

  <div class="opus-float">
    <div class="opus-spr-wrap">
      <img src="{spr_opus_cry}" />
      {SHATTER_SVG}
    </div>
    <div>
      <div class="opus-title stroke-shatter">Opus <span class="accent">拆桥梦碎</span></div>
      <div class="opus-sub-bare">97.9% 零断杆硬扛重锤</div>
    </div>
  </div>

  <div class="copy-box">
    <div class="hero-q" data-text="国模第一？">国模第一？</div>
    <div class="sub-hook stroke-sub">少用<span class="c-gold">50分钟</span></div>
    <div class="sub-hook stroke-sub" style="margin-top:10px;"><span class="c-red">少花¥3300反杀!</span></div>
  </div>

  <div class="char-stage">
    <img class="sticker" src="{spr_nova}" />
  </div>
</div></body></html>"""


def html_cover_happy_cute(bg_3d: str, spr_nova_happy: str, spr_opus_cry: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{COMMON_CSS}</style></head>
<body><div class="canvas">
  <img class="bg-3d" style="opacity:0.56;" src="{bg_3d}" />
  <div class="veil-left"></div>
  <div class="char-aura" style="background:radial-gradient(circle, rgba(251,113,133,0.40) 0%, rgba(56,189,248,0.16) 50%, transparent 74%);"></div>

  <div class="opus-float">
    <div class="opus-spr-wrap">
      <img src="{spr_opus_cry}" />
      {SHATTER_SVG}
    </div>
    <div>
      <div class="opus-title stroke-shatter">Opus <span class="accent">拆桥梦碎</span></div>
      <div class="opus-sub-bare">砍掉 1 层反倒更耐砸</div>
    </div>
  </div>

  <div class="copy-box">
    <div class="hero-q stroke-mega">国模第一？</div>
    <div class="sub-hook stroke-sub">吓交卷 6 次 <span class="c-cyan">笑眯眯反杀!</span></div>
  </div>

  <div class="char-stage" style="right:160px;">
    <img class="sticker" src="{spr_nova_happy}" />
  </div>
</div></body></html>"""


def html_cover_hardhat(bg_van: str, spr_debut: str, spr_opus_cry: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{COMMON_CSS}</style></head>
<body><div class="canvas">
  <img class="bg-3d" style="opacity:0.56;" src="{bg_van}" />
  <div class="veil-left"></div>
  <div class="char-aura"></div>

  <div class="opus-float">
    <div class="opus-spr-wrap">
      <img src="{spr_opus_cry}" />
      {SHATTER_SVG}
    </div>
    <div>
      <div class="opus-title stroke-shatter">Opus <span class="accent">拆桥梦碎</span></div>
      <div class="opus-sub-bare">商汤 SenseNova 6.9 踢馆实测</div>
    </div>
  </div>

  <div class="copy-box">
    <div class="hero-q stroke-mega">国模第一？</div>
    <div class="sub-hook stroke-sub">新 AI 娘踢馆 <span class="c-red">少用50分!</span></div>
  </div>

  <div class="char-stage" style="right:180px; height:1020px;">
    <img class="sticker" style="max-height:995px;" src="{spr_debut}" />
  </div>
</div></body></html>"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bg_overtime = _extract_frame_b64("clip09_L7_overtime_hero_v4.mp4", 3.80)
    spr_smug = _trimmed_b64("art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_叉腰得意.png", max_h=990)
    spr_opus_cry = _trimmed_b64("art/guest_expressions/Opus/伤心.png", max_h=340, crop_top_frac=0.74)
    smiley_b64 = _font_b64("video_ep09/assets/fonts/SmileySans-Oblique.otf")
    html = html_cover_smug_opus(bg_overtime, spr_smug, spr_opus_cry, css=_build_common_css(smiley_b64))

    out_p = OUT_DIR / "EP09_cover_16x9.png"
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(120)
        pg.screenshot(path=str(out_p), type="png")
        br.close()

    for old_name in (
        "EP09_cover_v2_smug_opus_shatter.png",
        "EP09_cover_v2_happy_cute.png",
        "EP09_cover_C_hardhat_challenger.png",
    ):
        (OUT_DIR / old_name).unlink(missing_ok=True)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"✅ 已生成唯一最终零方框封面: {out_p}")


if __name__ == "__main__":
    main()
