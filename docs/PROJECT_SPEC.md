# SenseNova AI Arena 项目统一规范（唯一真源 `PROJECT_SPEC.md`）

本文档锁定本仓库的**发布排期、角色称呼、零撞车 TTS 音色、官方同口径数据真源、以及开源/音频合规署名**，所有视频剧本、自动化脚本与 README 均以此为准。

---

## 一、系列发布排期（锁定）

| 集数 | 对应赛题 | 独立投稿与叙事定位 |
|---|---|---|
| **第 1 期（已投稿 · [BV1EXUqzGEVy](https://www.bilibili.com/video/BV1EXUqzGEVy/)）** | **EP09《造桥大赛》** | 借原 UP「喵了个猫了个咪了个猫」开源赛场，新造型华丽登场；正赛 39 分 42 秒（三次没看表吓交卷，29.25 分 / 第 9）+ **真实已存档的番外加时版**（16 分 42 秒再三次怀疑时钟倒流，删 75 杆后以 97.9% 极限受压零断杆硬扛 Claude Opus 5.5，总分飙升至 32.63 分 / 参照第 6 · 国产第 1）；全片 100% 真实实跑无外借假设，片尾引出 EP11 看表梗。B 站正片：`https://www.bilibili.com/video/BV1EXUqzGEVy/`。 |
| **第 2 期（已投稿 · [BV1a9U9z1EUM](https://www.bilibili.com/video/BV1a9U9z1EUM/)）** | **EP11《回旋镖大作战》（OA 争霸·上）** | 承接 EP09 看表阴影，开局手搓 `clock.json` 死守官方 60 分钟赛制；298 行全榜最短 C++ 代码 1,664 局（`--full`）0 超时（-105.9 / 第 12 · 混战 `-59.0` 冲进全榜前十）。已完成剪辑与 B 站正片投稿：`https://www.bilibili.com/video/BV1a9U9z1EUM/`。 |
| **第 3 期（已投稿 · [BV1hcShz2EZx](https://www.bilibili.com/video/BV1hcShz2EZx/) · Windows 官方 `war.exe` 终验）** | **EP10《纸上谈兵》** | 已归档正赛版（`submissions/battle/sensenova/`，262 行纯 C++17）与两份试跑彩蛋（`sensenova_round1_easter_egg/`、`sensenova_round2_easter_egg/`）；已完成 GitHub Actions `windows-2025`（`w64devkit v2.11.0` GCC 16.2.0）官方 `war.exe` 545 场终验，终版正片（57 句 / `7 分 23.9 秒` / 1080p 30fps）已投稿至 `https://www.bilibili.com/video/BV1hcShz2EZx/`。 |
| **第 4 期（预计 · 策划中）** | **EP08 + EP13 合并篇《训练 AI 踢足球》** | 合并手写 2v2 足球（`submissions/soccer/sensenova/`，480 局个人榜 BT `-223.4` / 参照第 6/13、单步峰值 `0.351 ms` 零超时）与 150 分钟 TPU/手写双轨《训练 AI 踢足球》（`submissions/soccer-train/`，22,000 局 14 席联合总榜：手写对照 `+49` 第 11 vs TPU 训练 `-51` 第 13，商汤内战 TPU 1-7-80 负于自家手写）。 |
| **后续规划** | **EP15《武林大会》** | 已完成初版（`submissions/fight/sensenova/`，「六步之后」）与二刷（`submissions/fight/sensenova_run2/`，「无影客」）及 23 人联合总榜拟合（`113,172` 局）：二刷个人实力值 **-67.7**（第 **16 / 23** 名，1v1 `-21.4` / 混战 `-114.0`）、初版 **-123.3**（第 **17 / 23** 名）；三方直接内战 `42-0-18`（**70.0%**）击败 Kimi K3.2 Flash（`-61.0`），远超 Mistral 5 Flash（`-280.3`）。 |
| **后续规划** | **《AI 链球大战》** | 参考 `@硅鸦` 正片（`BV1uAyuzME81`）与番外（`BV12xmmz2Ejq`），基于 `SiliconRaven/ai-arena`（`games/ai-chain`）已完成上下半场及试跑测试实测（归档于 `submissions/ai-chain/`）：上半场 220 局第 **8/13**（场均 **60.53**）、下半场同池对照第 **7/13**（场均 **77.20**）/ 正式下半场第 **11/13**（场均 **57.27**），全部 0 故障。 |

> **发布策略**：第 1 期 EP09 与第 2 期 EP11 均以**独立正片视频**形式分别投稿（不使用 P1+P2 分 P 模式）。

---

## 二、角色称呼与署名规范

- **官方模型全称**（标题、开场介绍、榜单、简介）：`商汤日日新（SenseNova 6.9 Flash）`
- **客户端拆开署名**（严禁把模型本体叫成“小浣熊”）：`SenseNova 6.9 Flash · 商汤小浣熊`
- **脚本 / 口播 / 字幕 / 角色名牌 / 榜单文本**：统一称呼 **`SenseNova`**（读音提示：`SenseNova` 读作 `Sense-NO-vah`）；严禁在正文口播中混用“小浣熊”或“Nova 娘”代指模型选手。
- **视觉角色形象 / 立绘 / 607 积木体素小人设定**：称呼 **`Nova 娘`**（仅用于描述视觉形象与美术设定）。
- **3D 渲染顶栏标签**：紧凑写 **`SenseNova`**（对齐 `art/sensenova-chan/05_体素小人/sensenova.py` 的 `LABEL = "SenseNova"`）

---

## 三、零撞车 TTS 音色规范（EP14 工业化标准）

严格避开 `chen-006/meow-ai-arena`（`audio/tts.md` 与 `audio/tts/voices_breeze.json`）已占用的 23 位现役角色声线，并**彻底禁止使用男声配任何 AI 娘**（`tts_pipeline.py` 默认开启 `--char-candidates 3` 角色 3 候选抽卡保存与 `faster-whisper` 挑优）：

> **Breeze TTS 2（BreezeBlue）许可与免费额度说明**：推理代码 Apache 2.0 开源，3B 权重受 *BreezeBlue Research and Non-Commercial License* 约束（个人研究/非商用免费，禁止直接商用）；云端 `breezeblue.ai` 每日提供免费测试额度（约 400 credits/天，同样仅限非商用评估；商用/大量调用需付费订阅或走托管 API）。若想零多平台账号且合规省事，直接只配一个 `GEMINI_API_KEY`（下方次选列 Gemini 独立女声）即可全集跑通。

| 角色 | 主题色 | Breeze TTS 2（主力） | 火山 / Gemini TTS（次选） | Edge-TTS（免费预览女声兜底） | 人设指令 / 后期标准 |
|---|---|---|---|---|---|
| **旁白** | `#FFFFFF` | — | Gemini `Charon`（1.0×，EP14 `# Style` + `# Transcript` 模板，**严禁 `slow/steady/calm/relaxed/gentle/leave space/take your time`**） | `zh-CN-YunxiNeural`（1.0×） | 3 候选 + `faster-whisper` 查复读/截断；语速统一 **5.1–6.0 音节/秒**；句中 >0.35s 静音压至 0.30s；`acompressor` + `-16 LUFS` |
| **SenseNova** | `#C41E44` | `voc_rc894j8q2auu`（知绘小姐——全网 `meow-ai-arena` 26 角色零重叠；牧濑红莉栖风格清亮干练二次元理科少女；支持 `NOVA_BREEZE_VOICE_ID` 覆盖） | Gemini `Kore`（独立女声） | `zh-CN-XiaoyiNeural`（+4Hz，备用 `zh-CN-XiaoxiaoNeural`） | 18–20 岁傲娇理科少女研究员（牧濑红莉栖风格），清亮干练、二次元少女感自然、理性自信带嘴硬反差；**1.1×**、`-16 LUFS` |
| **DeepSeek** | `#2563EB` | `voc_u3nxkd5578wc`（大肥鱼·机灵版） | Gemini `Leda` | `zh-CN-XiaoyiNeural`（+12Hz，备用 `zh-CN-XiaoxiaoNeural`） | 软萌快嘴、精打细算带一点天然黑（笑眯眯扎心，嘴硬不凶）；1.1×、`-16 LUFS` |
| **豆包** | `#EA580C` | 火山 `seed-tts-2.0` `zh_female_shuangkuaisisi_uranus_bigtts`（爽快思思） | Gemini `Aoede` | `zh-CN-XiaoxiaoNeural` | “哈哈”起手、带人机端水感的亲切 AI 助手（不必事事盲目肯定，核心在“哈哈”口癖与温和圆滑的机械端水感；24kHz 不给语气指令）；1.1×、`-16 LUFS` |
| **Kimi** | `#0EA5E9` | `voc_7jsxftc2rm3n`（墨香少女） | Gemini `Callirrhoe` | `zh-CN-XiaoxiaoNeural`（-4Hz，备用 `zh-CN-XiaoyiNeural`） | 清冷斯文知性学霸，爱翻规则书与数据、冷静较真；1.1×、`-16 LUFS` |
| **Opus** | `#F97316` | `voc_b86bfwct4cjn`（香农小姐） | Gemini `Vindemiatrix` | `zh-CN-XiaoxiaoNeural`（-8Hz，备用 `zh-CN-XiaoyiNeural`） | 清冷端庄名门大小姐，礼貌克制里带轻微傲娇与淡淡腹黑；1.1×、`-16 LUFS` |
| **Astra** | `#10B981` | `voc_jgkfvjryu84b`（清雅引路人） | Gemini `Despina` | `zh-CN-XiaoxiaoNeural`（-6Hz，备用 `zh-CN-XiaoyiNeural`） | 从容清亮年轻女工程师，自带前辈淡定格局；1.1×、`-16 LUFS` |
| **Sol** | `#34D399` | `voc_6t8vrjmcq4cy`（迷糊小魔女） | Gemini `Zephyr` | `zh-CN-XiaoyiNeural`（+16Hz） | 元气软萌小女孩；1.1×、`-16 LUFS` |

---

## 四、已核验双集数据真源

### EP09《造桥大赛》（Linux 官方内核同口径实测）
- **正赛提交**（`submissions/bridge/sensenova/`）：耗时 **39 分 42 秒** · **限时免费**；总分 **29.25**（第 **9 / 10** 名）；闯关 **29.49**（L1 `4,817.80` / 72.85 / 尝试 49 版；L2 `17,827.66` / 59.55 / 国产第 1 / 尝试 12 版；L3 `17,880.55` / 44.56 / 差 119.45 压线 / 尝试 10 版；L4 3 版液压桥 3 秒自翻入水未提交；L5–L6 弃考）；L7 攻防 **27.78**（4 层桁架 244 杆 `23,841.52`，自测峰值受力 **95.9%**，守住 5/9，对 Opus 断 54 杆失守；进攻小铁盒 `943.44` / 6 根钢杆 / 模拟钟 `5.6s` 到岸 / 0/9）。压过 DeepSeek（27.93），落后第 8 名豆包（30.96）1.71 分。
- **番外加时真实档案**（`submissions/bridge/sensenova_overtime/`，不计入主榜）：提醒“还剩 50 分钟”后实跑 **16 分 42 秒**（两轮合计 `56 分 24 秒`），期间再次三次怀疑系统时钟倒流、剩 33 分钟二次交卷，仍未修改 943 块小铁盒（0/9）；但把 4 关造价全面压低（L1 `4,514.91` / 77.74；L2 `16,294.28` / 65.16；L3 `15,261.23` / 52.21；L7 改 3 层 169 杆 `20,470.88`，节省 3,371 块，自测峰值降至 **91.7%**），在 **97.9% 峰值受力下 0 断杆**挡住总榜第 2 名 **Claude Opus 5.5**（防守升至 **6/9**，攻防 **33.33**），番外总分 **32.63**（参照第 **6 / 10** 名，**国产第 1**）。

### EP11《回旋镖大作战》（Windows 官方 `arena.exe` 1,664 局 `--full` 终验，原 416 局归档于 `eval_windows_416/`）
- **实跑记录**（`submissions/boomerang/sensenova/`）：耗时 **61 分 00 秒** · **限时免费**；手搓 `clock.json` 死守 60 分钟（48 分钟基本定稿，最后 12 分钟狂跑 350 局加测并高频刷表 `56.8 → 58.8 → 59.3 → 59.4 → 59.8 → 61:00`）。
- **代码与性能**：`bot.cpp` **298 行**（14 位选手全榜最短，vs Kimi 346 / MiMo 695 / 豆包 697 / Astra 1,624 / Carbon 2,057）；第 0 步 **51.42 ms**，常规单步最高 **1.02 ms**（10 ms 上限），1,664 局（一对一 1,248 + 四人局 416）**0 超时、0 非法输出、0 崩溃**。
- **战绩与排名**：个人实力值 **-105.9**（第 **12 / 14** 名；一对一 **-152.8**、**四人局 -59.0 冲进全榜第 10**）；混战正赢第 6 名 **Hydrogen（46-6-44）**、第 9 名 **DeepSeek（46-5-45）**、第 10 名 **Kimi（50-4-42）**（单挑大样本回归 42-0-54）；双杀 **MiMo（51-4-41 / 61-5-30）**与 **豆包（59-6-31 / 59-5-32）**；单挑从榜首 **Astra** 破零拿 1 胜（`1-0-95`，混战 `9-6-81`）、对 **Opus** 单挑 `17-0-79` / 混战 `24-4-68`。

### EP10《纸上谈兵》（第 3 期 · Windows 官方 `war.exe` 545 场终验，`eval_macos_local/` 另存本地参考）
- **正赛版**（`submissions/battle/sensenova/`，耗时 **53 分 47 秒**，`commander.cpp` **262 行**纯 C++17）：GitHub Actions `windows-2025`（`w64devkit v2.11.0` GCC 16.2.0，`-O2 -std=c++17 -static`）7/7 布阵合法，545 场（5 关 + 36 场 1v1 + 504 场混战）**0 超时 0 崩溃**（首步最高 **9.48 ms**、单步最高 **0.28 ms**、均耗 **0.0736 ms**）；确定性基准（`L1_sol` `9d8f439eed42a087`、`D0_deepseek_doubao` `1dc619340a4045d9`）与官方完全一致。总分 **31.1（参照第 9 / 10 名）**：闯关 **19.9**（过 L1 `450` / L2 `435`），对抗 **48.0（参照第 5/10）**，其中 1v1 **65.3（23-1-12，总分压过 Hydrogen 64.1 与 Carbon 59.4 拿季军；直面 4:0 横扫五家国产、2:2 平 Hydrogen、1-1-2 咬住 Carbon）**、混战 **22.2（场均 1.33，第 1 名 19/504，参照第 7/10）**。
- **旧包试跑彩蛋**（`submissions/battle/sensenova_round2_easter_egg/`，耗时 **43 分 20 秒**，`commander.cpp` 422 行）：因旧包计时器时间戳 bug 提前中断的试跑存档，Windows 仅闯关终验 7/7 合法、0 超时 0 崩溃（首步最高 `5.32 ms`、单步最高 `0.12 ms`、均耗 `0.0388 ms`），过 3/5 关（闯关分 **37.2**），保留 **L4 一线天 330 造价 63.3s 通关（96.0 分）**彩蛋镜头。

### EP08 + EP13 合并篇《训练 AI 踢足球》（预计第 4 期 · 已归档双轨赛果）
- **EP08 手写 2v2 足球**（`submissions/soccer/sensenova/`，`eval_macos_local/report.md` 480 局）：个人榜固定参照 BT **-223.4**（相当于第 **6 / 13** 名），第 0 步最多 `7.7 ms`，常规单步最多 `0.351 ms`，零超时零崩溃；对 DeepSeek（24-6-2）、Haiku（32-0-0）、阶跃（31-1-0）、豆包（32-0-0）占优，对基准 `22-3-7`。
- **EP13《训练 AI 踢足球》双轨**（`submissions/soccer-train/EP13_COMBINED_LEADERBOARD.md`，22,000 局 14 席联合总榜）：**手写对照**（`ctl-sensenova`）BT **+49**（第 **11 / 14** 名，148 局超时故障，峰值 `21.343 ms`）；**TPU 训练**（`sensenova`）BT **-51**（第 **13 / 14** 名，0 故障，峰值 `0.336 ms`）；88 局商汤内战 TPU **1 / 7 / 80**（`42 : 355`）。

### EP15《武林大会》（后续规划 · 23 人联合总榜 113,172 局实测）
- **实测档案**（`submissions/fight/combined_leaderboard_23.md`）：基于官方总榜 20 原始 `108,672` 局 + 3 份踢馆程序各 `1,440` 局 + 三方直接 1v1 互打 `180` 局，调用官方 `tournament/rating.py` 执行 23 人联合 Bradley-Terry 拟合。
- **排位与内战**：**二刷「无影客」**（`sensenova_run2/`）BT **-67.7**（第 **16 / 23** 名，1v1 `-21.4` / 混战 `-114.0`），**初版「六步之后」**（`sensenova/`）BT **-123.3**（第 **17 / 23** 名，1v1 `-160.5` / 混战 `-86.1`）；直接 1v1 对战 **Kimi K3.2 Flash（玄鉴，`-61.0` 第 15）** 取得 **42-0-18（70.0%）**，对初版 **46-0-14（76.7%）**，大幅领先 **Mistral 5 Flash**（`-280.3` 第 18）与 **MiMo v2.6 Pro**（`-347.0` 第 19）。

### 《AI 链球大战》（后续规划 · 上下半场各 220 局实测）
- **正式上半场（「稳链」，`submissions/ai-chain/sensenova_half1/`）**：用时 **40 分 59 秒**，单步 CPU 仅 `0.14 ms`（预算 `40 ms`）；220 局官方上半场（vs `extra1` 12 位对手）**第 8 / 13 名**，场均分 **60.53**、胜率 **15.0%**（33/220 胜）、场均名次 `2.98`、场均击杀 `0.53`、**0 故障**（压过豆包·上 `59.70`、Gemini 3.8·上 `59.39`、GLM 5.4·上 `54.85`、Step-5·上 `51.82`、DeepSeek 1017·上 `38.18`）。
- **正式下半场（「压边手」v5，`submissions/ai-chain/sensenova_half2/`）**：用时 **50 分 24 秒**（`clock.py` `48.9 / 60` 分钟），`bot.cpp` **577 行** C++17，单帧 CPU 中位 `0.15 ms` / 峰值 `0.27 ms`，**0 故障**；同池对照（`eval_220games_vs_extra1/`，220 局 vs `extra1`）**第 7 / 13 名**，场均分 **77.20**（`+27.5%`，反超 Qwen4·上）、胜率 **20.9%**（46/220 胜）、场均击杀 `0.70`；正式下半场（`eval_220games_extra2/`，220 局 vs `extra2`）**第 11 / 13 名**，场均分 **57.27**、胜率 **11.8%**（26/220 胜）、场均名次 `3.03`、场均击杀 `0.50`（仅落后 GLM 5.4·下 `4.85` 分，稳压 Gemini 3.8·下 `50.00` 与 DeepSeek 1017·下 `31.21`）。
- **试跑测试版（`submissions/ai-chain/sensenova_trial01/`）**：提前交卷测试存档，220 局上半场 **第 12 / 13 名**，场均分 **45.53**、胜率 **5.5%**（12/220 胜）、场均击杀 `0.33`、**0 故障**。

---

## 五、开源与音频合规署名模板（简介与片尾必带）

```text
原比赛开源仓库与规则/引擎/3D渲染器/客串角色立绘均来自：
https://github.com/chen-006/meow-ai-arena （MIT License）
角色形象设计参考：小叶子XIYZ（B站）；美术和制作：喵了个猫了个咪了个猫
新形象参考自小叶子XIYZ的设计，由节目组制作。
腾讯混元 Hy4 形象与立绘作者：ZipZipPipe（Pixiv 150718881，经 shuaizenge/ai-girls 收录，按作者公开分享声明署名使用）

本踢馆档案与复现仓库：
https://github.com/yocolus/sensenova-ai-arena

背景音乐与音效（Mixkit Free License, mixkit.co/license）：
- Funkee Monkeee (1140) — Michael Ramir C., Mixkit
- Funky Martian (1029) — Michael Ramir C., Mixkit
- Gummies (1142) — Michael Ramir C., Mixkit
- Bold and Brash (62) — Ahjay Stelino, Mixkit
- Rising Forest (471) — Diego Nava, Mixkit
（以及各集实际用到的 Mixkit 音效）
```

---

## 六、B 站投稿标签规范

- **每期上传必带标签**：`AI无限竞技场`（与 `AI算法对抗大赛`、`SenseNova` 等共同组成，单条视频总标签控制 ≤ 10 个）。
