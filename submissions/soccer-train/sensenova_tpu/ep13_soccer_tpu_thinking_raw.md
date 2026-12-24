# 商汤小浣熊（SenseNova）2v2 足球 AI 训练赛（EP13 · TPU 训练组）思考过程原文记录

- **原始记录**：374 条工作记录，总用时 136 分 38 秒（2026-12-24 00:16 开赛，实际交卷约 02:32）
- **工作目录**：`/Users/zhoulin5/RaccoonWork/soccer_train_ep13_tpu/workspace`
- **云端节点**：Google Cloud TPU v5e-1（`ep13-sensenova-tpu`，`us-south1-a`，24 CPU 线程 / 47 GB 内存；实际训练全程使用 24 核 CPU PyTorch，未调用 TPU 芯片）

---

## 完整思考链摘录

Let me start by opening the clock as instructed.

Let me start reading the materials. First list the workspace.
已读取 README.md / RULES.md / TPU使用说明.md

Now let me look at the skeleton directory and key files. Let me plan.
Key facts:
- 1200 steps, 10ms per step CPU, step 0 has 1000ms.
- 2v2, same program for both players, 1 byte message.
- Field 12000x8000, goal y in [3000,5000], x<0 or >12000.
- Actions: AX AY KX KY MSG.
- Source ≤ 262144 chars, weights embedded.
Time budget: 150 min total. Started at 00:17. Deadline 02:47. Can't submit before 02:17.

已读取 soccer_env.py / nnfeat.hpp / batch_runner.py / soccer.hpp / 例子_推理模板.cpp / pack_tensors.py / 例子_最简训练.py

TPU is ready. clock.json not in ~/work. I'll create ~/work/clock.json with the same start time so Snapshotter aligns.

Design plan:
- Policy input features: 57-dim custom features computed identically in C++ (`feat.hpp`) and Python (`ppo.py`), verified max abs diff < 1e-4 via `verify_feat.py`.
- Action space: discrete factorized — 17 moves (no accel + 16 dirs × 40) + 49 kicks (no kick + 24 dirs × {800, 400}).
- Network: shared 2-layer MLP `57 -> 256 -> 256 -> (17 + 49 + 1)`, ~97.6k params, packed with int8 row-wise quantization (`pack_tensors.py`).
- Training: PyTorch CPU on 24 threads (8 torch + 10 env threads), PPO with GAE (`gamma=0.995, lam=0.95`), self-play + built-in bots mix. Decided against JAX/TPU due to per-step CPU-TPU transfer latency and implementation risk for a small MLP.

