# 商汤日日新 SenseNova 6.9 Flash · 第 10 集《纸上谈兵》提交归档

> 称呼约定（见 `docs/PROJECT_SPEC.md`）：模型称 **商汤日日新 SenseNova 6.9 Flash**（口播/榜单简称 `SenseNova`），客户端称 **商汤小浣熊**。  
> 本目录归档自交接包 `ep10_纸上谈兵_交卷汇总/`，两套提交均为 **100% 合规隔离（零联网、零改模拟器、纯标准 C++17 头文件）** 的实跑交卷，留作仓库备用与后续制作 EP10 视频的真源素材。

## 归档内容

| 路径 | 轮次与定位 | 备注 |
|---|---|---|
| `sensenova/` | **正式参赛版（第三轮 · 53 分 47 秒）** | 零环境 bug；`commander.cpp` 262 行（无 POSIX 头）；用于官方 Windows `war.exe` 正式评测与视频正片。 |
| `sensenova_round2_easter_egg/` | **花絮彩蛋版（第二轮 · 43 分 20 秒）** | 受旧包 `clock.json` 1980 时间戳误报影响；保留用于视频中 L4 一线天“4 盾卫顶箭推 4 颗雪球、造价 330、63.3 秒通关（96.0 分）”彩蛋镜头。 |
| `PROMPT_MACOS.md` | 开赛提示词备份 | 对应 `battle_小浣熊开赛提示词.md`（macOS arm64 原生版）。 |

> *备注：第一轮因旧选手包内 `war` 为 Linux x86-64 ELF 触发环境问题（且当时指挥程序为空壳），已作废不归档。*

## 本地同源引擎预评结果（待 Windows CI `war.exe` 终验）

使用 macOS arm64 同源引擎（`CROSS_PLATFORM_DETERMINISTIC` Jolt Physics；**官方 Windows 基准核对两场哈希完全一致**：`L1_sol` `9d8f439eed42a087`、`D0_deepseek_doubao` `1dc619340a4045d9`）运行 `scripts/eval_battle_submission.py`：

- **正式版 `sensenova/`（5 关 + 36 场 1v1 + 504 场四人混战 = 545 场）** — [完整报告](sensenova/eval_macos_local/report.md)
  - `7/7` 布阵合法，`commander.cpp`（262 行）编译通过，545 场 **0 超时 / 0 崩溃**（macOS POSIX 宿主未记录 CPU 周期耗时字段，待 Windows `war.exe` 补齐真实毫秒数）。
  - **总分 `30.8`（参照第 9 / 10 名）**：紧贴文心（`31.6`）与 Kimi（`32.2`）。
  - **闯关分 `19.9`（2/5 关，参照第 9/10）**：L1 过关 `450`（70.8 分，47.8s）、L2 过关 `435`（28.6 分，91.1s）；L3 剩坡顶 14 敌、L4 剩 9 敌主帅阵亡、L5 镇山兽砍至 1330/4000 血。
  - **对抗分 `47.2`（参照第 5/10）**：**1v1 `63.9`（23 胜 0 平 13 负，参照第 4/10！）**，4:0 横扫 Qwen4、DeepSeek、Kimi、Doubao、ERNIE 五家国产模型，2:2 战平 Gemini 4 Hydrogen、1:3 胜 Gemini 4 Carbon 一场；混战 `22.2`（场均 `1.33` / 第 1 名 19/504，参照第 7/10）。
- **彩蛋版 `sensenova_round2_easter_egg/`（仅闯关 5 场核验）** — [闯关报告](sensenova_round2_easter_egg/eval_macos_local/report.md)
  - `7/7` 布阵合法，`commander.cpp`（422 行）编译通过，0 超时 / 0 崩溃；闯关分 **`37.2`（3/5 关）**，其中 **L4 一线天过关 `330`（63.3s，`96.0` 分，比主办方参考线 370 省 40）**。

## Windows 官方 `war.exe` 终验与彩蛋回放导出

1. **云端 GitHub Actions 终验**：
   - 在 Actions 手动触发「**评测第10集-纸上谈兵 (Windows)**」（`.github/workflows/eval-battle.yml`），默认评测 `submissions/battle/sensenova`（545 场完整赛程 + 跨平台确定性基准校验）；也可切换 `submission_dir` 为 `submissions/battle/sensenova_round2_easter_egg` 并勾选 `levels_only` 核验彩蛋版闯关。
   - 评测结果写入 Summary，完整 `report.md` 与 `result.json` 可在 Artifacts 下载。
2. **导出彩蛋版 L4 通关回放（`.wrp`）**（在已编译 `war.exe` / `war` 的 `battle/workspace/` 下运行）：
   ```bash
   python3 play.py level 4 ../../submissions/battle/sensenova_round2_easter_egg/level4.json \
     --cmd ../../submissions/battle/sensenova_round2_easter_egg/commander.cpp
   ```
   生成的 `.wrp` 回放位于 `replays/`，可直接交给原仓 `battle/renderer/` 渲染 L4 通关彩蛋镜头。
