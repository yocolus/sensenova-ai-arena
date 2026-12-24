#!/usr/bin/env python3
"""生成 EP10《纸上谈兵 · 十号插班生》B 站 16:9 封面 + 4:3 安全区/手机缩略图 QA 图。

视觉规范对齐 scripts/media/render_ep11_covers.py：
- 兰亭黑 SC Heavy 超粗立体字（无框、厚黑描边 + 绯红硬投影 + 金白渐变）
- 全部主标题、副标签与人物主体严格落在 4:3 中央安全区 x ∈ [240, 1680]
- 背景：樱花坡双巨人八弓 3D 实机高光帧（裁去顶部 HUD）
- 主视觉：右侧 SenseNova 熏黑/叉腰定制立绘（统一画风），左上无框贴纸千问大小姐无语 + DeepSeek 震惊
"""
from __future__ import annotations

import base64
import io
import math
import shutil
import struct
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
EP_DIR = ROOT / "video_ep10"
RENDERS = EP_DIR / "renders" / "clips"
OUT_DIR = EP_DIR / "output"
TMP_DIR = EP_DIR / "renders" / "_cover_tmp"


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


def _extract_ttc_face(ttc_path: Path, index: int, out_path: Path) -> Path:
    data = ttc_path.read_bytes()
    tag, _major, _minor, num_fonts = struct.unpack_from(">4sHHI", data, 0)
    if tag != b"ttcf":
        raise ValueError(f"Not a TTC file: {ttc_path}")
    offsets = struct.unpack_from(f">{num_fonts}I", data, 12)
    off = offsets[index]
    sfnt_ver, num_tables = struct.unpack_from(">4sH", data, off)
    tables = []
    for i in range(num_tables):
        t_tag, t_csum, t_off, t_len = struct.unpack_from(">4sIII", data, off + 12 + i * 16)
        tables.append((t_tag, t_csum, data[t_off:t_off + t_len], t_len))
    header = struct.pack(">4sH", sfnt_ver, num_tables) + data[off + 6:off + 12]
    cur_off = 12 + 16 * num_tables
    records = []
    blobs = []
    for t_tag, t_csum, blob, t_len in tables:
        pad = (4 - (t_len % 4)) % 4
        records.append(struct.pack(">4sIII", t_tag, t_csum, cur_off, t_len))
        blobs.append(blob + b"\x00" * pad)
        cur_off += t_len + pad
    out_path.write_bytes(header + b"".join(records) + b"".join(blobs))
    return out_path


def _load_display_font_b64() -> tuple[str, str, str]:
    assets_root = Path("/System/Library/AssetsV2")
    matches = sorted(assets_root.glob("**/Lantinghei.ttc")) if assets_root.exists() else []
    if matches:
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        extracted = _extract_ttc_face(matches[0], 2, TMP_DIR / "LantingheiSC-Heavy.ttf")
        uri = "data:font/ttf;base64," + base64.b64encode(extracted.read_bytes()).decode("ascii")
        return "LantingheiHeavy", uri, "truetype"
    fallback = ROOT / "video_ep09/assets/fonts/SmileySans-Oblique.otf"
    uri = "data:font/otf;base64," + base64.b64encode(fallback.read_bytes()).decode("ascii")
    return "SmileySansFallback", uri, "opentype"


def _speedlines_svg() -> str:
    cx, cy = 1280, 440
    parts = []
    for i in range(44):
        ang = (i / 44.0) * math.pi * 2.0
        r_in = 380 + (i % 4) * 65
        r_out = 1380
        w = 2.0 + (i % 3) * 1.6
        op = 0.06 if i % 2 else 0.13
        x1, y1 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x2, y2 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        col = "#FFE8A3" if i % 3 == 0 else "#FF6B8A"
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="{w:.1f}" stroke-opacity="{op:.2f}"/>'
        )
    return "\n".join(parts)


def _embers_svg() -> str:
    pts = [
        (300, 170, 7, "#FFE135", 0.88), (470, 120, 5, "#FFFFFF", 0.82), (690, 210, 6, "#FF7592", 0.84),
        (920, 155, 9, "#FFE135", 0.90), (1040, 290, 6, "#FFFFFF", 0.85), (1120, 130, 8, "#FF5A79", 0.86),
        (340, 915, 7, "#FFE135", 0.82), (590, 965, 10, "#FF7592", 0.78), (790, 895, 6, "#FFFFFF", 0.88),
        (960, 935, 8, "#FFE135", 0.85), (1140, 855, 5, "#FFD166", 0.82), (1560, 175, 9, "#FFE135", 0.92),
        (1610, 355, 6, "#FFFFFF", 0.86), (1490, 250, 5, "#FF7592", 0.90),
    ]
    return "\n".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" fill-opacity="{o}"/>'
        for x, y, r, c, o in pts
    )


