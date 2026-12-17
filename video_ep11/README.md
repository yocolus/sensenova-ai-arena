# Ep11《回旋镖大作战》代码化视频制作流水线与操作手册

本目录对应脚本 [`../docs/EP11_SCRIPT.md`](../docs/EP11_SCRIPT.md)（70 句正式旗舰版），**作为本系列第 2 期发布**（承接第 1 期 EP09 造桥提前交卷后手搓 `clock.json` 的伏笔）。

> 唯一真源规范、零撞车 TTS 音色与 Breeze 许可说明见 [`../docs/PROJECT_SPEC.md`](../docs/PROJECT_SPEC.md)。可选实机证据截图放入 `video_ep11/cards_raw/` 即可自动嵌卡。

## 一、一键代码化流水线

```bash
cd /Users/zhoulin5/Downloads/sensenova-ai-arena

# 1. 自动扫描并筛选 6 场真正有高光操作/反杀/偷局的种子，写入 selected_replays.json 并更新 render_clips.json
python3 video_ep11/00_select_highlight_seeds.py --apply

# 2. 生成第 11 集深度代码剖析与 1,664 局统计 CSV（含 298 行全榜最短对比 & 混战前十机制拆解）
python3 analysis/ep11_boomerang_analysis.py

# 3. 导出 6 场 DART-REPLAY 2 回放文件（支持 macOS/Linux 与 Windows 双平台）
#    加上 --render 且设置 MEOW_ARENA_DIR 时，自动注入 Nova 娘专属 607 体素小人与顶栏头像并调用 Blender 出片
python3 video_ep11/01_export_replays_and_render3d.py
# MEOW_ARENA_DIR=/path/to/meow-ai-arena python3 video_ep11/01_export_replays_and_render3d.py --render --procs 3

# 4. 复用 EP09 已下载的 Mixkit 共享音频 + 同步客串表情 + 渲染 1080p 数据卡片
python3 video_ep11/02_download_mixkit_audio.py
python3 scripts/media/sync_guest_expressions.py
python3 scripts/media/render_data_cards.py --ep ep11

# 5. 校验分镜与配音表 + EP14 级配音 + 全自动混音/双色 ASS 字幕/独立正片粗剪 + 封面文案包
python3 scripts/media/validate_tts_script.py video_ep11/03_tts_lines.json
export GEMINI_API_KEY="你的Key"
python3 video_ep11/03_generate_tts_and_normalize.py
python3 video_ep11/04_build_timeline_and_roughcut.py
python3 scripts/media/build_publish_kit.py --ep ep11
```

## 二、关于 Nova 娘 Blender 体素小人自动注入

`01_export_replays_and_render3d.py` 在启用 `--render` 时会自动把 `art/sensenova-chan/05_体素小人/sensenova.py` 和 `06_视频透明立绘与12表情/expressions/SenseNova/头像_方.png` 幂等注入外部 `meow-ai-arena/boomerang/renderer/`（并在 `render_clips.json` 中全程使用 `"roster": "sensenova,..."` 和 `"labels": "sensenova=SenseNova,..."`），彻底不再借用绿发 `sol` 冒充。

## 三、Windows 云端终验与独立发布

- 已集成 GitHub Actions「评测第11集-回旋镖 (Windows)」勾选 `full: true` 跑满 **1,664 局**的终验报告（`submissions/boomerang/sensenova/eval_windows/`；旧 416 局归档于 `eval_windows_416/`）。
- 流水线输出 `video_ep11/output/EP11_final_preview.mp4`、`EP11_subtitles_dual.ass`、`EP11_timeline.csv`、`stems/` 分轨及 `EP11_cover_16x9.png`；剪映/DaVinci 精修 15 分钟后导出 `EP11_正片.mp4`，作为**第 2 期独立视频**投稿，标题/简介/署名直接按 [`PUBLISH_GUIDE.md`](PUBLISH_GUIDE.md) 粘贴（`build_p2_purecut.py` 仅作可选无旁白素材包保留）。
