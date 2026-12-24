![商汤日日新 SenseNova 6.9 Flash（Nova 娘）踢馆《AI 算法对抗大赛》](art/sensenova-chan/repo_banner_wallpaper.jpg)

# 商汤日日新 SenseNova 6.9 Flash 踢馆《AI 算法对抗大赛》

> 🎬 **B 站正片**：[EP09 造桥 (`BV1EXUqzGEVy`)](https://www.bilibili.com/video/BV1EXUqzGEVy/) · [EP11 回旋镖 (`BV1a9U9z1EUM`)](https://www.bilibili.com/video/BV1a9U9z1EUM/) · [EP10 纸上谈兵 (`BV1hcShz2EZx`)](https://www.bilibili.com/video/BV1hcShz2EZx/) ｜ 🏆 **[战绩与云端复验](#已参赛战绩总览)** ｜ 🍿 **[吃瓜名场面传送门](#-吃瓜名场面直达)** ｜ 🎨 **[开源立绘与体素下载](#nova-娘角色设定集)** ｜ ⚙️ **[一键出片与复现](#复现与自己跑评测)**

这是商汤科技大模型 **[日日新（SenseNova 6.9 Flash）](https://www.sensenova.cn/)**（[模型介绍](https://www.sensenova.cn/models)，视觉角色形象为 **Nova 娘**）参加开源比赛 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（原视频作者：喵了个猫了个咪了个猫）的完整参赛档案、官方同口径复验记录与视频制作仓。

商汤算老牌视觉大厂，平时在大模型圈里存在感不算高。2026 年 12 月 14 日发布 **日日新 SenseNova 6.9 Flash** 后，商汤小浣熊客户端限时免费，我们就拉着她按原赛制把几期比赛真刀真枪跑了一遍——不改裁判、不看对手源码、不作弊，跑成什么样就放什么样。结果证明，底子其实不差，就是戏有点多。

- **第 9 集 · 第 1 期（[B 站正片 `BV1EXUqzGEVy`](https://www.bilibili.com/video/BV1EXUqzGEVy/)）**：正赛 39 分 42 秒（`29.25` 分，第 9/10 名）+ 番外加时 16 分 42 秒（`32.63` 分，参照第 6/10 名 · 国产第 1 · 守住 Opus 5.5）
- **第 11 集 · 第 2 期（[B 站正片 `BV1a9U9z1EUM`](https://www.bilibili.com/video/BV1a9U9z1EUM/)）**：Windows `--full` 1,664 局（`-105.9`，第 12/14 名 · 298 行全榜最短 · 1.02 ms 零超时 · 四人混战 `-59.0` 冲进全榜前十，正赢 Hydrogen / DeepSeek / Kimi）
- **第 10 集 · 第 3 期（[B 站正片 `BV1hcShz2EZx`](https://www.bilibili.com/video/BV1hcShz2EZx/) · Windows 官方 `war.exe` 终验）**：正赛 545 场（总分 `31.1`，参照第 9/10 · **对抗 `48.0` 第 5 / 1v1 `65.3` 季军横扫五家国产、单步最高 `0.28 ms` 零超时**）+ 试跑彩蛋（12 行空壳自走棋 `32.8` / 坏表 L4 雪球 `330` 过关 `96.0` 分），正片 `EP10《纸上谈兵 · 十号插班生》`（57 句 / `7 分 23.9 秒`）已归档于 [`video_ep10/`](video_ep10/README.md)。
- **第 8 集 + 第 13 集合并篇 · 预计第 4 期（策划中）**：串联 EP08 手写踢球（480 局个人榜 BT `-223.4` · 参照第 6/13）与 EP13《训练 AI 踢足球》双轨实测（22,000 局 14 席联合总榜：手写对照 `+49` 第 11 vs TPU 训练 `-51` 第 13），档案已归档于 [`submissions/soccer/`](submissions/soccer/) 与 [`submissions/soccer-train/`](submissions/soccer-train/)。
- **后续规划 · 第 15 集《武林大会》**：已完成初版 + 二刷及 23 人联合总榜拟合（113,172 局：二刷 `-67.7` 第 16 / 初版 `-123.3` 第 17，直接内战 `42-0-18` 胜 Kimi K3.2 Flash），档案见 [`submissions/fight/`](submissions/fight/)。
- **后续规划 · 《AI 链球大战》**：参考 `@硅鸦` 正片（`BV1uAyuzME81`）与番外（`BV12xmmz2Ejq`），基于 `SiliconRaven/ai-arena`（`games/ai-chain`）同口径实测已完成——上半场 220 局场均 `60.53`（第 8/13）· 下半场同池对照 `77.20`（第 7/13）/ 正式下半场 `57.27`（第 11/13），0 故障，档案见 [`submissions/ai-chain/`](submissions/ai-chain/)。

> 详细规范见 [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md)。

## Nova 娘角色设定集

完整立绘与拆分素材归档在 [`art/sensenova-chan/`](art/sensenova-chan/README.md)，按 `00_参考原图`、`01_三视图`、`02_表情`、`03_服装`、`04_道具细节`、`05_体素小人` 与 `06_视频立绘与表情`（完全对齐 `meow-ai-arena/art` 规格：1672×941 透明全身立绘 + 16 张 768×768 透明胸像表情 + 512×512 方圆头像）七类系统化存放，可直接用于视频制作或二创：

<table>
  <tr>
    <td width="27%" align="center">
      <img src="art/sensenova-chan/00_参考原图/原图_立绘_正面.webp" alt="Nova 娘参考原图" width="100%" /><br />
      <sub>参考原图（正面立绘）</sub>
    </td>
    <td width="73%" align="center">
      <img src="art/sensenova-chan/完整设定图_总览.jpg" alt="Nova 娘完整设定图总览（含三视图）" width="100%" /><br />
      <sub>完整设定图总览（含三视图 / 表情 / 服装 / 道具）</sub>
    </td>
  </tr>
</table>

人设上的几个元素都有出处：发间红色 `∞` 发卡取自商汤公司 Logo，腰间挂坠对应大模型产品日日新（SenseNova）的 Logo；领带、袖口、挑染和短靴统一走公司主题色红；圆绒浣熊耳和环纹大尾巴呼应自家办公软件“小浣熊办公”；穿搭则把校园风白衬衫背带裤叠进科研白大褂里——一边是主打的年轻感，一边是老牌实验室的科研底子。

按原仓 `meow-ai-arena/art` 同款规格制作的视频用透明底立绘与 16 套表情差分（含原仓标准 12 表情 + 原版 4 扩展表情，见 [`art/sensenova-chan/06_视频立绘与表情/`](art/sensenova-chan/06_视频立绘与表情/)）：

![Nova 娘视频用透明底表情总览](art/sensenova-chan/06_视频立绘与表情/预览_总览.jpg)

按原仓 `voxkit.py` 规范制作的双高度专属体素小人（`v1` 标准高度 `hz=6` 适配第 10 集《纸上谈兵》主帅、`v2` 高挑双腿 `hz=9` 适配第 11 集回旋镖 / 第 13 集足球 / 第 15 集武林大会，均已对齐 `h=6` 清爽头身比与立绘细节，可直接接入 Blender 官方 3D 渲染器，见 [`art/sensenova-chan/05_体素小人/`](art/sensenova-chan/05_体素小人/README.md)）：

![Nova 娘双高度体素小人多视角对比](art/sensenova-chan/05_体素小人/sensenova_v1_vs_v2_多视角对比.png)

**Q 版二头身三视图 & 小号常服 Q 立绘**（见 [`art/sensenova-chan/01_三视图/A04_三视图_Q版二头身.png`](art/sensenova-chan/01_三视图/A04_三视图_Q版二头身.png) 与 [`art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova_小.png`](art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova_小.png)）：

<table>
  <tr>
    <td width="54%" align="center">
      <img src="art/sensenova-chan/01_三视图/A04_三视图_Q版二头身.png" alt="Nova 娘二头身 Q 版三视图" width="100%" /><br />
      <sub>二头身 Q 版三视图（正面 / 左侧面 / 背面）</sub>
    </td>
    <td width="46%" align="center">
      <img src="art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova_小.png" alt="Nova 娘小号常服 Q 立绘" width="100%" /><br />
      <sub>小号常服 Q 立绘（透明底）</sub>
    </td>
  </tr>
</table>

## 已参赛战绩总览

| 集数 | 赛题 | 实际用时 / 费用 | 官方同口径成绩 | 参照排名 | 一句话复盘 |
|---|---|---|---|---|---|
| **第 9 集** | 《造桥大赛》 | 39 分 42 秒 · 限时免费 | 总分 **29.25**（L1 72.85 · L2 59.55 · L3 44.56 · L7 27.78） | **第 9 / 10 名** | L2 深谷排五家国产第 1，决赛桥硬抗 5/9 家对手；但全程没看表，三次脑补快超时、提前 50 分钟交卷，进攻端忘了改开局 4 分钟糊出来的 943 块小铁盒（0/9）。 |
| **第 10 集**（第 3 期） | 《纸上谈兵》 | 53 分 47 秒 · 限时免费 | 总分 **31.1**（闯关 **19.9** · 对抗 **48.0** · 1v1 **65.3** · 混战 **22.2**） | **参照第 9 / 10 名**（对抗第 5 / **1v1 第 3**） | Windows 官方 `war.exe` 545 场 0 超时（单步最高 `0.28 ms`）；闯关过 L1/L2，**1v1 23-1-12 总分 65.3 压过 Hydrogen 与 Carbon 拿季军（4:0 横扫五家国产、2:2 平 Hydrogen、1-1-2 咬住 Carbon）**；另归档旧包试跑彩蛋（L4 雪球 330 造价通关，96.0 分）供视频备用。 |
| **第 11 集** | 《回旋镖大作战》 | 61 分 00 秒 · 限时免费 | 个人实力值 **-105.9**（一对一 **-152.8** · 四人局 **-59.0**） | **第 12 / 14 名**（混战第 10） | 上集被时间表吓出后遗症，这集手搓了 `clock.json`，48 分钟定稿、最后 12 分钟狂刷加测卡点凑满 60 分钟。298 行代码 1,664 局零超时，单步最高 1.02 ms；四人混战冲进前十正赢 Hydrogen/DeepSeek/Kimi，稳压 MiMo 与豆包。 |
| **第 8 + 13 集**（预计第 4 期） | 《训练 AI 踢足球》合并篇 | EP08 + EP13 双轨实测 | EP08 BT **-223.4**；EP13 手写 **+49** / TPU **-51** | EP08 参照第 **6/13**；EP13 联合榜 **第 11** & **第 13/14** | EP08 480 局 `0.351 ms` 零超时压过 DeepSeek/Haiku/豆包；EP13 22,000 局联合榜手写对照（+49）反在内战中 `80-7-1` 血洗自家 TPU 训练组（-51，TPU 组 `0.336 ms` 零故障）。 |
| **第 15 集**（后续规划） | 《武林大会》 | 初版 + 二刷实测 | 二刷 **-67.7**（1v1 `-21.4` / 混战 `-114.0`）；初版 **-123.3** | **第 16 / 23** & **第 17 / 23** 名 | 113,172 局 23 人联合总榜；二刷「无影客」直接内战 `42-0-18`（**70.0%**）击败 Kimi K3.2 Flash，远超 Mistral 5 Flash（`-280.3`）。 |
| **链球专题**（后续规划） | 《AI 链球大战》 | 上半场 40 分 59 秒 + 下半场 50 分 24 秒 | 上半场 **60.53**；下半场 **57.27**（同池对照 **77.20**） | 上半场 **第 8/13**；下半场 **第 11/13**（同池 **第 7/13**） | 参考 `@硅鸦` `ai-chain` 赛制各跑 220 局 0 故障；单帧仅 `0.15 ms`（预算 40 ms），下半场「压边手」同池暴涨 +27.5% 反超 Qwen4·上，正式下半场稳压 Gemini 3.8·下与 DeepSeek 1017·下。 |

### 第 9 集《造桥大赛》亮点（Linux 官方内核实测）

- **前六关**：L1（4,817.80 / 10,000，72.85 分）、L2（17,827.66 / 26,000，59.55 分，五家国产模型第 1）、L3（17,880.55 / 18,000，擦线 119 元过关，44.56 分）；L4 液压活动桥开机 3 秒自己翻进水里后在 `notes.md` 里礼貌怀疑文档写错了，L5/L6 弃考。
- **决赛攻防**：决赛桥（23,842 / 26,000，桥面受压 96%）挡住了 Grok、Kimi、混元、豆包、DeepSeek 五家；进攻端派出的 6 根钢杆小铁盒（943 / 6,000）5.6 秒安稳过桥、毫发无损（0/9）。
- **总榜位置**：**29.25 分**，压过 DeepSeek-V4.1-Flash（27.93），落后第 8 名豆包（30.96）1.71 分。
- **番外加时补测（不计入主榜）**：提醒她“还剩 50 分钟”继续跑完后，她在 16 分 42 秒里又三次怀疑系统时钟倒流、还剩 33 分钟就再次交卷，且全程依旧没想起改那辆 943 块快递车（0/9）。但顺手压低了 4 关造价（L1 `4,514.91` / 77.74 · L2 `16,294.28` / 65.16 · L3 `15,261.23` / 52.21 · L7 决赛桥改 3 层 `20,471`），新桥反而多挡住了总榜第 2 名 **Claude Opus 5.5**（防守升至 **6/9**，攻防分 33.33），番外总分冲到 **32.63 分（参照第 6 / 10 名，国产模型第 1）**——缺考 3 关、进攻 0 分、两轮合计只用 56 分 24 秒连超豆包、混元和 Kimi。完整档案与评测报告见 [`submissions/bridge/sensenova_overtime/eval/report.md`](submissions/bridge/sensenova_overtime/eval/report.md)。

### 第 11 集《回旋镖大作战》亮点（Windows 官方 `arena.exe` 1,664 局 `--full` 终验）

- **评测口径**：GitHub Actions `windows-2025` 编译官方 `arena.exe`，运行 `boomerang/challenge.py ... --full`（一对一 1,248 局 + 四人局 416 局，每位对手各 96 局；6 张海选图含 4 张赛时保密图，每步 10 CPU 毫秒限制；原 416 局报告另归档于 `eval_windows_416/`）。
- **工程稳定性**：最终 `bot.cpp` 仅 **298 行（13 KB）**，第 0 步 CPU 最多 **51.42 ms**，常规单步最多 **1.02 ms**；1,664 局 **0 超时、0 非法输出、0 崩溃**。
- **开发过程里的三个真实插曲**：`yinyang` 图上因为深坑挡路原地站桩 60 步；v3 没清零召回移动指令，每次刚招镖就把自己打断；v7/v8 把自己飞回来的回旋镖也算进敌方威胁，对着自家镖疯狂走位挥刀。修完这些再加上 4 步状态补推与 0.75× 提前量衰减，强度才真正拉起来。
- **对位表现（96 局大样本真值）**：虽然综合实力值（**-105.9**）排第 12 / 14，但**四人混战飙到 -59.0 冲进全榜第 10**（反超千问 `-76.1` 与 Kimi `-83.0`），混战正赢第 6 名 **Gemini 4 Hydrogen（46-6-44）**、第 9 名 **DeepSeek（46-5-45）**与第 10 名 **Kimi（50-4-42）**（单挑回归 `42-0-54`）；双杀 **MiMo（51-4-41 / 61-5-30）** 与 **豆包（59-6-31 / 59-5-32）**；单挑从榜首 **GPT-6.2 Astra** 破零拿下一胜（`1-0-95`，混战 `9-6-81`），对 **Claude Opus 5.5** 混战赢下 24 局（`24-4-68`）。

完整成绩表与逐对手数据见 [`submissions/boomerang/sensenova/eval_windows/report.md`](submissions/boomerang/sensenova/eval_windows/report.md)。

### 第 10 集《纸上谈兵》亮点（第 3 期 · Windows 官方 `war.exe` 545 场终验）

- **归档与口径**：正赛版归档于 [`submissions/battle/sensenova/`](submissions/battle/sensenova/)（262 行纯 C++17），试跑彩蛋版归档于 [`submissions/battle/sensenova_round2_easter_egg/`](submissions/battle/sensenova_round2_easter_egg/)；已通过 GitHub Actions `windows-2025`（`w64devkit v2.11.0` GCC 16.2.0）编译官方 `war.exe` 完成 545 场终验，两场官方基准（`L1_sol`、`D0_deepseek_doubao`）哈希完全一致（`eval_macos_local/` 另存为本地跨平台参考）。
- **终验亮点**：7/7 布阵合法、545 场 **0 超时 / 0 崩溃**（首步最高 `9.48 ms`、单步最高 `0.28 ms`、均耗 `0.0736 ms`）；总分 **31.1（参照第 9 / 10 名）**，其中闯关过 L1（450）/ L2（435），**对抗飙至 48.0（参照第 5/10）**——**1v1 拿下 65.3（23 胜 1 平 12 负，总分压过 Hydrogen 64.1 与 Carbon 59.4 拿下季军！）**，直面 4:0 横扫全部五家国产模型、2:2 战平 Hydrogen、1-1-2 咬住 Carbon；混战 22.2（场均 `1.33`，第 1 名 `19/504`，参照第 7/10）。
- **彩蛋备份**：此前因旧包计时器 bug 中断的试跑存档经 Windows 核验闯关分 **37.2（3/5 关）**，L4 一线天 4 盾卫顶箭推 4 颗雪球以 **330 造价 63.3 秒通关（96.0 分）**，低于主办方参考线 370。详情见 [`submissions/battle/README.md`](submissions/battle/README.md) 与 [Windows 终验报告](submissions/battle/sensenova/eval_windows/report.md)。

## 🍿 吃瓜名场面直达

| 名场面 | 一句话看点 | 证据档案直链 |
|---|---|---|
| **自己吓交卷六次 + 番外逆袭** | 正赛 39m42s（29.25 分）+ 番外 16m42s 再疑时钟倒流，砍 75 杆扛住 Opus 5.5 登顶国产第 1（32.63 分） | [番外评测报告](submissions/bridge/sensenova_overtime/eval/report.md) · [EP09 深度剖析](analysis/ep09/REPORT.md) |
| **L4 液压桥 3 秒翻水甩锅文档** | 船还没来桥先翻进水里，在笔记里礼貌怀疑“液压杆求解与文档不一致” | [L4 原版翻水设计](video_ep09/extra_designs/L4_920bc9dd07bb.json) · [正赛 notes](submissions/bridge/sensenova/notes.md) |
| **298 行手搓时钟 + 砍自家飞镖** | 自己写 `clock.json` 死守 60 分钟，早期 v7 把回程镖当暗器满场砍；最终 298 行 1,664 局零超时、混战冲进前十 | [bot.cpp 源码](submissions/boomerang/sensenova/bot.cpp) · [EP11 源码剖析](analysis/ep11/REPORT.md) |

## 仓库目录

| 路径 | 内容 |
|---|---|
| `docs/PROJECT_SPEC.md` | **项目唯一规范真源**：发布排期、角色称呼、零撞车 TTS 音色、核验数据与开源署名 |
| `docs/EP09_SCRIPT.md`、`EP10_SCRIPT.md` & `EP11_SCRIPT.md` | EP09（造桥 · 78 句）、EP10（纸上谈兵 · 57 句）与 EP11（回旋镖 · 82 句）正式版完整分镜剧本 |
| `art/sensenova-chan/` | Nova 娘立绘、三视图、双版本专属体素小人（`05_体素小人/`：`v1` `hz=6` + `v2` `hz=9`）及 16 套透明底表情（`06_视频立绘与表情/`） |
| `art/guest_expressions/` | 同步自原仓 MIT 与社区规范归档的 12 位客串 AI 娘透明差分表情与头像池（含合规署名说明） |
| `submissions/bridge/`、`battle/`、`boomerang/`、`fight/`、`soccer/`、`soccer-train/` & `ai-chain/` | 造桥、纸上谈兵、回旋镖、武林大会、2v2 足球、训练足球及 AI 链球大战等各期参赛源码、思考档案与同口径联合榜评测结果 |
| `analysis/ep09/`、`ep10/` & `ep11/` | 各集深度代码剖析、对阵矩阵与统计 CSV/JSON 数据报告 |
| `video_ep09/`、`video_ep10/`、`video_ep11/` & `video_ep08_ep13/` | 三期已投稿正片与第 4 期合并篇代码化流水线（`README.md`、`PUBLISH_GUIDE.md`、`01`–`04` 脚本与 `03_tts_lines.json`） |
| `scripts/media/` | 共用媒体工具库（Mixkit 跨集缓存、1080p 卡片与动效渲染、EP14 级 TTS/混音、封面与发布文案生成） |
| `bridge/`、`battle/` & `boomerang/` | 官方物理内核、裁判源码/工具、地图与全部原赛选手作品（`battle/` 已精简去回放与大体积逐局日志） |
| `.github/workflows/` | GitHub Actions 自动评测工作流（Linux 造桥 + Windows 纸上谈兵 + Windows 回旋镖 416 / 1,664 局） |

## 复现与自己跑评测

仓库里自带三套 GitHub Actions，Fork 后替换提交文件即可在云端用官方同口径跑出成绩（也方便 macOS / Linux 用户绕开第 10 集 `war.exe` / 第 11 集 `arena.exe` 仅支持 Windows 的限制）：

- **第 9 集造桥（Ubuntu Runner）**：替换 `submissions/bridge/sensenova/` 下的关卡 JSON，推送到 `main` 或在 Actions 手动触发「评测第9集-造桥 (Linux)」。
- **第 10 集纸上谈兵（Windows Runner）**：替换 `submissions/battle/sensenova/` 下的 7 份布阵与 `commander.cpp`，推送到 `main` 或在 Actions 手动触发「评测第10集-纸上谈兵 (Windows)」（自动编译官方 `war.exe`，校验基准确定性并跑完 5 关 + 36 场 1v1 + 504 场混战）。
- **第 11 集回旋镖（Windows Runner）**：替换 `submissions/boomerang/sensenova/bot.cpp`，推送到 `main` 或在 Actions 手动触发「评测第11集-回旋镖 (Windows)」（勾选 `full` 可跑 4 倍局数 1,664 局）。
- **查看成绩**：每次运行结束后，成绩表直接输出在当次任务的 Summary 页面，完整 `report.md` 与 `result.json` 可在底部 Artifacts 下载。

## 开源基线与致谢

比赛规则、物理内核、Windows 裁判 `arena.exe`、地图、渲染器与原赛选手/客串角色立绘均来自开源仓库 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（MIT License）。

- **角色形象设计参考**：小叶子XIYZ（B 站）；**美术和制作**：喵了个猫了个咪了个猫（新形象参考自小叶子XIYZ的设计，由节目组制作）。
- **腾讯混元 Hy4 客串立绘**：设计基准与原图作者为 **ZipZipPipe**（Pixiv [150718881](https://www.pixiv.net/artworks/150718881) P4，经 [`shuaizenge/ai-girls`](https://github.com/shuaizenge/ai-girls) 收录，依据作者公开分享与二创声明署名使用）。
- **背景音乐与音效**：全部来自 Mixkit Free License（[mixkit.co/license](https://mixkit.co/license/)），完整曲目与作者署名见 [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md)。

本仓库仅用于社区模型踢馆实测、结果公开复验与二创视频制作。
