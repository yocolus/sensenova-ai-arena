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
    "SenseNova": {"hex": "#C41E44", "ass": "&H00441EC4", "outline_ass": "&H00201030"},
    "DeepSeek": {"hex": "#2563EB", "ass": "&H00EB6325", "outline_ass": "&H00301810"},
    "豆包": {"hex": "#EA580C", "ass": "&H000C58EA", "outline_ass": "&H00101830"},
    "Kimi": {"hex": "#0EA5E9", "ass": "&H00E9A50E", "outline_ass": "&H00302010"},
    "Opus": {"hex": "#F97316", "ass": "&H001673F9", "outline_ass": "&H00101830"},
    "Astra": {"hex": "#10B981", "ass": "&H0081B910", "outline_ass": "&H00102818"},
    "Sol": {"hex": "#34D399", "ass": "&H0099D334", "outline_ass": "&H00102818"},
    "混元": {"hex": "#10B981", "ass": "&H0081B910", "outline_ass": "&H00102818"},
    "Grok": {"hex": "#FACC15", "ass": "&H0015CCFA", "outline_ass": "&H00181810"},
    "Hydrogen": {"hex": "#A78BFA", "ass": "&H00FA8BA7", "outline_ass": "&H00281838"},
    "Fable": {"hex": "#FB923C", "ass": "&H003C92FB", "outline_ass": "&H00281810"},
    "Carbon": {"hex": "#8B5CF6", "ass": "&H00F65C8B", "outline_ass": "&H00201038"},
    "GLM": {"hex": "#38BDF8", "ass": "&H00F8BD38", "outline_ass": "&H00102030"},
    "Qwen": {"hex": "#C084FC", "ass": "&H00FC84C0", "outline_ass": "&H00281438"},
    "MiMo": {"hex": "#FB7185", "ass": "&H008571FB", "outline_ass": "&H00301018"},
}


ACT_CHAPTER_LABELS = {
    "01_开场": ("开场", "开场悬念与商汤 SenseNova 登场"),
    "02_规则": ("规则", "造桥大赛规则与 date 伏笔"),
    "03_L1": ("L1", "L1 小水沟翻车与首次吓交卷"),
    "04_L2L3": ("L2-L3", "L2 国产第一与早高峰车祸"),
    "05_L4L6": ("L4-L6", "L4 翻水甩锅与 Sol 飞车高光"),
    "06_L7攻防": ("L7攻防", "五窗守住、四窗塌海与价格互怼"),
    "07_加时赛": ("加时赛", "加时赛减重 75 杆与 97.9% 反杀 Opus"),
    "08_总榜": ("总榜", "加时赛冲进国产第一与下期预告"),
    "11_开场": ("开场", "隐藏国产 AI 踢馆、体素小人与手搓倒计时"),
    "12_规则": ("规则", "回旋镖大作战规则与 0.2 秒观察延迟"),
    "13_三连雷": ("三连雷", "三大低级 Bug 与满场躲自家飞镖名场面"),
    "14_298行": ("298行", "三板斧、298 行全榜最短与 12 分钟狂刷表"),
    "15_混战前十": ("混战前十", "1664 局大样本反杀 DeepSeek/Kimi/Hydrogen 与劈翻榜首 Astra"),
    "16_总榜": ("总榜", "14 模型总榜定格与下期《电梯埋雷》预告"),
    "20_15秒悬念钩子": ("片头", "开场悬念钩子：少用50分钟、吓交卷6次与番外逆袭"),
    "21_开场": ("开场登场", "看腻眩晕瘫坐：商汤 SenseNova 6.9 华丽登场与闭源互怼"),
    "22_规则": ("规则", "造桥大赛规则与「请用 date 看表」最大伏笔"),
    "23_第一幕_首次吓交卷": ("L1翻车与首吓", "第一幕：L1 1.1秒自塌翻车、49版过关与首次吓交卷"),
    "24_第二幕_国产第一与二吓": ("峡谷与早高峰", "第二幕：大峡谷国产第一、0.8秒拆台、早高峰40杆连环爆与二吓"),
    "25_第三幕_翻水与39m42s": ("L4翻水与弃考", "第三幕：L4 液压桥3秒翻水、L6 飞跃脑洞与提前50分钟交卷"),
    "26_第四幕_攻防与群口1": ("攻防与互怼", "第四幕：决赛桥硬抗5家、943元快递小铁盒与梁文峰/梁文谷互怼"),
    "27_第五幕_番外与60秒结构解剖": ("番外红蓝逆袭", "第五幕：番外16分钟砍75杆，红蓝受力分屏硬扛 Opus 5.5"),
    "28_终幕_群口2与EP11预告": ("冲榜与预告", "终幕：番外反冲国产第一、群口复盘与下期 EP11 预告"),
}


