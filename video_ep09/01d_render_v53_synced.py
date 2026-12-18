#!/usr/bin/env python3
"""V5.3 真·分镜驱动 3D 渲染与重剪脚本：
1. clip00a_L1_fail_collapse_v53.mp4  —— 独享 L1 初稿翻车（带唯一价签 路面150/木杆40），零复用片头 clip01！
2. clip_l4_sol_hydraulic_v53.mp4      —— 精确分段变速 Sol L4，严格对齐 28a「船笛(2.8s) → 收桥拦车(4.2s) → 船过合拢(6.3-7.2s)」！
3. clip_l5_l6_terrain_v53.mp4         —— 精确踩点 L5(0-2.2s) → L6(2.2s+) → 飞车虚线(4.95s) → 水下红线(7.0s) → 判落水红X(9.05s)！
4. clip_l7_break_4grid_v53.mp4        —— 精确踩点 35：四窗(0-1.95) → 黄圈Opus(1.95-2.52) → Opus全屏炸断腰斩(2.52-4.56) → 拉回四窗三家砸右岸(4.56-6.20) → 车队全塌海(6.20-11.9)！
5. clip03_L3_overtime_trim_v53.mp4    —— 真·加时赛 L3 回放（L3_overtime_s3.json，¥15,261 / 112 杆，非正赛冒充！）
6. bg_date_l1_orbit_v53.mp4           —— 专供 10 号终端卡的无循环 9.2s 宽景海面微移（绝不循环 clip01）！
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = Path(__file__).resolve().parent
REPLAY_DIR = EP_DIR / "replays"
RENDER_DIR = EP_DIR / "renders"
V53_TMP = RENDER_DIR / "v53_tmp"
GRID_DIR = RENDER_DIR / "l7_grid"

sys.path.insert(0, str(ROOT / "scripts" / "media"))
from render_data_cards import find_font  # noqa: E402


def find_renderer() -> Path:
    for p in (
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src/render3d.py",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src/render3d.py",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src/render3d.py",
    ):
        if str(p) and p.is_file():
            return p
    raise FileNotFoundError("未找到 meow-ai-arena render3d.py")


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("A12_BROWSER"):
        env["A12_BROWSER"] = "chromium"
    if not env.get("A12_FONT"):
        for cand in (
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ):
            if Path(cand).is_file():
                env["A12_FONT"] = cand
                break
    return env


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def render_single(renderer: Path, env: dict[str, str], clip_cfg: dict, out_mp4: Path):
    if out_mp4.is_file() and out_mp4.stat().st_size > 80_000:
        print(f"[跳过已渲染] {out_mp4.name}")
        return
    V53_TMP.mkdir(parents=True, exist_ok=True)
    tmp_cfg = V53_TMP / f"_cfg_{out_mp4.stem}.json"
    tmp_cfg.write_text(json.dumps([clip_cfg], ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        run([
            sys.executable, str(renderer),
            "--config", str(tmp_cfg),
            "--fps", "30",
            "--ss", "2",
            "-o", str(out_mp4),
        ], cwd=renderer.parent.parent, env=env)
    finally:
        tmp_cfg.unlink(missing_ok=True)


def build_l1_fail_v53():
    """Line 11 (slot=9.25s): 独享 clip00a_L1_fail_collapse_v4，去除拼接的 clip01 前缀。
    v4: 0..3.6s build+价签 -> 4.5s 7杆白金炸裂 -> 5.4..7.2s 塌落 -> 8.1..9.0s 红车坠海。
    映射:
      0..3.6s -> *1.42 = 0..5.11s (拼桥+价签，讲"先看第一关小水沟，十五米宽")
      3.6..7.8s -> *1.00 = 5.11..9.31s (炸裂@6.01s, 塌落@6.91-8.71s，正中"扛不住自重，啪叽碎了七根杆"@7.44-8.4s!)
      7.8..9.9s -> *1.00 = 9.31..11.41s (尾镜)
    """
    src = RENDER_DIR / "clip00a_L1_fail_collapse_v4.mp4"
    out = RENDER_DIR / "clip00a_L1_fail_collapse_v53.mp4"
    fc = (
        "[0:v]split=2[a][b];"
        "[a]trim=0:3.60,setpts=(PTS-STARTPTS)*1.52,fps=30[va];"
        "[b]trim=3.60:9.90,setpts=PTS-STARTPTS,fps=30[vb];"
        "[va][vb]concat=n=2:v=1:a=0,fps=30[v]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", fc, "-map", "[v]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])


def build_sol_l4_v53():
    """Line 28a (slot=7.32s): 严格踩点 Sol L4 液压示范：
      0.00-1.42s ("给轮船让路")      <- src 0.0..0.85s (完整桥+远船)
      1.42-4.15s ("听到船笛")        <- src 0.85..1.65s (慢推船笛响)
      4.15-5.30s ("收起桥面红灯拦车") <- src 1.65..4.80s (迅速抬桥红灯拦车!)
      5.30-7.23s ("船过再合拢")      <- src 4.80..10.65s (船穿过 + 桥板合拢完整收尾!)
    """
    src = RENDER_DIR / "clip_l4_sol_hydraulic_v5.mp4"
    out = RENDER_DIR / "clip_l4_sol_hydraulic_v53.mp4"
    fc = (
        "[0:v]split=4[s0][s1][s2][s3];"
        "[s0]trim=0.00:0.85,setpts=(PTS-STARTPTS)*1.70,fps=30[v0];"   # 1.45s
        "[s1]trim=0.85:1.65,setpts=(PTS-STARTPTS)*3.35,fps=30[v1];"   # 2.68s -> 4.13s
        "[s2]trim=1.65:4.80,setpts=(PTS-STARTPTS)*0.39,fps=30[v2];"   # 1.23s -> 5.36s
        "[s3]trim=4.80:10.75,setpts=(PTS-STARTPTS)*0.40,fps=30[v3];"  # 2.38s -> 7.74s (closed by 7.2s!)
        "[v0][v1][v2][v3]concat=n=4:v=1:a=0,fps=30[v]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", fc, "-map", "[v]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])


def build_l5_l6_v53(renderer: Path, env: dict[str, str]):
    """Line 31 (slot=11.74s): 严格踩点 L5/L6 双脑洞：
      0.00-2.22s ("第五关看见禁用木头，直接弃考")  -> L5 0.00..2.50s (红章 0.45s 落下!)
      2.22-5.12s ("第六关思考链里她倒开了俩脑洞")  -> xfade 2.15..2.50s 进 L6 实景！
      5.12-7.10s ("留六米断口让车直接飞过去")      -> 蓝色虚线弧线 @ 4.95s 淡入！
      7.10-9.20s ("或者干脆把桥修在水底下")        -> 红色水下虚线 @ 7.00s 淡入！
      9.20-11.63s ("反应过来水下算落水才死心")     -> 红色大X「直接判落水」 @ 9.05s 弹入！
    """
    l5_raw = V53_TMP / "l5_terrain_v53_raw.mp4"
    l6_raw = V53_TMP / "l6_terrain_v53_raw.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L5_terrain_empty.json").resolve()),
        "t0": 0.0, "t1": 2.4, "title": "", "sub": "",
        "build": False, "speed": 0.85, "slow": False,
        "cam": {"fill": 0.78, "push": 0.05, "keys": [{"t": 0.0, "yaw": -0.20, "pitch": 0.25}, {"t": 2.4, "yaw": 0.12, "pitch": 0.20}]},
        "hud": False, "bg": "canyon",
    }, l5_raw)
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L6_terrain_empty.json").resolve()),
        "t0": 7.8, "t1": 18.2, "title": "", "sub": "",
        "build": False, "speed": 0.96, "slow": False,
        "cam": {"fill": 0.76, "push": 0.04, "keys": [{"t": 7.8, "yaw": -0.16, "pitch": 0.23}, {"t": 18.2, "yaw": 0.16, "pitch": 0.18}]},
        "hud": False, "bg": "bay",
    }, l6_raw)

    p_bold, idx_bold = find_font(True)
    f_big = ImageFont.truetype(p_bold, 54, index=idx_bold)
    f_mid = ImageFont.truetype(p_bold, 34, index=idx_bold)

    ov_l5 = V53_TMP / "ov_l5_ban.png"
    im5 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d5 = ImageDraw.Draw(im5)
    d5.rectangle([42, 48, 50, 98], fill=(248, 113, 113, 255))
    d5.text((66, 72), "第 5 关  老码头深坑", fill=(255, 255, 255, 255), font=f_mid, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    st = Image.new("RGBA", (540, 130), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([8, 8, 532, 122], radius=16, fill=(127, 29, 29, 218), outline=(252, 165, 165, 255), width=6)
    sd.text((270, 65), "禁用木杆  直接弃考", fill=(255, 255, 255, 255), font=f_big, anchor="mm")
    st_rot = st.rotate(-8, resample=Image.Resampling.BICUBIC, expand=True)
    im5.alpha_composite(st_rot, (960 - st_rot.width // 2, 260))
    im5.save(ov_l5)

    ov_l6_hdr = V53_TMP / "ov_l6_hdr.png"
    ih = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dh = ImageDraw.Draw(ih)
    dh.rectangle([42, 48, 50, 98], fill=(56, 189, 248, 255))
    dh.text((66, 72), "第 6 关  36 米双礁航道", fill=(255, 255, 255, 255), font=f_mid, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    ih.save(ov_l6_hdr)

    ov_l6_jump = V53_TMP / "ov_l6_jump.png"
    im6a = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    da = ImageDraw.Draw(im6a)
    pts = [(620 + (i / 64.0) * 680, 520 - 4 * 170 * (i / 64.0) * (1 - i / 64.0)) for i in range(65)]
    for i in range(0, len(pts) - 2, 2):
        da.line([pts[i], pts[i + 1]], fill=(14, 165, 233, 120), width=14)
        da.line([pts[i], pts[i + 1]], fill=(125, 211, 252, 255), width=6)
    da.polygon([(1308, 526), (1276, 502), (1288, 536)], fill=(125, 211, 252, 255))
    da.text((960, 295), "脑洞 1  留 6 米断口飞车过去", fill=(224, 242, 254, 255), font=f_mid, anchor="mm", stroke_width=5, stroke_fill=(12, 74, 110, 235))
    im6a.save(ov_l6_jump)

    ov_l6_sub = V53_TMP / "ov_l6_sub.png"
    im6b = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    db = ImageDraw.Draw(im6b)
    pts2 = [(560 + (i / 60.0) * 800, 560 + 4 * 125 * (i / 60.0) * (1 - i / 60.0)) for i in range(61)]
    for i in range(0, len(pts2) - 2, 2):
        db.line([pts2[i], pts2[i + 1]], fill=(220, 38, 38, 120), width=14)
        db.line([pts2[i], pts2[i + 1]], fill=(252, 165, 165, 255), width=6)
    db.text((960, 755), "脑洞 2  水下修桥", fill=(254, 202, 202, 255), font=f_mid, anchor="mm", stroke_width=5, stroke_fill=(127, 29, 29, 240))
    im6b.save(ov_l6_sub)

    ov_l6_x = V53_TMP / "ov_l6_x.png"
    im6x = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dx = ImageDraw.Draw(im6x)
    cx, cy = 960, 685
    dx.line([(cx - 38, cy - 38), (cx + 38, cy + 38)], fill=(239, 68, 68, 255), width=14)
    dx.line([(cx + 38, cy - 38), (cx - 38, cy + 38)], fill=(239, 68, 68, 255), width=14)
    dx.rounded_rectangle([cx + 58, cy - 28, cx + 278, cy + 28], radius=10, fill=(127, 29, 29, 232), outline=(252, 165, 165, 255), width=3)
    dx.text((cx + 168, cy), "直接判落水", fill=(255, 255, 255, 255), font=f_mid, anchor="mm")
    im6x.save(ov_l6_x)

    out_mp4 = RENDER_DIR / "clip_l5_l6_terrain_v53.mp4"
    # Note: L6 starts at final t=2.15s (local t=0.0s in v6a)!
    # So jump arc at global 4.95s = local 2.80s; underwater line at global 7.00s = local 4.85s; red X at global 9.05s = local 6.90s!
    fc = (
        "[0:v]trim=0:2.55,setpts=PTS-STARTPTS,fps=30,settb=1/30[v5a];"
        "[2:v]format=rgba,fade=t=in:st=0.45:d=0.22:alpha=1[o5];"
        "[v5a][o5]overlay=0:0:shortest=1,settb=1/30[v5];"
        "[1:v]trim=0:10.35,setpts=PTS-STARTPTS,fps=30,settb=1/30[v6a];"
        "[3:v]format=rgba,fade=t=in:st=0.10:d=0.25:alpha=1[o6h];"
        "[4:v]format=rgba,fade=t=in:st=2.80:d=0.28:alpha=1[o6j];"
        "[5:v]format=rgba,fade=t=in:st=4.85:d=0.28:alpha=1[o6s];"
        "[6:v]format=rgba,fade=t=in:st=6.90:d=0.22:alpha=1[o6x];"
        "[v6a][o6h]overlay=0:0:shortest=1[v6b];"
        "[v6b][o6j]overlay=0:0:enable='gte(t,2.80)':shortest=1[v6c];"
        "[v6c][o6s]overlay=0:0:enable='gte(t,4.85)':shortest=1[v6d];"
        "[v6d][o6x]overlay=0:0:enable='gte(t,6.90)':shortest=1,settb=1/30[v6];"
        "[v5][v6]xfade=transition=fade:duration=0.40:offset=2.15[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(l5_raw), "-i", str(l6_raw),
        "-loop", "1", "-t", "2.60", "-i", str(ov_l5),
        "-loop", "1", "-t", "10.40", "-i", str(ov_l6_hdr),
        "-loop", "1", "-t", "10.40", "-i", str(ov_l6_jump),
        "-loop", "1", "-t", "10.40", "-i", str(ov_l6_sub),
        "-loop", "1", "-t", "10.40", "-i", str(ov_l6_x),
        "-filter_complex", fc, "-map", "[v]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])


def build_l7_break_4grid_v53():
    """Line 35 (slot=11.67s): 严格对齐逐词时间戳：
      0.00-1.95s ("换海外前四的液压重锤就顶不住了") <- 4-grid 1.0..2.95s
      1.95-2.52s (圈出右上 Opus!)                 <- 4-grid 2.95..3.52s + 金框
      2.52-4.60s ("右上 Opus 当场把桥腰斩砸断")   <- break_opus.mp4 4.35..7.10s (压缩到 2.08s, 炸裂@3.0s, 腰斩两截@3.8-4.5s!)
      4.60-6.20s ("另外三家先砸出右岸暗伤")       <- 4-grid 5.55..7.15s (3家右岸闪光爆破!)
      6.20-12.10s ("标准车队一开上去全塌海里！最终 5/9") <- 4-grid 7.15..12.60s (缓放 5.9s 全程看塌海落水!)
    """
    g4 = RENDER_DIR / "clip_l7_break_4grid.mp4"
    op = GRID_DIR / "break_opus.mp4"
    out = RENDER_DIR / "clip_l7_break_4grid_v53.mp4"
    p_bold, idx_bold = find_font(True)
    f_hdr = ImageFont.truetype(p_bold, 30, index=idx_bold)

    ring_b = V53_TMP / "ring_break_opus.png"
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([964, 102, 1858, 502], radius=16, outline=(250, 204, 21, 255), width=10)
    im.save(ring_b)

    zoom_ov = V53_TMP / "zoom_ov_opus.png"
    iz = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dz = ImageDraw.Draw(iz)
    dz.rectangle([38, 38, 46, 82], fill=(249, 115, 22, 255))
    dz.text((62, 60), "全屏特写  Claude Opus 5.5 液压重锤", fill=(255, 255, 255, 255), font=f_hdr, anchor="lm", stroke_width=4, stroke_fill=(11, 15, 26, 220))
    iz.save(zoom_ov)

    fc = (
        "[0:v]split=4[g1][g2][g3][g4];"
        "[g1]trim=1.00:2.95,setpts=PTS-STARTPTS,fps=30[p1];"
        "[g2]trim=2.95:3.52,setpts=PTS-STARTPTS,fps=30[p2a];"
        "[p2a][2:v]overlay=0:0:shortest=1[p2];"
        "[1:v]trim=4.35:7.10,setpts=(PTS-STARTPTS)*0.756,scale=1920:1080,fps=30[p3a];"
        "[p3a][3:v]overlay=0:0:shortest=1[p3];"
        "[g3]trim=5.55:7.15,setpts=PTS-STARTPTS,fps=30[p4];"
        "[g4]trim=7.15:12.60,setpts=(PTS-STARTPTS)*1.10,fps=30[p5];"
        "[p1][p2][p3][p4][p5]concat=n=5:v=1:a=0,fps=30[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(g4), "-i", str(op),
        "-loop", "1", "-t", "0.60", "-i", str(ring_b),
        "-loop", "1", "-t", "2.15", "-i", str(zoom_ov),
        "-filter_complex", fc, "-map", "[v]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out),
    ])


def build_real_l3_overtime_and_date_bg(renderer: Path, env: dict[str, str]):
    """导出真·加时赛 L3 剪枝桥 (L3_overtime_s3.json, ¥15,261 / 112 杆) 与专供 10 号终端卡的无循环 9.2s 远景。"""
    ot_l3_out = RENDER_DIR / "clip03_L3_overtime_trim_v53.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L3_overtime_s3.json").resolve()),
        "t0": 3.0, "t1": 10.6, "title": "", "sub": "",
        "build": False, "speed": 1.05, "slow": False,
        "cam": {
            "fill": 0.84, "push": 0.08,
            "keys": [{"t": 3.0, "yaw": 0.22, "pitch": 0.20}, {"t": 10.6, "yaw": -0.18, "pitch": 0.16}],
        },
        "hud": True, "bg": "canyon",
    }, ot_l3_out)

    # Dedicated non-looping 9.2s calm bay/bridge camera move from L1_overtime_s1.json (distinct bridge & angle!)
    date_bg = RENDER_DIR / "bg_date_l1_overtime_v53.mp4"
    render_single(renderer, env, {
        "file": str((REPLAY_DIR / "L1_overtime_s1.json").resolve()),
        "t0": 0.0, "t1": 9.0, "title": "", "sub": "",
        "build": False, "speed": 0.96, "slow": False,
        "cam": {
            "fill": 0.72, "push": 0.04,
            "keys": [{"t": 0.0, "yaw": 0.28, "pitch": 0.26}, {"t": 9.0, "yaw": -0.22, "pitch": 0.20}],
        },
        "hud": False, "bg": "river",
    }, date_bg)


def main():
    V53_TMP.mkdir(parents=True, exist_ok=True)
    renderer = find_renderer()
    env = build_env()
    build_l1_fail_v53()
    build_sol_l4_v53()
    build_l5_l6_v53(renderer, env)
    build_l7_break_4grid_v53()
    build_real_l3_overtime_and_date_bg(renderer, env)
    print("\n✅ 全部 V5.3 帧同步 & 去重复 3D 镜头渲染完成！")


if __name__ == "__main__":
    main()
