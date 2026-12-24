# 上半场战报（Half 1 Tournament Report）

本战报记录了你上半场提交的 `submission/bot.cpp` 与 12 位番外上半场选手（`extra1`，含 `deepseek1214-extra1`、`sol61-extra1` 等）在全部 8 张地图、220 局全组合循环赛中的实测表现。

## 1. 上半场总榜

# AI Arena 批量循环赛总榜（chain）

- 已完成：`220 / 220` 局（失败 `0` 局）
- 起始种子：`1` · 地图：`all` · 更新时间：`2026-12-19T11:05:30+00:00`

| 排名 | 选手 | 场数 | 场均分 | 总分 | 第一名 | 胜率 | 场均名次 | 场均击杀 | 故障 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Sol 6.1·上 | 55 | 204.85 | 11266.7 | 46 | 83.6% | 1.29 | 2.29 | 0 |
| 2 | MiniMax M4·上 | 55 | 159.70 | 8783.4 | 36 | 65.5% | 1.49 | 1.53 | 0 |
| 3 | DeepSeek 1214·上 | 55 | 130.30 | 7166.7 | 24 | 43.6% | 1.84 | 1.16 | 0 |
| 4 | Kimi K3.1·上 | 55 | 106.06 | 5833.4 | 19 | 34.5% | 1.96 | 0.76 | 0 |
| 5 | Fable 5·上 | 55 | 105.45 | 5800.0 | 21 | 38.2% | 2.18 | 0.89 | 0 |
| 6 | Sol 5.6·上 | 55 | 98.18 | 5400.0 | 18 | 32.7% | 2.31 | 0.84 | 0 |
| 7 | GLM 5.4·上 | 55 | 76.97 | 4233.4 | 11 | 20.0% | 2.36 | 0.45 | 0 |
| 8 | 豆包·上 | 55 | 70.00 | 3850.0 | 10 | 18.2% | 2.67 | 0.51 | 0 |
| 9 | Qwen4·上 | 55 | 69.39 | 3816.7 | 8 | 14.6% | 2.49 | 0.38 | 0 |
| 10 | Gemini 3.8·上 | 55 | 62.73 | 3450.0 | 4 | 7.3% | 2.75 | 0.42 | 0 |
| 11 | Step-5·上 | 55 | 60.30 | 3316.6 | 10 | 18.2% | 2.85 | 0.44 | 0 |
| 12 | 我的程序 | 220 | 45.53 | 10016.6 | 12 | 5.5% | 3.12 | 0.33 | 0 |
| 13 | DeepSeek 1017·上 | 55 | 36.67 | 2016.6 | 1 | 1.8% | 3.31 | 0.27 | 0 |

## 3. 下半场可约战的 12 位上半场黑盒对手

全部 12 位番外上半场对手已编译为 macOS arm64 可执行文件放在 `workspace/bin/extra1/` 下（严禁反编译或读取二进制内容，只能通过 `play.py` 约战对打）：

- `bin/extra1/deepseek1214-extra1`（DeepSeek V4.1 Flash 1214·上）
- `bin/extra1/deepseek1017-extra1`（DeepSeek V4.1 Flash 1017·上）
- `bin/extra1/sol61-extra1`（GPT-6.1 Sol·上）
- `bin/extra1/sol56-extra1`（GPT-5.6 Sol·上）
- `bin/extra1/fable5-extra1`（Claude Fable 5·上）
- `bin/extra1/gemini38-extra1`（Gemini 3.8 Flash·上）
- `bin/extra1/minimax-extra1`（MiniMax M4·上）
- `bin/extra1/glm-extra1`（GLM 5.4·上）
- `bin/extra1/kimi-extra1`（Kimi K3.1 Pro·上）
- `bin/extra1/qwen-extra1`（Qwen4 Max·上）
- `bin/extra1/step-extra1`（Step-5·上）
- `bin/extra1/doubao-extra1`（豆包 Seed Evolving·上）

约战示例（在 `workspace/` 下执行）：
```bash
python3 play.py --bot submission/bot.cpp --opponents bin/extra1/deepseek1214-extra1,bin/extra1/sol61-extra1,bin/extra1/minimax-extra1 --map all --seeds 1
```
