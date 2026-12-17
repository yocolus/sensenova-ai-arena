# 第 9 集《Nova 娘踢馆造桥》全流程制作手册（Computer Use 操作指南 + 人工清单）

本目录 `video_ep09/` 已经把喵喵原视频质量所需的底层配置文件与自动化脚本全部配齐。按下面两块分工执行：前半段交给 **Computer Use Agent / 终端脚本** 全自动出齐所有高规格零件，后半段你只需花 **20–30 分钟** 补 4 张真截图、2 段 2–3 秒原视频参照并在剪映里收尾导出。

## 一、全套文件清单

| 文件 | 作用 |
|---|---|
| `docs/EP09_Nova娘踢馆造桥_完整视频分镜脚本.md` | v3.0 克制冷幽默版分镜剧本（含句号、语气、立绘、音效、借用原视频精确位置） |
| `video_ep09/render_3d_clips.json` | 官方 `render3d.py` 机位、搭桥动画、受力峰值慢放参数表 |
| `video_ep09/01_export_replays_and_render3d.py` | 自动编译引擎、导出 5 份回放 JSON，并渲染 5 段 1080p 30fps 无声 3D MP4 |
| `video_ep09/02_download_mixkit_audio.py` | 按喵喵官方编号一键下载全部 5 首 Mixkit BGM + 14 个 SFX |
| `video_ep09/03_tts_lines.json` | 34 句逐句配音结构化表（含 500–550ms 冷幽默停顿气口） |
| `video_ep09/03_generate_tts_and_normalize.py` | 批量生成配音（优先 Gemini TTS `Charon`，缺 Key 时自动回退 `edge-tts`），自动去静音 + 角色 1.1× 加速 + 统一 -16 LUFS |
| `video_ep09/04_build_timeline_and_roughcut.py` | 自动拼出带精确停顿的整轨人声 `EP09_全片人声轨.wav`、精确时间轴字幕 `EP09_Nova娘_字幕.srt`、以及 `EP09_剪辑轨对照表.csv` |

## 二、Computer Use Agent 标准操作步骤（可直接复制给桌面 Agent 执行）

### 阶段 1 · 终端自动产出全部视频零件（约 10–15 分钟）

```bash
# 1. 准备依赖（仅首次运行需要）
brew install ffmpeg node
pip3 install playwright edge-tts google-genai
playwright install chromium

# 2. 克隆官方渲染器并安装 three.js（若已克隆则跳过）
git clone https://github.com/chen-006/meow-ai-arena.git ~/Downloads/meow-ai-arena
cd ~/Downloads/meow-ai-arena/bridge/renderer && npm install

# 3. 导出回放并渲染 5 段 1080p 3D 镜头
cd ~/Downloads/sensenova-ai-arena
MEOW_ARENA_DIR=~/Downloads/meow-ai-arena python3 video_ep09/01_export_replays_and_render3d.py

# 4. 下载喵喵同款 Mixkit BGM 与 SFX
python3 video_ep09/02_download_mixkit_audio.py

# 5. 生成逐句配音并统一 -16 LUFS（有 Gemini Key 会自动用喵喵同款 Charon 旁白）
export GEMINI_API_KEY="你的Key，留空则用免费edge-tts预览"
python3 video_ep09/03_generate_tts_and_normalize.py

# 6. 生成整轨人声、SRT 字幕、剪辑轨对照表
python3 video_ep09/04_build_timeline_and_roughcut.py
```

### 阶段 2 · 剪映专业版（或 DaVinci Resolve）GUI 排轨操作

Computer Use Agent 打开剪映专业版后，按以下顺序新建 1920×1080、30fps 工程并摆轨：

1. **导入素材文件夹**：一次性导入 `video_ep09/output/`、`video_ep09/renders/`、`video_ep09/assets/bgm/`、`video_ep09/assets/sfx/`、`art/sensenova-chan/`，以及人工准备的截图文件夹 `video_ep09/cards/`。
2. **铺人声与字幕（锁基准）**：
   - 将 `output/EP09_全片人声轨.wav` 拖到音频主轨（00:00:00 起点）。
   - 点击顶部“文本 → 识别字幕 → 导入本地字幕”，导入 `output/EP09_Nova娘_字幕.srt`。
   - 字幕样式统一设为：**思源黑体 / 苹方 Bold，字号 11，纯白字 + 黑色描边（粗细 12）+ 底部安全区 8%**。
