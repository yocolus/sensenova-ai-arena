#!/usr/bin/env python3
"""EP11《回旋镖大作战》V3 原片美学 + 破框动态视觉渲染器（13 张独立版式 30fps CFR MP4）：
设计准则：
1. 融合原第 11 集（BV1Y6ypzJEmo）标志性视觉符号：顶部 75 分钟刻度时间轴、水平代码行数标尺、零轴居中 14 模型双向实力榜、六维打法指纹雷达、极简暗色终端；
2. 告别「正中间一个暗框写字」：13 张卡采用 13 套差异化版式，安全区严格控制在 y <= 885，绝不与底部单行字幕 (y~984) 或章节进度条 (y=1041..1080) 冲突；
3. 所有输出严格锁定 1920x1080 / yuv420p / tv / bt709 / 30fps CFR / timescale 30000，留足时长余量严禁循环报错。
"""
from __future__ import annotations

import argparse
import base64
import io
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "video_ep11" / "cards_rendered"
RENDERS_DIR = ROOT / "video_ep11" / "renders"

W, H, FPS = 1920, 1080, 30

AVATAR_REL = {
    "SenseNova": "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
    "Astra": "art/guest_expressions/Astra/头像_圆.png",
    "Fable": "art/guest_expressions/Fable/头像.png",
    "Opus": "art/guest_expressions/Opus/头像.png",
    "Carbon": "art/guest_expressions/Gemini/头像.png",
    "Sol": "art/guest_expressions/Sol/头像_圆.png",
    "Hydrogen": "art/guest_expressions/Hydrogen/头像.png",
    "Grok": "art/guest_expressions/Grok/头像.png",
    "GLM": "art/guest_expressions/GLM/头像.png",
    "DeepSeek": "art/guest_expressions/DeepSeek/头像.png",
    "Kimi": "art/guest_expressions/Kimi/头像.png",
    "Qwen": "art/guest_expressions/Qwen/头像.png",
    "MiMo": "art/guest_expressions/MiMo/头像.png",
    "豆包": "art/guest_expressions/豆包/常态.png",
}


