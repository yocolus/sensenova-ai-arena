# 第 9 集《Nova 娘踢馆造桥》全流程制作手册（代码化粗剪 + 剪映精修指南）

本目录 `video_ep09/` 已经把喵喵原视频质量所需的全套代码化流水线配齐（含正赛 39m42s + 真实番外加时 32.63 分 + `--analysis` 受力红蓝上色 + L4 翻水实景 + 数据动效卡 + EP14 级配音质检 + 自动混音/双色 ASS 字幕/预览粗剪 + 封面与发布包）。

> 唯一真源规范与零撞车 TTS 音色、Breeze 免费额度与许可说明见 [`../docs/PROJECT_SPEC.md`](../docs/PROJECT_SPEC.md)。

## 一、全套文件清单

| 文件 | 作用 |
|---|---|
| `docs/EP09_SCRIPT.md` | 正式旗舰版 8 分钟分镜剧本（78 句，含 15s 钩子 + 3 次双时钟处刑 + 60s 结构解剖 + What-If + 群口吐槽） |
| `video_ep09/render_clips.json` | 官方 `render3d.py` 10 段 3D 镜头参数表（含 L4 翻水、番外守住 Opus、2 条 `--analysis` 受力透视） |
| `video_ep09/extra_designs/` | 正赛档案保留的真实 L4 液压桥 3 秒翻水设计（仅用于 3D 画面回放，不进正式提交） |
| `video_ep09/cards_raw/` | 可选放置真实实机截图的目录（自动嵌入对应 1080p 卡片并加盖 `实机证据`角标） |
| `video_ep09/01_export_replays_and_render3d.py` | 自动检查并跨平台编译物理内核、导出 9 份回放 JSON，并渲染 1080p 30fps 无声 3D MP4 |
| `video_ep09/02_download_mixkit_audio.py` | 统一共享缓存下载 Mixkit BGM 与 SFX（与 EP11 跨集复用） |
| `video_ep09/03_tts_lines.json` | 三列分离结构化表（`display_text` / `tts_text` / `tone_en`，零违禁降速词） |
| `video_ep09/03_generate_tts_and_normalize.py` | EP14 级配音（旁白 `Charon` + `--char-candidates 3` 角色 3 候选抽卡 + `faster-whisper` 质检 + `-16 LUFS`） |
| `video_ep09/04_build_timeline_and_roughcut.py` | 自动产出 `EP09_subtitles.srt`、`EP09_subtitles_dual.ass`、`EP09_timeline.csv`、3 条分轨、`EP09_master_audio.wav` 与 `EP09_final_preview.mp4` |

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

# 5. 自动混音 (-12dB 闪避 + 1.5s 交叉淡化 + -14 LUFS) + ASS 字幕 + 独立正片粗剪预览 + 封面文案包
python3 video_ep09/04_build_timeline_and_roughcut.py
python3 scripts/media/build_publish_kit.py --ep ep09
```

## 三、人工精修清单（约 15–20 分钟）

1. 将 `video_ep09/output/stems/`、`EP09_subtitles_dual.ass`、`EP09_final_preview.mp4`、`renders/*.mp4` 拖入剪映 / DaVinci Resolve。
2. 仅微调 3–5 处抖包袱气口（如“四点零六”、“四点十八”、番外守住 Opus 5.5 反转瞬间），如需对比原视频可贴 2 段 2–3 秒原 UP 切片并标明出处 `原视频：喵了个猫了个咪了个猫`。
3. 通看全片确认无音画漂移后导出 `EP09_正片.mp4`（1080p 30fps H.264 14–16Mbps，-14 LUFS），作为**第 1 期独立视频**投稿，封面与简介直接取自 `EP09_cover_16x9.png` 与 `video_ep09/PUBLISH_GUIDE.md`（若需额外无旁白纯享素材包可自选跑 `build_p2_purecut.py`）。
