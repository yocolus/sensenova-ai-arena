# 第 9 集《Nova 娘踢馆造桥》全流程制作手册（代码化粗剪 + 剪映精修指南）

本目录 `video_ep09/` 已经把喵喵原视频质量所需的全套代码化流水线配齐（含正赛 39m42s + 真实番外加时 32.63 分 + `--analysis` 受力红蓝上色 + L4 翻水实景 + 数据动效卡 + EP14 级配音质检 + 自动混音/双色 ASS 字幕/预览粗剪 + P2 纯享版）。

> 唯一真源规范与零撞车 TTS 音色见 [`../docs/PROJECT_SPEC.md`](../docs/PROJECT_SPEC.md)。

## 一、全套文件清单

| 文件 | 作用 |
|---|---|
| `docs/EP09_Nova娘踢馆造桥_完整视频分镜脚本.md` | v4.0 旗舰 8–10 分钟版分镜剧本（正赛 + 番外加时 + What-If + 跨角色群口吐槽） |
| `video_ep09/render_3d_clips.json` | 官方 `render3d.py` 9 段 3D 镜头参数表（含 L4 翻水、番外守住 Opus、2 条 `--analysis` 受力透视） |
| `video_ep09/extra_designs/` | 正赛档案保留的真实 L4 液压桥 3 秒翻水设计（仅用于 3D 画面回放，不进正式提交） |
| `video_ep09/01_export_replays_and_render3d.py` | 自动检查并跨平台编译物理内核、导出 9 份回放 JSON，并渲染 1080p 30fps 无声 3D MP4 |
| `video_ep09/02_download_mixkit_audio.py` | 统一共享缓存下载全部 5 首 Mixkit BGM + 14 个 SFX（与 EP11 跨集复用） |
| `video_ep09/03_tts_lines.json` | 三列分离结构化表（`display_text` / `tts_text` / `tone_en`，零违禁降速词） |
| `video_ep09/03_generate_tts_and_normalize.py` | EP14 级配音（旁白 `Charon` 1.0× + 3 候选 + `faster-whisper` 质检 + 5.1–6.0 音节/秒；Nova 娘用独立女声、彻底禁用男声） |
| `video_ep09/04_build_timeline_and_roughcut.py` | 自动产出双色 ASS 字幕、SRT、CSV、4 条分轨 WAV、`-14 LUFS` 混音，以及 `roughcut_preview.mp4` 粗剪成片 |

## 二、一键代码化出片流程

```bash
cd /Users/zhoulin5/Downloads/sensenova-ai-arena

# 1. 运行第 9 集深度分析与 What-If 对照实验（生成 analysis/ep09/*.csv）
python3 analysis/ep09_bridge_analysis.py

# 2. 导出 9 份回放 JSON；如有 meow-ai-arena/bridge/renderer 则自动出 1080p 3D MP4
python3 video_ep09/01_export_replays_and_render3d.py --skip-render   # 无 renderer 时仅导回放
# MEOW_ARENA_DIR=/path/to/meow-ai-arena python3 video_ep09/01_export_replays_and_render3d.py

# 3. 同步客串 AI 娘 MIT 表情包 + 下载共享 Mixkit 音频
python3 scripts/media/sync_guest_expressions.py
python3 video_ep09/02_download_mixkit_audio.py

# 4. 批量生成 1080p 动效数据卡片 + 校验剧本 + 生成配音
python3 scripts/media/render_data_cards.py --ep ep09
python3 scripts/media/validate_tts_script.py video_ep09/03_tts_lines.json
export GEMINI_API_KEY="你的Key"   # 配音用 Charon/Kore；也支持 BREEZE_API_KEY / VOLC_TTS_KEY
python3 video_ep09/03_generate_tts_and_normalize.py

# 5. 自动混音 (-12dB 闪避 + 1.5s 交叉淡化 + -14 LUFS) + ASS 字幕 + 粗剪预览 + P2 纯享版
python3 video_ep09/04_build_timeline_and_roughcut.py
python3 scripts/media/build_p2_purecut.py --ep ep09
```

## 三、人工精修清单（约 15–20 分钟）

1. 将 `video_ep09/output/stems/` 4 条独立分轨、`roughcut_preview.mp4`、`renders/*.mp4` 拖入剪映 / DaVinci Resolve。
2. 仅微调 3–5 处抖包袱气口（如“四点零六”、“四点十八”、番外守住 Opus 5.5 反转瞬间），如需对比原视频可贴 2 段 2–3 秒原 UP 切片并标明出处 `原视频：喵了个猫了个咪了个猫`。
3. 通看全片确认无音画漂移后导出 `P1_正片.mp4`（1080p 30fps H.264 14–16Mbps，-14 LUFS），连同 `P2_完整对局纯享版.mp4` 双 P 投稿，简介附上 `docs/PROJECT_SPEC.md` 中的完整 MIT、小叶子XIYZ 与 Mixkit 署名。