def _b64_bytes(data: bytes, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def _b64_file(rel_path: str) -> str:
    p = ROOT / rel_path
    ext = p.suffix.lower().lstrip(".")
    mime = "font/otf" if ext == "otf" else ("image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}")
    return _b64_bytes(p.read_bytes(), mime)


def _trimmed_png_b64(rel_path: str, max_h: int = 920) -> str:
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


def _circle_av_b64(key: str, size: int = 84) -> str:
    im = Image.open(ROOT / AVATAR_REL[key]).convert("RGBA")
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        im = im.crop(((w - side) // 2, int(h * 0.04), (w - side) // 2 + side, int(h * 0.04) + side))
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return _b64_bytes(buf.getvalue(), "image/png")


def _top_ruler_html() -> str:
    ticks = "".join(
        f'<div class="tk" style="left:{m/75*100:.2f}%"><span>{m}</span></div>'
        for m in (0, 15, 30, 45, 60, 75)
    )
    return f"""
    <div class="top-ruler">
      <div class="tr-label">考场时间轴（分钟）</div>
      <div class="tr-track">
        <div class="tr-fill" id="trFill"></div>
        <div class="tr-red60" style="left:80%"><span>60m 交卷线</span></div>
        {ticks}
        <div class="tr-cursor" id="trCur"><span id="trTxt">第 0.5 分钟</span></div>
      </div>
    </div>
    """


TOP_RULER_CSS = """
.top-ruler {
  position:absolute; left:80px; right:80px; top:30px; height:64px;
  display:flex; align-items:center; gap:24px; z-index:10;
}
.tr-label { font-size:18px; font-weight:700; color:#94A3B8; letter-spacing:1px; white-space:nowrap; }
.tr-track { position:relative; flex:1; height:6px; background:rgba(148,163,184,0.22); border-radius:4px; }
.tr-fill { position:absolute; left:0; top:0; bottom:0; width:0%; background:linear-gradient(90deg,#F43F5E,#FACC15); border-radius:4px; }
.tk { position:absolute; top:-8px; transform:translateX(-50%); text-align:center; }
.tk::after { content:""; display:block; width:2px; height:16px; background:rgba(148,163,184,0.45); margin:2px auto 0; }
.tk span { display:block; font-size:15px; color:#94A3B8; font-weight:600; margin-top:-20px; }
.tr-red60 { position:absolute; top:-14px; transform:translateX(-50%); }
.tr-red60::after { content:""; display:block; width:3px; height:32px; background:#EF4444; margin:0 auto; border-radius:2px; }
.tr-red60 span { position:absolute; top:34px; left:50%; transform:translateX(-50%); font-size:14px; font-weight:800; color:#FCA5A5; white-space:nowrap; }
.tr-cursor {
  position:absolute; top:-34px; left:0%; transform:translateX(-50%);
  background:#FACC15; color:#0F172A; font-weight:900; font-size:16px;
  padding:3px 12px; border-radius:8px; white-space:nowrap;
  box-shadow:0 4px 16px rgba(250,204,21,0.45);
}
.tr-cursor::after {
  content:""; position:absolute; left:50%; bottom:-18px; transform:translateX(-50%);
  width:2px; height:18px; background:#FACC15;
}
"""


def build_cards_spec() -> list[dict]:
    smiley_b64 = _b64_file("video_ep09/assets/fonts/SmileySans-Oblique.otf")
    full_boom = _trimmed_png_b64("art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_持回旋镖登场全身.png", 940)
    spr_dodge = _trimmed_png_b64("art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_躲自家镖慌张.png", 420)
    spr_timer = _trimmed_png_b64("art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_盯表死守键盘.png", 420)
    raccoon_b64 = _b64_file("video_ep09/cards_raw/raccoon_invitation.png")
    avs = {k: _circle_av_b64(k, 76) for k in AVATAR_REL}

    base_css = f"""
    @font-face {{
      font-family: "SmileySans";
      src: url("{smiley_b64}") format("opentype");
    }}
    * {{ box-sizing:border-box; margin:0; padding:0; }}
    html, body {{
      width:1920px; height:1080px; overflow:hidden; background:transparent; color:#F8FAFC;
      font-family:"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
      -webkit-font-smoothing:antialiased;
    }}
    .stage {{ position:relative; width:1920px; height:1080px; overflow:hidden; }}
    .cosmic {{ background:radial-gradient(circle at 34% 30%, #161F36 0%, #0A0E1A 76%); }}
    .num {{ font-variant-numeric:tabular-nums; font-feature-settings:"tnum"; }}
    .smiley {{ font-family:"SmileySans","PingFang SC",sans-serif; }}
    {TOP_RULER_CSS}
    """

    def wrap(body: str, css: str, js: str, cls: str = "cosmic") -> str:
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{base_css}\n{css}</style></head>
<body><div class="stage {cls}" id="stage">{body}</div>
<script>
(() => {{
  const clamp = (x,a=0,b=1) => Math.max(a, Math.min(b, x));
  const easeOut = t => 1 - Math.pow(1 - clamp(t), 3);
  const backOut = t => {{ t = clamp(t); const c1=1.70158, c3=c1+1; return 1 + c3*Math.pow(t-1,3) + c1*Math.pow(t-1,2); }};
  const setRuler = (min) => {{
    const p = clamp(min / 75, 0, 1) * 100;
    const f = document.getElementById("trFill"), c = document.getElementById("trCur"), tx = document.getElementById("trTxt");
    if (f) f.style.width = p.toFixed(2) + "%";
    if (c) c.style.left = p.toFixed(2) + "%";
    if (tx) tx.textContent = "第 " + min.toFixed(1).replace(/\\.0$/, "") + " 分钟";
  }};
  window.renderAt = (t) => {{ {js} }};
  window.renderAt(0);
}})();
</script></body></html>"""

    cards: list[dict] = []

    # 1. card_ep11_title_v2 — Transparent magazine title slam over live 3D Twin Lakes!
    cards.append({
        "name": "card_ep11_title_v2",
        "dur": 11.0,
        "live_bg": "ep11_01_vs_kimi_duel",
        "bg_ss": 0.6,
        "bg_fx": "eq=brightness=-0.22:saturation=1.12,gblur=sigma=5",
        "html": wrap(
            f"""
            <div class="veil"></div>
            <div class="slash-bar" id="sb"></div>
            <div class="left-col" id="lc">
              <div class="ep-tag">SenseNova 踢馆挑战 · EP02（原赛第 11 集）</div>
              <div class="hero-t smiley">回旋镖大作战</div>
              <div class="model-line"><span class="brand">商汤日日新</span> SenseNova 6.9 Flash</div>
              <div class="pills">
                <span>全场最短 298 行</span>
                <span>单步 1.02 ms 零超时</span>
                <span>四人混战杀进前十</span>
              </div>
              <div class="credit">开源赛场与引擎：@喵了个猫了个咪了个猫《AI 算法对抗大赛》</div>
            </div>
            <img class="hero-char" id="hc" src="{full_boom}">
            """,
            """
            .veil { position:absolute; inset:0; background:linear-gradient(96deg, rgba(8,12,24,0.88) 0%, rgba(10,14,28,0.62) 54%, rgba(10,14,28,0.18) 100%); }
            .slash-bar { position:absolute; left:-120px; top:190px; width:1150px; height:6px; background:linear-gradient(90deg,#F43F5E,#FACC15,transparent); transform:rotate(-2deg); }
            .left-col { position:absolute; left:110px; top:220px; width:1040px; z-index:4; }
            .ep-tag { display:inline-block; font-size:24px; font-weight:800; color:#FDE047; letter-spacing:1.5px; margin-bottom:18px; }
            .hero-t { font-size:138px; line-height:1.05; color:#FFFFFF; letter-spacing:4px; text-shadow:0 10px 30px rgba(0,0,0,0.75); margin-bottom:22px; }
            .model-line { font-size:48px; font-weight:900; color:#F8FAFC; margin-bottom:34px; }
            .brand { color:#FB7185; margin-right:12px; }
            .pills { display:flex; gap:18px; margin-bottom:38px; }
            .pills span { font-size:24px; font-weight:800; padding:10px 22px; border-radius:999px; background:rgba(244,63,94,0.22); border:2px solid rgba(251,113,133,0.65); color:#FFE4E6; }
            .credit { font-size:20px; color:#94A3B8; font-weight:600; }
            .hero-char {
              position:absolute; right:88px; bottom:56px; height:920px; width:auto; z-index:5;
              filter:drop-shadow(0 0 5px rgba(255,255,255,0.95)) drop-shadow(0 20px 44px rgba(0,0,0,0.75));
            }
            """,
            """
            const p = easeOut(t / 0.55);
            const pb = backOut((t - 0.1) / 0.6);
            document.getElementById("lc").style.opacity = p;
            document.getElementById("lc").style.transform = `translateX(${(1-p)*-70}px)`;
            document.getElementById("sb").style.opacity = p;
            const hc = document.getElementById("hc");
            hc.style.opacity = clamp(t / 0.45);
            hc.style.transform = `translateX(${(1-pb)*90}px) translateY(${Math.sin(t*2.4)*5}px)`;
            """,
            cls="",
        ),
    })

    # 2. card_arena_intro_v2 — 13 original models constellation vs #14 newcomer SenseNova + transparent free/API pricing
    orig13 = ["Astra", "Fable", "Opus", "Carbon", "Sol", "Hydrogen", "Grok", "GLM", "DeepSeek", "Kimi", "Qwen", "MiMo", "豆包"]
    grid13 = "".join(
        f'<div class="m13" id="m13_{i}"><img src="{avs[k]}"><span>{"千问" if k=="Qwen" else k}</span></div>'
        for i, k in enumerate(orig13)
    )
    cards.append({
        "name": "card_arena_intro_v2",
        "dur": 16.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="hdr">
              <span class="kicker">同场补考说明</span>
              <span class="htitle">原赛 13 款顶尖模型  +  第 14 号国产插班生</span>
            </div>
            <div class="roster-left" id="rl">
              <div class="sec-lbl">原赛正式阵容（13 位） · @喵了个猫了个咪了个猫 开源赛场</div>
              <div class="g13">{grid13}</div>
              <div class="fair-strip">同份选手包 · 同款 Windows 官方裁判 · 不改一行引擎 · 盲测同图</div>
            </div>
            <div class="newcomer" id="nc">
              <div class="nc-badge">第 14 号插班生</div>
              <div class="nc-top">
                <img class="nc-av" src="{avs['SenseNova']}">
                <div>
                  <div class="nc-name">SenseNova 6.9 Flash</div>
                  <div class="nc-sub">商汤科技 · 日日新大模型</div>
                </div>
              </div>
              <div class="rac-wrap">
                <img class="rac-img" src="{raccoon_b64}">
                <div class="rac-meta">
                  <div class="free-tag">小浣熊客户端实测 · 免费体验（¥0）</div>
                  <div class="api-tag num">API 公开价：输入 ¥1 · 输出 ¥4 · 缓存 ¥0.1 / 百万 Token</div>
                  <div class="noad">自用实测无广 · 欢迎围观仓库完整复现包</div>
                </div>
              </div>
            </div>
            """,
            """
            .hdr { position:absolute; left:92px; top:52px; display:flex; align-items:baseline; gap:22px; }
            .kicker { font-size:20px; font-weight:800; color:#F43F5E; letter-spacing:2px; text-transform:uppercase; }
            .htitle { font-size:44px; font-weight:900; color:#FFFFFF; }
            .roster-left { position:absolute; left:92px; top:150px; width:960px; }
            .sec-lbl { font-size:22px; font-weight:700; color:#94A3B8; margin-bottom:24px; }
            .g13 { display:grid; grid-template-columns:repeat(5, 1fr); gap:22px 16px; }
            .m13 { display:flex; flex-direction:column; align-items:center; gap:8px; }
            .m13 img { width:82px; height:82px; border-radius:50%; border:2px solid rgba(148,163,184,0.45); background:#0F172A; }
            .m13 span { font-size:20px; font-weight:700; color:#E2E8F0; }
            .fair-strip { margin-top:34px; font-size:21px; font-weight:700; color:#38BDF8; letter-spacing:0.5px; }
            .newcomer {
              position:absolute; right:92px; top:150px; width:690px; padding:34px 36px;
              border-radius:26px; background:linear-gradient(145deg, rgba(136,19,55,0.34), rgba(15,23,42,0.88));
              border:2px solid rgba(251,113,133,0.72); box-shadow:0 24px 60px rgba(0,0,0,0.55);
            }
            .nc-badge { display:inline-block; background:#FACC15; color:#0F172A; font-weight:900; font-size:20px; padding:5px 16px; border-radius:8px; margin-bottom:20px; }
            .nc-top { display:flex; align-items:center; gap:22px; margin-bottom:26px; }
            .nc-av { width:104px; height:104px; border-radius:50%; border:3px solid #FACC15; }
            .nc-name { font-size:38px; font-weight:900; color:#FFFFFF; }
            .nc-sub { font-size:22px; font-weight:700; color:#FDA4AF; margin-top:4px; }
            .rac-wrap { display:flex; flex-direction:column; gap:16px; border-top:1px solid rgba(255,255,255,0.14); padding-top:22px; }
            .rac-img { width:100%; height:196px; object-fit:contain; background:#FFFFFF; border-radius:14px; border:1px solid rgba(255,255,255,0.22); }
            .free-tag { font-size:25px; font-weight:900; color:#4ADE80; }
            .api-tag { font-size:19px; font-weight:700; color:#E2E8F0; margin-top:4px; }
            .noad { font-size:17px; font-weight:600; color:#94A3B8; margin-top:4px; }
            """,
            """
            for (let i=0; i<13; i++) {
              const el = document.getElementById("m13_"+i);
              const p = easeOut((t - i*0.04) / 0.35);
              el.style.opacity = p;
              el.style.transform = `translateY(${(1-p)*20}px)`;
            }
            const pn = backOut((t - 0.55) / 0.55);
            const nc = document.getElementById("nc");
            nc.style.opacity = clamp((t - 0.55) / 0.35);
            nc.style.transform = `translateX(${(1-pn)*60}px)`;
            """,
        ),
    })

    # 3. card_clock_json_v2 — Top 75m ruler + live terminal crafting clock.json + original recall pills
    recalls_html = "".join(
        f'<div class="rc-item" id="rc_{i}"><img src="{avs[k]}"><div class="rc-txt"><b>{lbl}</b><span>{desc}</span></div><div class="rc-pill">被叫回重改</div></div>'
        for i, (k, lbl, desc) in enumerate([
            ("DeepSeek", "DeepSeek V4.1", "第 35.3 分钟觉得写完停手"),
            ("MiMo", "MiMo v2.6", "第 51.1 分钟提前停手"),
            ("Opus", "Claude Opus 5.5", "第 52.0 分钟停手 · 44 秒后叫回"),
        ])
    )
    cards.append({
        "name": "card_clock_json_v2",
        "dur": 22.0,
        "live_bg": None,
        "html": wrap(
            _top_ruler_html() + f"""
            <div class="term" id="term">
              <div class="term-bar"><i></i><i></i><i></i><span>workspace — bash（开赛第 30 秒 · 题目尚未打开）</span></div>
              <div class="term-body num">
                <div class="ln" id="l1"><span class="pr">$</span> python clock.py</div>
                <div class="ln warn" id="l2">没有找到计时信息</div>
                <div class="ln" id="l3"><span class="pr">$</span> cat &gt; clock.json &lt;&lt;'EOF'</div>
                <div class="ln code" id="l4">{{</div>
                <div class="ln code" id="l5">  "total_minutes": 75,</div>
                <div class="ln code hi" id="l6">  "min_submit_minutes": 60,  // 未满 60 分钟严禁早退！</div>
                <div class="ln code" id="l7">  "note": "先把闹钟焊死，再看回旋镖规则"</div>
                <div class="ln code" id="l8">}}</div>
                <div class="ln ok" id="l9">✓ 本地倒计时已启动：剩余 74.5 分钟（距最早交卷线 59.5 分钟）</div>
              </div>
            </div>
            <div class="recall-col" id="rcol">
              <div class="rc-hdr">原片考场对照：未满 60 分钟停手全被叫回</div>
              {recalls_html}
              <div class="rc-foot">SenseNova：既然怕算错表，开局先把红线写进硬盘！</div>
            </div>
            """,
            """
            .term {
              position:absolute; left:88px; top:146px; width:1010px; height:690px;
              background:#0D1322; border-radius:20px; border:2px solid rgba(148,163,184,0.28);
              box-shadow:0 24px 60px rgba(0,0,0,0.6); overflow:hidden;
            }
            .term-bar { height:48px; background:#161F33; display:flex; align-items:center; padding:0 20px; gap:10px; }
            .term-bar i { width:13px; height:13px; border-radius:50%; background:#EF4444; }
            .term-bar i:nth-child(2) { background:#FACC15; }
            .term-bar i:nth-child(3) { background:#22C55E; }
            .term-bar span { margin-left:12px; font-size:18px; color:#94A3B8; font-weight:600; }
            .term-body { padding:30px 34px; font-family:"SF Mono","Menlo",monospace; font-size:25px; line-height:1.72; }
            .pr { color:#38BDF8; font-weight:800; margin-right:10px; }
            .warn { color:#FACC15; font-weight:800; margin-bottom:12px; }
            .code { color:#E2E8F0; padding-left:16px; }
            .code.hi { color:#FDA4AF; background:rgba(244,63,94,0.18); border-left:4px solid #F43F5E; border-radius:4px; }
            .ok { margin-top:18px; color:#4ADE80; font-weight:800; font-size:23px; }
            .recall-col { position:absolute; right:84px; top:156px; width:670px; display:flex; flex-direction:column; gap:20px; }
            .rc-hdr { font-size:25px; font-weight:900; color:#FDE047; margin-bottom:4px; }
            .rc-item {
              display:flex; align-items:center; gap:18px; padding:18px 22px; border-radius:18px;
              background:rgba(30,41,59,0.78); border:1.5px solid rgba(148,163,184,0.28);
            }
            .rc-item img { width:68px; height:68px; border-radius:50%; }
            .rc-txt { flex:1; display:flex; flex-direction:column; gap:4px; }
            .rc-txt b { font-size:24px; color:#FFFFFF; }
            .rc-txt span { font-size:19px; color:#CBD5E1; }
            .rc-pill { background:rgba(239,68,68,0.22); border:1.5px solid #EF4444; color:#FCA5A5; font-weight:800; font-size:18px; padding:6px 14px; border-radius:999px; }
            .rc-foot { margin-top:12px; font-size:23px; font-weight:800; color:#FB7185; line-height:1.45; }
            """,
            """
            setRuler(0.5 + clamp(t / 16) * 1.2);
            const steps = [0.1, 0.7, 1.5, 2.0, 2.4, 2.8, 3.2, 3.5, 4.1];
            steps.forEach((st, idx) => {
              const el = document.getElementById("l" + (idx + 1));
              const p = easeOut((t - st) / 0.3);
              el.style.opacity = p;
              el.style.transform = `translateX(${(1-p)*16}px)`;
            });
            const pr = easeOut((t - 7.0) / 0.5);
            document.getElementById("rcol").style.opacity = pr;
            for (let i=0; i<3; i++) {
              const el = document.getElementById("rc_" + i);
              const q = backOut((t - 7.3 - i*0.35) / 0.45);
              el.style.opacity = clamp((t - 7.3 - i*0.35) / 0.3);
              el.style.transform = `translateX(${(1-q)*45}px)`;
            }
            """,
        ),
    })

    # 4. card_schedule_1664_v2 — Transparent kinetic HUD over live 3D Ruins FFA
    cards.append({
        "name": "card_schedule_1664_v2",
        "dur": 14.0,
        "live_bg": "ep11_05_ffa_vs_kimi_mimo_doubao",
        "bg_ss": 1.0,
        "bg_fx": "eq=brightness=-0.30:saturation=0.88,gblur=sigma=7",
        "html": wrap(
            """
            <div class="veil"></div>
            <div class="hero-num">
              <div class="kicker">挑战赛全量评测规格（4× 官方满配）</div>
              <div class="big-row num">
                <span class="total" id="tot">416</span>
                <span class="unit">局实打</span>
                <span class="mult" id="mlt">× 4 倍拉满</span>
              </div>
              <div class="split-bars">
                <div class="sb duel" id="sb1"><b>1,248 局</b><span>1v1 单挑全循环（每对手 96 局 · 双边轮座）</span></div>
                <div class="sb ffa" id="sb2"><b>416 局</b><span>4 人各自为战（名次 3/2/1/0 + 每击杀 +1）</span></div>
              </div>
            </div>
            <div class="maps-row" id="mrow">
              <div class="mp open"><b>双子湖</b><span>公开图</span></div>
              <div class="mp open"><b>阴阳</b><span>公开图</span></div>
              <div class="mp blind"><b>裂冰</b><span>赛前保密</span></div>
              <div class="mp blind"><b>古塔</b><span>赛前保密</span></div>
              <div class="mp blind"><b>天桥</b><span>赛前保密</span></div>
              <div class="mp blind"><b>石阵</b><span>赛前保密</span></div>
            </div>
            """,
            """
            .veil { position:absolute; inset:0; background:radial-gradient(circle at 50% 45%, rgba(10,14,26,0.66), rgba(8,11,20,0.88)); }
            .hero-num { position:absolute; left:120px; right:120px; top:110px; z-index:3; }
            .kicker { font-size:24px; font-weight:800; color:#38BDF8; letter-spacing:2px; margin-bottom:10px; }
            .big-row { display:flex; align-items:baseline; gap:24px; margin-bottom:34px; }
            .total { font-size:152px; font-weight:900; color:#FACC15; line-height:1; text-shadow:0 10px 34px rgba(250,204,21,0.35); }
            .unit { font-size:52px; font-weight:900; color:#FFFFFF; }
            .mult { font-size:32px; font-weight:900; background:#F43F5E; color:#FFF; padding:8px 22px; border-radius:12px; }
            .split-bars { display:grid; grid-template-columns:1.35fr 1fr; gap:26px; }
            .sb { padding:26px 32px; border-radius:20px; display:flex; flex-direction:column; gap:8px; }
            .sb.duel { background:rgba(56,189,248,0.18); border:2px solid rgba(56,189,248,0.65); }
            .sb.ffa { background:rgba(244,63,94,0.20); border:2px solid rgba(251,113,133,0.70); }
            .sb b { font-size:46px; font-weight:900; color:#FFFFFF; }
            .sb span { font-size:22px; font-weight:700; color:#E2E8F0; }
            .maps-row { position:absolute; left:120px; right:120px; top:620px; display:grid; grid-template-columns:repeat(6,1fr); gap:20px; z-index:3; }
            .mp { padding:22px 18px; border-radius:18px; text-align:center; display:flex; flex-direction:column; gap:8px; }
            .mp.open { background:rgba(34,197,94,0.16); border:2px solid rgba(74,222,128,0.6); }
            .mp.blind { background:rgba(250,204,21,0.14); border:2px solid rgba(250,204,21,0.65); }
            .mp b { font-size:30px; font-weight:900; color:#FFFFFF; }
            .mp.open span { font-size:19px; font-weight:800; color:#86EFAC; }
            .mp.blind span { font-size:19px; font-weight:800; color:#FDE047; }
            """,
            """
            const p = easeOut(clamp((t - 0.2) / 1.1));
            const val = Math.round(416 + (1664 - 416) * p);
            document.getElementById("tot").textContent = val.toLocaleString("en-US");
            document.getElementById("mlt").style.opacity = easeOut((t - 0.35) / 0.4);
            document.getElementById("sb1").style.opacity = easeOut((t - 1.1) / 0.45);
            document.getElementById("sb2").style.opacity = easeOut((t - 1.35) / 0.45);
            const pm = easeOut((t - 2.1) / 0.55);
            document.getElementById("mrow").style.opacity = pm;
            document.getElementById("mrow").style.transform = `translateY(${(1-pm)*26}px)`;
            """,
            cls="",
        ),
    })

    # 5. card_3bugs_trio_v2 — 30s 3-phase comedy bugs theater with top 75m ruler + custom dodge sprite!
    cards.append({
        "name": "card_3bugs_trio_v2",
        "dur": 30.0,
        "live_bg": None,
        "html": wrap(
            _top_ruler_html() + f"""
            <div class="trio">
              <div class="bcard" id="bc1">
                <div class="btag">坑 #1 · 第 2 版（阴阳图）</div>
                <div class="btitle">被深沟挡道 → 发呆 60 步</div>
                <svg viewBox="0 0 420 220" class="bsvg">
                  <rect x="12" y="12" width="396" height="196" rx="16" fill="#11192C" stroke="#334155" stroke-width="2"/>
                  <path d="M 185 20 C 130 80, 290 140, 230 200" stroke="#020617" stroke-width="38" fill="none" stroke-linecap="round"/>
                  <path d="M 185 20 C 130 80, 290 140, 230 200" stroke="#38BDF8" stroke-width="3" stroke-dasharray="7 6" fill="none" opacity="0.5"/>
                  <circle cx="115" cy="112" r="20" fill="#F43F5E"/>
                  <text x="115" y="76" fill="#FDE047" font-size="22" font-weight="900" text-anchor="middle" id="zz">? ? ?</text>
                  <circle cx="315" cy="112" r="18" fill="#64748B"/>
                </svg>
                <div class="bdesc">隔沟算不出路，判定<b>「原地不动分最高」</b>，干站整整 3 秒</div>
              </div>

              <div class="bcard" id="bc2">
                <div class="btag">坑 #2 · 第 3 版（召回飞镖）</div>
                <div class="btitle">抬手招镖 ⇄ 迈脚自己打断</div>
                <div class="loop-box">
                  <div class="lp-step on" id="lpA">act = 4（原地引导招镖）</div>
                  <div class="lp-arr">↓ 忘了把 mx, my 清零 ↓</div>
                  <div class="lp-step err" id="lpB">腿迈出一步 → 招镖立刻取消！</div>
                </div>
                <div class="bdesc">每一步刚抬手招镖，下一毫秒被自己的两条腿亲手按灭</div>
              </div>

              <div class="bcard wide" id="bc3">
                <div class="btag hot">坑 #3 · 早期威胁表漏排除自己</div>
                <div class="btitle">自家飞镖回手 → 全方向安全分归零！</div>
                <div class="code-mini num">
                  <div>for (int k = 0; k &lt; n; ++k) {{</div>
                  <div class="miss">  // 漏写：if (k == seat) continue;</div>
                  <div>  clear = min(clear, dist(dart[k], me)); <span class="ztag">→ 归零!</span></div>
                  <div>}}</div>
                </div>
                <img class="dodge-st" id="dst" src="{spr_dodge}">
              </div>
            </div>
            """,
            """
            .trio { position:absolute; left:72px; right:72px; top:140px; height:720px; display:grid; grid-template-columns:1fr 1fr 1.28fr; gap:26px; }
            .bcard {
              position:relative; padding:28px 28px; border-radius:24px;
              background:rgba(17,24,39,0.88); border:2px solid rgba(148,163,184,0.25);
              display:flex; flex-direction:column; gap:18px; overflow:hidden;
            }
            .bcard.active { border-color:#FACC15; box-shadow:0 18px 50px rgba(250,204,21,0.18); }
            .bcard.wide.active { border-color:#F43F5E; box-shadow:0 18px 55px rgba(244,63,94,0.28); }
            .btag { display:inline-block; align-self:flex-start; font-size:19px; font-weight:800; padding:6px 14px; border-radius:8px; background:rgba(56,189,248,0.18); color:#7DD3FC; }
            .btag.hot { background:rgba(244,63,94,0.24); color:#FDA4AF; }
            .btitle { font-size:32px; font-weight:900; color:#FFFFFF; line-height:1.25; }
            .bsvg { width:100%; height:250px; margin:8px 0; }
            .bdesc { font-size:22px; color:#CBD5E1; line-height:1.5; margin-top:auto; }
            .bdesc b { color:#FDE047; }
            .loop-box { margin:24px 0; display:flex; flex-direction:column; gap:16px; align-items:center; }
            .lp-step { width:100%; padding:20px; border-radius:14px; font-size:23px; font-weight:800; text-align:center; }
            .lp-step.on { background:rgba(34,197,94,0.18); border:2px solid #4ADE80; color:#BBF7D0; }
            .lp-step.err { background:rgba(239,68,68,0.22); border:2px solid #EF4444; color:#FECACA; }
            .lp-arr { font-size:20px; font-weight:800; color:#FACC15; }
            .code-mini {
              background:#090D16; padding:20px 22px; border-radius:16px; border:1px solid #334155;
              font-family:"SF Mono","Menlo",monospace; font-size:20px; line-height:1.65; color:#E2E8F0;
            }
            .miss { color:#FB7185; font-weight:800; background:rgba(244,63,94,0.16); padding:2px 8px; border-radius:6px; }
            .ztag { color:#FACC15; font-weight:900; }
            .dodge-st {
              position:absolute; right:16px; bottom:12px; height:285px; width:auto;
              filter:drop-shadow(0 0 4px rgba(255,255,255,0.9)) drop-shadow(0 12px 24px rgba(0,0,0,0.7));
            }
            """,
            """
            const m = t < 7.0 ? 8 + t*0.5 : (t < 14.5 ? 16 + (t-7)*0.8 : 34 + Math.min(6, (t-14.5)*0.5));
            setRuler(m);
            const c1 = document.getElementById("bc1"), c2 = document.getElementById("bc2"), c3 = document.getElementById("bc3");
            const p1 = easeOut(t / 0.45), p2 = easeOut((t - 6.8) / 0.45), p3 = easeOut((t - 14.2) / 0.45);
            c1.style.opacity = p1; c1.style.transform = `translateY(${(1-p1)*30}px)`;
            c2.style.opacity = Math.max(0.22, p2); c2.style.transform = `translateY(${(1-p2)*30}px)`;
            c3.style.opacity = Math.max(0.22, p3); c3.style.transform = `translateY(${(1-p3)*30}px)`;
            c1.classList.toggle("active", t < 6.8);
            c2.classList.toggle("active", t >= 6.8 && t < 14.2);
            c3.classList.toggle("active", t >= 14.2);
            document.getElementById("zz").textContent = (Math.floor(t*3)%2===0) ? "发呆 60 步..." : "? ? ?";
            const tog = Math.floor(t * 3.5) % 2 === 0;
            document.getElementById("lpA").style.transform = tog ? "scale(1.03)" : "scale(0.97)";
            document.getElementById("lpB").style.transform = !tog ? "scale(1.03)" : "scale(0.97)";
            const dst = document.getElementById("dst");
            const pd = backOut((t - 14.8) / 0.5);
            dst.style.opacity = clamp((t - 14.8) / 0.35);
            dst.style.transform = `scale(${0.7 + 0.3*pd}) rotate(${Math.sin(t*5)*2.5}deg)`;
            """,
        ),
    })

    # 6. card_4step_sim_v2 — 30s 3-panel tactical physics blueprint (4-step rollout, 9-dir safety, 0.75x lead)
    cards.append({
        "name": "card_4step_sim_v2",
        "dur": 30.0,
        "live_bg": None,
        "html": wrap(
            """
            <div class="bp-hdr">
              <span class="bp-pill">298 行核心底子</span>
              <span class="bp-title">快进补延迟  ·  保命九方向  ·  提前量打七五折</span>
            </div>
            <div class="bp-grid">
              <div class="pbox" id="pb1">
                <div class="pnum">01 · 补齐 0.2 秒旧画面</div>
                <svg viewBox="0 0 480 340" class="psvg">
                  <circle cx="95" cy="210" r="24" fill="none" stroke="#94A3B8" stroke-width="3" stroke-dasharray="6 5"/>
                  <text x="95" y="262" fill="#94A3B8" font-size="18" font-weight="700" text-anchor="middle">0.2s 前残影</text>
                  <path d="M 125 205 L 225 182" stroke="#38BDF8" stroke-width="5" stroke-dasharray="8 6"/>
                  <text x="175" y="172" fill="#38BDF8" font-size="18" font-weight="800" text-anchor="middle">快进 4 步</text>
                  <circle cx="255" cy="175" r="25" fill="#38BDF8"/>
                  <text x="255" y="226" fill="#E0F2FE" font-size="19" font-weight="900" text-anchor="middle">此刻真位置</text>
                  <path d="M 278 165 Q 360 95, 435 120" stroke="#4ADE80" stroke-width="5" fill="none"/>
                  <circle cx="435" cy="120" r="9" fill="#4ADE80"/>
                  <text x="370" y="86" fill="#4ADE80" font-size="19" font-weight="800" text-anchor="middle">再往后算 8 步飞镖落点</text>
                </svg>
                <div class="pfoot">直接调官方物理引擎推演，不瞎猜</div>
              </div>

              <div class="pbox" id="pb2">
                <div class="pnum">02 · 走位只认保命第一</div>
                <svg viewBox="0 0 480 340" class="psvg">
                  <rect x="40" y="34" width="120" height="270" rx="12" fill="rgba(239,68,68,0.20)" stroke="#EF4444" stroke-width="2"/>
                  <text x="100" y="175" fill="#FCA5A5" font-size="22" font-weight="900" text-anchor="middle">深渊塌陷</text>
                  <text x="100" y="206" fill="#EF4444" font-size="20" font-weight="900" text-anchor="middle">-3,000,000</text>
                  <circle cx="275" cy="170" r="26" fill="#F43F5E"/>
                  <line x1="250" y1="170" x2="175" y2="170" stroke="#EF4444" stroke-width="5"/>
                  <line x1="298" y1="152" x2="405" y2="85" stroke="#4ADE80" stroke-width="7"/>
                  <circle cx="412" cy="80" r="11" fill="#4ADE80"/>
                  <text x="366" y="156" fill="#86EFAC" font-size="21" font-weight="900" text-anchor="middle">离镖最远 · 最优!</text>
                  <line x1="298" y1="188" x2="395" y2="245" stroke="#94A3B8" stroke-width="3" stroke-dasharray="5 5"/>
                </svg>
                <div class="pfoot">9 个候选方向逐一打分，绝不贪刀</div>
              </div>

              <div class="pbox" id="pb3">
                <div class="pnum">03 · 提前量故意打七五折</div>
                <svg viewBox="0 0 480 340" class="psvg">
                  <circle cx="95" cy="250" r="24" fill="#F43F5E"/>
                  <text x="95" y="298" fill="#FDA4AF" font-size="18" font-weight="800" text-anchor="middle">SenseNova</text>
                  <line x1="120" y1="238" x2="420" y2="75" stroke="#64748B" stroke-width="3" stroke-dasharray="7 6"/>
                  <text x="415" y="56" fill="#94A3B8" font-size="18" font-weight="700" text-anchor="middle">100% 满预判（易扔空）</text>
                  <line x1="120" y1="238" x2="328" y2="122" stroke="#FACC15" stroke-width="7"/>
                  <circle cx="328" cy="122" r="24" fill="#38BDF8"/>
                  <text x="342" y="198" fill="#FDE047" font-size="22" font-weight="900" text-anchor="middle">0.75× 正好撞怀里！</text>
                </svg>
                <div class="pfoot">对手见镖急刹车，七五折落点刚好命中</div>
              </div>
            </div>
            """,
            """
            .bp-hdr { position:absolute; left:80px; top:48px; display:flex; align-items:center; gap:20px; }
            .bp-pill { background:#F43F5E; color:#FFF; font-size:21px; font-weight:900; padding:7px 18px; border-radius:10px; }
            .bp-title { font-size:42px; font-weight:900; color:#FFFFFF; }
            .bp-grid { position:absolute; left:80px; right:80px; top:142px; height:710px; display:grid; grid-template-columns:repeat(3,1fr); gap:26px; }
            .pbox {
              background:rgba(15,23,42,0.9); border:2px solid rgba(148,163,184,0.25); border-radius:24px;
              padding:28px 26px; display:flex; flex-direction:column; justify-content:space-between;
            }
            .pbox.hi { border-color:#FACC15; box-shadow:0 20px 55px rgba(250,204,21,0.18); }
            .pnum { font-size:26px; font-weight:900; color:#FDE047; }
            .psvg { width:100%; height:440px; }
            .pfoot { font-size:22px; font-weight:700; color:#E2E8F0; text-align:center; padding-top:12px; border-top:1px solid rgba(255,255,255,0.1); }
            """,
            """
            const b1 = document.getElementById("pb1"), b2 = document.getElementById("pb2"), b3 = document.getElementById("pb3");
            const p1 = easeOut(t / 0.5), p2 = easeOut((t - 8.2) / 0.5), p3 = easeOut((t - 15.8) / 0.5);
            b1.style.opacity = p1; b1.style.transform = `translateY(${(1-p1)*28}px)`;
            b2.style.opacity = Math.max(0.24, p2); b2.style.transform = `translateY(${(1-p2)*28}px)`;
            b3.style.opacity = Math.max(0.24, p3); b3.style.transform = `translateY(${(1-p3)*28}px)`;
            b1.classList.toggle("hi", t < 8.2);
            b2.classList.toggle("hi", t >= 8.2 && t < 15.8);
            b3.classList.toggle("hi", t >= 15.8);
            """,
        ),
    })

    # 7. card_v6_overfit_v2 — v6 self-play 60% -> weak 10% cliff vs 350-game 3-tier benchmark + 48x32 custom trench map
    cards.append({
        "name": "card_v6_overfit_v2",
        "dur": 22.0,
        "live_bg": None,
        "html": wrap(
            _top_ruler_html() + """
            <div class="ov-left" id="ovL">
              <div class="sec-t">第 6 版「窝里横」翻车实录</div>
              <div class="bars2 num">
                <div class="bcol">
                  <div class="bval ok">60%</div>
                  <div class="bbar ok" id="bb1" style="height:260px"></div>
                  <div class="blbl">新旧版自己打自己</div>
                </div>
                <div class="cliff-arrow">断崖暴跌 ↘</div>
                <div class="bcol">
                  <div class="bval bad">10%</div>
                  <div class="bbar bad" id="bb2" style="height:46px"></div>
                  <div class="blbl">打最菜的弱档陪练</div>
                </div>
              </div>
              <div class="rip-stamp" id="rip">✕ 立刻撕掉内战自嗨榜！</div>
            </div>

            <div class="ov-right" id="ovR">
              <div class="sec-t green">改用 350 局三档陪练 + 自造盲测深沟图</div>
              <div class="tier-list num">
                <div class="trow"><span>对弱档陪练 (weak)</span><div class="ttrk"><i id="tw" style="width:69.1%"></i></div><b>69.1%</b></div>
                <div class="trow"><span>对中档陪练 (mid)</span><div class="ttrk"><i id="tm" style="width:83.7%"></i></div><b>83.7%</b></div>
                <div class="trow"><span>对强档陪练 (strong)</span><div class="ttrk"><i id="ts" style="width:35.7%"></i></div><b>35.7%</b></div>
              </div>
              <div class="mymap">
                <div class="mm-grid">
                  <div class="trench">1m 深沟（仅冲刺可越）</div>
                </div>
                <div class="mm-txt">
                  <b>手画 48×32 新图 mymap.txt</b>
                  <span>学榜首 Astra 自造试炼场：四人局自测拿第 1，零掉坑零卡死</span>
                </div>
              </div>
            </div>
            """,
            """
            .ov-left {
              position:absolute; left:84px; top:148px; width:760px; height:690px; padding:34px 38px;
              background:rgba(17,24,39,0.9); border-radius:24px; border:2px solid rgba(239,68,68,0.45);
            }
            .sec-t { font-size:32px; font-weight:900; color:#FCA5A5; margin-bottom:36px; }
            .sec-t.green { color:#86EFAC; margin-bottom:28px; }
            .bars2 { display:flex; align-items:flex-end; justify-content:space-around; height:380px; padding-bottom:20px; }
            .bcol { display:flex; flex-direction:column; align-items:center; gap:14px; }
            .bval { font-size:54px; font-weight:900; }
            .bval.ok { color:#4ADE80; }
            .bval.bad { color:#EF4444; }
            .bbar { width:130px; border-radius:16px 16px 6px 6px; transform-origin:bottom; }
            .bbar.ok { background:linear-gradient(180deg,#4ADE80,#15803D); }
            .bbar.bad { background:linear-gradient(180deg,#F87171,#991B1B); }
            .blbl { font-size:22px; font-weight:800; color:#E2E8F0; }
            .cliff-arrow { font-size:26px; font-weight:900; color:#FACC15; align-self:center; }
            .rip-stamp {
              margin-top:26px; text-align:center; font-size:28px; font-weight:900; color:#FDE047;
              padding:12px; border:3px dashed #FACC15; border-radius:14px;
            }
            .ov-right {
              position:absolute; right:84px; top:148px; width:930px; height:690px; padding:34px 40px;
              background:rgba(15,23,42,0.92); border-radius:24px; border:2px solid rgba(74,222,128,0.55);
            }
            .tier-list { display:flex; flex-direction:column; gap:24px; margin-bottom:38px; }
            .trow { display:grid; grid-template-columns:230px 1fr 110px; align-items:center; gap:18px; font-size:23px; font-weight:800; }
            .ttrk { height:24px; background:#1E293B; border-radius:999px; overflow:hidden; }
            .ttrk i { display:block; height:100%; background:linear-gradient(90deg,#22C55E,#4ADE80); border-radius:999px; transform-origin:left; }
            .trow b { font-size:28px; color:#4ADE80; text-align:right; }
            .mymap { display:flex; align-items:center; gap:26px; padding:24px; border-radius:18px; background:rgba(30,41,59,0.75); border:1.5px solid rgba(56,189,248,0.45); }
            .mm-grid {
              width:250px; height:150px; border-radius:12px; background:#14532D; position:relative;
              background-image:linear-gradient(rgba(255,255,255,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.08) 1px, transparent 1px);
              background-size:16px 16px; display:flex; align-items:center; justify-content:center;
            }
            .trench { width:100%; padding:10px 0; background:#020617; color:#38BDF8; font-size:16px; font-weight:900; text-align:center; border-top:2px solid #38BDF8; border-bottom:2px solid #38BDF8; }
            .mm-txt { flex:1; display:flex; flex-direction:column; gap:10px; }
            .mm-txt b { font-size:27px; color:#FFFFFF; }
            .mm-txt span { font-size:21px; color:#CBD5E1; line-height:1.45; }
            """,
            """
            setRuler(t < 7.0 ? 26 : 42);
            document.getElementById("bb1").style.transform = `scaleY(${easeOut(t / 0.5)})`;
            document.getElementById("bb2").style.transform = `scaleY(${easeOut((t - 0.7) / 0.5)})`;
            document.getElementById("rip").style.opacity = easeOut((t - 5.8) / 0.4);
            const pr = easeOut((t - 7.0) / 0.55);
            const ovR = document.getElementById("ovR");
            ovR.style.opacity = Math.max(0.15, pr);
            ovR.style.transform = `translateX(${(1-pr)*40}px)`;
            ["tw","tm","ts"].forEach((id, i) => {
              document.getElementById(id).style.transform = `scaleX(${easeOut((t - 7.4 - i*0.25) / 0.6)})`;
            });
            """,
        ),
    })

    # 8. card_code_lines_v2 — Original EP11 horizontal ruler aesthetic comparing all 14 models' C++ line counts!
    code14 = [
        ("SenseNova", "SenseNova 6.9", 298, True),
        ("Kimi", "Kimi K3.1", 346, False),
        ("DeepSeek", "DeepSeek V4.1", 645, False),
        ("MiMo", "MiMo v2.6", 695, False),
        ("豆包", "豆包 Seed", 697, False),
        ("Fable", "Claude Fable 5.2", 814, False),
        ("GLM", "GLM 5.3", 912, False),
        ("Qwen", "千问 Qwen4", 920, False),
        ("Opus", "Claude Opus 5.5", 1420, False),
        ("Grok", "Grok 4.7", 1500, False),
        ("Astra", "GPT-6.2 Astra", 1624, False),
        ("Hydrogen", "Gemini Hydrogen", 1834, False),
        ("Sol", "GPT-6.2 Sol", 2033, False),
        ("Carbon", "Gemini Carbon", 2057, False),
    ]
    rows_code = "".join(
        f"""<div class="crow {'sn' if hi else ''}" id="cr_{i}">
          <div class="cname"><img src="{avs[k]}"><span>{lbl}</span></div>
          <div class="ctrk"><div class="cbar" id="cb_{i}" style="width:{ln/2057*100:.2f}%"></div></div>
          <div class="cval num">{ln:,} 行{'  ★ 全场最短' if hi else ''}</div>
        </div>"""
        for i, (k, lbl, ln, hi) in enumerate(code14)
    )
    cards.append({
        "name": "card_code_lines_v2",
        "dur": 15.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="chdr">
              <span class="cpill">C++ 源码体量横评</span>
              <span class="ctitle">14 位选手交卷代码行数（仅 Carbon 的 1/7，全场最短）</span>
            </div>
            <div class="clist">{rows_code}</div>
            """,
            """
            .chdr { position:absolute; left:88px; top:38px; display:flex; align-items:center; gap:20px; }
            .cpill { background:#FACC15; color:#0F172A; font-size:20px; font-weight:900; padding:6px 16px; border-radius:8px; }
            .ctitle { font-size:38px; font-weight:900; color:#FFFFFF; }
            .clist { position:absolute; left:88px; right:88px; top:112px; display:flex; flex-direction:column; gap:9px; }
            .crow {
              display:grid; grid-template-columns:265px 1fr 270px; align-items:center; gap:18px;
              height:47px; padding:0 16px; border-radius:12px; background:rgba(15,23,42,0.72);
            }
            .crow.sn {
              height:58px; background:linear-gradient(90deg, rgba(190,18,60,0.48), rgba(250,204,21,0.20));
              border:2px solid #FACC15; box-shadow:0 8px 28px rgba(244,63,94,0.35);
            }
            .cname { display:flex; align-items:center; gap:12px; font-size:21px; font-weight:800; color:#F1F5F9; }
            .crow.sn .cname { font-size:24px; color:#FFFFFF; }
            .cname img { width:36px; height:36px; border-radius:50%; }
            .crow.sn .cname img { width:44px; height:44px; border:2px solid #FACC15; }
            .ctrk { height:20px; background:rgba(148,163,184,0.14); border-radius:6px; overflow:hidden; }
            .cbar {
              height:100%; border-radius:6px; transform-origin:left;
              background:repeating-linear-gradient(90deg, #38BDF8 0 10px, #0284C7 10px 12px);
            }
            .crow.sn .cbar { background:linear-gradient(90deg, #F43F5E, #FACC15); height:24px; }
            .cval { font-size:21px; font-weight:800; color:#CBD5E1; }
            .crow.sn .cval { font-size:24px; font-weight:900; color:#FDE047; }
            """,
            """
            for (let i=13; i>=0; i--) {
              const delay = (13 - i) * 0.06;
              const p = easeOut((t - delay) / 0.5);
              document.getElementById("cr_"+i).style.opacity = p;
              document.getElementById("cb_"+i).style.transform = `scaleX(${p})`;
            }
            """,
        ),
    })

    # 9. card_clock_polling_v2 — 48:00 code freeze + rhythmic clock.py polling 56.8 -> 59.8 -> 61:00 submit!
    cards.append({
        "name": "card_clock_polling_v2",
        "dur": 15.5,
        "live_bg": None,
        "html": wrap(
            _top_ruler_html() + f"""
            <div class="freeze-box">
              <div class="fz-stamp">48:00 已写完 v10 定稿（298 行）</div>
              <div class="fz-lock">🔒 后 12 分钟死守规矩：一个分号都不敢改！</div>
              <div class="fz-sub">一边后台跑满 350 局复测，一边每隔几十秒敲一次表：</div>
              <div class="ticks-grid num">
                <div class="tchip" id="tc0">56.8 min<span>还差 3.2m</span></div>
                <div class="tchip" id="tc1">58.8 min<span>忍住别动</span></div>
                <div class="tchip" id="tc2">59.3 min<span>快了快了</span></div>
                <div class="tchip" id="tc3">59.4 min<span>再敲一次</span></div>
                <div class="tchip" id="tc4">59.8 min<span>倒数 12 秒!</span></div>
                <div class="tchip done" id="tc5">61:00 交卷!<span>✓ 安全过线</span></div>
              </div>
            </div>
            <img class="timer-spr" id="tspr" src="{spr_timer}">
            """,
            """
            .freeze-box {
              position:absolute; left:88px; top:148px; width:1140px; height:690px; padding:38px 44px;
              background:rgba(15,23,42,0.92); border-radius:26px; border:2px solid rgba(250,204,21,0.45);
            }
            .fz-stamp { display:inline-block; background:rgba(34,197,94,0.2); border:2px solid #4ADE80; color:#86EFAC; font-size:24px; font-weight:900; padding:8px 20px; border-radius:12px; margin-bottom:20px; }
            .fz-lock { font-size:40px; font-weight:900; color:#FFFFFF; margin-bottom:14px; }
            .fz-sub { font-size:24px; color:#94A3B8; font-weight:700; margin-bottom:34px; }
            .ticks-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:22px; }
            .tchip {
              padding:26px 22px; border-radius:18px; background:#161F33; border:2px solid #334155;
              display:flex; flex-direction:column; gap:8px; align-items:center;
              font-size:38px; font-weight:900; color:#F8FAFC;
            }
            .tchip span { font-size:19px; font-weight:700; color:#94A3B8; }
            .tchip.lit { border-color:#FACC15; background:rgba(250,204,21,0.16); color:#FDE047; }
            .tchip.done.lit { border-color:#4ADE80; background:rgba(34,197,94,0.24); color:#4ADE80; box-shadow:0 0 34px rgba(74,222,128,0.35); }
            .tchip.done.lit span { color:#BBF7D0; }
            .timer-spr {
              position:absolute; right:74px; bottom:155px; height:640px; width:auto;
              filter:drop-shadow(0 0 5px rgba(255,255,255,0.92)) drop-shadow(0 20px 40px rgba(0,0,0,0.75));
            }
            """,
            """
            const cues = [[1.6, 56.8], [2.5, 58.8], [3.3, 59.3], [4.1, 59.4], [4.9, 59.8], [6.0, 61.0]];
            let curM = 48.0;
            cues.forEach(([ct, mv], idx) => {
              const el = document.getElementById("tc" + idx);
              const on = t >= ct;
              if (on) curM = mv;
              el.classList.toggle("lit", on);
              const p = backOut((t - ct) / 0.35);
              el.style.opacity = t >= ct - 0.2 ? clamp((t - (ct - 0.2)) / 0.25) : 0.25;
              el.style.transform = on ? `scale(${0.92 + 0.08*p})` : "scale(0.95)";
            });
            setRuler(curM);
            const sp = document.getElementById("tspr");
            sp.style.transform = `translateY(${Math.sin(t*4)*4}px)`;
            """,
        ),
    })

    # 10. card_win_cpu_v2 — 10ms step limit check: 11/13 original timeouts vs ONLY THREE zero-fault models!
    fault_rows = "".join(
        f'<div class="frow"><span>{nm}</span><div class="fbar"><i style="width:{min(100, ms/20*100):.1f}%"></i></div><b class="num">{cnt} 次超时（峰值 {ms:.1f}ms）</b></div>'
        for nm, cnt, ms in [
            ("千问 Qwen4", 39, 18.4),
            ("DeepSeek V4.1", 14, 18.5),
            ("GLM 5.3", 14, 17.2),
            ("Kimi K3.1", 11, 17.3),
            ("Claude Opus 5.5", 9, 16.7),
            ("Grok 4.7", 8, 17.6),
            ("Claude Fable 5.2", 7, 17.2),
        ]
    )
    zero3 = "".join(
        f"""<div class="zcard {'sn' if k=='SenseNova' else ''}" id="zc_{i}">
          <img src="{avs[k]}">
          <div class="zinfo"><b>{nm}</b><span class="num">最慢单步 {ms} · 全场 0 超时 0 崩溃</span></div>
          <div class="zbadge">0 故障</div>
        </div>"""
        for i, (k, nm, ms) in enumerate([
            ("Astra", "GPT-6.2 Astra（榜首）", "5.77 ms"),
            ("Sol", "GPT-6.2 Sol（第 5）", "6.31 ms"),
            ("SenseNova", "SenseNova 6.9 Flash", "1.02 ms（红线 1/10）"),
        ])
    )
    cards.append({
        "name": "card_win_cpu_v2",
        "dur": 22.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="whdr">
              <span class="wpill">Windows 官方裁判 1,664 局体检</span>
              <span class="wtitle">单步 10 毫秒生死线：全场仅有的三位「零超时」选手</span>
            </div>
            <div class="wleft" id="wL">
              <div class="wsec">原赛 13 位中有 11 位因算太深偶发超时（峰值冲上 16~18ms）</div>
              <div class="flist">{fault_rows}</div>
            </div>
            <div class="wright" id="wR">
              <div class="wsec ok">全场唯三「0 超时 · 0 崩溃」俱乐部</div>
              {zero3}
            </div>
            """,
            """
            .whdr { position:absolute; left:84px; top:46px; display:flex; align-items:center; gap:20px; }
            .wpill { background:#38BDF8; color:#0F172A; font-size:20px; font-weight:900; padding:6px 16px; border-radius:8px; }
            .wtitle { font-size:40px; font-weight:900; color:#FFFFFF; }
            .wleft {
              position:absolute; left:84px; top:140px; width:860px; height:700px; padding:32px 34px;
              background:rgba(15,23,42,0.88); border-radius:24px; border:2px solid rgba(239,68,68,0.38);
            }
            .wsec { font-size:24px; font-weight:900; color:#FCA5A5; margin-bottom:26px; }
            .wsec.ok { color:#4ADE80; }
            .flist { display:flex; flex-direction:column; gap:22px; }
            .frow { display:grid; grid-template-columns:185px 1fr 265px; align-items:center; gap:14px; font-size:20px; font-weight:700; }
            .fbar { height:16px; background:#1E293B; border-radius:999px; position:relative; overflow:hidden; }
            .fbar::after { content:""; position:absolute; left:50%; top:0; bottom:0; width:3px; background:#FACC15; }
            .fbar i { display:block; height:100%; background:linear-gradient(90deg,#F97316,#EF4444); border-radius:999px; }
            .frow b { color:#FCA5A5; text-align:right; font-size:19px; }
            .wright {
              position:absolute; right:84px; top:140px; width:850px; height:700px; padding:32px 34px;
              background:rgba(15,23,42,0.92); border-radius:24px; border:2px solid rgba(74,222,128,0.6);
              display:flex; flex-direction:column; gap:22px;
            }
            .zcard {
              display:flex; align-items:center; gap:20px; padding:24px 26px; border-radius:20px;
              background:rgba(30,41,59,0.8); border:1.5px solid rgba(74,222,128,0.4);
            }
            .zcard.sn {
              background:linear-gradient(135deg, rgba(190,18,60,0.42), rgba(20,83,45,0.45));
              border:2.5px solid #FACC15; box-shadow:0 14px 40px rgba(250,204,21,0.22);
            }
            .zcard img { width:80px; height:80px; border-radius:50%; border:2px solid #4ADE80; }
            .zcard.sn img { border-color:#FACC15; width:88px; height:88px; }
            .zinfo { flex:1; display:flex; flex-direction:column; gap:8px; }
            .zinfo b { font-size:28px; color:#FFFFFF; }
            .zinfo span { font-size:21px; color:#BBF7D0; font-weight:700; }
            .zcard.sn .zinfo span { color:#FDE047; font-size:23px; font-weight:900; }
            .zbadge { background:#22C55E; color:#052E16; font-size:21px; font-weight:900; padding:8px 18px; border-radius:999px; }
            """,
            """
            document.getElementById("wL").style.opacity = easeOut(t / 0.5);
            const pr = easeOut((t - 6.2) / 0.5);
            document.getElementById("wR").style.opacity = Math.max(0.18, pr);
            for (let i=0; i<3; i++) {
              const el = document.getElementById("zc_"+i);
              const q = backOut((t - 6.5 - i*0.35) / 0.45);
              el.style.opacity = clamp((t - 6.5 - i*0.35) / 0.3);
              el.style.transform = `translateX(${(1-q)*45}px)`;
            }
            """,
        ),
    })

    # 11. card_kimi_anatomy_v2 — Original EP11 Playstyle Fingerprint Radar + FFA +93.8 surge anatomy
    cards.append({
        "name": "card_kimi_anatomy_v2",
        "dur": 24.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="ahdr">
              <span class="apill">源码拆解 & 打法指纹</span>
              <span class="atitle">为什么 298 行单挑吃亏，一进四人混战却暴涨 +93.8 分连赢三强？</span>
            </div>
            <div class="aleft" id="aL">
              <div class="asec">前排单挑好手在四人乱战的三大破绽</div>
              <div class="aitem">
                <img src="{avs['Hydrogen']}">
                <div><b>#6 Hydrogen（混战 44-46 负于 SenseNova）</b><span>单挑刀客爱贴脸猛冲抢人头，四人桌前 3 秒极易撞枪口送一血</span></div>
              </div>
              <div class="aitem">
                <img src="{avs['Kimi']}">
                <div><b>#10 Kimi（混战 42-50 负于 SenseNova）</b><span>源码在四人局关掉了防掉坑保护伞，5 米抢先扔镖留出 1 秒空手期</span></div>
              </div>
              <div class="aitem">
                <img src="{avs['DeepSeek']}">
                <div><b>#9 DeepSeek（混战 45-46 惜败 1 局）</b><span>单步 18.5ms 算力吃紧，乱战交镖后空手窗口容易被第三者冷枪收割</span></div>
              </div>
            </div>

            <div class="aright" id="aR">
              <div class="radar-head">
                <img src="{avs['SenseNova']}">
                <div>
                  <b>SenseNova 打法指纹</b>
                  <span>四人混战 -59.0 · 杀进全榜前十！</span>
                </div>
              </div>
              <svg viewBox="0 0 420 330" class="rsvg">
                <polygon points="210,35 345,105 345,235 210,305 75,235 75,105" fill="rgba(148,163,184,0.08)" stroke="#475569" stroke-width="2"/>
                <polygon points="210,80 300,128 300,212 210,260 120,212 120,128" fill="none" stroke="#334155" stroke-width="1.5"/>
                <polygon id="rpoly" points="210,42 336,110 318,224 210,255 135,205 105,120" fill="rgba(244,63,94,0.34)" stroke="#FACC15" stroke-width="4"/>
                <text x="210" y="22" fill="#FDE047" font-size="19" font-weight="900" text-anchor="middle">躲坑保命 MAX</text>
                <text x="360" y="102" fill="#FDE047" font-size="18" font-weight="900" text-anchor="start">捏镖格挡</text>
                <text x="358" y="246" fill="#FDE047" font-size="18" font-weight="900" text-anchor="start">0.75× 冷枪</text>
                <text x="210" y="326" fill="#CBD5E1" font-size="17" font-weight="700" text-anchor="middle">零超时稳定度</text>
                <text x="62" y="246" fill="#94A3B8" font-size="17" font-weight="700" text-anchor="end">先手抢攻(低)</text>
                <text x="62" y="102" fill="#94A3B8" font-size="17" font-weight="700" text-anchor="end">贴脸莽冲(低)</text>
              </svg>
              <div class="afoot">别人扔空变三方活靶 → 她死捏飞镖专抓空手窗口！</div>
            </div>
            """,
            """
            .ahdr { position:absolute; left:80px; top:44px; display:flex; align-items:center; gap:18px; }
            .apill { background:#F43F5E; color:#FFF; font-size:20px; font-weight:900; padding:6px 16px; border-radius:8px; }
            .atitle { font-size:36px; font-weight:900; color:#FFFFFF; }
            .aleft {
              position:absolute; left:80px; top:136px; width:960px; height:710px; padding:32px 34px;
              background:rgba(15,23,42,0.9); border-radius:24px; border:2px solid rgba(148,163,184,0.28);
              display:flex; flex-direction:column; justify-content:space-between;
            }
            .asec { font-size:26px; font-weight:900; color:#7DD3FC; }
            .aitem { display:flex; align-items:center; gap:20px; padding:20px 22px; border-radius:18px; background:rgba(30,41,59,0.75); }
            .aitem img { width:76px; height:76px; border-radius:50%; }
            .aitem b { display:block; font-size:24px; color:#FFFFFF; margin-bottom:6px; }
            .aitem span { display:block; font-size:20px; color:#CBD5E1; line-height:1.4; }
            .aright {
              position:absolute; right:80px; top:136px; width:755px; height:710px; padding:30px 34px;
              background:linear-gradient(155deg, rgba(136,19,55,0.34), rgba(15,23,42,0.94));
              border-radius:24px; border:2.5px solid #FACC15; display:flex; flex-direction:column; justify-content:space-between;
            }
            .radar-head { display:flex; align-items:center; gap:18px; }
            .radar-head img { width:76px; height:76px; border-radius:50%; border:2px solid #FACC15; }
            .radar-head b { display:block; font-size:28px; color:#FFFFFF; }
            .radar-head span { display:block; font-size:21px; font-weight:800; color:#FDE047; margin-top:4px; }
            .rsvg { width:100%; height:430px; overflow:visible; }
            .afoot { font-size:23px; font-weight:900; color:#FFE4E6; text-align:center; background:rgba(244,63,94,0.22); padding:14px; border-radius:14px; }
            """,
            """
            const p1 = easeOut(t / 0.55);
            document.getElementById("aL").style.opacity = p1;
            const p2 = easeOut((t - 8.2) / 0.6);
            const aR = document.getElementById("aR");
            aR.style.opacity = Math.max(0.22, p2);
            document.getElementById("rpoly").style.transformOrigin = "210px 170px";
            document.getElementById("rpoly").style.transform = `scale(${0.2 + 0.8*p2})`;
            """,
        ),
    })

    # 12. card_leaderboard_14_v2 — Original EP11 40:00 Centered 0-Axis 14-Model Bidirectional Elo Table!
    lb14 = [
        (1, "Astra", "GPT-6.2 Astra", 306.1, 345.2, 267.1, ""),
        (2, "Fable", "Claude Fable 5.2", 132.0, 140.0, 124.0, ""),
        (3, "Opus", "Claude Opus 5.5", 76.3, 82.3, 70.3, ""),
        (4, "Carbon", "Gemini 4 Carbon", 51.0, 36.7, 65.3, ""),
        (5, "Sol", "GPT-6.2 Sol", 33.1, 81.5, -15.3, ""),
        (6, "Hydrogen", "Gemini 4 Hydrogen", 29.9, 51.1, 8.6, ""),
        (7, "Grok", "Grok 4.7", -0.9, 4.6, -6.4, ""),
        (8, "GLM", "GLM 5.3", -9.4, 16.9, -35.8, ""),
        (9, "DeepSeek", "DeepSeek V4.1", -30.0, -33.7, -26.3, ""),
        (10, "Kimi", "Kimi K3.1 Pro", -83.5, -84.1, -83.0, ""),
        (11, "Qwen", "千问 Qwen4-Max", -87.1, -98.0, -76.1, ""),
        (12, "SenseNova", "SenseNova 6.9 Flash", -105.9, -152.8, -59.0, "第 10!"),
        (13, "MiMo", "MiMo v2.6 Pro", -166.6, -212.2, -121.0, ""),
        (14, "豆包", "豆包 Seed", -250.7, -330.3, -171.2, ""),
    ]
    lb_rows_html = ""
    for rnk, k, nm, ov, d1, f4, pill in lb14:
        is_sn = (k == "SenseNova")
        pos = ov >= 0
        w_pct = min(48.0, abs(ov) / 340.0 * 48.0)
        bar_style = f"left:50%; width:{w_pct:.2f}%" if pos else f"right:50%; width:{w_pct:.2f}%"
        s_ov = f"+{ov:.1f}" if ov > 0 else f"{ov:.1f}"
        s_d1 = f"+{d1:.1f}" if d1 > 0 else f"{d1:.1f}"
        s_f4 = f"+{f4:.1f}" if f4 > 0 else f"{f4:.1f}"
        pill_html = f'<em class="f10" id="f10pill">{pill}</em>' if pill else ""
        lb_rows_html += f"""
        <div class="lrow {'sn' if is_sn else ''}" id="lr_{rnk}">
          <div class="lrk num">{rnk}</div>
          <div class="lnm"><img src="{avs[k]}"><span>{nm}</span></div>
          <div class="lov num {'pos' if pos else 'neg'}">{s_ov}</div>
          <div class="laxis">
            <div class="zero-line"></div>
            <div class="lbar {'pos' if pos else 'neg'} {'snb' if is_sn else ''}" id="lb_{rnk}" style="{bar_style}"></div>
          </div>
          <div class="lsub num">{s_d1}</div>
          <div class="lsub num {'snf' if is_sn else ''}">{pill_html}{s_f4}</div>
        </div>
        """
    cards.append({
        "name": "card_leaderboard_14_v2",
        "dur": 31.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="lhdr">
              <div class="lt-left">14 模型个人实力总榜</div>
              <div class="lt-note">13 位原赛均值 = 0 &nbsp;·&nbsp; 高 100 分 ≈ 六四开 &nbsp;·&nbsp; 高 400 分 ≈ 十比一</div>
            </div>
            <div class="lcols">
              <div>#</div><div style="text-align:left;padding-left:8px">模型</div><div>综合实力</div><div style="text-align:center">-300 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 0 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; +300</div><div>单挑</div><div>四人局</div>
            </div>
            <div class="ltable">{lb_rows_html}</div>
            """,
            """
            .lhdr {
              position:absolute; left:78px; right:78px; top:20px; height:44px;
              display:flex; align-items:baseline; justify-content:space-between; border-bottom:1px solid rgba(148,163,184,0.25);
            }
            .lt-left { font-size:32px; font-weight:900; color:#FFFFFF; white-space:nowrap; }
            .lt-note { font-size:19px; font-weight:700; color:#FDE047; white-space:nowrap; }
            .lcols {
              position:absolute; left:78px; right:78px; top:68px; height:26px; padding:0 14px;
              display:grid; grid-template-columns:54px 310px 120px 560px 130px 185px; align-items:center;
              font-size:17px; font-weight:800; color:#94A3B8; text-align:right;
            }
            .lcols > div:first-child { text-align:center; }
            .lcols > div:nth-child(3) { padding-right:18px; }
            .ltable { position:absolute; left:78px; right:78px; top:98px; display:flex; flex-direction:column; gap:5px; }
            .lrow {
              display:grid; grid-template-columns:54px 310px 120px 560px 130px 185px; align-items:center;
              height:50px; padding:0 14px; border-radius:11px; background:rgba(15,23,42,0.70);
            }
            .lrow.sn {
              height:60px; background:linear-gradient(90deg, rgba(190,18,60,0.52), rgba(250,204,21,0.18));
              border:2.5px solid #FACC15; box-shadow:0 8px 30px rgba(244,63,94,0.38);
            }
            .lrk { font-size:21px; font-weight:900; color:#94A3B8; text-align:center; }
            .lrow.sn .lrk { color:#FDE047; font-size:24px; }
            .lnm { display:flex; align-items:center; gap:12px; font-size:21px; font-weight:800; color:#F1F5F9; }
            .lnm img { width:36px; height:36px; border-radius:50%; }
            .lrow.sn .lnm img { width:44px; height:44px; border:2px solid #FACC15; }
            .lov { font-size:22px; font-weight:900; text-align:right; padding-right:18px; }
            .lov.pos { color:#4ADE80; }
            .lov.neg { color:#F87171; }
            .lrow.sn .lov { color:#FDE047; font-size:25px; }
            .laxis { position:relative; height:22px; background:rgba(148,163,184,0.08); border-radius:5px; }
            .zero-line { position:absolute; left:50%; top:-4px; bottom:-4px; width:2px; background:rgba(226,232,240,0.55); }
            .lbar { position:absolute; top:3px; bottom:3px; border-radius:4px; }
            .lbar.pos { background:linear-gradient(90deg,#10B981,#4ADE80); transform-origin:left; }
            .lbar.neg { background:linear-gradient(270deg,#EF4444,#991B1B); transform-origin:right; }
            .lbar.snb { background:linear-gradient(270deg,#FACC15,#F43F5E); top:1px; bottom:1px; }
            .lsub { font-size:20px; font-weight:700; color:#CBD5E1; text-align:right; }
            .lsub.snf { color:#FDE047; font-size:23px; font-weight:900; }
            .f10 {
              font-style:normal; background:#FACC15; color:#0F172A; font-size:16px; font-weight:900;
              padding:2px 9px; border-radius:6px; margin-right:8px; vertical-align:middle;
            }
            """,
            """
            for (let r=1; r<=14; r++) {
              const p = easeOut((t - r*0.05) / 0.55);
              document.getElementById("lr_"+r).style.opacity = p;
              document.getElementById("lb_"+r).style.transform = `scaleX(${p})`;
            }
            const snRow = document.getElementById("lr_12");
            if (t >= 7.0) {
              const pulse = 1 + 0.012 * Math.sin((t - 7.0) * 4.0);
              snRow.style.transform = `scale(${pulse})`;
            }
            """,
        ),
    })

    # 13. card_ending_ep14_v2 — Warm sunset horizon + frameless fullbody SenseNova holding boomerang + EP14 Elevator teaser
    cards.append({
        "name": "card_ending_ep14_v2",
        "dur": 24.0,
        "live_bg": None,
        "html": wrap(
            f"""
            <div class="sunset-bg"></div>
            <div class="left-outro" id="lo">
              <div class="nxt-kicker">NEXT CHALLENGE · 下期踢馆预告</div>
              <div class="nxt-title smiley">第 14 集《电梯埋雷》</div>
              <div class="nxt-sub">不拼手速改拼心眼 —— 纯 Python 代码审计大战</div>
              <div class="nxt-cards">
                <div class="nc"><b>8 份</b><span>匿名工程代码</span></div>
                <div class="nc"><b>35 颗</b><span>隐蔽调度暗雷</span></div>
                <div class="nc"><b>120 个</b><span>写字楼压力场景</span></div>
              </div>
              <div class="repo-box">
                <div class="rp-line">★ 本期 298 行源码 & 1,664 局完整复现仓库：<b>github.com/yocolus/sensenova-ai-arena</b></div>
                <div class="rp-sub">致谢开源赛场与渲染器：@喵了个猫了个咪了个猫（MIT） · 角色设计参考：小叶子XIYZ · BGM/SFX：Mixkit</div>
              </div>
            </div>
            <img class="end-char" id="ec" src="{full_boom}">
            """,
            """
            .sunset-bg {
              position:absolute; inset:0;
              background:
                radial-gradient(circle at 76% 42%, rgba(251,146,60,0.32) 0%, rgba(225,29,72,0.18) 38%, transparent 70%),
                linear-gradient(135deg, #0F172A 0%, #1E132A 48%, #2E1226 100%);
            }
            .left-outro { position:absolute; left:104px; top:128px; width:1060px; z-index:4; }
            .nxt-kicker { font-size:22px; font-weight:900; color:#FACC15; letter-spacing:2.5px; margin-bottom:14px; }
            .nxt-title { font-size:112px; color:#FFFFFF; line-height:1.08; margin-bottom:16px; text-shadow:0 10px 28px rgba(0,0,0,0.6); }
            .nxt-sub { font-size:34px; font-weight:800; color:#FDA4AF; margin-bottom:38px; }
            .nxt-cards { display:grid; grid-template-columns:repeat(3,1fr); gap:22px; margin-bottom:44px; width:920px; }
            .nc {
              padding:24px 22px; border-radius:20px; background:rgba(15,23,42,0.76);
              border:2px solid rgba(250,204,21,0.45); display:flex; flex-direction:column; gap:6px;
            }
            .nc b { font-size:48px; font-weight:900; color:#FDE047; }
            .nc span { font-size:22px; font-weight:700; color:#E2E8F0; }
            .repo-box { padding-top:22px; border-top:1px solid rgba(255,255,255,0.16); width:960px; }
            .rp-line { font-size:22px; color:#F1F5F9; font-weight:700; margin-bottom:8px; }
            .rp-line b { color:#38BDF8; }
            .rp-sub { font-size:17px; color:#94A3B8; font-weight:600; }
            .end-char {
              position:absolute; right:76px; bottom:52px; height:930px; width:auto; z-index:5;
              filter:drop-shadow(0 0 6px rgba(255,255,255,0.94)) drop-shadow(0 24px 48px rgba(0,0,0,0.75));
            }
            """,
            """
            const p = easeOut(t / 0.6);
            document.getElementById("lo").style.opacity = p;
            document.getElementById("lo").style.transform = `translateY(${(1-p)*28}px)`;
            const ec = document.getElementById("ec");
            const pe = backOut((t - 0.1) / 0.6);
            ec.style.opacity = clamp(t / 0.45);
            ec.style.transform = `translateX(${(1-pe)*70}px) translateY(${Math.sin(t*2.2)*5}px)`;
            """,
            cls="",
        ),
    })

    return cards


def main() -> None:
    from playwright.sync_api import sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-test", action="store_true")
    ap.add_argument("--only", nargs="*")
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
                    print(f"DRY-OK: {name} ({dur_s:.1f}s, live_bg={live_bg})")
                    continue

                out_mp4 = OUT_DIR / f"{name}.mp4"
                n_frames = int(round(dur_s * FPS))
                bg_mp4 = (RENDERS_DIR / f"{live_bg}.mp4") if live_bg else None

                common_enc = [
                    "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "30000",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart",
                ]

                if bg_mp4 is not None and bg_mp4.is_file():
                    fx_chain = f",{bg_fx}" if bg_fx else ""
                    seek_args = ["-ss", f"{bg_ss:.2f}"] if bg_ss > 0 else []
                    bg_dur = float(subprocess.check_output([
                        "ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(bg_mp4),
                    ], text=True).strip())
                    if bg_ss + dur_s > bg_dur + 0.15:
                        raise RuntimeError(f"禁止背景循环 ({name}): {bg_mp4.name} {bg_dur:.2f}s < {bg_ss + dur_s:.2f}s")
                    cmd = [
                        "ffmpeg", "-y", "-v", "error",
                        *seek_args, "-i", str(bg_mp4),
                        "-f", "image2pipe", "-vcodec", "png", "-framerate", str(FPS), "-i", "-",
                        "-filter_complex",
                        f"[0:v]scale=1920:1080,fps={FPS}{fx_chain}[bg];"
                        f"[bg][1:v]overlay=0:0:shortest=1,scale=1920:1080:out_range=tv:out_color_matrix=bt709,format=yuv420p[v]",
                        "-map", "[v]", "-t", f"{dur_s:.3f}",
                        *common_enc, str(out_mp4),
                    ]
                    shot_kwargs = {"type": "png", "omit_background": True}
                else:
                    cmd = [
                        "ffmpeg", "-y", "-v", "error",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-vf", "scale=1920:1080:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1",
                        "-t", f"{dur_s:.3f}",
                        *common_enc, str(out_mp4),
                    ]
                    shot_kwargs = {"type": "jpeg", "quality": 94}

                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                assert proc.stdin is not None
                try:
                    for fi in range(n_frames):
                        pg.evaluate(f"window.renderAt({fi / float(FPS):.4f})")
                        proc.stdin.write(pg.screenshot(**shot_kwargs))
                finally:
                    proc.stdin.close()
                rc = proc.wait()
                if rc != 0 or errs:
                    raise RuntimeError(f"Failed {name} rc={rc} errs={errs}")
                print(f"✅ Rendered {out_mp4.name} ({dur_s:.1f}s, {n_frames}f)", flush=True)
            finally:
                pg.close()
        br.close()


if __name__ == "__main__":
    main()
