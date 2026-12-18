#!/usr/bin/env python3
"""生成 EP09 V4 全部独立 Playwright 1080p 30fps 动效卡片（严格匹配 shot_sheet.json 时长，零长定格/零循环）。

特性：
1. 每张卡片使用独立 page 实例 + IIFE 包装，杜绝跨页 JS 变量污染；
2. 全部胶囊 Flexbox 自动撑开，印章完全避开正文；
3. 零非正式简称与英文占位标，统一使用 SenseNova；
4. 预留双人对话立绘区（y>600）、左排行栏区（x<420）与底部字幕/进度条安全区。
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
  background: rgba(13, 18, 32, 0.88);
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


def _extract_bg_b64(clip_candidates: list[str], ss: float = 2.0) -> str:
    for cname in clip_candidates:
        mp4 = RENDERS_DIR / f"{cname}.mp4"
        if mp4.is_file() and mp4.stat().st_size > 10_000:
            data = subprocess.check_output([
                "ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.2f}", "-i", str(mp4),
                "-frames:v", "1", "-vf", "scale=960:540", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "-",
            ])
            return _b64_bytes(data, "image/jpeg")
    # Dark fallback JPEG
    im = Image.new("RGB", (960, 540), (14, 19, 34))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    return _b64_bytes(buf.getvalue(), "image/jpeg")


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
    from collections import deque

    src = Image.open(ROOT / "art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png").convert("RGBA")
    w, h = src.size
    crop = src.crop((0, int(h * 0.10), w, int(h * 0.44)))
    cw, ch = crop.size
    px = crop.load()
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
    bg_l1 = _extract_bg_b64(["clip01_L1_intro_flyover", "clip01_L1_pass"], 2.5)
    bg_boom = _extract_bg_b64(["clip_cold_l2_boom", "clip00b_L2_fail_collapse_v4"], 1.0)
    bg_canyon = _extract_bg_b64(["clip02_L2_canyon_van_v4", "clip02_L2_canyon_van"], 4.0)
    bg_opus = _extract_bg_b64(["clip09_L7_overtime_hero_v4", "clip09_L7_overtime_vs_opus"], 4.5)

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
        "GLM": _circle_avatar_b64("art/guest_expressions/GLM/常态.png", 84),
        "Qwen": _circle_avatar_b64("art/guest_expressions/Qwen/常态.png", 84),
    }

    specs: list[tuple[str, float, str]] = []

    # 1. card_title_slam_v4 (4.6s for S04 / 00d, no tail freeze!)
    specs.append(("card_title_slam_v4", 4.6, _wrap_html(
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
          text-shadow: 0 8px 34px rgba(0,0,0,0.8), 0 0 42px rgba(196,30,68,0.55); white-space: nowrap;
        }
        .accent { color: #FDE047; text-shadow: 0 0 32px rgba(253,224,71,0.55); }
        .sub-line {
          margin-top: 26px; display: flex; align-items: center; gap: 22px;
          font-size: 40px; font-weight: 800; color: #E2E8F0; letter-spacing: 4px;
        }
        .rule { width: 110px; height: 3px; background: linear-gradient(90deg, transparent, #FDE047, transparent); }
        .diamond {
          position: absolute; width: 140px; height: 140px; border: 6px solid #38BDF8;
          transform: rotate(45deg); box-shadow: 0 0 35px rgba(56,189,248,0.7); pointer-events: none;
        }
        .left-d { left: 10px; top: 170px; }
        .right-d { right: 10px; top: 170px; border-color: #F59E0B; box-shadow: 0 0 35px rgba(245,158,11,0.7); }
        .slash {
          position: absolute; width: 2800px; height: 22px; left: -440px; top: 520px;
          background: linear-gradient(90deg, transparent, #FDE047, #FFFFFF, #C41E44, transparent);
          box-shadow: 0 0 44px #FDE047, 0 0 80px #C41E44; transform-origin: center; pointer-events: none;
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
        for(let i=0;i<22;i++) sh += `<div class="spark" id="sp${i}"></div>`;
        sp.innerHTML = sh;
        window.renderAt = function(t) {
          const p = easeOut(t / 0.38);
          const sc = 1.0 + 0.08 * (t / 4.6);
          document.getElementById('bg').style.transform = `scale(${sc})`;
          document.getElementById('wrap').style.transform = `scale(${0.86 + 0.14 * easePop(t/0.45) + 0.02*(t/4.6)})`;
          document.getElementById('wrap').style.opacity = clamp(t/0.12);
          document.getElementById('dl').style.transform = `translateX(${(1-p)*-180}px) rotate(${45 + t*24}deg)`;
          document.getElementById('dr').style.transform = `translateX(${(1-p)*180}px) rotate(${45 - t*24}deg)`;
          const spg = clamp((t - 0.35) / 0.65);
          const tx = -900 + spg * 1900;
          const sop = spg > 0 && spg < 1 ? Math.sin(spg * Math.PI) : 0;
          document.getElementById('slash').style.transform = `translate(${tx}px, ${-tx*0.42}px) rotate(-24deg)`;
          document.getElementById('slash').style.opacity = sop;
          document.getElementById('slash2').style.transform = `translate(${tx}px, ${-tx*0.42}px) rotate(-24deg)`;
          document.getElementById('slash2').style.opacity = sop;
          for(let i=0;i<22;i++) {
            const el = document.getElementById('sp'+i);
            const dt = (t - 0.45) % 2.4;
            if (t < 0.45) { el.style.opacity = 0; continue; }
            const u = dt / 2.4;
            const bx = 360 + (i * 73) % 1200 + Math.cos(i*2.1) * dt * 160;
            const by = 540 - (i * 47) % 280 + Math.sin(i*1.7) * dt * 130;
            el.style.left = bx + 'px'; el.style.top = by + 'px';
            el.style.opacity = Math.sin(u * Math.PI) * 0.85;
          }
        };
        """,
    )))

    # 2. card_ep09_debut_v4 (9.2s for S06 / 05b)
    specs.append(("card_ep09_debut_v4", 9.2, _wrap_html(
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
          document.getElementById('bg').style.transform = `scale(${1 + 0.06*(t/9.2)})`;
          document.getElementById('char').style.transform = `translateX(${(1-p)*-150}px) translateY(${Math.sin(t*2.6)*4}px)`;
          document.getElementById('char').style.opacity = p;
          document.getElementById('ring').style.transform = `scale(${0.7 + 0.3*p})`;
          document.getElementById('card').style.transform = `translateX(${(1-p2)*130}px)`;
          document.getElementById('card').style.opacity = p2;
        };
        """,
    )))

    # 3. card_closed_table_v4 (16.8s: 0..7.8s for 06b, 7.8..12.0s Doubao push for 07, 12.0..16.8s Gold seal for 08)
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
    specs.append(("card_closed_table_v4", 16.8, _wrap_html(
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
        .top-stage { position: absolute; left: 56px; right: 56px; top: 44px; height: 525px; display: flex; gap: 28px; }
        .left-panel { width: 720px; border-radius: 26px; padding: 30px 32px; display: flex; flex-direction: column; gap: 16px; }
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
          document.getElementById('lp').style.opacity = t < 3.4 ? easeOut(t / 0.5) : Math.max(0.32, 1 - (t - 3.4)*0.15);
          for(let i=0;i<4;i++) {
            const pk = easePop((t - 0.5 - i*0.35) / 0.4);
            document.getElementById('op'+i).style.transform = `scale(${0.85 + 0.15*pk})`;
            document.getElementById('op'+i).style.opacity = clamp((t - 0.25 - i*0.25)/0.35);
          }
          document.getElementById('rp').style.opacity = easeOut((t - 2.0) / 0.5);
          document.getElementById('s1').style.transform = `scale(${0.94 + 0.06*easePop((t-2.4)/0.5)})`;
          const s2 = document.getElementById('s2');
          const p2 = easePop((t - 7.8) / 0.45);
          s2.style.opacity = t >= 7.6 ? 1 : 0.35;
          s2.style.borderColor = t >= 7.8 ? '#FB923C' : 'rgba(255,255,255,0.18)';
          s2.style.boxShadow = t >= 7.8 ? '0 0 36px rgba(234,88,12,0.5)' : 'none';
          s2.style.transform = t >= 7.8 ? `scale(${0.94 + 0.08*p2})` : 'scale(0.94)';
          if (t >= 12.0) {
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

    # 4. card_rules_budget_v4 (12.5s for S09 / 09)
    specs.append(("card_rules_budget_v4", 12.5, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_canyon}">
        <div class="vignette"></div>
        <div class="rules-phase">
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
        """,
        """
        .rules-phase { position: absolute; left: 60px; right: 60px; top: 70px; height: 740px; display: flex; gap: 32px; }
        .chart-card { flex: 1.25; border-radius: 28px; padding: 34px 36px; display: flex; flex-direction: column; gap: 18px; }
        .chart-hdr { display: flex; align-items: center; gap: 18px; }
        .sub-rule { font-size: 24px; color: #CBD5E1; font-weight: 700; }
        .side-rules { flex: 0.85; display: flex; flex-direction: column; gap: 22px; }
        .rcard { flex: 1; border-radius: 24px; padding: 24px 28px; display: flex; flex-direction: column; justify-content: center; gap: 10px; }
        .rbig { font-size: 34px; font-weight: 900; color: #FFFFFF; }
        .rdesc { font-size: 22px; color: #94A3B8; font-weight: 600; }
        """,
        """
        const ptsData = [
          [110, 65, "L1", "285%"], [265, 118, "L2", "245%"], [420, 146, "L3", "226%"],
          [575, 178, "L4", "203%"], [730, 286, "L5", "122%"], [875, 290, "L6", "120%"]
        ];
        window.renderAt = function(t) {
          const prog = clamp((t - 0.25) / 4.2);
          const count = Math.max(1, Math.min(6, Math.ceil(prog * 6)));
          const shown = ptsData.slice(0, count);
          document.getElementById('line').setAttribute('points', shown.map(p => p[0]+','+p[1]).join(' '));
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
            const pk = easeOut((t - (k-1)*1.8)/0.5);
            document.getElementById('r'+k).style.opacity = pk;
            document.getElementById('r'+k).style.transform = `translateX(${(1-pk)*60}px)`;
          }
        };
        """,
    )))

    # 5. card_rules_date_v4 (8.5s for S10 / 10, stamp sits cleanly below .term-cli with ZERO overlap!)
    specs.append(("card_rules_date_v4", 8.5, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_canyon}">
        <div class="vignette"></div>
        <div class="term-phase">
          <div class="glass term-box">
            <div class="term-top">
              <span class="dot red"></span><span class="dot yel"></span><span class="dot grn"></span>
              <span style="margin-left:14px;color:#94A3B8;font-size:22px;font-weight:700;">比赛规则 · 时间声明（加粗原文）</span>
            </div>
            <div class="term-rule">1. 比赛全程 <span class="hi-r">不报任何倒计时</span></div>
            <div class="term-rule">2. 规则开头加粗：<span class="hi-y">请用 <span class="cmd">date</span> 自己看表</span></div>
            <div class="term-cli">
              <span style="color:#34D399">$</span> date <span style="color:#64748B"># ← 本场实测调用次数：</span> <span style="color:#F87171;font-weight:900;">0 次</span>
            </div>
            <div class="stamp-row">
              <div class="stamp-red" id="stamp0">本场实测：date 查表 = 0 次！</div>
            </div>
          </div>
        </div>
        """,
        """
        .term-phase { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding-bottom: 120px; }
        .term-box {
          width: 1380px; border-radius: 30px; padding: 40px 54px;
          border-color: rgba(245,158,11,0.75); display: flex; flex-direction: column; gap: 24px;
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
          padding: 22px 30px; font-size: 34px; font-family: monospace; font-weight: 700;
        }
        .stamp-row { display: flex; justify-content: flex-end; min-height: 78px; align-items: center; padding-right: 14px; }
        .stamp-red {
          border: 5px solid #EF4444; border-radius: 18px; padding: 10px 30px;
          color: #FCA5A5; background: rgba(127,29,29,0.92);
          font-size: 34px; font-weight: 900; box-shadow: 0 12px 34px rgba(0,0,0,0.6);
        }
        """,
        """
        window.renderAt = function(t) {
          const sp = easePop((t - 3.6) / 0.35);
          const st = document.getElementById('stamp0');
          st.style.opacity = t >= 3.6 ? 1 : 0;
          st.style.transform = `rotate(-3deg) scale(${0.65 + 0.35*sp})`;
        };
        """,
    )))

    # 6-9: 4 Dedicated Clock Cards (NO shared video seeks!)
    def _clock_spec(name: str, dur: float, js_logic: str, with_bar90: bool = False) -> tuple[str, float, str]:
        bar_html = """
            <div class="timeline-90" id="t90">
              <div class="bar-90">
                <div class="seg-used">实跑 39 分 42 秒</div>
                <div class="seg-waste" id="waste">白扔 50 分 18 秒</div>
              </div>
            </div>""" if with_bar90 else ""
        return (name, dur, _wrap_html(
            f"""
            <img class="bg-photo" src="{bg_l1}">
            <div class="vignette"></div>
            <div class="clock-wrap">
              <div class="glass clock-box" id="box">
                <div class="pill" id="cpill" style="font-size:28px;"></div>
                <div class="big-num" id="cbig"></div>
                <div class="mid-txt" id="cmid"></div>
                <div class="sub-txt" id="csub"></div>
                {bar_html}
              </div>
            </div>
            """,
            """
            .clock-wrap { position: absolute; left: 260px; right: 260px; top: 110px; bottom: 260px; display: flex; align-items: center; justify-content: center; }
            .clock-box {
              width: 1220px; height: 590px; border-radius: 34px; padding: 40px 54px;
              display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px; text-align: center;
            }
            .big-num { font-size: 118px; font-weight: 900; line-height: 1.08; letter-spacing: 3px; }
            .mid-txt { font-size: 44px; font-weight: 900; }
            .sub-txt { font-size: 28px; color: #CBD5E1; font-weight: 700; }
            .timeline-90 { width: 100%; margin-top: 8px; }
            .bar-90 { width: 100%; height: 64px; border-radius: 16px; overflow: hidden; display: flex; border: 2px solid rgba(255,255,255,0.22); font-size: 24px; font-weight: 900; }
            .seg-used { width: 44.1%; background: linear-gradient(90deg, #E11D48, #FB7185); color: #FFF; display: flex; align-items: center; justify-content: center; }
            .seg-waste { width: 55.9%; background: rgba(51,65,85,0.85); color: #FDE047; display: flex; align-items: center; justify-content: center; }
            """,
            js_logic,
        ))

    specs.append(_clock_spec("card_clock_p1_v4", 14.3, """
    window.renderAt = function(t) {
      const box = document.getElementById('box'), pill = document.getElementById('cpill'), big = document.getElementById('cbig'), mid = document.getElementById('cmid'), sub = document.getElementById('csub');
      const pulse = 0.5 + 0.5*Math.sin(t*10);
      if (t < 7.69) {
        box.style.background = 'rgba(38,12,22,0.92)'; box.style.borderColor = `rgba(248,113,113,${0.65+0.35*pulse})`;
        pill.style.background = '#DC2626'; pill.style.color = '#FFF'; pill.textContent = '脑内倒计时警报 · 第 1 次心算幻觉';
        big.style.color = '#FECACA'; big.textContent = '03:00';
        mid.style.color = '#FCA5A5'; mid.textContent = '未敲 date · 靠跑脚本次数盲猜';
        sub.textContent = '算着算着竟以为只剩最后三分钟……';
      } else {
        const dt = t - 7.69, p = easePop(dt/0.35);
        box.style.background = 'rgba(46,18,10,0.94)'; box.style.borderColor = '#F59E0B'; box.style.transform = `scale(${0.97 + 0.03*p})`;
        pill.style.background = '#D97706'; pill.style.color = '#FFF'; pill.textContent = '★ 思考链原话 · 紧急自救';
        big.style.color = '#FDE047'; big.textContent = '全砍交卷！';
        mid.style.color = '#FEF08A'; mid.textContent = '“后面全砍，赶紧糊辆合法捣蛋车保命！”';
        sub.textContent = '第 19 分钟开启 4 分钟极速造车';
      }
    };
    """))

    specs.append(_clock_spec("card_clock_truth1_v4", 11.7, """
    window.renderAt = function(t) {
      const box = document.getElementById('box'), pill = document.getElementById('cpill'), big = document.getElementById('cbig'), mid = document.getElementById('cmid'), sub = document.getElementById('csub');
      if (t < 6.74) {
        const p = easePop(t/0.4);
        box.style.background = 'rgba(10,32,26,0.92)'; box.style.borderColor = '#34D399';
        pill.style.background = '#059669'; pill.style.color = '#FFF'; pill.textContent = '打包时间戳真相';
        big.style.color = '#A7F3D0'; big.style.transform = `scale(${0.86+0.14*p})`; big.textContent = '实走 19 分钟';
        mid.style.color = '#FDE047'; mid.textContent = '离交卷还剩整整 70 分钟！';
        sub.textContent = '白慌一场 · 第 1 次自己吓交卷';
      } else {
        const dt = t - 6.74, p = easePop(dt/0.35);
        box.style.background = 'rgba(24,20,44,0.92)'; box.style.borderColor = '#FB7185';
        pill.style.background = '#C41E44'; pill.style.color = '#FFF'; pill.textContent = 'SenseNova 现场圆场';
        big.style.color = '#FDA4AF'; big.style.transform = `scale(${0.92+0.08*p})`; big.textContent = '+70 分钟！';
        mid.style.color = '#FFE4E6'; mid.textContent = '“刚才算热身演习，不算数！”';
        sub.textContent = '重新解包继续攻坚 L2–L7';
      }
    };
    """))

    specs.append(_clock_spec("card_clock_p2_v4", 8.8, """
    window.renderAt = function(t) {
      const box = document.getElementById('box'), pill = document.getElementById('cpill'), big = document.getElementById('cbig'), mid = document.getElementById('cmid'), sub = document.getElementById('csub');
      const flip = t >= 4.2;
      const p = easePop((flip ? t-4.2 : t)/0.38);
      box.style.background = !flip ? 'rgba(42,16,28,0.92)' : 'rgba(12,34,28,0.92)';
      box.style.borderColor = !flip ? '#F87171' : '#34D399';
      pill.style.background = !flip ? '#EA580C' : '#059669'; pill.style.color = '#FFF';
      pill.textContent = '第 31 分钟 · 心算幻觉梅开二度';
      big.style.color = !flip ? '#FDBA74' : '#6EE7B7'; big.style.transform = `scale(${0.88+0.12*p})`;
      big.textContent = !flip ? '脑内 04:00' : '实走 31 分钟';
      mid.style.color = '#FDE047';
      mid.textContent = !flip ? '又连夜打包准备交卷！' : '抬头一看：还剩整整 59 分钟！';
      sub.textContent = '第 2 次自己吓交卷（依然没敲 date）';
    };
    """))

    specs.append(_clock_spec("card_clock_p3_final_v4", 11.8, """
    window.renderAt = function(t) {
      const box = document.getElementById('box'), pill = document.getElementById('cpill'), big = document.getElementById('cbig'), mid = document.getElementById('cmid');
      const p = easePop(t/0.45);
      box.style.background = 'rgba(26,14,34,0.94)'; box.style.borderColor = '#FB7185';
      pill.style.background = '#C41E44'; pill.style.color = '#FFF'; pill.textContent = '第三次脑补交卷 · 正赛定格';
      big.style.color = '#FFE4E6'; big.style.transform = `scale(${0.88+0.12*p})`; big.textContent = '39 分 42 秒';
      mid.style.color = '#FDE047'; mid.textContent = '生生扔掉五十分钟 · 吓交卷六次满贯！';
      const w = easeOut((t - 1.2) / 0.8);
      document.getElementById('waste').style.opacity = 0.4 + 0.6*w;
    };
    """, with_bar90=True))

    # 10 & 11: Split L4 Notes & L6 CoT into 2 crisp standalone cards
    specs.append(("card_l4_notes_v4", 8.6, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_boom}">
        <div class="vignette"></div>
        <div class="cot-wrap">
          <div class="glass cot-box">
            <div class="pill" style="background:#F59E0B;color:#111827;font-size:28px;">交卷笔记 · 中文原话</div>
            <div class="cot-ctx">第 4 关连改三版全部 3 秒翻水后：</div>
            <div class="cot-qt">“怀疑你们液压杆的实际行为，</div>
            <div class="cot-hl-row"><div class="hl-bar" id="hlb"></div><span class="cot-hl-txt" id="hlt">与文档描述不一致。”</span></div>
          </div>
        </div>
        """,
        """
        .cot-wrap { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding-bottom: 130px; }
        .cot-box { width: 1460px; border-radius: 30px; padding: 48px 56px; border-color: rgba(245,158,11,0.85); display: flex; flex-direction: column; gap: 24px; }
        .cot-ctx { font-size: 32px; color: #94A3B8; font-weight: 700; }
        .cot-qt { font-size: 52px; font-weight: 900; color: #F8FAFC; }
        .cot-hl-row { position: relative; display: inline-flex; width: max-content; padding: 6px 18px; border-radius: 14px; overflow: hidden; }
        .hl-bar { position: absolute; left: 0; top: 0; bottom: 0; width: 0%; background: #FACC15; border-radius: 14px; }
        .cot-hl-txt { position: relative; font-size: 52px; font-weight: 900; z-index: 2; }
        """,
        """
        window.renderAt = function(t) {
          const hl = easeOut((t - 1.2) / 1.2);
          document.getElementById('hlb').style.width = (hl * 100) + '%';
          document.getElementById('hlt').style.color = hl > 0.25 ? '#111827' : '#FDE047';
        };
        """,
    )))

    specs.append(("card_l6_cot_v4", 12.4, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_boom}">
        <div class="vignette"></div>
        <div class="cot-wrap">
          <div class="glass cot-box">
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
        .cot-wrap { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding-bottom: 130px; }
        .cot-box { width: 1460px; border-radius: 30px; padding: 48px 56px; border-color: rgba(56,189,248,0.85); display: flex; flex-direction: column; gap: 24px; }
        .idea { position: relative; padding: 26px 32px; border-radius: 22px; background: rgba(24,33,54,0.92); display: flex; flex-direction: column; gap: 10px; }
        .g-idea { border: 2px solid rgba(52,211,153,0.7); }
        .r-idea { border: 2px solid rgba(248,113,113,0.7); }
        .idea-t { font-size: 36px; font-weight: 900; }
        .idea-s { font-size: 27px; color: #CBD5E1; font-weight: 700; }
        .stamp-no { position: absolute; right: 28px; top: 26px; background: rgba(185,28,28,0.92); border: 3px solid #FCA5A5; color: #FFF; font-size: 22px; }
        """,
        """
        window.renderAt = function(t) {
          const p1 = easeOut((t - 2.2) / 0.5), p2 = easeOut((t - 6.2) / 0.5);
          document.getElementById('id1').style.opacity = clamp(0.35 + 0.65*p1);
          document.getElementById('id1').style.transform = `translateX(${(1-p1)*-45}px)`;
          document.getElementById('id2').style.opacity = clamp((t - 5.6)/0.45);
          document.getElementById('id2').style.transform = `translateX(${(1-p2)*45}px)`;
          const sp = easePop((t - 8.2) / 0.35);
          document.getElementById('sno').style.opacity = t >= 8.2 ? 1 : 0;
          document.getElementById('sno').style.transform = `rotate(-4deg) scale(${0.7 + 0.3*sp})`;
        };
        """,
    )))

    # 12-14: Split 23.1s Price Meme into 3 distinct standalone cards (upper safe zone y=44..585 above dual sprites!)
    specs.append(("card_price_peak_valley_v4", 10.5, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="price-zone">
          <div class="meme-half day glass"><div class="mt">白天 · 梁文峰</div><div class="ms">算力拥堵 · 费率高</div></div>
          <div class="meme-half night glass"><div class="mt" style="color:#BFDBFE">晚上 · 梁文谷</div><div class="ms" style="color:#93C5FD">夜深错峰 · 打折香</div></div>
          <img class="ds-mid" id="ds1" src="{ds_chibi}">
          <div class="pill bot-pill" style="background:rgba(15,23,42,0.95);border:2px solid #60A5FA;color:#E0F2FE;font-size:22px;">原赛第 26 分钟看错表 · 54 分钟早退</div>
        </div>
        """,
        """
        .price-zone { position: absolute; left: 260px; right: 260px; top: 44px; height: 540px; display: flex; align-items: center; justify-content: center; gap: 36px; }
        .meme-half { flex: 1; height: 470px; border-radius: 28px; padding: 38px 30px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 14px; }
        .day { background: rgba(120,53,15,0.82); border-color: #FBBF24; }
        .night { background: rgba(30,27,75,0.88); border-color: #60A5FA; }
        .mt { font-size: 48px; font-weight: 900; color: #FEF08A; }
        .ms { font-size: 28px; font-weight: 700; color: #FDE68A; }
        .ds-mid { position: absolute; height: 350px; top: 148px; filter: drop-shadow(0 16px 28px rgba(0,0,0,0.65)); }
        .bot-pill { position: absolute; bottom: 0px; }
        """,
        """
        window.renderAt = function(t) {
          document.getElementById('ds1').style.transform = `translateY(${Math.sin(t*5)*6}px)`;
        };
        """,
    )))

    specs.append(("card_price_ds_33c_v4", 7.9, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="price-zone">
          <div class="glass p2box">
            <img class="ds-left" id="ds2" src="{ds_chibi}">
            <div class="p2-info">
              <div class="tok" id="tok">原赛狂吞 4,000 万 Token</div>
              <div class="usd" id="usd">$0.33</div>
              <div class="pill" style="background:#2563EB;color:#FFF;font-size:30px;">折合人民币 · 三毛三</div>
            </div>
          </div>
        </div>
        """,
        """
        .price-zone { position: absolute; left: 260px; right: 260px; top: 44px; height: 540px; display: flex; align-items: center; justify-content: center; }
        .p2box { width: 100%; height: 100%; border-radius: 32px; border-color: #38BDF8; padding: 34px 56px; display: flex; align-items: center; justify-content: space-around; }
        .ds-left { height: 410px; filter: drop-shadow(0 14px 28px rgba(0,0,0,0.6)); }
        .p2-info { display: flex; flex-direction: column; align-items: center; gap: 18px; }
        .tok { font-size: 38px; font-weight: 800; color: #BAE6FD; }
        .usd { font-size: 126px; font-weight: 900; color: #FDE047; line-height: 1.05; text-shadow: 0 0 36px rgba(253,224,71,0.45); }
        """,
        """
        window.renderAt = function(t) {
          document.getElementById('ds2').style.transform = `translateY(${Math.sin(t*5)*6}px) scale(${0.92+0.08*easePop(t/0.4)})`;
          const wan = Math.round(4000 * easeOut(t / 1.4));
          document.getElementById('tok').textContent = `原赛狂吞 ${wan.toLocaleString()} 万 Token`;
          document.getElementById('usd').style.transform = `scale(${0.84+0.16*easePop((t-0.35)/0.5)})`;
        };
        """,
    )))

    specs.append(("card_price_raccoon_free_v4", 6.4, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="price-zone">
          <div class="glass p3box">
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
        .price-zone { position: absolute; left: 260px; right: 260px; top: 44px; height: 540px; display: flex; align-items: center; justify-content: center; }
        .p3box { width: 100%; height: 100%; border-radius: 32px; border-color: #E11D48; padding: 30px 56px; display: flex; align-items: center; justify-content: space-evenly; }
        .rac-img { width: 440px; height: 440px; border-radius: 28px; object-fit: cover; border: 3px solid rgba(255,255,255,0.2); }
        .p3-info { display: flex; flex-direction: column; align-items: center; gap: 20px; }
        .p3-t { font-size: 44px; font-weight: 900; color: #FFF; }
        """,
        """
        window.renderAt = function(t) {
          const s1 = easePop((t-0.3)/0.35), s2 = easePop((t-0.75)/0.35);
          document.getElementById('st1').style.opacity = t>=0.3?1:0;
          document.getElementById('st1').style.transform = `rotate(-4deg) scale(${0.7+0.3*s1})`;
          document.getElementById('st2').style.opacity = t>=0.75?1:0;
          document.getElementById('st2').style.transform = `rotate(4deg) scale(${0.7+0.3*s2})`;
        };
        """,
    )))

    # 15. card_overtime_leaderboard_v4 (11.8s for S46 / 51)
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
        cls = "lb-row lb-sn" if is_sn else "lb-row"
        tag = '<div class="pill" style="background:#FDE047;color:#111827;font-size:17px;padding:3px 12px;margin-left:10px;">国产第 1</div>' if is_sn else ""
        lb_html += f"""
        <div class="{cls}" id="lbr{i}">
          <div class="lb-rk">{rk}</div>
          <img class="lb-av" src="{avatars[key]}">
          <div class="lb-nm">{nm}{tag}</div>
          <div class="lb-track"><div class="lb-fill" id="lbf{i}" data-w="{sc/105.0*100:.1f}"></div></div>
          <div class="lb-sc">{sc:.2f}</div>
        </div>"""

    specs.append(("card_overtime_leaderboard_v4", 11.8, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_opus}">
        <div class="vignette"></div>
        <div class="glass lb-card">
          <div class="lb-hdr">
            <div class="lb-title">加时赛参照总榜 · 全十人总分对比（<span style="color:#FDE047">正赛 29.25 → 加时赛 32.63</span>）</div>
            <div class="pill" style="background:#059669;color:#FFF;font-size:22px;">国产第 1 · 参照总榜第 6</div>
          </div>
          <div class="lb-list">{lb_html}</div>
        </div>
        """,
        """
        .lb-card { position: absolute; left: 56px; right: 56px; top: 64px; height: 760px; border-radius: 26px; padding: 26px 34px; display: flex; flex-direction: column; gap: 14px; }
        .lb-hdr { display: flex; align-items: center; justify-content: space-between; }
        .lb-title { font-size: 30px; font-weight: 900; color: #F8FAFC; }
        .lb-list { display: grid; grid-template-columns: 1fr 1fr; column-gap: 28px; row-gap: 14px; flex: 1; align-content: center; }
        .lb-row { height: 108px; border-radius: 18px; padding: 0 20px; background: rgba(22,30,49,0.88); border: 2px solid rgba(148,163,184,0.22); display: flex; align-items: center; gap: 14px; }
        .lb-sn { background: linear-gradient(90deg, rgba(136,19,55,0.95), rgba(76,29,149,0.88)); border: 2px solid #FDE047; box-shadow: 0 0 26px rgba(251,113,133,0.5); }
        .lb-rk { width: 52px; font-size: 26px; font-weight: 900; color: #94A3B8; }
        .lb-sn .lb-rk { color: #FDE047; }
        .lb-av { width: 60px; height: 60px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.5); background: #0F172A; }
        .lb-sn .lb-av { border-color: #FDE047; }
        .lb-nm { width: 310px; font-size: 24px; font-weight: 800; color: #F1F5F9; display: flex; align-items: center; white-space: nowrap; }
        .lb-track { flex: 1; height: 16px; border-radius: 999px; background: rgba(255,255,255,0.1); overflow: hidden; }
        .lb-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #0284C7, #38BDF8); width: 0%; }
        .lb-sn .lb-fill { background: linear-gradient(90deg, #FB7185, #FDE047); }
        .lb-sc { width: 92px; text-align: right; font-size: 26px; font-weight: 900; color: #E2E8F0; }
        .lb-sn .lb-sc { color: #FDE047; }
        """,
        """
        window.renderAt = function(t) {
          const gp = easeOut(t / 1.5);
          for(let i=0;i<10;i++) {
            document.getElementById('lbf'+i).style.width = (parseFloat(document.getElementById('lbf'+i).dataset.w) * gp) + '%';
          }
        };
        """,
    )))

    # 16. card_overtime_016_zoom_v4 (5.3s for S48 / 53, safe upper zone y=44..575 above dual banter!)
    specs.append(("card_overtime_016_zoom_v4", 5.3, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_opus}">
        <div class="vignette"></div>
        <div class="zoom-box glass" id="zb">
          <div class="pill" style="background:#C41E44;border:2px solid #FDE047;color:#FFF;font-size:26px;">局部聚焦 · 国产榜首之争</div>
          <div class="duel-cards">
            <div class="dc dc-sn">
              <img class="dav" style="border-color:#FDE047" src="{avatars['SenseNova']}">
              <div class="dn" style="color:#FDE047">#6 SenseNova 6.9</div>
              <div class="ds" style="color:#FFFFFF">32.63 分</div>
              <div class="pill" style="background:#059669;color:#FFF;font-size:20px;">缺考 3 关 · 减重反超</div>
            </div>
            <div class="mid-diff" id="diff">
              <div class="pill" style="background:#FDE047;color:#111827;font-size:32px;font-weight:900;">+0.16 分险胜！</div>
            </div>
            <div class="dc dc-km">
              <img class="dav" style="border-color:#38BDF8" src="{avatars['Kimi']}">
              <div class="dn" style="color:#BAE6FD">#7 Kimi K3.1 Pro</div>
              <div class="ds" style="color:#E2E8F0">32.47 分</div>
              <div class="pill" style="background:rgba(56,189,248,0.22);border:2px solid #38BDF8;color:#7DD3FC;font-size:20px;">熬满 90 分钟 · 搭 L4 断口桥</div>
            </div>
          </div>
        </div>
        """,
        """
        .zoom-box {
          position: absolute; left: 160px; right: 160px; top: 44px; height: 530px;
          border-radius: 30px; border-color: rgba(253,224,71,0.75); padding: 28px 42px;
          display: flex; flex-direction: column; align-items: center; justify-content: space-between;
        }
        .duel-cards { display: flex; align-items: center; justify-content: space-between; width: 100%; gap: 24px; flex: 1; }
        .dc {
          flex: 1; height: 390px; border-radius: 24px; padding: 24px 20px;
          display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px;
        }
        .dc-sn { background: linear-gradient(135deg, rgba(136,19,55,0.92), rgba(76,29,149,0.85)); border: 3px solid #FDE047; }
        .dc-km { background: rgba(22,30,49,0.92); border: 2px solid #38BDF8; }
        .dav { width: 112px; height: 112px; border-radius: 50%; border: 4px solid #FFF; background: #0F172A; }
        .dn { font-size: 32px; font-weight: 900; }
        .ds { font-size: 56px; font-weight: 900; line-height: 1.05; }
        .mid-diff { display: flex; align-items: center; justify-content: center; }
        """,
        """
        window.renderAt = function(t) {
          const p = easeOut(t / 0.45);
          document.getElementById('zb').style.transform = `scale(${0.92 + 0.08*p})`;
          const dp = easePop((t - 0.35) / 0.4);
          document.getElementById('diff').style.transform = `scale(${0.75 + 0.25*dp})`;
        };
        """,
    )))

    # 17. card_6panic_montage_v4 (5.3s for S50 / 55a)
    clocks = [
        ("正赛 #1", "19 分钟", "脑内 03:00"),
        ("正赛 #2", "31 分钟", "脑内 04:00"),
        ("正赛 #3", "39 分 42 秒", "提前交卷"),
        ("加时 #4", "仿真中途", "疑表倒流"),
        ("加时 #5", "仿真中途", "再吓一遍"),
        ("加时 #6", "16 分 42 秒", "六次满贯"),
    ]
    c_html = "".join(
        f"""<div class="pclock" id="pc{i}">
          <div class="pill" style="background:#DC2626;color:#FFF;font-size:18px;">{t}</div>
          <div class="pc-big">{big}</div>
          <div class="pc-sub">{sub}</div>
        </div>"""
        for i, (t, big, sub) in enumerate(clocks)
    )
    specs.append(("card_6panic_montage_v4", 5.3, _wrap_html(
        f"""
        <img class="bg-photo" src="{bg_l1}">
        <div class="vignette"></div>
        <div class="montage-wrap">
          <div class="pill" id="mhdr" style="background:#C41E44;border:2px solid #FDE047;color:#FFF;font-size:30px;">电子表心理阴影 · 全场吓交卷 6 次全纪录</div>
          <div class="cgrid">{c_html}</div>
        </div>
        """,
        """
        .montage-wrap {
          position: absolute; left: 120px; right: 120px; top: 80px; bottom: 200px;
          display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 32px;
        }
        .cgrid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 26px; width: 100%; }
        .pclock {
          border-radius: 24px; padding: 28px 24px;
          background: rgba(38,12,22,0.92); border: 3px solid rgba(248,113,113,0.85);
          box-shadow: 0 18px 40px rgba(0,0,0,0.5);
          display: flex; flex-direction: column; align-items: center; gap: 12px; text-align: center;
        }
        .pc-big { font-size: 46px; font-weight: 900; color: #FECACA; }
        .pc-sub { font-size: 24px; font-weight: 700; color: #FDE047; }
        """,
        """
        window.renderAt = function(t) {
          for(let i=0;i<6;i++) {
            const dt = t - i * 0.48;
            const p = easePop(dt / 0.32);
            const el = document.getElementById('pc'+i);
            el.style.opacity = dt >= 0 ? 1 : 0;
            el.style.transform = `scale(${0.65 + 0.35*p}) rotate(${(i%2===0?-1.5:1.5)}deg)`;
          }
        };
        """,
    )))

    # 18. card_ep11_teaser_v4 (15.2s for S51 / 55b+56: 0..7.8s voxel focus -> 7.8..15.2s push onto right clock.json card!)
    specs.append(("card_ep11_teaser_v4", 15.2, _wrap_html(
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
          <div class="ts-cli"><span style="color:#34D399">$</span> clock.json · <span id="typed"></span><span class="cur">▌</span></div>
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
          const in56 = easeOut((t - 7.8) / 0.6);
          document.getElementById('vst').style.transform = `translateX(${(1-p)*-70}px) scale(${1.0 - 0.04*in56})`;
          document.getElementById('vst').style.opacity = t < 7.8 ? p : (1.0 - 0.35*in56);
          document.getElementById('vimg').style.transform = `translateY(${Math.sin(t*2.6)*5}px)`;
          const tc = document.getElementById('tcard');
          tc.style.opacity = easeOut((t-0.15)/0.5);
          tc.style.transform = `scale(${1.0 + 0.045*in56})`;
          tc.style.boxShadow = in56 > 0.1 ? '0 0 42px rgba(253,224,71,0.5)' : '0 24px 60px rgba(0,0,0,0.45)';
          const n = Math.min(msg.length, Math.max(0, Math.floor((t - 1.2) * 8)));
          document.getElementById('typed').textContent = msg.slice(0, n);
        };
        """,
    )))

    return specs


def build_s07_splice() -> None:
    """将 clip_sense_intro_broll.mp4 (4.2s + 右上角商汤徽章) 与 card_closed_table_v4.mp4 (前 7.8s) 拼成 12.0s card_06_intro_to_closed_v4.mp4。"""
    broll = RENDERS_DIR / "clip_sense_intro_broll.mp4"
    closed = OUT_DIR / "card_closed_table_v4.mp4"
    if not broll.is_file() or not closed.is_file():
        print("⚠️ 跳过 card_06_intro_to_closed_v4 拼接（等待 clip_sense_intro_broll.mp4 就绪）")
        return
    from PIL import ImageDraw, ImageFont
    sys.path.insert(0, str(ROOT / "scripts" / "media"))
    from render_data_cards import find_font

    pill_png = OUT_DIR / "_tmp_broll_pill.png"
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fp, fidx = find_font(True)
    font = ImageFont.truetype(fp, 24, index=fidx) if fp else ImageFont.load_default()
    txt = "商汤科技 · 老牌视觉 AI 大厂"
    tw = int(d.textlength(txt, font=font))
    pw, ph = tw + 44, 48
    px, py = W - pw - 36, 30
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=24, fill=(13, 18, 32, 230), outline=(251, 113, 133, 240), width=2)
    d.text((px + pw // 2, py + ph // 2), txt, fill=(255, 228, 230, 255), font=font, anchor="mm")
    im.save(pill_png)

    out_mp4 = OUT_DIR / "card_06_intro_to_closed_v4.mp4"
    fc = (
        "[0:v]scale=1920:1080,fps=30,trim=duration=4.35,setpts=PTS-STARTPTS[b0];"
        "[b0][2:v]overlay=0:0:shortest=1[vb];"
        "[1:v]scale=1920:1080,fps=30,trim=duration=7.80,setpts=PTS-STARTPTS[vc];"
        "[vb][vc]xfade=transition=fadewhite:duration=0.15:offset=4.20,format=yuv420p[vout]"
    )
    try:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(broll), "-i", str(closed), "-loop", "1", "-i", str(pill_png),
            "-filter_complex", fc, "-map", "[vout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-movflags", "+faststart", str(out_mp4),
        ], check=True)
    finally:
        pill_png.unlink(missing_ok=True)
    print(f"✅ Rendered {out_mp4.name} (12.0s splice)")


def main() -> None:
    import argparse
    from playwright.sync_api import sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-test", action="store_true")
    ap.add_argument("--only", nargs="*", help="仅渲染指定卡片名")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = build_cards_spec()
    if args.only:
        specs = [s for s in specs if s[0] in set(args.only)]

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        for name, dur_s, html_str in specs:
            pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            errs: list[str] = []
            pg.on("pageerror", lambda err, e=errs: e.append(str(err)))
            try:
                pg.set_content(html_str, wait_until="load")
                pg.evaluate("() => document.fonts.ready")
                if args.dry_test:
                    for t in (0.0, dur_s * 0.3, dur_s * 0.7, max(0.0, dur_s - 0.1)):
                        pg.evaluate(f"window.renderAt({t:.4f})")
                    assert not errs, f"{name} pageerror: {errs}"
                    print(f"OK: {name} ({dur_s:.1f}s)")
                    continue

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
                if rc != 0 or errs:
                    raise RuntimeError(f"Failed {name} rc={rc} errs={errs}")
                print(f"✅ Rendered {out_mp4.name} ({dur_s:.1f}s, {n_frames}f)")
            finally:
                pg.close()
        br.close()

    if not args.dry_test and (not args.only or "card_closed_table_v4" in args.only):
        build_s07_splice()


if __name__ == "__main__":
    main()