def build_html(
    bg_3d: str,
    spr_nova: str,
    spr_qwen: str,
    spr_ds: str,
    font_family: str,
    font_uri: str,
    font_fmt: str,
) -> str:
    speedlines = _speedlines_svg()
    embers = _embers_svg()
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{
  font-family: "{font_family}";
  src: url("{font_uri}") format("{font_fmt}");
  font-weight: 100 900;
  font-style: normal;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1920px; height: 1080px; overflow: hidden;
  font-family: "{font_family}", "PingFang SC", sans-serif;
  -webkit-font-smoothing: antialiased;
  background: #0D0B1D;
}}
.canvas {{
  position: relative; width: 1920px; height: 1080px; overflow: hidden;
  background: #140D24;
}}
.bg-3d {{
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
  object-position: center 44%;
  transform: scale(1.06);
  filter: saturate(1.38) contrast(1.10) brightness(1.00);
}}
.bg-bokeh {{
  position: absolute; left: 0; top: 0; width: 56%; height: 100%; z-index: 2;
  backdrop-filter: blur(2.6px);
  -webkit-mask-image: linear-gradient(90deg, rgba(0,0,0,1) 0%, rgba(0,0,0,0.88) 52%, rgba(0,0,0,0) 100%);
  mask-image: linear-gradient(90deg, rgba(0,0,0,1) 0%, rgba(0,0,0,0.88) 52%, rgba(0,0,0,0) 100%);
}}
.veil {{
  position: absolute; inset: 0; z-index: 3;
  background:
    radial-gradient(circle at 71% 42%, rgba(255,196,61,0.28) 0%, rgba(255,70,115,0.18) 34%, transparent 66%),
    linear-gradient(95deg, rgba(11,12,28,0.74) 0%, rgba(24,11,34,0.48) 44%, rgba(22,10,24,0.06) 74%, rgba(16,10,26,0.26) 100%),
    linear-gradient(180deg, rgba(12,10,26,0.22) 0%, rgba(0,0,0,0) 35%, rgba(10,9,24,0.38) 100%);
}}
.vfx-svg {{
  position: absolute; inset: 0; width: 1920px; height: 1080px; z-index: 4; pointer-events: none;
}}
.char-aura {{
  position: absolute; right: 170px; bottom: -20px; width: 820px; height: 960px; border-radius: 50%; z-index: 5;
  background: radial-gradient(circle, rgba(255,223,81,0.44) 0%, rgba(255,77,109,0.28) 44%, transparent 72%);
}}
.char-stage {{
  position: absolute; right: 175px; bottom: -40px; width: 680px; height: 1120px;
  display: flex; align-items: flex-end; justify-content: center; z-index: 6;
}}
.char-stage img {{
  max-height: 1090px; max-width: 680px; width: auto; height: auto; object-fit: contain;
  filter:
    drop-shadow(0 0 6px rgba(255,255,255,0.98))
    drop-shadow(0 0 14px rgba(255,232,163,0.88))
    drop-shadow(0 24px 44px rgba(0,0,0,0.74));
}}
.cameo-aura {{
  position: absolute; left: 248px; top: 38px; width: 650px; height: 390px; border-radius: 50%; z-index: 5;
  background: radial-gradient(circle, rgba(196,178,255,0.28) 0%, rgba(103,232,249,0.20) 46%, transparent 72%);
}}
.cameo-wrap {{
  position: absolute; left: 0; top: 0; width: 100%; height: 100%; z-index: 7; pointer-events: none;
}}
.cameo-img {{
  position: absolute; object-fit: contain;
  -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,1) 0%, rgba(0,0,0,1) 76%, rgba(0,0,0,0) 100%);
  mask-image: linear-gradient(180deg, rgba(0,0,0,1) 0%, rgba(0,0,0,1) 76%, rgba(0,0,0,0) 100%);
  filter:
    drop-shadow(0 0 4px rgba(255,255,255,0.98))
    drop-shadow(0 0 10px rgba(255,255,255,0.78))
    drop-shadow(0 16px 28px rgba(0,0,0,0.68));
}}
.copy-box {{
  position: absolute; left: 254px; top: 458px; width: 880px; z-index: 8;
  transform: rotate(-2.2deg);
  transform-origin: left center;
}}
.hero-wrap {{
  position: relative; display: inline-block; white-space: nowrap; isolation: isolate;
}}
.hero-stroke {{
  position: relative; z-index: 1;
  font-family: "{font_family}", "PingFang SC", sans-serif;
  font-size: 120px; font-weight: 900; line-height: 1.06; letter-spacing: -1px;
  white-space: nowrap; color: #0B0F24;
  -webkit-text-stroke: 22px #0B0F24;
  text-shadow: 0 13px 0 #881337, 0 24px 40px rgba(0,0,0,0.92);
}}
.hero-fill {{
  position: absolute; inset: 0; z-index: 2;
  font-family: "{font_family}", "PingFang SC", sans-serif;
  font-size: 120px; font-weight: 900; line-height: 1.06; letter-spacing: -1px;
  white-space: nowrap;
  background: linear-gradient(180deg, #FFFFFF 0%, #FFF7D1 44%, #FFD43B 82%, #F59E0B 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}}
.hero-accent {{
  position: relative;
  font-family: "{font_family}", "PingFang SC", sans-serif;
  font-size: 114px; font-weight: 900; line-height: 1.12; letter-spacing: 1px;
  white-space: nowrap; margin-top: 20px; margin-left: 6px;
  paint-order: stroke fill;
  -webkit-text-stroke: 18px #0B0F24;
  text-shadow: 0 11px 0 #4C0519, 0 20px 36px rgba(0,0,0,0.90);
}}
.red {{ color: #FF5A79; }}
.gold {{ color: #FFE135; }}
.sub-pill {{
  display: inline-flex; align-items: center; gap: 12px;
  margin-top: 34px; margin-left: 10px;
  padding: 14px 30px; border-radius: 999px;
  background: rgba(11, 16, 36, 0.88);
  border: 3px solid #FFDE78;
  box-shadow: 0 10px 26px rgba(0,0,0,0.68);
  font-size: 34px; font-weight: 800; color: #F7F8FF; letter-spacing: 1px;
  white-space: nowrap;
}}
.sub-pill .dot {{
  width: 14px; height: 14px; border-radius: 50%; background: #FF7596; display: inline-block;
}}
</style></head>
<body><div class="canvas">
  <img class="bg-3d" src="{bg_3d}" />
  <div class="bg-bokeh"></div>
  <div class="veil"></div>

  <svg class="vfx-svg" viewBox="0 0 1920 1080" fill="none">
    <defs>
      <filter id="glowSoft" x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="6"/>
      </filter>
    </defs>
    {speedlines}
    {embers}
  </svg>

  <div class="char-aura"></div>
  <div class="char-stage">
    <img src="{spr_nova}" />
  </div>

  <div class="cameo-aura"></div>
  <div class="cameo-wrap">
    <img class="cameo-img" src="{spr_qwen}" style="left:282px; top:96px; height:340px; transform:rotate(-4deg);" />
    <img class="cameo-img" src="{spr_ds}" style="left:555px; top:112px; height:324px; transform:rotate(4deg);" />
  </div>

  <div class="copy-box">
    <div class="hero-wrap">
      <div class="hero-stroke">单挑20:0进前三</div>
      <div class="hero-fill">单挑20:0进前三</div>
    </div>
    <div class="hero-accent"><span class="red">闯关8秒</span><span class="gold">自爆?!</span></div>
    <div class="sub-pill"><span class="dot"></span>SenseNova 6.9 Flash · 940块双巨人八弓</div>
  </div>
</div></body></html>"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bg_3d = _extract_frame_b64("duel_sn_qwen_sakura.mp4", 12.5)
    spr_nova = _trimmed_b64(
        "art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_炮仗自爆熏黑.png",
        max_h=1120,
        crop_top_frac=0.88,
    )
    spr_qwen = _trimmed_b64("art/guest_expressions/Qwen/大小姐_无语.png", max_h=480, crop_top_frac=0.72)
    spr_ds = _trimmed_b64("art/guest_expressions/DeepSeek/震惊.png", max_h=480, crop_top_frac=0.74)
    font_family, font_uri, font_fmt = _load_display_font_b64()

    html = build_html(bg_3d, spr_nova, spr_qwen, spr_ds, font_family, font_uri, font_fmt)
    out_p = OUT_DIR / "EP10_cover_v9.png"
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.evaluate("() => document.fonts.ready")
        loaded = pg.evaluate("() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        print(f"loaded fonts: {loaded}")
        pg.wait_for_timeout(180)
        pg.screenshot(path=str(out_p), type="png")
        br.close()

    full = Image.open(out_p).convert("RGB")
    safe = full.copy()
    sd = ImageDraw.Draw(safe)
    for y in range(0, 1080, 28):
        sd.line([(240, y), (240, min(1080, y + 14))], fill=(56, 189, 248), width=5)
        sd.line([(1680, y), (1680, min(1080, y + 14))], fill=(56, 189, 248), width=5)
    mobile_thumb = full.resize((384, 216), Image.Resampling.LANCZOS)
    qa = Image.new("RGB", (1920, 1080 + 260), (15, 23, 42))
    qa.paste(safe, (0, 0))
    qa.paste(mobile_thumb, (40, 1102))
    qa.paste(full.crop((240, 0, 1680, 1080)).resize((288, 216), Image.Resampling.LANCZOS), (464, 1102))
    qa_path = OUT_DIR / "EP10_cover_v9_qa.jpg"
    qa.save(qa_path, quality=92)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"✅ Generated {out_p} and {qa_path}")


if __name__ == "__main__":
    main()
