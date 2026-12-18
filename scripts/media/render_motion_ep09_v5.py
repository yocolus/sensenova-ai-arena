#!/usr/bin/env python3
"""EP09 V5.2 视频美学全面升级动效渲染器：
核心美学原则：
1. 彻底告别「正中间一个暗色方块写字」：18 张动效各自采用独立版式（斜切光带、无框全身杂志封面、全幅预算曲线、侧滑终端、全幅双轨 90 分钟时间轴、蓝图线框+手写纸条、倾斜便签、全幅对角分屏海报、大字报数据、水平时间脉搏、暖色夕阳海湾全身立绘收尾）。
2. 真 3D 实时动态底片：凡在关卡间隙出现的转场/时间轴/纸条/终端/收尾，均通过透明 PNG 管线直接叠加在当前对应关卡的真实运动 3D 视频之上（严禁剧透后关画面）。
3. 极简文字纪律：零多余小字解释、零括号与中点堆砌，只留观众一眼能读懂的核心数字与视觉对比。
4. 结尾右侧放置原版 SenseNova 全身透明立绘（SenseNova.png）无框站立于暖色夕阳海湾远景。
"""
from __future__ import annotations

import base64
import io
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "video_ep09" / "cards_rendered"
CARDS_RAW = ROOT / "video_ep09" / "cards_raw"
RENDERS_DIR = ROOT / "video_ep09" / "renders"

