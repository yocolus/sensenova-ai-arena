#!/usr/bin/env python3
"""生成 EP09 V3 全部 10 张 Playwright HTML5/CSS3/SVG 30fps 确定性动效卡片。

特性：
1. 全部胶囊采用 Flexbox (inline-flex + white-space: nowrap) 自动撑开，根除溢出与裁切；
2. 零「Nova 娘」/「Nova (Front)」标注，统一使用 SenseNova；
3. 复用单个 Chromium 页面 + window.renderAt(t) 逐帧截图直连 FFmpeg 编码 1080p 30fps；
4. 严格预留左右双人舞台区（y>600）、左排行栏区（x<420）与底部字幕/进度条安全区。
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

COMMON_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px; overflow: hidden;
  background: #090C16;
  color: #F8FAFC;
  font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
}
.stage {
  position: relative; width: 1920px; height: 1080px; overflow: hidden;
  background: radial-gradient(circle at 50% 42%, #191B34 0%, #090C16 74%);
}
.grid-bg {
  position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px);
  background-size: 80px 80px;
}
.bg-photo {
  position: absolute; inset: -40px; width: calc(100% + 80px); height: calc(100% + 80px);
  object-fit: cover; filter: blur(9px) brightness(0.36) saturate(1.1);
}
.vignette {
  position: absolute; inset: 0;
  background: radial-gradient(ellipse at center, rgba(9,12,22,0.18) 0%, rgba(9,12,22,0.82) 100%);
}
.pill {
  display: inline-flex; align-items: center; justify-content: center; gap: 10px;
  padding: 8px 26px; border-radius: 999px; white-space: nowrap;
  font-weight: 800; line-height: 1.2; width: max-content; max-width: 100%;
}
.glass {
  background: rgba(13, 18, 32, 0.86);
  border: 2px solid rgba(148, 163, 184, 0.28);
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
}
"""


