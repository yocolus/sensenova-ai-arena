# 商汤日日新 SenseNova 6.9 Flash · 第 10 集《纸上谈兵》提交归档

> 称呼约定（见 `docs/PROJECT_SPEC.md`）：模型称 **商汤日日新 SenseNova 6.9 Flash**（口播/榜单简称 `SenseNova`），客户端称 **商汤小浣熊**。  
> 本目录归档自交接包 `ep10_纸上谈兵_交卷汇总/`，两套提交均为 **100% 合规隔离（零联网、零改模拟器、纯标准 C++17 头文件）** 的实跑交卷，预计作为系列第 4 期视频的正片与彩蛋真源素材。

## 归档内容

| 路径 | 轮次与定位 | 备注 |
|---|---|---|
| `sensenova/` | **正式参赛版（53 分 47 秒）** | 零环境 bug；`commander.cpp` 262 行（无 POSIX 头）；用于官方 Windows `war.exe` 正式评测与视频正片。 |
| `sensenova_round1_easter_egg/` | **最早空壳试跑彩蛋版（pure formation）** | 归档自 `battle_round1_backup/workspace/submission/`；`commander.cpp` 仅 12 行空壳（不下任何指令），纯靠布阵 + 默认行为过 L1（`400`）、L2（`290`）与 L3（`365`），保留用于视频中 L3 拔炮台“空壳中路硬推、造价 365、81.7 秒通关（87.8 分）”彩蛋镜头。 |
| `sensenova_round2_easter_egg/` | **旧包试跑彩蛋版（43 分 20 秒）** | 此前因旧包 `clock.json` 时间戳 bug 提前中断的试跑存档；保留用于视频中 L4 一线天“4 盾卫顶箭推 4 颗雪球、造价 330、63.3 秒通关（96.0 分）”彩蛋镜头。 |
| `PROMPT_MACOS.md` | 开赛提示词备份 | 对应 `battle_小浣熊开赛提示词.md`（macOS arm64 原生版）。 |

## Windows 官方 `war.exe` 终验结果（GitHub Actions `windows-2025` · `w64devkit v2.11.0` GCC 16.2.0）