3. **铺 3D 主画面与信息卡片（视频轨 1）**：
   - 对照 `output/EP09_剪辑轨对照表.csv` 的起止时间，将 `clip01`–`clip05` 拖入对应段落；时间不够处拉长尾帧定格或放慢至 0.85×。
   - 在 `21-002`（约 2 秒）和 `26-002`（约 3 秒）插入原视频参照切片，右上角加文字贴片：`原视频：喵了个猫了个咪了个猫`。
   - 在卡片句（`card_*`）铺上对应的深色毛玻璃底图 + 真实截图，入场动画选“轻微放大 / 向上滑入（0.25s）”。
4. **铺 Nova 娘立绘层（视频轨 2）**：
   - 只在角色开口句（`21-005`、`23-003`、`23-006`、`24-003`、`25-003`、`26-005`、`27-004`、`27-006`）放对应透明底 PNG，位置固定右下角（缩放 52%，居中偏右），入场加“弹性弹出（0.2s）”，说完后淡出。
5. **铺 BGM 与 SFX（音频轨 2–3）**：
   - 按 `EP09_剪辑轨对照表.csv` 的 BGM 编号切曲：`1140`（开场）→ `1029`（规则/第一幕/第三幕/第四幕）→ `1142`（第二幕）→ `62`（揭榜）→ `471`（片尾），曲间加 1.5 秒交叉淡化。
   - 整条 BGM 轨音量统一压到 **-18 dB ~ -20 dB**（人声开口时比人声低约 12 dB，不抢话）。
   - 在关键卡点句头对齐 SFX（`3005` 弹窗、`578` 鼓点、`1999` 反转叮声、`2884` 落水），SFX 音量控制在 **-8 dB**。
6. **导出成片**：1920×1080、30fps、H.264、码率 12–16 Mbps、音频 AAC 320 kbps，勾选响度标准化至 **-14 LUFS**。

## 三、你需要亲自做的 4 件事（AI 无法代劳）

1. **填一下配音 API Key（可选，但决定旁白是不是喵喵同款质感）**：
   - 想还原喵喵原版 `Charon` 旁白，只需在运行第 5 步前填入 `GEMINI_API_KEY`（Google AI Studio 免费额度就够跑完这 34 句）；不填也能先用免费 `edge-tts` 出完整预览版。
2. **准备 5 张真实截图放入 `video_ep09/cards/`**（截完直接扔进文件夹即可，不用精修）：
   - `card_astra63.png`：OpenAI 12 月 11 日发布 GPT-6.3 Astra 的新闻页截图。
   - `card_raccoon_0pts.png`：小浣熊客户端顶部“消耗 0 积分”与“用时 39 分 42 秒”截图。
   - `card_raccoon_errors.png`：小浣熊开局 `[200110]` 报错和“请先读取原文件”截图。
   - `card_zip_1606.png` / `card_zip_1618.png`：思考链里 `Time: 17:14 → zip 16:06` 与 `Time: 17:13 → zip 16:18` 两处原话截图。
   - `card_notes_bug.png`：`submissions/bridge/sensenova/notes.md` 里怀疑文档与物理引擎不一致那段原文截图。
3. **从 B 站原视频剪 2 段极短的参照切片（合计 5 秒）**：
   - 切片 A（2 秒）：喵喵第 9 集开场或原版 9 人榜单画面，存为 `cards/ref_meow_ep09_intro_2s.mp4`。
   - 切片 B（3 秒）：原视频里别家 AI 重型拆迁车撞桥的画面，存为 `cards/ref_meow_saboteur_3s.mp4`。
4. **成片前花 5 分钟通看一遍 + B 站发布**：
   - 重点听三处 **0.5 秒冷幽默气口**（报完“四点零六”、报完“四点十八”、念完 `notes.md` 原文）停顿是否舒服；
   - B 站简介里顺手贴上 Mixkit 曲目署名（如 `Funky Martian — Michael Ramir C., Mixkit`）和“本地 Apple Clang 编译内核、未改任何源码”的公平性说明，发视频。
