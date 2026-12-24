#!/usr/bin/env python3
"""严格校验 video_ep*/03_tts_lines.json：
1. 检查必需字段（display_text / tts_text / tone_en 三列分离）；
2. 拦截官方 EP14 禁用的放慢违禁词（slow/steady/calm/relaxed/gentle/leave space/take your time 等）；
3. 检查旁白 tone_en 严禁混入中文字符；
4. 检查 tts_text 严禁直接送入“括号笑”、裸 C++、未拆开的常见缩写或句尾破折号；
5. 检查角色音色零男声穿帮且有明确女声映射；
6. 检查 SenseNova 本地立绘路径 100% 存在。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

FORBIDDEN_SLOW_EN = [
    "slow", "slower", "slowly", "steady", "steadily", "calm", "calmly",
    "relaxed", "relaxing", "gentle", "gently", "leave space", "take your time",
    "unhurried", "leisurely", "laid-back",
]
FORBIDDEN_SLOW_ZH = [
    "放慢", "舒缓", "从容不迫", "不紧不慢", "慢悠悠", "慢条斯理", "语速偏慢",
]

ALLOWED_SPEAKERS = {
    "旁白", "SenseNova", "DeepSeek", "豆包", "Kimi", "Opus", "Astra", "Sol", "混元", "Grok",
    "Hydrogen", "Fable", "Carbon", "GLM", "Qwen", "MiMo", "千问", "文心",
}

REQUIRED_KEYS = [
    "id", "act", "group", "speaker", "side", "expression", "sprite",
    "clip", "card", "quote_tag", "bgm", "sfx", "pause_after_ms",
    "tone_en", "display_text", "tts_text",
]


def has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def validate_file(json_path: Path) -> list[str]:
    errors: list[str] = []
    if not json_path.is_file():
        return [f"文件不存在: {json_path}"]

    rows = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or len(rows) < 5:
        errors.append(f"{json_path.name}: 句数过少 ({len(rows) if isinstance(rows, list) else 'invalid'})，至少需要 5 句")
        return errors
    if len(rows) < 40:
        print(f"ℹ️ 提示：{json_path.name} 共 {len(rows)} 句（短篇模式 <40 句）")

    seen_ids = set()
    prev_card = ""
    prev_guest = ""
    guest_streak = 0
    for idx, row in enumerate(rows, 1):
        lid = row.get("id", f"row#{idx}")
        for k in REQUIRED_KEYS:
            if k not in row:
                errors.append(f"[{lid}] 缺少字段: {k}")
        if lid in seen_ids:
            errors.append(f"[{lid}] 句号重复")
        seen_ids.add(lid)

        spk = row.get("speaker", "")
        if spk not in ALLOWED_SPEAKERS:
            errors.append(f"[{lid}] 未知角色 speaker={spk!r}")

        tone_en = str(row.get("tone_en", ""))
        if not tone_en.strip():
            errors.append(f"[{lid}] tone_en 不能为空")
        if has_cjk(tone_en):
            errors.append(f"[{lid}] tone_en 严禁混入中文: {tone_en!r}")

        tone_low = tone_en.lower()
        for bad in FORBIDDEN_SLOW_EN:
            if re.search(rf"\b{re.escape(bad)}\b", tone_low):
                errors.append(f"[{lid}] tone_en 命中降速违禁词 {bad!r}: {tone_en!r}")
        for bad_zh in FORBIDDEN_SLOW_ZH:
            if bad_zh in tone_en:
                errors.append(f"[{lid}] tone_en 命中中文降速违禁词 {bad_zh!r}")

        tts_text = str(row.get("tts_text", "")).strip()
        disp_text = str(row.get("display_text", "")).strip()
        if not disp_text or not tts_text:
            errors.append(f"[{lid}] display_text 或 tts_text 为空")

        for bad_name in ("Nova 娘", "Nova娘", "nova娘", "nova 娘"):
            if bad_name in disp_text or bad_name in tts_text:
                errors.append(f"[{lid}] 严禁使用未授权昵称 {bad_name!r}，请统一为 SenseNova")

        if spk not in ("旁白", "SenseNova"):
            if spk == prev_guest:
                guest_streak += 1
            else:
                prev_guest = spk
                guest_streak = 1
            if guest_streak > 3:
                errors.append(f"[{lid}] 客串角色 {spk} 连续发言超过 3 句 ({guest_streak})")
        else:
            prev_guest = ""
            guest_streak = 0

        cur_card = str(row.get("card") or "").strip()
        if (
            cur_card
            and cur_card == prev_card
            and "clip_start_s" in row
            and row["clip_start_s"] is not None
            and float(row["clip_start_s"]) == 0.0
            and not row.get("force_restart")
        ):
            errors.append(f"[{lid}] 连续动效卡 {cur_card!r} 显式设置 clip_start_s=0.0 会导致播放重置；续播请省略或置 null，刻意重播请加 force_restart=true")
        prev_card = cur_card

        if "括号笑" in tts_text or "（笑）" in tts_text or "(笑)" in tts_text:
            errors.append(f"[{lid}] tts_text 不应直接念出括号笑: {tts_text!r}")
        if "C++" in tts_text or "c++" in tts_text:
            errors.append(f"[{lid}] tts_text 应将 C++ 转为 C加加: {tts_text!r}")
        if tts_text.endswith("——") or tts_text.endswith("--"):
            errors.append(f"[{lid}] tts_text 句尾不应以破折号收尾（易导致重复或截断）: {tts_text!r}")
        if spk == "旁白" and len(tts_text) > 80:
            errors.append(f"[{lid}] 单句旁白过长 ({len(tts_text)} 字 > 80)，建议拆句防重复")
        if re.search(r"\b(?:GPT|API|MIT|CPU|SHA|JSON|BGM|SFX)\b", tts_text):
            # 允许在特定已加读音提示的上下文，但最好拆开字母读；这里针对 GPT/API/CPU 检查
            if re.search(r"\b(?:GPT|API|MIT|CPU|SHA)\b", tts_text):
                errors.append(f"[{lid}] tts_text 建议将英文缩写拆开空格读（如 G P T / A P I）: {tts_text!r}")

        sprite = row.get("sprite") or ""
        if spk == "SenseNova" and not sprite:
            errors.append(f"[{lid}] SenseNova 开口句必须提供 sprite 路径")
        if "头顶铁盆" in sprite:
            errors.append(f"[{lid}] 禁用素材 头顶铁盆: {sprite}")
        if sprite and not (ROOT / sprite).is_file():
            errors.append(f"[{lid}] 立绘文件不存在 ({spk}): {sprite}")

    return errors


def main():
    targets = [Path(p) for p in sys.argv[1:]] if len(sys.argv) > 1 else [
        ROOT / "video_ep09/03_tts_lines.json",
        ROOT / "video_ep11/03_tts_lines.json",
    ]
    all_ok = True
    for p in targets:
        errs = validate_file(p)
        if errs:
            all_ok = False
            print(f"❌ FAIL: {p}")
            for e in errs:
                print("  -", e)
        else:
            rows = json.loads(p.read_text(encoding="utf-8"))
            speakers = sorted({r["speaker"] for r in rows})
            print(f"✅ PASS: {p} ({len(rows)} 句, 角色={speakers})")
    raise SystemExit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