W, H, FPS = 1920, 1080, 30

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px; overflow: hidden;
  background: transparent;
  color: #F8FAFC;
  font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
}
.stage { position: relative; width: 1920px; height: 1080px; overflow: hidden; }
.opaque-navy { background: radial-gradient(circle at 38% 36%, #141B2D 0%, #090D18 78%); }
.num { font-variant-numeric: tabular-nums; font-feature-settings: "tnum"; }
"""


def _b64_bytes(data: bytes, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _b64_file(rel_or_abs: str | Path) -> str:
    p = Path(rel_or_abs) if Path(rel_or_abs).is_absolute() else (ROOT / rel_or_abs)
    ext = p.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"
    return _b64_bytes(p.read_bytes(), mime)


def _trimmed_png_b64(rel_path: str, max_h: int = 960) -> str:
    im = Image.open(ROOT / rel_path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if im.height > max_h:
        nw = int(round(im.width * max_h / im.height))
        im = im.resize((nw, max_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _circle_avatar_b64(rel_path: str, size: int = 84) -> str:
    im = Image.open(ROOT / rel_path).convert("RGBA")
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        im = im.crop(((w - side) // 2, int(h * 0.04), (w - side) // 2 + side, int(h * 0.04) + side))
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _clean_voxel_strip_b64() -> str:
    from collections import deque
    src = Image.open(ROOT / "art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png").convert("RGBA")
    w, h = src.size
    crop = src.crop((0, int(h * 0.10), w, int(h * 0.44)))
    cw, ch = crop.size
    px = crop.load()
    vis = bytearray(cw * ch)
    q = deque()
    for x in range(cw):
        q.append((x, 0)); q.append((x, ch - 1))
    for y in range(ch):
        q.append((0, y)); q.append((cw - 1, y))
    while q:
        x, y = q.popleft()
        idx = y * cw + x
        if vis[idx]:
            continue
        vis[idx] = 1
        r, g, b, a = px[x, y]
        if a > 0 and r > 228 and g > 225 and b > 230 and max(r, g, b) - min(r, g, b) < 18:
            px[x, y] = (r, g, b, 0)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < cw and 0 <= ny < ch and not vis[ny * cw + nx]:
                    q.append((nx, ny))
    bb = crop.getbbox()
    if bb:
        crop = crop.crop(bb)
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _wrap(body_html: str, extra_css: str, js_render: str, stage_cls: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><style>
{BASE_CSS}
{extra_css}
</style></head>
<body>
<div class="stage {stage_cls}" id="stage">{body_html}</div>
<script>
(() => {{
const clamp = (x, a=0, b=1) => Math.max(a, Math.min(b, x));
const easeOut = x => 1 - Math.pow(1 - clamp(x), 3);
const easeOutBack = x => {{ x = clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); }};
const easeInOut = x => {{ x = clamp(x); return x < 0.5 ? 4*x*x*x : 1 - Math.pow(-2*x+2, 3)/2; }};
{js_render}
window.renderAt(0);
}})();
</script>
</body></html>"""


def _dual_timeline_card(
    badge_text: str,
    badge_color: str,
    headline_num: str,
    headline_sub: str,
    headline_color: str,
    brain_start_m: float,
    brain_end_m: float,
    real_m: float,
    snap_at_s: float | None,
    mode: str,  # "panic" | "truth" | "final"
) -> str:
    """全幅水平 90 分钟双轨时间轴（无正中间暗色方块盒！直接漂浮于暗化后的实景 3D 关卡之上）。"""
    return _wrap(
        f"""
        <div class="scrim"></div>
        <div class="top-kicker" id="kicker">
          <span class="kbar" style="background:{badge_color}"></span>
          <span class="ktxt">{badge_text}</span>
        </div>

        <div class="hero-block" id="hero">
          <div class="hero-num num" id="hnum" style="color:{headline_color}">{headline_num}</div>
          <div class="hero-sub" id="hsub">{headline_sub}</div>
        </div>

        <div class="tl-wrap" id="tl">
          <div class="tl-scale">
            <span>0 分</span><span>30 分</span><span>60 分</span><span>90 分 收卷</span>
          </div>
          <div class="track-row">
            <div class="track-lbl">脑补进度</div>
            <div class="track-rail">
              <div class="fill-brain" id="fbrain"></div>
              <div class="needle-brain" id="nbrain"></div>
            </div>
            <div class="track-val num" id="vbrain">0 分</div>
          </div>
          <div class="track-row">
            <div class="track-lbl">实际已用</div>
            <div class="track-rail">
              <div class="fill-real" id="freal"></div>
              <div class="fill-rem" id="frem"></div>
            </div>
            <div class="track-val num" id="vreal" style="color:#34D399">{real_m:.0f} 分</div>
          </div>
        </div>
        """,
        f"""
        .scrim {{
          position:absolute; inset:0;
          background: linear-gradient(180deg, rgba(8,12,22,0.58) 0%, rgba(8,12,22,0.74) 55%, rgba(8,12,22,0.62) 100%);
        }}
        .top-kicker {{
          position:absolute; left:96px; top:86px; display:flex; align-items:center; gap:18px;
        }}
        .kbar {{ width:8px; height:42px; border-radius:4px; }}
        .ktxt {{ font-size:32px; font-weight:800; letter-spacing:1.5px; color:#E2E8F0; text-shadow:0 4px 18px rgba(0,0,0,0.75); }}
        .hero-block {{
          position:absolute; left:96px; top:195px; width:1728px; text-align:left;
        }}
        .hero-num {{
          font-size:152px; font-weight:900; line-height:1.0; letter-spacing:-2px;
          text-shadow: 0 12px 44px rgba(0,0,0,0.75);
        }}
        .hero-sub {{
          margin-top:18px; font-size:38px; font-weight:700; color:#E2E8F0;
          text-shadow: 0 4px 20px rgba(0,0,0,0.8);
        }}
        .tl-wrap {{
          position:absolute; left:96px; top:510px; width:1728px;
        }}
        .tl-scale {{
          display:flex; justify-content:space-between; padding-left:176px; padding-right:156px;
          margin-bottom:16px; font-size:22px; font-weight:700; color:rgba(203,213,225,0.72);
        }}
        .track-row {{
          display:flex; align-items:center; gap:24px; margin-bottom:28px;
        }}
        .track-lbl {{ width:152px; font-size:26px; font-weight:800; color:#CBD5E1; text-align:right; }}
        .track-rail {{
          position:relative; flex:1; height:34px; border-radius:17px;
          background: rgba(255,255,255,0.11); overflow:visible;
        }}
        .fill-brain {{
          position:absolute; left:0; top:0; height:100%; width:0%; border-radius:17px;
          background: linear-gradient(90deg, #F97316, #EF4444);
          box-shadow: 0 0 28px rgba(239,68,68,0.55);
        }}
        .needle-brain {{
          position:absolute; top:-10px; width:6px; height:54px; border-radius:3px;
          background:#FEF08A; box-shadow:0 0 18px #FACC15; left:0%;
        }}
        .fill-real {{
          position:absolute; left:0; top:0; height:100%; width:0%; border-radius:17px 0 0 17px;
          background: linear-gradient(90deg, #38BDF8, #0EA5E9);
        }}
        .fill-rem {{
          position:absolute; top:0; height:100%; width:0%; border-radius:0 17px 17px 0;
          background: {'repeating-linear-gradient(45deg, rgba(244,63,94,0.28), rgba(244,63,94,0.28) 12px, rgba(244,63,94,0.10) 12px, rgba(244,63,94,0.10) 24px)' if mode == 'final' else 'linear-gradient(90deg, rgba(16,185,129,0.85), rgba(52,211,153,0.92))'};
          border: {'2px dashed rgba(251,113,133,0.85)' if mode == 'final' else 'none'};
        }}
        .track-val {{ width:132px; font-size:30px; font-weight:900; color:#FCA5A5; }}
        """,
        f"""
        const mode = {json.dumps(mode)};
        const b0 = {brain_start_m}, b1 = {brain_end_m}, rm = {real_m};
        const snapT = {('null' if snap_at_s is None else f'{snap_at_s:.2f}')};
        window.renderAt = (t) => {{
          const k = easeOut(t / 0.35);
          document.getElementById('kicker').style.opacity = k;
          document.getElementById('hero').style.opacity = easeOut((t - 0.12) / 0.35);
          document.getElementById('hero').style.transform = `translateY(${{(1 - easeOut((t - 0.12)/0.4))*28}}px)`;
          document.getElementById('tl').style.opacity = easeOut((t - 0.25) / 0.4);

          let bm = b0 + (b1 - b0) * easeInOut((t - 0.3) / 1.4);
          if (snapT !== null && t >= snapT) {{
            const sp = easeOut((t - snapT) / 0.65);
            bm = b1 + (rm - b1) * sp;
          }}
          const bp = clamp(bm / 90.0) * 100;
          document.getElementById('fbrain').style.width = bp + '%';
          document.getElementById('nbrain').style.left = `calc(${{bp}}% - 3px)`;
          document.getElementById('vbrain').textContent = Math.round(bm) + ' 分';

          const rProg = mode === 'panic' ? easeOut((t - 0.4) / 0.8) : easeOut((t - 0.3) / 0.85);
          const rp = clamp((rm * rProg) / 90.0) * 100;
          document.getElementById('freal').style.width = rp + '%';
          if (mode === 'truth' || mode === 'final') {{
            const remProg = easeOut((t - (snapT !== null ? snapT + 0.1 : 1.0)) / 0.9);
            const remW = (100 - (rm / 90.0) * 100) * remProg;
            const frem = document.getElementById('frem');
            frem.style.left = ((rm / 90.0) * 100) + '%';
            frem.style.width = remW + '%';
          }}
          if (mode === 'panic') {{
            const pulse = 1 + 0.025 * Math.sin(t * 7.5);
            document.getElementById('hnum').style.transform = `scale(${{pulse}})`;
            document.getElementById('hnum').style.transformOrigin = 'left center';
          }}
        }};
        """,
    )


def build_cards_spec() -> list[dict]:
    """返回 V5.2 卡片定义列表：支持 live_bg（真实运动 3D 底片 + 透明 PNG 叠层）或 opaque 全幅平面视觉。"""
    av = {
        "SenseNova": _circle_avatar_b64("art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png", 96),
        "Sol": _circle_avatar_b64("art/guest_expressions/Sol/头像_圆.png", 84),
        "Opus": _circle_avatar_b64("art/guest_expressions/Opus/头像.png", 84),
        "Astra": _circle_avatar_b64("art/guest_expressions/Astra/头像_圆.png", 84),
        "Gemini": _circle_avatar_b64("art/guest_expressions/Gemini/头像.png", 84),
        "Grok": _circle_avatar_b64("art/guest_expressions/Grok/头像.png", 84),
        "Kimi": _circle_avatar_b64("art/guest_expressions/Kimi/头像.png", 84),
        "混元": _circle_avatar_b64("art/guest_expressions/混元/头像_圆.png", 84),
        "豆包": _circle_avatar_b64("art/guest_expressions/豆包/常态.png", 96),
        "DeepSeek": _circle_avatar_b64("art/guest_expressions/DeepSeek/头像.png", 84),
        "Qwen": _circle_avatar_b64("art/guest_expressions/Qwen/头像.png", 84),
        "GLM": _circle_avatar_b64("art/guest_expressions/GLM/头像.png", 84),
    }
    hardhat_full = _trimmed_png_b64("art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_安全帽登场全身.png", 920)
    orig_fullbody = _trimmed_png_b64("art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova.png", 940)
    ds_rice_b64 = _trimmed_png_b64("video_ep09/cards_raw/deepseek_rice_chibi.png", 560)
    raccoon_b64 = _b64_file("video_ep09/cards_raw/raccoon_invitation.png")
    voxel_b64 = _clean_voxel_strip_b64()

    cards: list[dict] = []

    # 1. card_title_slam_v5 — Diagonal kinetic ribbon slash over dedicated studio motion grid (ZERO L1 loop!)
    cards.append({
        "name": "card_title_slam_v5",
        "dur": 4.8,
        "live_bg": None,
        "html": _wrap(
            """
            <div class="grid-bg" id="gb"></div>
            <div class="glow-a"></div><div class="glow-b"></div>
            <div class="slash-bg" id="slash"></div>
            <div class="accent-stripe" id="stripe"></div>
            <div class="title-wrap" id="tw">
              <div class="kicker">AI 算法对抗赛  补考篇</div>
              <div class="main-title">SenseNova 踢馆挑战</div>
              <div class="sub-line">第 1 期   造桥大赛</div>
            </div>
            """,
            """
            .grid-bg {
              position:absolute; inset:-60px;
              background-image: linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px);
              background-size: 72px 72px;
            }
            .glow-a { position:absolute; left:180px; top:140px; width:720px; height:720px; border-radius:50%; background:radial-gradient(circle, rgba(225,29,72,0.28) 0%, transparent 70%); }
            .glow-b { position:absolute; right:120px; bottom:80px; width:760px; height:760px; border-radius:50%; background:radial-gradient(circle, rgba(56,189,248,0.22) 0%, transparent 70%); }
            .slash-bg {
              position:absolute; left:-220px; top:270px; width:2360px; height:360px;
              background: linear-gradient(90deg, rgba(15,23,42,0.92) 0%, rgba(136,19,55,0.90) 65%, rgba(15,23,42,0.75) 100%);
              transform: rotate(-4.5deg); box-shadow: 0 24px 70px rgba(0,0,0,0.6);
            }
            .accent-stripe {
              position:absolute; left:-220px; top:628px; width:2360px; height:10px;
              background: linear-gradient(90deg, #FACC15, #FB7185, #38BDF8);
              transform: rotate(-4.5deg);
            }
            .title-wrap {
              position:absolute; left:140px; top:322px; transform: rotate(-4.5deg);
            }
            .kicker { font-size:28px; font-weight:800; letter-spacing:4px; color:#FDE047; margin-bottom:10px; }
            .main-title {
              font-size:112px; font-weight:900; letter-spacing:3px; color:#FFFFFF;
              text-shadow: 0 8px 34px rgba(0,0,0,0.6);
            }
            .sub-line { font-size:36px; font-weight:800; color:#FECDD3; margin-top:8px; letter-spacing:6px; }
            """,
            """
            window.renderAt = (t) => {
              document.getElementById('gb').style.transform = `translate(${t*14}px, ${t*9}px)`;
              const p = easeOut(t / 0.32);
              document.getElementById('slash').style.transform = `translateX(${(1-p)*-1600}px) rotate(-4.5deg)`;
              document.getElementById('stripe').style.transform = `translateX(${(1-easeOut((t-0.08)/0.3))*1600}px) rotate(-4.5deg)`;
              const tp = easeOutBack((t - 0.14) / 0.36);
              document.getElementById('tw').style.opacity = clamp((t - 0.1) / 0.22);
              document.getElementById('tw').style.transform = `translateY(${(1-tp)*36}px) rotate(-4.5deg)`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 2. card_ep09_debut_v5 — Unboxed full-body hardhat SenseNova magazine cover (sleek plum-gold studio backdrop, ZERO L1 loop!)
    cards.append({
        "name": "card_ep09_debut_v5",
        "dur": 9.4,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="mag-grid" id="mg"></div>
            <div class="grad-r"></div>
            <div class="floor-glow" id="fg"></div>
            <img class="hero-char" id="char" src="{hardhat_full}">
            <div class="ed-col" id="ed">
              <div class="ed-kicker">商汤科技  日日新大模型</div>
              <div class="ed-name">SenseNova 6.9</div>
              <div class="ed-ver">Flash</div>
              <div class="ed-rule"></div>
              <div class="ed-meta">2026-12-14 发布   小浣熊客户端</div>
            </div>
            """,
            """
            .mag-grid {
              position:absolute; inset:-40px;
              background: radial-gradient(circle at 28% 58%, rgba(225,29,72,0.24) 0%, transparent 45%),
                          radial-gradient(circle at 75% 32%, rgba(250,204,21,0.14) 0%, transparent 48%),
                          linear-gradient(125deg, #161026 0%, #090D18 70%);
            }
            .grad-r {
              position:absolute; inset:0;
              background-image: linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
              background-size: 96px 96px;
            }
            .floor-glow {
              position:absolute; left:230px; bottom:78px; width:460px; height:64px; border-radius:50%;
              background: radial-gradient(ellipse, rgba(251,113,133,0.48) 0%, transparent 72%);
            }
            .hero-char {
              position:absolute; left:220px; bottom:56px; height:930px; width:auto;
              filter: drop-shadow(0 18px 36px rgba(0,0,0,0.65));
            }
            .ed-col { position:absolute; left:830px; top:275px; }
            .ed-kicker { font-size:32px; font-weight:800; color:#FDE047; letter-spacing:3px; margin-bottom:16px; }
            .ed-name {
              font-size:118px; font-weight:900; line-height:1.02; color:#FFFFFF; letter-spacing:-1px;
              text-shadow: 0 10px 36px rgba(0,0,0,0.55);
            }
            .ed-ver { font-size:66px; font-weight:900; color:#FB7185; margin-top:6px; letter-spacing:2px; }
            .ed-rule { width:160px; height:6px; border-radius:3px; background:linear-gradient(90deg,#FB7185,#FACC15); margin:34px 0 28px; }
            .ed-meta { font-size:30px; font-weight:700; color:#CBD5E1; letter-spacing:1.5px; }
            """,
            """
            window.renderAt = (t) => {
              const cp = easeOut(t / 0.55);
              const bob = Math.sin(t * 2.2) * 5;
              document.getElementById('char').style.opacity = cp;
              document.getElementById('char').style.transform = `translateX(${(1-cp)*-120}px) translateY(${bob}px)`;
              document.getElementById('fg').style.opacity = cp;
              const ep = easeOut((t - 0.22) / 0.50);
              document.getElementById('ed').style.opacity = ep;
              document.getElementById('ed').style.transform = `translateX(${(1-ep)*70}px)`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 3. card_06_closed_table_v5 — Continuous 20.0s roster stage synced EXACTLY to 06(0..11.27), 07(11.27..15.48), 08(15.48..19.39)! (ZERO L1 loop!)
    cards.append({
        "name": "card_06_closed_table_v5",
        "dur": 20.0,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="table-felt"></div>
            <div class="os-strip" id="os">
              <div class="strip-lbl">国产主力大都开源</div>
              <div class="os-row">
                <div class="os-item"><img src="{av['DeepSeek']}"><span>DeepSeek</span></div>
                <div class="os-item"><img src="{av['Qwen']}"><span>Qwen</span></div>
                <div class="os-item"><img src="{av['Kimi']}"><span>Kimi</span></div>
                <div class="os-item"><img src="{av['GLM']}"><span>GLM</span></div>
              </div>
            </div>

            <div class="closed-stage" id="cs">
              <div class="table-ring"></div>
              <div class="cs-title">闭源牌桌</div>
              <div class="seats">
                <div class="seat" id="seat-db">
                  <div class="spot spot-db"></div>
                  <img class="seat-av" src="{av['豆包']}">
                  <div class="seat-name">豆包</div>
                  <div class="seat-org">字节跳动</div>
                </div>
                <div class="vs-line"></div>
                <div class="seat" id="seat-sn">
                  <div class="spot spot-sn"></div>
                  <img class="seat-av" src="{av['SenseNova']}">
                  <div class="seat-name">SenseNova</div>
                  <div class="seat-org">商汤科技</div>
                </div>
              </div>
            </div>
            """,
            """
            .table-felt {
              position:absolute; inset:0;
              background: radial-gradient(ellipse at 50% 56%, #1B2542 0%, #0A0E1A 74%);
            }
            .os-strip {
              position:absolute; left:0; top:0; width:max-content;
              transform-origin:0 0; z-index:2;
            }
            .strip-lbl { font-size:30px; font-weight:800; color:#94A3B8; letter-spacing:3px; margin-bottom:26px; }
            .os-row { display:flex; gap:56px; align-items:center; }
            .os-item { display:flex; align-items:center; gap:18px; }
            .os-item img { width:76px; height:76px; border-radius:50%; border:3px solid rgba(148,163,184,0.55); }
            .os-item span { font-size:34px; font-weight:800; color:#E2E8F0; }

            .closed-stage {
              position:absolute; left:0; top:270px; width:1920px; height:520px;
              display:flex; flex-direction:column; align-items:center; justify-content:center;
              z-index:1;
            }
            .table-ring {
              position:absolute; left:50%; top:50%; width:1220px; height:470px;
              transform:translate(-50%, -50%); border-radius:50%; z-index:0;
              background: radial-gradient(ellipse at 50% 50%, rgba(30,41,78,0.52) 0%, rgba(15,23,42,0.16) 72%, transparent 100%);
              border:2.5px solid rgba(250,204,21,0.24);
              box-shadow: inset 0 0 100px rgba(225,29,72,0.12), 0 0 60px rgba(10,14,26,0.45);
            }
            .cs-title { position:relative; z-index:1; font-size:36px; font-weight:900; letter-spacing:8px; color:#FDE047; margin-bottom:34px; }
            .seats { position:relative; z-index:1; display:flex; justify-content:center; align-items:center; gap:140px; }
            .seat { position:relative; width:340px; display:flex; flex-direction:column; align-items:center; }
            .spot { position:absolute; top:-40px; width:320px; height:320px; border-radius:50%; filter:blur(55px); opacity:0.42; z-index:0; }
            .spot-db { background:#EA580C; }
            .spot-sn { background:#E11D48; }
            .seat-av { position:relative; z-index:1; width:144px; height:144px; border-radius:50%; border:5px solid #FFFFFF; box-shadow:0 16px 42px rgba(0,0,0,0.55); }
            .seat-name { position:relative; z-index:1; margin-top:20px; font-size:44px; font-weight:900; color:#FFFFFF; }
            .seat-org { position:relative; z-index:1; margin-top:4px; font-size:24px; font-weight:700; color:#CBD5E1; }
            .vs-line { width:2px; height:210px; background:linear-gradient(180deg, transparent, rgba(255,255,255,0.35), transparent); }
            """,
            """
            const osEl = document.getElementById('os');
            const csEl = document.getElementById('cs');
            let osW = 0, osH = 0;
            const easeIO = (u) => {
              const x = clamp(u);
              return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
            };
            window.renderAt = (t) => {
              if (!osW) {
                osW = osEl.offsetWidth || 1050;
                osH = osEl.offsetHeight || 130;
              }
              // Exact audio sync:
              //   0.00..7.55s: Open-source row dead-center (closed table hidden)
              //   7.55..8.33s: Open-source glides cleanly up-left as narration hits "还坐在闭源牌桌上的"
              //   7.85..8.50s: Centered oval table + Doubao & SenseNova emerge symmetrically
              //  11.20..15.45s: Doubao active spotlight; 15.45+: SenseNova active spotlight
              const osIn = easeOut(t / 0.55);
              const moveP = easeIO((t - 7.55) / 0.78);
              const s0 = 1.24, s1 = 0.88;
              const x0 = (1920 - osW * s0) / 2, y0 = (960 - osH * s0) / 2;
              const x1 = 110, y1 = 76;
              const s = s0 + (s1 - s0) * moveP;
              const x = x0 + (x1 - x0) * moveP;
              const y = y0 + (y1 - y0) * moveP + (1 - osIn) * 26;
              osEl.style.opacity = osIn * (1 - 0.56 * moveP);
              osEl.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) scale(${s.toFixed(4)})`;

              const csIn = easeOut((t - 7.85) / 0.65);
              csEl.style.opacity = csIn;
              csEl.style.transform = `translateY(${((1 - csIn) * 34).toFixed(1)}px) scale(${(0.95 + 0.05 * csIn).toFixed(4)})`;

              const sDb = document.getElementById('seat-db');
              const sSn = document.getElementById('seat-sn');
              if (t >= 11.2 && t < 15.45) {
                sDb.style.transform = 'scale(1.09)'; sDb.style.opacity = '1';
                sSn.style.transform = 'scale(0.95)'; sSn.style.opacity = '0.52';
              } else if (t >= 15.45) {
                sDb.style.transform = 'scale(1.02)'; sDb.style.opacity = '0.94';
                sSn.style.transform = 'scale(1.09)'; sSn.style.opacity = '1';
              } else {
                sDb.style.transform = 'scale(0.98)'; sDb.style.opacity = '0.82';
                sSn.style.transform = 'scale(1.04)'; sSn.style.opacity = '1';
              }
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 4. card_rules_budget_v5 — Full-bleed editorial budget curve (NO box borders! Directly inspired by 原片 f_03!)
    cards.append({
        "name": "card_rules_budget_v5",
        "dur": 12.2,
        "live_bg": None,
        "html": _wrap(
            """
            <div class="hdr"><span class="bar"></span><span class="htxt">前 6 关预算占参考造价比例</span></div>
            <svg class="chart" viewBox="0 0 1160 660">
              <defs>
                <linearGradient id="areaG" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#34D399" stop-opacity="0.38"/>
                  <stop offset="100%" stop-color="#34D399" stop-opacity="0.02"/>
                </linearGradient>
              </defs>
              <line x1="90" y1="530" x2="1110" y2="530" stroke="rgba(248,113,113,0.72)" stroke-width="3" stroke-dasharray="10 8"/>
              <text x="1106" y="514" fill="#FCA5A5" font-size="22" font-weight="800" text-anchor="end">100% 参考造价基线</text>
              <path id="area" d="M 140 110 L 325 198 L 510 240 L 695 292 L 880 478 L 1065 484 L 1065 530 L 140 530 Z" fill="url(#areaG)"/>
              <path id="line" d="M 140 110 L 325 198 L 510 240 L 695 292 L 880 478 L 1065 484" fill="none" stroke="#FACC15" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
              <g id="pts">
                <circle cx="140" cy="110" r="9" fill="#FEF08A"/><text x="140" y="84" fill="#FFF" font-size="30" font-weight="900" text-anchor="middle">285%</text><text x="140" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 1 关</text>
                <circle cx="325" cy="198" r="9" fill="#FEF08A"/><text x="325" y="172" fill="#FFF" font-size="30" font-weight="900" text-anchor="middle">245%</text><text x="325" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 2 关</text>
                <circle cx="510" cy="240" r="9" fill="#FEF08A"/><text x="510" y="214" fill="#FFF" font-size="30" font-weight="900" text-anchor="middle">226%</text><text x="510" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 3 关</text>
                <circle cx="695" cy="292" r="9" fill="#FEF08A"/><text x="695" y="266" fill="#FFF" font-size="30" font-weight="900" text-anchor="middle">203%</text><text x="695" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 4 关</text>
                <circle cx="880" cy="478" r="9" fill="#FB7185"/><text x="880" y="450" fill="#FDA4AF" font-size="32" font-weight="900" text-anchor="middle">122%</text><text x="880" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 5 关</text>
                <circle cx="1065" cy="484" r="9" fill="#FB7185"/><text x="1065" y="456" fill="#FDA4AF" font-size="32" font-weight="900" text-anchor="middle">120%</text><text x="1065" y="580" fill="#94A3B8" font-size="24" font-weight="700" text-anchor="middle">第 6 关</text>
              </g>
              <path id="br20" d="M 880 416 L 880 400 L 1065 400 L 1065 416 M 972 400 L 972 380" fill="none" stroke="#FB7185" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>
            </svg>
            <div class="stamp-tight" id="st">只多 20%</div>

            <div class="right-rules" id="rr">
              <div class="r-item" id="r1">
                <div class="r-big num">90 分钟  7 道题</div>
                <div class="r-sub">前 6 关  越省钱分越高</div>
              </div>
              <div class="r-div"></div>
              <div class="r-item" id="r2">
                <div class="r-big" style="color:#FB7185">第 7 关  攻防互拆</div>
                <div class="r-sub">1 座守桥 + 1 辆捣蛋车  不比省钱</div>
              </div>
            </div>
            """,
            """
            .hdr { position:absolute; left:92px; top:86px; display:flex; align-items:center; gap:18px; }
            .bar { width:8px; height:40px; border-radius:4px; background:#FACC15; }
            .htxt { font-size:36px; font-weight:900; color:#F8FAFC; }
            .chart { position:absolute; left:46px; top:190px; width:1160px; height:660px; }
            .stamp-tight {
              position:absolute; left:922px; top:492px; padding:10px 26px; border-radius:12px;
              background:#DC2626; color:#FFFFFF; font-size:38px; font-weight:900;
              transform:rotate(-5deg); box-shadow:0 12px 30px rgba(220,38,38,0.45);
            }
            .right-rules { position:absolute; left:1265px; top:275px; width:560px; }
            .r-big { font-size:52px; font-weight:900; color:#F8FAFC; line-height:1.15; }
            .r-sub { font-size:28px; font-weight:700; color:#94A3B8; margin-top:14px; }
            .r-div { width:120px; height:3px; background:rgba(148,163,184,0.3); margin:54px 0; }
            """,
            """
            const line = document.getElementById('line');
            const totalLen = line.getTotalLength();
            line.style.strokeDasharray = totalLen;
            window.renderAt = (t) => {
              const p = easeOut((t - 0.15) / 2.2);
              line.style.strokeDashoffset = totalLen * (1 - p);
              document.getElementById('area').style.opacity = p;
              document.getElementById('pts').style.opacity = easeOut((t - 0.6) / 1.2);
              const sp = easeOutBack((t - 2.3) / 0.4);
              document.getElementById('st').style.opacity = clamp((t - 2.3) / 0.2);
              document.getElementById('st').style.transform = `scale(${0.6 + 0.4*sp}) rotate(-5deg)`;
              document.getElementById('br20').setAttribute('opacity', String(clamp((t - 2.3) / 0.25)));
              document.getElementById('r1').style.opacity = easeOut((t - 0.4) / 0.5);
              document.getElementById('r2').style.opacity = easeOut((t - 4.2) / 0.55);
              document.getElementById('r2').style.transform = `translateY(${(1-easeOut((t-4.2)/0.55))*26}px)`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 5. card_rules_date_v5 — Asymmetric translucent terminal sliding over DEDICATED non-looping bg_date_l1_overtime_v53!
    cards.append({
        "name": "card_rules_date_v5",
        "dur": 8.4,
        "live_bg": "bg_date_l1_overtime_v53",
        "bg_fx": "eq=brightness=-0.10:saturation=1.0",
        "html": _wrap(
            """
            <div class="right-drawer" id="dr">
              <div class="dots"><i style="background:#EF4444"></i><i style="background:#F59E0B"></i><i style="background:#10B981"></i><span>RULES.md</span></div>
              <div class="rule-h">全程不报倒计时</div>
              <div class="rule-p">请用 <code>date</code> 自己看表</div>
              <div class="term-box">
                <div class="cmd"><span class="prompt">$</span> <span id="typed"></span><span class="cur" id="cur"></span></div>
                <div class="res" id="res"># 全场调用次数  <strong class="zero">0 次</strong></div>
              </div>
            </div>
            """,
            """
            .right-drawer {
              position:absolute; right:0; top:0; width:960px; height:1080px;
              background: linear-gradient(90deg, rgba(9,13,24,0.0) 0%, rgba(9,13,24,0.88) 12%, rgba(9,13,24,0.96) 100%);
              padding: 190px 96px 120px 160px;
            }
            .dots { display:flex; align-items:center; gap:10px; margin-bottom:54px; }
            .dots i { display:inline-block; width:14px; height:14px; border-radius:50%; }
            .dots span { margin-left:14px; font-family:Menlo,monospace; font-size:22px; color:#94A3B8; }
            .rule-h { font-size:66px; font-weight:900; color:#FCA5A5; letter-spacing:1px; margin-bottom:24px; }
            .rule-p { font-size:42px; font-weight:800; color:#F8FAFC; margin-bottom:66px; }
            .rule-p code {
              font-family:Menlo,monospace; padding:4px 18px; border-radius:10px;
              background:rgba(250,204,21,0.18); color:#FDE047; border:2px solid rgba(250,204,21,0.55);
            }
            .term-box { border-left:5px solid #38BDF8; padding:20px 0 20px 30px; }
            .cmd { font-family:Menlo,monospace; font-size:44px; font-weight:700; color:#E2E8F0; }
            .prompt { color:#38BDF8; }
            .cur { display:inline-block; width:18px; height:40px; background:#FDE047; vertical-align:middle; margin-left:6px; }
            .res { margin-top:30px; font-family:Menlo,monospace; font-size:36px; color:#94A3B8; }
            .zero { font-size:64px; color:#EF4444; font-weight:900; margin-left:8px; }
            """,
            """
            const fullCmd = 'date';
            window.renderAt = (t) => {
              const p = easeOut(t / 0.45);
              document.getElementById('dr').style.transform = `translateX(${(1-p)*220}px)`;
              document.getElementById('dr').style.opacity = p;
              const nChars = Math.min(fullCmd.length, Math.floor(Math.max(0, (t - 1.6) * 6)));
              document.getElementById('typed').textContent = fullCmd.slice(0, nChars);
              document.getElementById('cur').style.opacity = (Math.floor(t * 2.5) % 2 === 0) ? 1 : 0;
              const rp = easeOut((t - 4.0) / 0.45);
              document.getElementById('res').style.opacity = rp;
              document.getElementById('res').style.transform = `translateY(${(1-rp)*18}px)`;
            };
            """,
        ),
    })

    # 6. card_clock_p1_v5 — Full-width 90-min dual-track timeline on clean dark ambient backdrop (ZERO L1 loop!)
    cards.append({
        "name": "card_clock_p1_v5",
        "dur": 13.5,
        "live_bg": None,
        "html": _dual_timeline_card(
            badge_text="第 1 次心算幻觉  未敲 date",
            badge_color="#EF4444",
            headline_num="剩 3 分钟",
            headline_sub="靠数跑了几轮脚本盲猜时间",
            headline_color="#F87171",
            brain_start_m=22.0,
            brain_end_m=87.0,
            real_m=19.0,
            snap_at_s=None,
            mode="panic",
        ).replace('class="stage "', 'class="stage opaque-navy"'),
    })

    # 7. card_l1_mystery_box_v5 — Floating blueprint wireframe crate + tilted cream sticky note (13.6s seamless for 17+18, ZERO L1 loop!)
    cards.append({
        "name": "card_l1_mystery_box_v5",
        "dur": 13.6,
        "live_bg": None,
        "html": _wrap(
            """
            <div class="scrim"></div>
            <div class="bp-col" id="bp">
              <div class="bp-file">submission / saboteur.json</div>
              <svg class="wire" viewBox="0 0 560 320">
                <g stroke="#38BDF8" stroke-width="4" fill="none" stroke-dasharray="10 6" opacity="0.9">
                  <rect x="80" y="65" width="400" height="170" rx="8"/>
                  <line x1="80" y1="65" x2="480" y2="235"/>
                  <line x1="480" y1="65" x2="80" y2="235"/>
                  <circle cx="155" cy="250" r="36"/>
                  <circle cx="405" cy="250" r="36"/>
                </g>
              </svg>
              <div class="bp-price num">¥943</div>
              <div class="wax-seal" id="seal">第 7 关揭晓</div>
            </div>

            <div class="note-paper" id="note">
              <div class="note-tape"></div>
              <div class="note-head">思考链原话</div>
              <div class="note-body">反正撞不坏东西，<br><mark>至少合法不扣分</mark>，<br>打包准备下班。</div>
            </div>
            """,
            """
            .scrim { position:absolute; inset:0; background-image: linear-gradient(rgba(56,189,248,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(56,189,248,0.06) 1px, transparent 1px); background-size: 64px 64px; background-color: #091224; }
            .bp-col { position:absolute; left:150px; top:195px; width:640px; }
            .bp-file { font-family:Menlo,monospace; font-size:26px; font-weight:700; color:#7DD3FC; margin-bottom:16px; }
            .wire { width:560px; height:320px; filter:drop-shadow(0 0 18px rgba(56,189,248,0.45)); }
            .bp-price { font-size:84px; font-weight:900; color:#F8FAFC; margin-top:6px; }
            .wax-seal {
              position:absolute; left:165px; top:168px; padding:14px 36px; border-radius:14px;
              background:rgba(190,18,60,0.92); border:4px solid #FDA4AF; color:#FFFFFF;
              font-size:44px; font-weight:900; transform:rotate(-10deg);
              box-shadow:0 16px 40px rgba(0,0,0,0.6);
            }
            .note-paper {
              position:absolute; left:920px; top:230px; width:620px; padding:54px 56px;
              background:#FEF9E7; color:#1E293B; border-radius:6px;
              transform:rotate(2.6deg); box-shadow:0 26px 65px rgba(0,0,0,0.58);
            }
            .note-tape {
              position:absolute; left:240px; top:-18px; width:140px; height:34px;
              background:rgba(251,191,36,0.55); transform:rotate(-3deg);
            }
            .note-head { font-size:26px; font-weight:800; color:#94A3B8; margin-bottom:22px; }
            .note-body { font-size:44px; font-weight:900; line-height:1.55; color:#0F172A; }
            .note-body mark { background:#FDE047; color:#0F172A; padding:2px 10px; border-radius:6px; }
            """,
            """
            window.renderAt = (t) => {
              const p1 = easeOut(t / 0.45);
              document.getElementById('bp').style.opacity = p1;
              document.getElementById('bp').style.transform = `translateY(${(1-p1)*30}px)`;
              const sp = easeOutBack((t - 1.2) / 0.35);
              document.getElementById('seal').style.opacity = clamp((t - 1.2) / 0.18);
              document.getElementById('seal').style.transform = `scale(${1.5 - 0.5*sp}) rotate(-10deg)`;
              const p2 = easeOut((t - 6.4) / 0.5);
              document.getElementById('note').style.opacity = p2;
              document.getElementById('note').style.transform = `translateY(${(1-p2)*50}px) rotate(2.6deg)`;
            };
            """,
        ),
    })

    # 8. card_clock_truth1_v5 — Timeline violently snaps back from 87m to 19m (clean emerald ambient backdrop, ZERO L1 loop!)
    cards.append({
        "name": "card_clock_truth1_v5",
        "dur": 11.5,
        "live_bg": None,
        "html": _dual_timeline_card(
            badge_text="打包时间戳真相",
            badge_color="#10B981",
            headline_num="实剩 70 分钟",
            headline_sub="其实才过去 19 分钟",
            headline_color="#34D399",
            brain_start_m=87.0,
            brain_end_m=87.0,
            real_m=19.0,
            snap_at_s=1.2,
            mode="truth",
        ).replace('class="stage "', 'class="stage opaque-navy"'),
    })

    # 9. card_clock_p2_v5 — Round 2 clock panic on clean amber ambient backdrop (ZERO L3 loop!)
    cards.append({
        "name": "card_clock_p2_v5",
        "dur": 8.6,
        "live_bg": None,
        "html": _dual_timeline_card(
            badge_text="第 2 次心算幻觉  梅开二度",
            badge_color="#F59E0B",
            headline_num="实剩 59 分钟",
            headline_sub="第 31 分钟再次脑补剩 4 分钟",
            headline_color="#FBBF24",
            brain_start_m=86.0,
            brain_end_m=86.0,
            real_m=31.0,
            snap_at_s=3.4,
            mode="truth",
        ).replace('class="stage "', 'class="stage opaque-navy"'),
    })

    # 10. card_l4_notes_v5 — Tilted warm cream sticky-note on deep nautical slate (ZERO L4 clip04b loop!)
    cards.append({
        "name": "card_l4_notes_v5",
        "dur": 8.4,
        "live_bg": None,
        "html": _wrap(
            """
            <div class="paper" id="paper">
              <div class="tape"></div>
              <div class="p-author">SenseNova  交卷笔记</div>
              <div class="p-quote">“怀疑你们液压杆的实际行为，</div>
              <div class="p-hi-wrap"><span class="p-hi-bg" id="hibg"></span><span class="p-hi-txt">跟文档写的不一致。”</span></div>
            </div>
            """,
            """
            .paper {
              position:absolute; left:360px; top:220px; width:1180px; padding:74px 86px 84px;
              background: linear-gradient(180deg, #FFFDF5 0%, #FBF5E1 100%);
              border-radius:8px; transform:rotate(-2.2deg);
              box-shadow:0 32px 80px rgba(0,0,0,0.62);
            }
            .tape {
              position:absolute; left:510px; top:-22px; width:160px; height:40px;
              background:rgba(248,113,113,0.52); transform:rotate(3deg);
            }
            .p-author { font-size:28px; font-weight:800; color:#94A3B8; margin-bottom:34px; letter-spacing:1.5px; }
            .p-quote { font-size:56px; font-weight:900; color:#0F172A; line-height:1.45; }
            .p-hi-wrap { position:relative; display:inline-block; margin-top:16px; }
            .p-hi-bg {
              position:absolute; left:-8px; top:6px; height:76px; width:0%;
              background:#FDE047; border-radius:6px; z-index:0;
            }
            .p-hi-txt { position:relative; z-index:1; font-size:58px; font-weight:900; color:#0F172A; }
            """,
            """
            window.renderAt = (t) => {
              const p = easeOutBack(t / 0.48);
              document.getElementById('paper').style.opacity = clamp(t / 0.25);
              document.getElementById('paper').style.transform = `translateY(${(1-p)*70}px) rotate(-2.2deg)`;
              const hp = easeInOut((t - 2.6) / 1.1);
              document.getElementById('hibg').style.width = (hp * 103) + '%';
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 11. card_clock_p3_final_v5 — Full-width 90-min final split on clean dark crimson-slate backdrop (ZERO L6 loop!)
    cards.append({
        "name": "card_clock_p3_final_v5",
        "dur": 11.6,
        "live_bg": None,
        "html": _dual_timeline_card(
            badge_text="第 3 次吓交卷  正赛收工",
            badge_color="#E11D48",
            headline_num="39 分 42 秒",
            headline_sub="生生扔掉整整 50 分钟",
            headline_color="#FB7185",
            brain_start_m=80.0,
            brain_end_m=80.0,
            real_m=39.7,
            snap_at_s=3.2,
            mode="final",
        ).replace('class="stage "', 'class="stage opaque-navy"'),
    })

    # 12. card_all10_matrix_v5 — Clean right-aligned 10x7 matrix (leaves x=0..495 open for 460px left leaderboard!)
    rows_m = [
        ("GPT-6.2 Sol", "98.5", "137.9", "103.3", "105.4", "95.3", "97.1", "8/8", "5/8", False),
        ("Claude Opus 5.5", "99.4", "114.9", "102.0", "70.2", "0", "91.6", "8/8", "4/8", False),
        ("GPT-6 Astra", "91.6", "96.0", "88.5", "65.9", "0", "84.9", "8/8", "6/8", False),
        ("Gemini 4 Argon", "93.5", "78.0", "83.2", "0", "0", "0", "7/8", "3/8", False),
        ("Grok 4.7", "91.3", "68.7", "64.4", "0", "0", "0", "4/8", "0/8", False),
        ("Kimi K3.1 Pro", "57.9", "57.9", "80.3", "0", "0", "0", "5/8", "0/8", False),
        ("腾讯混元 Hy4", "85.3", "49.0", "48.3", "0", "0", "0", "6/8", "0/8", False),
        ("豆包 Seed Evolving", "90.4", "52.8", "48.6", "0", "0", "0", "4/8", "0/8", False),
        ("SenseNova 6.9 Flash", "72.9", "59.6", "44.6", "0", "0", "0", "5/9", "0/9", True),
        ("DeepSeek V4.1 Flash", "67.0", "52.8", "50.7", "0", "0", "0", "4/8", "0/8", False),
    ]
    trs = []
    for idx_r, (nm, l1, l2, l3, l4, l5, l6, d7, a7, is_sn) in enumerate(rows_m):
        cls = "sn-row" if is_sn else ("dom-row" if idx_r >= 5 else "")
        zcls = "zcell dom-z" if idx_r >= 5 else "zcell"
        trs.append(
            f"<tr class='{cls}' id='mr{idx_r}'>"
            f"<td class='nm'>{nm}</td>"
            f"<td>{l1}</td><td>{l2}</td><td>{l3}</td>"
            f"<td class='{zcls if l4=='0' else 'okcell'}'>{l4}</td>"
            f"<td class='{zcls if l5=='0' else 'okcell'}'>{l5}</td>"
            f"<td class='{zcls if l6=='0' else 'okcell'}'>{l6}</td>"
            f"<td>{d7}</td><td class='{zcls if a7.startswith('0/') else 'okcell'}'>{a7}</td></tr>"
        )
    cards.append({
        "name": "card_all10_matrix_v5",
        "dur": 10.5,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="mx-glow" id="mxg"></div>
            <div class="mx-wrap" id="mxwrap">
              <div class="mx-head">
                <span class="mx-title">十人全关得分矩阵</span>
                <span class="mx-callout" id="call">国产五家后三关全为 0</span>
              </div>
              <table>
                <colgroup><col style="width:290px"><col style="width:135px"><col style="width:135px"><col style="width:135px"><col style="width:135px"><col style="width:135px"><col style="width:135px"><col style="width:135px"><col style="width:135px"></colgroup>
                <thead><tr><th>模型</th><th>L1</th><th>L2</th><th>L3</th><th>L4</th><th>L5</th><th>L6</th><th>L7 守</th><th>L7 攻</th></tr></thead>
                <tbody>{"".join(trs)}</tbody>
              </table>
              <div class="zero-box" id="zbox"></div>
            </div>
            """,
            """
            .mx-glow {
              position:absolute; inset:-40px;
              background: radial-gradient(circle at 72% 48%, rgba(56,189,248,0.12) 0%, transparent 56%);
            }
            .mx-wrap { position:absolute; left:506px; top:112px; width:1370px; }
            .mx-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:24px; }
            .mx-title { font-size:38px; font-weight:900; color:#F8FAFC; }
            .mx-callout {
              padding:8px 24px; border-radius:8px; background:rgba(250,204,21,0.18);
              border-left:5px solid #FACC15; color:#FDE047; font-size:26px; font-weight:800;
            }
            table { width:100%; table-layout:fixed; border-collapse:separate; border-spacing:0 8px; }
            th { font-size:22px; font-weight:800; color:#94A3B8; padding:10px 8px; text-align:center; }
            th:first-child { text-align:left; padding-left:20px; }
            td {
              font-size:24px; font-weight:800; text-align:center; padding:14px 8px;
              background:rgba(30,41,59,0.52); color:#E2E8F0; font-variant-numeric:tabular-nums;
            }
            td:first-child { text-align:left; padding-left:20px; border-radius:10px 0 0 10px; }
            td:last-child { border-radius:0 10px 10px 0; }
            .okcell { color:#34D399; }
            .zcell { color:#64748B; }
            .dom-z { color:#FCA5A5; background:rgba(127,29,29,0.28); }
            .sn-row td { background:rgba(159,18,57,0.52); color:#FFFFFF; }
            .sn-row td:first-child { border-left:5px solid #FACC15; color:#FEF08A; }
            .zero-box {
              position:absolute; left:692px; top:444px; width:411px; height:326px;
              border:3px solid #FACC15; border-radius:12px; pointer-events:none;
              box-shadow:0 0 28px rgba(250,204,21,0.34);
            }
            """,
            """
            (() => {
              const wr = document.getElementById('mxwrap').getBoundingClientRect();
              const cStart = document.getElementById('mr5').children[4].getBoundingClientRect();
              const cEnd = document.getElementById('mr9').children[6].getBoundingClientRect();
              const zb = document.getElementById('zbox');
              zb.style.left = (cStart.left - wr.left - 4) + 'px';
              zb.style.top = (cStart.top - wr.top - 4) + 'px';
              zb.style.width = (cEnd.right - cStart.left + 8) + 'px';
              zb.style.height = (cEnd.bottom - cStart.top + 8) + 'px';
            })();
            window.renderAt = (t) => {
              document.getElementById('mxg').style.transform = `translate(${Math.sin(t*0.6)*18}px, ${Math.cos(t*0.5)*12}px)`;
              for (let i = 0; i < 10; i++) {
                const el = document.getElementById('mr' + i);
                const p = easeOut((t - i * 0.08) / 0.35);
                el.style.opacity = p;
                el.style.transform = `translateX(${(1-p)*28}px)`;
              }
              const zp = easeOut((t - 2.6) / 0.45);
              document.getElementById('zbox').style.opacity = zp;
              document.getElementById('call').style.opacity = zp;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 13. card_price_peak_valley_v5 — Full-bleed diagonal day/night split poster! (ZERO card box!)
    cards.append({
        "name": "card_price_peak_valley_v5",
        "dur": 10.6,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="half-day" id="day">
              <div class="d-tag">白天原价</div>
              <div class="d-title">梁文峰</div>
              <div class="d-price num">输入 ¥2  输出 ¥8</div>
            </div>
            <div class="half-night" id="night">
              <div class="n-tag">夜间打折</div>
              <div class="n-title">梁文谷</div>
              <div class="n-price num">输入 ¥1  输出 ¥4</div>
            </div>
            <div class="seam"></div>
            <img class="chibi" id="chibi" src="{ds_rice_b64}">
            <div class="foot-note">DeepSeek API 峰谷计价</div>
            """,
            """
            .half-day {
              position:absolute; inset:0;
              background: linear-gradient(135deg, #9A3412 0%, #EA580C 52%, #7C2D12 100%);
              clip-path: polygon(0 0, 56% 0, 44% 100%, 0 100%);
              padding: 190px 0 0 140px;
            }
            .half-night {
              position:absolute; inset:0;
              background: linear-gradient(135deg, #1E1B4B 0%, #312E81 55%, #0F172A 100%);
              clip-path: polygon(56% 0, 100% 0, 100% 100%, 44% 100%);
              padding: 190px 140px 0 0; text-align:right;
            }
            .d-tag, .n-tag { font-size:34px; font-weight:800; letter-spacing:4px; opacity:0.88; margin-bottom:14px; }
            .d-tag { color:#FED7AA; }
            .n-tag { color:#A5B4FC; }
            .d-title, .n-title { font-size:126px; font-weight:900; color:#FFFFFF; text-shadow:0 12px 36px rgba(0,0,0,0.45); }
            .d-price, .n-price { font-size:40px; font-weight:900; margin-top:22px; letter-spacing:1px; text-shadow:0 6px 20px rgba(0,0,0,0.4); }
            .d-price { color:#FEF08A; }
            .n-price { color:#A5F3FC; }
            .seam {
              position:absolute; left:954px; top:-60px; width:10px; height:1200px;
              background:#FDE047; transform:rotate(12.2deg); box-shadow:0 0 28px rgba(250,204,21,0.7);
            }
            .chibi {
              position:absolute; left:745px; top:390px; width:430px; height:auto;
              filter: drop-shadow(0 20px 36px rgba(0,0,0,0.55));
            }
            .foot-note {
              position:absolute; left:50%; top:84px; transform:translateX(-50%);
              font-size:28px; font-weight:800; letter-spacing:3px; color:#FEF08A;
              text-shadow:0 4px 16px rgba(0,0,0,0.6);
            }
            """,
            """
            window.renderAt = (t) => {
              const p1 = easeOut(t / 0.45);
              document.getElementById('day').style.transform = `translateX(${(1-p1)*-140}px)`;
              document.getElementById('night').style.transform = `translateX(${(1-p1)*140}px)`;
              const cp = easeOutBack((t - 0.35) / 0.45);
              const bob = Math.sin(t * 4.5) * 8;
              document.getElementById('chibi').style.opacity = clamp((t - 0.3) / 0.2);
              document.getElementById('chibi').style.transform = `scale(${0.7 + 0.3*cp}) translateY(${bob}px)`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 14. card_price_ds_24_v5 — Full-bleed unified RMB ¥2.4 split! (ZERO $ contradiction, ZERO box!)
    cards.append({
        "name": "card_price_ds_24_v5",
        "dur": 7.6,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="bg-glow"></div>
            <img class="chibi-l" id="chibi" src="{ds_rice_b64}">
            <div class="num-col" id="nc">
              <div class="kicker">原赛 4,000 万 Token</div>
              <div class="hero-rmb num">¥2.4</div>
              <div class="sub-fx">折合原赛 0.33 美元</div>
            </div>
            """,
            """
            .bg-glow {
              position:absolute; inset:0;
              background: radial-gradient(circle at 68% 45%, rgba(37,99,235,0.40) 0%, #090D18 68%);
            }
            .chibi-l {
              position:absolute; left:300px; top:200px; width:470px; height:auto;
              filter: drop-shadow(0 24px 48px rgba(0,0,0,0.6));
            }
            .num-col { position:absolute; left:880px; top:240px; }
            .kicker { font-size:36px; font-weight:800; color:#93C5FD; letter-spacing:2px; margin-bottom:10px; }
            .hero-rmb {
              font-size:210px; font-weight:900; line-height:1.0; color:#FACC15;
              text-shadow: 0 12px 50px rgba(250,204,21,0.38);
            }
            .sub-fx { font-size:32px; font-weight:700; color:#CBD5E1; margin-top:22px; letter-spacing:1.5px; }
            """,
            """
            window.renderAt = (t) => {
              const p = easeOutBack(t / 0.45);
              document.getElementById('chibi').style.transform = `translateY(${Math.sin(t*4.2)*8}px) scale(${0.85+0.15*p})`;
              const np = easeOut((t - 0.15) / 0.45);
              document.getElementById('nc').style.opacity = np;
              document.getElementById('nc').style.transform = `translateX(${(1-np)*60}px)`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 15. card_price_raccoon_free_v5 — Full-bleed emerald-plum editorial split with ¥0 + API price subline (ZERO box!)
    cards.append({
        "name": "card_price_raccoon_free_v5",
        "dur": 7.6,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="bg-glow" id="bgw"></div>
            <img class="invite" id="inv" src="{raccoon_b64}">
            <div class="free-col" id="fc">
              <div class="kicker">商汤小浣熊客户端</div>
              <div class="hero-zero num">¥0</div>
              <div class="sub">限时免费  一分没收</div>
              <div class="api-note num">API 公开价：<span class="api-hi">输入 ¥1 · 输出 ¥4 · 缓存 ¥0.1</span> / 百万 Token（全天一口价）</div>
              <div class="stamp" id="st">纯属自用  绝无恰饭</div>
            </div>
            """,
            """
            .bg-glow {
              position:absolute; inset:-40px;
              background: radial-gradient(circle at 66% 45%, rgba(16,185,129,0.28) 0%, #090D18 68%);
            }
            .invite {
              position:absolute; left:290px; top:160px; width:430px; height:auto; border-radius:26px;
              transform:rotate(-3.5deg); box-shadow:0 28px 65px rgba(0,0,0,0.65);
            }
            .free-col { position:absolute; left:835px; top:195px; width:960px; }
            .kicker { font-size:34px; font-weight:800; color:#FDA4AF; letter-spacing:2px; }
            .hero-zero {
              font-size:205px; font-weight:900; line-height:1.0; color:#34D399;
              text-shadow: 0 12px 50px rgba(52,211,153,0.40);
            }
            .sub { font-size:40px; font-weight:800; color:#F8FAFC; margin-top:10px; }
            .api-note {
              margin-top:18px; font-size:24px; font-weight:700; color:#CBD5E1; letter-spacing:0.5px;
            }
            .api-hi { color:#FDE047; font-weight:800; }
            .stamp {
              display:inline-block; margin-top:26px; padding:10px 28px; border-radius:10px;
              border:3px solid #FDE047; color:#FEF08A; font-size:28px; font-weight:900;
              transform:rotate(-3deg);
            }
            """,
            """
            window.renderAt = (t) => {
              document.getElementById('bgw').style.transform = `translate(${Math.sin(t*0.7)*18}px, ${Math.cos(t*0.6)*12}px)`;
              const p = easeOut(t / 0.45);
              document.getElementById('inv').style.opacity = p;
              document.getElementById('inv').style.transform = `translateY(${(1-p)*40}px) rotate(-3.5deg)`;
              const fp = easeOut((t - 0.15) / 0.45);
              document.getElementById('fc').style.opacity = fp;
              document.getElementById('fc').style.transform = `translateX(${(1-fp)*60}px)`;
              document.getElementById('st').style.opacity = easeOut((t - 1.2) / 0.35);
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 16. card_overtime_leaderboard_v5 — Full-bleed animated 10-row rank climb with full official versions & costs!
    lb_rows = [
        ("#1", "GPT-6.2 Sol", "过 6 关  总造价 ¥55,213", 102.67, "Sol", False),
        ("#2", "Claude Opus 5.5", "过 5 关  总造价 ¥63,816", 79.02, "Opus", False),
        ("#3", "GPT-6 Astra", "过 5 关  总造价 ¥85,122", 73.48, "Astra", False),
        ("#4", "Gemini 4 Argon", "过 3 关  总造价 ¥52,140", 45.31, "Gemini", False),
        ("#5", "Grok 4.7", "过 3 关  总造价 ¥55,355", 35.62, "Grok", False),
        ("#6", "SenseNova 6.9 Flash", "加时 3 关  桥 ¥56,541", 32.63, "SenseNova", True),
        ("#7", "Kimi K3.1 Pro", "过 3 关  总造价 ¥58,365", 32.47, "Kimi", False),
        ("#8", "腾讯混元 Hy4", "过 3 关  总造价 ¥65,209", 31.45, "混元", False),
        ("#9", "豆包 Seed Evolving", "过 3 关  总造价 ¥59,441", 30.96, "豆包", False),
        ("#10", "DeepSeek V4.1 Flash", "过 3 关  总造价 ¥60,412", 27.93, "DeepSeek", False),
    ]
    lb_html = []
    for idx_r, (rk, nm, sub, sc, avk, is_sn) in enumerate(lb_rows):
        pct = min(100.0, sc / 102.67 * 100.0)
        cls = "lb-row sn" if is_sn else "lb-row"
        tag = "<span class='dom1'>参照榜国产第 1</span>" if is_sn else ""
        lb_html.append(
            f"<div class='{cls}' id='lb{idx_r}'>"
            f"<div class='rk num'>{rk}</div>"
            f"<img class='lav' src='{av[avk]}'>"
            f"<div class='linfo'><div class='lnm'>{nm}{tag}</div><div class='lsub'>{sub}</div>"
            f"<div class='ltrack'><div class='lbar' style='width:{pct:.1f}%'></div></div></div>"
            f"<div class='lsc num'>{sc:.2f}</div></div>"
        )
    cards.append({
        "name": "card_overtime_leaderboard_v5",
        "dur": 12.8,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="lb-hdr">
              <div class="lh-l"><span class="lbar-a"></span>加时赛参照总榜</div>
              <div class="lh-r num">29.25 → <span style="color:#FDE047">32.63</span></div>
            </div>
            <div class="lb-grid">{"".join(lb_html)}</div>
            """,
            """
            .lb-hdr {
              position:absolute; left:92px; top:76px; width:1736px;
              display:flex; justify-content:space-between; align-items:center;
            }
            .lh-l { display:flex; align-items:center; gap:18px; font-size:44px; font-weight:900; color:#FFFFFF; }
            .lbar-a { width:8px; height:44px; border-radius:4px; background:#FB7185; }
            .lh-r { font-size:40px; font-weight:900; color:#94A3B8; }
            .lb-grid {
              position:absolute; left:92px; top:166px; width:1736px;
              display:grid; grid-template-columns:1fr 1fr; gap:18px 42px;
            }
            .lb-row {
              display:flex; align-items:center; gap:18px; padding:16px 24px; border-radius:14px;
              background:rgba(30,41,59,0.52);
            }
            .lb-row.sn {
              background:linear-gradient(90deg, rgba(159,18,57,0.72), rgba(136,19,55,0.42));
              outline:3px solid #FACC15; box-shadow:0 10px 32px rgba(225,29,72,0.38);
            }
            .rk { width:56px; font-size:28px; font-weight:900; color:#94A3B8; }
            .sn .rk { color:#FDE047; }
            .lav { width:62px; height:62px; border-radius:50%; border:2px solid rgba(255,255,255,0.45); }
            .linfo { flex:1; }
            .lnm { font-size:26px; font-weight:900; color:#F8FAFC; display:flex; align-items:center; gap:12px; }
            .dom1 { font-size:18px; padding:2px 12px; border-radius:6px; background:#FACC15; color:#111827; font-weight:900; }
            .lsub { font-size:19px; font-weight:700; color:#94A3B8; margin:3px 0 8px; }
            .sn .lsub { color:#FECDD3; }
            .ltrack { height:8px; border-radius:4px; background:rgba(255,255,255,0.12); overflow:hidden; }
            .lbar { height:100%; border-radius:4px; background:#38BDF8; }
            .sn .lbar { background:linear-gradient(90deg, #FB7185, #FACC15); }
            .lsc { width:112px; text-align:right; font-size:34px; font-weight:900; color:#E2E8F0; }
            .sn .lsc { color:#FEF08A; }
            """,
            """
            window.renderAt = (t) => {
              for (let i = 0; i < 10; i++) {
                const el = document.getElementById('lb' + i);
                const p = easeOut((t - i * 0.10) / 0.42);
                el.style.opacity = p;
                el.style.transform = `translateY(${(1-p)*22}px)`;
              }
              if (t > 1.8) {
                const sn = document.getElementById('lb5');
                const pulse = 1 + 0.016 * Math.sin((t - 1.8) * 5.0);
                sn.style.transform = `scale(${pulse})`;
              }
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 17. card_overtime_016_zoom_v5 — Airy score-delta spotlight (leaves bottom open for unboxed Doubao + SenseNova!)
    cards.append({
        "name": "card_overtime_016_zoom_v5",
        "dur": 6.5,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="spot-row" id="sr">
              <div class="side-a">
                <img src="{av['SenseNova']}">
                <div class="s-rk" style="color:#FDE047">#6</div>
                <div class="s-nm">SenseNova 6.9 Flash</div>
                <div class="s-sc num" style="color:#FB7185">32.63</div>
              </div>
              <div class="delta" id="dl">
                <div class="d-num num">+0.16</div>
                <div class="d-lbl">登顶国产第 1</div>
              </div>
              <div class="side-b">
                <img src="{av['Kimi']}">
                <div class="s-rk" style="color:#94A3B8">#7</div>
                <div class="s-nm">Kimi K3.1 Pro</div>
                <div class="s-sc num" style="color:#38BDF8">32.47</div>
              </div>
            </div>
            """,
            """
            .spot-row {
              position:absolute; left:140px; top:165px; width:1640px;
              display:flex; align-items:center; justify-content:space-between;
            }
            .side-a, .side-b { width:560px; text-align:center; }
            .side-a img, .side-b img { width:126px; height:126px; border-radius:50%; border:4px solid #FFFFFF; }
            .s-rk { font-size:36px; font-weight:900; margin-top:16px; }
            .s-nm { font-size:34px; font-weight:800; color:#E2E8F0; margin-top:6px; }
            .s-sc { font-size:112px; font-weight:900; line-height:1.08; margin-top:8px; }
            .delta { text-align:center; }
            .d-num {
              font-size:96px; font-weight:900; color:#FACC15;
              text-shadow:0 8px 34px rgba(250,204,21,0.45);
            }
            .d-lbl { font-size:30px; font-weight:800; color:#FEF08A; margin-top:8px; letter-spacing:3px; }
            """,
            """
            window.renderAt = (t) => {
              const p = easeOut(t / 0.45);
              document.getElementById('sr').style.opacity = p;
              const dp = easeOutBack((t - 0.35) / 0.45);
              const pulse = 1 + 0.02 * Math.sin(t * 3.5);
              document.getElementById('dl').style.transform = `scale(${(0.7 + 0.3*dp) * pulse})`;
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 18. card_6panic_montage_v5 — Full 0–90 min timeline bar: RED used (0..56m24s, 62.7%) + GRAY unused (33m36s), 6 panic stamps on RED!
    panic_pts = [
        (21.11, "above", "第 1 次 · 19 分", "正赛首惊"),
        (34.44, "below", "第 2 次 · 31 分", "梅开二度"),
        (44.11, "above", "第 3 次 · 39:42", "正赛提前交"),
        (49.80, "below", "第 4 次", "加时再疑表"),
        (56.20, "above", "第 5 次", "加时五度慌"),
        (62.67, "below", "第 6 次 · 56:24", "全剧终统计"),
    ]
    p_html = []
    for i, (pct, pos, lbl, sub_l) in enumerate(panic_pts):
        p_html.append(
            f"<div class='p-mk {pos}' id='pm{i}' style='left:{pct:.2f}%'>"
            f"<div class='p-stem'></div>"
            f"<div class='p-dot'></div>"
            f"<div class='p-tag'><span class='p-main num'>{lbl}</span></div>"
            f"</div>"
        )
    cards.append({
        "name": "card_6panic_montage_v5",
        "dur": 7.2,
        "live_bg": None,
        "html": _wrap(
            f"""
            <div class="m-glow" id="mgw"></div>
            <div class="m-top">
              <div class="m-hdr"><span class="m-bar"></span>全场吓交卷 6 次全记录</div>
              <div class="m-stat num">90 分钟赛制 · 累计仅用 <span style="color:#FB7185">56 分 24 秒</span></div>
            </div>

            <div class="tl90">
              <div class="rail-gray" id="rgray">
                <div class="gray-lbl num" id="glbl">剩余 33 分 36 秒 未用</div>
              </div>
              <div class="rail-red" id="rred">
                <div class="red-main"></div>
                <div class="red-ot"></div>
              </div>
              <div class="main-end-tick" id="mtick"></div>
              <div class="end-cap" id="ecap"><span>90 分 终点</span></div>
              {"".join(p_html)}
              <div class="scale-row">
                <span style="left:0%">0 分</span>
                <span style="left:33.33%">30 分</span>
                <span style="left:66.67%">60 分</span>
                <span style="left:100%">90 分</span>
              </div>
            </div>

            <div class="legend-row">
              <span class="leg"><i style="background:#EF4444"></i>红色：已用时间（吓交卷均发生在此段）</span>
              <span class="leg"><i style="background:rgba(148,163,184,0.45)"></i>灰色：剩余未用时间</span>
            </div>
            """,
            """
            .m-glow {
              position:absolute; inset:-40px;
              background: radial-gradient(circle at 36% 52%, rgba(225,29,72,0.16) 0%, transparent 55%);
            }
            .m-top {
              position:absolute; left:120px; top:128px; width:1680px;
              display:flex; justify-content:space-between; align-items:center;
            }
            .m-hdr { display:flex; align-items:center; gap:18px; font-size:52px; font-weight:900; color:#FFFFFF; }
            .m-bar { width:9px; height:48px; border-radius:4px; background:#EF4444; }
            .m-stat {
              padding:10px 26px; border-radius:10px; background:rgba(30,41,59,0.7);
              border:1px solid rgba(148,163,184,0.3); font-size:28px; font-weight:800; color:#E2E8F0;
            }
            .tl90 {
              position:absolute; left:140px; top:480px; width:1640px; height:32px;
            }
            .rail-gray {
              position:absolute; left:0; top:0; width:100%; height:32px; border-radius:16px;
              background:rgba(148,163,184,0.32); border:2px solid rgba(203,213,225,0.42);
              display:flex; align-items:center; justify-content:flex-end; padding-right:115px;
            }
            .gray-lbl {
              font-size:22px; font-weight:800; color:#CBD5E1; letter-spacing:1px;
              text-shadow:0 2px 8px rgba(0,0,0,0.6);
            }
            .rail-red {
              position:absolute; left:0; top:0; width:62.67%; height:32px; border-radius:16px 0 0 16px;
              overflow:hidden;
            }
            .red-main {
              position:absolute; left:0; top:0; width:70.39%; height:100%; border-radius:16px 0 0 16px;
              background:linear-gradient(90deg, #B91C1C, #EF4444);
              box-shadow:0 0 26px rgba(239,68,68,0.45);
            }
            .red-ot {
              position:absolute; left:70.39%; top:0; width:29.61%; height:100%;
              background:linear-gradient(90deg, #EF4444, #FB7185);
              border-right:3px solid #FEF08A;
              box-shadow:0 0 24px rgba(251,113,133,0.45);
            }
            .main-end-tick {
              position:absolute; left:44.11%; top:-38px; height:108px; width:0;
              border-left:2px dashed rgba(253,224,71,0.55); z-index:3;
            }
            .main-end-tick span {
              position:absolute; top:-26px; left:6px; white-space:nowrap;
              font-size:17px; font-weight:800; color:rgba(253,224,71,0.85);
            }
            .end-cap {
              position:absolute; right:0; top:-10px; width:4px; height:52px; border-radius:2px; background:#E2E8F0;
            }
            .end-cap span {
              position:absolute; right:0; top:-36px; white-space:nowrap;
              font-size:22px; font-weight:900; color:#E2E8F0;
            }
            .p-mk { position:absolute; top:16px; width:0; height:0; }
            .p-dot {
              position:absolute; left:-13px; top:-13px; width:26px; height:26px; border-radius:50%;
              background:#DC2626; border:4px solid #FEF08A; box-shadow:0 0 18px rgba(250,204,21,0.85);
              z-index:4;
            }
            .p-stem {
              position:absolute; left:-1.5px; width:3px; background:#FEF08A; z-index:2;
            }
            .p-mk.above .p-stem { bottom:12px; height:58px; }
            .p-mk.below .p-stem { top:12px; height:58px; }
            .p-tag {
              position:absolute; transform:translateX(-50%); white-space:nowrap;
              padding:7px 18px; border-radius:10px; background:rgba(153,27,27,0.92);
              border:2px solid #FCA5A5; box-shadow:0 10px 26px rgba(0,0,0,0.55); z-index:5;
            }
            .p-mk.above .p-tag { bottom:72px; }
            .p-mk.below .p-tag { top:72px; }
            .p-main { font-size:25px; font-weight:900; color:#FFFFFF; }
            .scale-row {
              position:absolute; left:0; top:168px; width:100%; height:28px;
              border-top:1px solid rgba(148,163,184,0.28);
            }
            .scale-row span {
              position:absolute; top:8px; transform:translateX(-50%);
              font-size:20px; font-weight:700; color:#94A3B8; white-space:nowrap;
            }
            .legend-row {
              position:absolute; left:140px; top:735px; display:flex; gap:56px;
            }
            .leg { display:flex; align-items:center; gap:12px; font-size:24px; font-weight:700; color:#CBD5E1; }
            .leg i { display:inline-block; width:28px; height:14px; border-radius:4px; }
            """,
            """
            window.renderAt = (t) => {
              document.getElementById('mgw').style.transform = `translate(${Math.sin(t*0.7)*16}px, 0px)`;
              const rp = easeInOut(t / 1.85);
              document.getElementById('rred').style.clipPath = `inset(0 ${((1 - rp) * 100).toFixed(2)}% 0 0)`;
              document.getElementById('mtick').style.opacity = easeOut((rp - 0.68) / 0.22);
              document.getElementById('glbl').style.opacity = easeOut((t - 1.4) / 0.55);
              for (let i = 0; i < 6; i++) {
                const el = document.getElementById('pm' + i);
                const trigger = 0.28 + i * 0.25;
                const p = easeOutBack((t - trigger) / 0.34);
                el.style.opacity = clamp((t - trigger) / 0.14);
                el.style.transform = `scale(${0.6 + 0.4*p})`;
              }
            };
            """,
            stage_cls="opaque-navy",
        ),
    })

    # 19. card_ending_v5 — Warm sunset live 3D bay wide orbit + ORIGINAL FULL-BODY SenseNova standee on right!
    all10 = ["Sol", "Opus", "Astra", "Gemini", "Grok", "SenseNova", "Kimi", "混元", "豆包", "DeepSeek"]
    lamps = "".join(f"<img class='lamp{' sn-l' if k=='SenseNova' else ''}' src='{av[k]}'>" for k in all10)
    cards.append({
        "name": "card_ending_v5",
        "dur": 21.5,
        "live_bg": "clip_ending_bay_sunset_v5",
        "bg_fx": "eq=brightness=-0.06:saturation=1.06",
        "html": _wrap(
            f"""
            <div class="warm-scrim"></div>
            <img class="orig-standee" id="standee" src="{orig_fullbody}">

            <div class="left-p1" id="p1">
              <div class="next-k">下期预告  开源赛场</div>
              <div class="next-t">回旋镖大作战</div>
              <div class="vox-col">
                <img class="vox" src="{voxel_b64}">
                <div class="clk-cmd"><span class="cmd-code">$ clock.json</span>  <span class="cmd-desc">进场先手搓计时器</span></div>
              </div>
            </div>

            <div class="left-p2" id="p2">
              <div class="ask-t">哪座桥最让你开眼？</div>
              <div class="ask-s">弹幕告诉我  喜欢记得一键三连</div>
              <div class="lamps">{lamps}</div>
              <div class="see-u">SenseNova 踢馆挑战   下期见</div>
            </div>
            """,
            """
            .warm-scrim {
              position:absolute; inset:0;
              background: linear-gradient(90deg, rgba(10,14,24,0.82) 0%, rgba(10,14,24,0.52) 55%, rgba(10,14,24,0.12) 100%);
            }
            .orig-standee {
              position:absolute; right:92px; bottom:46px; height:935px; width:auto;
            }
            .left-p1, .left-p2 { position:absolute; left:112px; top:195px; width:960px; }
            .next-k { font-size:32px; font-weight:800; color:#FDE047; letter-spacing:4px; margin-bottom:14px; }
            .next-t {
              font-size:102px; font-weight:900; color:#FFFFFF; letter-spacing:2px;
              text-shadow:0 10px 36px rgba(0,0,0,0.55);
            }
            .vox-col { display:flex; flex-direction:column; align-items:flex-start; gap:26px; margin-top:34px; }
            .vox { height:158px; width:auto; }
            .clk-cmd { display:flex; align-items:baseline; gap:18px; }
            .cmd-code { font-family:Menlo,monospace; font-size:40px; font-weight:800; color:#34D399; }
            .cmd-desc { font-family:"PingFang SC",sans-serif; font-size:32px; color:#E2E8F0; font-weight:700; }

            .ask-t { font-size:82px; font-weight:900; color:#FFFFFF; text-shadow:0 8px 30px rgba(0,0,0,0.55); }
            .ask-s { font-size:38px; font-weight:800; color:#FDE047; margin-top:18px; letter-spacing:2px; }
            .lamps { display:flex; gap:16px; margin-top:52px; align-items:center; }
            .lamp { width:66px; height:66px; border-radius:50%; border:3px solid rgba(255,255,255,0.6); box-shadow:0 8px 18px rgba(0,0,0,0.45); }
            .sn-l { width:78px; height:78px; border-color:#FACC15; box-shadow:0 0 22px rgba(250,204,21,0.7); }
            .see-u { font-size:32px; font-weight:800; color:#CBD5E1; margin-top:42px; letter-spacing:3px; }
            """,
            """
            window.renderAt = (t) => {
              const sp = easeOut(t / 0.65);
              const bob = Math.sin(t * 2.0) * 5;
              document.getElementById('standee').style.opacity = sp;
              document.getElementById('standee').style.transform = `translateX(${(1-sp)*90}px) translateY(${bob}px)`;

              // Phase 1 (0..8.0s): EP11 teaser + voxel + clock.json
              // Phase 2 (8.2s..end): interactive sign-off + 10 AI avatar lamps
              const p1In = easeOut(t / 0.45);
              const p1Out = t > 7.7 ? 1 - easeOut((t - 7.7) / 0.45) : 1;
              document.getElementById('p1').style.opacity = p1In * p1Out;
              document.getElementById('p1').style.transform = `translateY(${(1-p1In)*26}px)`;

              const p2In = easeOut((t - 8.1) / 0.55);
              document.getElementById('p2').style.opacity = p2In;
              document.getElementById('p2').style.transform = `translateY(${(1-p2In)*32}px)`;
            };
            """,
        ),
    })

    return cards


def main() -> None:
    import argparse
    from playwright.sync_api import sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-test", action="store_true")
    ap.add_argument("--only", nargs="*", help="仅渲染指定卡片")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = build_cards_spec()
    if args.only:
        specs = [s for s in specs if s["name"] in set(args.only)]

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        for spec in specs:
            name = spec["name"]
            dur_s = float(spec["dur"])
            html_str = spec["html"]
            live_bg = spec.get("live_bg")
            bg_fx = spec.get("bg_fx", "")
            bg_ss = float(spec.get("bg_ss", 0.0))

            pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            errs: list[str] = []
            pg.on("pageerror", lambda err, e=errs: e.append(str(err)))
            try:
                pg.set_content(html_str, wait_until="load")
                pg.evaluate("() => document.fonts.ready")
                if args.dry_test:
                    for t in (0.0, dur_s * 0.35, dur_s * 0.75, max(0.0, dur_s - 0.1)):
                        pg.evaluate(f"window.renderAt({t:.4f})")
                    assert not errs, f"{name} pageerror: {errs}"
                    print(f"OK: {name} ({dur_s:.1f}s, live_bg={live_bg})")
                    continue

                out_mp4 = OUT_DIR / f"{name}.mp4"
                n_frames = int(round(dur_s * FPS))
                bg_mp4 = (RENDERS_DIR / f"{live_bg}.mp4") if live_bg else None

                if bg_mp4 is not None and bg_mp4.is_file():
                    fx_chain = f",{bg_fx}" if bg_fx else ""
                    seek_args = ["-ss", f"{bg_ss:.2f}"] if bg_ss > 0 else []
                    # STRICT ZERO-LOOP: assert live_bg clip covers full duration natively!
                    bg_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(bg_mp4)]).strip())
                    if bg_ss + dur_s > bg_dur + 0.15:
                        raise RuntimeError(f"禁止背景循环 ({name}): {bg_mp4.name} 时长 {bg_dur:.2f}s < {bg_ss:.2f}s + {dur_s:.2f}s")
                    cmd = [
                        "ffmpeg", "-y", "-v", "error",
                        *seek_args, "-i", str(bg_mp4),
                        "-f", "image2pipe", "-vcodec", "png", "-framerate", str(FPS), "-i", "-",
                        "-filter_complex", f"[0:v]scale=1920:1080,fps={FPS}{fx_chain}[bg];[bg][1:v]overlay=0:0:shortest=1[v]",
                        "-map", "[v]", "-t", f"{dur_s:.3f}",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(out_mp4),
                    ]
                    shot_kwargs = {"type": "png", "omit_background": True}
                else:
                    cmd = [
                        "ffmpeg", "-y", "-v", "error",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(out_mp4),
                    ]
                    shot_kwargs = {"type": "jpeg", "quality": 93}

                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                assert proc.stdin is not None
                try:
                    for fi in range(n_frames):
                        t = fi / float(FPS)
                        pg.evaluate(f"window.renderAt({t:.4f})")
                        buf = pg.screenshot(**shot_kwargs)
                        proc.stdin.write(buf)
                finally:
                    proc.stdin.close()
                rc = proc.wait()
                if rc != 0 or errs:
                    raise RuntimeError(f"Failed {name} rc={rc} errs={errs}")
                print(f"✅ Rendered {out_mp4.name} ({dur_s:.1f}s, {n_frames}f, live_bg={live_bg})")
            finally:
                pg.close()
        br.close()


if __name__ == "__main__":
    main()
