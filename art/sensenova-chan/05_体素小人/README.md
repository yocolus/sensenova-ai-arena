# Nova 娘（SenseNova）体素小人素材包

按照 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena) 官方体素角色规范拼装的专属体素形象，现提供 **两套比例版本**，均已对齐 2D 基准立绘细节（**左额前 / 画面右侧 `+X` 绯红 `∞` 发卡**、右侧扫出的棕米环纹浣熊大尾、红袖白大褂、深紫背带短裤与鸳鸯袜）：

![Nova 娘双高度体素小人多视角对比](sensenova_v1_vs_v2_多视角对比.png)

| 文件 | 适用场景 | 核心特征 |
|---|---|---|
| `sensenova_v1_hz6.py` / `sensenova_voxel.json` / `sensenova_v1.glb` | **第 10 集《纸上谈兵》主帅** | 标准 `hz=6` 比例（头部收短至 `h=6` 清爽比例），适配 `battle/renderer/src/make_video.py --lord` |
| `sensenova.py` / `sensenova.json` / `sensenova.glb` | **第 11 集回旋镖 / 第 13 集足球 / 第 15 集武林大会** | `voxfight` 高挑双腿 `hz=9`（`long_legs`）+ 动态 4 表情 + 弧形呆毛 + `h=6` 头部比例 |
| `sensenova_v1_vs_v2_多视角对比.png` | 双版本四视角对比预览 | 正面 / 斜 45° / 侧面 / 背面多视角实渲染对比 |

## 接入官方 Blender 渲染器（以高挑版 `sensenova.py` 为例）

1. 将本目录的 `sensenova.py` 拷贝到 `meow-ai-arena/{boomerang,fight,soccer-train}/renderer/src/voxchars/sensenova.py`。
2. 在 `voxchars/__init__.py` 的 `EXTRA` 中加入 `"sensenova"`（如 `EXTRA = ["gemini_s", "sensenova"]`）。
3. 第 10 集《纸上谈兵》主帅可直接通过 `--lord art/sensenova-chan/05_体素小人/sensenova_voxel.json` 传入官方 `battle/renderer/src/make_video.py`。
