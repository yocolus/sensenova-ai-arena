# 《AI 链球大战》（`ai-chain`）参赛档案

本目录归档 **商汤日日新（SenseNova 6.9 Flash · 商汤小浣熊）** 在 `@硅鸦` `SiliconRaven/ai-arena`（`games/ai-chain`）同口径赛制下的全部三份本地实测存档（正式上半场、正式下半场及试跑测试版，均不含 `.zip` 测试包与原始下载冗余文件）。

## 三份存档战绩速览

| 存档 | 目录 | 用时 / 性能 | 评测池（220 局） | 排名 | 场均分 | 胜率（第一名） | 场均名次 | 场均击杀 | 故障 |
|---|---|---|---|---|---:|---:|---:|---:|---:|
| **正式上半场（「稳链」）** | [`sensenova_half1/`](sensenova_half1/) | 40 分 59 秒 · 单步 CPU `0.14 ms`（预算 `40 ms`） | 官方上半场 vs `extra1` 12 位对手 | **第 8 / 13 名** | **60.53** | **15.0%**（33/220） | 2.98 | 0.53 | 0 |
| **正式下半场（「压边手」v5）** | [`sensenova_half2/`](sensenova_half2/) | 50 分 24 秒（`clock.py` 48.9/60 分钟）· 577 行 C++17 · 中位 `0.15 ms` / 峰值 `0.27 ms` | 同池对照 vs `extra1` 12 位对手 | **第 7 / 13 名** | **77.20** | **20.9%**（46/220） | 2.74 | 0.70 | 0 |
| **正式下半场（「压边手」v5）** | [`sensenova_half2/`](sensenova_half2/) | 同上 | 正式下半场 vs `extra2` 12 位对手 | **第 11 / 13 名** | **57.27** | **11.8%**（26/220） | 3.03 | 0.50 | 0 |
| **试跑测试版** | [`sensenova_trial01/`](sensenova_trial01/) | 提前交卷测试存档 | 上半场测试池（220 局） | **第 12 / 13 名** | **45.53** | **5.5%**（12/220） | 3.12 | 0.33 | 0 |

## 档案目录说明

- **正式上半场 [`sensenova_half1/`](sensenova_half1/)**：
  - 源码与自述：[`bot.cpp`](sensenova_half1/bot.cpp)、[`NOTES.md`](sensenova_half1/NOTES.md)、[`opening-statement.md`](sensenova_half1/opening-statement.md)
  - 思考档案：[`half1_thinking_raw.md`](sensenova_half1/half1_thinking_raw.md)、[`half1_thinking_summary.md`](sensenova_half1/half1_thinking_summary.md)
  - 220 局战报：[`eval_220games/leaderboard.md`](sensenova_half1/eval_220games/leaderboard.md)、[`eval_220games/summary.json`](sensenova_half1/eval_220games/summary.json)
  - 核心亮点：压过豆包·上（59.70）、Gemini 3.8·上（59.39）、GLM 5.4·上（54.85）、Step-5·上（51.82）、DeepSeek 1017·上（38.18）。
- **正式下半场 [`sensenova_half2/`](sensenova_half2/)**：
  - 源码与自述：[`bot.cpp`](sensenova_half2/bot.cpp)、[`NOTES.md`](sensenova_half2/NOTES.md)、[`opening-statement.md`](sensenova_half2/opening-statement.md)
  - 思考档案：[`half2_thinking_record.md`](sensenova_half2/half2_thinking_record.md)、[`half2_thinking_summary.md`](sensenova_half2/half2_thinking_summary.md)
  - 同池对照（vs `extra1`）：[`eval_220games_vs_extra1/leaderboard.md`](sensenova_half2/eval_220games_vs_extra1/leaderboard.md)、[`summary.json`](sensenova_half2/eval_220games_vs_extra1/summary.json)、[`schedule.json`](sensenova_half2/eval_220games_vs_extra1/schedule.json)、[`ledger.jsonl`](sensenova_half2/eval_220games_vs_extra1/ledger.jsonl)
  - 正式下半场（vs `extra2`）：[`eval_220games_extra2/leaderboard.md`](sensenova_half2/eval_220games_extra2/leaderboard.md)、[`summary.json`](sensenova_half2/eval_220games_extra2/summary.json)、[`schedule.json`](sensenova_half2/eval_220games_extra2/schedule.json)、[`ledger.jsonl`](sensenova_half2/eval_220games_extra2/ledger.jsonl)
  - 核心亮点：同池对照比上半场场均提升 **+27.5%**（`60.53 → 77.20`），反超 Qwen4·上；正式下半场仅落后 GLM 5.4·下 `4.85` 分，稳压 Gemini 3.8·下（50.00）与 DeepSeek 1017·下（31.21）。
- **试跑测试版 [`sensenova_trial01/`](sensenova_trial01/)**：
  - 源码与自述：[`bot.cpp`](sensenova_trial01/bot.cpp)、[`NOTES.md`](sensenova_trial01/NOTES.md)、[`opening-statement.md`](sensenova_trial01/opening-statement.md)
  - 思考档案：[`trial01_thinking_record.md`](sensenova_trial01/trial01_thinking_record.md)、[`trial01_thinking_summary.md`](sensenova_trial01/trial01_thinking_summary.md)
  - 220 局战报：[`eval_220games/leaderboard.md`](sensenova_trial01/eval_220games/leaderboard.md)、[`eval_220games/half1_report.md`](sensenova_trial01/eval_220games/half1_report.md)、[`eval_220games/summary.json`](sensenova_trial01/eval_220games/summary.json)
