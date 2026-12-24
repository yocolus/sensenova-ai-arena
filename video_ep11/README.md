# EP11《回旋镖大作战》代码化视频制作流水线与操作手册

本目录对应终版剧本 [`../docs/EP11_SCRIPT.md`](../docs/EP11_SCRIPT.md)（75 句终版合成，**作为本系列第 2 期独立投稿**，承接第 1 期 EP09 造桥提前交卷后手搓 `clock.json` 的伏笔）。

> 唯一真源规范、零撞车 TTS 音色与开源署名见 [`../docs/PROJECT_SPEC.md`](../docs/PROJECT_SPEC.md)；B 站已投稿链接、标题、简介、标签与精准时间戳见 [`PUBLISH_GUIDE.md`](PUBLISH_GUIDE.md)。

## 一、一键代码化流水线

```bash
cd /Users/zhoulin5/Downloads/sensenova-ai-arena

# 1. 自动扫描并筛选有高光操作/反杀/偷局的种子，写入 selected_replays.json 并更新 render_clips.json
python3 video_ep11/00_select_highlight_seeds.py --apply

# 2. 生成第 11 集深度代码剖析与 1,664 局统计 CSV（含 298 行全榜最短对比 & 混战前十机制拆解）
python3 analysis/ep11_boomerang_analysis.py

# 3. 导出 DART-REPLAY 2 回放文件并调用 Blender 渲染 3D 实机（自动注入 SenseNova 9 格高挑体素小人）
python3 video_ep11/01_export_replays_and_render3d.py
# MEOW_ARENA_DIR=/path/to/meow-ai-arena python3 video_ep11/01_export_replays_and_render3d.py --render --procs 3

# 4. 下载共享 Mixkit 音频并校验/生成/归一化配音
python3 video_ep11/02_download_mixkit_audio.py
python3 scripts/media/validate_tts_script.py video_ep11/03_tts_lines.json
python3 video_ep11/03_generate_tts_and_normalize.py --preview-edge-tts
# python3 video_ep11/03_generate_tts_and_normalize.py --confirm-paid-tts

# 5. 预检 & 合成终版成片（1080p 30fps CFR / -14 LUFS 混音 / 封面生成）
.venv/bin/python3 video_ep11/04_build_ep11_video.py --preflight
.venv/bin/python3 video_ep11/04_build_ep11_video.py --render
.venv/bin/python3 scripts/media/render_ep11_covers.py
```

## 二、关于 SenseNova Blender 体素小人（Nova 娘形象）自动注入

`01_export_replays_and_render3d.py` 在启用 `--render` 时会自动把 `art/sensenova-chan/05_体素小人/sensenova.py` 和 `06_视频立绘与表情/expressions/SenseNova/头像_方.png` 幂等注入外部 `meow-ai-arena/boomerang/renderer/`（并在 `render_clips.json` 中全程使用 `"roster": "sensenova,..."` 和 `"labels": "sensenova=SenseNova,..."`），彻底不再借用绿发 `sol` 冒充。

## 三、Windows 云端终验与交付物

- 已集成 GitHub Actions「评测第11集-回旋镖 (Windows)」勾选 `full: true` 跑满 **1,664 局**的终验报告（`submissions/boomerang/sensenova/eval_windows/`；旧 416 局归档于 `eval_windows_416/`）。
- 成片与投稿资料见 [`PUBLISH_GUIDE.md`](PUBLISH_GUIDE.md)（已投稿至 https://www.bilibili.com/video/BV1a9U9z1EUM/ ）。
