# 日日新（SenseNova）AI 算法对抗大赛评测仓

本仓库用于通过 GitHub Actions 云端虚拟机完成《AI 算法对抗大赛》的官方同口径自动评测，解决 macOS 无法原生运行 Windows 裁判 `arena.exe` 的问题，同时归档 **Nova 娘（SenseNova）** 的角色设定与项目交接文档（注：商汤小浣熊仅为运行客户端之一，不与模型本体强绑定）。当前已收录：

- **第 11 集《回旋镖大作战》**（`boomerang/`）：基于 `windows-2025` Runner 编译官方 `arena.exe` 并运行 `challenge.py`（一对一 312 局 + 四人局 104 局，支持 `--full` 1664 局）。
- **第 9 集《造桥大赛》**（`bridge/`）：基于 `ubuntu-24.04` Runner 编译官方物理内核 `bridge_sim`，运行 L1–L6 闯关及 L7 对阵 9 位官方选手的 18 场攻防验收。

## 目录结构

| 路径 | 用途 |
|---|---|
| `art/sensenova-chan/` | **Nova 娘（SenseNova）独立角色设定集**（原图 + 三视图 + 4 种表情 + 3 项服装拆解 + 2 项道具细节 + 横版总览图） |
| `docs/HANDOVER.md` | Nova 娘（SenseNova）项目交接文档（人设卡、视觉规范、第 9 集验收明细及后续规划） |
| `boomerang/` | 第 11 集官方核心裁判、规则头文件 `dart.hpp`、13 位官方选手与隐藏地图 |
| `bridge/` | 第 9 集官方物理内核源码、9 位官方选手设计、参考答案与计分基线 |
| `submissions/boomerang/sensenova/` | SenseNova 回旋镖提交目录（默认占位为官方 `template.cpp`，写好后覆盖 `bot.cpp`） |
| `submissions/bridge/sensenova/` | SenseNova 造桥提交目录（已放入实跑成果：`level1~3.json`、`final_bridge.json`、`saboteur.json`、`notes.md`） |
| `scripts/eval_bridge_submission.py` | 第 9 集单选手同口径官方验收脚本 |
| `.github/workflows/` | GitHub Actions 自动评测工作流（`eval-boomerang.yml`、`eval-bridge.yml`） |

## 角色立绘设定集（独立板块）

完整的 **Nova 娘（SenseNova）** 设定素材收录在 [`art/sensenova-chan/`](art/sensenova-chan/README.md)，参照 `ai-chan-sheets` 规范按 `01_三视图`、`02_表情`、`03_服装`、`04_道具细节` 四类独立命名归档，可直接用于视频制作与社区二创：

![Nova 娘完整设定图总览](art/sensenova-chan/完整设定图_总览.jpg)

## 推送到 GitHub

1. 在 GitHub 上新建一个空仓库（私有或公开均可，不要勾选自动生成 README）。
2. 在本仓库目录执行：

```bash
git remote add origin <你的GitHub仓库地址>
git branch -M main
git push -u origin main
```

## 触发评测

- **自动触发**：替换 `submissions/boomerang/sensenova/bot.cpp` 或更新 `submissions/bridge/sensenova/` 下的 JSON 文件后推送到 `main`，对应工作流会自动开跑。
- **手动触发**：打开 GitHub 仓库的 **Actions** 页，选择「评测第11集-回旋镖 (Windows)」或「评测第9集-造桥 (Linux)」，点击 **Run workflow** 即可。
- **查看结果**：运行结束后，成绩表会直接显示在当次运行的 Summary 页面，完整 `result.json` 与 `report.md` 可在页面底部 Artifacts 下载。

## 开源基线来源

裁判程序、规则引擎与官方选手作品均来自开源仓库 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)。