def fmt_bili_time(ms: int) -> str:
    sec = max(0, int(ms // 1000))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def build_chapters_from_timeline(timeline: list[dict]) -> list[dict]:
    chapters: list[dict] = []
    for item in timeline:
        act = item["act"]
        short_lbl, full_lbl = ACT_CHAPTER_LABELS.get(
            act,
            (act.split("_")[-1][:8], act.replace("_", " · ")),
        )
        if not chapters or chapters[-1]["act"] != act:
            chapters.append({
                "act": act,
                "short": short_lbl,
                "title": full_lbl,
                "start_ms": int(item["start_ms"]),
                "end_ms": int(item["slot_end_ms"]),
            })
        else:
            chapters[-1]["end_ms"] = int(item["slot_end_ms"])
    return chapters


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


def _visual_len(s: str) -> float:
    total = 0.0
    for ch in s:
        if ord(ch) < 128:
            total += 0.56
        elif ch in "，。！？；：、…—（）《》“”‘’ ":
            total += 0.55
        else:
            total += 1.0
    return total


def split_display_phrases(text: str, max_vlen: float = 17.5) -> list[str]:
    """将旁白/台词按自然标点切分为原片同款「单行 ≤18 字」短句，绝不拆断英文词或数字。"""
    text = text.strip()
    if not text:
        return [""]
    # First split on strong/medium punctuation while keeping trailing exclamation/question marks
    raw_chunks = re.split(r"(?<=[。！？；，、：])|——|\.{3,}|……", text)
    clauses: list[str] = []
    for c in raw_chunks:
        c = c.strip().lstrip("，、；：—…").rstrip("，、；：")
        if not c:
            continue
        clauses.append(c)
    if not clauses:
        clauses = [text]

    # Merge ultra-short fragments (<=4 visual chars) with neighbor if combined <= max_vlen
    merged: list[str] = []
    for c in clauses:
        if merged and (_visual_len(c) <= 4.2 or _visual_len(merged[-1]) <= 4.2):
            comb = merged[-1] + (" " if (merged[-1][-1].isascii() and c[0].isascii()) else "，") + c
            if merged[-1][-1] in "。！？…—":
                comb = merged[-1] + " " + c
            if _visual_len(comb) <= max_vlen + 1.0:
                merged[-1] = comb
                continue
        merged.append(c)

    # Sub-split any clause still longer than max_vlen near a natural break (never inside ASCII word/number)
    final: list[str] = []
    for c in merged:
        if _visual_len(c) <= max_vlen + 0.8:
            final.append(c)
            continue
        # Tokenize keeping 《book titles》 and ASCII runs / numbers intact (never split 《回旋镖大作战》!)
        toks = re.findall(r"《[^》]+》|[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)*|.", c)
        n_parts = max(2, int(_visual_len(c) // max_vlen) + 1)
        target = _visual_len(c) / n_parts
        cur = ""
        for ti, tk in enumerate(toks):
            cur += tk
            if _visual_len(cur) >= target and ti < len(toks) - 1:
                rem = "".join(toks[ti + 1:]).strip()
                if _visual_len(rem) >= 3.5:
                    final.append(cur.strip())
                    cur = ""
        if cur.strip():
            final.append(cur.strip())
    return [x for x in final if x] or [text]


def build_phrase_timings(manifest: list[dict], base_dir: Path) -> dict[str, list[dict]]:
    """利用 faster-whisper 逐词时间戳将每句短语精确对齐到语音，缓存于 subtitle_phrases.json。"""
    cache_path = base_dir / "subtitle_phrases.json"
    overrides_path = base_dir / "subtitle_overrides.json"
    overrides: dict[str, list[str]] = {}
    if overrides_path.is_file():
        overrides = json.loads(overrides_path.read_text(encoding="utf-8"))
    cache: dict[str, dict] = {}
    if cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    need_whisper = []
    for item in manifest:
        lid = item["id"]
        ov = overrides.get(lid)
        ov_key = "|".join(ov) if ov else ""
        sig = f"{item['display_text']}|{item['duration_ms']}|{ov_key}"
        if lid not in cache or cache[lid].get("sig") != sig:
            need_whisper.append(item)

    if need_whisper:
        whisper_model = None
        try:
            from faster_whisper import WhisperModel
            whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
        except Exception as e:
            print(f"⚠️ faster-whisper 不可用，字幕短句将按字数比例切分: {e}")

        for item in need_whisper:
            lid = item["id"]
            text = item["display_text"]
            dur_ms = int(item["duration_ms"])
            dur_s = max(0.25, dur_ms / 1000.0)
            ov = overrides.get(lid)
            phrases = list(ov) if ov else split_display_phrases(text)
            if len(phrases) == 1:
                aligned = [{"text": phrases[0], "start_ms": 0, "end_ms": dur_ms}]
            else:
                # Default proportional boundaries
                lens = [max(1.0, _visual_len(ph)) for ph in phrases]
                tot_l = sum(lens)
                bounds_s = [0.0]
                acc = 0.0
                for l in lens[:-1]:
                    acc += l
                    bounds_s.append(dur_s * (acc / tot_l))
                bounds_s.append(dur_s)

                if whisper_model is not None and Path(item["wav"]).is_file():
                    try:
                        import difflib
                        segs, _ = whisper_model.transcribe(str(item["wav"]), language="zh", word_timestamps=True)
                        toks: list[tuple[float, float, str]] = []
                        for sg in segs:
                            for w in (sg.words or []):
                                wt = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "", (w.word or "")).lower()
                                if not wt:
                                    continue
                                dt = max(0.015, (float(w.end) - float(w.start)) / len(wt))
                                for ci, ch in enumerate(wt):
                                    toks.append((float(w.start) + ci * dt, float(w.start) + (ci + 1) * dt, ch))
                        if toks:
                            norm_ph = [re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "", ph).lower() for ph in phrases]
                            exp_all = "".join(norm_ph)
                            heard_all = "".join(t[2] for t in toks)
                            sm = difflib.SequenceMatcher(None, exp_all, heard_all, autojunk=False)
                            mp = {}
                            for blk in sm.get_matching_blocks():
                                for k in range(blk.size):
                                    mp[blk.a + k] = blk.b + k
                            pos = 0
                            new_b = [0.0]
                            for pi, np_txt in enumerate(norm_ph[:-1]):
                                pos += len(np_txt)
                                # Find nearest matched token around pos
                                prev_t = None
                                next_t = None
                                for back in range(pos - 1, max(-1, pos - 6), -1):
                                    if back in mp:
                                        prev_t = toks[mp[back]][1]
                                        break
                                for fwd in range(pos, min(len(exp_all), pos + 6)):
                                    if fwd in mp:
                                        next_t = toks[mp[fwd]][0]
                                        break
                                if prev_t is not None and next_t is not None:
                                    cand = 0.5 * (prev_t + next_t)
                                elif next_t is not None:
                                    cand = next_t
                                elif prev_t is not None:
                                    cand = prev_t
                                else:
                                    cand = bounds_s[pi + 1]
                                cand = max(new_b[-1] + 0.35, min(dur_s - 0.35 * (len(phrases) - 1 - pi), cand))
                                new_b.append(cand)
                            new_b.append(dur_s)
                            bounds_s = new_b
                    except Exception:
                        pass

                aligned = []
                for pi, ph in enumerate(phrases):
                    s_ms = int(round(bounds_s[pi] * 1000))
                    e_ms = dur_ms if pi == len(phrases) - 1 else int(round(bounds_s[pi + 1] * 1000))
                    aligned.append({"text": ph, "start_ms": s_ms, "end_ms": max(s_ms + 200, e_ms)})

            cache[lid] = {"sig": f"{text}|{dur_ms}|{'|'.join(ov) if ov else ''}", "phrases": aligned}

        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {lid: cache[lid]["phrases"] for lid in cache}


def build_timeline_and_subtitles(manifest: list[dict], ep_tag: str, out_dir: Path, base_dir: Path | None = None) -> tuple[list[dict], int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    phrase_map = build_phrase_timings(manifest, base_dir or out_dir.parent)
    srt_lines = []
    ass_events = []
    csv_rows = []
    timeline = []
    cursor_ms = 0
    srt_seq = 0

    for idx, item in enumerate(manifest, start=1):
        start_ms = cursor_ms
        end_ms = start_ms + int(item["duration_ms"])
        text = item["display_text"]
        spk = item["speaker"]
        qtag = item.get("quote_tag", "")
        phrases = phrase_map.get(item["id"]) or [{"text": text, "start_ms": 0, "end_ms": int(item["duration_ms"])}]

        style_name = "Narrator" if spk == "旁白" else f"Char_{spk}"
        for ph in phrases:
            srt_seq += 1
            ps = start_ms + int(ph["start_ms"])
            pe = min(end_ms, start_ms + int(ph["end_ms"]))
            ptxt = ph["text"]
            srt_lines.append(f"{srt_seq}\n{fmt_srt_time(ps)} --> {fmt_srt_time(pe)}\n{ptxt}\n")
            ass_events.append(f"Dialogue: 0,{fmt_ass_time(ps)},{fmt_ass_time(pe)},{style_name},,0,0,0,,{ptxt}")

        entry = {
            **item,
            "idx": idx,
            "start_ms": start_ms,
            "end_ms": end_ms,
            "slot_end_ms": end_ms + int(item["pause_after_ms"]),
            "phrases": phrases,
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
            "画面模式": item.get("visual_mode") or ("card" if item.get("card") else "3d"),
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

    chapters = build_chapters_from_timeline(timeline)
    bili_lines = [
        f"# {ep_tag} B站「分段看点 / 快速跳转」时间戳（总时长 {fmt_bili_time(cursor_ms)}）",
        "# 复制下方 MM:SS 行直接粘贴到 B站创作中心「分段看点」或视频简介中：",
        "",
    ]
    for ch in chapters:
        bili_lines.append(f"{fmt_bili_time(ch['start_ms'])} {ch['title']}")
    chap_txt = out_dir / f"{ep_tag}_bilibili_chapters.txt"
    chap_txt.write_text("\n".join(bili_lines) + "\n", encoding="utf-8")

    print(f"✅ 已生成字幕、章节看点与对照表: {srt_path.name}, {ass_path.name}, {chap_txt.name}, {csv_path.name}")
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

    BGM_START_OFFSET = {1140: 8.0, 1029: 2.0}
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
        offset_s = BGM_START_OFFSET.get(bid, 0.0)
        seek_args = ["-ss", f"{offset_s:.2f}"] if offset_s > 0 else []
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-stream_loop", "-1", "-i", str(src),
            *seek_args,
            "-t", f"{target_s:.3f}",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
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


LINE_EXPR_SWAP = {
    "00b": ("惊慌看表", "委屈", 0.52),
    "08": ("自然微笑", "小得意", 0.52),
    "16": ("惊慌看表", "委屈", 0.55),
    "41": ("小得意", "叉腰得意", 0.50),
    "56": ("自然微笑", "叉腰得意", 0.45),
}


def plan_video_segments(timeline: list[dict], base_dir: Path) -> list[dict]:
    """统一规划每条台词对应的背景底片与精确入点 start_s，确保声音 SFX 与画面渲染 100% 同步。"""
    renders_dir = base_dir / "renders"
    cards_dir = base_dir / "cards_rendered"
    clip_dur_cache: dict[str, float] = {}
    last_card_src: Path | None = None
    prev_media_key: str | None = None
    media_cursor_s = 0.0
    plan: list[dict] = []

    def _probe_dur(p: Path) -> float:
        key = str(p)
        if key not in clip_dur_cache:
            r = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", key],
                capture_output=True, text=True,
            )
            try:
                clip_dur_cache[key] = max(0.5, float(r.stdout.strip()))
            except ValueError:
                clip_dur_cache[key] = 10.0
        return clip_dur_cache[key]

    def _resolve_bg_media(item: dict) -> tuple[Path | None, str]:
        vmode = (item.get("visual_mode") or "").lower()
        clip_name = item.get("clip") or ""
        card_name = item.get("card") or ""
        mp4_3d = renders_dir / f"{clip_name}.mp4" if clip_name else None
        card_mp4 = cards_dir / f"{card_name}.mp4" if card_name else None
        card_png = cards_dir / f"{card_name}.png" if card_name else None

        if clip_name.startswith("ref:"):
            ref_mp4 = renders_dir / "ref_clips" / f"{clip_name[4:]}.mp4"
            if ref_mp4.is_file():
                return ref_mp4, f"ref:{clip_name[4:]}"

        if vmode == "split":
            if mp4_3d and mp4_3d.is_file():
                return mp4_3d, f"split:{clip_name}"
            if "analysis" in clip_name:
                sp = renders_dir / "clip_split_opus_analysis.mp4"
                if sp.is_file():
                    return sp, f"split:{sp.name}"
            sp2 = renders_dir / "clip_split_opus_slowmo.mp4"
            if sp2.is_file():
                return sp2, f"split:{sp2.name}"

        if vmode in ("motion", "terminal", "card"):
            if card_mp4 and card_mp4.is_file():
                return card_mp4, f"motion:{card_name}"
            if card_png and card_png.is_file():
                return card_png, f"png:{card_name}"

        if vmode == "stage":
            if card_name:
                if card_mp4 and card_mp4.is_file():
                    return card_mp4, f"motion:{card_name}"
                if card_png and card_png.is_file():
                    return card_png, f"png:{card_name}"
            if mp4_3d and mp4_3d.is_file():
                return mp4_3d, f"3d:{clip_name}"

        if mp4_3d and mp4_3d.is_file():
            return mp4_3d, f"3d:{clip_name}"
        if card_mp4 and card_mp4.is_file():
            return card_mp4, f"motion:{card_name}"
        if card_png and card_png.is_file():
            return card_png, f"png:{card_name}"
        return last_card_src, "fallback"

    for item in timeline:
        dur_s = max(0.2, (item["slot_end_ms"] - item["start_ms"]) / 1000.0)
        bg_path, media_key = _resolve_bg_media(item)
        if item.get("card"):
            cm = cards_dir / f"{item['card']}.mp4"
            cp = cards_dir / f"{item['card']}.png"
            if cm.is_file():
                last_card_src = cm
            elif cp.is_file():
                last_card_src = cp

        is_video_bg = bool(bg_path and bg_path.is_file() and bg_path.suffix.lower() == ".mp4")
        start_s = 0.0
        if is_video_bg and bg_path is not None:
            clip_len = _probe_dur(bg_path)
            if "clip_start_s" in item and item["clip_start_s"] is not None:
                start_s = float(item["clip_start_s"])
                if (
                    prev_media_key == media_key
                    and media_key.startswith("motion:")
                    and start_s == 0.0
                    and not item.get("force_restart")
                ):
                    raise RuntimeError(
                        f"❌ 连续动效卡意外重置到 0.0s ({item['id']} -> {media_key})；"
                        "续播请省略 clip_start_s 或置 null，刻意重播请加 force_restart=true"
                    )
            elif prev_media_key == media_key:
                start_s = media_cursor_s
            else:
                start_s = 0.0
            if start_s + dur_s > clip_len + 0.05:
                raise RuntimeError(
                    f"❌ 禁止素材循环（{item['id']}）: {bg_path.name} 时长仅 {clip_len:.2f}s，"
                    f"但入点 {start_s:.2f}s + 占坑 {dur_s:.2f}s = {start_s + dur_s:.2f}s！"
                )
            media_cursor_s = start_s + dur_s
            prev_media_key = media_key
        else:
            prev_media_key = None
            media_cursor_s = 0.0

        plan.append({
            "bg_path": bg_path,
            "media_key": media_key,
            "is_video_bg": is_video_bg,
            "start_s": start_s,
            "dur_s": dur_s,
        })
    return plan


def build_sfx_stem(timeline: list[dict], base_dir: Path, stems_dir: Path, total_ms: int, seg_plan: list[dict] | None = None) -> Path:
    assets_dir = base_dir / "assets"
    events: list[tuple[int, Path, int]] = []  # (ms, path, vol_db)
    for item in timeline:
        for sid in item.get("sfx", []):
            sid_int = int(sid)
            if sid_int not in SFX_CATALOG:
                continue
            src = find_existing("sfx", sid_int, SFX_CATALOG[sid_int][0], [assets_dir])
            if src is not None:
                events.append((int(item["start_ms"]), src, -8))
        for pop in item.get("popups", []):
            p_src = find_existing("sfx", 3005, SFX_CATALOG[3005][0], [assets_dir])
            if p_src is not None:
                at_ms = int(item["start_ms"]) + int(round(float(pop.get("at_s", 0.3)) * 1000.0))
                if 0 <= at_ms < total_ms:
                    events.append((at_ms, p_src, -12))

    # Overlay frame-synced 3D physics break/collapse/water SFX extracted from theater3d.js
    phys_json = base_dir / "renders" / "physics_sfx_events.json"
    if seg_plan and phys_json.is_file():
        phys_map = json.loads(phys_json.read_text(encoding="utf-8"))
        last_sid_ms: dict[int, int] = {}
        for item, seg in zip(timeline, seg_plan):
            if not seg["is_video_bg"] or seg["bg_path"] is None:
                continue
            clip_stem = seg["bg_path"].stem
            clip_evs = phys_map.get(clip_stem, [])
            if not clip_evs:
                continue
            s0 = seg["start_s"]
            s1 = s0 + seg["dur_s"]
            for ev in clip_evs:
                t_s = float(ev["t_s"])
                if not (s0 <= t_s < s1):
                    continue
                sid_int = int(ev["sfx"])
                if sid_int not in SFX_CATALOG:
                    continue
                src = find_existing("sfx", sid_int, SFX_CATALOG[sid_int][0], [assets_dir])
                if src is None:
                    continue
                abs_ms = int(item["start_ms"]) + int(round((t_s - s0) * 1000.0))
                if abs_ms < 0 or abs_ms >= total_ms:
                    continue
                if abs_ms - last_sid_ms.get(sid_int, -10000) < 140:
                    continue
                last_sid_ms[sid_int] = abs_ms
                events.append((abs_ms, src, int(ev.get("vol_db", -9))))

    sfx_out = stems_dir / "stem_sfx.wav"
    if not events:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{total_ms / 1000.0:.3f}", str(sfx_out),
        ], check=True)
        return sfx_out

    def _mix_chunk(chunk_evs: list[tuple[int, Path, int]], out_wav: Path) -> None:
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total_ms / 1000.0:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        fc = []
        mix_inputs = ["[0:a]"]
        for idx, (ms, src, vdb) in enumerate(chunk_evs, start=1):
            cmd += ["-i", str(src)]
            fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vdb}dB,adelay={ms}|{ms}[s{idx}]")
            mix_inputs.append(f"[s{idx}]")
        fc.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first[aout]")
        cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]", "-t", f"{total_ms / 1000.0:.3f}", str(out_wav)]
        subprocess.run(cmd, check=True)

    chunk_size = 45
    if len(events) <= chunk_size:
        _mix_chunk(events, sfx_out)
    else:
        chunk_wavs: list[Path] = []
        for ci in range(0, len(events), chunk_size):
            cw = stems_dir / f"_sfx_chunk_{ci // chunk_size:02d}.wav"
            _mix_chunk(events[ci:ci + chunk_size], cw)
            chunk_wavs.append(cw)
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for cw in chunk_wavs:
            cmd += ["-i", str(cw)]
        in_lbls = "".join(f"[{i}:a]" for i in range(len(chunk_wavs)))
        cmd += [
            "-filter_complex", f"{in_lbls}amix=inputs={len(chunk_wavs)}:normalize=0:duration=first[aout]",
            "-map", "[aout]", "-t", f"{total_ms / 1000.0:.3f}", str(sfx_out),
        ]
        subprocess.run(cmd, check=True)
        for cw in chunk_wavs:
            cw.unlink(missing_ok=True)
    print(f"✅ 已合成 SFX 音轨（共 {len(events)} 个落点，含物理帧同步碎裂/落水音效）")
    return sfx_out