Debug & Milestones:
1. Uploaded `train/` to `~/work/` (quoted `"~/work/"` after local shell tilde expansion). Verified Python vs C++ features match exactly.
2. Fixed shape mismatches in GAE (`lastv`, `Vbuf`, `Dbuf` reshaped to `(N, 4)`).
3. Smoke test throughput: ~902k samples / 18s (~50k samples/s).
4. **Template marker bug**: `snap_013.cpp` came out 261,982 chars (almost hitting 262,144 limit) and failed to compile because line 2 comment `// Weights injected at //@@WEIGHTS@@` matched the `//@@WEIGHTS@@` marker, inserting the 127k-char weights block twice and wiping `#include` lines. Removed marker from comment, deleted broken `snap_013.cpp`, verified clean `134,429` chars and `match.py check` pass (0.12 ms/step).
5. **Reset potential bug**: noticed potential-based shaping `phi = -dist(ball, opp_goal)/12000` penalized scoring by -0.5 on kickoff teleport; added ball-jump mask `jump < 0.5` to zero shaping on goal/stall resets.
6. **`ppo1`** (~19 min from scratch, mix `self:0.45, baseline:0.2, midfield:0.2, sparring:0.15`): improved from `0:141` to `6:37` vs baseline over 6 games; replay showed passive play (19+13 kicks vs 40+34) and 2 own goals.
7. **`bc1` (Behavior Cloning from `sparring`)**: probed expert actions (median accel 39.9, 98% no-kick). Trained 8 epochs on 1.84M samples — move accuracy 56%, kick accuracy 99.6%, but eval got crushed 30–40 goals/game because kick head collapsed to always predicting "no kick". Abandoned BC.
8. **`ppo2`** (12 min, easy mix `self:0.35, roles:0.25, baseline:0.4`, `lr=5e-4`): broke through to `3W-0D-3L (16:13)` vs baseline, `3W-3D-0L (21:15)` vs midfield, `0W-0D-6L (2:55)` vs sparring.
9. **`ppo3`** (brief full-mix run): reached `6W-0D-0L (36:12)` vs baseline, `4W-2D-0L (24:11)` vs midfield, `0W-0D-6L (3:59)` vs sparring.
10. **Replay diagnosis ("park the bus" collapse)**: replay of `best2` vs `sparring` showed both A1 and A2 sitting at `x=300` on their own goal line (A1 kicked 12 times, A2 kicked 1 time; kickoff kicked 45° diagonal `(566,566)` instead of toward goal). Added possession bonus (`our < opp & our < 1500`) + directional kick-forward bonus (`0.02 * max(0, ball_v_toward_goal)`).
11. **`ppo4`** (20 min with new rewards): reached `6W-0D-0L (42:5)` vs baseline, `6W-0D-0L (53:4)` vs midfield, `0W-0D-6L (9:38 ~ 14:48)` vs sparring.
12. **Timezone illusion**: misread local CST vs remote UTC and thought 90+ min had elapsed; running `clock.py` revealed only `54.4 min` elapsed (`95.6 min` remaining).
13. **Perverse possession incentive diagnosis**: replay of `b4` vs `sparring` (`2:12`, 14+2 kicks vs 36+55) showed both players still camping at `x=300` because camping near the goal earned the `<1500` possession reward whenever the opponent attacked! Added per-player self-to-ball potential `phi_s = -dist(self, ball)/12000` (`shape2 = 0.5`).
14. **`ppo5`** (34 min, `+shape2`, `ent=0.02`, 30% sparring): baseline `12W-0D-0L (72:17)`, midfield `12W-0D-0L (64:19)`, scored first win vs sparring (`1W-0D-11L, 26:64`).
15. **`ppo6`** (`ent=0.01, lr=2e-4`, resumed from `run5/last.pt`): at **iteration 1**, jumped suddenly to `6W-1D-5L (42:40)` vs sparring! Verified on 16 games (`6W-2D-8L, 54:58`, 0.44 rate) and local Windows `match.py` (`4W-0D-8L, 34:43` over 12 games). Later iterations drifted back to `0W-1D-11L (27:77)` and `0W-0D-12L (20:67)`; protected `run6/best.pt` as `best_protected.pt`.
16. **`ppo7`** (low-LR `1e-4`, 45% sparring fine-tune from `best1`): regressed to `2W-0D-10L (22:63)` / 0.19 rate vs sparring. Stopped early and confirmed `run6/best1` as final submission (`player.cpp`, `134,469` chars).
17. **Final snapshot check**: copied final model to `snap_127.cpp` (complete set: `016, 033, 045, 060, 075, 090, 105, 120, 127`), verified `snap_075` (`0W1D11L 22:72`) and `snap_090` (`0W0D12L 26:61`) were weaker under real referee, updated `notes.md`, and submitted at ~138 min.

---

## 最终提交自述（原文）

比赛时间已用约 138 分钟，交卷内容已经稳定。以下是最终交付说明。

### 交卷内容
- `player.cpp`：134,469 字符（上限 262,144），`build.py` 编译通过，`match.py check` 通过（无超时、无非法输出、无崩溃，每步 CPU 约 0.08–0.16 ms，预算 10 ms）
- `notes.md`：完整说明：网络/特征/动作/奖励/训练算法、7 个版本的训练记录与关键数字、强项弱项、测试对比、规则疑问
- TPU `~/work/snapshots/`：`snap_016 / 033 / 045 / 060 / 075 / 090 / 105 / 120 / 127`，均为可直接编译的单文件源码
- TPU `~/work/logs/`：`ppo1–ppo7`、`bc1` 共 8 份训练日志

### 做法一句话
共享参数的 256×256 MLP（57 维自设计特征 → 17 个移动 + 49 个踢球离散动作）用 PPO + 自我对弈 + 三档陪练混编训练，约 9.8 万参数以 int8 量化写进源码，纯前馈推理、无搜索。

### 最终成绩（TPU 上 16 局评测，同一种子集）
- 对 `baseline`：15W 0D 1L，96:25
- 对 `midfield`：15W 1D 0L，81:20
- 对 `sparring`：6W 2D 8L，54:58（本机 Windows 正式裁判另测 12 局 4W0D8L 34:43，同一量级）

### 过程中最关键的三个判断
1. 稀疏进球奖励学不动 → 加球门势函数塑形后进攻立刻起来。
2. 策略塌缩成“两人堵门”（回放里两人长期停在 `x≈300`、对 `sparring` 全场只有 16 次有效踢球）→ 加“自己到球”的势函数 + 控球奖励把进攻拉回来。
3. 模仿内置 bot 失败：bot 98% 的步不踢球，交叉熵直接学到“永不踢”，克隆体连解围都不会，果断放弃。

### 已知短板
对 `sparring` 只有五五开，而它在正式比赛里是垫底水平，所以对顶尖模型程序预计偏下风；训练中该指标在 0.1–0.45 间震荡，最终交的是震荡里最好的一段权重。队友 1 字节通信和推理时搜索都没用上，TPU 芯片（JAX）最终也没参与（网络太小，瓶颈在 CPU 并行模拟）。
