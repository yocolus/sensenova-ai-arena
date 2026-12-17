#!/usr/bin/env python3
"""EP14 工业化配音与质检管线（供 video_ep09 / video_ep11 调用）。

特性：
1. 运行前强制调用 validate_tts_script.py 拦截违禁词（slow/steady/calm/relaxed/gentle 等）与男声穿帮；
2. 旁白：Gemini TTS Charon（1.0×，EP14 # Style + # Transcript 纯英文短标签，3 候选防复读 + faster-whisper 质检 + 5.1–6.0 音节/秒归中 + 句中停顿压缩 + acompressor + -16 LUFS）；
3. 角色（零撞车全女声）：
   - Nova 娘：Breeze `voc_a9qfvny3tuky`（可 NOVA_BREEZE_VOICE_ID 覆盖）→ Gemini `Kore` → Edge 全女声兜底；
   - 客串 AI 娘：严格沿用 PROJECT_SPEC.md 对应女声（豆包支持火山 seed-tts-2.0，其余支持 Breeze / Gemini 独立女声 / Edge 全女声）；
4. 支持 `--dry-run`、`--limit N` 与 `--preview-macos-say`（无 API Key 时用 macOS 语音走完完整后期与合成链路验收）。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from validate_tts_script import validate_file  # noqa: E402

PRONUNCIATIONS = {
    "Opus": 'Pronounce "Opus" like the English word opus: OH-pus.',
    "Astra": 'Pronounce "Astra" as AH-struh.',
    "G P T": 'Say "G P T" as three letters: G, P, T.',
    "SenseNova": 'Pronounce "SenseNova" as Sense-NO-vah.',
    "Nova": 'Pronounce "Nova" as NO-vah.',
    "DeepSeek": 'Pronounce "DeepSeek" as Deep-Seek.',
    "Gemini": 'Pronounce "Gemini" as JEM-ih-nye.',
    "Sol": 'Pronounce "Sol" as Sohl.',
    "Kee mee": 'Say "Kee mee" smoothly as one English name KEE-mee.',
    "MiMo": 'Pronounce "MiMo" as MEE-moh.',
    "Grok": 'Pronounce "Grok" as Grok.',
    "S H A": 'Say "S H A" as three English letters: S, H, A.',
    "C P U": 'Say "C P U" as three English letters: C, P, U.',
    "A I": 'Say "A I" as two English letters: A, I.',
    "date": 'Pronounce "date" as the English word date.',
    "clock dot JSON": 'Pronounce "clock dot JSON" clearly as clock dot jay-son.',
}

RETRY_GUARDS = [
    "Read the transcript exactly once from start to end; never repeat or add any words.",
    "One single reading only, then stop immediately.",
    "Say each sentence once cleanly without repeating phrases.",
]

VOICE_SPEC = {
    "旁白": {
        "gemini": "Charon",
        "edge": "zh-CN-YunxiNeural",
        "is_char": False,
        "breeze_id": "",
        "persona": "",
    },
    "Nova娘": {
        "gemini": "Kore",
        "edge": "zh-CN-XiaochenNeural",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": os.environ.get("NOVA_BREEZE_VOICE_ID", "voc_a9qfvny3tuky"),
        "persona": "二十一岁左右的视觉实验室学姐，声音清亮干练、口语接地气、不端着；认真汇报时条理清楚，被拆穿看错表或嘴硬甩锅时语气微虚但死撑镇定，不卖萌、不嘶吼。",
    },
    "DeepSeek": {
        "gemini": "Leda",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_u3nxkd5578wc",
        "persona": "十六到十九岁的干脆快嘴邻家少女，干净清脆，精打细算，带点不服气的嘴硬。",
    },
    "豆包": {
        "gemini": "Aoede",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "volc_id": "zh_female_shuangkuaisisi_uranus_bigtts",
        "breeze_id": "",
        "persona": "元气开朗的邻家女生，爽快自然，喜欢打趣吐槽。",
    },
    "Kimi": {
        "gemini": "Callirrhoe",
        "edge": "zh-CN-XiaohanNeural",
        "edge_fallback": "zh-TW-HsiaoYuNeural",
        "is_char": True,
        "breeze_id": "voc_7jsxftc2rm3n",
        "persona": "十七到二十岁清冷知性的文艺少女，吐字清晰，遇到不科学战绩时有点无语。",
    },
    "Opus": {
        "gemini": "Vindemiatrix",
        "edge": "zh-CN-XiaoruiNeural",
        "edge_fallback": "zh-TW-HsiaoChenNeural",
        "is_char": True,
        "breeze_id": "voc_b86bfwct4cjn",
        "persona": "二十二到二十五岁的名门大小姐，清冷端庄有书卷气，礼貌克制里带一点意外。",
    },
    "Astra": {
        "gemini": "Despina",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_jgkfvjryu84b",
        "persona": "二十三到二十六岁从容清亮的年轻女工程师，自信淡定。",
    },
    "Sol": {
        "gemini": "Zephyr",
        "edge": "zh-CN-XiaoshuangNeural",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_6t8vrjmcq4cy",
        "persona": "元气软萌又机灵的小女孩，声音清脆明亮。",
    },
}

_WHISPER_MODEL = None


def count_syllables(text: str) -> int:
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_words = len(re.findall(r"[A-Za-z0-9]+", text))
    return max(1, zh + en_words)


def build_ep14_narrator_prompt(tts_text: str, tone_en: str, attempt: int = 0) -> str:
    pron_hints = [rule for kw, rule in PRONUNCIATIONS.items() if kw in tts_text]
    guard = RETRY_GUARDS[attempt % len(RETRY_GUARDS)]
    style_line = (
        f"energetic, fast-paced esports commentator, male, lively and punchy, {tone_en}. "
        f"{guard} " + " ".join(pron_hints)
    ).strip()
    return f"# Style\n{style_line}\n\n# Transcript\n{tts_text}"


def synth_gemini_tts(tts_text: str, tone_en: str, speaker: str, out_wav: Path, attempt: int = 0) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return False
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return False

    spec = VOICE_SPEC[speaker]
    voice_name = spec["gemini"]
    if not spec["is_char"]:
        prompt = build_ep14_narrator_prompt(tts_text, tone_en, attempt=attempt)
    else:
        prompt = (
            f"# Style\nyoung female anime AI character voice, Mandarin Chinese, {tone_en}. "
            f"{RETRY_GUARDS[attempt % len(RETRY_GUARDS)]}\n\n# Transcript\n{tts_text}"
        )

    client = genai.Client(api_key=api_key)
    model = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                )
            ),
        ),
    )
    pcm = resp.candidates[0].content.parts[0].inline_data.data
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
    return True


def synth_breeze_tts(tts_text: str, tone_en: str, speaker: str, out_wav: Path) -> bool:
    api_key = os.environ.get("BREEZE_API_KEY")
    api_url = os.environ.get("BREEZE_TTS_URL", "")
    voice_id = VOICE_SPEC[speaker].get("breeze_id", "")
    if not api_key or not api_url or not voice_id:
        return False
    persona = VOICE_SPEC[speaker]["persona"]
    payload = json.dumps({
        "model": "breeze-tts-2",
        "voice_id": voice_id,
        "text": tts_text,
        "instruction": f"{persona} 这一句的语气：{tone_en}。",
        "guidance_scale": 2.5,
        "speed": 1.0,
    }).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        out_wav.write_bytes(resp.read())
    return True


def synth_volc_doubao(tts_text: str, out_wav: Path) -> bool:
    token = os.environ.get("VOLC_TTS_TOKEN")
    url = os.environ.get("VOLC_TTS_URL", "")
    if not token or not url:
        return False
    payload = json.dumps({
        "model": "seed-tts-2.0",
        "voice": VOICE_SPEC["豆包"]["volc_id"],
        "text": tts_text,
        "sample_rate": 24000,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        out_wav.write_bytes(resp.read())
    return True


async def synth_edge_tts(tts_text: str, speaker: str, out_mp3: Path):
    import edge_tts

    spec = VOICE_SPEC[speaker]
    voices = await edge_tts.list_voices()
    valid = {v["ShortName"]: v for v in voices}
    chosen = spec["edge"]
    if chosen not in valid:
        chosen = spec.get("edge_fallback", "zh-CN-XiaoyiNeural")
    if spec["is_char"]:
        gender = valid.get(chosen, {}).get("Gender", "Female")
        if gender != "Female":
            raise RuntimeError(f"禁止使用非女声 {chosen} ({gender}) 配角色 {speaker}")
    comm = edge_tts.Communicate(tts_text, voice=chosen)
    await comm.save(str(out_mp3))


def synth_macos_say_preview(tts_text: str, speaker: str, out_aiff: Path):
    say_bin = shutil.which("say")
    if not say_bin:
        raise RuntimeError("当前系统无 macOS say 命令")
    # 离线预览：旁白稍快男声/标准声，角色区分语速以验证端到端混音与时间轴
    rate = "215" if speaker == "旁白" else "205"
    voice = "Tingting"
    subprocess.run([say_bin, "-v", voice, "-r", rate, "-o", str(out_aiff), tts_text], check=True)


def get_whisper():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        from faster_whisper import WhisperModel
        _WHISPER_MODEL = WhisperModel("small", device="cpu", compute_type="int8")
    return _WHISPER_MODEL


def probe_duration_ms(wav_path: Path) -> int:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path),
    ]).decode().strip()
    return int(round(float(out) * 1000))


def whisper_qc(wav_path: Path, expected_text: str, run_asr: bool) -> dict:
    dur_s = probe_duration_ms(wav_path) / 1000.0
    exp_syl = count_syllables(expected_text)
    syl_per_s = exp_syl / max(0.2, dur_s)
    res = {
        "duration_s": round(dur_s, 3),
        "expected_syllables": exp_syl,
        "syl_per_s": round(syl_per_s, 2),
        "asr_chars": None,
        "repeat_suspect": False,
        "truncation_suspect": False,
        "qc_score": 0.0,
    }
    if run_asr:
        try:
            model = get_whisper()
            segs, _ = model.transcribe(str(wav_path), language="zh", beam_size=1)
            heard = "".join(s.text for s in segs)
            heard_syl = count_syllables(heard)
            res["asr_chars"] = heard_syl
            if heard_syl > exp_syl * 1.45 + 4:
                res["repeat_suspect"] = True
            if heard_syl < max(2, exp_syl * 0.55 - 2):
                res["truncation_suspect"] = True
        except Exception as e:
            res["asr_error"] = str(e)

    # Penalty score for candidate ranking (0 = ideal)
    penalty = 0.0
    if res["repeat_suspect"]:
        penalty += 20.0
    if res["truncation_suspect"]:
        penalty += 15.0
    if syl_per_s < 4.5 or syl_per_s > 6.8:
        penalty += abs(syl_per_s - 5.5) * 3.0
    res["qc_score"] = round(-penalty, 2)
    return res


def normalize_audio(src: Path, dst_wav: Path, is_character: bool, target_syl_rate: float | None = None):
    """EP14 后期管线：首尾去静音 + 句中长停顿压缩 + 语速微调 + acompressor + -16 LUFS 响度统一。"""
    filters = [
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB",
        "areverse",
        "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB",
        "areverse",
    ]
    if is_character:
        filters.append("atempo=1.10")
    elif target_syl_rate is not None:
        # 旁白统一 5.1-6.0 syl/s，仅对偏离句做温和校正（夹在 0.88..1.18 防止失真）
        if target_syl_rate < 5.1:
            tempo = min(1.18, max(1.02, 5.4 / max(2.5, target_syl_rate)))
            filters.append(f"atempo={tempo:.3f}")
        elif target_syl_rate > 6.0:
            tempo = max(0.88, min(0.98, 5.7 / target_syl_rate))
            filters.append(f"atempo={tempo:.3f}")

    filters.append("acompressor=threshold=-20dB:ratio=3:attack=5:release=80")
    filters.append("loudnorm=I=-16:TP=-1.5:LRA=7")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(src),
        "-af", ",".join(filters),
        "-ar", "48000", "-ac", "1",
        str(dst_wav),
    ], check=True)


async def run_pipeline(base_dir: Path, dry_run: bool = False, limit: int = 0, preview_macos_say: bool = False, use_whisper: bool = True, char_candidates: int = 3):
    lines_path = base_dir / "03_tts_lines.json"
    errs = validate_file(lines_path)
    if errs:
        raise SystemExit("❌ 校验未通过，阻断配音：\n  - " + "\n  - ".join(errs))

    rows = json.loads(lines_path.read_text(encoding="utf-8"))
    if limit > 0:
        rows = rows[:limit]

    raw_dir = base_dir / "audio_raw"
    norm_dir = base_dir / "audio_norm"
    manifest_path = base_dir / "audio_manifest.json"
    qc_path = base_dir / "audio_qc_report.json"

    if dry_run:
        has_gem = bool(os.environ.get("GEMINI_API_KEY"))
        has_brz = bool(os.environ.get("BREEZE_API_KEY"))
        print(f"[DRY-RUN] {base_dir.name}: 校验通过 {len(rows)} 句 | GEMINI={has_gem} | BREEZE={has_brz} | CHAR_CANDIDATES={char_candidates}")
        for r in rows[:5]:
            spk = r["speaker"]
            vspec = VOICE_SPEC[spk]
            edge_tag = "EdgeFemale" if vspec["is_char"] else "EdgeNarrator"
            route = f"Breeze({vspec['breeze_id']})" if (has_brz and vspec.get("breeze_id")) else (f"Gemini({vspec['gemini']})" if has_gem else f"{edge_tag}({vspec['edge']})")
            print(f"  - {r['id']} [{spk}] -> {route} | tone={r['tone_en']!r} | tts={r['tts_text'][:28]}...")
        return

    raw_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    qc_report = []

    for item in rows:
        lid = item["id"]
        spk = item["speaker"]
        is_char = VOICE_SPEC[spk]["is_char"]
        norm_wav = norm_dir / f"{lid}.wav"

        if not norm_wav.exists():
            src_to_norm: Path | None = None
            best_qc: dict = {}

            if preview_macos_say:
                aiff = raw_dir / f"{lid}.aiff"
                synth_macos_say_preview(item["tts_text"], spk, aiff)
                src_to_norm = aiff
                best_qc = {"engine": "macos_say_preview", "qc_score": 0.0}
            elif not is_char and os.environ.get("GEMINI_API_KEY"):
                # 旁白 3 候选 + Whisper 挑优
                cands = []
                for att in range(3):
                    cand_wav = raw_dir / f"{lid}_c{att}.wav"
                    if synth_gemini_tts(item["tts_text"], item["tone_en"], spk, cand_wav, attempt=att):
                        qc = whisper_qc(cand_wav, item["tts_text"], run_asr=use_whisper)
                        cands.append((cand_wav, qc))
                        if qc["qc_score"] == 0.0 and 5.0 <= qc["syl_per_s"] <= 6.1:
                            break
                cands.sort(key=lambda x: x[1]["qc_score"], reverse=True)
                src_to_norm, best_qc = cands[0]
                best_qc["engine"] = "gemini_charon"
            else:
                n_cand = max(1, char_candidates)
                cands = []
                used_engine = ""
                for att in range(n_cand):
                    cand_wav = raw_dir / f"{lid}_c{att}.wav"
                    engine_tag = ""
                    if spk == "豆包" and synth_volc_doubao(item["tts_text"], cand_wav):
                        engine_tag = "volc_seed_tts_2"
                    elif is_char and synth_breeze_tts(item["tts_text"], item["tone_en"], spk, cand_wav):
                        engine_tag = f"breeze_{VOICE_SPEC[spk]['breeze_id']}"
                    elif os.environ.get("GEMINI_API_KEY") and synth_gemini_tts(item["tts_text"], item["tone_en"], spk, cand_wav, attempt=att):
                        engine_tag = f"gemini_{VOICE_SPEC[spk]['gemini']}"
                    if not engine_tag:
                        break
                    used_engine = engine_tag
                    qc = whisper_qc(cand_wav, item["tts_text"], run_asr=use_whisper)
                    cands.append((cand_wav, qc))

                if cands:
                    cands_sorted = sorted(cands, key=lambda x: x[1]["qc_score"], reverse=True)
                    src_to_norm, best_qc = cands_sorted[0]
                    best_qc["engine"] = used_engine
                    best_qc["candidates"] = [p.name for p, _ in cands]
                    best_qc["chosen_candidate"] = src_to_norm.name
                else:
                    raw_mp3 = raw_dir / f"{lid}.mp3"
                    await synth_edge_tts(item["tts_text"], spk, raw_mp3)
                    src_to_norm = raw_mp3
                    best_qc = {
                        "engine": f"edge_{VOICE_SPEC[spk]['edge']}",
                        "candidates": [raw_mp3.name],
                        "chosen_candidate": raw_mp3.name,
                    }

            pre_syl = best_qc.get("syl_per_s") if (not is_char and not preview_macos_say) else None
            normalize_audio(src_to_norm, norm_wav, is_character=is_char, target_syl_rate=pre_syl)
            post_dur = probe_duration_ms(norm_wav) / 1000.0
            post_syl = round(count_syllables(item["tts_text"]) / max(0.2, post_dur), 2)
            qc_report.append({"id": lid, "speaker": spk, "post_syl_per_s": post_syl, **best_qc})
            print(f"[配音] {lid} ({spk}, {best_qc.get('engine')}) -> {post_dur:.2f}s ({post_syl} syl/s)")
        else:
            print(f"[复用] {lid}")

        dur_ms = probe_duration_ms(norm_wav)
        manifest.append({**item, "wav": str(norm_wav), "duration_ms": dur_ms})

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    qc_path.write_text(json.dumps(qc_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total_s = sum(x["duration_ms"] + x["pause_after_ms"] for x in manifest) / 1000.0
    print(f"\n✅ 完成 {len(manifest)} 句配音（约 {total_s:.1f} 秒），清单={manifest_path.name}，质检={qc_path.name}")


def cli_main(ep_dir: Path):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="仅校验文本与打印路由，不请求 TTS")
    ap.add_argument("--limit", type=int, default=0, help="仅处理前 N 句（用于试跑测试）")
    ap.add_argument("--preview-macos-say", action="store_true", help="离线零 Key 预览模式（macOS say）")
    ap.add_argument("--no-whisper", action="store_true", help="跳过 faster-whisper 复读检查")
    ap.add_argument("--char-candidates", type=int, default=3, help="角色配音（Breeze/Gemini/火山）每句保存的候选数，自动挑最优并保留全部候选供人工试听")
    args = ap.parse_args()
    asyncio.run(run_pipeline(
        ep_dir,
        dry_run=args.dry_run,
        limit=args.limit,
        preview_macos_say=args.preview_macos_say,
        use_whisper=not args.no_whisper,
        char_candidates=args.char_candidates,
    ))
