#!/usr/bin/env python3
"""第四步：全自动生成字幕 (SRT + 双色 ASS)、剪辑轨对照表、4 条音频分轨、-14 LUFS 成品混音与 1080p 预览粗剪。

混音规格（对齐 meow-ai-arena EP14）：
- BGM 按段落轮换 Mixkit 曲目，段界 1.5s acrossfade 交叉淡化；
- 人声出现时 BGM 自动闪避压低 -12 dB（sidechaincompress + 增益包络）；
- SFX 按句首时间戳精确落位（-8 dB）；
- 成品混音轨统一 -14 LUFS。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from mixkit_assets import BGM_CATALOG, SFX_CATALOG, find_existing  # noqa: E402
from render_data_cards import find_font  # noqa: E402

SPEAKER_COLORS = {
    "旁白": {"hex": "#FFFFFF", "ass": "&H00FFFFFF", "outline_ass": "&H00000000"},
    "Nova娘": {"hex": "#C41E44", "ass": "&H00441EC4", "outline_ass": "&H00201030"},
    "DeepSeek": {"hex": "#2563EB", "ass": "&H00EB6325", "outline_ass": "&H00301810"},
    "豆包": {"hex": "#EA580C", "ass": "&H000C58EA", "outline_ass": "&H00101830"},
    "Kimi": {"hex": "#0EA5E9", "ass": "&H00E9A50E", "outline_ass": "&H00302010"},
    "Opus": {"hex": "#F97316", "ass": "&H001673F9", "outline_ass": "&H00101830"},
    "Astra": {"hex": "#10B981", "ass": "&H0081B910", "outline_ass": "&H00102818"},
    "Sol": {"hex": "#34D399", "ass": "&H0099D334", "outline_ass": "&H00102818"},
}


def fmt_srt_time(ms: int) -> str:
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def fmt_ass_time(ms: int) -> str:
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    cs = (ms % 1000) // 10
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def has_ffmpeg_ass() -> bool:
    r = subprocess.run(["ffmpeg", "-filters"], capture_output=True, text=True)
    return bool(re.search(r"\bass\b", r.stdout))


def build_timeline_and_subtitles(manifest: list[dict], ep_tag: str, out_dir: Path) -> tuple[list[dict], int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    srt_lines = []
    ass_events = []
    csv_rows = []
    timeline = []
    cursor_ms = 0

    for idx, item in enumerate(manifest, start=1):
        start_ms = cursor_ms
        end_ms = start_ms + int(item["duration_ms"])
        text = item["display_text"]
        spk = item["speaker"]
        qtag = item.get("quote_tag", "")

        srt_lines.append(f"{idx}\n{fmt_srt_time(start_ms)} --> {fmt_srt_time(end_ms)}\n{text}\n")

        style_name = "Narrator" if spk == "旁白" else f"Char_{spk}"
        prefix = ""
        if qtag:
            prefix += f"【{qtag}】"
        if spk != "旁白":
            prefix += f"[{spk}] "
        ass_text = (prefix + text).replace("\n", "\\N")
        ass_events.append(f"Dialogue: 0,{fmt_ass_time(start_ms)},{fmt_ass_time(end_ms)},{style_name},,0,0,0,,{ass_text}")

        entry = {
            **item,
            "idx": idx,
            "start_ms": start_ms,
            "end_ms": end_ms,
            "slot_end_ms": end_ms + int(item["pause_after_ms"]),
        }
        timeline.append(entry)
        csv_rows.append({
            "序号": idx,
            "句号": item["id"],
            "幕": item["act"],
            "开始时间": fmt_srt_time(start_ms),
            "结束时间": fmt_srt_time(end_ms),
            "时长ms": item["duration_ms"],
            "句后停顿ms": item["pause_after_ms"],
            "角色": spk,
            "侧位": item.get("side", "none"),
            "原话标签": qtag,
            "立绘路径": item.get("sprite") or "",
            "3D镜头": item.get("clip") or "",
            "数据卡片": item.get("card") or "",
            "BGM编号": item["bgm"],
            "SFX编号": ",".join(str(x) for x in item.get("sfx", [])),
            "字幕原文": text,
        })
        cursor_ms = entry["slot_end_ms"]

    srt_path = out_dir / f"{ep_tag}_subtitles.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    # Build ASS header + dual-color styles
    ass_styles = [
        "Style: Narrator,Hiragino Sans GB,50,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,2,60,60,54,1"
    ]
    for spk, cols in SPEAKER_COLORS.items():
        if spk == "旁白":
            continue
        ass_styles.append(
            f"Style: Char_{spk},Hiragino Sans GB,50,&H00FFFFFF,&H000000FF,{cols['ass']},&H80000000,-1,0,0,0,100,100,0,0,1,4.5,1.5,2,60,60,54,1"
        )
    ass_doc = "\n".join([
        "[Script Info]",
        f"Title: {ep_tag} SenseNova Dual-Color Subtitles",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        *ass_styles,
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *ass_events,
        "",
    ])
    ass_path = out_dir / f"{ep_tag}_subtitles_dual.ass"
    ass_path.write_text(ass_doc, encoding="utf-8")

    csv_path = out_dir / f"{ep_tag}_timeline.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    print(f"✅ 已生成字幕与对照表: {srt_path.name}, {ass_path.name}, {csv_path.name}")
    return timeline, cursor_ms


def build_voice_stem(timeline: list[dict], stems_dir: Path) -> Path:
    parts_dir = stems_dir / "_voice_parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    concat_txt = parts_dir / "concat.txt"
    lines = []
    for item in timeline:
        wav = Path(item["wav"]).resolve()
        lines.append(f"file '{wav}'\n")
        p_ms = int(item["pause_after_ms"])
        if p_ms > 0:
            sil = parts_dir / f"sil_{p_ms}ms.wav"
            if not sil.exists():
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                    "-t", f"{p_ms / 1000.0:.3f}", str(sil),
                ], check=True)
            lines.append(f"file '{sil.resolve()}'\n")
    concat_txt.write_text("".join(lines), encoding="utf-8")
    voice_out = stems_dir / "stem_voice.wav"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-ar", "48000", "-ac", "2", str(voice_out),
    ], check=True)
    return voice_out


def build_bgm_stem(timeline: list[dict], base_dir: Path, stems_dir: Path, total_ms: int) -> Path:
    """按 BGM 段落切分，段界做 1.5s acrossfade 交叉淡化，输出 48kHz 立体声 stem_bgm.wav。"""
    assets_dir = base_dir / "assets"
    segs: list[dict] = []
    for item in timeline:
        bid = int(item["bgm"])
        if not segs or segs[-1]["bgm"] != bid:
            segs.append({"bgm": bid, "start_ms": item["start_ms"], "end_ms": item["slot_end_ms"]})
        else:
            segs[-1]["end_ms"] = item["slot_end_ms"]

    fade_s = 1.5
    seg_wavs = []
    for idx, seg in enumerate(segs):
        bid = seg["bgm"]
        label = BGM_CATALOG[bid][0]
        src = find_existing("bgm", bid, label, [assets_dir])
        if src is None:
            raise FileNotFoundError(f"缺少 BGM {bid}_{label}.mp3，请先运行 02_download_mixkit_audio.py")
        dur_s = (seg["end_ms"] - seg["start_ms"]) / 1000.0
        extra = fade_s if idx < len(segs) - 1 else 0.0
        target_s = max(0.5, dur_s + extra)
        seg_wav = stems_dir / f"_bgm_seg_{idx:02d}_{bid}.wav"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-stream_loop", "-1", "-i", str(src),
            "-t", f"{target_s:.3f}",
            "-ar", "48000", "-ac", "2", str(seg_wav),
        ], check=True)
        seg_wavs.append(seg_wav)

    bgm_out = stems_dir / "stem_bgm.wav"
    if len(seg_wavs) == 1:
        shutil.copy2(seg_wavs[0], bgm_out)
    else:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for sw in seg_wavs:
            cmd += ["-i", str(sw)]
        fc = []
        cur = "[0:a]"
        for i in range(1, len(seg_wavs)):
            nxt = f"[{i}:a]"
            out_lbl = f"[xf{i}]" if i < len(seg_wavs) - 1 else "[aout]"
            fc.append(f"{cur}{nxt}acrossfade=d={fade_s}:c1=tri:c2=tri{out_lbl}")
            cur = out_lbl
        cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]", "-t", f"{total_ms / 1000.0:.3f}", str(bgm_out)]
        subprocess.run(cmd, check=True)

    for sw in seg_wavs:
        sw.unlink(missing_ok=True)
    return bgm_out


def build_sfx_stem(timeline: list[dict], base_dir: Path, stems_dir: Path, total_ms: int) -> Path:
    assets_dir = base_dir / "assets"
    events = []
    for item in timeline:
        for sid in item.get("sfx", []):
            sid_int = int(sid)
            if sid_int not in SFX_CATALOG:
                continue
            src = find_existing("sfx", sid_int, SFX_CATALOG[sid_int][0], [assets_dir])
            if src is not None:
                events.append((int(item["start_ms"]), src))

    sfx_out = stems_dir / "stem_sfx.wav"
    if not events:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{total_ms / 1000.0:.3f}", str(sfx_out),
        ], check=True)
        return sfx_out

    # Mix in chunks if very many events; typically ~50 events fits cleanly in one filter_complex
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total_ms / 1000.0:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    fc = []
    mix_inputs = ["[0:a]"]
    for idx, (ms, src) in enumerate(events, start=1):
        cmd += ["-i", str(src)]
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=-8dB,adelay={ms}|{ms}[s{idx}]")
        mix_inputs.append(f"[s{idx}]")
    fc.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]", "-t", f"{total_ms / 1000.0:.3f}", str(sfx_out)]
    subprocess.run(cmd, check=True)
    return sfx_out


def build_master_audio(voice_wav: Path, bgm_wav: Path, sfx_wav: Path, out_dir: Path, total_ms: int, ep_tag: str = "EP09") -> Path:
    """人声处 BGM 自动闪避 -12 dB（base -14 dB + sidechain 下潜），叠加 SFX，整轨 -14 LUFS。"""
    master = out_dir / f"{ep_tag}_master_audio.wav"
    fc = (
        "[0:a]asplit=2[v_main][v_sc];"
        "[1:a]volume=-14dB[bgm_base];"
        "[bgm_base][v_sc]sidechaincompress=threshold=0.015:ratio=6:attack=40:release=350:level_sc=1:makeup=1[bgm_ducked];"
        "[bgm_ducked]volume=-6dB[bgm_low];"
        "[v_main][bgm_low][2:a]amix=inputs=3:normalize=0:duration=first,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(voice_wav), "-i", str(bgm_wav), "-i", str(sfx_wav),
        "-filter_complex", fc, "-map", "[aout]",
        "-t", f"{total_ms / 1000.0:.3f}", "-ar", "48000", "-ac", "2", str(master),
    ], check=True)
    print(f"✅ 已输出成品混音轨 (-14 LUFS + -12dB BGM 闪避): {master.name}")
    return master


def make_guest_badge_rgba(speaker: str, expr: str) -> Image.Image:
    """当用户尚未放置豆包本地图片时，生成高颜值圆形角色徽章透明立绘占位。"""
    col = SPEAKER_COLORS.get(speaker, SPEAKER_COLORS["Nova娘"])["hex"]
    im = Image.new("RGBA", (520, 620), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 80, 480, 580], radius=48, fill=(24, 20, 38, 235), outline=col, width=8)
    d.ellipse([150, 130, 370, 350], fill=col)
    p_bold, idx_bold = find_font(True)
    f_big = ImageFont.truetype(p_bold, 110, index=idx_bold) if p_bold else ImageFont.load_default()
    f_mid = ImageFont.truetype(p_bold, 46, index=idx_bold) if p_bold else ImageFont.load_default()
    f_sub = ImageFont.truetype(p_bold, 28, index=idx_bold) if p_bold else ImageFont.load_default()
    d.text((260, 240), speaker[0], fill="#FFFFFF", font=f_big, anchor="mm")
    d.text((260, 425), speaker, fill="#FFFFFF", font=f_mid, anchor="mm")
    d.text((260, 490), f"表情：{expr or '常态'}", fill="#CBD5E1", font=f_sub, anchor="mm")
    return im


def load_sprite_rgba(item: dict) -> Image.Image | None:
    spk = item["speaker"]
    if spk == "旁白":
        return None
    sp = item.get("sprite") or ""
    if sp and (ROOT / sp).is_file():
        return Image.open(ROOT / sp).convert("RGBA")
    return make_guest_badge_rgba(spk, item.get("expression", ""))


def draw_subtitle_and_sprite_layer(canvas_rgba: Image.Image, item: dict):
    """用 Pillow 绘制透明 L2 角色立绘 + L3 双色描边字幕与原话徽章（跨平台免 libass 依赖）。"""
    W, H = canvas_rgba.size
    spr = load_sprite_rgba(item)
    if spr is not None:
        target_h = int(H * 0.44)
        ratio = target_h / max(1, spr.height)
        target_w = int(spr.width * ratio)
        spr_rs = spr.resize((target_w, target_h), Image.Resampling.LANCZOS)
        side = item.get("side", "right")
        sx = 56 if side == "left" else (W - target_w - 56)
        sy = H - target_h - 96
        canvas_rgba.alpha_composite(spr_rs, (sx, sy))

    d = ImageDraw.Draw(canvas_rgba)
    p_bold, idx_bold = find_font(True)
    f_sub = ImageFont.truetype(p_bold, 42, index=idx_bold) if p_bold else ImageFont.load_default()
    f_tag = ImageFont.truetype(p_bold, 24, index=idx_bold) if p_bold else ImageFont.load_default()

    spk = item["speaker"]
    text = item["display_text"]
    outline_col = SPEAKER_COLORS.get(spk, SPEAKER_COLORS["旁白"])["hex"]
    stroke_col = "#000000" if spk == "旁白" else outline_col

    # Balanced wrapping (avoid orphan punctuation / short trailing lines)
    max_sub_w = 1520
    no_lead_punct = set("，。！？；：、,.!?;:）】》」』")
    no_tail_open = set("（【《「『(")

    def _wrap_text(txt: str, font_obj, max_w: int) -> list[str]:
        total = d.textlength(txt, font=font_obj)
        if total <= max_w:
            return [txt]
        n_lines = max(2, int(total // max_w) + 1)
        target_w = total / n_lines
        out: list[str] = []
        cur = ""
        n_txt = len(txt)
        for i_ch, ch in enumerate(txt):
            cur += ch
            nxt = txt[i_ch + 1] if i_ch + 1 < n_txt else ""
            if len(out) >= n_lines - 1:
                if d.textlength(cur, font=font_obj) > max_w and len(cur) > 1 and ch not in no_lead_punct:
                    out.append(cur[:-1].rstrip())
                    cur = ch
                continue
            cur_w = d.textlength(cur, font=font_obj)
            # Never split right before closing/trailing punctuation or right after opening bracket
            if nxt and (nxt in no_lead_punct or ch in no_tail_open):
                continue
            is_break = ch in no_lead_punct
            if (is_break and cur_w >= target_w * 0.78) or cur_w >= max_w * 0.94 or (
                cur_w >= target_w * 1.02 and nxt not in no_lead_punct
            ):
                out.append(cur.rstrip())
                cur = ""
        if cur:
            if out and len(cur.strip()) <= 4 and d.textlength(out[-1] + cur, font=font_obj) <= max_w * 1.08:
                out[-1] = out[-1] + cur
            else:
                out.append(cur)
        return out

    lines = _wrap_text(text, f_sub, max_sub_w)
    if len(lines) > 2:
        f_sub = ImageFont.truetype(p_bold, 40, index=idx_bold) if p_bold else ImageFont.load_default()
        lines = _wrap_text(text, f_sub, 1600)

    line_h = 52
    base_y = H - 56 - (len(lines) - 1) * line_h

    # Optional speaker / 原话 pills above subtitle
    badges = []
    if item.get("quote_tag"):
        badges.append((item["quote_tag"], "#F59E0B", "#111827"))
    if spk != "旁白":
        badges.append((spk, outline_col, "#FFFFFF"))

    if badges:
        bx = W // 2 - int(sum(d.textlength(b[0], font=f_tag) + 32 for b in badges) + (len(badges) - 1) * 12) // 2
        by = base_y - 54
        for txt, bgc, fgc in badges:
            bw = int(d.textlength(txt, font=f_tag)) + 28
            d.rounded_rectangle([bx, by, bx + bw, by + 36], radius=12, fill=bgc)
            d.text((bx + bw // 2, by + 18), txt, fill=fgc, font=f_tag, anchor="mm")
            bx += bw + 12

    for i, ln in enumerate(lines):
        yy = base_y + i * line_h
        d.text((W // 2, yy), ln, fill="#FFFFFF", font=f_sub, anchor="mm", stroke_width=5, stroke_fill=stroke_col)


def build_roughcut_preview(timeline: list[dict], base_dir: Path, master_wav: Path, out_dir: Path, total_ms: int, ep_tag: str = "EP09"):
    renders_dir = base_dir / "renders"
    cards_dir = base_dir / "cards_rendered"
    seg_dir = out_dir / "_video_segs"
    seg_dir.mkdir(parents=True, exist_ok=True)

    use_libass = has_ffmpeg_ass()
    seg_files = []
    last_card_src: Path | None = None

    for item in timeline:
        dur_s = max(0.2, (item["slot_end_ms"] - item["start_ms"]) / 1000.0)
        clip_name = item.get("clip") or ""
        card_name = item.get("card") or ""
        mp4_src = renders_dir / f"{clip_name}.mp4" if clip_name else None
        card_src = cards_dir / f"{card_name}.png" if card_name else last_card_src
        if card_name and (cards_dir / f"{card_name}.png").is_file():
            last_card_src = cards_dir / f"{card_name}.png"

        seg_mp4 = seg_dir / f"seg_{item['idx']:03d}.mp4"
        if mp4_src and mp4_src.is_file():
            # Overlay transparent sprite+subtitle PNG onto 3D MP4
            ov_png = seg_dir / f"ov_{item['idx']:03d}.png"
            ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
            if not use_libass:
                draw_subtitle_and_sprite_layer(ov, item)
            elif item["speaker"] != "旁白":
                # Libass handles subtitles; Pillow still draws character sprite
                spr = load_sprite_rgba(item)
                if spr is not None:
                    th = int(1080 * 0.46)
                    tw = int(spr.width * th / max(1, spr.height))
                    sx = 48 if item.get("side") == "left" else (1920 - tw - 48)
                    ov.alpha_composite(spr.resize((tw, th), Image.Resampling.LANCZOS), (sx, 1080 - th - 18))
            ov.save(ov_png)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-stream_loop", "-1", "-i", str(mp4_src),
                "-loop", "1", "-i", str(ov_png),
                "-t", f"{dur_s:.3f}",
                "-filter_complex", "[0:v]scale=1920:1080,fps=30[bg];[bg][1:v]overlay=0:0:shortest=1[v]",
                "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                str(seg_mp4),
            ], check=True)
        else:
            # Composite card/dark background + sprite + subtitle in Pillow directly
            if card_src and card_src.is_file():
                base_im = Image.open(card_src).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
            else:
                base_im = Image.new("RGBA", (1920, 1080), (18, 16, 27, 255))
            if not use_libass:
                draw_subtitle_and_sprite_layer(base_im, item)
            elif item["speaker"] != "旁白":
                spr = load_sprite_rgba(item)
                if spr is not None:
                    th = int(1080 * 0.46)
                    tw = int(spr.width * th / max(1, spr.height))
                    sx = 48 if item.get("side") == "left" else (1920 - tw - 48)
                    base_im.alpha_composite(spr.resize((tw, th), Image.Resampling.LANCZOS), (sx, 1080 - th - 18))
            comp_png = seg_dir / f"comp_{item['idx']:03d}.png"
            base_im.convert("RGB").save(comp_png, "JPEG", quality=92)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-loop", "1", "-i", str(comp_png),
                "-t", f"{dur_s:.3f}",
                "-vf", "fps=30,format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                str(seg_mp4),
            ], check=True)
        seg_files.append(seg_mp4)

    concat_v = seg_dir / "concat_v.txt"
    concat_v.write_text("".join(f"file '{p.resolve()}'\n" for p in seg_files), encoding="utf-8")
    raw_v = seg_dir / "video_only.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_v),
        "-c", "copy", str(raw_v),
    ], check=True)

    preview_mp4 = out_dir / f"{ep_tag}_final_preview.mp4"
    if use_libass:
        ass_src = out_dir / f"{ep_tag}_subtitles_dual.ass"
        with tempfile.NamedTemporaryFile(suffix=".ass", delete=False) as tf:
            tmp_ass = Path(tf.name)
        shutil.copy2(ass_src, tmp_ass)
        try:
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_v), "-i", str(master_wav),
                "-vf", f"ass={tmp_ass}",
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-c:a", "aac", "-b:a", "320k", "-shortest", str(preview_mp4),
            ], check=True)
        finally:
            tmp_ass.unlink(missing_ok=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_v), "-i", str(master_wav),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(preview_mp4),
        ], check=True)

    shutil.rmtree(seg_dir, ignore_errors=True)
    print(f"✅ 已合成 1080p 30fps 预览粗剪: {preview_mp4}")


def run_mix_and_roughcut(base_dir: Path, ep_tag: str, skip_video: bool = False):
    manifest_path = base_dir / "audio_manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"❌ 未找到 {manifest_path}，请先运行 03_generate_tts_and_normalize.py")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = base_dir / "output"
    stems_dir = out_dir / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)

    timeline, total_ms = build_timeline_and_subtitles(manifest, ep_tag, out_dir)
    voice_wav = build_voice_stem(timeline, stems_dir)
    bgm_wav = build_bgm_stem(timeline, base_dir, stems_dir, total_ms)
    sfx_wav = build_sfx_stem(timeline, base_dir, stems_dir, total_ms)
    master_wav = build_master_audio(voice_wav, bgm_wav, sfx_wav, out_dir, total_ms, ep_tag=ep_tag)

    if not skip_video:
        build_roughcut_preview(timeline, base_dir, master_wav, out_dir, total_ms, ep_tag=ep_tag)


def cli_main(base_dir: Path, ep_tag: str):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-video", action="store_true", help="仅生成字幕、CSV、分轨与成品混音，不合成预览 MP4")
    args = ap.parse_args()
    run_mix_and_roughcut(base_dir, ep_tag, skip_video=args.skip_video)
