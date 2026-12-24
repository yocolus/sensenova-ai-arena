# Ep10《纸上谈兵 · 十号插班生》代码化视频制作流水线与操作手册

本目录对应终版剧本 [`../docs/EP10_SCRIPT.md`](../docs/EP10_SCRIPT.md)（`57` 句，`7 分 23.9 秒`，`1920×1080` 30fps CFR），全部数据源自 [`../submissions/battle/`](../submissions/battle/) 的 Windows 官方 `war.exe` 545 场终验档案与真实试跑彩蛋存档。

> 唯一真源规范、零撞车 TTS 音色与开源署名见 [`../docs/PROJECT_SPEC.md`](../docs/PROJECT_SPEC.md)；B 站投稿标题、简介、标签（含常驻必带 `AI无限竞技场`）与精准时间戳见 [`PUBLISH_GUIDE.md`](PUBLISH_GUIDE.md)。

## 一、一键代码化流水线

```bash
cd /Users/zhoulin5/Downloads/sensenova-ai-arena

# 1. 导出正式赛与番外试跑 .wrp 回放文件
python3 video_ep10/01_export_replays.py

# 2. 调用原仓 battle/renderer/src/make_video.py 批量渲染 1080p 30fps 3D 实机片段（含新版 h=6 体素主帅）
python3 video_ep10/02_render_3d_clips.py

# 3. 校验台词表并生成/归一化配音（先免费预览，确认后加 --confirm-paid-tts）
python3 scripts/media/validate_tts_script.py video_ep10/03_tts_lines.json
python3 video_ep10/03_generate_tts_and_normalize.py --preview-edge-tts
# python3 video_ep10/03_generate_tts_and_normalize.py --confirm-paid-tts

# 4. 预检 & 合成终版成片（100% 实机铺底 + 商汤红侧榜/浮窗 + 原赛 16:9 无黑边羽化 + 行走进度条）
python3 video_ep10/04_build_ep10_video.py --preflight
python3 video_ep10/04_build_ep10_video.py --render
```

## 二、成片交付物（本地输出位于 `video_ep10/output/`）

- `EP10_纸上谈兵_终版.mp4`：`1920×1080` H.264 / 30fps CFR / AAC `48kHz` 立体声（`443.90s` / `610.37 MB`）
- `EP10_cover_16x9.png`：`1920×1080` B 站横版封面
- `EP10_timeline.csv`、`EP10_ffprobe.json`、`EP10_成片抽帧.jpg`：57 句精准时间轴、音画校验与 6 帧终检联系表
- 投稿文案与章节时间戳：见 [`PUBLISH_GUIDE.md`](PUBLISH_GUIDE.md)