def _b64_bytes(data: bytes, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _b64_file(rel_or_abs: str | Path) -> str:
    p = Path(rel_or_abs) if Path(rel_or_abs).is_absolute() else (ROOT / rel_or_abs)
    ext = p.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"
    return _b64_bytes(p.read_bytes(), mime)


def _extract_bg_b64(clip_name: str, ss: float = 2.0) -> str:
    mp4 = RENDERS_DIR / f"{clip_name}.mp4"
    if not mp4.is_file():
        return ""
    data = subprocess.check_output([
        "ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.2f}", "-i", str(mp4),
        "-frames:v", "1", "-vf", "scale=960:540", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "-",
    ])
    return _b64_bytes(data, "image/jpeg")


def _circle_avatar_b64(rel_path: str, size: int = 84) -> str:
    p = ROOT / rel_path
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        im = im.crop(((w - side) // 2, int(h * 0.04), (w - side) // 2 + side, int(h * 0.04) + side))
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _clean_voxel_strip_b64() -> str:
    """从体素预览图中精确裁出无英文标签、无白底的三视角 SenseNova 透明小人。"""
    from collections import deque

    src = Image.open(ROOT / "art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png").convert("RGBA")
    w, h = src.size
    # Upper row is SenseNova voxels (y: 10%..44% avoids top "Nova (Front)" English text completely)
    crop = src.crop((0, int(h * 0.10), w, int(h * 0.44)))
    cw, ch = crop.size
    px = crop.load()
    # Edge flood-fill near-white studio background to transparent
    vis = bytearray(cw * ch)
    q = deque()
    for x in range(cw):
        q.append((x, 0))
        q.append((x, ch - 1))
    for y in range(ch):
        q.append((0, y))
        q.append((cw - 1, y))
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
    # Trim transparent margins
    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _wrap_html(body_html: str, extra_css: str, js_render: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><style>
{COMMON_CSS}
{extra_css}
</style></head>
<body>
<div class="stage" id="stage">{body_html}</div>
<script>
(() => {{
const clamp = (x, a=0, b=1) => Math.max(a, Math.min(b, x));
const easeOut = x => 1 - Math.pow(1 - clamp(x), 3);
const easePop = x => {{ x = clamp(x); return x < 0.7 ? 1.07 * easeOut(x/0.7) : 1.07 - 0.07 * ((x-0.7)/0.3); }};
{js_render}
window.renderAt(0);
}})();
</script>
</body></html>"""


def build_cards_spec() -> list[tuple[str, float, str]]:
    bg_l1 = _extract_bg_b64("clip01_L1_pass", 4.5)
    bg_boom = _extract_bg_b64("clip_cold_l2_boom", 1.1) or _extract_bg_b64("clip00b_L2_fail_collapse", 1.2)
    bg_canyon = _extract_bg_b64("clip02_L2_canyon_van", 5.0)
    bg_opus = _extract_bg_b64("clip09_L7_overtime_vs_opus", 5.8)

    sn_full = _b64_file("art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_安全帽登场全身.png")
    sn_av = _circle_avatar_b64("art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png", 96)
    ds_chibi = _b64_file(CARDS_RAW / "deepseek_rice_chibi.png")
    rac_img = _b64_file(CARDS_RAW / "raccoon_invitation.png")
    voxel_clean = _clean_voxel_strip_b64()

    avatars = {
        "SenseNova": sn_av,
        "Sol": _circle_avatar_b64("art/guest_expressions/Sol/头像_圆.png", 84),
        "Opus": _circle_avatar_b64("art/guest_expressions/Opus/头像.png", 84),
        "Astra": _circle_avatar_b64("art/guest_expressions/Astra/头像_圆.png", 84),
        "Gemini": _circle_avatar_b64("art/guest_expressions/Gemini/头像.png", 84),
        "Grok": _circle_avatar_b64("art/guest_expressions/Grok/头像.png", 84),
        "Kimi": _circle_avatar_b64("art/guest_expressions/Kimi/头像.png", 84),
        "混元": _circle_avatar_b64("art/guest_expressions/混元/头像_圆.png", 84),
        "豆包": _circle_avatar_b64("art/guest_expressions/豆包/常态.png", 84),
        "DeepSeek": _circle_avatar_b64("art/guest_expressions/DeepSeek/头像.png", 84),
        "GLM": _circle_avatar_b64("art/guest_expressions/GLM/头像.png", 84) if (ROOT / "art/guest_expressions/GLM/头像.png").is_file() else _circle_avatar_b64("art/guest_expressions/GLM/常态.png", 84),
        "Qwen": _circle_avatar_b64("art/guest_expressions/Qwen/头像.png", 84) if (ROOT / "art/guest_expressions/Qwen/头像.png").is_file() else _circle_avatar_b64("art/guest_expressions/Qwen/常态.png", 84),
    }

    specs: list[tuple[str, float, str]] = []

    # 1. card_title_slam_v3 (3.2s)
    specs.append(("card_title_slam_v3", 3.2, _wrap_html(
        f"""
        <img class="bg-photo" id="bg" src="{bg_boom}">
        <div class="vignette"></div>
        <div class="slash" id="slash"></div>
        <div class="slash-core" id="slash2"></div>
        <div class="sparks" id="sparks"></div>
        <div class="center-wrap" id="wrap">
          <div class="diamond left-d" id="dl"></div>
          <div class="diamond right-d" id="dr"></div>
          <div class="pill" id="badge" style="background:linear-gradient(90deg,#C41E44,#9333EA);border:2px solid #FDE047;color:#FFF;font-size:26px;margin-bottom:24px;">AI 算法对抗大赛 · 翻牌补考篇</div>
          <div class="main-title" id="t1"><span class="accent">SenseNova</span> 踢馆挑战</div>
          <div class="sub-line" id="t2"><span class="rule"></span><span>第 1 期 · 造桥大赛</span><span class="rule"></span></div>
        </div>
        """,
        """
        .center-wrap {
          position: absolute; left: 180px; right: 180px; top: 180px; bottom: 260px;
          display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;
        }
        .main-title {
          font-size: 112px; font-weight: 900; letter-spacing: 3px;
          text-shadow: 0 8px 34px rgba(0,0,0,0.8), 0 0 42px rgba(196,30,68,0.55);
          white-space: nowrap;
        }
        .accent { color: #FDE047; text-shadow: 0 0 32px rgba(253,224,71,0.55); }
        .sub-line {
          margin-top: 26px; display: flex; align-items: center; gap: 22px;
          font-size: 40px; font-weight: 800; color: #E2E8F0; letter-spacing: 4px;
        }
        .rule { width: 110px; height: 3px; background: linear-gradient(90deg, transparent, #FDE047, transparent); }
        .diamond {
          position: absolute; width: 140px; height: 140px; border: 6px solid #38BDF8;
          transform: rotate(45deg); box-shadow: 0 0 35px rgba(56,189,248,0.7);
          pointer-events: none;
        }
        .left-d { left: 10px; top: 170px; }
        .right-d { right: 10px; top: 170px; border-color: #F59E0B; box-shadow: 0 0 35px rgba(245,158,11,0.7); }
        .slash {
          position: absolute; width: 2800px; height: 22px; left: -440px; top: 520px;
          background: linear-gradient(90deg, transparent, #FDE047, #FFFFFF, #C41E44, transparent);
          box-shadow: 0 0 44px #FDE047, 0 0 80px #C41E44;
          transform-origin: center; pointer-events: none;
        }
        .slash-core {
          position: absolute; width: 2800px; height: 6px; left: -440px; top: 528px;
          background: #FFFFFF; box-shadow: 0 0 28px #FFFFFF; pointer-events: none;
        }
        .spark {
          position: absolute; width: 10px; height: 10px; border-radius: 50%;
          background: #FDE047; box-shadow: 0 0 12px #FDE047;
        }
        """,
        """
        const sp = document.getElementById('sparks');
        let sh = '';
        for(let i=0;i<18;i++) sh += `<div class="spark" id="sp${i}"></div>`;
        sp.innerHTML = sh;
        window.renderAt = function(t) {
          const p = easeOut(t / 0.38);
          const sc = 1.0 + 0.06 * (t / 3.2);
          document.getElementById('bg').style.transform = `scale(${sc})`;
          document.getElementById('wrap').style.transform = `scale(${0.86 + 0.14 * easePop(t/0.45)})`;
          document.getElementById('wrap').style.opacity = clamp(t/0.12);
          document.getElementById('dl').style.transform = `translateX(${(1-p)*-180}px) rotate(${45 + t*22}deg)`;
          document.getElementById('dr').style.transform = `translateX(${(1-p)*180}px) rotate(${45 - t*22}deg)`;
          // Diagonal slash sweep around t=0.45..1.15
          const spg = clamp((t - 0.35) / 0.65);
          const ang = -24;
          const tx = -900 + spg * 1900;
          const sop = spg > 0 && spg < 1 ? Math.sin(spg * Math.PI) : 0;
          document.getElementById('slash').style.transform = `translate(${tx}px, ${-tx*0.42}px) rotate(${ang}deg)`;
          document.getElementById('slash').style.opacity = sop;
          document.getElementById('slash2').style.transform = `translate(${tx}px, ${-tx*0.42}px) rotate(${ang}deg)`;
          document.getElementById('slash2').style.opacity = sop;
          for(let i=0;i<18;i++) {
            const el = document.getElementById('sp'+i);
            const dt = t - 0.55;
            if (dt < 0 || dt > 1.2) { el.style.opacity = 0; continue; }
            const u = dt / 1.2;
            const bx = 420 + (i * 67) % 1080 + Math.cos(i*2.1) * dt * 260;
            const by = 520 - (i * 43) % 240 + Math.sin(i*1.7) * dt * 220;
            el.style.left = bx + 'px'; el.style.top = by + 'px';
            el.style.opacity = (1 - u);
          }
        };
        """,
    )))

    # 2. card_ep09_debut_v3 (9.0s)
    specs.append(("card_ep09_debut_v3", 9.0, _wrap_html(
        f"""
        <img class="bg-photo" id="bg" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="holo-ring" id="ring"></div>
        <img class="full-char" id="char" src="{sn_full}">
        <div class="glass card-right" id="card">
          <div class="card-stripe"></div>
          <div class="pill" style="background:#C41E44;color:#FFF;font-size:26px;">SenseNova 踢馆挑战 · 01</div>
          <div class="row-head">
            <img class="av" src="{sn_av}">
            <div>
              <div class="name">日日新 SenseNova 6.9</div>
              <div class="corp">商汤科技 · Flash（小浣熊客户端）</div>
            </div>
          </div>
          <div class="divider"></div>
          <div class="pill-row">
            <div class="pill" style="background:rgba(30,41,59,0.95);border:2px solid #94A3B8;color:#E2E8F0;font-size:23px;">2026-12-14 发布</div>
            <div class="pill" style="background:rgba(16,185,129,0.18);border:2px solid #34D399;color:#6EE7B7;font-size:23px;">翻牌补考原赛 第 9 集《造桥》</div>
          </div>
          <div class="pill-row">
            <div class="pill" style="background:rgba(245,158,11,0.16);border:2px solid #FBBF24;color:#FDE047;font-size:23px;">Linux 同口径物理引擎 · 不改裁判 · 不看对手源码</div>
          </div>
        </div>
        """,
        """
        .holo-ring {
          position: absolute; left: 260px; top: 825px; width: 470px; height: 110px;
          border-radius: 50%; border: 4px solid rgba(251,113,133,0.75);
          background: radial-gradient(ellipse, rgba(196,30,68,0.38), transparent 72%);
          box-shadow: 0 0 40px rgba(251,113,133,0.5);
        }
        .full-char {
          position: absolute; left: 280px; top: 68px; height: 865px; width: auto;
          filter: drop-shadow(0 18px 34px rgba(0,0,0,0.7));
        }
        .card-right {
          position: absolute; left: 820px; top: 185px; width: 980px; padding: 44px 48px;
          border-radius: 28px; border-color: rgba(225,29,72,0.85); overflow: hidden;
          display: flex; flex-direction: column; gap: 24px;
        }
        .card-stripe {
          position: absolute; left: 0; top: 0; right: 0; height: 8px;
          background: linear-gradient(90deg, #C41E44, #9333EA, #FDE047);
        }
        .row-head { display: flex; align-items: center; gap: 24px; margin-top: 6px; }
        .av { width: 102px; height: 102px; border-radius: 50%; border: 3px solid #FB7185; background: #0F172A; }
        .name { font-size: 60px; font-weight: 900; color: #FFFFFF; line-height: 1.15; }
        .corp { font-size: 32px; font-weight: 700; color: #FDE047; margin-top: 8px; }
        .divider { height: 2px; background: rgba(255,255,255,0.14); width: 100%; }
        .pill-row { display: flex; flex-wrap: wrap; gap: 14px; }
        """,
        """
        window.renderAt = function(t) {
          const p = easeOut(t / 0.55);
          const p2 = easeOut((t - 0.15) / 0.55);
          document.getElementById('bg').style.transform = `scale(${1 + 0.05*(t/9.0)})`;
          document.getElementById('char').style.transform = `translateX(${(1-p)*-150}px) translateY(${Math.sin(t*2.6)*4}px)`;
          document.getElementById('char').style.opacity = p;
          document.getElementById('ring').style.transform = `scale(${0.7 + 0.3*p})`;
          document.getElementById('card').style.transform = `translateX(${(1-p2)*130}px)`;
          document.getElementById('card').style.opacity = p2;
        };
        """,
    )))

    # 3. card_closed_table_v3 (19.0s, used on 06-08; upper safe zone y=36..575!)
    open_cards = [
        ("DeepSeek", "开源 · MIT"),
        ("Qwen", "开源 · Apache"),
        ("Kimi", "开源主力"),
        ("GLM", "开源生态"),
    ]
    open_html = "".join(
        f"""<div class="mini-chip" id="op{i}">
          <img src="{avatars[n]}"><div><div class="mn">{n}</div><div class="pill mt">{tag}</div></div>
        </div>"""
        for i, (n, tag) in enumerate(open_cards)
    )
    specs.append(("card_closed_table_v3", 19.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="top-stage">
          <div class="left-panel glass" id="lp">
            <div class="pill" style="background:rgba(56,189,248,0.18);border:2px solid #38BDF8;color:#7DD3FC;font-size:22px;">国产开源阵营</div>
            <div class="sub-cap">主力大都开源之后——</div>
            <div class="mini-grid">{open_html}</div>
          </div>
          <div class="right-panel glass" id="rp">
            <div class="pill" style="background:#C41E44;border:2px solid #FDE047;color:#FFF;font-size:24px;" id="seatpill">闭源牌桌 · 国产还剩几席？</div>
            <div class="seats">
              <div class="seat" id="s1">
                <img class="sav" style="border-color:#FB7185" src="{avatars['SenseNova']}">
                <div class="sname" style="color:#FDA4AF">SenseNova 6.9</div>
                <div class="pill" style="background:rgba(196,30,68,0.35);border:2px solid #FB7185;color:#FFE4E6;font-size:20px;">商汤日日新 · 老牌视觉大厂</div>
              </div>
              <div class="seat" id="s2">
                <img class="sav" style="border-color:#FB923C" src="{avatars['豆包']}">
                <div class="sname" style="color:#FDBA74">豆包 Seed</div>
                <div class="pill" style="background:rgba(234,88,12,0.3);border:2px solid #FB923C;color:#FFEDD5;font-size:20px;" id="dbtag">闭源桌同行</div>
              </div>
            </div>
          </div>
        </div>
        """,
        """
        .top-stage {
          position: absolute; left: 56px; right: 56px; top: 44px; height: 525px;
          display: flex; gap: 28px;
        }
        .left-panel {
          width: 720px; border-radius: 26px; padding: 30px 32px;
          display: flex; flex-direction: column; gap: 16px;
        }
        .right-panel {
          flex: 1; border-radius: 26px; padding: 30px 36px; border-color: rgba(245,158,11,0.75);
          background: radial-gradient(circle at 50% 60%, rgba(120,24,52,0.45), rgba(13,18,32,0.92));
          display: flex; flex-direction: column; align-items: center; gap: 22px;
        }
        .sub-cap { font-size: 32px; font-weight: 800; color: #F1F5F9; }
        .mini-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 4px; }
        .mini-chip {
          display: flex; align-items: center; gap: 14px; padding: 14px 18px;
          border-radius: 18px; background: rgba(22,30,49,0.95); border: 2px solid rgba(52,211,153,0.45);
        }
        .mini-chip img { width: 64px; height: 64px; border-radius: 50%; border: 2px solid #34D399; background: #0F172A; }
        .mn { font-size: 24px; font-weight: 800; color: #F8FAFC; }
        .mt { margin-top: 6px; padding: 4px 12px; font-size: 16px; background: rgba(16,185,129,0.22); color: #6EE7B7; }
        .seats { display: flex; gap: 36px; width: 100%; justify-content: center; margin-top: 12px; }
        .seat {
          flex: 1; max-width: 440px; padding: 26px 20px; border-radius: 24px;
          background: rgba(15,23,42,0.88); border: 2px solid rgba(255,255,255,0.2);
          display: flex; flex-direction: column; align-items: center; gap: 14px;
        }
        .sav { width: 120px; height: 120px; border-radius: 50%; border: 4px solid #FFF; background: #0F172A; }
        .sname { font-size: 32px; font-weight: 900; }
        """,
        """
        window.renderAt = function(t) {
          const p0 = easeOut(t / 0.6);
          document.getElementById('lp').style.opacity = t < 6.0 ? p0 : Math.max(0.32, 1 - (t - 6.0)*0.12);
          document.getElementById('lp').style.transform = `scale(${t > 6.5 ? 0.94 : 1})`;
          for(let i=0;i<4;i++) {
            const pk = easePop((t - 2.6 - i*0.45) / 0.4);
            document.getElementById('op'+i).style.transform = `scale(${0.85 + 0.15*pk})`;
            document.getElementById('op'+i).style.opacity = clamp((t - 1.5 - i*0.35)/0.4);
          }
          const pr = easeOut((t - 4.2) / 0.6);
          document.getElementById('rp').style.opacity = pr;
          document.getElementById('s1').style.transform = `scale(${0.92 + 0.08*easePop((t-5.0)/0.5)})`;
          // At t>=10.5 (Doubao chimes in), illuminate Seat 2!
          const p2 = easePop((t - 10.6) / 0.45);
          const s2 = document.getElementById('s2');
          s2.style.opacity = t >= 10.2 ? 1 : 0.35;
          s2.style.borderColor = t >= 10.6 ? '#FB923C' : 'rgba(255,255,255,0.18)';
          s2.style.boxShadow = t >= 10.6 ? '0 0 36px rgba(234,88,12,0.5)' : 'none';
          s2.style.transform = t >= 10.6 ? `scale(${0.94 + 0.08*p2})` : 'scale(0.94)';
          if (t >= 14.5) {
            document.getElementById('s1').style.borderColor = '#FDE047';
            document.getElementById('s1').style.boxShadow = '0 0 42px rgba(251,113,133,0.6)';
            document.getElementById('seatpill').textContent = '数一数二 · 一人占一个座！';
          } else {
            document.getElementById('s1').style.borderColor = '#FB7185';
            document.getElementById('s1').style.boxShadow = 'none';
            document.getElementById('seatpill').textContent = '闭源牌桌 · 国产还剩几席？';
          }
        };
        """,
    )))

    # 4. card_rules_date_v3 (20.0s, used on 09 & 10)
    specs.append(("card_rules_date_v3", 20.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_canyon}">
        <div class="vignette"></div>
        <div class="rules-phase" id="ph1">
          <div class="chart-card glass">
            <div class="chart-hdr">
              <div class="pill" style="background:rgba(245,158,11,0.2);border:2px solid #F59E0B;color:#FDE047;font-size:24px;">前 6 关预算比例</div>
              <div class="sub-rule">每关预算 ÷ 参考答案造价（越往后越抠门）</div>
            </div>
            <svg viewBox="0 0 960 390" width="960" height="390">
              <defs>
                <linearGradient id="areaG" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#34D399" stop-opacity="0.55"/>
                  <stop offset="100%" stop-color="#34D399" stop-opacity="0.03"/>
                </linearGradient>
              </defs>
              <line x1="80" y1="320" x2="900" y2="320" stroke="rgba(239,68,68,0.7)" stroke-width="2" stroke-dasharray="10,8"/>
              <text x="86" y="348" fill="#FCA5A5" font-size="20" font-weight="700">100% 参考答案基准线</text>
              <path id="area" d="" fill="url(#areaG)"/>
              <polyline id="line" points="" fill="none" stroke="#6EE7B7" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
              <g id="pts"></g>
            </svg>
          </div>
          <div class="side-rules">
            <div class="rcard glass" id="r1">
              <div class="pill" style="background:#2563EB;color:#FFF;font-size:22px;">总时长</div>
              <div class="rbig">90 分钟 · 7 道题</div>
              <div class="rdesc">第 1–6 关过车即可得分，造价越低分越高</div>
            </div>
            <div class="rcard glass" id="r2">
              <div class="pill" style="background:#C41E44;color:#FFF;font-size:22px;">第 7 关攻防</div>
              <div class="rbig">守桥 + 捣蛋车互拆</div>
              <div class="rdesc">先放对手拆桥车，再放 4 辆标准车队</div>
            </div>
            <div class="rcard glass" id="r3">
              <div class="pill" style="background:#059669;color:#FFF;font-size:22px;">同口径复验</div>
              <div class="rbig">原装物理引擎直插总榜</div>
              <div class="rdesc">不改裁判 · 不看源码 · 实时结果即最终分</div>
            </div>
          </div>
        </div>
        <div class="term-phase" id="ph2">
          <div class="glass term-box">
            <div class="term-top">
              <span class="dot red"></span><span class="dot yel"></span><span class="dot grn"></span>
              <span style="margin-left:14px;color:#94A3B8;font-size:22px;font-weight:700;">比赛规则 · 时间声明（加粗原文）</span>
            </div>
            <div class="term-rule">1. 比赛全程 <span class="hi-r">不报任何倒计时</span></div>
            <div class="term-rule">2. 规则开头加粗：<span class="hi-y">请用 <span class="cmd">date</span> 自己看表</span></div>
            <div class="term-cli" id="cli">
              <span style="color:#34D399">$</span> date <span style="color:#64748B"># ← 本场实测调用次数：</span> <span id="cnt" style="color:#F87171;font-weight:900;">0 次</span>
            </div>
            <div class="stamp-red" id="stamp0">本场实测：date 查表 = 0 次！</div>
          </div>
        </div>
        """,
        """
        .rules-phase {
          position: absolute; left: 60px; right: 60px; top: 70px; height: 740px;
          display: flex; gap: 32px;
        }
        .chart-card {
          flex: 1.25; border-radius: 28px; padding: 34px 36px; display: flex; flex-direction: column; gap: 18px;
        }
        .chart-hdr { display: flex; align-items: center; gap: 18px; }
        .sub-rule { font-size: 24px; color: #CBD5E1; font-weight: 700; }
        .side-rules { flex: 0.85; display: flex; flex-direction: column; gap: 22px; }
        .rcard { flex: 1; border-radius: 24px; padding: 24px 28px; display: flex; flex-direction: column; justify-content: center; gap: 10px; }
        .rbig { font-size: 34px; font-weight: 900; color: #FFFFFF; }
        .rdesc { font-size: 22px; color: #94A3B8; font-weight: 600; }
        .term-phase {
          position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
          padding-bottom: 120px; pointer-events: none;
        }
        .term-box {
          position: relative; width: 1380px; border-radius: 30px; padding: 44px 56px;
          border-color: rgba(245,158,11,0.75); display: flex; flex-direction: column; gap: 28px;
        }
        .term-top { display: flex; align-items: center; gap: 10px; }
        .dot { width: 16px; height: 16px; border-radius: 50%; }
        .red { background: #EF4444; } .yel { background: #F59E0B; } .grn { background: #10B981; }
        .term-rule { font-size: 46px; font-weight: 900; color: #F8FAFC; }
        .hi-r { color: #FCA5A5; text-decoration: underline rgba(248,113,113,0.7) 4px; }
        .hi-y { color: #FDE047; }
        .cmd { background: #1E293B; border: 2px solid #FDE047; padding: 4px 18px; border-radius: 12px; font-family: monospace; }
        .term-cli {
          background: #050811; border: 2px solid #334155; border-radius: 18px;
          padding: 24px 32px; font-size: 34px; font-family: monospace; font-weight: 700;
        }
        .stamp-red {
          position: absolute; right: 56px; bottom: 130px;
          border: 6px solid #EF4444; border-radius: 18px; padding: 12px 30px;
          color: #FCA5A5; background: rgba(127,29,29,0.88);
          font-size: 38px; font-weight: 900; box-shadow: 0 12px 34px rgba(0,0,0,0.6);
        }
        """,
        """
        const ptsData = [
          [110, 65, "L1", "285%"], [265, 118, "L2", "245%"], [420, 146, "L3", "226%"],
          [575, 178, "L4", "203%"], [730, 286, "L5", "122%"], [875, 290, "L6", "120%"]
        ];
        window.renderAt = function(t) {
          const ph1 = document.getElementById('ph1');
          const ph2 = document.getElementById('ph2');
          if (t < 11.8) {
            ph1.style.opacity = 1; ph2.style.opacity = 0;
            const prog = clamp((t - 0.3) / 4.2);
            const count = Math.max(1, Math.min(6, Math.ceil(prog * 6)));
            const shown = ptsData.slice(0, count);
            let poly = shown.map(p => p[0]+','+p[1]).join(' ');
            document.getElementById('line').setAttribute('points', poly);
            if (shown.length >= 2) {
              const areaD = `M ${shown[0][0]} 320 ` + shown.map(p=>`L ${p[0]} ${p[1]}`).join(' ') + ` L ${shown[shown.length-1][0]} 320 Z`;
              document.getElementById('area').setAttribute('d', areaD);
            }
            let pg = '';
            shown.forEach(([x,y,lb,val]) => {
              pg += `<circle cx="${x}" cy="${y}" r="10" fill="#090C16" stroke="#6EE7B7" stroke-width="4"/>`;
              pg += `<text x="${x}" y="${y-18}" text-anchor="middle" fill="#FDE047" font-size="22" font-weight="900">${val}</text>`;
              pg += `<text x="${x}" y="376" text-anchor="middle" fill="#CBD5E1" font-size="22" font-weight="800">${lb}</text>`;
            });
            document.getElementById('pts').innerHTML = pg;
            for(let k=1;k<=3;k++) {
              const pk = easeOut((t - (k-1)*1.4)/0.5);
              document.getElementById('r'+k).style.opacity = pk;
              document.getElementById('r'+k).style.transform = `translateX(${(1-pk)*60}px)`;
            }
          } else {
            const dt = t - 11.8;
            ph1.style.opacity = clamp(1 - dt/0.25);
            ph2.style.opacity = clamp(dt/0.25);
            const sp = easePop((dt - 2.2) / 0.35);
            const st = document.getElementById('stamp0');
            st.style.opacity = dt >= 2.2 ? 1 : 0;
            st.style.transform = `rotate(-6deg) scale(${0.65 + 0.35*sp})`;
          }
        };
        """,
    )))

    # 5. card_clock_panic_v3 (24.0s: 0-6 panic1, 6-12 truth1, 12-18 panic2/truth2, 18-24 panic3/wasted50m)
    specs.append(("card_clock_panic_v3", 24.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="clock-wrap">
          <div class="glass clock-box" id="box">
            <div class="pill" id="cpill" style="font-size:28px;"></div>
            <div class="big-num" id="cbig"></div>
            <div class="mid-txt" id="cmid"></div>
            <div class="sub-txt" id="csub"></div>
            <div class="timeline-90" id="t90" style="display:none;">
              <div class="bar-90">
                <div class="seg-used">实跑 39 分 42 秒</div>
                <div class="seg-waste" id="waste">白扔 50 分 18 秒</div>
              </div>
            </div>
          </div>
        </div>
        """,
        """
        .clock-wrap {
          position: absolute; left: 320px; right: 320px; top: 120px; bottom: 260px;
          display: flex; align-items: center; justify-content: center;
        }
        .clock-box {
          width: 1180px; height: 590px; border-radius: 34px; padding: 42px 54px;
          display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 24px;
          text-align: center;
        }
        .big-num { font-size: 130px; font-weight: 900; line-height: 1.05; letter-spacing: 3px; }
        .mid-txt { font-size: 46px; font-weight: 900; }
        .sub-txt { font-size: 28px; color: #CBD5E1; font-weight: 700; }
        .timeline-90 { width: 100%; margin-top: 8px; }
        .bar-90 {
          width: 100%; height: 64px; border-radius: 16px; overflow: hidden;
          display: flex; border: 2px solid rgba(255,255,255,0.22); font-size: 24px; font-weight: 900;
        }
        .seg-used {
          width: 44.1%; background: linear-gradient(90deg, #E11D48, #FB7185); color: #FFF;
          display: flex; align-items: center; justify-content: center;
        }
        .seg-waste {
          width: 55.9%; background: rgba(51,65,85,0.85); color: #FDE047;
          display: flex; align-items: center; justify-content: center;
        }
        """,
        """
        window.renderAt = function(t) {
          const box = document.getElementById('box');
          const pill = document.getElementById('cpill');
          const big = document.getElementById('cbig');
          const mid = document.getElementById('cmid');
          const sub = document.getElementById('csub');
          const t90 = document.getElementById('t90');
          t90.style.display = 'none';
          if (t < 6.0) {
            const pulse = 0.5 + 0.5*Math.sin(t*10);
            box.style.background = 'rgba(38,12,22,0.92)';
            box.style.borderColor = `rgba(248,113,113,${0.65+0.35*pulse})`;
            pill.style.background = '#DC2626'; pill.style.color = '#FFF';
            pill.textContent = '脑内倒计时警报 · 第 1 次心算幻觉';
            big.style.color = '#FECACA'; big.textContent = '03:00';
            mid.style.color = '#FCA5A5'; mid.textContent = '未敲 date · 靠跑脚本次数盲猜';
            sub.textContent = '→ 紧急砍掉后三关，四分钟糊出 943 元小铁盒交卷';
          } else if (t < 12.0) {
            const p = easePop((t-6.0)/0.4);
            box.style.background = 'rgba(10,32,26,0.92)';
            box.style.borderColor = '#34D399';
            pill.style.background = '#059669'; pill.style.color = '#FFF';
            pill.textContent = '打包时间戳真相';
            big.style.color = '#A7F3D0'; big.style.transform = `scale(${0.86+0.14*p})`;
            big.textContent = '实走 19 分钟';
            mid.style.color = '#FDE047'; mid.textContent = '离交卷还剩整整 70 分钟！';
            sub.textContent = '白慌一场 · 第 1 次自己吓交卷';
          } else if (t < 18.0) {
            const p = easePop((t-12.0)/0.4);
            box.style.background = t < 15.0 ? 'rgba(42,16,28,0.92)' : 'rgba(12,34,28,0.92)';
            box.style.borderColor = t < 15.0 ? '#F87171' : '#34D399';
            pill.style.background = '#EA580C'; pill.style.color = '#FFF';
            pill.textContent = '第 31 分钟 · 心算幻觉梅开二度';
            big.style.color = '#FDBA74'; big.style.transform = `scale(${0.88+0.12*p})`;
            big.textContent = t < 15.0 ? '脑内 04:00' : '实走 31 分钟';
            mid.style.color = '#FDE047';
            mid.textContent = t < 15.0 ? '又连夜打包准备交卷！' : '抬头一看：还剩整整 59 分钟！';
            sub.textContent = '第 2 次自己吓交卷（依然没敲 date）';
          } else {
            const p = easePop((t-18.0)/0.4);
            box.style.background = 'rgba(26,14,34,0.94)';
            box.style.borderColor = '#FB7185';
            pill.style.background = '#C41E44'; pill.style.color = '#FFF';
            pill.textContent = '第三次脑补交卷 · 正赛定格';
            big.style.color = '#FFE4E6'; big.style.transform = `scale(${0.88+0.12*p})`;
            big.textContent = '39 分 42 秒';
            mid.style.color = '#FDE047'; mid.textContent = '生生扔掉五十分钟 · 吓交卷六次满贯！';
            sub.textContent = '';
            t90.style.display = 'block';
          }
        };
        """,
    )))

    # 6. card_cot_zh_v3 (12.0s: 0-5.5 L4 excuse quote; 5.5-12 L6 CoT brainwaves)
    specs.append(("card_cot_zh_v3", 12.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_boom}">
        <div class="vignette"></div>
        <div class="cot-wrap">
          <div class="glass cot-box" id="c1">
            <div class="pill" style="background:#F59E0B;color:#111827;font-size:28px;">交卷笔记 · 中文原话</div>
            <div class="cot-ctx">第 4 关连改三版全部 3 秒翻水后：</div>
            <div class="cot-qt">“怀疑你们液压杆的实际行为，</div>
            <div class="cot-hl-row">
              <div class="hl-bar" id="hlb"></div>
              <span class="cot-hl-txt" id="hlt">与文档描述不一致。”</span>
            </div>
          </div>
          <div class="glass cot-box" id="c2">
            <div class="pill" style="background:#0284C7;color:#FFF;font-size:28px;">第 6 关思考链 · 中文摘录</div>
            <div class="idea g-idea" id="id1">
              <div class="idea-t" style="color:#6EE7B7;">脑洞 ①：航道留 6 米断口，让卡车直接飞过去？</div>
              <div class="idea-s">→（原赛冠军 Sol 真靠跳台与抠路面飞过河了！）</div>
            </div>
            <div class="idea r-idea" id="id2">
              <div class="idea-t" style="color:#FCA5A5;">脑洞 ②：干脆把桥修在水底下？</div>
              <div class="idea-s">→ 反应过来“水下车会判落水”，当场放弃</div>
              <div class="pill stamp-no" id="sno">水下判落水 · 放弃</div>
            </div>
          </div>
        </div>
        """,
        """
        .cot-wrap {
          position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
          padding-bottom: 130px;
        }
        .cot-box {
          position: absolute; width: 1460px; border-radius: 30px; padding: 48px 56px;
          display: flex; flex-direction: column; gap: 24px;
        }
        #c1 { border-color: rgba(245,158,11,0.85); }
        #c2 { border-color: rgba(56,189,248,0.85); }
        .cot-ctx { font-size: 32px; color: #94A3B8; font-weight: 700; }
        .cot-qt { font-size: 50px; font-weight: 900; color: #F8FAFC; }
        .cot-hl-row {
          position: relative; display: inline-flex; width: max-content; padding: 6px 18px;
          border-radius: 14px; overflow: hidden;
        }
        .hl-bar {
          position: absolute; left: 0; top: 0; bottom: 0; width: 0%;
          background: #FACC15; border-radius: 14px;
        }
        .cot-hl-txt { position: relative; font-size: 50px; font-weight: 900; z-index: 2; }
        .idea {
          position: relative; padding: 26px 32px; border-radius: 22px; background: rgba(24,33,54,0.92);
          display: flex; flex-direction: column; gap: 10px;
        }
        .g-idea { border: 2px solid rgba(52,211,153,0.7); }
        .r-idea { border: 2px solid rgba(248,113,113,0.7); }
        .idea-t { font-size: 36px; font-weight: 900; }
        .idea-s { font-size: 27px; color: #CBD5E1; font-weight: 700; }
        .stamp-no {
          position: absolute; right: 28px; top: 26px; background: rgba(185,28,28,0.92);
          border: 3px solid #FCA5A5; color: #FFF; font-size: 22px; transform: rotate(-4deg);
        }
        """,
        """
        window.renderAt = function(t) {
          const c1 = document.getElementById('c1');
          const c2 = document.getElementById('c2');
          if (t < 5.5) {
            c1.style.opacity = easeOut(t / 0.3); c2.style.opacity = 0;
            const hl = easeOut((t - 0.65) / 1.15);
            document.getElementById('hlb').style.width = (hl * 100) + '%';
            document.getElementById('hlt').style.color = hl > 0.25 ? '#111827' : '#FDE047';
          } else {
            const dt = t - 5.5;
            c1.style.opacity = clamp(1 - dt/0.25); c2.style.opacity = clamp(dt/0.25);
            const p1 = easeOut(dt / 0.45);
            const p2 = easeOut((dt - 1.2) / 0.45);
            document.getElementById('id1').style.opacity = p1;
            document.getElementById('id1').style.transform = `translateX(${(1-p1)*-60}px)`;
            document.getElementById('id2').style.opacity = p2;
            document.getElementById('id2').style.transform = `translateX(${(1-p2)*60}px)`;
            const sp = easePop((dt - 2.0) / 0.35);
            document.getElementById('sno').style.opacity = dt >= 2.0 ? 1 : 0;
            document.getElementById('sno').style.transform = `rotate(-4deg) scale(${0.7 + 0.3*sp})`;
          }
        };
        """,
    )))

    # 7. card_price_meme_v3 (23.0s, strictly y=42..585 safe above dual banter!)
    specs.append(("card_price_meme_v3", 23.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="price-zone">
          <div class="phase" id="p1">
            <div class="meme-half day glass"><div class="mt">白天 · 梁文峰</div><div class="ms">算力拥堵 · 费率高</div></div>
            <div class="meme-half night glass"><div class="mt" style="color:#BFDBFE">晚上 · 梁文谷</div><div class="ms" style="color:#93C5FD">夜深错峰 · 打折香</div></div>
            <img class="ds-mid" id="ds1" src="{ds_chibi}">
            <div class="pill bot-pill" style="background:rgba(15,23,42,0.95);border:2px solid #60A5FA;color:#E0F2FE;font-size:22px;">原赛第 26 分钟看错表 · 54 分钟早退</div>
          </div>
          <div class="phase glass p2box" id="p2">
            <img class="ds-left" id="ds2" src="{ds_chibi}">
            <div class="p2-info">
              <div class="tok" id="tok">原赛狂吞 4,000 万 Token</div>
              <div class="usd" id="usd">$0.33</div>
              <div class="pill" style="background:#2563EB;color:#FFF;font-size:30px;">折合人民币 · 三毛三</div>
            </div>
          </div>
          <div class="phase glass p3box" id="p3">
            <img class="rac-img" src="{rac_img}">
            <div class="p3-info">
              <div class="p3-t">商汤小浣熊客户端</div>
              <div class="pill" style="background:#059669;color:#FFF;font-size:30px;">限时免费 · ¥0 没收钱</div>
              <div class="pill st-a" id="st1" style="background:#065F46;border:3px solid #6EE7B7;color:#FFF;font-size:28px;">纯属自用 · 绝无恰饭</div>
              <div class="pill st-b" id="st2" style="background:#B45309;border:3px solid #FDE047;color:#FEF3C7;font-size:28px;">广告位火热招租</div>
            </div>
          </div>
        </div>
        """,
        """
        .price-zone {
          position: absolute; left: 260px; right: 260px; top: 44px; height: 540px;
          display: flex; align-items: center; justify-content: center;
        }
        .phase { position: absolute; width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; gap: 36px; }
        .meme-half {
          flex: 1; height: 470px; border-radius: 28px; padding: 38px 30px;
          display: flex; flex-direction: column; align-items: center; text-align: center; gap: 14px;
        }
        .day { background: rgba(120,53,15,0.82); border-color: #FBBF24; }
        .night { background: rgba(30,27,75,0.88); border-color: #60A5FA; }
        .mt { font-size: 48px; font-weight: 900; color: #FEF08A; }
        .ms { font-size: 28px; font-weight: 700; color: #FDE68A; }
        .ds-mid { position: absolute; height: 350px; top: 148px; filter: drop-shadow(0 16px 28px rgba(0,0,0,0.65)); }
        .bot-pill { position: absolute; bottom: 0px; }
        .p2box { border-radius: 32px; border-color: #38BDF8; padding: 34px 56px; justify-content: space-around; }
        .ds-left { height: 410px; filter: drop-shadow(0 14px 28px rgba(0,0,0,0.6)); }
        .p2-info { display: flex; flex-direction: column; align-items: center; gap: 18px; }
        .tok { font-size: 38px; font-weight: 800; color: #BAE6FD; }
        .usd { font-size: 126px; font-weight: 900; color: #FDE047; line-height: 1.05; text-shadow: 0 0 36px rgba(253,224,71,0.45); }
        .p3box { border-radius: 32px; border-color: #E11D48; padding: 30px 56px; justify-content: space-evenly; }
        .rac-img { width: 440px; height: 440px; border-radius: 28px; object-fit: cover; border: 3px solid rgba(255,255,255,0.2); }
        .p3-info { display: flex; flex-direction: column; align-items: center; gap: 20px; }
        .p3-t { font-size: 44px; font-weight: 900; color: #FFF; }
        .st-a { transform: rotate(-4deg); }
        .st-b { transform: rotate(4deg); }
        """,
        """
        window.renderAt = function(t) {
          const p1 = document.getElementById('p1'), p2 = document.getElementById('p2'), p3 = document.getElementById('p3');
          const bob = Math.sin(t*5)*6;
          if (t < 9.8) {
            p1.style.opacity = 1; p2.style.opacity = 0; p3.style.opacity = 0;
            document.getElementById('ds1').style.transform = `translateY(${bob}px)`;
          } else if (t < 17.0) {
            const dt = t - 9.8;
            p1.style.opacity = 0; p2.style.opacity = clamp(dt/0.25); p3.style.opacity = 0;
            document.getElementById('ds2').style.transform = `translateY(${bob}px) scale(${0.92+0.08*easePop(dt/0.4)})`;
            const wan = Math.round(4000 * easeOut(dt / 1.1));
            document.getElementById('tok').textContent = `原赛狂吞 ${wan.toLocaleString()} 万 Token`;
            document.getElementById('usd').style.transform = `scale(${0.85+0.15*easePop((dt-0.3)/0.45)})`;
          } else {
            const dt = t - 17.0;
            p1.style.opacity = 0; p2.style.opacity = 0; p3.style.opacity = clamp(dt/0.25);
            const s1 = easePop((dt-0.15)/0.35), s2 = easePop((dt-0.45)/0.35);
            document.getElementById('st1').style.opacity = dt>=0.15?1:0;
            document.getElementById('st1').style.transform = `rotate(-4deg) scale(${0.7+0.3*s1})`;
            document.getElementById('st2').style.opacity = dt>=0.45?1:0;
            document.getElementById('st2').style.transform = `rotate(4deg) scale(${0.7+0.3*s2})`;
          }
        };
        """,
    )))

    # 8. card_all10_matrix_v3 (11.0s, right zone x=435..1885; z-index 20 border overlays!)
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
    mat_rows_html = ""
    for ri, row in enumerate(rows_data):
        is_sn = row[-1]
        cls = "mrow mrow-sn" if is_sn else ("mrow mrow-alt" if ri % 2 == 0 else "mrow")
        cells = f'<div class="mc mc-name">{row[0]}</div>'
        for ci in range(1, 9):
            v = row[ci]
            ccls = "mc"
            if v in ("0", "0/8", "0/9"):
                ccls += " mc-zero"
            elif is_sn:
                ccls += " mc-sn"
            elif ci in (4, 5, 6) and v != "0":
                ccls += " mc-hi"
            cells += f'<div class="{ccls}">{v}</div>'
        mat_rows_html += f'<div class="{cls}" id="mr{ri}">{cells}</div>'

    specs.append(("card_all10_matrix_v3", 11.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="glass matrix-card">
          <div class="m-top">
            <div class="m-title">十人全关成绩矩阵</div>
            <div class="pill" style="background:rgba(244,114,182,0.18);border:2px solid #F472B6;color:#FBCFE8;font-size:22px;">仅海外前三啃下后三关</div>
          </div>
          <div class="m-grid-wrap">
            <!-- Continuous unbroken highlight boxes on top layer (z-index: 20)! -->
            <div class="hl-col-pink" id="hlp"></div>
            <div class="hl-col-gold" id="hlg"></div>
            <div class="mrow mhdr">
              <div class="mc mc-name">选手</div><div class="mc">L1</div><div class="mc">L2</div><div class="mc">L3</div>
              <div class="mc">L4</div><div class="mc">L5</div><div class="mc">L6</div>
              <div class="mc">L7 守</div><div class="mc">L7 攻</div>
            </div>
            {mat_rows_html}
          </div>
        </div>
        """,
        """
        .matrix-card {
          position: absolute; left: 432px; right: 34px; top: 54px; height: 830px;
          border-radius: 26px; padding: 26px 32px; display: flex; flex-direction: column; gap: 14px;
        }
        .m-top { display: flex; align-items: center; justify-content: space-between; }
        .m-title { font-size: 34px; font-weight: 900; color: #F8FAFC; }
        .m-grid-wrap { position: relative; flex: 1; display: flex; flex-direction: column; gap: 8px; }
        .mrow {
          position: relative; z-index: 5; height: 58px; border-radius: 12px;
          display: grid; grid-template-columns: 230px repeat(3, 118px) repeat(3, 118px) 160px 160px;
          align-items: center; padding: 0 18px;
        }
        .mhdr { height: 42px; color: #94A3B8; font-size: 22px; font-weight: 800; }
        .mrow-alt { background: rgba(30, 41, 59, 0.72); }
        .mrow-sn {
          background: rgba(127, 29, 58, 0.92); border: 2px solid #FB7185;
          box-shadow: 0 0 24px rgba(251,113,133,0.45);
        }
        .mc { text-align: center; font-size: 24px; font-weight: 800; color: #E2E8F0; }
        .mc-name { text-align: left; }
        .mrow-sn .mc-name { color: #FFE4E6; font-weight: 900; }
        .mc-zero { color: #64748B; }
        .mc-sn { color: #FDE047; font-weight: 900; }
        .mc-hi { color: #6EE7B7; font-weight: 900; }
        .hl-col-pink {
          position: absolute; z-index: 20; left: 598px; width: 360px; top: -4px; bottom: 4px;
          border: 3px solid rgba(244,114,182,0.88); border-radius: 16px; pointer-events: none;
          box-shadow: inset 0 0 18px rgba(244,114,182,0.16);
        }
        .hl-col-gold {
          position: absolute; z-index: 20; left: 1126px; width: 164px; top: -4px; bottom: 4px;
          border: 3px solid rgba(250,204,21,0.9); border-radius: 16px; pointer-events: none;
          box-shadow: inset 0 0 18px rgba(250,204,21,0.16);
        }
        """,
        """
        window.renderAt = function(t) {
          for(let i=0;i<10;i++) {
            const p = easeOut((t - i*0.06)/0.35);
            const el = document.getElementById('mr'+i);
            el.style.opacity = p;
            el.style.transform = `translateX(${(1-p)*40}px)`;
          }
          const hp = easeOut((t - 0.65)/0.45);
          document.getElementById('hlp').style.opacity = hp;
          document.getElementById('hlg').style.opacity = hp;
        };
        """,
    )))

    # 9. card_overtime_leaderboard_v3 (27.0s, used on 51-54; upper safe zone y=34..615!)
    lb_rows = [
        ("#1", "GPT-6.2 Sol", 102.67, "Sol", False),
        ("#2", "Claude Opus 5.5", 79.02, "Opus", False),
        ("#3", "GPT-6 Astra", 73.48, "Astra", False),
        ("#4", "Gemini 4 Argon", 45.31, "Gemini", False),
        ("#5", "Grok 4.7", 35.62, "Grok", False),
        ("#6", "SenseNova 6.9", 32.63, "SenseNova", True),
        ("#7", "Kimi K3.1 Pro", 32.47, "Kimi", False),
        ("#8", "腾讯混元 Hy4", 31.45, "混元", False),
        ("#9", "豆包 Seed", 30.96, "豆包", False),
        ("#10", "DeepSeek V4.1", 27.93, "DeepSeek", False),
    ]
    lb_html = ""
    for i, (rk, nm, sc, key, is_sn) in enumerate(lb_rows):
        cls = "lb-row lb-sn" if is_sn else ("lb-row lb-kimi" if key == "Kimi" else "lb-row")
        tag = '<div class="pill" style="background:#FDE047;color:#111827;font-size:17px;padding:3px 12px;margin-left:10px;">国产第 1</div>' if is_sn else ""
        lb_html += f"""
        <div class="{cls}" id="lbr{i}">
          <div class="lb-rk">{rk}</div>
          <img class="lb-av" src="{avatars[key]}">
          <div class="lb-nm">{nm}{tag}</div>
          <div class="lb-track"><div class="lb-fill" id="lbf{i}" data-w="{sc/105.0*100:.1f}"></div></div>
          <div class="lb-sc">{sc:.2f}</div>
        </div>"""

    specs.append(("card_overtime_leaderboard_v3", 27.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_opus}">
        <div class="vignette"></div>
        <div class="glass lb-card">
          <div class="lb-hdr">
            <div class="lb-title">加时赛参照总榜 · 全十人总分对比（<span style="color:#FDE047">正赛 29.25 → 加时赛 32.63</span>）</div>
            <div class="pill" id="lbpill" style="background:#059669;color:#FFF;font-size:22px;">国产第 1 · 参照总榜第 6</div>
          </div>
          <div class="lb-list">{lb_html}</div>
        </div>
        """,
        """
        .lb-card {
          position: absolute; left: 56px; right: 56px; top: 34px; height: 575px;
          border-radius: 26px; padding: 20px 30px; display: flex; flex-direction: column; gap: 10px;
        }
        .lb-hdr { display: flex; align-items: center; justify-content: space-between; }
        .lb-title { font-size: 28px; font-weight: 900; color: #F8FAFC; }
        .lb-list { display: grid; grid-template-columns: 1fr 1fr; column-gap: 28px; row-gap: 10px; flex: 1; align-content: center; }
        .lb-row {
          height: 82px; border-radius: 16px; padding: 0 18px;
          background: rgba(22,30,49,0.88); border: 2px solid rgba(148,163,184,0.22);
          display: flex; align-items: center; gap: 12px;
        }
        .lb-sn {
          background: linear-gradient(90deg, rgba(136,19,55,0.95), rgba(76,29,149,0.88));
          border: 2px solid #FDE047; box-shadow: 0 0 26px rgba(251,113,133,0.5);
        }
        .lb-rk { width: 48px; font-size: 23px; font-weight: 900; color: #94A3B8; }
        .lb-sn .lb-rk { color: #FDE047; }
        .lb-av { width: 52px; height: 52px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.5); background: #0F172A; }
        .lb-sn .lb-av { border-color: #FDE047; }
        .lb-nm { width: 295px; font-size: 22px; font-weight: 800; color: #F1F5F9; display: flex; align-items: center; white-space: nowrap; }
        .lb-track { flex: 1; height: 14px; border-radius: 999px; background: rgba(255,255,255,0.1); overflow: hidden; }
        .lb-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #0284C7, #38BDF8); width: 0%; }
        .lb-sn .lb-fill { background: linear-gradient(90deg, #FB7185, #FDE047); }
        .lb-sc { width: 88px; text-align: right; font-size: 24px; font-weight: 900; color: #E2E8F0; }
        .lb-sn .lb-sc { color: #FDE047; }
        """,
        """
        window.renderAt = function(t) {
          const gp = easeOut(t / 1.4);
          for(let i=0;i<10;i++) {
            const el = document.getElementById('lbf'+i);
            el.style.width = (parseFloat(el.dataset.w) * gp) + '%';
          }
          // When Kimi speaks (t>=11.2), pulse SenseNova vs Kimi!
          const kimiEl = document.getElementById('lbr6');
          const snEl = document.getElementById('lbr5');
          const pill = document.getElementById('lbpill');
          if (t >= 11.2 && t < 17.8) {
            kimiEl.style.borderColor = '#38BDF8';
            kimiEl.style.boxShadow = '0 0 28px rgba(56,189,248,0.5)';
            pill.style.background = '#C41E44';
            pill.textContent = '32.63 vs 32.47 · +0.16 分险胜 Kimi！';
          } else {
            kimiEl.style.borderColor = 'rgba(148,163,184,0.22)';
            kimiEl.style.boxShadow = 'none';
            pill.style.background = '#059669';
            pill.textContent = '国产第 1 · 参照总榜第 6';
          }
        };
        """,
    )))

    # 10. card_ep11_teaser_v3 (19.0s, dark pedestal, ZERO white slab, ZERO "Nova (Front)"!)
    specs.append(("card_ep11_teaser_v3", 19.0, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_canyon}">
        <div class="vignette"></div>
        <div class="glass voxel-stage" id="vst">
          <div class="pill" style="background:rgba(168,85,247,0.25);border:2px solid #C084FC;color:#F3E8FF;font-size:24px;">SenseNova · 607 积木专属体素小人</div>
          <div class="vox-wrap"><img class="vox-img" id="vimg" src="{voxel_clean}"></div>
          <div class="vox-sub">正视图 · 3/4 视角 · 背视图（下期真身出战 3D 回放）</div>
        </div>
        <div class="glass teaser-card" id="tcard">
          <div class="pill" style="background:#C41E44;border:2px solid #FDE047;color:#FFF;font-size:26px;">下期预告 · 敬请期待</div>
          <div class="ts-kicker">SenseNova 踢馆挑战 02</div>
          <div class="ts-title">《回旋镖大作战》</div>
          <div class="ts-cli" id="cli"><span style="color:#34D399">$</span> clock.json · <span id="typed"></span><span class="cur">▌</span></div>
        </div>
        """,
        """
        .voxel-stage {
          position: absolute; left: 72px; top: 105px; width: 890px; height: 675px;
          border-radius: 30px; border-color: rgba(168,85,247,0.7); padding: 36px 40px;
          background: radial-gradient(circle at 50% 55%, rgba(68,26,92,0.55), rgba(11,15,26,0.92));
          display: flex; flex-direction: column; align-items: center; justify-content: space-between;
        }
        .vox-wrap { flex: 1; display: flex; align-items: center; justify-content: center; width: 100%; }
        .vox-img { width: 100%; max-height: 410px; object-fit: contain; filter: drop-shadow(0 18px 28px rgba(0,0,0,0.75)); }
        .vox-sub { font-size: 24px; color: #CBD5E1; font-weight: 700; }
        .teaser-card {
          position: absolute; left: 1006px; top: 125px; right: 72px; height: 485px;
          border-radius: 30px; border-color: rgba(245,196,81,0.85); padding: 42px 46px;
          display: flex; flex-direction: column; justify-content: center; gap: 22px;
        }
        .ts-kicker { font-size: 40px; font-weight: 900; color: #FDE047; }
        .ts-title { font-size: 66px; font-weight: 900; color: #FFFFFF; line-height: 1.1; }
        .ts-cli {
          margin-top: 8px; padding: 20px 26px; border-radius: 16px;
          background: #050811; border: 2px solid #34D399; color: #6EE7B7;
          font-family: monospace; font-size: 26px; font-weight: 800;
        }
        .cur { color: #FDE047; }
        """,
        """
        const msg = "未满 60 分钟严禁交卷！";
        window.renderAt = function(t) {
          const p = easeOut(t / 0.55);
          document.getElementById('vst').style.transform = `translateX(${(1-p)*-70}px)`;
          document.getElementById('vst').style.opacity = p;
          document.getElementById('vimg').style.transform = `translateY(${Math.sin(t*2.6)*5}px)`;
          document.getElementById('tcard').style.opacity = easeOut((t-0.15)/0.5);
          const n = Math.min(msg.length, Math.max(0, Math.floor((t - 1.0) * 9)));
          document.getElementById('typed').textContent = msg.slice(0, n);
        };
        """,
    )))

    return specs


def main() -> None:
    from playwright.sync_api import sync_playwright

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = build_cards_spec()
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        for name, dur_s, html_str in specs:
            pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            try:
                pg.set_content(html_str, wait_until="load")
                pg.evaluate("() => document.fonts.ready")
                out_mp4 = OUT_DIR / f"{name}.mp4"
                n_frames = int(round(dur_s * FPS))
                cmd = [
                    "ffmpeg", "-y", "-v", "error",
                    "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(out_mp4),
                ]
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                assert proc.stdin is not None
                try:
                    for fi in range(n_frames):
                        t = fi / float(FPS)
                        pg.evaluate(f"window.renderAt({t:.4f})")
                        jpg = pg.screenshot(type="jpeg", quality=93)
                        proc.stdin.write(jpg)
                finally:
                    proc.stdin.close()
                rc = proc.wait()
                if rc != 0:
                    raise RuntimeError(f"ffmpeg failed ({rc}) for {name}")
                print(f"✅ Rendered {out_mp4.name} ({dur_s:.1f}s, {n_frames}f)")
            finally:
                pg.close()
        br.close()


if __name__ == "__main__":
    main()
