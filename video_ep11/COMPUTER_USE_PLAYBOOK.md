# Ep11《回旋镖大作战》视频制作流水线与操作手册

本目录对应脚本 [`../docs/EP11_Nova娘踢馆回旋镖_完整视频分镜脚本.md`](../docs/EP11_Nova娘踢馆回旋镖_完整视频分镜脚本.md)，沿用 Ep9 的音频响度与剪辑轨规格。

## 一键生成本地素材

```bash
cd ~/Downloads/sensenova-ai-arena/video_ep11

# 1. 导出 6 场代表性对局的 DART-REPLAY 2 回放文件
#    若已安装 Blender 5.2+，加上 --render 可直接出 1080p 体素 3D MP4
python3 01_export_replays_and_render3d.py

# 2. 下载或直接复用 video_ep09 已下载的 Mixkit BGM 与音效
python3 02_download_mixkit_audio.py

# 3. 批量生成 26 句配音（配 GEMINI_API_KEY 用 Charon，否则自动回退 edge-tts）
export GEMINI_API_KEY="你的Key"   # 可选
python3 03_generate_tts_and_normalize.py

# 4. 生成整轨人声 WAV、SRT 字幕与剪映剪辑轨对照表 CSV
python3 04_build_timeline_and_roughcut.py
```

## 画面获取的两种方式

1. **轻量方案（macOS 零 Blender）**：打开 `../boomerang/workspace/viewer.html`，将 `replays/*.txt` 拖进浏览器即可 60fps 播放全部 6 场对局，按需要录屏裁剪。
2. **官方同款体素 3D 方案（Blender 5.2.4 LTS）**：在装有 Blender 的机器上（推荐 Windows + 独显，3 进程 6 采样约 3 分钟/局）执行：
   ```bash
   python3 01_export_replays_and_render3d.py --render --procs 3
   ```
   脚本会自动设置 `DART_LABELS="sol=SenseNova,..."` 替换顶部信息栏角色名。

## 剪映 / PR 拼装轨道顺序

- **A1 人声轨**：导入 `output/EP11_全片人声轨.wav`（已含冷幽默停顿气口与 `-16 LUFS` 标准化）。
- **T1 字幕轨**：导入 `output/EP11_Nova娘_字幕.srt`。
- **A2 BGM 轨**：按 `output/EP11_剪辑轨对照表.csv` 切入 `assets/bgm/`（开场 `1140` → 规则/第一幕 `1029` → 第二幕 `1142` → 第三幕 `1029` → 终幕 `62` → 片尾 `471`），人声出现时压到 `-22 dB`。
- **A3 音效轨**：按 CSV 里的 SFX 编号在对应句首落点。
- **V1 主画面 + V2 立绘/卡片**：按 CSV 摆放 6 段对局画面、小浣熊 61 分钟日志截图（`clock.json` 与 `58.8 → 59.3 → 59.8` 刷表片段）、Windows 官方成绩表与 `art/sensenova-chan/02_表情/` 立绘。
