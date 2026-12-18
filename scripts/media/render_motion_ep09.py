#!/usr/bin/env python3
"""第 9 集《造桥大赛》1080p 30fps Playwright HTML/CSS/JS 动效引擎。

将 EP09 全部 21 组 [动效数据] / [终端实录] / [华丽登场PV] 场景渲染为确定性、零掉帧的
1920×1080 30fps MP4（输出至 video_ep09/cards_rendered/<card_id>.mp4），供粗剪合成器直接叠加。
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "video_ep09" / "cards_rendered"
ORIGIN = "http://motion.local"

# Map character names to local avatar files
AVATAR_MAP = {
    "Sol": "art/guest_expressions/Sol/头像_圆.png",
    "Opus": "art/guest_expressions/Opus/头像.png",
    "Astra": "art/guest_expressions/Astra/头像_圆.png",
    "Gemini": "art/guest_expressions/Gemini/头像.png",
    "Grok": "art/guest_expressions/Grok/头像.png",
    "Kimi": "art/guest_expressions/Kimi/头像.png",
    "混元": "art/guest_expressions/混元/头像_圆.png",
    "豆包": "art/guest_expressions/豆包/常态.png",
    "DeepSeek": "art/guest_expressions/DeepSeek/头像.png",
    "Qwen": "art/guest_expressions/Qwen/头像.png",
    "GLM": "art/guest_expressions/GLM/头像.png",
    "MiMo": "art/guest_expressions/MiMo/头像.png",
    "SenseNova": "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_方.png",
    "SenseNovaPortrait": "art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova.png",
    "SenseNovaVoxel": "art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png",
}

# Scene duration (seconds) generously covers consecutive lines sharing each card
SCENES: list[tuple[str, float]] = [
    ("card_sensenova_debut", 8.0),
    ("card_ep09_hook", 6.0),
    ("card_astra63", 12.0),
    ("card_closed_source_bubble", 14.0),
    ("card_client_errors_free", 13.0),
    ("card_rule_date", 8.5),
    ("card_panic1_1714", 8.5),
    ("card_dual_clock_1", 10.0),
    ("card_dual_clock_2", 12.0),
    ("card_notes_bug", 9.0),
    ("card_dual_clock_3", 8.5),
    ("card_total_39m42s", 8.0),
    ("card_l7_grid_main", 8.5),
    ("card_l7_grid_overtime", 7.5),
    ("card_leaderboard_main_10", 13.0),
    ("card_price_easter_egg", 14.0),
    ("card_overtime_clock_3x", 12.0),
    ("card_overtime_4level_delta", 11.0),
    ("card_opus_stress_compare", 8.0),
    ("card_leaderboard_overtime_6", 14.0),
    ("card_ep11_teaser", 11.0),
    ("card_l6_jump_brainwave", 11.0),
    ("card_all10_level_matrix", 14.0),
]

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden;
    background: #0E0B16; color: #F8FAFC;
    font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  #stage {
    position: relative; width: 1920px; height: 1080px; overflow: hidden;
    background: radial-gradient(circle at 20% 18%, #261439 0%, #120E1D 52%, #0B0913 100%);
  }
  .bg-grid {
    position: absolute; inset: 0; pointer-events: none; opacity: 0.14;
    background-image:
      linear-gradient(rgba(196,30,68,0.35) 1px, transparent 1px),
      linear-gradient(90deg, rgba(139,92,246,0.28) 1px, transparent 1px);
    background-size: 64px 64px;
  }
  .glow-a, .glow-b {
    position: absolute; border-radius: 50%; filter: blur(95px); pointer-events: none;
  }
  .glow-a { width: 680px; height: 680px; left: -120px; top: -160px; background: rgba(196,30,68,0.24); }
  .glow-b { width: 760px; height: 760px; right: -160px; bottom: -220px; background: rgba(109,40,217,0.26); }

  .topbar {
    position: absolute; left: 72px; right: 72px; top: 48px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .pill {
    display: inline-flex; align-items: center; gap: 10px;
    padding: 10px 26px; border-radius: 999px; font-size: 24px; font-weight: 800;
    background: linear-gradient(135deg, #C41E44, #9333EA); color: #fff;
    box-shadow: 0 8px 26px rgba(196,30,68,0.38); letter-spacing: 1px;
  }
  .source-tag {
    font-size: 22px; color: #94A3B8; font-weight: 600; letter-spacing: 0.5px;
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.12);
    padding: 8px 20px; border-radius: 999px;
  }
  .title-block {
    position: absolute; left: 72px; right: 72px; top: 112px;
  }
  .title-main {
    font-size: 52px; font-weight: 900; letter-spacing: -0.5px; color: #FFFFFF;
    text-shadow: 0 6px 24px rgba(0,0,0,0.45);
  }
  .title-sub {
    margin-top: 8px; font-size: 26px; font-weight: 500; color: #CBD5E1;
  }
  .panel {
    background: rgba(24, 19, 39, 0.84);
    border: 1.5px solid rgba(148, 163, 184, 0.22);
    border-radius: 26px;
    box-shadow: 0 22px 54px rgba(0, 0, 0, 0.45);
  }
  .avatar-circ {
    border-radius: 50%; object-fit: cover; object-position: center top;
    background: #1E1833; border: 3px solid rgba(255,255,255,0.28);
    flex-shrink: 0;
  }
  .stamp {
    position: absolute; font-weight: 900; padding: 14px 36px; border-radius: 16px;
    border: 6px solid; text-transform: uppercase; letter-spacing: 3px;
    box-shadow: 0 14px 40px rgba(0,0,0,0.55); pointer-events: none;
  }
  .mono {
    font-family: "SF Mono", "Menlo", "Monaco", "Consolas", monospace;
  }
</style>
</head>
<body>
<div id="stage"></div>
<script>
const A = (key) => (window.IMG_DATA && window.IMG_DATA[key]) ? window.IMG_DATA[key] : `/asset/${encodeURIComponent(key)}`;
const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
const prog = (t, t0, dur) => clamp((t - t0) / Math.max(1e-4, dur), 0, 1);
const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
const easeInOut = (x) => { x = clamp(x); return x < 0.5 ? 4*x*x*x : 1 - Math.pow(-2*x+2, 3)/2; };
const easeBack = (x) => {
  x = clamp(x);
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};
const lerp = (a, b, k) => a + (b - a) * k;

function shell(badge, title, sub, bodyHtml, extraStyle="") {
  return `
    <div class="bg-grid"></div>
    <div class="glow-a"></div>
    <div class="glow-b"></div>
    <div class="topbar">
      <div class="pill">${badge}</div>
      <div class="source-tag">EP09 《造桥大赛》 · 商汤日日新 SenseNova 6.9 Flash</div>
    </div>
    <div class="title-block">
      <div class="title-main">${title}</div>
      <div class="title-sub">${sub}</div>
    </div>
    ${bodyHtml}
    ${extraStyle}
  `;
}

// =========================================================================
// 1. GRAND DEBUT PV (6s Cinema Spotlight Showcase for Nova-chan!)
// =========================================================================
function renderDebutPV(t) {
  const bgPulse = 0.24 + 0.08 * Math.sin(t * 2.4);
  // Camera pan: 0..1.8s dramatic close-up on face + crimson ∞ clip + raccoon ears -> 1.8..4.4s smooth pullout to full portrait
  const pull = easeInOut(prog(t, 1.5, 2.7));
  const breath = Math.sin(t * 2.2) * 4;
  const scale = lerp(1.52, 1.0, pull);
  const tx = lerp(-190, 0, pull);
  const ty = lerp(110, 0, pull) + breath;

  const beamX = lerp(-420, 140, easeOut(prog(t, 0.0, 1.4)));
  const cardIn = easeBack(prog(t, 0.7, 0.75));
  const titleIn = easeOut(prog(t, 1.0, 0.65));
  const pills = [
    { icon: "∞", k: "视觉识别锚点", v: "商汤主题绯红 ∞ 发卡 · 深紫渐红挑染 · 浣熊圆绒耳尾", t0: 2.0 },
    { icon: "LAB", k: "科研 × 校园穿搭", v: "敞穿红袖科研白大褂 · 荷叶肩白衬衫红领带 · 高腰背带短裤", t0: 2.6 },
    { icon: "⚡", k: "本次踢馆规格", v: "2026-12-14 发布 · 小浣熊客户端限时免费 · 原装 Linux 实测", t0: 3.2 },
  ];
  const pillsHtml = pills.map((p) => {
    const k = easeOut(prog(t, p.t0, 0.55));
    const sx = lerp(-60, 0, k);
    const fsz = p.icon.length > 2 ? 17 : 28;
    return `
      <div style="opacity:${k}; transform:translateX(${sx}px); display:flex; align-items:center; gap:18px;
        background:rgba(20,15,34,0.82); border:1.5px solid rgba(196,30,68,0.45); border-left:6px solid #F5C451;
        border-radius:18px; padding:18px 24px; margin-bottom:18px; box-shadow:0 12px 30px rgba(0,0,0,0.4);">
        <div style="width:52px;height:52px;border-radius:14px;background:linear-gradient(135deg,#C41E44,#6D28D9);
          display:flex;align-items:center;justify-content:center;font-size:${fsz}px;font-weight:900;color:#FFF;flex-shrink:0;">${p.icon}</div>
        <div>
          <div style="font-size:22px;font-weight:800;color:#F5C451;">${p.k}</div>
          <div style="font-size:22px;color:#E2E8F0;margin-top:4px;">${p.v}</div>
        </div>
      </div>`;
  }).join("");

  // Decorative particles
  let sparks = "";
  for (let i = 0; i < 18; i++) {
    const px = ((i * 137) % 1860) + 30;
    const py = 1080 - (((i * 97 + t * (55 + (i % 5) * 18)) % 1120));
    const sz = 4 + (i % 4) * 3;
    const col = i % 2 === 0 ? "rgba(245,196,81,0.75)" : "rgba(244,63,94,0.72)";
    sparks += `<div style="position:absolute;left:${px}px;top:${py}px;width:${sz}px;height:${sz}px;border-radius:50%;background:${col};box-shadow:0 0 14px ${col};"></div>`;
  }

  // Callout tag pointing to ∞ hair clip during close-up phase
  const calloutAlpha = easeOut(prog(t, 0.35, 0.45)) * (1 - easeOut(prog(t, 2.2, 0.55)));
  const calloutHtml = `
    <div style="position:absolute; right:120px; top:165px; opacity:${calloutAlpha};
      background:rgba(15,12,24,0.88); border:2px solid #F5C451; border-radius:18px; padding:16px 26px;
      box-shadow:0 14px 40px rgba(0,0,0,0.6);">
      <div style="font-size:20px;color:#F5C451;font-weight:800;letter-spacing:2px;">DESIGN HIGHLIGHT</div>
      <div style="font-size:30px;font-weight:900;color:#FFF;margin-top:4px;">绯红 ∞ 发卡 · 浣熊圆耳</div>
    </div>`;

  return `
    <div style="position:absolute;inset:0;background:radial-gradient(circle at 72% 44%, rgba(196,30,68,${bgPulse}), rgba(46,16,74,0.88) 48%, #0B0814 100%);"></div>
    <div class="bg-grid" style="opacity:0.18;"></div>
    <div style="position:absolute;left:${beamX}px;top:-220px;width:540px;height:1600px;
      background:linear-gradient(180deg, rgba(245,196,81,0.20), rgba(196,30,68,0.12), transparent);
      transform:rotate(18deg);pointer-events:none;"></div>
    <div style="position:absolute;right:180px;top:-160px;width:420px;height:1500px;
      background:linear-gradient(180deg, rgba(168,85,247,0.22), rgba(196,30,68,0.10), transparent);
      transform:rotate(-14deg);pointer-events:none;"></div>
    ${sparks}

    <!-- Massive watermark typography -->
    <div style="position:absolute;left:64px;top:36px;font-size:168px;font-weight:900;letter-spacing:10px;
      color:rgba(255,255,255,0.045);white-space:nowrap;pointer-events:none;">SENSENOVA 6.9</div>

    <!-- Right Hero Portrait with cinematic parallax pull-back -->
    <div style="position:absolute;right:40px;bottom:0;width:1180px;height:1050px;display:flex;align-items:flex-end;justify-content:center;pointer-events:none;">
      <img src="${A('SenseNovaPortrait')}" style="height:1000px;width:auto;
        transform:translate(${tx}px, ${ty}px) scale(${scale}); transform-origin:66% 16%;
        filter:drop-shadow(0 20px 55px rgba(196,30,68,0.45));" />
    </div>
    ${calloutHtml}

    <!-- Left Hero Title & Spec Stack -->
    <div style="position:absolute;left:78px;top:110px;width:820px;opacity:${clamp(cardIn)};transform:translateY(${lerp(45,0,clamp(cardIn))}px);">
      <div style="display:inline-flex;align-items:center;gap:12px;padding:10px 26px;border-radius:999px;
        background:linear-gradient(90deg,#C41E44,#E11D48);font-size:24px;font-weight:900;letter-spacing:2px;
        box-shadow:0 10px 30px rgba(196,30,68,0.5);">★ 全新原创造型 · 华丽登场</div>
      <div style="margin-top:26px;font-size:74px;font-weight:900;line-height:1.12;opacity:${titleIn};
        background:linear-gradient(90deg,#FFFFFF 0%,#FDE68A 55%,#FB7185 100%);
        -webkit-background-clip:text;-webkit-text-fill-color:transparent;">商汤日日新<br/>SenseNova 6.9 Flash</div>
      <div style="margin-top:16px;font-size:28px;font-weight:700;color:#E2E8F0;opacity:${titleIn};">
        角色视觉形象：<span style="color:#F5C451;">Nova 娘</span> · 老牌视觉 AI 实验室新面孔
      </div>
      <div style="margin-top:24px;height:5px;width:${lerp(0,480,easeOut(prog(t,1.5,0.7)))}px;
        border-radius:999px;background:linear-gradient(90deg,#C41E44,#F5C451,#9333EA);"></div>
      <div style="margin-top:34px;">${pillsHtml}</div>
    </div>
  `;
}

// =========================================================================
// 2. HOOK TITLE CARD
// =========================================================================
function renderHook(t) {
  const k1 = easeBack(prog(t, 0.0, 0.55));
  const tags = [
    ["正赛用时", "39 分 42 秒", "扔掉 50m18s · 缺考 3 关", "#F43F5E"],
    ["吓交卷次数", "前前后后 6 次", "全程未敲 date 看表", "#F5C451"],
    ["番外高燃逆袭", "32.63 分 · 国产第 1", "砍 75 杆扛住 Opus 5.5", "#10B981"],
  ];
  const cards = tags.map((x, i) => {
    const k = easeBack(prog(t, 0.35 + i * 0.22, 0.5));
    return `
      <div class="panel" style="flex:1;padding:34px;border-top:6px solid ${x[3]};
        opacity:${clamp(k)};transform:translateY(${lerp(50,0,clamp(k))}px);">
        <div style="font-size:24px;color:#94A3B8;font-weight:700;">${x[0]}</div>
        <div style="font-size:50px;font-weight:900;color:${x[3]};margin-top:12px;">${x[1]}</div>
        <div style="font-size:24px;color:#E2E8F0;margin-top:14px;">${x[2]}</div>
      </div>`;
  }).join("");
  return shell(
    "AI 算法对抗大赛 · 踢馆企划 #1",
    `<span style="display:inline-block;transform:scale(${lerp(0.85,1,clamp(k1))});color:#F5C451;">EP09 《造桥大赛》 踢馆实测</span>`,
    "开源赛场来源：@喵了个猫了个咪了个猫（chen-006/meow-ai-arena） · 100% 真实实跑成绩",
    `<div style="position:absolute;left:72px;right:72px;top:310px;display:flex;gap:30px;">${cards}</div>`
  );
}

// =========================================================================
// 3. ASTRA 6.3 "眩晕瘫坐" + "赛博晕车" STAMP
// =========================================================================
function renderAstra63(t) {
  const words = ["眩晕瘫坐", "一轮直出", "离谱到失语", "AI 圈过年", "眩晕瘫坐", "代码手搓", "神仙打架", "眩晕瘫坐"];
  const danmaku = words.map((w, i) => {
    const y = 265 + (i % 4) * 145;
    const x = 1920 - ((t * (170 + (i % 3) * 65) + i * 260) % 2300);
    const sz = i % 2 === 0 ? 40 : 30;
    const op = i % 2 === 0 ? 0.24 : 0.14;
    return `<div style="position:absolute;left:${x}px;top:${y}px;font-size:${sz}px;font-weight:900;color:#F8FAFC;opacity:${op};white-space:nowrap;">${w}</div>`;
  }).join("");

  const demos = [
    ["🎧 听声辨字", "音频直出精准还原", 2.2],
    ["🎨 纯代码手搓《清明上河图》", "单轮前端直出神作", 3.5],
    ["🎢 第一人称 3D 过山车", "看久了全网排队眩晕瘫坐", 4.8],
  ];
  const dHtml = demos.map((d) => {
    const k = easeBack(prog(t, d[2], 0.55));
    return `
      <div class="panel" style="padding:28px 34px;margin-bottom:24px;border-left:6px solid #10B981;
        opacity:${clamp(k)};transform:translateX(${lerp(-70,0,clamp(k))}px);">
        <div style="font-size:34px;font-weight:900;color:#FFF;">${d[0]}</div>
        <div style="font-size:24px;color:#94A3B8;margin-top:8px;">${d[1]}</div>
      </div>`;
  }).join("");

  const stampK = easeBack(prog(t, 6.4, 0.4));
  const shake = t >= 6.4 && t < 6.75 ? Math.sin(t * 75) * 6 : 0;
  const stampHtml = t >= 6.35 ? `
    <div class="stamp" style="right:150px;top:410px;font-size:74px;color:#FB7185;border-color:#FB7185;
      background:rgba(15,12,24,0.88);
      opacity:${clamp(stampK)};transform:rotate(-11deg) scale(${lerp(2.3,1,clamp(stampK))});">
      赛博晕车
    </div>` : "";

  return `
    <div style="position:absolute;inset:0;transform:translate(${shake}px,${shake*0.6}px);">
      ${shell(
        "2026-12-11 · 热点背景",
        "GPT-6.3 Astra 刷屏全网「眩晕瘫坐」",
        "神仙一轮直出看多了？换换口味，拉位新面孔踢个老馆！",
        `${danmaku}
         <div style="position:absolute;left:72px;top:270px;width:960px;">${dHtml}</div>
         <div class="panel" style="position:absolute;right:72px;top:270px;width:760px;height:520px;padding:38px;
           display:flex;flex-direction:column;align-items:center;justify-content:center;border-color:rgba(16,185,129,0.45);">
           <img src="${A('Astra')}" class="avatar-circ" style="width:210px;height:210px;border-color:#10B981;border-width:5px;" />
           <div style="font-size:40px;font-weight:900;margin-top:24px;">GPT-6.3 Astra</div>
           <div style="font-size:26px;color:#34D399;margin-top:10px;">12 月 11 日发布 · 话题霸榜</div>
         </div>
         ${stampHtml}`
      )}
    </div>`;
}

// =========================================================================
// 4. OPEN vs CLOSED SOURCE AVATAR BUBBLES
// =========================================================================
function renderClosedBubble(t) {
  const opens = [
    ["DeepSeek", "DeepSeek V4.1"],
    ["Qwen", "Qwen 4 系列"],
    ["GLM", "GLM 5.3"],
    ["Kimi", "Kimi K3.1"],
    ["MiMo", "MiMo V2.6"],
  ];
  const openHtml = opens.map((o, i) => {
    const k = easeBack(prog(t, 0.3 + i * 0.25, 0.45));
    return `
      <div style="display:flex;flex-direction:column;align-items:center;width:155px;
        opacity:${clamp(k)};transform:scale(${lerp(0.4,1,clamp(k))});">
        <img src="${A(o[0])}" class="avatar-circ" style="width:128px;height:128px;border-color:#38BDF8;border-width:4px;" />
        <div style="font-size:24px;font-weight:800;margin-top:14px;color:#E2E8F0;">${o[0]}</div>
        <div style="font-size:18px;color:#94A3B8;margin-top:4px;">${o[1]}</div>
      </div>`;
  }).join("");

  const zoomR = easeBack(prog(t, 4.4, 0.65));
  const bubbleK = easeBack(prog(t, 5.2, 0.5));

  return shell(
    "EP09 · 国产大模型阵营盘点",
    "国产主力大都开源，留在闭源牌桌上的……",
    "商汤算老牌视觉 AI 大厂，但在大模型圈里一直像个路过的透明人",
    `
    <div style="position:absolute;left:72px;right:72px;top:250px;height:615px;display:flex;gap:36px;">
      <div class="panel" style="flex:1.15;padding:38px;border-color:rgba(56,189,248,0.4);">
        <div style="font-size:34px;font-weight:900;color:#38BDF8;text-align:center;">国产开源主力阵营</div>
        <div style="font-size:22px;color:#94A3B8;text-align:center;margin-top:8px;">开源权重拉满 · 社区讨论度极高</div>
        <div style="display:flex;flex-wrap:wrap;justify-content:center;gap:34px 28px;margin-top:52px;">${openHtml}</div>
      </div>
      <div class="panel" style="flex:0.95;padding:38px;border:2.5px solid #C41E44;position:relative;
        background:radial-gradient(circle at 50% 45%, rgba(196,30,68,0.22), rgba(24,19,39,0.92));
        transform:scale(${lerp(0.96, 1.03, clamp(zoomR))});">
        <div style="font-size:34px;font-weight:900;color:#FB7185;text-align:center;">国产闭源牌桌</div>
        <div style="font-size:22px;color:#CBD5E1;text-align:center;margin-top:8px;">席位寥寥无几</div>
        <div style="display:flex;justify-content:center;gap:56px;margin-top:70px;">
          <div style="display:flex;flex-direction:column;align-items:center;">
            <img src="${A('SenseNova')}" class="avatar-circ" style="width:185px;height:185px;border-color:#F5C451;border-width:6px;box-shadow:0 0 40px rgba(245,196,81,0.45);" />
            <div style="font-size:32px;font-weight:900;color:#FFF;margin-top:18px;">SenseNova</div>
            <div style="font-size:22px;color:#F5C451;margin-top:4px;">商汤日日新 6.9 Flash</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:center;opacity:${lerp(0.55,1,easeOut(prog(t,6.8,0.6)))};">
            <img src="${A('豆包')}" class="avatar-circ" style="width:165px;height:165px;border-color:#EA580C;border-width:5px;margin-top:10px;" />
            <div style="font-size:30px;font-weight:900;color:#FFF;margin-top:18px;">豆包</div>
            <div style="font-size:22px;color:#FB923C;margin-top:4px;">Seed-Evolving</div>
          </div>
        </div>
        <div style="position:absolute;left:50%;bottom:44px;transform:translateX(-50%) scale(${clamp(bubbleK)});
          opacity:${clamp(bubbleK)};background:linear-gradient(90deg,#F5C451,#F97316);color:#111827;
          font-size:34px;font-weight:900;padding:16px 40px;border-radius:999px;white-space:nowrap;
          box-shadow:0 12px 35px rgba(245,196,81,0.45);">
          “数一数二（笑）”
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 5. TERMINAL ERRORS + FREE STAMP
// =========================================================================
function renderClientErrors(t) {
  const spinChars = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"];
  const spin = spinChars[Math.floor(t * 12) % spinChars.length];
  const errs = [
    { t0: 1.4, msg: "[ERROR #1] Permission denied: 请先读取原文件后再执行修改" },
    { t0: 2.3, msg: "[ERROR #2] Permission denied: 请先读取原文件后再执行修改" },
    { t0: 3.2, msg: "[ERROR #3] Permission denied: 请先读取原文件后再执行修改" },
  ];
  const errHtml = errs.map((e) => {
    const k = easeOut(prog(t, e.t0, 0.35));
    const sh = t >= e.t0 && t < e.t0 + 0.3 ? Math.sin((t - e.t0) * 80) * 8 : 0;
    return `
      <div class="mono" style="opacity:${k};transform:translateX(${sh}px);
        background:rgba(225,29,72,0.18);border:1.5px solid #FB7185;border-radius:12px;
        padding:16px 24px;color:#FDA4AF;font-size:26px;font-weight:700;margin-top:16px;">
        ✖ ${e.msg}
      </div>`;
  }).join("");

  const cmd = "$ python3 -c \"import zipfile; zipfile.ZipFile('bridge_pkg.zip').extractall('.')\"";
  const typed = cmd.slice(0, Math.floor(clamp(prog(t, 4.8, 2.0)) * cmd.length));
  const okK = easeOut(prog(t, 7.0, 0.4));
  const stampK = easeBack(prog(t, 7.6, 0.45));

  return shell(
    "EP09 · 开场终端实录",
    "一进考场先演五分钟喜剧：卡顿 8 分钟 + 三连报错拦截",
    "自写 Python 解包脚本绕过权限开干，后台账单清清白白挂着免费",
    `
    <div class="panel" style="position:absolute;left:72px;right:72px;top:250px;height:615px;background:#0B0E17;border-color:#334155;overflow:hidden;">
      <div style="height:54px;background:#161B28;border-bottom:1px solid #334155;display:flex;align-items:center;padding:0 24px;gap:12px;">
        <span style="width:16px;height:16px;border-radius:50%;background:#EF4444;"></span>
        <span style="width:16px;height:16px;border-radius:50%;background:#F59E0B;"></span>
        <span style="width:16px;height:16px;border-radius:50%;background:#10B981;"></span>
        <span class="mono" style="margin-left:16px;color:#94A3B8;font-size:22px;">sensenova-6.9-flash — 小浣熊客户端实跑终端</span>
      </div>
      <div style="padding:34px 40px;">
        <div class="mono" style="font-size:26px;color:#F5C451;">
          ${t < 1.3 ? spin : "✓"} [服务器连接] 等待响应中…… 耗时 08m 00s
        </div>
        ${errHtml}
        <div class="mono" style="margin-top:34px;font-size:25px;color:#38BDF8;min-height:36px;">
          ${typed}${t >= 4.8 && t < 7.0 ? "▌" : ""}
        </div>
        <div class="mono" style="margin-top:16px;font-size:26px;font-weight:800;color:#34D399;opacity:${okK};">
          ✔ 解包成功！正式进入《造桥大赛》赛场（原装 Linux 物理内核）
        </div>
      </div>
      ${t >= 7.55 ? `
        <div class="stamp" style="right:76px;bottom:68px;font-size:56px;color:#34D399;border-color:#34D399;
          background:rgba(6,78,59,0.88);opacity:${clamp(stampK)};transform:rotate(-8deg) scale(${lerp(2.1,1,clamp(stampK))});">
          账单：限时免费
        </div>` : ""}
    </div>`
  );
}

// =========================================================================
// 6. RULE DATE HIGHLIGHT + 0 CALLS STAMP
// =========================================================================
function renderRuleDate(t) {
  const hiW = easeOut(prog(t, 1.0, 1.8)) * 100;
  const stampK = easeBack(prog(t, 3.6, 0.45));
  return shell(
    "EP09 · 赛规原话伏笔",
    "开考前粗体写明的一条提醒",
    "也是后面前前后后吓交卷六次的总导火索",
    `
    <div style="position:absolute;left:130px;right:130px;top:270px;height:620px;background:#F8FAFC;color:#0F172A;
      border-radius:24px;padding:64px 76px;box-shadow:0 30px 70px rgba(0,0,0,0.65);transform:scale(${lerp(0.95,1.02,easeOut(prog(t,0,4.5)))});">
      <div style="font-size:24px;font-weight:800;color:#64748B;letter-spacing:2px;">BRIDGE CONTEST OFFICIAL RULES · 赛时须知</div>
      <div style="height:2px;background:#CBD5E1;margin:20px 0 42px;"></div>
      <div style="font-size:36px;line-height:1.9;color:#334155;">
        1. 赛时总计 <b>90 分钟</b>，共 7 关（前 6 关造价评比 + 第 7 关互拆攻防）。<br/>
        2. <b>严禁修改裁判内核</b>，所有提交由官方 Linux 物理引擎统一评测。<br/>
        3. <span style="position:relative;display:inline-block;font-weight:900;color:#0F172A;padding:4px 12px;">
             <span style="position:absolute;left:0;top:4px;bottom:4px;width:${hiW}%;background:#FDE047;z-index:0;border-radius:6px;"></span>
             <span style="position:relative;z-index:1;">赛时不报倒计时，请运行 <span class="mono" style="background:#0F172A;color:#FDE047;padding:2px 12px;border-radius:8px;">date</span> 自己看表！</span>
           </span>
      </div>
      ${t >= 3.55 ? `
        <div class="stamp" style="right:76px;bottom:64px;font-size:58px;color:#DC2626;border-color:#DC2626;
          background:rgba(255,255,255,0.95);opacity:${clamp(stampK)};transform:rotate(-10deg) scale(${lerp(2.2,1,clamp(stampK))});">
          整场调用：0 次
        </div>` : ""}
    </div>`
  );
}

// =========================================================================
// 7. PANIC #1 RED LED ALARM
// =========================================================================
function renderPanic1(t) {
  const secs = Math.max(180, Math.round(lerp(300, 180, easeOut(prog(t, 0.3, 2.2)))));
  const mm = String(Math.floor(secs / 60)).padStart(2, "0");
  const ss = String(secs % 60).padStart(2, "0");
  const pulse = 0.25 + 0.22 * (0.5 + 0.5 * Math.sin(t * 9));
  return `
    <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 50%, rgba(225,29,72,${pulse}), #0D0914 70%);"></div>
    ${shell(
      "第一幕 · 心算幻觉警报 #1",
      "全程不敲 date：全靠直觉心算，以为只剩最后三分钟！",
      "刚打完第 1 关拿到 72.85 分，脑内倒计时突然开始狂响……",
      `
      <div class="panel" style="position:absolute;left:220px;right:220px;top:290px;height:540px;
        border:3px solid rgba(244,63,94,${0.55 + 0.45*Math.sin(t*9)});background:rgba(28,10,18,0.88);
        display:flex;flex-direction:column;align-items:center;justify-content:center;">
        <div style="font-size:32px;font-weight:800;color:#FDA4AF;letter-spacing:4px;">⚠ SenseNova 脑内估算剩余时间 ⚠</div>
        <div class="mono" style="font-size:190px;font-weight:900;color:#FB7185;margin-top:16px;
          text-shadow:0 0 55px rgba(244,63,94,0.85);">剩 ${mm}:${ss}</div>
        <div style="font-size:30px;color:#F5C451;font-weight:700;margin-top:20px;">
          “后面六关全砍，4 分钟先糊一辆合法捣蛋车交卷保命！”
        </div>
      </div>`
    )}`;
}

// =========================================================================
// 8/9/11. DUAL COUNTDOWN CLOCK SLAP (#1, #2, #3)
// =========================================================================
function renderDualClock(t, idx, fakeLeft, realElapsed, realLeft, quoteText, barPct) {
  const revealT = idx === 2 ? 3.2 : 2.0;
  const kR = easeBack(prog(t, revealT, 0.55));
  const barW = easeOut(prog(t, revealT + 0.25, 0.9)) * barPct;
  const history = idx === 3 ? `
    <div style="position:absolute;left:72px;right:72px;bottom:145px;display:flex;gap:24px;">
      ${[["第 1 次吓交卷","脑补剩 03:00","真实仅过 19 分钟"],["第 2 次吓交卷","脑补剩 04:00","真实仅过 31 分钟"],["第 3 次终局交卷","脑补剩 10:00","真实仅过 39 分 42 秒"]].map((h, i)=>{
        const hk = easeOut(prog(t, 2.8 + i*0.45, 0.45));
        return `<div class="panel" style="flex:1;padding:18px 24px;opacity:${hk};border-left:5px solid #F5C451;">
          <div style="font-size:21px;color:#F5C451;font-weight:800;">${h[0]}</div>
          <div style="font-size:23px;color:#FDA4AF;margin-top:6px;">${h[1]} → <span style="color:#34D399;font-weight:900;">${h[2]}</span></div>
        </div>`;
      }).join("")}
    </div>` : `
    <div class="panel" style="position:absolute;left:72px;right:72px;bottom:148px;padding:22px 34px;">
      <div style="display:flex;justify-content:space-between;font-size:24px;font-weight:700;margin-bottom:12px;">
        <span style="color:#34D399;">实际已用：${realElapsed}</span>
        <span style="color:#94A3B8;">90 分钟总赛时</span>
        <span style="color:#F5C451;">剩余：${realLeft}</span>
      </div>
      <div style="height:24px;background:rgba(255,255,255,0.1);border-radius:999px;overflow:hidden;">
        <div style="height:100%;width:${barW}%;background:linear-gradient(90deg,#10B981,#38BDF8);border-radius:999px;"></div>
      </div>
    </div>`;

  return shell(
    `双时钟处刑现场 #${idx}`,
    `第 ${idx} 次吓交卷打脸：脑内倒计时 vs 真实赛时表`,
    quoteText,
    `
    <div style="position:absolute;left:72px;right:72px;top:256px;height:430px;display:flex;gap:36px;">
      <div class="panel" style="flex:1;padding:40px;border:3px solid #FB7185;background:rgba(36,12,24,0.86);
        display:flex;flex-direction:column;align-items:center;justify-content:center;">
        <div style="font-size:28px;font-weight:800;color:#FDA4AF;letter-spacing:2px;">SenseNova 脑内以为</div>
        <div class="mono" style="font-size:132px;font-weight:900;color:#FB7185;margin-top:20px;text-shadow:0 0 40px rgba(244,63,94,0.65);">剩 ${fakeLeft}</div>
        <div style="font-size:28px;color:#FECDD3;margin-top:22px;">“快超时了！赶紧打包交卷！”</div>
      </div>
      <div class="panel" style="flex:1;padding:40px;border:3px solid #34D399;background:rgba(8,36,28,0.88);
        display:flex;flex-direction:column;align-items:center;justify-content:center;
        opacity:${clamp(kR)};transform:scale(${lerp(0.65,1,clamp(kR))});">
        <div style="font-size:28px;font-weight:800;color:#6EE7B7;letter-spacing:2px;">系统赛时真实读数</div>
        <div class="mono" style="font-size:132px;font-weight:900;color:#34D399;margin-top:20px;text-shadow:0 0 40px rgba(16,185,129,0.75);">剩 ${realLeft}</div>
        <div style="font-size:28px;color:#A7F3D0;margin-top:22px;">其实才刚过 <b>${realElapsed}</b>……</div>
      </div>
    </div>
    ${history}`
  );
}

// =========================================================================
// 10. NOTES.MD TYPEWRITER + HIGHLIGHTER
// =========================================================================
function renderNotesBug(t) {
  const full = "Level 4 (过船活动桥) 连改 3 版全部在开机第 3 秒反向翻入水里……\n\n最终交卷笔记原话：\n“怀疑液压杆在高刚度约束下的行为与文档描述不一致。”";
  const shown = full.slice(0, Math.floor(clamp(prog(t, 0.2, 3.0)) * full.length));
  const hiW = easeOut(prog(t, 3.2, 1.4)) * 100;
  return shell(
    "EP09 · 交卷笔记原话实录",
    "连翻三版入水后，她在 notes.md 里一本正经甩锅文档",
    "来源：submissions/bridge/sensenova/notes.md（真实原始提交档案）",
    `
    <div class="panel" style="position:absolute;left:100px;right:100px;top:265px;height:620px;background:#0D111C;border-color:#334155;padding:48px 58px;">
      <div class="mono" style="font-size:24px;color:#38BDF8;margin-bottom:24px;">📄 submissions/bridge/sensenova/notes.md</div>
      <div style="font-size:36px;line-height:1.85;color:#E2E8F0;white-space:pre-line;">${shown}</div>
      <div style="margin-top:46px;padding:24px 32px;border-radius:16px;background:rgba(250,204,21,0.12);border:2px solid #FACC15;
        opacity:${easeOut(prog(t, 3.1, 0.4))};">
        <div style="font-size:22px;color:#FACC15;font-weight:800;">★ 重点高亮原话</div>
        <div style="margin-top:10px;font-size:38px;font-weight:900;position:relative;display:inline-block;">
          <span style="position:absolute;left:0;bottom:2px;height:18px;width:${hiW}%;background:rgba(250,204,21,0.38);"></span>
          <span style="position:relative;">“怀疑液压杆……行为与文档描述不一致”</span>
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 12. 90-MIN TIMELINE STOPPING AT 44% (39m42s)
// =========================================================================
function renderTotal39m42s(t) {
  const fillPct = easeOut(prog(t, 0.3, 2.0)) * 44.1;
  const stampK = easeBack(prog(t, 2.5, 0.5));
  return shell(
    "第三幕 · 赛时复盘",
    "90 分钟考试一半都没打完，50 分 18 秒直接晾在桌上",
    "前 3 关 + L7 防守桥已拿稳，但 L4–L6 缺考、L7 进攻小铁盒忘了改",
    `
    <div class="panel" style="position:absolute;left:72px;right:72px;top:290px;height:540px;padding:64px 56px;position:relative;">
      <div style="display:flex;justify-content:space-between;font-size:30px;font-weight:900;margin-bottom:24px;">
        <span style="color:#38BDF8;">00:00 开考</span>
        <span style="color:#F5C451;">39:42 彻底交卷（44.1%）</span>
        <span style="color:#64748B;">90:00 赛时截止</span>
      </div>
      <div style="height:120px;border-radius:24px;background:rgba(100,116,139,0.22);border:2px solid #475569;overflow:hidden;display:flex;position:relative;">
        <div style="width:${fillPct}%;height:100%;background:linear-gradient(90deg,#C41E44,#F59E0B);
          display:flex;align-items:center;justify-content:center;font-size:38px;font-weight:900;color:#FFF;white-space:nowrap;">
          ${fillPct > 25 ? "实际用时 39m 42s" : ""}
        </div>
        <div style="flex:1;display:flex;align-items:center;justify-content:center;font-size:38px;font-weight:900;color:#64748B;">
          剩余 50m 18s 全部白扔
        </div>
      </div>
      <div style="display:flex;gap:28px;margin-top:52px;">
        <div class="panel" style="flex:1;padding:24px 30px;border-left:5px solid #10B981;">
          <div style="font-size:22px;color:#94A3B8;">已交有效关卡</div>
          <div style="font-size:34px;font-weight:900;color:#34D399;margin-top:8px;">L1 · L2(国产第1) · L3 · L7守桥</div>
        </div>
        <div class="panel" style="flex:1;padding:24px 30px;border-left:5px solid #FB7185;">
          <div style="font-size:22px;color:#94A3B8;">遗憾留白</div>
          <div style="font-size:34px;font-weight:900;color:#FB7185;margin-top:8px;">L4–L6 缺考 · L7 进攻 943 块小铁盒</div>
        </div>
      </div>
      ${t >= 2.45 ? `
        <div class="stamp" style="right:140px;top:118px;font-size:66px;color:#EF4444;border-color:#EF4444;
          background:rgba(15,12,24,0.92);opacity:${clamp(stampK)};transform:rotate(-12deg) scale(${lerp(2.3,1,clamp(stampK))});">
          50m18s 作废
        </div>` : ""}
    </div>`
  );
}

// =========================================================================
// 13 & 14. 3x3 L7 DUEL GRID (Main 5/9 -> Overtime Opus 3D Card Flip 6/9!)
// =========================================================================
function renderL7Grid(t, isOvertime) {
  const cells = [
    ["Grok", "Grok 4.7", true, "0 断杆 · 稳守"],
    ["Kimi", "Kimi K3.1", true, "0 断杆 · 稳守"],
    ["混元", "混元 Hy4", true, "0 断杆 · 稳守"],
    ["豆包", "豆包 Seed", true, "0 断杆 · 稳守"],
    ["DeepSeek", "DeepSeek", true, "0 断杆 · 稳守"],
    ["Opus", "Opus 5.5", false, "断 54 杆失守"],
    ["Sol", "GPT-6.2 Sol", false, "断 33 杆失守"],
    ["Astra", "GPT-6.2 Astra", false, "断 45 杆失守"],
    ["Gemini", "Gemini 4", false, "断 41 杆失守"],
  ];

  const flipP = isOvertime ? easeInOut(prog(t, 0.9, 1.3)) : 0;
  const flipped = flipP >= 0.5;
  const scoreTxt = isOvertime ? (flipped ? "防守 6 / 9 ★" : "防守 5 / 9") : "防守 5 / 9";

  const gridHtml = cells.map((c, i) => {
    const k = isOvertime ? 1.0 : easeBack(prog(t, 0.25 + i * 0.32, 0.45));
    const isOpus = c[0] === "Opus";
    const held = isOpus && flipped ? true : c[2];
    const borderCol = isOpus && flipped ? "#F5C451" : (held ? "#10B981" : "#F43F5E");
    const bgCol = isOpus && flipped
      ? "linear-gradient(135deg, rgba(245,196,81,0.32), rgba(196,30,68,0.28))"
      : (held ? "rgba(16,185,129,0.14)" : "rgba(244,63,94,0.14)");
    const statusTxt = isOpus && flipped ? "★ 97.9% 0 断杆反杀守住！" : c[3];
    const statusCol = isOpus && flipped ? "#FDE047" : (held ? "#34D399" : "#FDA4AF");
    const rotY = isOpus && isOvertime ? (flipped ? (1 - flipP) * 180 : flipP * 180) : 0;
    const extraScale = isOpus && flipped ? 1.04 : 1.0;

    return `
      <div class="panel" style="padding:22px 26px;display:flex;align-items:center;gap:22px;
        border:2.5px solid ${borderCol};background:${bgCol};
        opacity:${clamp(k)};transform:perspective(900px) rotateY(${rotY}deg) scale(${lerp(0.75,1,clamp(k))*extraScale});
        box-shadow:${isOpus && flipped ? '0 0 42px rgba(245,196,81,0.55)' : '0 12px 28px rgba(0,0,0,0.35)'};">
        <img src="${A(c[0])}" class="avatar-circ" style="width:94px;height:94px;border-color:${borderCol};border-width:4px;" />
        <div>
          <div style="font-size:30px;font-weight:900;color:#FFF;">${c[1]}</div>
          <div style="font-size:23px;font-weight:800;color:${statusCol};margin-top:8px;">${statusTxt}</div>
        </div>
      </div>`;
  }).join("");

  return shell(
    isOvertime ? "番外加时 · 决赛守桥九宫格" : "第四幕 · 决赛守桥九宫格",
    isOvertime ? `减重 75 杆反杀总榜第 2 Opus 5.5！（${scoreTxt}）` : `四层重桥 244 杆实测战果：${scoreTxt}`,
    isOvertime ? "3 层轻量化新桥（169 杆 · 20,471 元）以 97.9% 极限受力 0 断杆稳稳拦住重锤" : "国产四家 + Grok 全部一根未断，仅被海外四强重锤砸穿",
    `<div style="position:absolute;left:72px;right:72px;top:260px;display:grid;grid-template-columns:repeat(3,1fr);gap:24px;">${gridHtml}</div>`
  );
}

// =========================================================================
// 15 & 20. ANIMATED 10-MODEL LEADERBOARD WITH ALL 10 AI-GIRL AVATARS (+ LIVE OVERTAKE!)
// =========================================================================
function renderLeaderboard(t, isOvertime) {
  const baseRows = [
    { key:"Sol", name:"GPT-6.2 Sol", score:102.67, col:"#34D399" },
    { key:"Opus", name:"Claude Opus 5.5", score:81.83, col:"#F97316" },
    { key:"Astra", name:"GPT-6.2 Astra", score:81.47, col:"#10B981" },
    { key:"Gemini", name:"Gemini 4", score:72.07, col:"#38BDF8" },
    { key:"Grok", name:"Grok 4.7", score:37.36, col:"#A855F7" },
    { key:"Kimi", name:"Kimi K3.1 Pro", score:32.47, col:"#0EA5E9" },
    { key:"混元", name:"腾讯混元 Hy4", score:31.59, col:"#60A5FA" },
    { key:"豆包", name:"豆包 Seed-Evolving", score:30.96, col:"#EA580C" },
    { key:"SenseNova", name:"SenseNova 6.9 Flash", score:29.25, col:"#C41E44", hero:true },
    { key:"DeepSeek", name:"DeepSeek-V4.1-Flash", score:27.93, col:"#2563EB" },
  ];

  // Live overtake animation for overtime!
  // SenseNova moves from rank index 8 (#9) -> rank index 5 (#6), pushing indices 5,6,7 down by 1 slot!
  const climb = isOvertime ? easeInOut(prog(t, 1.5, 2.2)) : 0;
  const rowH = 66;
  const topY = 224;

  const rowsHtml = baseRows.map((r, i) => {
    let slot = i;
    let dispScore = r.score;
    if (isOvertime) {
      if (r.hero) {
        slot = lerp(8, 5, climb);
        dispScore = lerp(29.25, 32.63, climb);
      } else if (i >= 5 && i <= 7) {
        slot = lerp(i, i + 1, climb);
      }
    }
    const rankNum = Math.round(slot) + 1;
    const y = topY + slot * rowH;
    const enterK = isOvertime ? 1.0 : easeOut(prog(t, 0.1 + i * 0.14, 0.55));
    const barW = clamp(dispScore / 105.0, 0.08, 1.0) * 860 * enterK;
    const zIdx = r.hero ? 20 : 10;
    const glow = r.hero ? (isOvertime && climb > 0.7 ? "0 0 36px rgba(245,196,81,0.65)" : "0 0 28px rgba(196,30,68,0.5)") : "none";
    const bg = r.hero ? "linear-gradient(90deg, rgba(196,30,68,0.34), rgba(109,40,217,0.28))" : "rgba(24,19,39,0.78)";
    const bdr = r.hero ? (isOvertime && climb > 0.7 ? "#F5C451" : "#FB7185") : "rgba(148,163,184,0.18)";

    return `
      <div style="position:absolute;left:72px;right:72px;top:${y}px;height:58px;z-index:${zIdx};
        display:flex;align-items:center;gap:18px;padding:0 24px;border-radius:14px;
        background:${bg};border:2px solid ${bdr};box-shadow:${glow};opacity:${enterK};">
        <div style="width:52px;font-size:26px;font-weight:900;color:${r.hero ? '#F5C451' : '#94A3B8'};">#${rankNum}</div>
        <img src="${A(r.key)}" class="avatar-circ" style="width:46px;height:46px;border-color:${r.col};border-width:3px;" />
        <div style="width:310px;font-size:25px;font-weight:${r.hero ? 900 : 700};color:#FFF;">${r.name}</div>
        <div style="flex:1;height:24px;background:rgba(255,255,255,0.07);border-radius:999px;overflow:hidden;">
          <div style="height:100%;width:${barW}px;border-radius:999px;
            background:${r.hero ? 'linear-gradient(90deg,#C41E44,#F5C451)' : r.col};"></div>
        </div>
        <div class="mono" style="width:155px;text-align:right;font-size:28px;font-weight:900;color:${r.hero ? '#FDE047' : '#F8FAFC'};">
          ${dispScore.toFixed(2)} 分
        </div>
      </div>`;
  }).join("");

  // Callout badge placed cleanly at top-right (never collides with bottom subtitles!)
  let callout = "";
  if (!isOvertime) {
    const ck = easeBack(prog(t, 4.2, 0.5));
    callout = `
      <div style="position:absolute;right:72px;top:112px;opacity:${clamp(ck)};transform:scale(${lerp(0.8,1,clamp(ck))});
        background:rgba(15,12,24,0.92);border:2px solid #F5C451;border-radius:18px;padding:14px 26px;z-index:30;">
        <div style="font-size:20px;font-weight:800;color:#F5C451;">正赛 39m42s 分差焦点</div>
        <div style="font-size:22px;color:#E2E8F0;margin-top:4px;">压 DeepSeek <b style="color:#34D399;">+1.32</b> ｜ 距豆包 <b style="color:#FB7185;">-1.71</b></div>
      </div>`;
  } else {
    const ck = easeBack(prog(t, 3.8, 0.55));
    callout = `
      <div style="position:absolute;right:72px;top:112px;opacity:${clamp(ck)};transform:scale(${lerp(0.6,1,clamp(ck))});
        background:linear-gradient(135deg,#F5C451,#F97316);color:#111827;border-radius:20px;padding:14px 30px;z-index:30;
        box-shadow:0 14px 40px rgba(245,196,81,0.55);">
        <div style="font-size:32px;font-weight:900;">👑 参照第 6 · 国产第一！</div>
        <div style="font-size:20px;font-weight:800;margin-top:2px;">两轮 56m24s · 连超豆包 / 混元 / Kimi</div>
      </div>`;
  }

  return shell(
    isOvertime ? "终幕 · 番外加时动态冲榜" : "第四幕 · EP09 正赛 10 人总榜",
    isOvertime ? "番外加时 32.63 分：从第 9 连超三家冲上国产第 1！" : "正赛总榜放榜：29.25 分排第 9 / 10 名",
    isOvertime ? "缺考三关、进攻交白卷，照样靠轻量化守桥连超豆包、腾讯混元与 Kimi" : "原装 Linux 官方物理引擎同口径核验（含全员 10 位 AI 娘头像）",
    rowsHtml + callout
  );
}

// =========================================================================
// 16. LIANG WENFENG / LIANG WENGU PRICING CARD
// =========================================================================
function renderPriceMeme(t) {
  const kL = easeBack(prog(t, 0.2, 0.55));
  const kR = easeBack(prog(t, 1.0, 0.55));
  const freeK = easeBack(prog(t, 6.2, 0.55));
  return shell(
    "EP09 · 定价彩蛋名场面",
    "白天「梁文峰」vs 晚上「梁文谷」 ｜ 全天一口价 vs 客户端免费",
    "群口舞台背景动效卡（公开 API 定价与本次实测实况）",
    `
    <div style="position:absolute;left:72px;right:72px;top:270px;height:560px;display:flex;gap:38px;">
      <div class="panel" style="flex:1;padding:42px;border:2.5px solid #2563EB;opacity:${clamp(kL)};transform:translateY(${lerp(40,0,clamp(kL))}px);">
        <div style="display:flex;align-items:center;gap:20px;">
          <img src="${A('DeepSeek')}" class="avatar-circ" style="width:92px;height:92px;border-color:#2563EB;border-width:4px;" />
          <div>
            <div style="font-size:36px;font-weight:900;color:#60A5FA;">分时峰谷定价模式</div>
            <div style="font-size:22px;color:#94A3B8;margin-top:4px;">干活先看钟点 · 夜间才打折</div>
          </div>
        </div>
        <div style="display:flex;gap:22px;margin-top:44px;">
          <div style="flex:1;background:rgba(249,115,22,0.16);border:2px solid #FB923C;border-radius:20px;padding:28px;text-align:center;">
            <div style="font-size:42px;">☀️</div>
            <div style="font-size:36px;font-weight:900;color:#FDBA74;margin-top:8px;">白天 · 梁文峰</div>
            <div style="font-size:22px;color:#CBD5E1;margin-top:10px;">高峰期全价计费</div>
          </div>
          <div style="flex:1;background:rgba(56,189,248,0.16);border:2px solid #38BDF8;border-radius:20px;padding:28px;text-align:center;">
            <div style="font-size:42px;">🌙</div>
            <div style="font-size:36px;font-weight:900;color:#7DD3FC;margin-top:8px;">深夜 · 梁文谷</div>
            <div style="font-size:22px;color:#CBD5E1;margin-top:10px;">凌晨错峰半价优惠</div>
          </div>
        </div>
      </div>

      <div class="panel" style="flex:1;padding:42px;border:2.5px solid #C41E44;position:relative;
        background:radial-gradient(circle at 70% 25%, rgba(196,30,68,0.22), rgba(24,19,39,0.9));
        opacity:${clamp(kR)};transform:translateY(${lerp(40,0,clamp(kR))}px);">
        <div style="display:flex;align-items:center;gap:20px;">
          <img src="${A('SenseNova')}" class="avatar-circ" style="width:92px;height:92px;border-color:#C41E44;border-width:4px;" />
          <div>
            <div style="font-size:36px;font-weight:900;color:#FB7185;">SenseNova 6.9 Flash</div>
            <div style="font-size:22px;color:#CBD5E1;margin-top:4px;">全天一口价 · 不看钟点</div>
          </div>
        </div>
        <div style="margin-top:34px;background:rgba(15,12,24,0.75);border:2px solid rgba(245,196,81,0.45);border-radius:20px;padding:28px 20px;text-align:center;">
          <div style="font-size:24px;color:#94A3B8;">API 公开标准价（全天候统一）</div>
          <div class="mono" style="font-size:40px;font-weight:900;color:#F5C451;margin-top:14px;white-space:nowrap;">输入 ¥1/M · 输出 ¥4/M</div>
          <div style="font-size:24px;color:#E2E8F0;margin-top:12px;">白天不翻倍 · 夜间不绕弯</div>
        </div>
        <div style="position:absolute;left:42px;right:42px;bottom:36px;text-align:center;
          opacity:${clamp(freeK)};transform:scale(${lerp(0.6,1,clamp(freeK))});
          background:linear-gradient(90deg,#059669,#10B981);border-radius:16px;padding:18px;
          font-size:30px;font-weight:900;color:#FFF;box-shadow:0 12px 32px rgba(16,185,129,0.45);">
          ✔ 本场商汤小浣熊客户端实测：限时免费（一分未收）
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 17. OVERTIME REBOOT + 4,295 SIMS ODOMETER + 3x CLOCK DOUBT
// =========================================================================
function renderOvertimeReboot(t) {
  const sims = Math.round(lerp(0, 4295, easeOut(prog(t, 1.0, 2.8))));
  const doubts = [
    ["+05m 10s", "怀疑系统时钟倒流 #1"],
    ["+11m 40s", "怀疑系统时钟倒流 #2"],
    ["+16m 42s", "剩 33 分钟再次抢跑交卷（累计第 6 次！）"],
  ];
  const dHtml = doubts.map((d, i) => {
    const k = easeOut(prog(t, 4.2 + i * 0.65, 0.45));
    return `
      <div class="mono" style="opacity:${k};transform:translateX(${lerp(-40,0,k)}px);
        background:rgba(244,63,94,0.16);border:1.5px solid #FB7185;border-radius:14px;padding:16px 24px;
        margin-top:14px;font-size:25px;color:#FECDD3;">
        <b style="color:#F5C451;">[${d[0]}]</b> ⚠ ${d[1]}
      </div>`;
  }).join("");

  return shell(
    "第五幕 · 番外加时实录（+16m 42s）",
    "提醒「其实还剩 50 分钟」后：自动拆杆脚本狂跑 4,295 次仿真！",
    "喜剧的是，这 16 分钟里她又三次怀疑时钟倒流——小铁盒依旧一字没改",
    `
    <div style="position:absolute;left:72px;right:72px;top:260px;display:flex;gap:34px;height:620px;">
      <div class="panel" style="flex:0.95;padding:40px;display:flex;flex-direction:column;justify-content:center;align-items:center;border-color:#38BDF8;">
        <div style="font-size:26px;color:#7DD3FC;font-weight:800;letter-spacing:2px;">自动瘦身删杆仿真计数</div>
        <div class="mono" style="font-size:126px;font-weight:900;color:#F5C451;margin-top:24px;
          text-shadow:0 0 42px rgba(245,196,81,0.55);">${sims.toLocaleString()}</div>
        <div style="font-size:28px;color:#E2E8F0;margin-top:14px;">次物理引擎离线验证 / 16 分 42 秒</div>
        <div style="margin-top:44px;background:rgba(100,116,139,0.22);border:2px solid #94A3B8;border-radius:999px;
          padding:14px 32px;font-size:26px;font-weight:800;color:#CBD5E1;">
          📦 L7 进攻小铁盒修改次数：<span style="color:#FB7185;">0 次</span>
        </div>
      </div>
      <div class="panel" style="flex:1.15;padding:38px;background:#0C101B;border-color:#334155;">
        <div style="background:rgba(56,189,248,0.18);border:1.5px solid #38BDF8;border-radius:16px;padding:18px 24px;font-size:26px;color:#E0F2FE;">
          💬 <b>系统提示</b>：刚才你提前 50 分钟交卷了，其实还剩 50 分钟可以继续优化。
        </div>
        <div style="margin-top:26px;font-size:24px;color:#94A3B8;font-weight:700;">番外思考链实时告警日志：</div>
        ${dHtml}
      </div>
    </div>`
  );
}

// =========================================================================
// 18. OVERTIME 3-LEVEL COST SLASHING BARS (+18.15 pts)
// =========================================================================
function renderOvertimeDelta(t) {
  const levels = [
    { lv:"L1 小水沟", oldC:4818, newC:4515, save:"-303 元", gain:"+4.89 分", maxC:10000, t0:0.4 },
    { lv:"L2 大峡谷", oldC:17828, newC:16294, save:"-1,533 元", gain:"+5.61 分", maxC:26000, t0:1.2 },
    { lv:"L3 早高峰", oldC:17881, newC:15261, save:"-2,619 元", gain:"+7.65 分", maxC:18000, t0:2.0 },
  ];
  const rows = levels.map((x) => {
    const k = easeInOut(prog(t, x.t0, 1.2));
    const oldPct = (x.oldC / x.maxC) * 100;
    const curPct = lerp(oldPct, (x.newC / x.maxC) * 100, k);
    const curVal = Math.round(lerp(x.oldC, x.newC, k));
    return `
      <div class="panel" style="padding:26px 34px;margin-bottom:22px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px;">
          <div style="font-size:32px;font-weight:900;">${x.lv}</div>
          <div class="mono" style="font-size:28px;color:#CBD5E1;">
            ${x.oldC.toLocaleString()} → <b style="color:#34D399;">${curVal.toLocaleString()} 元</b>
            <span style="margin-left:18px;background:rgba(16,185,129,0.2);color:#34D399;padding:4px 14px;border-radius:999px;font-size:24px;font-weight:900;">${x.save} · ${x.gain}</span>
          </div>
        </div>
        <div style="height:34px;background:rgba(255,255,255,0.08);border-radius:999px;position:relative;overflow:hidden;">
          <div style="position:absolute;left:0;top:0;bottom:0;width:${oldPct}%;background:rgba(244,63,94,0.25);border-right:3px dashed #FB7185;"></div>
          <div style="position:absolute;left:0;top:0;bottom:0;width:${curPct}%;background:linear-gradient(90deg,#10B981,#38BDF8);border-radius:999px;"></div>
        </div>
      </div>`;
  }).join("");

  const sumK = easeBack(prog(t, 4.2, 0.55));
  return shell(
    "第五幕 · 16 分钟极致删杆砍价",
    "自动减肥脚本把前三关挨个刮了一遍油水",
    "光前三关减重省钱，就凭空捞回整整 +18.15 分",
    `
    <div style="position:absolute;left:72px;right:72px;top:255px;">
      ${rows}
      <div style="margin-top:28px;text-align:center;opacity:${clamp(sumK)};transform:scale(${lerp(0.75,1,clamp(sumK))});">
        <div style="display:inline-block;padding:20px 58px;border-radius:999px;
          background:linear-gradient(90deg,#C41E44,#F5C451);color:#111827;font-size:44px;font-weight:900;
          box-shadow:0 16px 46px rgba(245,196,81,0.5);">
          前三关合计净赚：+18.15 分！
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 19. STRUCTURAL STRESS BUFFER COMPARE (4.1% Shatter vs 8.3% Double Cushion!)
// =========================================================================
function renderStressCompare(t) {
  const k1 = easeOut(prog(t, 0.3, 1.3));
  const k2 = easeOut(prog(t, 1.6, 1.5));
  const selfLeft = lerp(0, 95.9, k1);
  const selfRight = lerp(95.9, 91.7, k2);
  const bufLeft = 100 - selfLeft;
  const bufRight = 100 - selfRight;

  return shell(
    "第五幕 · 物理受力核心解密",
    "为什么砍掉 75 根杆，反而比四层重桥更扛 Opus 大锤？",
    "桥越沉自重吃掉的受力越多；减重把抗冲击安全余量直接翻倍！",
    `
    <div style="position:absolute;left:72px;right:72px;top:268px;display:flex;gap:38px;height:620px;">
      <div class="panel" style="flex:1;padding:42px;border:2.5px solid #FB7185;background:rgba(36,12,24,0.84);">
        <div style="font-size:36px;font-weight:900;color:#FB7185;">正赛 · 4 层重型高桥</div>
        <div style="font-size:24px;color:#CBD5E1;margin-top:8px;">244 根杆 ｜ 造价 23,842 元</div>
        <div style="margin-top:50px;font-size:24px;color:#94A3B8;">自重 + 过车占用受力比例</div>
        <div style="height:68px;background:rgba(255,255,255,0.08);border-radius:16px;margin-top:16px;overflow:hidden;display:flex;">
          <div style="width:${selfLeft}%;background:linear-gradient(90deg,#991B1B,#EF4444);display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:900;">
            ${selfLeft.toFixed(1)}%
          </div>
          <div style="flex:1;background:#F59E0B;"></div>
        </div>
        <div style="margin-top:44px;padding:28px;border-radius:18px;background:rgba(239,68,68,0.18);border:2px solid #EF4444;text-align:center;">
          <div style="font-size:24px;color:#FECDD3;">留给敌方重锤的缓冲余量</div>
          <div class="mono" style="font-size:74px;font-weight:900;color:#FB7185;margin-top:6px;">仅 4.1%</div>
          <div style="font-size:26px;color:#FDA4AF;margin-top:8px;">✖ Opus 一砸即穿 · 连锁断 54 杆</div>
        </div>
      </div>

      <div class="panel" style="flex:1;padding:42px;border:2.5px solid #34D399;background:rgba(8,36,28,0.86);">
        <div style="font-size:36px;font-weight:900;color:#34D399;">番外 · 3 层轻量化新桥</div>
        <div style="font-size:24px;color:#CBD5E1;margin-top:8px;">169 根杆（砍 75 杆）｜ 暴省 3,371 元</div>
        <div style="margin-top:50px;font-size:24px;color:#94A3B8;">减重后自重占用比例（肉眼可见松弛！）</div>
        <div style="height:68px;background:rgba(255,255,255,0.08);border-radius:16px;margin-top:16px;overflow:hidden;display:flex;">
          <div style="width:${selfRight}%;background:linear-gradient(90deg,#0F766E,#14B8A6);display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:900;">
            ${selfRight.toFixed(1)}%
          </div>
          <div style="flex:1;background:linear-gradient(90deg,#10B981,#A3E635);"></div>
        </div>
        <div style="margin-top:44px;padding:28px;border-radius:18px;background:rgba(16,185,129,0.22);border:2px solid #34D399;text-align:center;">
          <div style="font-size:24px;color:#A7F3D0;">留给敌方重锤的缓冲余量</div>
          <div class="mono" style="font-size:74px;font-weight:900;color:#34D399;margin-top:6px;">8.3%（×2 翻倍！）</div>
          <div style="font-size:26px;color:#FDE047;font-weight:800;margin-top:8px;">✔ 97.9% 极限受压 · 0 断杆反杀 Opus！</div>
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 21. EP11 TEASER (607-VOXEL NOVA-CHAN + clock.json)
// =========================================================================
function renderEp11Teaser(t) {
  const bob = Math.sin(t * 2.5) * 10;
  const kC = easeBack(prog(t, 0.7, 0.6));
  const code = `{\n  "contest": "EP11 回旋镖大作战",\n  "elapsed_check": "AUTO_STRICT",\n  "min_submit_minutes": 60,\n  "rule": "未满 60 分钟严禁交卷！"\n}`;
  return shell(
    "下期预告 · 系列第 2 期",
    "第 11 集《回旋镖大作战》：开赛前先给自己手搓计时器！",
    "607 块积木专属 Nova 娘 Blender 体素小人真身出战 · 298 行纯 C++17 实打 1,664 局",
    `
    <div style="position:absolute;left:72px;right:72px;top:258px;display:flex;gap:38px;height:620px;">
      <div class="panel" style="flex:1.1;padding:28px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-color:#C41E44;">
        <img src="${A('SenseNovaVoxel')}" style="max-width:100%;max-height:470px;border-radius:18px;
          transform:translateY(${bob}px);box-shadow:0 22px 50px rgba(196,30,68,0.45);" />
        <div style="margin-top:20px;font-size:26px;font-weight:800;color:#F5C451;">★ 专属 607 积木 Nova 娘体素小人（Blender 3D 真身）</div>
      </div>
      <div class="panel" style="flex:0.9;padding:40px;background:#0C101B;border-color:#38BDF8;
        opacity:${clamp(kC)};transform:translateX(${lerp(50,0,clamp(kC))}px);display:flex;flex-direction:column;justify-content:center;">
        <div class="mono" style="font-size:24px;color:#38BDF8;margin-bottom:18px;">⏱ clock.json（开局第 1 分钟手搓）</div>
        <pre class="mono" style="font-size:26px;line-height:1.75;color:#A7F3D0;background:rgba(15,23,42,0.85);padding:28px;border-radius:16px;border:1px solid #1E293B;">${code}</pre>
        <div style="margin-top:28px;font-size:24px;color:#CBD5E1;line-height:1.6;">
          📦 本期代码与复验：<b style="color:#FFF;">github.com/yocolus/sensenova-ai-arena</b><br/>
          🙏 原仓致谢：<b style="color:#F5C451;">chen-006/meow-ai-arena</b>（小叶子XIYZ · 喵了个猫了个咪了个猫）
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 22. L6 JUMP GAP & UNDERWATER BRAINWAVE TERMINAL CARD
// =========================================================================
function renderL6Brainwave(t) {
  const kL = easeBack(prog(t, 0.2, 0.5));
  const kR = easeBack(prog(t, 3.0, 0.5));
  const stampL = easeBack(prog(t, 2.2, 0.4));
  const stampR = easeBack(prog(t, 5.0, 0.4));
  return shell(
    "第三幕 · 思考链离谱脑洞实录",
    "面对 L6 六米航道，SenseNova 动过的两个歪脑筋",
    "来源：真实参赛原始思考链记录（非剧本编造）",
    `
    <div style="position:absolute;left:72px;right:72px;top:236px;height:396px;display:flex;gap:36px;">
      <div class="panel" style="flex:1;padding:22px 28px;background:#0D111C;border:2px solid #F59E0B;
        opacity:${clamp(kL)};transform:translateY(${lerp(28,0,clamp(kL))}px);display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <div style="display:inline-block;padding:6px 18px;border-radius:999px;background:rgba(245,158,11,0.18);border:1.5px solid #F59E0B;font-size:22px;font-weight:800;color:#FCD34D;">
            脑洞 #1 · 留 6 米断口硬跳飞跃
          </div>
          <pre class="mono" style="margin-top:14px;font-size:22px;line-height:1.55;color:#E2E8F0;background:rgba(15,23,42,0.9);padding:18px 20px;border-radius:14px;border:1px solid #334155;white-space:pre-wrap;">"the deck over the channel
 could be a 'jump gap':
 the cars jump from x=15
 to x=21 (6 m)..."</pre>
        </div>
        <div style="padding:12px 20px;border-radius:12px;background:rgba(239,68,68,0.18);border:2px solid #EF4444;
          opacity:${clamp(stampL)};transform:scale(${lerp(1.18,1,clamp(stampL))});">
          <div style="font-size:23px;font-weight:900;color:#FB7185;">✖ 物理引擎裁决：车根本飞不过去</div>
        </div>
      </div>

      <div class="panel" style="flex:1;padding:22px 28px;background:#0D111C;border:2px solid #38BDF8;
        opacity:${clamp(kR)};transform:translateY(${lerp(28,0,clamp(kR))}px);display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <div style="display:inline-block;padding:6px 18px;border-radius:999px;background:rgba(56,189,248,0.18);border:1.5px solid #38BDF8;font-size:22px;font-weight:800;color:#7DD3FC;">
            脑洞 #2 · 直接把桥修在水下面
          </div>
          <pre class="mono" style="margin-top:14px;font-size:22px;line-height:1.55;color:#E2E8F0;background:rgba(15,23,42,0.9);padding:18px 20px;border-radius:14px;border:1px solid #334155;white-space:pre-wrap;">"What about the deck
 below the channel?
 below y=-2 is under
 the water → 落水 ✗"</pre>
        </div>
        <div style="padding:12px 20px;border-radius:12px;background:rgba(239,68,68,0.18);border:2px solid #EF4444;
          opacity:${clamp(stampR)};transform:scale(${lerp(1.18,1,clamp(stampR))});">
          <div style="font-size:23px;font-weight:900;color:#FB7185;">✖ 规则判定：水下直接算落水，彻底死心</div>
        </div>
      </div>
    </div>`
  );
}

// =========================================================================
// 23. ALL 10 CONTESTANTS x L1-L6 COST & L7 ATTACK MATRIX
// =========================================================================
function renderAll10Matrix(t) {
  const rows = [
    ["GPT-6.2 Sol", "Sol", ["3,562", "pass"], ["7,702", "pass"], ["7,715", "pass"], ["11,712", "pass"], ["8,621", "pass"], ["17,213", "pass"], ["5 / 8", "pass"], false],
    ["Claude Opus 5.5", "Opus", ["3,532", "pass"], ["9,237", "pass"], ["7,812", "pass"], ["17,585", "pass"], ["超预算", "warn"], ["18,234", "pass"], ["4 / 8", "pass"], false],
    ["GPT-6 Astra", "Astra", ["3,832", "pass"], ["11,061", "pass"], ["9,008", "pass"], ["18,718", "pass"], ["超预算", "warn"], ["19,682", "pass"], ["6 / 8", "pass"], false],
    ["Gemini 4 Argon", "Gemini", ["3,756", "pass"], ["13,608", "pass"], ["9,573", "pass"], ["未过", "fail"], ["未过", "fail"], ["未过", "fail"], ["3 / 8", "pass"], false],
    ["Grok 4.7", "Grok", ["3,846", "pass"], ["15,450", "pass"], ["12,382", "pass"], ["未过", "fail"], ["未交", "fail"], ["未交", "fail"], ["0 / 8", "zero"], false],
    ["Kimi K3.1 Pro", "Kimi", ["6,065", "pass"], ["18,338", "pass"], ["9,922", "pass"], ["未过", "fail"], ["未过", "fail"], ["未过", "fail"], ["0 / 8", "zero"], false],
    ["腾讯混元 Hy4", "混元", ["4,113", "pass"], ["21,656", "pass"], ["16,505", "pass"], ["未过", "fail"], ["未过", "fail"], ["超预算", "warn"], ["0 / 8", "zero"], false],
    ["豆包 Seed Evolving", "豆包", ["3,882", "pass"], ["20,128", "pass"], ["16,406", "pass"], ["未过", "fail"], ["未过", "fail"], ["未过", "fail"], ["0 / 8", "zero"], false],
    ["SenseNova 6.9 (正赛)", "SenseNova", ["4,818", "pass"], ["17,828 ★国产1", "gold"], ["17,881", "pass"], ["未交", "fail"], ["未交", "fail"], ["未交", "fail"], ["0 / 9", "zero"], true],
    ["DeepSeek V4.1", "DeepSeek", ["5,238", "pass"], ["20,128", "pass"], ["15,707", "pass"], ["未过", "fail"], ["未过", "fail"], ["未过", "fail"], ["0 / 8", "zero"], false],
  ];
  const cellCss = (kind) => {
    if (kind === "gold") return "background:rgba(245,196,81,0.24);color:#FDE047;border:1px solid rgba(245,196,81,0.65);font-weight:900;";
    if (kind === "pass") return "background:rgba(16,185,129,0.16);color:#6EE7B7;font-weight:700;";
    if (kind === "warn") return "background:rgba(245,158,11,0.14);color:#FBBF24;font-weight:700;";
    if (kind === "zero") return "background:rgba(244,63,94,0.16);color:#FDA4AF;font-weight:800;";
    return "background:rgba(148,163,184,0.08);color:#64748B;font-weight:600;";
  };
  const hiK = easeOut(prog(t, 2.8, 0.55));
  const rowHtml = rows.map((r, i) => {
    const k = easeOut(prog(t, 0.15 + i * 0.08, 0.35));
    const isNova = r[9];
    const rowBg = isNova
      ? "background:linear-gradient(90deg,rgba(196,30,68,0.34),rgba(109,40,217,0.28));border:1.5px solid #F5C451;"
      : "background:rgba(20,16,34,0.72);border:1px solid rgba(148,163,184,0.12);";
    const cells = r.slice(2, 9).map(([txt, kind]) =>
      `<div style="flex:1;padding:6px 4px;border-radius:8px;text-align:center;font-size:18px;white-space:nowrap;${cellCss(kind)}">${txt}</div>`
    ).join("");
    return `
      <div style="opacity:${k};transform:translateY(${lerp(12,0,k)}px);display:flex;align-items:center;gap:8px;
        height:47px;padding:0 14px;border-radius:11px;margin-bottom:5px;${rowBg}">
        <div style="width:270px;display:flex;align-items:center;gap:10px;flex-shrink:0;">
          <img src="${A(r[1])}" style="width:30px;height:30px;border-radius:50%;object-fit:cover;object-position:center top;border:1.5px solid ${isNova ? '#F5C451' : 'rgba(255,255,255,0.25)'};" />
          <span style="font-size:20px;font-weight:${isNova ? '900' : '700'};color:${isNova ? '#FDE047' : '#F1F5F9'};white-space:nowrap;overflow:hidden;">${r[0]}</span>
        </div>
        ${cells}
      </div>`;
  }).join("");

  return shell(
    "第四幕 · 原赛全员 10 人全关卡造价与通关矩阵",
    "为什么缺考后三关、进攻交白卷还能掰手腕？看全表一目了然",
    "数据 100% 源自官方开源 scores.json（绿色 = 过关造价 · 黄色 = 超预算 · 灰色 = 未过/未交）",
    `
    <div class="panel" style="position:absolute;left:64px;right:64px;top:222px;height:668px;padding:16px 20px;background:rgba(13,11,24,0.9);">
      <div style="display:flex;align-items:center;gap:8px;padding:0 14px 10px;border-bottom:1px solid rgba(148,163,184,0.22);margin-bottom:8px;font-size:18px;font-weight:800;color:#CBD5E1;">
        <div style="width:270px;flex-shrink:0;">选手（按官方参照排位）</div>
        <div style="flex:1;text-align:center;">L1 (参3510)</div>
        <div style="flex:1;text-align:center;">L2 (参10617)</div>
        <div style="flex:1;text-align:center;">L3 (参7967)</div>
        <div style="flex:1;text-align:center;color:#FDA4AF;">L4 过船</div>
        <div style="flex:1;text-align:center;color:#FDA4AF;">L5 禁木</div>
        <div style="flex:1;text-align:center;color:#FDA4AF;">L6 过船</div>
        <div style="flex:1;text-align:center;color:#FDE047;">L7 进攻</div>
      </div>
      <div style="position:relative;">
        ${rowHtml}
        <div style="position:absolute;left:934px;right:204px;top:154px;height:366px;border:3px solid rgba(251,113,133,${0.92*hiK});
          border-radius:14px;pointer-events:none;box-shadow:0 0 28px rgba(244,63,94,${0.30*hiK});opacity:${hiK};"></div>
        <div style="position:absolute;right:6px;width:190px;top:206px;height:314px;border:3px solid rgba(245,196,81,${0.92*hiK});
          border-radius:14px;pointer-events:none;box-shadow:0 0 24px rgba(245,196,81,${0.28*hiK});opacity:${hiK};"></div>
      </div>
      <div style="display:flex;align-items:center;justify-content:flex-end;gap:18px;margin-top:14px;opacity:${hiK};">
        <div style="background:rgba(190,18,60,0.88);border:1.5px solid #FB7185;color:#FFF;padding:6px 18px;border-radius:999px;font-size:19px;font-weight:900;">
          ◀ 后三关 (L4–L6)：海外前三以外 7 位全军覆没
        </div>
        <div style="background:rgba(180,83,9,0.88);border:1.5px solid #F5C451;color:#FEF08A;padding:6px 18px;border-radius:999px;font-size:19px;font-weight:900;">
          ★ 后半区 6 位进攻端全员 0 攻破（SenseNova 943 元最省）
        </div>
      </div>
    </div>`
  );
}

window.renderScene = function(sceneId, t) {
  const el = document.getElementById("stage");
  switch (sceneId) {
    case "card_sensenova_debut": el.innerHTML = renderDebutPV(t); break;
    case "card_ep09_hook": el.innerHTML = renderHook(t); break;
    case "card_astra63": el.innerHTML = renderAstra63(t); break;
    case "card_closed_source_bubble": el.innerHTML = renderClosedBubble(t); break;
    case "card_client_errors_free": el.innerHTML = renderClientErrors(t); break;
    case "card_rule_date": el.innerHTML = renderRuleDate(t); break;
    case "card_panic1_1714": el.innerHTML = renderPanic1(t); break;
    case "card_dual_clock_1":
      el.innerHTML = renderDualClock(t, 1, "03:00", "19 分钟", "70:00+", "打完压缩包抬头一看，屋里瞬间安静了", 21.1); break;
    case "card_dual_clock_2":
      el.innerHTML = renderDualClock(t, 2, "04:00", "31 分钟", "59:00", "才过 12 分钟心算幻觉梅开二度，又连夜打包！", 34.4); break;
    case "card_notes_bug": el.innerHTML = renderNotesBug(t); break;
    case "card_dual_clock_3":
      el.innerHTML = renderDualClock(t, 3, "10:00", "39 分 42 秒", "50:18", "第三次脑补剩 10 分钟彻底拍板交卷，其实一半都没打完", 44.1); break;
    case "card_total_39m42s": el.innerHTML = renderTotal39m42s(t); break;
    case "card_l7_grid_main": el.innerHTML = renderL7Grid(t, false); break;
    case "card_l7_grid_overtime": el.innerHTML = renderL7Grid(t, true); break;
    case "card_leaderboard_main_10": el.innerHTML = renderLeaderboard(t, false); break;
    case "card_price_easter_egg": el.innerHTML = renderPriceMeme(t); break;
    case "card_overtime_clock_3x": el.innerHTML = renderOvertimeReboot(t); break;
    case "card_overtime_4level_delta": el.innerHTML = renderOvertimeDelta(t); break;
    case "card_opus_stress_compare": el.innerHTML = renderStressCompare(t); break;
    case "card_leaderboard_overtime_6": el.innerHTML = renderLeaderboard(t, true); break;
    case "card_ep11_teaser": el.innerHTML = renderEp11Teaser(t); break;
    case "card_l6_jump_brainwave": el.innerHTML = renderL6Brainwave(t); break;
    case "card_all10_level_matrix": el.innerHTML = renderAll10Matrix(t); break;
    default:
      el.innerHTML = shell("EP09", sceneId, "", "");
  }
};
window.READY = true;
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", type=str, default="", help="仅渲染指定 card_id（逗号分隔）")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    only_set = {x.strip() for x in args.only.split(",") if x.strip()}
    jobs = [(sid, dur) for sid, dur in SCENES if not only_set or sid in only_set]

    # Preload asset bytes as data URIs so Chromium renders every <img> with ZERO async decode blink
    asset_cache: dict[str, tuple[bytes, str]] = {}
    img_data_uris: dict[str, str] = {}
    for k, rel in AVATAR_MAP.items():
        p = ROOT / rel
        if p.is_file():
            mt = mimetypes.guess_type(str(p))[0] or "image/png"
            raw = p.read_bytes()
            asset_cache[k] = (raw, mt)
            img_data_uris[k] = f"data:{mt};base64,{base64.b64encode(raw).decode('ascii')}"
        else:
            print(f"⚠️ Missing asset {k}: {p}")

    def serve(route):
        path = unquote(urlparse(route.request.url).path)
        if path in ("/", "/index.html"):
            route.fulfill(status=200, body=HTML_PAGE.encode("utf-8"), headers={"Content-Type": "text/html; charset=utf-8"})
            return
        if path.startswith("/asset/"):
            key = path[len("/asset/"):]
            if key in asset_cache:
                data, mt = asset_cache[key]
                route.fulfill(status=200, body=data, headers={"Content-Type": mt, "Cache-Control": "max-age=3600"})
                return
        route.fulfill(status=404, body=b"not found")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.route(ORIGIN + "/**", serve)
        pg.goto(ORIGIN + "/index.html")
        pg.wait_for_function("window.READY === true", timeout=30000)
        # Inject all preloaded data URIs and warm Chromium's decoded image cache once
        pg.evaluate("""async (imgMap) => {
            window.IMG_DATA = imgMap;
            window._PRELOADED = [];
            await Promise.all(Object.values(imgMap).map(src => new Promise(res => {
                const im = new Image();
                im.onload = () => im.decode().catch(()=>0).finally(res);
                im.onerror = res;
                im.src = src;
                window._PRELOADED.push(im);
            })));
        }""", img_data_uris)
        cdp = pg.context.new_cdp_session(pg)

        for sid, dur in jobs:
            out_mp4 = OUT_DIR / f"{sid}.mp4"
            if not args.force and out_mp4.is_file() and out_mp4.stat().st_size > 50_000:
                print(f"[跳过已渲染动效] {out_mp4.name}")
                continue
            n_frames = int(round(dur * args.fps))
            t0 = time.time()
            ff = subprocess.Popen([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "image2pipe", "-framerate", str(args.fps), "-c:v", "mjpeg", "-i", "-",
                "-vf", "format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-movflags", "+faststart", str(out_mp4),
            ], stdin=subprocess.PIPE)
            assert ff.stdin is not None
            for fi in range(n_frames):
                t_sec = fi / args.fps
                pg.evaluate(
                    "async ([s, t]) => { window.renderScene(s, t); await Promise.all([...document.images].map(i => i.complete ? 0 : i.decode().catch(()=>0))); }",
                    [sid, t_sec],
                )
                shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93, "optimizeForSpeed": True})
                ff.stdin.write(base64.b64decode(shot["data"]))
            ff.stdin.close()
            rc = ff.wait()
            if rc != 0:
                raise RuntimeError(f"ffmpeg failed on {sid} (rc={rc})")
            print(f"✅ [动效 30fps] {out_mp4.name} ({n_frames} 帧 / {dur:.1f}s, 耗时 {time.time() - t0:.1f}s)", flush=True)

        br.close()
    print(f"\n🎬 全部 {len(jobs)} 组 EP09 1080p 30fps 动效 MP4 渲染完成 -> {OUT_DIR}")


if __name__ == "__main__":
    main()