def build_master_audio(voice_wav: Path, bgm_wav: Path, sfx_wav: Path, out_dir: Path, total_ms: int, ep_tag: str = "EP09") -> Path:
    """人声处 BGM 自动闪避约 -12 dB（统一 -16 LUFS BGM 基底 + 温和侧链压限），叠加 SFX，结尾 2.5s 柔和淡出，整轨 -14 LUFS。"""
    master = out_dir / f"{ep_tag}_master_audio.wav"
    total_s = max(1.0, total_ms / 1000.0)
    fade_d = min(2.5, max(0.5, total_s * 0.2))
    fade_st = max(0.0, total_s - fade_d)
    fc = (
        "[0:a]asplit=2[v_main][v_sc];"
        "[1:a]equalizer=f=2000:width_type=o:width=1.4:g=-2.5,volume=-7dB[bgm_base];"
        "[bgm_base][v_sc]sidechaincompress=threshold=0.035:ratio=2.8:attack=35:release=320:knee=4:level_sc=1:makeup=1[bgm_ducked];"
        f"[v_main][bgm_ducked][2:a]amix=inputs=3:normalize=0:duration=first,"
        f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={fade_st:.3f}:d={fade_d:.3f}[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(voice_wav), "-i", str(bgm_wav), "-i", str(sfx_wav),
        "-filter_complex", fc, "-map", "[aout]",
        "-t", f"{total_s:.3f}", "-ar", "48000", "-ac", "2", str(master),
    ], check=True)
    print(f"✅ 已输出成品混音轨 (-14 LUFS + -12dB BGM 闪避 + 结尾 {fade_d:.1f}s 淡出): {master.name}")
    return master


def make_guest_badge_rgba(speaker: str, expr: str) -> Image.Image:
    """当用户尚未放置豆包本地图片时，生成高颜值圆形角色徽章透明立绘占位。"""
    col = SPEAKER_COLORS.get(speaker, SPEAKER_COLORS["SenseNova"])["hex"]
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


def load_char_default_sprite(char_name: str, expr: str = "") -> Image.Image | None:
    """加载舞台听话侧角色的立绘（SenseNova 优先使用新设计表情的透明底成品与 custom_scenes，绝不用铁盆图）。"""
    if char_name == "SenseNova":
        new_expr_map = {
            "自然微笑": ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/自然微笑.png",
            "认真": ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/认真.png",
            "小得意": ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/小得意.png",
            "委屈": ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/委屈.png",
            "惊慌看表": ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_惊慌看表.png",
            "叉腰得意": ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_叉腰得意.png",
            "躲自家镖": ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_躲自家镖慌张.png",
            "盯表死守": ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/表情_盯表死守键盘.png",
            "持回旋镖": ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes/动作_持回旋镖登场全身.png",
        }
        if expr in new_expr_map and new_expr_map[expr].is_file():
            return Image.open(new_expr_map[expr]).convert("RGBA")
        if new_expr_map["自然微笑"].is_file():
            return Image.open(new_expr_map["自然微笑"]).convert("RGBA")
        base = ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova"
        for name in (expr, "自然微笑", "常态", "开心"):
            if name and name != "头顶铁盆" and (base / f"{name}.png").is_file():
                return Image.open(base / f"{name}.png").convert("RGBA")
    else:
        base = ROOT / "art/guest_expressions" / char_name
        for name in (expr, "常态", "开心", "思考"):
            if name and (base / f"{name}.png").is_file():
                return Image.open(base / f"{name}.png").convert("RGBA")
    return make_guest_badge_rgba(char_name, expr or "常态")


def dim_rgba(im: Image.Image, brightness: float = 0.52) -> Image.Image:
    """将听话侧角色透明立绘压暗至指定亮度，保留完整 alpha 通道。"""
    from PIL import ImageEnhance
    r, g, b, a = im.split()
    rgb = Image.merge("RGB", (r, g, b))
    dark_rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    dr, dg, db = dark_rgb.split()
    return Image.merge("RGBA", (dr, dg, db, a))


def parse_stage_pair(stage_pair: str) -> list[tuple[str, str, bool]]:
    """解析 '左:豆包(亮) + 右:SenseNova(暗)' -> [('left', '豆包', True), ('right', 'SenseNova', False)]。"""
    if not stage_pair:
        return []
    out = []
    for part in stage_pair.split("+"):
        part = part.strip()
        m = re.match(r"^(左|右)\s*:\s*([^()（）]+?)\s*[（(](亮|暗)[）)]$", part)
        if m:
            side = "left" if m.group(1) == "左" else "right"
            out.append((side, m.group(2).strip(), m.group(3) == "亮"))
    return out


