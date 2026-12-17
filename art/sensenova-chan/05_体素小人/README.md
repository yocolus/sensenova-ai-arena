# Nova 娘（SenseNova）体素小人素材包

按照 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena) 第 11 集官方渲染器 `boomerang/renderer/src/voxkit.py` 规范从零拼装的专属体素角色（607 个体素，标准 `hz=6` 比例，兼容全部动作、表情、回旋镖持握与 4v4 队伍围脖）。

![Nova 娘体素小人与官方角色对比](sensenova_voxel_preview.png)

## 接入官方 Blender 渲染器（3 步）

1. 将本目录的 `sensenova.py` 拷贝到 `meow-ai-arena/boomerang/renderer/src/voxchars/sensenova.py`。
2. 在 `voxchars/__init__.py` 的 `EXTRA` 中加入 `"sensenova"`（如 `EXTRA = ["gemini_s", "sensenova"]`）。
3. （可选）如需顶栏头像，将 `../06_视频透明立绘与12表情/expressions/SenseNova/头像_方.png` 拷贝至 `boomerang/renderer/assets/avatars/SenseNova.png`（全身透明立绘为 `../06_视频透明立绘与12表情/portraits/SenseNova.png`），并在 `cast.py` 的 `ART12` 与 `ART_TWEAK12` 中新增 `"sensenova"` 条目（或直接运行 `video_ep11/01_export_replays_and_render3d.py` 自动注入）。

完成后即可直接用 `--roster sensenova,kimi` 等参数在 Blender 中渲染 Nova 娘专属 3D 对局成片。