- **跨平台确定性核对**：两场官方 Windows 基准对局逐项完全一致——`L1_sol`（`9d8f439eed42a087` / `53.68s`）、`D0_deepseek_doubao`（`1dc619340a4045d9` / `73.35s`）。
- **正式版 `sensenova/`（5 关 + 36 场 1v1 + 504 场四人混战 = 545 场）** — [Windows 终验报告](sensenova/eval_windows/report.md)（Run [#50475359129](https://github.com/yocolus/sensenova-ai-arena/actions/runs/50475359129)）｜[本地 macOS 预评参考](sensenova/eval_macos_local/report.md)
  - `7/7` 布阵合法，`commander.cpp`（262 行，`-O2 -std=c++17 -static`）编译通过，545 场 **0 超时 / 0 崩溃 / 0 引擎错误**（首步最高 `9.48 ms`、单步最高 `0.28 ms`、均耗 `0.0736 ms`）。
  - **总分 `31.1`（插入官方 9 人榜参照第 9 / 10 名）**：紧贴文心（`31.6`）仅差 `0.5` 分。
  - **闯关分 `19.9`（2/5 关，过关造价和 `885`，参照第 9/10）**：L1 过关 `450`（`70.8` 分，47.8s）、L2 过关 `435`（`28.6` 分，91.1s）；L3 剩坡顶 14 敌、L4 剩 9 敌主帅阵亡、L5 镇山兽剩 1330/4000 血。
  - **对抗分 `48.0`（参照第 5/10，领先全部五家国产）**：**1v1 `65.3`（23 胜 1 平 12 负，总分压过 Hydrogen `64.1` 与 Carbon `59.4` 拿下季军！）**，直面 4:0 横扫 Qwen4、DeepSeek、Kimi、Doubao、ERNIE 五家国产，2:2 战平 Gemini 4 Hydrogen，1-1-2 咬住 Gemini 4 Carbon；混战 `22.2`（场均 `1.33` / 平均名次 `3.09` / 第 1 名 `19/504`，参照第 7/10）。
  - *注：相比 macOS arm64 本地预评（`30.8` / 1v1 `63.9`），Windows `war.exe` 下对 Gemini 4 Carbon 多出 1 场平局（`1-0-3` → `1-1-2`），1v1 排名由第 4 升至第 3。*
- **彩蛋版 `sensenova_round1_easter_egg/`（Windows 全量 545 场 + 仅闯关 5 场双核验）** — [Windows 完整 545 场报告](sensenova_round1_easter_egg/eval_windows_full/report.md)（Run [#50721882424](https://github.com/yocolus/sensenova-ai-arena/actions/runs/50721882424)）｜[仅闯关报告](sensenova_round1_easter_egg/eval_windows/report.md)（Run [#50716662651](https://github.com/yocolus/sensenova-ai-arena/actions/runs/50716662651)）
  - `7/7` 布阵合法，`commander.cpp`（12 行空壳）编译通过，545 场 0 超时 / 0 崩溃（首步最高 `5.59 ms`、单步最高 `0.19 ms`、均耗 `0.0337 ms`）；**总分 `32.8`（参照第 7/10）**｜闯关分 **`41.2`（3/5 关，过关造价和 `1055`，参照第 7/10）**，其中 L1 过关 `400`（`75.0` 分，`43.2s`）、L2 过关 `290`（`43.2` 分，`71.6s`）、**L3 拔炮台过关 `365`（`87.8` 分，`81.7s`，比主办方参考线 `410` 省 `45`，比 Sol `385` / Hydrogen `430` / 文心 `425` 都便宜）**，L4 `300` 超时未过、L5 `500` 全灭未过；对抗分 **`20.3`**（1v1 `19.4` / `7-0-29` / `#9`；混战 `21.7` / 场均 `1.30` / 第 1 名 `19/504` / `#7`）。
  - *注：三关过关用时（`43.2s` / `71.6s` / `81.7s`）与此前 macOS arm64 本地自编 `war.macos` 结果一致。*
- **彩蛋版 `sensenova_round2_easter_egg/`（Windows 全量 545 场 + 仅闯关 5 场双核验）** — [Windows 完整 545 场报告](sensenova_round2_easter_egg/eval_windows_full/report.md)（Run [#50721886677](https://github.com/yocolus/sensenova-ai-arena/actions/runs/50721886677)）｜[仅闯关报告](sensenova_round2_easter_egg/eval_windows/report.md)（Run [#50476387588](https://github.com/yocolus/sensenova-ai-arena/actions/runs/50476387588)）｜[本地 macOS 预评参考](sensenova_round2_easter_egg/eval_macos_local/report.md)
  - `7/7` 布阵合法，`commander.cpp`（422 行）编译通过，545 场 0 超时 / 0 崩溃（首步最高 `7.63 ms`、单步最高 `0.31 ms`、均耗 `0.0684 ms`）；**总分 `30.9`（参照第 9/10）**｜闯关分 **`37.2`（3/5 关）**，其中 **L4 一线天过关 `330`（63.3s，`96.0` 分，比主办方参考线 `370` 省 `40`）**；对抗分 **`21.5`**（1v1 `25.0` / `9-0-27` / `#8`；混战 `16.2` / 场均 `0.97` / 第 1 名 `3/504` / `#7`）。

## 复现与彩蛋回放导出

1. **云端 GitHub Actions 重跑**：
   - 在 Actions 手动触发「**评测第10集-纸上谈兵 (Windows)**」（`.github/workflows/eval-battle.yml`，已缓存 `w64devkit v2.11.0` / `JoltPhysics` / `war.exe`），默认评测 `submissions/battle/sensenova`；也可切换 `submission_dir` 为 `submissions/battle/sensenova_round1_easter_egg` 或 `submissions/battle/sensenova_round2_easter_egg` 并勾选 `levels_only` 核验彩蛋版闯关（缓存命中时约 30 秒完成）。
   - 评测结果写入 Summary，完整 `report.md` 与 `result.json` 可在 Artifacts 下载。
2. **导出彩蛋版 L3 / L4 通关回放（`.wrp`）**（在已编译 `war.exe` / `war` 的 `battle/workspace/` 下运行）：
   ```bash
   # 第 0 轮空壳彩蛋 L3 拔炮台（365 过关）
   python3 play.py level 3 ../../submissions/battle/sensenova_round1_easter_egg/level3.json \
     --cmd ../../submissions/battle/sensenova_round1_easter_egg/commander.cpp

   # 第 1 轮旧包彩蛋 L4 一线天（330 过关）
   python3 play.py level 4 ../../submissions/battle/sensenova_round2_easter_egg/level4.json \
     --cmd ../../submissions/battle/sensenova_round2_easter_egg/commander.cpp
   ```
   生成的 `.wrp` 回放位于 `replays/`，可直接交给原仓 `battle/renderer/` 渲染 L3 / L4 通关彩蛋镜头。
