#!/usr/bin/env python3
"""EP14 工业化配音与质检管线（供 video_ep09 / video_ep11 调用）。

特性：
1. 运行前强制调用 validate_tts_script.py 拦截违禁词（slow/steady/calm/relaxed/gentle 等）与男声穿帮；
2. 旁白：Gemini TTS Charon（1.0×，EP14 # Style + # Transcript 纯英文短标签，3 候选防复读 + faster-whisper 质检 + 5.1–6.0 音节/秒归中 + 句中停顿压缩 + acompressor + -16 LUFS）；
3. 角色（零撞车全女声）：
   - SenseNova：Breeze `voc_rc894j8q2auu`（可 NOVA_BREEZE_VOICE_ID 覆盖）→ Gemini `Kore` → Edge 全女声兜底；
   - 客串 AI 娘：严格沿用 PROJECT_SPEC.md 对应女声（豆包支持火山 seed-tts-2.0，其余支持 Breeze / Gemini 独立女声 / Edge 全女声）；
4. 支持 `--dry-run`、`--limit N` 与 `--preview-macos-say`（无 API Key 时用 macOS 语音走完完整后期与合成链路验收）。
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from validate_tts_script import validate_file  # noqa: E402


def _load_dotenv_local() -> None:
    """加载仓库根目录 .env.local 中的本地密钥（已在 .gitignore 中忽略，不覆盖外部环境变量）。"""
    env_path = ROOT / ".env.local"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


_load_dotenv_local()

PRONUNCIATIONS = {
    "商汤": 'Pronounce "商汤" strictly as Mandarin shāng tāng (both first tone, meaning SenseTime), NEVER shāng dōng.',
    "老牌": 'Pronounce "老牌" clearly as lǎo pái, NOT lǎo bái.',
    "up 主": 'Pronounce "up" as the English word up (ʌp), NOT as individual letters U-P.',
    "up主": 'Pronounce "up" as the English word up (ʌp), NOT as individual letters U-P.',
    "液压杆": 'Pronounce "液压杆" clearly as yè yā gǎn (ending in -n, rod), NEVER yè yā gāng (cylinder).',
    "交卷": 'Pronounce "交卷" strictly as Mandarin jiāo juàn (fourth falling tone on 卷, exam paper), NEVER third tone juǎn.',
    "白卷": 'Pronounce "白卷" strictly as Mandarin bái juàn (fourth falling tone on 卷, blank exam paper), NEVER third tone juǎn.',
    "回旋镖": 'Pronounce "回旋镖" strictly as Mandarin huí xuán biāo (first high flat tone on 镖, boomerang), NEVER third tone biǎo.',
    "回旋标": 'Pronounce "回旋标" strictly as Mandarin huí xuán biāo (first high flat tone on 标).',
    "标": 'Pronounce "标" strictly as Mandarin biāo (first high flat tone).',
    "C加加": 'Pronounce "C加加" smoothly as C jiā jiā.',
    "一胜九十五负": 'Pronounce "一胜九十五负" clearly as yī shèng jiǔ shí wǔ fù.',
    "手搓": 'Pronounce "手搓" strictly as Mandarin shǒu cuō (first high flat tone cuō with alveolar c-, like rubbing/hand-crafting), NEVER retroflex chuō (手戳).',
    "手撮": 'Pronounce "手撮" strictly as Mandarin shǒu cuō (first high flat tone cuō with alveolar c-).',
    "Opus": 'Pronounce "Opus" like "OH-pus" (欧帕斯).',
    "Astra": 'Pronounce "Astra" as AH-struh.',
    "G P T": 'Say "G P T" as three letters: G, P, T.',
    "SenseNova": 'Pronounce "SenseNova" as Sense-NO-vah.',
    "Nova": 'Pronounce "Nova" as NO-vah.',
    "DeepSeek": 'Pronounce "DeepSeek" as Deep-Seek.',
    "Gemini": 'Pronounce "Gemini" as JEM-ih-nye.',
    "Sol": 'Pronounce "Sol" as Sohl.',
    "Kimi": 'Pronounce "Kimi" smoothly as KEE-mee.',
    "Kee mee": 'Say "Kee mee" smoothly as one English name KEE-mee.',
    "MiMo": 'Pronounce "MiMo" as MEE-moh.',
    "Grok": 'Pronounce "Grok" as Grok.',
    "S H A": 'Say "S H A" as three English letters: S, H, A.',
    "C P U": 'Say "C P U" as three English letters: C, P, U.',
    "A I": 'Say "A I" as two English letters: A, I.',
    "一本正经": 'Pronounce "一本正经" strictly as four distinct Mandarin syllables yī běn zhèng jīng (dead serious), NEVER yī zhèng jīng jīng.',
    "是这么干的": 'Pronounce "是这么干的" distinctly as Mandarin shì zhè me gàn de (clear retroflex shì and zhè), NEVER shí zèng me.',
    "Sol，是": 'Pause briefly after "Sol" (Sohl), then articulate "是这么干的" clearly as shì zhè me gàn de with zero slurring from the English L.',
    "本地自测": 'Pronounce "本地自测" clearly as běn dì zì cè.',
    "五秒六": 'Pause cleanly after "五秒六" (wǔ miǎo liù), then clearly say "安安静静" (ān ān jìng jìng); NEVER group "六安" together.',
    "省钱": 'Pronounce "省钱" strictly as Mandarin shěng qián (retroflex sh-, saving money), NEVER lěng qián (冷钱).',
    "参照": 'Pronounce "参照" strictly as Mandarin cān zhào (aspirated alveolar c- like tsan, reference), NEVER retroflex chān zhào (掺照).',
    "赛场": 'Pronounce "赛场" strictly as Mandarin sài chǎng (aspirated retroflex chǎng, arena), NEVER sài zhǎng (赛涨/赛长).',
    "date": 'Pronounce "date" as the English word date.',
    "clock dot JSON": 'Pronounce "clock dot JSON" clearly as clock dot jay-son.',
    "Hydrogen": 'Pronounce "Hydrogen" clearly as HY-druh-jen.',
    "Carbon": 'Pronounce "Carbon" clearly as KAR-bun.',
    "Fable": 'Pronounce "Fable" clearly as FAY-bul.',
    "欧帕斯": 'Pronounce "欧帕斯" smoothly as ōu pà sī (Chinese transliteration of Opus).',
    "交眷": 'Pronounce "交眷" strictly as Mandarin jiāo juàn (fourth falling tone on 眷).',
    "白眷": 'Pronounce "白眷" strictly as Mandarin bái juàn (fourth falling tone on 眷).',
    "封眷": 'Pronounce "封眷" strictly as Mandarin fēng juàn (fourth falling tone on 眷).',
    "收眷": 'Pronounce "收眷" strictly as Mandarin shōu juàn (fourth falling tone on 眷).',
    "飞标": 'Pronounce "飞标" strictly as Mandarin fēi biāo (first high flat tone on 标, flying boomerang).',
    "重跑": 'Pronounce "重跑" strictly as Mandarin chóng pǎo (second tone chóng meaning re-run), NEVER zhòng.',
    "召回": 'Pronounce "召回" strictly as Mandarin zhào huí (fourth tone zhào, recall).',
    "弹幕": 'Pronounce "弹幕" strictly as Mandarin dàn mù (fourth tone dàn, bullet comments), NEVER tán.',
    "落了下风": 'Pronounce "落了下风" strictly as Mandarin luò le xià fēng (fourth tone luò).',
    "刹在": 'Pronounce "刹在" strictly as Mandarin shā zài (first tone shā, braking to a stop), NEVER chà.',
    "空档": 'Pronounce "空档" strictly as Mandarin kòng dàng (fourth tone kòng and dàng, opening/gap).',
    "倒飞": 'Pronounce "倒飞" strictly as Mandarin dào fēi (fourth tone dào, flying backward).',
    "倒车": 'Pronounce "倒车" strictly as Mandarin dào chē (fourth tone dào, reversing).',
    "单挑": 'Pronounce "单挑" strictly as Mandarin dān tiāo (first tone tiāo, 1v1 duel), NEVER tiǎo.',
    "二百九十八行": 'Pronounce "行" in "二百九十八行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "两千零五十七行": 'Pronounce "行" in "两千零五十七行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "两千行": 'Pronounce "行" in "两千行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "三百四十六行": 'Pronounce "行" in "三百四十六行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "UP 主": 'Pronounce "UP" as the English word up (ʌp), NOT as individual letters U-P.',
    "闭眷": 'Pronounce "闭眷" strictly as Mandarin bì juàn (fourth falling tone on 眷).',
    "四百多行": 'Pronounce "行" in "四百多行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "二百六十多行": 'Pronounce "行" in "二百六十多行" strictly as Mandarin háng (second tone, lines of code), NEVER xíng.',
    "一行微操": 'Pronounce "行" in "一行微操" strictly as Mandarin háng (second tone, one line of code), NEVER xíng.',
    "重编": 'Pronounce "重编" strictly as Mandarin chóng biān (second tone chóng, recompile), NEVER zhòng.',
    "还手": 'Pronounce "还手" strictly as Mandarin huán shǒu (second tone huán, fight back), NEVER hái shǒu.',
    "殉爆": 'Pronounce "殉爆" clearly as Mandarin xùn bào (sympathetic detonation).',
    "空壳": 'Pronounce "空壳" clearly as Mandarin kōng ké (second tone ké, empty shell).',
    "射程差": 'Pronounce "射程差" clearly as Mandarin shè chéng chā (first tone chā, range difference).',
}

RETRY_GUARDS = [
    "Read the transcript exactly once from start to end; never repeat or add any words.",
    "One single reading only, then stop immediately.",
    "Say each sentence once cleanly without repeating phrases.",
]

ALLOWED_EDGE_ZH_CN_MALE = {"zh-CN-YunyangNeural", "zh-CN-YunjianNeural", "zh-CN-YunxiaNeural"}
ALLOWED_EDGE_ZH_CN_FEMALE = {"zh-CN-XiaoxiaoNeural", "zh-CN-XiaoyiNeural"}

VOICE_SPEC = {
    "旁白": {
        "gemini": "Charon",
        "edge": "zh-CN-YunyangNeural",
        "edge_pitch": "+0Hz",
        "edge_rate": "+10%",
        "is_char": False,
        "breeze_id": "",
        "persona": "",
    },
    "SenseNova": {
        "gemini": "Kore",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+4Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": os.environ.get("NOVA_BREEZE_VOICE_ID", "voc_rc894j8q2auu"),
        "persona": "十八到二十岁左右的傲娇理科少女研究员，像《命运石之门》牧濑红莉栖一样声线清亮干练、二次元少女感自然、吐字清楚利落；讲技术时理性自信，被拆穿看错表或戳中痛点时会微微急促嘴硬但死撑镇定，不幼稚、不甜腻、不老成、不嘶吼，不要多余叹气或喘气声。",
    },
    "DeepSeek": {
        "gemini": "Leda",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+12Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_u3nxkd5578wc",
        "persona": "十六到十九岁的软萌快嘴少女，声线清脆可爱，精打细算带一点天然黑，常笑眯眯地说出扎心实话，嘴硬时不凶不吼。",
    },
    "豆包": {
        "gemini": "Aoede",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "+2Hz",
        "edge_rate": "+14%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "volc_id": "zh_female_shuangkuaisisi_uranus_bigtts",
        "breeze_id": "",
        "persona": "带人机端水感的亲切AI助手，口癖爱用“哈哈”开头，语气温和礼貌圆滑，习惯两边端水说好话，透着让人忍俊不禁的机械真诚。",
    },
    "Kimi": {
        "gemini": "Callirrhoe",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-4Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_7jsxftc2rm3n",
        "persona": "十七到二十岁清冷斯文的知性学霸少女，吐字清晰、讲究规则与数据，无语时也克制冷静。",
    },
    "Opus": {
        "gemini": "Vindemiatrix",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-8Hz",
        "edge_rate": "+14%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_b86bfwct4cjn",
        "persona": "二十二到二十五岁清冷端庄的名门大小姐，语气温雅有书卷气，礼貌克制里带一点傲娇和淡淡腹黑的距离感。",
    },
    "Astra": {
        "gemini": "Despina",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-6Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_jgkfvjryu84b",
        "persona": "二十三到二十六岁从容清亮的年轻女工程师，自信大气，自带前辈的淡定格局。",
    },
    "Sol": {
        "gemini": "Zephyr",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+16Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_6t8vrjmcq4cy",
        "persona": "元气软萌又机灵的小女孩，声音清脆明亮。",
    },
    "混元": {
        "gemini": "Aoede",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-2Hz",
        "edge_rate": "+14%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_rmuyhu56stgm",
        "persona": "十九岁左右的温和女生，气定神闲、从容淡定，偶尔有点天然呆，语调轻柔自然，不急不躁。",
    },
    "Grok": {
        "gemini": "Aoede",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "-6Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_kwje43kewnst",
        "persona": "十五到十七岁傲娇拽酷的小恶魔少女，清脆但冷淡，居高临下带点嘲讽，句子短，面无表情地毒舌。",
    },
    "Hydrogen": {
        "gemini": "Zephyr",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+8Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_2g2xfx23838q",
        "persona": "十二三岁的小猫妹妹，个子小小的，声音又细又高又奶，语速偏快，天真较真，爱喊姐姐，急了带一点哭腔，开心了会蹦起来。",
    },
    "Fable": {
        "gemini": "Vindemiatrix",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-10Hz",
        "edge_rate": "+14%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_4fcdc882gyps",
        "persona": "二十五岁左右从容讲道理的大姐姐，带一点书卷气，句子完整，温和不冷、不端着，做砸了会平静地自嘲。",
    },
    "Carbon": {
        "gemini": "Leda",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+6Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_rh6e8hdbraz6",
        "persona": "十六到十八岁的猫系偶像少女，傲娇爱炫耀，清脆灵动，说话干脆，带点“哼”的小得意，嘴上从不服输。",
    },
    "千问": {
        "gemini": "Despina",
        "edge": "zh-CN-XiaoxiaoNeural",
        "edge_pitch": "-5Hz",
        "edge_rate": "+14%",
        "edge_fallback": "zh-CN-XiaoyiNeural",
        "is_char": True,
        "breeze_id": "voc_rzke52bs2ej8",
        "persona": "新中式打扮的年轻女子，说话慢、稳，有点高人范儿，平静淡然，偶尔被现实打断也很平静地承认。",
    },
    "文心": {
        "gemini": "Aoede",
        "edge": "zh-CN-XiaoyiNeural",
        "edge_pitch": "+2Hz",
        "edge_rate": "+16%",
        "edge_fallback": "zh-CN-XiaoxiaoNeural",
        "is_char": True,
        "breeze_id": "voc_5cemd59kz4cz",
        "persona": "十六七岁干劲十足的少女小侦探，声音清亮，老实直率，懵的时候有点不敢相信。",
    },
}

_WHISPER_MODEL = None
_GENAI_CLIENTS: dict[str, object] = {}

_EN_SYLLABLE_DICT = {
    "sensenova": 3,
    "deepseek": 2,
    "hydrogen": 3,
    "carbon": 2,
    "astra": 2,
    "opus": 2,
    "kimi": 2,
    "mimo": 2,
    "grok": 1,
    "flash": 1,
    "fable": 2,
    "sol": 1,
    "qwen": 1,
    "gemini": 3,
    "glm": 3,
    "gpt": 3,
    "ai": 2,
    "up": 1,
    "json": 2,
    "clock": 1,
    "dot": 1,
    "date": 1,
}


def _est_num_syllables(num_str: str) -> int:
    """估算中文口播中阿拉伯数字（含小数）的音节数，如 6.9->3, 11->2, 41->3, 125->5。"""
    if "." in num_str:
        parts = num_str.split(".")
        return sum(_est_num_syllables(p) for p in parts if p) + 1
    n = int(num_str)
    if n < 10:
        return 1
    if n == 10:
        return 1
    if n < 20:
        return 2
    if n < 100:
        return 2 if n % 10 == 0 else 3
    if n < 1000:
        rem = n % 100
        if rem == 0:
            return 2
        if rem < 10:
            return 4
        return 2 + _est_num_syllables(str(rem))
    return max(3, len(num_str) + 1)


def _est_en_word_syllables(tok: str) -> int:
    low = tok.lower()
    if low in _EN_SYLLABLE_DICT:
        return _EN_SYLLABLE_DICT[low]
    m_ver = re.fullmatch(r"v(\d+)", low)
    if m_ver:
        return 1 + _est_num_syllables(m_ver.group(1))
    if tok.isupper() and 2 <= len(tok) <= 4 and tok.isalpha():
        return len(tok)
    if len(tok) == 1:
        return 1
    groups = re.findall(r"[aeiouy]+", low)
    cnt = len(groups)
    if low.endswith("e") and not low.endswith("le") and cnt > 1:
        cnt -= 1
    return max(1, cnt)


def count_syllables(text: str) -> int:
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_syl = 0
    for m in re.finditer(r"\d+\.\d+|\d+|[A-Za-z]+\d+|[A-Za-z]+", text):
        tok = m.group(0)
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            en_syl += _est_num_syllables(tok)
        else:
            en_syl += _est_en_word_syllables(tok)
    return max(1, zh + en_syl)


def build_ep14_narrator_prompt(tts_text: str, tone_en: str, attempt: int = 0, is_group: bool = False) -> str:
    pron_hints = [rule for kw, rule in PRONUNCIATIONS.items() if kw in tts_text]
    pron_str = (" " + " ".join(pron_hints)) if pron_hints else ""
    guard = RETRY_GUARDS[attempt % len(RETRY_GUARDS)]
    if is_group:
        return (
            f"# Style\n"
            f"Keep EXACTLY the same person, pitch, loudness, and natural conversational energy across the whole passage. "
            f"Energetic male esports commentator, brisk and punchy, Mandarin Chinese, {tone_en}. "
            f"{guard}{pron_str}\n\n"
            f"# Transcript\n{tts_text}"
        )
    return (
        f"# Style\n"
        f"Keep EXACTLY the same person, pitch, loudness, and natural conversational energy. "
        f"Energetic male esports commentator, brisk and punchy, Mandarin Chinese, {tone_en}. "
        f"{guard}{pron_str}\n\n"
        f"# Transcript\n{tts_text}"
    )


LOCKED_GEMINI_TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts").strip()


def synth_gemini_tts(
    tts_text: str,
    tone_en: str,
    speaker: str,
    out_wav: Path,
    attempt: int = 0,
    is_group: bool = False,
) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(f"缺少 GEMINI_API_KEY，严禁切换备选模型或引擎 ({speaker})")
    try:
        from google import genai
        from google.genai import types
    except ImportError as e:
        raise RuntimeError(f"缺少 google-genai 依赖: {e}") from e

    spec = VOICE_SPEC[speaker]
    voice_name = spec["gemini"]
    if not spec["is_char"]:
        prompt = build_ep14_narrator_prompt(tts_text, tone_en, attempt=attempt, is_group=is_group)
    else:
        prompt = (
            f"Voice: young female anime AI character speaking Mandarin Chinese, {tone_en}. "
            f"{RETRY_GUARDS[attempt % len(RETRY_GUARDS)]} Never speak the instructions.\n\nRead this aloud:\n{tts_text}"
        )

    if api_key not in _GENAI_CLIENTS:
        _GENAI_CLIENTS[api_key] = genai.Client(api_key=api_key)
    client = _GENAI_CLIENTS[api_key]
    model = os.environ.get("GEMINI_TTS_MODEL", LOCKED_GEMINI_TTS_MODEL).strip() or "gemini-3.8-flash-tts"
    backoff_schedule = [5, 15, 30, 60]
    last_err: Exception | None = None
    for retry in range(len(backoff_schedule) + 1):
        try:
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
            cands = getattr(resp, "candidates", None) or []
            if not cands or not getattr(cands[0], "content", None) or not cands[0].content.parts:
                raise RuntimeError("Gemini TTS 返回空音频候选")
            inline = cands[0].content.parts[0].inline_data
            if not inline or not getattr(inline, "data", None):
                raise RuntimeError("Gemini TTS 缺少 inline_data")
            pcm = inline.data
            if pcm[:4] == b"RIFF":
                out_wav.write_bytes(pcm)
            else:
                with wave.open(str(out_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(pcm)
            return True
        except Exception as e:
            last_err = e
            msg = str(e)
            if retry < len(backoff_schedule):
                wait_s = backoff_schedule[retry]
                print(f"[同模型退避重试 {retry + 1}/{len(backoff_schedule)}] 锁定模型 {model} ({speaker}): {msg[:120]} -> {wait_s}s 后重试")
                time.sleep(wait_s)
    raise RuntimeError(f"锁定模型 {model} 重试耗尽 ({speaker})，严禁切换备选模型: {last_err}")


def synth_breeze_tts(
    tts_text: str,
    tone_en: str,
    speaker: str,
    out_wav: Path,
    tone_zh: str = "",
    guidance_scale: float = 2.5,
) -> bool:
    """调用官方 Breeze TTS 2 API（breezeblue.ai / api.breeze.blue，对齐 meow-ai-arena/audio/tts.md）。"""
    api_key = os.environ.get("BREEZE_API_KEY", "").strip()
    voice_id = os.environ.get(f"BREEZE_VOICE_{speaker}", "") or VOICE_SPEC[speaker].get("breeze_id", "")
    if not api_key or not voice_id:
        return False
    base_url = os.environ.get("BREEZE_TTS_BASE_URL", "https://api.breeze.blue/v1/text-to-speech").rstrip("/")
    api_url = os.environ.get("BREEZE_TTS_URL", "").strip() or f"{base_url}/{voice_id}?output_format=wav"
    persona = VOICE_SPEC[speaker]["persona"]
    instr_tone = (tone_zh or "").strip() or tone_en
    payload = json.dumps({
        "text": tts_text,
        "model_id": "breeze-tts-2",
        "language_code": "zh",
        "instructions": f"{persona} 这一句的语气：{instr_tone}",
        "voice_settings": {
            "guidance_scale": float(guidance_scale or 2.5),
            "speed": 1.0,
        },
    }, ensure_ascii=False).encode("utf-8")

    last_err: Exception | None = None
    for retry in range(3):
        try:
            req = urllib.request.Request(
                api_url,
                data=payload,
                headers={
                    "xi-api-key": api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/wav, audio/mpeg, */*",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                if not data or len(data) < 256:
                    raise RuntimeError(f"Breeze TTS 返回音频过短 ({len(data)} bytes)")
                out_wav.write_bytes(data)
            return True
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")[:300]
            last_err = RuntimeError(f"HTTP {e.code}: {body}")
            if e.code in (401, 403):
                raise RuntimeError(f"Breeze TTS 鉴权失败 ({speaker}): {last_err}") from e
            if retry < 2:
                time.sleep(2 ** retry)
        except Exception as e:
            last_err = e
            if retry < 2:
                time.sleep(2 ** retry)
    raise RuntimeError(f"Breeze TTS 连续失败 ({speaker}): {last_err}")


def synth_volc_doubao(tts_text: str, out_audio: Path) -> bool:
    """调用火山引擎语音合成大模型 V3 单向流式接口（seed-tts-2.0 / 爽快思思 2.0）。
    同时支持新版控制台 X-Api-Key（VOLC_TTS_API_KEY）与旧版 X-Api-App-Id + X-Api-Access-Key。
    """
    api_key = os.environ.get("VOLC_TTS_API_KEY", "").strip()
    app_id = os.environ.get("VOLC_TTS_APP_ID", "").strip()
    access_key = (
        os.environ.get("VOLC_TTS_ACCESS_KEY", "").strip()
        or os.environ.get("VOLC_TTS_TOKEN", "").strip()
    )
    if not api_key and not (app_id and access_key):
        return False
    url = os.environ.get(
        "VOLC_TTS_URL",
        "https://openspeech.bytedance.com/api/v3/tts/unidirectional",
    ).strip()
    resource_id = os.environ.get("VOLC_TTS_RESOURCE_ID", "seed-tts-2.0").strip()
    speaker_id = os.environ.get("VOLC_TTS_SPEAKER", VOICE_SPEC["豆包"]["volc_id"]).strip()

    payload = json.dumps({
        "user": {"uid": "sensenova_ai_arena"},
        "req_params": {
            "text": tts_text,
            "speaker": speaker_id,
            "audio_params": {
                "format": "mp3",
                "sample_rate": 24000,
                "speech_rate": 0,
                "loudness_rate": 0,
            },
        },
    }, ensure_ascii=False).encode("utf-8")

    headers = {
        "X-Api-Resource-Id": resource_id,
        "X-Api-Request-Id": str(uuid.uuid4()),
        "Content-Type": "application/json",
    }
    if api_key:
        headers["X-Api-Key"] = api_key
    else:
        headers["X-Api-App-Id"] = app_id
        headers["X-Api-Access-Key"] = access_key

    last_err: Exception | None = None
    for retry in range(3):
        try:
            headers["X-Api-Request-Id"] = str(uuid.uuid4())
            req = urllib.request.Request(url, data=payload, headers=headers)
            audio_chunks: list[bytes] = []
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw_body = resp.read()
                ctype = (resp.headers.get("Content-Type") or "").lower()
                if raw_body[:4] == b"RIFF" or raw_body[:3] == b"ID3" or "audio/" in ctype:
                    audio_chunks.append(raw_body)
                else:
                    # V3 unidirectional 返回逐行 JSON (NDJSON)，音频在 base64 data 字段中
                    for line in raw_body.decode("utf-8", errors="ignore").splitlines():
                        line = line.strip()
                        if not line:
                            continue
                        obj = json.loads(line)
                        code = obj.get("code", 0)
                        if code not in (0, 20000000):
                            raise RuntimeError(f"Volcengine error code={code}: {obj.get('message')}")
                        b64 = obj.get("data")
                        if b64:
                            audio_chunks.append(base64.b64decode(b64))
            audio_bytes = b"".join(audio_chunks)
            if not audio_bytes or len(audio_bytes) < 256:
                raise RuntimeError(f"火山引擎返回空音频 ({len(audio_bytes)} bytes)")
            out_audio.write_bytes(audio_bytes)
            return True
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")[:300]
            last_err = RuntimeError(f"HTTP {e.code}: {body}")
            if e.code in (401, 403):
                raise RuntimeError(f"火山引擎鉴权失败: {last_err}") from e
            if retry < 2:
                time.sleep(2 ** retry)
        except Exception as e:
            last_err = e
            if retry < 2:
                time.sleep(2 ** retry)
    raise RuntimeError(f"火山引擎豆包 TTS 连续失败: {last_err}")


_EDGE_VOICES_CACHE: dict[str, dict] | None = None


async def synth_edge_tts(tts_text: str, speaker: str, out_mp3: Path, rate: str | None = None, pitch: str | None = None):
    global _EDGE_VOICES_CACHE
    import edge_tts

    spec = VOICE_SPEC[speaker]
    if _EDGE_VOICES_CACHE is None:
        voices = await edge_tts.list_voices()
        _EDGE_VOICES_CACHE = {v["ShortName"]: v for v in voices}
    valid = _EDGE_VOICES_CACHE
    chosen = spec["edge"]
    if chosen not in valid:
        chosen = spec.get("edge_fallback", "zh-CN-XiaoyiNeural")
    if spec["is_char"]:
        if chosen not in ALLOWED_EDGE_ZH_CN_FEMALE:
            raise RuntimeError(f"音色红线拦截：角色 {speaker} 严禁使用非标准大陆女声 {chosen}")
        gender = valid.get(chosen, {}).get("Gender", "Female")
        if gender != "Female":
            raise RuntimeError(f"禁止使用非女声 {chosen} ({gender}) 配角色 {speaker}")
    else:
        if chosen not in ALLOWED_EDGE_ZH_CN_MALE and chosen not in ALLOWED_EDGE_ZH_CN_FEMALE:
            raise RuntimeError(f"音色红线拦截：旁白严禁使用非标准大陆音色 {chosen}")
    use_rate = rate if rate is not None else spec.get("edge_rate", "+16%")
    use_pitch = pitch if pitch is not None else spec.get("edge_pitch", "+0Hz")
    comm = edge_tts.Communicate(tts_text, voice=chosen, rate=use_rate, pitch=use_pitch)
    await comm.save(str(out_mp3))


def _line_fingerprint(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _cache_matches(norm_wav: Path, fp: str) -> bool:
    meta_path = norm_wav.with_suffix(".wav.meta.json")
    if not norm_wav.is_file() or not meta_path.is_file():
        return False
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return meta.get("fingerprint") == fp
    except Exception:
        return False


def _write_cache_meta(norm_wav: Path, fp: str, extra: dict) -> None:
    meta_path = norm_wav.with_suffix(".wav.meta.json")
    meta_path.write_text(json.dumps({"fingerprint": fp, **extra}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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


_TRAD_TO_SIMP_MAP = str.maketrans({
    "場": "场", "賽": "赛", "參": "参", "錢": "钱", "麼": "么", "幹": "干",
    "靜": "静", "測": "测", "鏢": "镖", "標": "标", "桿": "杆", "捲": "卷",
    "計": "计", "時": "时", "國": "国", "產": "产", "輪": "轮", "讓": "让",
    "麵": "面", "壓": "压", "橋": "桥", "關": "关", "飛": "飞", "開": "开",
    "源": "源", "戰": "战", "進": "进", "點": "点", "總": "总", "賬": "账",
    "還": "还", "這": "这", "沒": "没", "過": "过", "車": "车", "紅": "红",
    "燈": "灯", "攔": "拦", "摳": "抠", "臺": "台", "對": "对", "說": "说",
    "盤": "盘", "聽": "听", "事": "事", "萬": "万", "億": "亿", "塊": "块",
})


def _norm_for_sim(text: str) -> str:
    t = text.translate(_TRAD_TO_SIMP_MAP)
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", t).lower()


def whisper_qc(wav_path: Path, expected_text: str, run_asr: bool) -> dict:
    import difflib
    dur_s = probe_duration_ms(wav_path) / 1000.0
    exp_syl = count_syllables(expected_text)
    syl_per_s = exp_syl / max(0.2, dur_s)
    res = {
        "duration_s": round(dur_s, 3),
        "expected_syllables": exp_syl,
        "syl_per_s": round(syl_per_s, 2),
        "asr_chars": None,
        "asr_text": "",
        "char_sim": None,
        "repeat_suspect": False,
        "truncation_suspect": False,
        "prompt_leak": False,
        "qc_score": 0.0,
    }
    if run_asr:
        try:
            model = get_whisper()
            segs, _ = model.transcribe(str(wav_path), language="zh", beam_size=3)
            heard = "".join(s.text for s in segs).strip()
            res["asr_text"] = heard
            heard_low = heard.lower()
            if any(kw in heard_low for kw in ("style", "energetic", "commentator", "transcript", "read this aloud", "never repeat", "pronounce")):
                res["prompt_leak"] = True
            heard_syl = count_syllables(heard)
            res["asr_chars"] = heard_syl
            exp_n = _norm_for_sim(expected_text)
            hrd_n = _norm_for_sim(heard)
            if exp_n and hrd_n:
                res["char_sim"] = round(difflib.SequenceMatcher(None, exp_n, hrd_n).ratio(), 4)
            else:
                res["char_sim"] = 0.0
            if heard_syl > exp_syl * 1.45 + 4:
                res["repeat_suspect"] = True
            if heard_syl < max(2, exp_syl * 0.55 - 2):
                res["truncation_suspect"] = True
        except Exception as e:
            res["asr_error"] = str(e)

    # Penalty score for candidate ranking (0 = ideal)
    penalty = 0.0
    if res["prompt_leak"]:
        penalty += 50.0
    if res["repeat_suspect"]:
        penalty += 20.0
    if res["truncation_suspect"]:
        penalty += 15.0
    if res["char_sim"] is not None and res["char_sim"] < 0.90:
        penalty += (1.0 - res["char_sim"]) * 35.0
    if syl_per_s < 4.5 or syl_per_s > 6.8:
        penalty += abs(syl_per_s - 5.5) * 3.0
    res["qc_score"] = round(-penalty, 2)
    return res


def normalize_audio(
    src: Path,
    dst_wav: Path,
    is_character: bool,
    target_syl_rate: float | None = None,
    char_tempo: float = 1.06,
    expected_syllables: int | None = None,
    adaptive_char: bool = False,
) -> float:
    """EP14 后期管线：先精确去首尾静音，再基于真实净时长做自适应语速校准 + acompressor + -16 LUFS 响度统一。返回实际应用的 atempo。"""
    trim_wav = dst_wav.with_suffix(".trim.tmp.wav")
    if is_character:
        trim_filters = [
            "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-46dB",
            "areverse",
            "silenceremove=start_periods=1:start_silence=0.16:start_threshold=-50dB",
            "areverse",
        ]
    else:
        trim_filters = [
            "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-45dB",
            "areverse",
            "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-48dB",
            "areverse",
        ]

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(src),
        "-af", ",".join(trim_filters),
        "-ar", "48000", "-ac", "1",
        str(trim_wav),
    ], check=True)

    trimmed_dur = max(0.2, probe_duration_ms(trim_wav) / 1000.0)
    applied_tempo = 1.0
    post_filters: list[str] = []

    if is_character:
        if adaptive_char and expected_syllables is not None:
            # 参考 EP09 实测节奏并保持明快：角色目标 5.00-5.45 syl/s（中心 5.22），略低于旁白 5.48 留出对话呼吸感，限制 atempo 在 0.92..1.18
            cur_syl_s = expected_syllables / (trimmed_dur + 0.06)
            if cur_syl_s < 5.00:
                applied_tempo = min(1.18, max(1.01, 5.22 / max(2.0, cur_syl_s)))
            elif cur_syl_s > 5.45:
                applied_tempo = max(0.92, min(0.99, 5.22 / cur_syl_s))
            else:
                applied_tempo = 1.0
        else:
            applied_tempo = char_tempo
        if abs(applied_tempo - 1.0) > 0.005:
            post_filters.append(f"atempo={applied_tempo:.3f}")
        post_filters.append("apad=pad_dur=0.06")
    else:
        if expected_syllables is not None:
            cur_syl_s = expected_syllables / trimmed_dur
            # 旁白统一 5.20-5.75 syl/s（中心 5.48，对齐 EP09 实测均值），限制 atempo 在 0.88..1.18 防失真
            if cur_syl_s < 5.20:
                applied_tempo = min(1.18, max(1.01, 5.48 / max(2.0, cur_syl_s)))
            elif cur_syl_s > 5.75:
                applied_tempo = max(0.88, min(0.99, 5.48 / cur_syl_s))
            else:
                applied_tempo = 1.0
        elif target_syl_rate is not None:
            if target_syl_rate < 5.20:
                applied_tempo = min(1.18, max(1.01, 5.48 / max(2.0, target_syl_rate)))
            elif target_syl_rate > 5.75:
                applied_tempo = max(0.88, min(0.99, 5.48 / target_syl_rate))
        if abs(applied_tempo - 1.0) > 0.005:
            post_filters.append(f"atempo={applied_tempo:.3f}")

    post_filters.append("acompressor=threshold=-20dB:ratio=3:attack=5:release=80")
    post_filters.append("loudnorm=I=-16:TP=-1.5:LRA=7")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(trim_wav),
        "-af", ",".join(post_filters),
        "-ar", "48000", "-ac", "1",
        str(dst_wav),
    ], check=True)
    trim_wav.unlink(missing_ok=True)
    return round(applied_tempo, 3)


def _wav_rms_envelope(wav_path: Path, step_ms: int = 10) -> tuple[float, list[float]]:
    """读取 WAV 并返回 (total_dur_s, 每 step_ms 的 RMS 能量列表)，供静音谷底精确切句。"""
    import struct
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if sw != 2 or nframes == 0:
        return probe_duration_ms(wav_path) / 1000.0, [0.0]
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    if nch > 1:
        samples = samples[::nch]
    win = max(1, int(sr * step_ms / 1000))
    env = []
    for i in range(0, len(samples), win):
        blk = samples[i:i + win]
        rms = (sum(x * x for x in blk) / max(1, len(blk))) ** 0.5
        env.append(rms)
    return len(samples) / float(sr), env


def _snap_to_silence_trough(env: list[float], target_s: float, search_rad_s: float = 0.22, step_ms: int = 10) -> float:
    idx0 = max(0, int((target_s - search_rad_s) * 1000 / step_ms))
    idx1 = min(len(env) - 1, int((target_s + search_rad_s) * 1000 / step_ms))
    if idx1 <= idx0:
        return target_s
    best_i = min(range(idx0, idx1 + 1), key=lambda k: env[k])
    return best_i * (step_ms / 1000.0)


def synth_narrator_group(
    group_items: list[dict],
    raw_dir: Path,
    norm_dir: Path,
    use_whisper: bool = True,
    max_attempts: int = 1,
) -> list[dict]:
    """按幕/组将连续旁白台词一次喂给锁定模型 Gemini Charon，并用 Whisper 词级对齐 + 能量谷底切回单句 WAV，杜绝音色漂移。"""
    import difflib

    grp_key = group_items[0].get("group", group_items[0]["id"])
    joined_txt = "\n".join(it["tts_text"] for it in group_items)
    tones = [it.get("tone_en", "crisp, conversational") for it in group_items]
    group_tone = tones[0]

    def _norm_chars(s: str) -> str:
        return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s).lower()

    exp_per_line = [_norm_chars(it["tts_text"]) for it in group_items]
    exp_concat = "".join(exp_per_line)
    line_ranges: list[tuple[int, int]] = []
    pos = 0
    for ep in exp_per_line:
        line_ranges.append((pos, pos + len(ep)))
        pos += len(ep)

    best_attempt: tuple[float, Path, list[tuple[float, float, str, float, str]]] | None = None

    for att in range(max(1, max_attempts)):
        grp_wav = raw_dir / f"_grp_{grp_key}_a{att}.wav"
        synth_gemini_tts(joined_txt, group_tone, "旁白", grp_wav, attempt=att, is_group=True)
        total_s, env = _wav_rms_envelope(grp_wav)

        if not use_whisper:
            # Uniform proportional fallback only if --no-whisper explicitly passed
            tot_syl = max(1, sum(count_syllables(it["tts_text"]) for it in group_items))
            cur_t = 0.0
            slices = []
            for it in group_items:
                dur = total_s * (count_syllables(it["tts_text"]) / tot_syl)
                t_e = min(total_s, _snap_to_silence_trough(env, cur_t + dur, 0.25))
                slices.append((cur_t, max(cur_t + 0.3, t_e), it["tts_text"], 1.0, ""))
                cur_t = t_e
            best_attempt = (1.0, grp_wav, slices)
            break

        model = get_whisper()
        segs, _ = model.transcribe(str(grp_wav), language="zh", beam_size=2, word_timestamps=True)
        tokens: list[tuple[float, float, str]] = []
        heard_pieces: list[str] = []
        for sg in segs:
            heard_pieces.append(sg.text or "")
            words = getattr(sg, "words", None) or []
            if words:
                for w in words:
                    wtxt = _norm_chars(w.word or "")
                    if not wtxt:
                        continue
                    dt = max(0.02, (float(w.end) - float(w.start)) / len(wtxt))
                    for ci, ch in enumerate(wtxt):
                        tokens.append((float(w.start) + ci * dt, float(w.start) + (ci + 1) * dt, ch))
            else:
                wtxt = _norm_chars(sg.text or "")
                if wtxt:
                    dt = max(0.02, (float(sg.end) - float(sg.start)) / len(wtxt))
                    for ci, ch in enumerate(wtxt):
                        tokens.append((float(sg.start) + ci * dt, float(sg.start) + (ci + 1) * dt, ch))

        heard_concat = "".join(t[2] for t in tokens)
        if not tokens:
            continue

        # Detect gross repeat (>1.38x expected length) and isolate single pass BEFORE alignment
        is_repeat = len(heard_concat) > len(exp_concat) * 1.38 + 8
        if is_repeat:
            print(f"[整组重配 {att + 1}/3] {grp_key} 疑似复读 ({len(heard_concat)} vs {len(exp_concat)})")
            cut_n = min(len(tokens), int(len(exp_concat) * 1.18) + 12)
            cand1 = tokens[:cut_n]
            cand2 = tokens[max(0, len(tokens) - cut_n):]
            r1 = difflib.SequenceMatcher(None, exp_concat, "".join(t[2] for t in cand1), autojunk=False).ratio()
            r2 = difflib.SequenceMatcher(None, exp_concat, "".join(t[2] for t in cand2), autojunk=False).ratio()
            tokens = cand1 if r1 >= r2 else cand2
            heard_concat = "".join(t[2] for t in tokens)

        # Build char index mapping from exp_concat -> token index via SequenceMatcher
        sm = difflib.SequenceMatcher(None, exp_concat, heard_concat, autojunk=False)
        exp_to_tok: dict[int, int] = {}
        for block in sm.get_matching_blocks():
            for k in range(block.size):
                exp_to_tok[block.a + k] = block.b + k

        overall_ratio = sm.ratio()
        score = (overall_ratio - 0.5) if is_repeat else overall_ratio

        slices = []
        n_lines = len(group_items)
        # First compute raw [start_tok, end_tok] time boundaries per line
        raw_bounds: list[tuple[float, float, float, str]] = []
        pass_start_s = tokens[0][0] if is_repeat else 0.0
        pass_end_s = tokens[-1][1] if is_repeat else total_s
        for li, (a0, a1) in enumerate(line_ranges):
            matched_idx = [exp_to_tok[p] for p in range(a0, a1) if p in exp_to_tok]
            line_match = len(matched_idx) / max(1, (a1 - a0))
            if matched_idx:
                ts = tokens[min(matched_idx)][0]
                te = tokens[max(matched_idx)][1]
                h_seg = "".join(tokens[ti][2] for ti in range(min(matched_idx), max(matched_idx) + 1))
            else:
                span = max(0.3, pass_end_s - pass_start_s)
                ts = pass_start_s + span * (a0 / max(1, len(exp_concat)))
                te = pass_start_s + span * (a1 / max(1, len(exp_concat)))
                h_seg = ""
            raw_bounds.append((ts, te, line_match, h_seg))

        # Snap cut boundaries between consecutive lines to silence troughs
        if n_lines == 1 and not is_repeat:
            cut_pts = [0.0, total_s]
        else:
            cut_pts = [max(0.0, raw_bounds[0][0] - 0.12)]
            for li in range(n_lines - 1):
                # Anchor near the start of line li+1 so unmatched tail digits/homophones of line li are NEVER clipped!
                t_prev_end = raw_bounds[li][1]
                t_next_start = raw_bounds[li + 1][0]
                if t_next_start > t_prev_end + 0.04:
                    # Search silence trough right before next line begins (bias toward t_next_start - 0.06)
                    anchor = max(t_prev_end + 0.02, t_next_start - 0.06)
                    rad = max(0.04, min(0.28, (t_next_start - t_prev_end) * 0.45))
                    cut_pt = _snap_to_silence_trough(env, anchor, search_rad_s=rad)
                    cut_pt = max(t_prev_end, min(t_next_start - 0.01, cut_pt))
                else:
                    cut_pt = _snap_to_silence_trough(env, t_next_start, search_rad_s=0.06)
                cut_pts.append(cut_pt)
            if not is_repeat:
                cut_pts.append(total_s)
            else:
                cut_pts.append(min(total_s, raw_bounds[-1][1] + 0.35))

        for li in range(n_lines):
            cs = cut_pts[li]
            ce = max(cs + 0.25, cut_pts[li + 1])
            slices.append((cs, ce, group_items[li]["tts_text"], round(raw_bounds[li][2], 3), raw_bounds[li][3]))

        if best_attempt is None or score > best_attempt[0]:
            best_attempt = (score, grp_wav, slices)
        if overall_ratio >= 0.72 and len(heard_concat) <= len(exp_concat) * 1.25 + 6:
            break

    if best_attempt is None:
        raise RuntimeError(f"旁白整组 {grp_key} 合成/切分全部失败")

    score, grp_wav, slices = best_attempt
    print(f"[整组旁白] {grp_key} ({len(group_items)}句, model={os.environ.get('GEMINI_TTS_MODEL', LOCKED_GEMINI_TTS_MODEL)}, match={score:.2f})")

    out_qcs = []
    for idx, (it, (cs, ce, _, lmatch, hseg)) in enumerate(zip(group_items, slices)):
        lid = it["id"]
        sub_wav = raw_dir / f"{lid}_grp.wav"
        norm_wav = norm_dir / f"{lid}.wav"
        ss_t = max(0.0, cs - 0.02) if idx == 0 else max(0.0, cs)
        to_t = (ce + 0.08) if idx == len(group_items) - 1 else ce
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{ss_t:.3f}",
            "-to", f"{to_t:.3f}",
            "-i", str(grp_wav),
            "-ar", "24000", "-ac", "1", str(sub_wav),
        ], check=True)
        pre_dur = max(0.2, ce - cs)
        pre_syl = count_syllables(it["tts_text"]) / pre_dur
        normalize_audio(sub_wav, norm_wav, is_character=False, expected_syllables=count_syllables(it["tts_text"]))
        post_dur = probe_duration_ms(norm_wav) / 1000.0
        post_syl = round(count_syllables(it["tts_text"]) / max(0.2, post_dur), 2)
        out_qcs.append({
            "id": lid,
            "speaker": "旁白",
            "engine": f"gemini_{os.environ.get('GEMINI_TTS_MODEL', LOCKED_GEMINI_TTS_MODEL)}_charon_group",
            "group": grp_key,
            "group_match_ratio": lmatch,
            "whisper_heard": hseg,
            "duration_s": round(post_dur, 3),
            "post_syl_per_s": post_syl,
            "repeat_suspect": False,
            "truncation_suspect": lmatch < 0.45,
        })
        print(f"  [切句] {lid}: {post_dur:.2f}s ({post_syl} syl/s, asr_match={lmatch:.2f}) | {hseg[:28]}")
    return out_qcs


async def run_pipeline(
    base_dir: Path,
    dry_run: bool = False,
    limit: int = 0,
    preview_macos_say: bool = False,
    preview_edge_tts: bool = False,
    confirm_paid_tts: bool = False,
    use_whisper: bool = True,
    char_candidates: int = 1,
    narrator_attempts: int = 1,
    only_ids: set[str] | None = None,
):
    lines_path = base_dir / "03_tts_lines.json"
    errs = validate_file(lines_path)
    if errs:
        raise SystemExit("❌ 校验未通过，阻断配音：\n  - " + "\n  - ".join(errs))

    rows = json.loads(lines_path.read_text(encoding="utf-8"))
    if limit > 0:
        rows = rows[:limit]

    # Paid-API safety lock: without explicit preview or --confirm-paid-tts, force dry-run.
    if not dry_run and not preview_macos_say and not preview_edge_tts and not confirm_paid_tts:
        print("🔒 安全锁：未传入 --preview-edge-tts 或 --confirm-paid-tts，为保护付费额度自动转为干跑计划（0 次付费请求）。")
        dry_run = True

    if preview_edge_tts:
        audio_mode = "preview_edge_tts"
        raw_dir = base_dir / "audio_raw_preview"
        norm_dir = base_dir / "audio_norm_preview"
    elif preview_macos_say:
        audio_mode = "preview_macos_say"
        raw_dir = base_dir / "audio_raw_preview"
        norm_dir = base_dir / "audio_norm_preview"
    else:
        audio_mode = "final_paid"
        raw_dir = base_dir / "audio_raw"
        norm_dir = base_dir / "audio_norm"
    manifest_path = base_dir / "audio_manifest.json"
    qc_path = base_dir / "audio_qc_report.json"

    if dry_run:
        has_gem = bool(os.environ.get("GEMINI_API_KEY"))
        has_brz = bool(os.environ.get("BREEZE_API_KEY"))
        has_volc = bool(
            os.environ.get("VOLC_TTS_API_KEY")
            or (os.environ.get("VOLC_TTS_APP_ID") and (os.environ.get("VOLC_TTS_ACCESS_KEY") or os.environ.get("VOLC_TTS_TOKEN")))
        )
        print(f"[DRY-RUN] {base_dir.name}: 校验通过 {len(rows)} 句 | GEMINI={has_gem} | BREEZE={has_brz} | VOLC={has_volc} | CHAR_CANDIDATES={char_candidates}")
        seen_spk = set()
        for r in rows:
            spk = r["speaker"]
            if spk in seen_spk:
                continue
            seen_spk.add(spk)
            vspec = VOICE_SPEC[spk]
            edge_tag = "EdgeFemale" if vspec["is_char"] else "EdgeNarrator"
            if spk == "豆包" and has_volc:
                route = f"Volcengine({vspec['volc_id']})"
            elif has_brz and vspec.get("breeze_id"):
                route = f"Breeze({vspec['breeze_id']})"
            elif has_gem:
                route = f"Gemini({vspec['gemini']})"
            else:
                route = f"{edge_tag}({vspec['edge']}, pitch={vspec.get('edge_pitch', '+0Hz')}, rate={vspec.get('edge_rate', '+16%')})"
            print(f"  - [{spk}] -> {route} | 示例 {r['id']} tone={r['tone_en']!r}")
        return

    raw_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    qc_report = []

    i_row = 0
    while i_row < len(rows):
        item = rows[i_row]
        spk = item["speaker"]
        spec = VOICE_SPEC[spk]
        is_char = spec["is_char"]

        # Consecutive narrator lines with same group -> single grouped call (zero voice drift)
        if not is_char and not preview_macos_say and not preview_edge_tts:
            grp_key = item.get("group", item["id"])
            grp_items = [item]
            j_row = i_row + 1
            while j_row < len(rows) and not VOICE_SPEC[rows[j_row]["speaker"]]["is_char"] and rows[j_row].get("group", rows[j_row]["id"]) == grp_key:
                grp_items.append(rows[j_row])
                j_row += 1
            grp_fps = [
                _line_fingerprint({
                    "mode": audio_mode,
                    "engine": "gemini_group",
                    "model": os.environ.get("GEMINI_TTS_MODEL", LOCKED_GEMINI_TTS_MODEL),
                    "voice": spec["gemini"],
                    "tts_text": it["tts_text"],
                    "tone_en": it.get("tone_en", ""),
                    "group_texts": [x["tts_text"] for x in grp_items],
                    "norm_version": "v2",
                })
                for it in grp_items
            ]
            if all(_cache_matches(norm_dir / f"{it['id']}.wav", fp) for it, fp in zip(grp_items, grp_fps)) or (only_ids and not any(it["id"] in only_ids for it in grp_items)):
                for it in grp_items:
                    nw = norm_dir / f"{it['id']}.wav"
                    if nw.is_file():
                        print(f"[复用] {it['id']}")
                        manifest.append({**it, "wav": str(nw), "duration_ms": probe_duration_ms(nw), "audio_mode": audio_mode})
            else:
                qcs = synth_narrator_group(grp_items, raw_dir, norm_dir, use_whisper=use_whisper, max_attempts=narrator_attempts)
                qc_report.extend(qcs)
                for it, fp in zip(grp_items, grp_fps):
                    nw = norm_dir / f"{it['id']}.wav"
                    _write_cache_meta(nw, fp, {"audio_mode": audio_mode, "speaker": spk})
                    manifest.append({**it, "wav": str(nw), "duration_ms": probe_duration_ms(nw), "audio_mode": audio_mode})
            i_row = j_row
            continue

        lid = item["id"]
        norm_wav = norm_dir / f"{lid}.wav"
        edge_rate = spec.get("edge_rate", "+10%" if spk == "旁白" else "+16%")
        edge_pitch = spec.get("edge_pitch", "+0Hz")
        if preview_edge_tts:
            engine_name = f"edge_tts_preview_{spec['edge']}"
            fp = _line_fingerprint({
                "mode": audio_mode,
                "engine": engine_name,
                "voice": spec["edge"],
                "pitch": edge_pitch,
                "rate": edge_rate,
                "tts_text": item["tts_text"],
                "tone_en": item.get("tone_en", ""),
                "norm_version": "v4_char" if is_char else "v3",
            })
        elif preview_macos_say:
            engine_name = "macos_say_preview"
            fp = _line_fingerprint({
                "mode": audio_mode,
                "engine": engine_name,
                "voice": "Tingting",
                "tts_text": item["tts_text"],
                "norm_version": "v3",
            })
        else:
            voice_id = spec.get("volc_id", "") if spk == "豆包" else spec.get("breeze_id", "")
            engine_name = "volc_seed_tts_2" if spk == "豆包" else f"breeze_{voice_id}"
            fp = _line_fingerprint({
                "mode": audio_mode,
                "engine": engine_name,
                "voice": voice_id,
                "tts_text": item["tts_text"],
                "tone_en": item.get("tone_en", ""),
                "tone_zh": item.get("tone_zh", ""),
                "guidance_scale": float(item.get("guidance_scale", 2.5) or 2.5),
                "norm_version": "v3",
            })

        exp_syl = count_syllables(item["tts_text"])
        if only_ids and lid not in only_ids:
            if norm_wav.is_file():
                post_dur = probe_duration_ms(norm_wav) / 1000.0
                post_syl = round(exp_syl / max(0.2, post_dur), 2)
                print(f"[跳过复用] {lid} ({spk}) -> {post_dur:.2f}s ({post_syl} syl/s)")
                manifest.append({**item, "wav": str(norm_wav), "duration_ms": probe_duration_ms(norm_wav), "audio_mode": audio_mode})
            i_row += 1
            continue

        if not _cache_matches(norm_wav, fp):
            src_to_norm: Path | None = None
            best_qc: dict = {}

            if preview_macos_say:
                aiff = raw_dir / f"{lid}.aiff"
                synth_macos_say_preview(item["tts_text"], spk, aiff)
                src_to_norm = aiff
                best_qc = {"engine": "macos_say_preview", "qc_score": 0.0}
            elif preview_edge_tts:
                mp3 = raw_dir / f"{lid}_edge.mp3"
                last_exc: Exception | None = None
                for attempt in range(3):
                    try:
                        await synth_edge_tts(item["tts_text"], spk, mp3, rate=edge_rate, pitch=edge_pitch)
                        if mp3.is_file() and mp3.stat().st_size > 256:
                            last_exc = None
                            break
                        raise RuntimeError(f"Edge-TTS 返回过小音频: {mp3.stat().st_size if mp3.exists() else 0} bytes")
                    except Exception as exc:
                        last_exc = exc
                        if attempt < 2:
                            await asyncio.sleep(1.5 * (attempt + 1))
                if last_exc is not None:
                    raise RuntimeError(f"Edge-TTS 失败（禁静默回退 say）{lid} ({spk}): {last_exc}") from last_exc
                src_to_norm = mp3
                best_qc = {"engine": engine_name, "voice": spec["edge"], "pitch": edge_pitch, "rate": edge_rate, "qc_score": 0.0}
            else:
                n_cand = max(1, char_candidates)
                cands = []
                used_engine = ""
                for att in range(n_cand):
                    cand_wav = raw_dir / f"{lid}_c{att}.wav"
                    if spk == "豆包":
                        if not synth_volc_doubao(item["tts_text"], cand_wav):
                            raise RuntimeError(f"豆包锁定火山 seed-tts-2.0，缺少凭据，严禁切换备选模型 ({lid})")
                        used_engine = "volc_seed_tts_2"
                    elif spec.get("breeze_id"):
                        if not synth_breeze_tts(
                            item["tts_text"],
                            item["tone_en"],
                            spk,
                            cand_wav,
                            tone_zh=item.get("tone_zh", ""),
                            guidance_scale=float(item.get("guidance_scale", 2.5) or 2.5),
                        ):
                            raise RuntimeError(f"{spk} 锁定 Breeze TTS 2，缺少凭据，严禁切换备选模型 ({lid})")
                        used_engine = f"breeze_{spec['breeze_id']}"
                    else:
                        raise RuntimeError(f"角色 {spk} 未绑定锁定音色，严禁切换备选模型 ({lid})")
                    qc = whisper_qc(cand_wav, item["tts_text"], run_asr=use_whisper)
                    cands.append((cand_wav, qc))

                cands_sorted = sorted(cands, key=lambda x: x[1]["qc_score"], reverse=True)
                src_to_norm, best_qc = cands_sorted[0]
                best_qc["engine"] = used_engine
                best_qc["candidates"] = [p.name for p, _ in cands]
                best_qc["chosen_candidate"] = src_to_norm.name

            if preview_edge_tts:
                applied_tempo = normalize_audio(
                    src_to_norm,
                    norm_wav,
                    is_character=is_char,
                    expected_syllables=exp_syl,
                    adaptive_char=True,
                )
            else:
                # 对齐 EP09 实测语速：付费角色同样启用自适应语速（5.00–5.45 syl/s，中心 5.22），防止早期 3.7–4.1 syl/s 拖沓
                applied_tempo = normalize_audio(
                    src_to_norm,
                    norm_wav,
                    is_character=is_char,
                    expected_syllables=exp_syl,
                    adaptive_char=True,
                )
            post_dur = probe_duration_ms(norm_wav) / 1000.0
            post_syl = round(exp_syl / max(0.2, post_dur), 2)
            _write_cache_meta(norm_wav, fp, {
                "audio_mode": audio_mode,
                "speaker": spk,
                "engine": best_qc.get("engine"),
                "voice": best_qc.get("voice", spec.get("edge", "")),
                "pitch": edge_pitch,
                "atempo": applied_tempo,
                "duration_s": round(post_dur, 3),
                "expected_syllables": exp_syl,
                "post_syl_per_s": post_syl,
            })
            qc_report.append({
                "id": lid,
                "speaker": spk,
                "duration_s": round(post_dur, 3),
                "expected_syllables": exp_syl,
                "post_syl_per_s": post_syl,
                "atempo": applied_tempo,
                "reused": False,
                **best_qc,
            })
            print(f"[配音] {lid} ({spk}, {best_qc.get('engine')}, pitch={edge_pitch}, atempo={applied_tempo}) -> {post_dur:.2f}s ({post_syl} syl/s)")
        else:
            post_dur = probe_duration_ms(norm_wav) / 1000.0
            post_syl = round(exp_syl / max(0.2, post_dur), 2)
            qc_report.append({
                "id": lid,
                "speaker": spk,
                "engine": engine_name,
                "voice": spec.get("edge", ""),
                "pitch": edge_pitch,
                "duration_s": round(post_dur, 3),
                "expected_syllables": exp_syl,
                "post_syl_per_s": post_syl,
                "reused": True,
            })
            print(f"[复用] {lid} ({spk}) -> {post_dur:.2f}s ({post_syl} syl/s)")

        dur_ms = probe_duration_ms(norm_wav)
        manifest.append({**item, "wav": str(norm_wav), "duration_ms": dur_ms, "audio_mode": audio_mode})
        i_row += 1

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    qc_path.write_text(json.dumps(qc_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total_s = sum(x["duration_ms"] + x["pause_after_ms"] for x in manifest) / 1000.0
    print(f"\n✅ 完成 {len(manifest)} 句配音（mode={audio_mode}，约 {total_s:.1f} 秒），清单={manifest_path.name}，质检={qc_path.name}")

    # 全量语速统计表（含 [复用] 句）
    print("\n📊 全量语速质检汇总（全部 {} 句，音节/秒 syl/s）：".format(len(manifest)))
    by_spk: dict[str, list[tuple[str, float, float, int]]] = {}
    anomalies: list[tuple[str, str, float, float, int]] = []
    for entry in manifest:
        eid = entry["id"]
        espk = entry["speaker"]
        edur = max(0.2, entry["duration_ms"] / 1000.0)
        esyl = count_syllables(entry["tts_text"])
        erate = round(esyl / edur, 2)
        by_spk.setdefault(espk, []).append((eid, erate, round(edur, 2), esyl))
        if erate < 4.8 or erate > 6.3:
            anomalies.append((eid, espk, erate, round(edur, 2), esyl))
    print(f"  {'角色':<10} {'句数':>4} {'最低':>6} {'均速':>6} {'最高':>6}")
    print("  " + "-" * 38)
    for espk, items in by_spk.items():
        rates = [x[1] for x in items]
        print(f"  {espk:<10} {len(rates):>4} {min(rates):>6.2f} {sum(rates)/len(rates):>6.2f} {max(rates):>6.2f}")
    all_rates = [x[1] for items in by_spk.values() for x in items]
    if all_rates:
        print("  " + "-" * 38)
        print(f"  {'全片汇总':<10} {len(all_rates):>4} {min(all_rates):>6.2f} {sum(all_rates)/len(all_rates):>6.2f} {max(all_rates):>6.2f}")
    if anomalies:
        print(f"\n⚠️ 发现 {len(anomalies)} 句语速异常（<4.8 或 >6.3 syl/s）：")
        for eid, espk, erate, edur, esyl in anomalies:
            print(f"  - {eid} ({espk}): {erate:.2f} syl/s ({esyl} syl / {edur:.2f}s)")
    else:
        print("\n✅ 全片 0 句异常（所有句子均落在 4.8–6.3 syl/s 区间内）。")


def cli_main(ep_dir: Path):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="仅校验文本与打印路由，不请求 TTS")
    ap.add_argument("--limit", type=int, default=0, help="仅处理前 N 句（用于试跑测试）")
    ap.add_argument("--preview-macos-say", action="store_true", help="离线零 Key 预览模式（macOS say）")
    ap.add_argument("--preview-edge-tts", action="store_true", help="免费零额度神经语音预览模式（微软 Edge-TTS，严禁触碰付费 TTS API）")
    ap.add_argument("--confirm-paid-tts", action="store_true", help="显式确认后才允许调用付费 TTS API（Gemini/Breeze/火山）")
    ap.add_argument("--no-whisper", action="store_true", help="跳过 faster-whisper 复读检查")
    ap.add_argument("--char-candidates", type=int, default=1, help="角色配音（Breeze/Gemini/火山）每句保存的候选数（默认 1，省额度）")
    ap.add_argument("--narrator-attempts", type=int, default=1, help="旁白整组最大尝试次数（默认 1，省额度，有问题再单组重跑）")
    ap.add_argument("--only-ids", type=str, default="", help="仅重新生成指定 ID（逗号分隔），其余句沿用缓存")
    args = ap.parse_args()
    only_ids = {x.strip() for x in args.only_ids.split(",") if x.strip()} if args.only_ids.strip() else None
    asyncio.run(run_pipeline(
        ep_dir,
        dry_run=args.dry_run,
        limit=args.limit,
        preview_macos_say=args.preview_macos_say,
        preview_edge_tts=args.preview_edge_tts,
        confirm_paid_tts=args.confirm_paid_tts,
        use_whisper=not args.no_whisper,
        char_candidates=args.char_candidates,
        narrator_attempts=args.narrator_attempts,
        only_ids=only_ids,
    ))