def draw_bottom_chapter_bar(
    canvas_rgba: Image.Image,
    item: dict,
    chapters: list[dict],
    total_ms: int,
):
    """在画面底部 y=1041..1080 绘制视频内置 B站式分段跳转栏（y=1041..1046 未走进度槽 + y=1046..1080 各章节短标题与高亮）。"""
    W, H = canvas_rgba.size
    d = ImageDraw.Draw(canvas_rgba)
    tot = max(1, int(total_ms))
    cur_act = item.get("act", "")

    d.rectangle([0, 1041, W, 1046], fill=(255, 255, 255, 52))
    d.rectangle([0, 1046, W, H], fill=(11, 9, 20, 225))

    p_bold, idx_bold = find_font(True)
    f_16 = ImageFont.truetype(p_bold, 16, index=idx_bold) if p_bold else ImageFont.load_default()
    f_15 = ImageFont.truetype(p_bold, 15, index=idx_bold) if p_bold else ImageFont.load_default()
    f_13 = ImageFont.truetype(p_bold, 13, index=idx_bold) if p_bold else ImageFont.load_default()

    for idx_c, ch in enumerate(chapters):
        x0 = int(round(W * ch["start_ms"] / tot))
        x1 = W if idx_c == len(chapters) - 1 else int(round(W * ch["end_ms"] / tot))
        seg_w = max(1, x1 - x0)
        is_active = (ch["act"] == cur_act)
        if is_active:
            d.rectangle([x0, 1046, x1 - 1, H], fill=(112, 20, 48, 238))
        if idx_c > 0:
            d.line([(x0, 1051), (x0, 1075)], fill=(86, 84, 96, 235), width=1)

        label = ch["short"]
        font_use = f_16
        for cand_f in (f_16, f_15, f_13):
            font_use = cand_f
            if d.textlength(label, font=cand_f) <= seg_w - 10:
                break
        while len(label) > 2 and d.textlength(label, font=font_use) > seg_w - 8:
            label = label[:-1]
        if seg_w >= 34:
            txt_col = (253, 224, 71, 255) if is_active else (226, 232, 240, 210)
            d.text((x0 + seg_w // 2, 1063), label, fill=txt_col, font=font_use, anchor="mm")


RANK_BOARDS = {
    "L1": (
        "第 1 关  小水沟排行",
        "得分 = 参考 ¥3,510 ÷ 造价 × 100",
        [
            ("Opus", "Claude Opus 5.5", "¥3,532", 99.38, False),
            ("Sol", "GPT-6.2 Sol", "¥3,562", 98.54, False),
            ("Gemini", "Gemini 4 Argon", "¥3,756", 93.46, False),
            ("Astra", "GPT-6 Astra", "¥3,832", 91.58, False),
            ("Grok", "Grok 4.7", "¥3,846", 91.25, False),
            ("豆包", "豆包 Seed Evolving", "¥3,882", 90.40, False),
            ("混元", "腾讯混元 Hy4", "¥4,113", 85.33, False),
            ("SenseNova", "SenseNova 6.9 Flash", "¥4,818", 72.85, True),
            ("DeepSeek", "DeepSeek V4.1 Flash", "¥5,238", 67.01, False),
            ("Kimi", "Kimi K3.1 Pro", "¥6,065", 57.87, False),
        ],
    ),
    "L2": (
        "第 2 关  大峡谷排行",
        "参考造价 ¥10,617   单关国产第 1",
        [
            ("Sol", "GPT-6.2 Sol", "¥7,702", 137.85, False),
            ("Opus", "Claude Opus 5.5", "¥9,237", 114.93, False),
            ("Astra", "GPT-6 Astra", "¥11,061", 95.99, False),
            ("Gemini", "Gemini 4 Argon", "¥13,608", 78.02, False),
            ("Grok", "Grok 4.7", "¥15,450", 68.72, False),
            ("SenseNova", "SenseNova 6.9 Flash", "¥17,828", 59.55, True),
            ("Kimi", "Kimi K3.1 Pro", "¥18,338", 57.90, False),
            ("豆包", "豆包 Seed Evolving", "¥20,128", 52.75, False),
            ("DeepSeek", "DeepSeek V4.1 Flash", "¥20,128", 52.75, False),
            ("混元", "腾讯混元 Hy4", "¥21,656", 49.02, False),
        ],
    ),
    "L3": (
        "第 3 关  早高峰排行",
        "参考造价 ¥7,967   预算上限 ¥18,000",
        [
            ("Sol", "GPT-6.2 Sol", "¥7,715", 103.27, False),
            ("Opus", "Claude Opus 5.5", "¥7,812", 101.99, False),
            ("Astra", "GPT-6 Astra", "¥9,008", 88.45, False),
            ("Gemini", "Gemini 4 Argon", "¥9,573", 83.22, False),
            ("Kimi", "Kimi K3.1 Pro", "¥9,922", 80.30, False),
            ("Grok", "Grok 4.7", "¥12,382", 64.35, False),
            ("DeepSeek", "DeepSeek V4.1 Flash", "¥15,707", 50.72, False),
            ("豆包", "豆包 Seed Evolving", "¥16,406", 48.56, False),
            ("混元", "腾讯混元 Hy4", "¥16,505", 48.27, False),
            ("SenseNova", "SenseNova 6.9 Flash", "¥17,881", 44.56, True),
        ],
    ),
    "total_main": (
        "正赛 10 人总榜",
        "官方同口径评分",
        [
            ("Sol", "GPT-6.2 Sol", "过 6 关  总 ¥55,213", 102.67, False),
            ("Opus", "Claude Opus 5.5", "过 5 关  总 ¥63,816", 79.02, False),
            ("Astra", "GPT-6 Astra", "过 5 关  总 ¥85,122", 73.48, False),
            ("Gemini", "Gemini 4 Argon", "过 3 关  总 ¥52,140", 45.31, False),
            ("Grok", "Grok 4.7", "过 3 关  总 ¥55,355", 35.62, False),
            ("Kimi", "Kimi K3.1 Pro", "过 3 关  总 ¥58,365", 32.47, False),
            ("混元", "腾讯混元 Hy4", "过 3 关  总 ¥65,209", 31.45, False),
            ("豆包", "豆包 Seed Evolving", "过 3 关  总 ¥59,441", 30.96, False),
            ("SenseNova", "SenseNova 6.9 Flash", "过 3 关  桥 ¥64,368", 29.25, True),
            ("DeepSeek", "DeepSeek V4.1 Flash", "过 3 关  总 ¥60,412", 27.93, False),
        ],
    ),
    "total_overtime": (
        "加时赛参照总榜",
        "参照榜国产第 1",
        [
            ("Sol", "GPT-6.2 Sol", "过 6 关  总 ¥55,213", 102.67, False),
            ("Opus", "Claude Opus 5.5", "过 5 关  总 ¥63,816", 79.02, False),
            ("Astra", "GPT-6 Astra", "过 5 关  总 ¥85,122", 73.48, False),
            ("Gemini", "Gemini 4 Argon", "过 3 关  总 ¥52,140", 45.31, False),
            ("Grok", "Grok 4.7", "过 3 关  总 ¥55,355", 35.62, False),
            ("SenseNova", "SenseNova 6.9 Flash", "加时 3 关  桥 ¥56,541", 32.63, True),
            ("Kimi", "Kimi K3.1 Pro", "过 3 关  总 ¥58,365", 32.47, False),
            ("混元", "腾讯混元 Hy4", "过 3 关  总 ¥65,209", 31.45, False),
            ("豆包", "豆包 Seed Evolving", "过 3 关  总 ¥59,441", 30.96, False),
            ("DeepSeek", "DeepSeek V4.1 Flash", "过 3 关  总 ¥60,412", 27.93, False),
        ],
    ),
}

AVATAR_PATHS = {
    "SenseNova": "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png",
    "Sol": "art/guest_expressions/Sol/头像_圆.png",
    "Opus": "art/guest_expressions/Opus/头像.png",
    "Astra": "art/guest_expressions/Astra/头像_圆.png",
    "Gemini": "art/guest_expressions/Gemini/头像.png",
    "Grok": "art/guest_expressions/Grok/头像.png",
    "豆包": "art/guest_expressions/豆包/常态.png",
    "混元": "art/guest_expressions/混元/头像_圆.png",
    "DeepSeek": "art/guest_expressions/DeepSeek/头像.png",
    "Kimi": "art/guest_expressions/Kimi/头像.png",
    "Hydrogen": "art/guest_expressions/Hydrogen/头像.png",
    "Fable": "art/guest_expressions/Fable/头像.png",
    "Carbon": "art/guest_expressions/Gemini/头像.png",
    "GLM": "art/guest_expressions/GLM/头像.png",
    "Qwen": "art/guest_expressions/Qwen/头像.png",
    "MiMo": "art/guest_expressions/MiMo/头像.png",
}

_RANK_AVATAR_CACHE: dict[tuple[str, int], Image.Image] = {}


def _get_circle_avatar(name: str, size: int) -> Image.Image | None:
    key = (name, size)
    if key in _RANK_AVATAR_CACHE:
        return _RANK_AVATAR_CACHE[key]
    rel = AVATAR_PATHS.get(name)
    if not rel or not (ROOT / rel).is_file():
        return None
    im = Image.open(ROOT / rel).convert("RGBA")
    w, h = im.size
    if h > w * 1.15:
        side = min(w, int(h * 0.65))
        im = im.crop(((w - side) // 2, max(0, int(h * 0.04)), (w - side) // 2 + side, max(0, int(h * 0.04)) + side))
    im = im.resize((size - 4, size - 4), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size - 4, size - 4), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 5, size - 5], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    border_col = (251, 113, 133, 255) if name == "SenseNova" else (148, 163, 184, 180)
    ImageDraw.Draw(out).ellipse([0, 0, size - 1, size - 1], fill=(15, 23, 42, 255), outline=border_col, width=2)
    out.paste(im, (2, 2), mask)
    _RANK_AVATAR_CACHE[key] = out
    return out


def draw_left_rank_sidebar(canvas_rgba: Image.Image, board_key: str) -> None:
    """在左侧绘制加宽 460px 高可读性半透黑底 10 人排行栏（完整官方版本号 + 每关造价 ¥ + 手机清晰字号）。"""
    if board_key not in RANK_BOARDS:
        return
    title, sub_note, entries = RANK_BOARDS[board_key]
    bx, by, bw, bh = 22, 134, 460, 770
    d = ImageDraw.Draw(canvas_rgba)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=20, fill=(10, 14, 24, 232), outline=(148, 163, 184, 120), width=2)

    p_bold, idx_bold = find_font(True)
    p_reg, idx_reg = find_font(False)
    f_title = ImageFont.truetype(p_bold, 24, index=idx_bold) if p_bold else ImageFont.load_default()
    f_subh = ImageFont.truetype(p_reg, 17, index=idx_reg) if p_reg else ImageFont.load_default()
    f_rank = ImageFont.truetype(p_bold, 19, index=idx_bold) if p_bold else ImageFont.load_default()
    f_name = ImageFont.truetype(p_bold, 20, index=idx_bold) if p_bold else ImageFont.load_default()
    f_cost = ImageFont.truetype(p_reg, 17, index=idx_reg) if p_reg else ImageFont.load_default()
    f_score = ImageFont.truetype(p_bold, 22, index=idx_bold) if p_bold else ImageFont.load_default()

    d.rounded_rectangle([bx + 16, by + 14, bx + 23, by + 62], radius=3, fill=(225, 29, 72, 255))
    d.text((bx + 34, by + 27), title, fill=(248, 250, 252, 255), font=f_title, anchor="lm")
    d.text((bx + 34, by + 54), sub_note, fill=(253, 224, 71, 235), font=f_subh, anchor="lm")
    d.line([(bx + 16, by + 74), (bx + bw - 16, by + 74)], fill=(51, 65, 85, 220), width=1)

    max_sc = max(sc for _, _, _, sc, _ in entries) or 100.0
    row_h = 68
    y0 = by + 82
    for idx_r, (av_key, full_name, cost_txt, sc, is_sn) in enumerate(entries, start=1):
        ry = y0 + (idx_r - 1) * row_h
        if is_sn:
            d.rounded_rectangle([bx + 10, ry, bx + bw - 10, ry + 62], radius=12, fill=(88, 20, 44, 242), outline=(250, 204, 21, 245), width=2)
        else:
            d.rounded_rectangle([bx + 10, ry, bx + bw - 10, ry + 62], radius=10, fill=(20, 27, 44, 222))
        r_col = (253, 224, 71, 255) if is_sn else (148, 163, 184, 225)
        d.text((bx + 28, ry + 31), f"#{idx_r}", fill=r_col, font=f_rank, anchor="mm")
        av = _get_circle_avatar(av_key, 44)
        if av is not None:
            canvas_rgba.alpha_composite(av, (bx + 48, ry + 9))
        n_col = (255, 255, 255, 255) if is_sn else (241, 245, 249, 248)
        d.text((bx + 102, ry + 18), full_name, fill=n_col, font=f_name, anchor="lm")
        c_col = (254, 205, 211, 245) if is_sn else (148, 163, 184, 235)
        d.text((bx + 102, ry + 41), cost_txt, fill=c_col, font=f_cost, anchor="lm")
        d.text((bx + bw - 18, ry + 20), f"{sc:.2f}", fill=(253, 224, 71, 255) if is_sn else (226, 232, 240, 245), font=f_score, anchor="rm")
        bar_x0, bar_x1, bar_y = bx + 296, bx + bw - 18, ry + 42
        d.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 7], radius=3, fill=(54, 64, 86, 230))
        fill_w = max(8, int(round((bar_x1 - bar_x0) * (sc / max_sc))))
        bar_col = (251, 113, 133, 255) if is_sn else (56, 189, 248, 220)
        d.rounded_rectangle([bar_x0, bar_y, bar_x0 + fill_w, bar_y + 7], radius=3, fill=bar_col)


