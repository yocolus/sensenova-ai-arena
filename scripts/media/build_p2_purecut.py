#!/usr/bin/env python3
"""P2 比赛纯享版自动拼接器：将 3D 渲染镜头拼接 + 铺设 Mixkit 放克串烧（1.5s 交叉淡化，-14 LUFS），生成 P2_完整对局纯享版.mp4。"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from mixkit_assets import BGM_CATALOG, find_existing  # noqa: E402

FUNK_PLAYLIST = [1029, 1142, 140, 824, 1003, 1140, 471]


def probe_duration_s(media_path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
    ]).decode().strip()
    return float(out)


def build_p2(ep: str, dry_run: bool = False):
    ep_tag = ep.upper()
    base_dir = ROOT / f"video_{ep}"
    renders_dir = base_dir / "renders"
    out_dir = base_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = base_dir / "assets"

    clips = sorted(renders_dir.glob("*.mp4"))
    bgm_files = []
    credits = []
    for bid in FUNK_PLAYLIST:
        label, title, author = BGM_CATALOG[bid]
        p = find_existing("bgm", bid, label, [assets_dir])
        if p is not None:
            bgm_files.append((bid, p))
            credits.append(f"- {title} ({bid}) — {author}, Mixkit")

    credits_path = out_dir / f"{ep_tag}_P2_mixkit_credits.txt"
    credits_path.write_text("P2 纯享版背景音乐（Mixkit Stock Music Free License）：\n" + "\n".join(credits) + "\n", encoding="utf-8")

    if dry_run:
        print(f"[DRY-RUN][P2 {ep_tag}] 发现 {len(clips)} 段 3D 镜头，{len(bgm_files)} 首放克 BGM，署名已写入 {credits_path.name}")
        return

    if not clips:
        raise SystemExit(f"❌ {renders_dir} 下尚无 3D 渲染 MP4，请先在具备 Blender/Chrome 的机器完成 01_export_replays_and_render3d.py 渲染。")

    tmp_dir = out_dir / "_p2_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    norm_clips = []
    total_s = 0.0
    for idx, cp in enumerate(clips):
        nc = tmp_dir / f"c_{idx:02d}.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(cp),
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17", str(nc),
        ], check=True)
        norm_clips.append(nc)
        total_s += probe_duration_s(nc)

    concat_txt = tmp_dir / "concat.txt"
    concat_txt.write_text("".join(f"file '{p.resolve()}'\n" for p in norm_clips), encoding="utf-8")
    video_only = tmp_dir / "p2_video.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(video_only)], check=True)

    # Concatenate funk playlist with 1.5s crossfades up to total_s
    fade_s = 1.5
    seg_wavs = []
    acc = 0.0
    idx = 0
    while acc < total_s + 2.0:
        _, bp = bgm_files[idx % len(bgm_files)]
        d = min(probe_duration_s(bp), max(12.0, total_s - acc + fade_s))
        sw = tmp_dir / f"bgm_{idx:02d}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(bp), "-t", f"{d:.3f}", "-ar", "48000", "-ac", "2", str(sw)], check=True)
        seg_wavs.append(sw)
        acc += d - fade_s
        idx += 1

    bgm_mix = tmp_dir / "p2_bgm.wav"
    if len(seg_wavs) == 1:
        shutil.copy2(seg_wavs[0], bgm_mix)
    else:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for sw in seg_wavs:
            cmd += ["-i", str(sw)]
        fc = []
        cur = "[0:a]"
        for i in range(1, len(seg_wavs)):
            out_lbl = f"[xf{i}]" if i < len(seg_wavs) - 1 else "[aout]"
            fc.append(f"{cur}[{i}:a]acrossfade=d={fade_s}:c1=tri:c2=tri{out_lbl}")
            cur = out_lbl
        cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]", "-t", f"{total_s:.3f}", str(bgm_mix)]
        subprocess.run(cmd, check=True)

    p2_out = out_dir / f"{ep_tag}_P2_purecut.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_only), "-i", str(bgm_mix),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(p2_out),
    ], check=True)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"✅ 已输出 P2 纯享版: {p2_out} (署名见 {credits_path.name})")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ep", choices=["ep09", "ep11"], required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build_p2(args.ep, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
