#!/usr/bin/env python3
"""第四步：根据 audio_manifest.json 生成 SRT 字幕、剪映/PR 时间线标记表，以及可预览的粗剪 MP4。"""
import csv
import json
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
MANIFEST_PATH = BASE_DIR / "audio_manifest.json"
RENDER_DIR = BASE_DIR / "renders"
BGM_DIR = BASE_DIR / "assets" / "bgm"
OUT_DIR = BASE_DIR / "output"


def fmt_srt_time(ms: int) -> str:
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def build_timeline_and_srt(manifest):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    srt_lines = []
    csv_rows = []
    cursor_ms = 0

    for idx, item in enumerate(manifest, start=1):
        start_ms = cursor_ms
        end_ms = start_ms + item["duration_ms"]
        srt_lines.append(f"{idx}\n{fmt_srt_time(start_ms)} --> {fmt_srt_time(end_ms)}\n{item['text']}\n")
        csv_rows.append({
            "序号": idx,
            "句号": item["id"],
            "幕": item["act"],
            "开始时间": fmt_srt_time(start_ms),
            "结束时间": fmt_srt_time(end_ms),
            "时长ms": item["duration_ms"],
            "句后停顿ms": item["pause_after_ms"],
            "角色": item["speaker"],
            "立绘路径": item["sprite"] or "",
            "画面/镜头": item["clip"],
            "BGM编号": item["bgm"],
            "SFX编号": ",".join(str(x) for x in item["sfx"]),
            "台词": item["text"],
        })
        cursor_ms = end_ms + item["pause_after_ms"]

    srt_path = OUT_DIR / "EP09_Nova娘_字幕.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    csv_path = OUT_DIR / "EP09_剪辑轨对照表.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"✅ 已输出字幕: {srt_path}")
    print(f"✅ 已输出剪辑轨对照表: {csv_path}")
    return srt_path, csv_path, cursor_ms


def build_full_voice_track(manifest) -> Path:
    """将全部单句 WAV 与精确句后静音拼接为一条整轨人声 WAV。"""
    parts_dir = OUT_DIR / "_voice_parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    concat_list = parts_dir / "concat.txt"
    lines = []

    for item in manifest:
        wav = Path(item["wav"]).resolve()
        lines.append(f"file '{wav}'\n")
        if item["pause_after_ms"] > 0:
            sil = parts_dir / f"sil_{item['pause_after_ms']}ms.wav"
            if not sil.exists():
                dur_s = item["pause_after_ms"] / 1000.0
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                    "-t", f"{dur_s:.3f}", str(sil),
                ], check=True)
            lines.append(f"file '{sil.resolve()}'\n")

    concat_list.write_text("".join(lines), encoding="utf-8")
    voice_out = OUT_DIR / "EP09_全片人声轨.wav"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy", str(voice_out),
    ], check=True)
    print(f"✅ 已输出整轨人声（含 0.5s 冷幽默气口）: {voice_out}")
    return voice_out


def main():
    if not MANIFEST_PATH.exists():
        print("❌ 未找到 audio_manifest.json，请先运行 03_generate_tts_and_normalize.py")
        return
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    build_timeline_and_srt(manifest)
    build_full_voice_track(manifest)
    print("\n🎬 下一步：将 output/ 下的整轨人声 + SRT 字幕 + renders/*.mp4 + assets/bgm + assets/sfx 拖入剪映/PR，按 CSV 对齐画面卡片即可出片。")


if __name__ == "__main__":
    main()
