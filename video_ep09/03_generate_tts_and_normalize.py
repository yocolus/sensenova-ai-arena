#!/usr/bin/env python3
"""第三步：按喵喵规格批量生成逐句配音（Gemini TTS / Edge-TTS 兜底），统一修静音、调速与 -16 LUFS 响度。"""
import asyncio
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LINES_PATH = BASE_DIR / "03_tts_lines.json"
RAW_DIR = BASE_DIR / "audio_raw"
NORM_DIR = BASE_DIR / "audio_norm"
MANIFEST_PATH = BASE_DIR / "audio_manifest.json"

NARRATOR_STYLE = (
    "Voice: an energetic male esports commentator, lively and punchy, brisk but clear. "
    "Speak Mandarin Chinese at a normal, natural conversational speed: not rushed, not slow. "
    "Keep it flowing, with no long pauses inside the line. A light, natural touch of emotion "
    "that suits the line is welcome; no exaggerated acting, no sighs, no filler sounds, and do not add any words."
)

PRONUNCIATIONS = {
    "Opus": 'Pronounce "Opus" like the English word opus: OH-pus.',
    "Astra": 'Pronounce "Astra" as AH-struh.',
    "GPT": 'Say "GPT" as three letters: G, P, T.',
    "SenseNova": 'Pronounce "SenseNova" as Sense-NO-vah.',
    "Nova": 'Pronounce "Nova" as NO-vah.',
    "DeepSeek": 'Pronounce "DeepSeek" as Deep-Seek.',
    "Gemini": 'Pronounce "Gemini" as JEM-ih-nye.',
    "Sol": 'Pronounce "Sol" as Sohl.',
    "date": 'Pronounce "date" as the English word date.',
}

# 免费兜底音色（未配置 GEMINI_API_KEY 或角色专用 TTS 时使用 edge-tts）
EDGE_VOICES = {
    "旁白": "zh-CN-YunxiNeural",
    "Nova娘": "zh-CN-XiaoyiNeural",
    "豆包": "zh-CN-XiaoxiaoNeural",
    "DeepSeek": "zh-CN-YunjianNeural",
}


def build_gemini_prompt(text: str, tone: str) -> str:
    parts = [NARRATOR_STYLE]
    for kw, rule in PRONUNCIATIONS.items():
        if kw in text:
            parts.append(rule)
    if tone:
        parts.append(f"Performance direction for THIS line, follow it closely: {tone}")
    parts.append(f"Read this aloud: {text}")
    return "\n".join(parts)


def synth_gemini_tts(text: str, tone: str, out_wav: Path, voice_name: str = "Charon") -> bool:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return False
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("⚠️ 未安装 google-genai（pip install google-genai），自动回退 edge-tts")
        return False

    client = genai.Client(api_key=api_key)
    model = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    prompt = build_gemini_prompt(text, tone)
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


async def synth_edge_tts(text: str, speaker: str, out_mp3: Path):
    import edge_tts
    voice = EDGE_VOICES.get(speaker, "zh-CN-XiaoyiNeural")
    comm = edge_tts.Communicate(text, voice=voice)
    await comm.save(str(out_mp3))


def normalize_audio(src: Path, dst_wav: Path, is_character: bool):
    """按喵喵后期规格：切首尾静音 + 角色 1.1 倍速 + -16 LUFS 响度统一。"""
    filters = [
        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB",
        "areverse",
        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB",
        "areverse",
    ]
    if is_character:
        filters.append("atempo=1.10")
    filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(src),
        "-af", ",".join(filters),
        "-ar", "48000", "-ac", "1",
        str(dst_wav),
    ], check=True)


def probe_duration_ms(wav_path: Path) -> int:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path),
    ]).decode().strip()
    return int(round(float(out) * 1000))


async def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    NORM_DIR.mkdir(parents=True, exist_ok=True)
    lines = json.loads(LINES_PATH.read_text(encoding="utf-8"))
    manifest = []

    for item in lines:
        lid = item["id"]
        speaker = item["speaker"]
        is_char = speaker != "旁白"
        norm_wav = NORM_DIR / f"{lid}.wav"

        if not norm_wav.exists():
            raw_wav = RAW_DIR / f"{lid}.wav"
            raw_mp3 = RAW_DIR / f"{lid}.mp3"
            used_gemini = False
            if not is_char and os.environ.get("GEMINI_API_KEY"):
                used_gemini = synth_gemini_tts(item["text"], item["tone"], raw_wav, voice_name="Charon")
            if used_gemini:
                src = raw_wav
            else:
                await synth_edge_tts(item["text"], speaker, raw_mp3)
                src = raw_mp3
            normalize_audio(src, norm_wav, is_character=is_char)
            print(f"[配音] {lid} ({speaker}) -> {norm_wav.name}")
        else:
            print(f"[复用] {lid}")

        dur_ms = probe_duration_ms(norm_wav)
        manifest.append({**item, "wav": str(norm_wav), "duration_ms": dur_ms})

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    total_s = sum(x["duration_ms"] + x["pause_after_ms"] for x in manifest) / 1000.0
    print(f"\n✅ 全部 {len(manifest)} 句配音完成，总时长约 {total_s:.1f} 秒，清单见 {MANIFEST_PATH.name}")


if __name__ == "__main__":
    asyncio.run(main())