def draw_minimal_pills_and_stamp(canvas_rgba: Image.Image, item: dict) -> None:
    """绘制极简右上角数字角标、左上口径小字与高燃倾斜印章。"""
    d = ImageDraw.Draw(canvas_rgba)
    p_bold, idx_bold = find_font(True)
    p_reg, idx_reg = find_font(False)
    pill_txt = (item.get("top_pill") or "").strip()
    if pill_txt:
        f_p = ImageFont.truetype(p_bold, 24, index=idx_bold) if p_bold else ImageFont.load_default()
        tw = int(d.textlength(pill_txt, font=f_p))
        pw, ph = tw + 38, 44
        px, py = 1888 - pw, 26
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=(10, 14, 24, 215))
        d.rectangle([px, py + 8, px + 5, py + ph - 8], fill=(250, 204, 21, 255))
        d.text((px + 22, py + ph // 2), pill_txt, fill=(254, 240, 138, 255), font=f_p, anchor="lm")

    disc = (item.get("disclaimer") or "").strip()
    if disc:
        f_d = ImageFont.truetype(p_reg, 18, index=idx_reg) if p_reg else ImageFont.load_default()
        d.text((30, 32), disc, fill=(226, 232, 240, 195), font=f_d, anchor="lm", stroke_width=3, stroke_fill=(8, 12, 22, 210))

    stamp_txt = (item.get("big_stamp") or "").strip()
    if stamp_txt and item.get("stamp_at_s") is None:
        f_s = ImageFont.truetype(p_bold, 66, index=idx_bold) if p_bold else ImageFont.load_default()
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        sw = int(ImageDraw.Draw(dummy).textlength(stamp_txt, font=f_s)) + 80
        box = Image.new("RGBA", (sw, 130), (0, 0, 0, 0))
        bd = ImageDraw.Draw(box)
        bd.text((sw // 2 + 4, 69), stamp_txt, fill=(6, 78, 59, 190), font=f_s, anchor="mm", stroke_width=10, stroke_fill=(6, 78, 59, 210))
        bd.text((sw // 2, 65), stamp_txt, fill=(255, 255, 255, 255), font=f_s, anchor="mm", stroke_width=7, stroke_fill=(16, 185, 129, 255))
        rot = box.rotate(-4.0, resample=Image.Resampling.BICUBIC, expand=True)
        if item.get("stamp_pos") == "right_pane":
            scx, scy = 1485, 345
        else:
            scx, scy = 960, 255
        canvas_rgba.alpha_composite(rot, (scx - rot.width // 2, scy - rot.height // 2))


def build_extra_timed_overlays(item: dict, dur_s: float) -> list[tuple[Image.Image, int, int, float, float, int]]:
    """生成关卡入场铭牌（1.5s–2.4s）与首次「最大受力」新手引导提示。"""
    out: list[tuple[Image.Image, int, int, float, float, int]] = []
    p_bold, idx_bold = find_font(True)
    p_reg, idx_reg = find_font(False)

    lb = item.get("level_banner")
    if isinstance(lb, dict) and lb.get("num"):
        f_num = ImageFont.truetype(p_bold, 24, index=idx_bold)
        f_nm = ImageFont.truetype(p_bold, 38, index=idx_bold)
        f_meta = ImageFont.truetype(p_reg, 22, index=idx_reg)
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dummy)
        w1 = int(dd.textlength(f"{lb['num']}  {lb.get('name', '')}", font=f_nm))
        w2 = int(dd.textlength(lb.get("meta", ""), font=f_meta))
        bw = max(w1, w2) + 64
        bh = 104
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=12, fill=(10, 14, 24, 224))
        d.rectangle([0, 14, 7, bh - 14], fill=(250, 204, 21, 255))
        d.text((28, 34), f"{lb['num']}  {lb.get('name', '')}", fill=(255, 255, 255, 255), font=f_nm, anchor="lm")
        if lb.get("meta"):
            d.text((28, 76), lb["meta"], fill=(203, 213, 225, 240), font=f_meta, anchor="lm")
        out.append((im, 1888 - bw, 28, 0.12, min(dur_s, 2.55), 1))

    ht = item.get("hud_tooltip")
    if isinstance(ht, dict) and ht.get("desc"):
        f_t = ImageFont.truetype(p_bold, 22, index=idx_bold)
        f_d = ImageFont.truetype(p_reg, 20, index=idx_reg)
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dummy)
        tw = max(int(dd.textlength(ht.get("title", ""), font=f_t)), int(dd.textlength(ht["desc"], font=f_d)))
        bw, bh = tw + 46, 82
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 10, bw - 1, bh - 1], radius=12, fill=(10, 22, 38, 232), outline=(56, 189, 248, 210), width=2)
        d.polygon([(38, 10), (50, 0), (62, 10)], fill=(56, 189, 248, 235))
        d.text((22, 33), ht.get("title", "最大受力"), fill=(125, 211, 252, 255), font=f_t, anchor="lm")
        d.text((22, 60), ht["desc"], fill=(241, 245, 249, 248), font=f_d, anchor="lm")
        at_s = float(ht.get("at_s", 0.5))
        end_s = min(dur_s, at_s + float(ht.get("dur_s", 3.5)))
        out.append((im, 28, 102, at_s, end_s, -1))

    stamp_txt = (item.get("big_stamp") or "").strip()
    if stamp_txt and item.get("stamp_at_s") is not None:
        f_s = ImageFont.truetype(p_bold, 66, index=idx_bold) if p_bold else ImageFont.load_default()
        dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        sw = int(ImageDraw.Draw(dummy).textlength(stamp_txt, font=f_s)) + 80
        box = Image.new("RGBA", (sw, 130), (0, 0, 0, 0))
        bd = ImageDraw.Draw(box)
        bd.text((sw // 2 + 4, 69), stamp_txt, fill=(6, 78, 59, 190), font=f_s, anchor="mm", stroke_width=10, stroke_fill=(6, 78, 59, 210))
        bd.text((sw // 2, 65), stamp_txt, fill=(255, 255, 255, 255), font=f_s, anchor="mm", stroke_width=7, stroke_fill=(16, 185, 129, 255))
        rot = box.rotate(-4.0, resample=Image.Resampling.BICUBIC, expand=True)
        scx, scy = (1485, 345) if item.get("stamp_pos") == "right_pane" else (960, 255)
        at_s = max(0.05, float(item["stamp_at_s"]))
        out.append((rot, scx - rot.width // 2, scy - rot.height // 2, at_s, dur_s, 0))
    return out


def build_popup_overlays(item: dict, dur_s: float) -> list[tuple[Image.Image, int, int, float, float, int]]:
    """生成原片同款滑入情景动效弹窗：[(rgba_img, x, y, at_s, end_s, slide_dir), ...]。"""
    pops = item.get("popups") or []
    if not pops:
        return []
    p_bold, idx_bold = find_font(True)
    f_pop = ImageFont.truetype(p_bold, 28, index=idx_bold) if p_bold else ImageFont.load_default()
    f_comic = ImageFont.truetype(p_bold, 38, index=idx_bold) if p_bold else ImageFont.load_default()

    STYLES = {
        "alert": ((34, 12, 22, 236), (239, 68, 68, 255), (254, 202, 202, 255)),
        "info":  ((12, 20, 36, 236), (56, 189, 248, 255), (224, 242, 254, 255)),
        "win":   ((10, 32, 24, 236), (16, 185, 129, 255), (167, 243, 208, 255)),
    }
    has_rank = bool(item.get("rank_board"))
    has_top_pill = bool((item.get("top_pill") or "").strip())
    cnt_by_side = {"tl": 0, "tr": 0, "tc": 0}
    out = []

    for pop in pops:
        txt = (pop.get("text") or "").strip()
        if not txt:
            continue
        st = pop.get("style", "info")
        at_s = max(0.05, float(pop.get("at_s", 0.3)))
        p_dur = float(pop.get("dur_s", max(2.2, dur_s - at_s)))
        end_s = min(dur_s, at_s + p_dur)
        if end_s <= at_s + 0.25:
            continue

        pos = pop.get("pos") or ("tr" if has_rank else "tl")
        if has_rank and pos == "tl":
            pos = "tr"

        if st == "comic":
            dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
            bb = ImageDraw.Draw(dummy).textbbox((0, 0), txt, font=f_comic)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            box = Image.new("RGBA", (tw + 44, th + 32), (0, 0, 0, 0))
            bd = ImageDraw.Draw(box)
            bd.text((box.width // 2 + 3, box.height // 2 + 3), txt, fill=(0, 0, 0, 210), font=f_comic, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 220))
            bd.text((box.width // 2, box.height // 2), txt, fill=(253, 224, 71, 255), font=f_comic, anchor="mm", stroke_width=5, stroke_fill=(124, 45, 18, 255))
            im_pop = box.rotate(-3.5, resample=Image.Resampling.BICUBIC, expand=True)
        else:
            bg_c, bar_c, txt_c = STYLES.get(st, STYLES["info"])
            dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
            bb = ImageDraw.Draw(dummy).textbbox((0, 0), txt, font=f_pop)
            tw = bb[2] - bb[0]
            pw, ph = tw + 68, 56
            im_pop = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            pd = ImageDraw.Draw(im_pop)
            pd.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=14, fill=bg_c, outline=(bar_c[0], bar_c[1], bar_c[2], 195), width=2)
            pd.rounded_rectangle([12, 10, 20, ph - 10], radius=4, fill=bar_c)
            pd.text((34, ph // 2), txt, fill=txt_c, font=f_pop, anchor="lm")

        idx_side = cnt_by_side[pos]
        cnt_by_side[pos] += 1
        if pos == "tr":
            tx = 1884 - im_pop.width
            ty = 136 + idx_side * 68
            slide_dir = 1
        elif pos == "tc":
            tx = (1920 - im_pop.width) // 2
            ty = 175 + idx_side * 74
            slide_dir = 0
        else:
            tx = 32
            ty = 186 + idx_side * 68
            slide_dir = -1
        out.append((im_pop, tx, ty, at_s, end_s, slide_dir))
    return out


def _make_unboxed_sprite(
    spr: Image.Image,
    spk: str,
    target_h: int = 390,
    first_appear_org: str = "",
    side: str = "right",
) -> Image.Image:
    """V5.2 破框无盒角色透明立绘：彻底去掉方形边框，直接叠放柔软底影与微光轮廓，仅客串首秀贴极简无框名签。"""
    from PIL import ImageFilter

    bb = spr.getbbox()
    if bb:
        spr = spr.crop(bb)
    # If tall fullbody, keep upper half cleanly so character reads crisply in corner
    if spr.height > spr.width * 1.45:
        spr = spr.crop((0, 0, spr.width, int(spr.width * 1.25)))

    tw = max(40, int(round(spr.width * target_h / max(1, spr.height))))
    spr_rs = spr.resize((tw, target_h), Image.Resampling.LANCZOS)

    pad = 26
    canvas = Image.new("RGBA", (tw + pad * 2, target_h + pad * 2), (0, 0, 0, 0))
    # Soft dark drop shadow from alpha silhouette
    alpha = spr_rs.split()[3]
    shad = Image.new("RGBA", spr_rs.size, (8, 12, 22, 165))
    shad.putalpha(alpha.point(lambda a: int(a * 0.58)))
    shad_pad = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shad_pad.paste(shad, (pad + 4, pad + 8))
    shad_pad = shad_pad.filter(ImageFilter.GaussianBlur(radius=9))
    canvas.alpha_composite(shad_pad)
    canvas.alpha_composite(spr_rs, (pad, pad))

    # Minimal floating shoulder tag ONLY on guest AI's first appearance!
    if first_appear_org:
        col = SPEAKER_COLORS.get(spk, SPEAKER_COLORS["SenseNova"])["hex"]
        p_bold, idx_bold = find_font(True)
        p_reg, idx_reg = find_font(False)
        f_nm = ImageFont.truetype(p_bold, 24, index=idx_bold)
        f_org = ImageFont.truetype(p_reg, 17, index=idx_reg)
        d = ImageDraw.Draw(canvas)
        w_t = max(int(d.textlength(spk, font=f_nm)), int(d.textlength(first_appear_org, font=f_org))) + 34
        h_t = 58
        tx = pad + 8 if side == "left" else max(pad, canvas.width - pad - w_t - 8)
        ty = canvas.height - pad - h_t - 8
        d.rounded_rectangle([tx, ty, tx + w_t, ty + h_t], radius=10, fill=(10, 14, 24, 228))
        d.rectangle([tx, ty + 8, tx + 5, ty + h_t - 8], fill=col)
        d.text((tx + 16, ty + 19), spk, fill=(255, 255, 255, 255), font=f_nm, anchor="lm")
        d.text((tx + 16, ty + 43), first_appear_org, fill=(148, 163, 184, 245), font=f_org, anchor="lm")
    return canvas


def render_phrase_subtitle_png(phrase_text: str, spk: str, quote_tag: str = "") -> Image.Image:
    """渲染原片同款短句单行无黑底描边字幕（彻底移除角色名小字胶囊！）。"""
    W, H = 1920, 1080
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p_bold, idx_bold = find_font(True)
    outline_col = SPEAKER_COLORS.get(spk, SPEAKER_COLORS["旁白"])["hex"]

    f_size = 46
    f_sub = ImageFont.truetype(p_bold, f_size, index=idx_bold) if p_bold else ImageFont.load_default()
    while f_size > 34 and d.textlength(phrase_text, font=f_sub) > 1340:
        f_size -= 2
        f_sub = ImageFont.truetype(p_bold, f_size, index=idx_bold)

    yy = H - 96
    if quote_tag:
        f_tag = ImageFont.truetype(p_bold, 20, index=idx_bold) if p_bold else ImageFont.load_default()
        bw = int(d.textlength(quote_tag, font=f_tag)) + 26
        bx = (W - bw) // 2
        by = yy - 62
        d.rounded_rectangle([bx, by, bx + bw, by + 29], radius=8, fill=(245, 196, 81, 240))
        d.text((bx + bw // 2, by + 14), quote_tag, fill=(15, 23, 42, 255), font=f_tag, anchor="mm")

    d.text((W // 2 + 2, yy + 3), phrase_text, fill=(0, 0, 0, 185), font=f_sub, anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0, 195))
    if spk == "旁白":
        d.text((W // 2, yy), phrase_text, fill="#FFFFFF", font=f_sub, anchor="mm", stroke_width=6, stroke_fill="#0B0F1A")
    else:
        d.text((W // 2, yy), phrase_text, fill="#FFFFFF", font=f_sub, anchor="mm", stroke_width=8, stroke_fill="#0B0F1A")
        d.text((W // 2, yy), phrase_text, fill="#FFFFFF", font=f_sub, anchor="mm", stroke_width=4, stroke_fill=outline_col)
    return layer


def build_stage_layers(
    item: dict,
    chapters: list[dict],
    total_ms: int,
    last_expr_map: dict[str, str] | None = None,
) -> tuple[Image.Image | None, tuple[Image.Image, int, int] | None, Image.Image]:
    """V5.2 破框三层合成（不含字幕，字幕改为动态短句层叠加）：
    1. listener_layer: 双人对话听话侧压暗无框立绘 (0.55亮度)；
    2. active_spr_tuple: 无论单人或双人，均走破框无盒透明立绘（绝不用 290x300 方框困住角色）；
    3. hud_layer: 左侧 460px 完整版本+造价排行栏 + 极简角标/印章 + 底部进度章节条。
    """
    W, H = 1920, 1080
    spk = item["speaker"]
    parsed_stage = parse_stage_pair(item.get("stage_pair", ""))
    is_dual = bool(parsed_stage)

    listener_layer: Image.Image | None = None
    for side, cname, is_bright in parsed_stage:
        if not is_bright:
            expr = (last_expr_map or {}).get(cname, "")
            lspr = load_char_default_sprite(cname, expr)
            if lspr is not None:
                if listener_layer is None:
                    listener_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                l_unbox = _make_unboxed_sprite(lspr, cname, target_h=355, first_appear_org="", side=side)
                l_dim = dim_rgba(l_unbox, brightness=0.55)
                sx = 12 if side == "left" else (W - l_dim.width - 12)
                sy = H - l_dim.height - 26
                listener_layer.alpha_composite(l_dim, (sx, sy))

    active_spr_tuple: tuple[Image.Image, int, int] | None = None
    spr = None if item.get("hide_overlay_sprite") else load_sprite_rgba(item)
    if spr is not None:
        side = item.get("side", "right")
        th = 375 if is_dual else 395
        unboxed = _make_unboxed_sprite(
            spr, spk, target_h=th,
            first_appear_org=(item.get("first_appear_org") or "").strip(),
            side=side,
        )
        sx = 12 if side == "left" else (W - unboxed.width - 12)
        sy = H - unboxed.height - 26
        active_spr_tuple = (unboxed, sx, sy)

    hud_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if item.get("rank_board"):
        draw_left_rank_sidebar(hud_layer, item["rank_board"])
    draw_minimal_pills_and_stamp(hud_layer, item)
    draw_bottom_chapter_bar(hud_layer, item, chapters=chapters, total_ms=total_ms)
    return listener_layer, active_spr_tuple, hud_layer


def generate_progress_and_chibi_assets(seg_dir: Path, chapters: list[dict], raw_dur_s: float = 0.0) -> tuple[Path, Path, int, Path]:
    """生成 30fps 底部进度条渐变图、无黄晕干净边缘真 4 帧迈腿走路序列（回退 12 帧弹性摇摆）、以及 MP4 内嵌章节元数据。"""
    import math
    import numpy as np

    bar = Image.new("RGBA", (1920, 5), (0, 0, 0, 0))
    bpx = bar.load()
    for x in range(1920):
        if x >= 1810:
            t = (x - 1810) / 109.0
            r = int(147 + (253 - 147) * t)
            g = int(51 + (224 - 51) * t)
            b = int(234 + (71 - 234) * t)
        else:
            t = x / 1809.0
            r = int(196 + (147 - 196) * t)
            g = int(30 + (51 - 30) * t)
            b = int(68 + (234 - 68) * t)
        for y in range(5):
            bpx[x, y] = (r, g, b, 245)
    bar_png = seg_dir / "progress_fill.png"
    bar.save(bar_png)

    cw, ch_h = 80, 60
    walk_dir = seg_dir / "chibi_walk"
    walk_dir.mkdir(parents=True, exist_ok=True)
    walk_seq_dir = ROOT / "art/sensenova-chan/01_三视图/A04_Q版走路序列帧"
    walk_files = [walk_seq_dir / f"walk_{i:02d}.png" for i in range(1, 5)]

    if all(p.is_file() for p in walk_files):
        target_h = 52
        dy_list = [0, -2, 0, -2]
        for fi, wp in enumerate(walk_files):
            raw = Image.open(wp).convert("RGBA")
            tw = max(24, int(round(raw.width * target_h / max(1, raw.height))))
            spr = raw.resize((tw, target_h), Image.Resampling.LANCZOS)
            arr_sm = np.array(spr)
            arr_sm[arr_sm[..., 3] < 18] = (0, 0, 0, 0)
            spr_clean = Image.fromarray(arr_sm)

            canvas = Image.new("RGBA", (cw, ch_h), (0, 0, 0, 0))
            px_x = (cw - spr_clean.width) // 2
            px_y = (ch_h - spr_clean.height + 2) + dy_list[fi]
            canvas.alpha_composite(spr_clean, (px_x, px_y))
            canvas.save(walk_dir / f"chibi_{fi:02d}.png")
        walk_fps = 8
    else:
        chibi_src_path = ROOT / "art/sensenova-chan/01_三视图/A04_Q版侧身_透明.png"
        if not chibi_src_path.is_file():
            chibi_src_path = ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/头像_圆.png"
        chibi_raw = Image.open(chibi_src_path).convert("RGBA")
        target_h = 52
        target_w = max(24, int(round(chibi_raw.width * target_h / max(1, chibi_raw.height))))
        base_chibi = chibi_raw.resize((target_w, target_h), Image.Resampling.LANCZOS)
        for fi in range(12):
            phase = 2.0 * math.pi * fi / 12.0
            angle = 4.5 * math.sin(phase)
            dy = -5.0 * abs(math.sin(phase))
            sy = 1.0 + 0.03 * math.cos(2.0 * phase)
            stretched_h = max(24, int(round(target_h * sy)))
            spr = base_chibi.resize((target_w, stretched_h), Image.Resampling.BICUBIC)
            spr_rot = spr.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            arr_sm = np.array(spr_rot)
            arr_sm[arr_sm[..., 3] < 18] = (0, 0, 0, 0)
            spr_rot_clean = Image.fromarray(arr_sm)
            canvas = Image.new("RGBA", (cw, ch_h), (0, 0, 0, 0))
            px_x = (cw - spr_rot_clean.width) // 2
            px_y = int(round((ch_h - spr_rot_clean.height + 2) + dy))
            canvas.alpha_composite(spr_rot_clean, (px_x, px_y))
            canvas.save(walk_dir / f"chibi_{fi:02d}.png")
        walk_fps = 12

    meta_lines = [";FFMETADATA1", ""]
    total_video_ms = int(round(raw_dur_s * 1000))
    for idx_ch, ch in enumerate(chapters):
        title_esc = ch["title"].replace("\\", "\\\\").replace("=", "\\=").replace(";", "\\;").replace("#", "\\#").replace("\n", " ")
        start_ms = min(int(ch["start_ms"]), max(0, total_video_ms - 1))
        end_ms = min(int(ch["end_ms"]), total_video_ms) if idx_ch < len(chapters) - 1 else total_video_ms
        if end_ms <= start_ms:
            end_ms = min(total_video_ms, start_ms + 1)
        meta_lines.extend([
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={start_ms}",
            f"END={end_ms}",
            f"title={title_esc}",
            "",
        ])
    ffmeta = seg_dir / "chapters.ffmeta"
    ffmeta.write_text("\n".join(meta_lines), encoding="utf-8")
    return bar_png, walk_dir / "chibi_%02d.png", walk_fps, ffmeta


def build_roughcut_preview(
    timeline: list[dict],
    base_dir: Path,
    master_wav: Path,
    out_dir: Path,
    total_ms: int,
    ep_tag: str = "EP09",
    seg_plan: list[dict] | None = None,
):
    seg_dir = out_dir / "_video_segs"
    seg_dir.mkdir(parents=True, exist_ok=True)
    if seg_plan is None:
        seg_plan = plan_video_segments(timeline, base_dir)

    chapters = build_chapters_from_timeline(timeline)
    seg_files = []
    last_expr_map: dict[str, str] = {}
    prev_act: str | None = None

    for item, seg in zip(timeline, seg_plan):
        dur_s = seg["dur_s"]
        is_act_boundary = (prev_act is not None and item["act"] != prev_act)
        prev_act = item["act"]

        # Optional mid-line expression swap for signature long character speeches
        swap_pair: tuple[Image.Image, int, int, float, str] | None = None
        lid = item["id"]
        work_item = dict(item)
        parsed_chk = parse_stage_pair(item.get("stage_pair", ""))
        is_dual_chk = bool(parsed_chk)
        if item["speaker"] != "旁白" and not item.get("hide_overlay_sprite") and lid in LINE_EXPR_SWAP and dur_s >= 2.2:
            expr_a, expr_b, frac = LINE_EXPR_SWAP[lid]
            spr_a = load_char_default_sprite(item["speaker"], expr_a)
            spr_b = load_char_default_sprite(item["speaker"], expr_b)
            if spr_a is not None and spr_b is not None:
                work_item["expression"] = expr_a
                if item["speaker"] == "SenseNova":
                    cs_path = ROOT / "art/sensenova-chan/06_视频立绘与表情/custom_scenes" / f"表情_{expr_a}.png"
                    if cs_path.is_file():
                        work_item["sprite"] = str(cs_path.relative_to(ROOT))
                    else:
                        work_item["sprite"] = f"art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova/{expr_a}.png"
                else:
                    work_item["sprite"] = f"art/guest_expressions/{item['speaker']}/{expr_a}.png"
                side_b = item.get("side", "right")
                th_b = 375 if is_dual_chk else 395
                b_img_final = _make_unboxed_sprite(spr_b, item["speaker"], target_h=th_b, first_appear_org="", side=side_b)
                sx_b = 12 if side_b == "left" else (1920 - b_img_final.width - 12)
                sy_b = 1080 - b_img_final.height - 26
                swap_t = round(max(0.6, min(dur_s - 0.6, dur_s * frac)), 3)
                swap_pair = (b_img_final, sx_b, sy_b, swap_t, expr_b)

        if work_item["speaker"] != "旁白" and work_item.get("expression"):
            last_expr_map[work_item["speaker"]] = work_item["expression"]

        bg_path = seg["bg_path"]
        media_key = seg["media_key"]
        is_video_bg = seg["is_video_bg"]
        start_s = seg["start_s"]
        seg_mp4 = seg_dir / f"seg_{item['idx']:03d}.mp4"
        fade_filter = ",fade=t=in:st=0:d=0.22" if is_act_boundary else ""
        cam_fx = (work_item.get("cam_fx") or "").strip().lower()
        pop_overlays = build_popup_overlays(work_item, dur_s) + build_extra_timed_overlays(work_item, dur_s)
        phrases = item.get("phrases") or [{"text": item["display_text"], "start_ms": 0, "end_ms": int(item["duration_ms"])}]
        speak_dur_s = int(item["duration_ms"]) / 1000.0

        if is_video_bg and bg_path is not None:
            listener_img, active_spr_tuple, hud_img = build_stage_layers(
                work_item, chapters=chapters, total_ms=total_ms, last_expr_map=last_expr_map
            )
            hud_png = seg_dir / f"hud_{item['idx']:03d}.png"
            hud_img.save(hud_png)

            loop_args = []
            tpad_filter = ",tpad=stop_mode=clone:stop_duration=0.35"
            bg_dim = ""
            # Zero zoompan! FFmpeg zoompan integer-pixel crop causes visible 3D panning jitter.
            zoom_filter = ""

            cmd = ["ffmpeg", "-y", "-v", "error", *loop_args, "-ss", f"{start_s:.3f}", "-i", str(bg_path)]
            f_parts = [f"[0:v]scale=1920:1080:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,fps=30{tpad_filter}{bg_dim}{zoom_filter}[cur0]"]
            cur_lbl = "[cur0]"
            inp_idx = 1

            if cam_fx == "flash_in":
                cmd += ["-f", "lavfi", "-t", "0.14", "-i", "color=c=white:s=1920x1080:r=30"]
                nxt_lbl = f"[cur{inp_idx}]"
                f_parts.append(f"[{inp_idx}:v]format=rgba,fade=t=out:st=0:d=0.14:alpha=1[fl];{cur_lbl}[fl]overlay=0:0:eof_action=pass:enable='lt(t,0.15)'{nxt_lbl}")
                cur_lbl = nxt_lbl
                inp_idx += 1

            for pi, (p_img, px, py, at_s, end_s, sdir) in enumerate(pop_overlays):
                pop_png = seg_dir / f"pop_{item['idx']:03d}_{pi}.png"
                p_img.save(pop_png)
                cmd += ["-loop", "1", "-i", str(pop_png)]
                nxt_lbl = f"[cur{inp_idx}]"
                x_expr = f"{px}+({sdir})*110*pow(max(0,1-(t-{at_s:.3f})/0.18),3)"
                f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=x='{x_expr}':y={py}:enable='between(t,{at_s:.3f},{end_s:.3f})':shortest=1{nxt_lbl}")
                cur_lbl = nxt_lbl
                inp_idx += 1

            if listener_img is not None:
                lst_png = seg_dir / f"lst_{item['idx']:03d}.png"
                listener_img.save(lst_png)
                cmd += ["-loop", "1", "-i", str(lst_png)]
                nxt_lbl = f"[cur{inp_idx}]"
                f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=0:0:shortest=1{nxt_lbl}")
                cur_lbl = nxt_lbl
                inp_idx += 1

            if active_spr_tuple is not None:
                act_img, asx, asy = active_spr_tuple
                act_png = seg_dir / f"act_{item['idx']:03d}.png"
                act_img.save(act_png)
                cmd += ["-loop", "1", "-i", str(act_png)]
                nxt_lbl = f"[cur{inp_idx}]"
                y_expr = f"{asy}+if(lt(t,0.20),34*pow(1-t/0.20,3),sin(t*3.2)*3)"
                en_a = f":enable='lt(t,{swap_pair[3]:.3f})'" if swap_pair is not None else ""
                f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=x={asx}:y='{y_expr}'{en_a}:shortest=1{nxt_lbl}")
                cur_lbl = nxt_lbl
                inp_idx += 1

                if swap_pair is not None:
                    b_img, bsx, bsy, st, expr_b = swap_pair
                    actb_png = seg_dir / f"actb_{item['idx']:03d}.png"
                    b_img.save(actb_png)
                    cmd += ["-loop", "1", "-i", str(actb_png)]
                    nxt_lbl = f"[cur{inp_idx}]"
                    yb_expr = f"{bsy}+if(lt(t-{st:.3f},0.14),22*pow(1-(t-{st:.3f})/0.14,3),sin(t*3.2)*3)"
                    f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=x={bsx}:y='{yb_expr}':enable='gte(t,{st:.3f})':shortest=1{nxt_lbl}")
                    cur_lbl = nxt_lbl
                    inp_idx += 1
                    last_expr_map[work_item["speaker"]] = expr_b

            # Static HUD layer (leaderboard, pills, chapter bar)
            cmd += ["-loop", "1", "-i", str(hud_png)]
            nxt_lbl = f"[cur{inp_idx}]"
            f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=0:0:shortest=1{nxt_lbl}")
            cur_lbl = nxt_lbl
            inp_idx += 1

            # Dynamic single-line phrase subtitles synced to speech timing!
            for phi, ph in enumerate(phrases):
                p_img = render_phrase_subtitle_png(ph["text"], work_item["speaker"], work_item.get("quote_tag", "") if phi == 0 else "")
                p_png = seg_dir / f"sub_{item['idx']:03d}_p{phi}.png"
                p_img.save(p_png)
                cmd += ["-loop", "1", "-i", str(p_png)]
                ps = max(0.0, ph["start_ms"] / 1000.0)
                pe = min(speak_dur_s + 0.15, ph["end_ms"] / 1000.0)
                # Last phrase holds briefly into pause (except final 2.5s warm fade-out tail!)
                if phi == len(phrases) - 1 and dur_s - speak_dur_s <= 0.6:
                    pe = dur_s
                is_last = (phi == len(phrases) - 1)
                nxt_lbl = "[v]" if is_last else f"[cur{inp_idx}]"
                tail_fx = (fade_filter + ",scale=in_range=auto:out_range=tv:out_color_matrix=bt709,format=yuv420p") if is_last else ""
                f_parts.append(f"{cur_lbl}[{inp_idx}:v]overlay=0:0:enable='between(t,{ps:.3f},{pe:.3f})':shortest=1{tail_fx}{nxt_lbl}")
                cur_lbl = nxt_lbl
                inp_idx += 1

            cmd += [
                "-t", f"{dur_s:.3f}",
                "-filter_complex", ";".join(f_parts),
                "-map", "[v]", "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "30000",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                str(seg_mp4),
            ]
            subprocess.run(cmd, check=True)
        else:
            if bg_path and bg_path.is_file():
                base_im = Image.open(bg_path).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
            else:
                base_im = Image.new("RGBA", (1920, 1080), (18, 16, 27, 255))
            listener_img, active_spr_tuple, hud_img = build_stage_layers(
                work_item, chapters=chapters, total_ms=total_ms, last_expr_map=last_expr_map
            )
            if listener_img is not None:
                base_im.alpha_composite(listener_img)
            if active_spr_tuple is not None:
                act_img, asx, asy = active_spr_tuple
                base_im.alpha_composite(act_img, (asx, asy))
            base_im.alpha_composite(hud_img)
            base_im.alpha_composite(render_phrase_subtitle_png(phrases[0]["text"], work_item["speaker"], work_item.get("quote_tag", "")))
            comp_png = seg_dir / f"comp_{item['idx']:03d}.png"
            base_im.convert("RGB").save(comp_png, "JPEG", quality=93)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-loop", "1", "-i", str(comp_png),
                "-t", f"{dur_s:.3f}",
                "-vf", f"fps=30{fade_filter},scale=1920:1080:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1",
                "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "30000",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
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

    raw_dur_s = float(
        subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(raw_v),
        ], text=True).strip()
    )
    total_s = max(1.0, total_ms / 1000.0)
    if abs(raw_dur_s - total_s) > 2.0:
        raise RuntimeError(f"Concat raw_v duration mismatch: raw_v={raw_dur_s:.3f}s vs expected={total_s:.3f}s")

    preview_mp4 = out_dir / f"{ep_tag}_final_preview.mp4"
    bar_png, chibi_pat, walk_fps, ffmeta = generate_progress_and_chibi_assets(seg_dir, chapters, raw_dur_s=raw_dur_s)
    fc_bottom = (
        f"[0:v]fps=30:round=near[v0];"
        f"[v0][1:v]overlay=x='-1920+(t/{total_s:.3f})*1920':y=1041:shortest=1[vbar];"
        f"[vbar][2:v]overlay=x='max(2,min(1920-w-2,(t/{total_s:.3f})*1920-w/2))':y=983:shortest=1[vout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_v),
        "-loop", "1", "-i", str(bar_png),
        "-stream_loop", "-1", "-framerate", str(walk_fps), "-i", str(chibi_pat),
        "-i", str(master_wav),
        "-i", str(ffmeta),
        "-filter_complex", fc_bottom,
        "-map", "[vout]", "-map", "3:a", "-map_metadata", "4",
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "30000",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest",
        str(preview_mp4),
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

    timeline, total_ms = build_timeline_and_subtitles(manifest, ep_tag, out_dir, base_dir=base_dir)
    seg_plan = plan_video_segments(timeline, base_dir)
    voice_wav = build_voice_stem(timeline, stems_dir)
    bgm_wav = build_bgm_stem(timeline, base_dir, stems_dir, total_ms)
    sfx_wav = build_sfx_stem(timeline, base_dir, stems_dir, total_ms, seg_plan=seg_plan)
    master_wav = build_master_audio(voice_wav, bgm_wav, sfx_wav, out_dir, total_ms, ep_tag=ep_tag)

    if not skip_video:
        build_roughcut_preview(timeline, base_dir, master_wav, out_dir, total_ms, ep_tag=ep_tag, seg_plan=seg_plan)


def cli_main(base_dir: Path, ep_tag: str):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-video", action="store_true", help="仅生成字幕、CSV、分轨与成品混音，不合成预览 MP4")
    args = ap.parse_args()
    run_mix_and_roughcut(base_dir, ep_tag, skip_video=args.skip_video)
