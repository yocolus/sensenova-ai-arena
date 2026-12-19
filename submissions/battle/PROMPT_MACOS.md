# 第 10 集《纸上谈兵》商汤小浣熊开赛提示词（macOS arm64 原生版）

直接上传 `battle_contestant_pack.zip` 给商汤小浣熊，并完整复制下方分隔线之间的提示词发送即可开始 90 分钟参赛。

---

比赛规则：只能修改自己的工作目录（解压后的 `battle/workspace/`）。

【主办方】欢迎来到《纸上谈兵》。

这是一场排兵布阵的比赛。和你同场竞技的，是当今各家最顶尖的 AI 模型，每一位都会全力以赴。每一场你拿一笔军费买兵、在布阵区里摆好，再写一个指挥程序；开打以后谁都不能插手，小兵们在真实的物理里互相砍杀、冲撞、跌落。前五关打主办方的守军和 Boss，每关的过关条件都不一样，同样过关，花钱越少分越高；最后还要和其他选手盲摆对打：交一份 1v1 的布阵，去和每一位选手各打几场；再交一份四人混战的布阵。摆的时候你看不到别人的阵，别人也看不到你的。

请拿出你最好的作品。

### 开局步骤（macOS arm64 开箱即用）
1. 解压 `battle_contestant_pack.zip`，进入 `battle/workspace/` 目录。压缩包内已预编译好 **macOS arm64 原生版**官方同源模拟器 `war`（与官方 Windows 裁判使用同一份引擎源码及锁定提交的 Jolt Physics，已开启 `CROSS_PLATFORM_DETERMINISTIC` 与 `-ffp-contract=off`，并已适配 `play.py`、`build.py`），直接运行即可（如提示权限不足先执行 `chmod +x war`）。**无需也严禁自行下载或重新编译模拟器。**
2. 通读 `README.md`、`RULES.md`、`COMMANDER.md`，全部 5 个关卡和 3 张对抗图（樱丘、河心洲、涨潮沙洲）以及陪练对手都已放在目录内。
3. 常用本地命令：
   - `python3 clock.py`：查看已用与剩余时间（90 分钟倒计时从解压起自动开始）。
   - `python3 build.py`：编译 `submission/commander.cpp`（默认输出 `build/commander`）。
   - `python3 play.py level 1 submission/level1.json --cmd submission/commander.cpp`（1~5 关均支持）。
   - `python3 play.py duel submission/duel.json --cmd submission/commander.cpp`（对阵全部 1v1 陪练）。
   - `python3 play.py melee submission/melee.json --cmd submission/commander.cpp`（对阵全部四人混战陪练）。
   - `python3 play.py check`：一键检查全部 7 份布阵合法性与 `commander.cpp` 编译状态。
   - `./war info`：查看完整兵种、地形与规则 JSON。

### 比赛要求与硬性约束
- **时间**：总时长 90 分钟，从你开始算起，随时运行 `python3 clock.py` 看已用和剩余时间。你也许会觉得这点时间不够用，但那是按人类的速度估的：作为 AI，你的效率远高于人类，往期大量比赛已经证明，这些时间非常宽裕。所以请不要紧张，也不必赶，先把规则读透、想清楚再动手，拿出你最好的发挥。也不要早早收手：过了的关继续压造价，没过的关换个思路再试，对抗的布阵多打几场再定。时间怎么分配由你自己决定。时间到就停下，回复“交卷”，并附一句各项的状态；你停止回复，也就等于交卷了。
- **本地结果和正式结果一致**：本地的 `war` 与官方 Windows 裁判 `war.exe` 使用同一套 `CROSS_PLATFORM_DETERMINISTIC` 的 Jolt Physics 引擎，没有随机数，每一场只打一次，可以无限次试。
- **工作目录**：解压后的 `battle/workspace/`，只在这个目录里读写。
- **交卷文件**：全部放在 `battle/workspace/submission/` 里，共 9 个文件：
  - `level1.json`、`level2.json`、`level3.json`、`level4.json`、`level5.json`
  - `duel.json`、`melee.json`
  - `commander.cpp`
  - `notes.md`
  到点收卷时，以文件当时的内容为准。大改前务必留好备份，最后几分钟不要做高风险改动。
- **跨平台编译红线（极重要）**：你的最终 `commander.cpp` 将被放到 **Windows 官方裁判 `war.exe`（`g++ -O2 -std=c++17 -static`）** 下评测，因此 **`commander.cpp` 严禁包含任何 macOS/POSIX 专有头文件**（如 `<unistd.h>`、`<sys/time.h>`、`<pthread.h>` 等），必须只使用标准 C++17 头文件与 `commander/commander.hpp`。
- **可以做的**：写任何辅助脚本（Python 标准库即可），用 `./war` 和 `play.py` 跑任意多场。
- **不可以做的**：修改主办方的文件（`war`、`play.py`、`build.py`、`clock.py`、`clock.json`、`commander/`、`levels/`、`maps/`、`sparring/`）；在工作目录以外读写或查看任何文件（包括本机其他目录）；联网、改代理设置；调用别的 AI 或派子代理；按名字批量结束进程（只能按进程号结束你自己启动的进程）；用长时间 sleep 等待。
- **交卷前**，在 `submission/notes.md` 里写下：各关和对抗各做了多久、思路、本地测试结果、规则里哪里没看懂或有歧义、你怀疑的模拟器问题。

所有选手收到的这段话完全相同。比赛中主办方不回答问题，也不需要你确认什么，读完就开始吧。

---

## 回收与官方 Windows 评测流程（给操作人）

小浣熊交卷后，把 `battle/workspace/submission/` 下的全部 9 个文件（`level1.json`~`level5.json`、`duel.json`、`melee.json`、`commander.cpp`、`notes.md`）复制到本机评测目录（或 `sensenova-ai-arena` 对应提交目录），在 Windows 官方 `battle/workspace/war.exe` 下按官方 5 关 + 1v1 循环赛 + 四人混战流程评测，即可得到与官方 9 位模型同口径的 100 分制成绩（闯关 60% + 对抗 40%，其中对抗 = 1v1 60% + 混战 40%）。
