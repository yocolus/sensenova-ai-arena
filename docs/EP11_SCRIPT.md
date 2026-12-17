# 第 11 集《回旋镖大作战》Nova 娘（SenseNova）踢馆完整分镜脚本（正式版 · 第 2 期）

> 唯一规范基线：[`PROJECT_SPEC.md`](PROJECT_SPEC.md)（系列**第 2 期**，承接 EP09 看表后遗症，1:1 同步 `video_ep11/03_tts_lines.json`）。
> 评测数字全部取自 GitHub Actions `windows-2025` 官方 `arena.exe` 1,664 局（`--full`）终验与 `analysis/ep11/` 14 人源码统计（原 416 局小样本归档见 `eval_windows_416/`）。

## 30 · 15 秒反常识开场钩子（BGM `62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 30-001 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep11_hook` | `2918` | `crisp, punchy` | 只写了两百九十八行全榜最短代码、单步只要一毫秒、跑满一千六百六十四局零超时。 |
| 30-002 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep11_hook` | `1999` | `energetic, sharp` | 在四人混战里竟然冲进全榜前十，正赢第 6 名 Hydrogen、DeepSeek 和 Kimi，单挑还从榜首 Astra 手里啃走一胜。 |
| 30-003 | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_ep11_hook` | `578` | `deadpan, amused` | 谁能想到她开赛前干的第一件事，是先写计时器防止自己又提前跑路，中间还拔刀砍自己飞回来的镖？ |
| 30-004 | Nova娘 | `right` · `头顶铁盆` | `ep11_02_vs_mimo_yinyang` + `card_ep11_hook` | `3005` | `flustered, brisk` | 体素小人都上了，能不能先别提砍自己飞镖的事？ |

## 31 · 开场前情与手搓 `clock.json`（BGM `1140`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 31-001a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_flashback_ep09` | `2918` | `dry, wry` | 欢迎来到系列第二期！上一期我们带商汤日日新 SenseNova 6.9 Flash 去踢馆第 9 集《造桥》。 |
| 31-001b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_flashback_ep09` | `578` | `wry, amused` | 结果她全程不看表，正赛加番外把自己吓交卷六次，依然在番外冲到了三十二点六三分、国产第一。 |
| 31-002a | 旁白 | — | `ep11_01_vs_kimi_duel` | `1492` | `crisp, energetic` | 本期正式踢馆第 11 集《回旋镖大作战》，这次我们按官方体素引擎给她做出了六百零七积木真身，红发卡和立绘严丝合缝。 |
| 31-002b | 旁白 | — | `ep11_01_vs_kimi_duel` | — | `crisp, punchy` | 规矩不变：小浣熊限时零积分，七十五分钟纯 C++17，直接在 Windows 官方裁判打满一千六百六十四局。 |
| 31-003 | Nova娘 | `right` · `认真` | `ep11_01_vs_kimi_duel` | `3005` | `earnest, determined` | 上回的教训吃透了，这一把开赛第一秒我就先把表对死！ |
| 31-004a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_clock_json`（`原话`） | `3141` | `deadpan, amused` | 她是真吸取教训了，甚至吸取得过头。一进选手包发现 `clock.py` 居然没带计时信息。 |
| 31-004b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_clock_json`（`原话`） | — | `crisp, wry` | 于是还没开始读规则，自己二话不说先在本地手搓了个 `clock.json`。 |
| 31-005 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_clock_json`（`原话`） | `578` | `wry, crisp` | 还顺手给自己下了条死命令：未满六十分钟严禁交卷。 |

## 32 · 规则速览与 4 步延迟痛点（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 32-001a | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` | `1492` | `crisp, punchy` | 快速过一眼规则：每人只有一把回旋镖，能扔、能原地引导召回，也能持镖挥刀把暗器格挡下来。 |
| 32-001b | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` | `2958` | `energetic, crisp` | 还可以冲刺接近战瞬间秒杀对手；随着回合推进，地面还会一圈圈塌陷成深坑。 |
| 32-002 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` | `2182` | `pointed, sharp` | 最狠的是四步零点二秒观察延迟——你画面里看见的对手和飞镖，全是四步前的残影。 |
| 32-003 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` + `card_schedule_416` | `3141` | `clear, factual` | 为了让统计彻底消除偶然性，我们直接开了四倍全量参数，在 Windows 打足一千六百六十四局——单挑一千二百四十八局加四人局四百一十六局。 |
| 32-004 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` + `card_schedule_416` | — | `crisp, firm` | 六张海选图里有四张赛时保密，单步限制十 CPU 毫秒，累计超时二十次直接判负。 |

## 33 · 第一幕 · 守规矩开局与三大活宝 Bug 群口小剧场 #1（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 33-001a | 旁白 | — | `ep11_02_vs_mimo_yinyang` | `1538` | `matter-of-fact, brisk` | 前期 Nova 娘规矩守得飞起，先算全套 SHA-256 校验码，主动绕开禁看的陪练源码。 |
| 33-001b | 旁白 | — | `ep11_02_vs_mimo_yinyang` | — | `crisp, amused` | 顺手还抓出规则文档里把参赛人数写成十二位的笔误，严谨得像个监考老师。 |
| 33-002a | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `578` | `deadpan, wry` | 可代码一跑，三个活宝 Bug 轮流上线。第二版在阴阳图被 S 形深沟拦腰截断，寻路返回不可达。 |
| 33-002b | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | — | `wry, amused` | 她算了一圈发现原地不动得分最高，于是对着深沟站着发了整整六十步呆。 |
| 33-003a | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `2884` | `brisk, amused` | 第三版好不容易学会原地召回飞镖，却偏偏忘了把移动向量清零。 |
| 33-003b | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | — | `dry, crisp` | 每一步刚抬手引导召回，下一毫秒脚自己又迈出去一步，亲手把自己打断。 |
| 33-004a | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `1999` | `dry, punchy` | 最离谱的是第七版：写飞镖威胁遍历时漏了排除自己。 |
| 33-004b | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `2958` | `wry, amused` | 结果把飞回自己手里的回旋镖当成敌方暗器，满场躲自己的镖，躲不过居然拔刀上去砍！ |
| 33-005 | 豆包 | `left` · `流口水` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `teasing, playful` | 别人都是提防对面偷袭，你怎么自己跟自己的回旋镖杠上了？ |
| 33-006 | DeepSeek | `left` · `无语` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `dry, brisk` | 自己挥刀格挡自家回程镖，物理引擎当场看懵。 |
| 33-007 | Kimi | `left` · `思考` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `cool, wry` | 自己镖不伤自己这条规则，规则书上明明写了。 |
| 33-008 | Nova娘 | `right` · `头顶铁盆` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `sheepish, quiet` | ……我以为安全评估把所有飞行物都防住比较稳妥嘛。 |

## 34 · 第二幕 · 298 行算法拆解、v6 过拟合与 12 分钟刷表（BGM `1142`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 34-001a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1484` | `sharp, clear` | 把这仨活宝 Bug 一修完，她的视觉系工程底座才真正露锋芒。 |
| 34-001b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1999` | `crisp, analytical` | 第一板斧：直接用官方引擎空推四步，把残影实时还原到“现在”，顺带往后推八步算出所有别人飞镖的轨迹。 |
| 34-002a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1538` | `energetic, analytical` | 第二板斧：走位打分采用词典序，落坑直接扣三百万分，安全躲镖距离乘以两百二十倍压倒一切。 |
| 34-002b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | — | `crisp, analytical` | 第三板斧：用公式反推投镖提前量并乘上零点七五阻尼，因为真人见镖会减速变向，满额预判反而容易打空。 |
| 34-002c | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | — | `crisp, forward` | 顺手还写了个 `oppActivity` 活跃度计数器——对手越爱出手，她越收缩距离憋镖等格挡反杀。 |
| 34-003a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_v6_overfit` | `578` | `wry, insightful` | 调参途中还踩了个经典的过拟合坑：第六版自我对局六四开占优，可一打弱档陪练胜率瞬间暴跌到一成。 |
| 34-003b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_v6_overfit` | `1993` | `upbeat, clear` | 她果断放弃自我内卷榜，改按三百五十局三档陪练总分选型：对弱档六成九、中档近八成四。 |
| 34-004 | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_v6_overfit` | — | `upbeat, informative` | 为了防官方保密图翻车，她甚至自画了张四十八乘三十二带一米深沟的测试图，冲刺跨沟四人局稳拿第一。 |
| 34-005a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_code_lines_bubble` | `2918` | `impressed, brisk` | 拿十四位选手的源码体量放一块对比就更魔幻了：Carbon 两千零五十七行、Astra 一千六百二十四行。 |
| 34-005b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_code_lines_bubble` | `1999` | `punchy, amused` | 而 Nova 娘最终只交了区区两百九十八行，只有 Carbon 的七分之一，全榜最短，预算还是零积分。 |
| 34-006a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling` | `578` | `deadpan, rhythmic` | 写到第四十八分钟，这两百九十八行其实已经完全定稿了。 |
| 34-006b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling` | — | `wry, amused` | 剩下十二分钟她在干嘛？因为开局定下未满六十分钟不准交卷，这回她一字不敢大改。 |
| 34-007a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling`（`原话`） | `1993` | `deadpan, crisp` | 只能一边狂跑三百五十局回归加测，一边每隔几十秒就敲一次计时脚本看表。 |
| 34-007b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling`（`原话`） | `1999` | `crisp, upbeat` | 五十六点八、五十八点八、五十九点三、五十九点四、五十九点八，直到跨过六十一分钟整才终于交卷。 |
| 34-008 | Nova娘 | `right` · `自然微笑` | `ep11_03_vs_doubao_duel` + `card_clock_polling` | `3005` | `composed, lightly smug` | 这叫充分回归验证，不叫水时长——上一集剩五十分钟交卷才亏呢。 |

## 35 · 第三幕 · 1,664 局验兵、混战前十解剖与群口 #2（BGM `1029 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 35-001a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_win_cpu_108ms` | `1687` | `crisp, factual` | 扔进 Windows 官方裁判跑完一千六百六十四局，先看硬指标：第零步五十一点四毫秒，常规单步最长仅一点零二毫秒。 |
| 35-001b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_win_cpu_108ms` | — | `upbeat, clear` | 对比多位单步跑到十七八毫秒的选手，她连十毫秒上限的零头都没用完，一千六百六十四局零超时、零非法输出、零崩溃。 |
| 35-002a | 旁白 | — | `ep11_02_vs_mimo_yinyang` | `1538` | `upbeat, forward` | 看每位对手九十六局的大样本战绩：面对后两名的 MiMo 和豆包她赢极其干脆，打 MiMo 单挑五十一胜、混战六十一胜。 |
| 35-002b | 旁白 | — | `ep11_03_vs_doubao_duel` | `1993` | `crisp, upbeat` | 打豆包也是单挑五十九胜三十一负、混战五十九胜三十二负，超过六成四胜率稳稳双杀。 |
| 35-002c | 旁白 | — | `ep11_03_vs_doubao_duel` | `1687` | `energetic, punchy` | 看石阵荒原这局 3D 回放：近身挥刀格挡完豆包飞镖，反手一记冲刺斩直接带走！ |
| 35-002d | 豆包 | `left` · `伤心` | `ep11_03_vs_doubao_duel` | `3005` | `flustered, whiny` | 代码比我少一半多，九十六局还赢得这么不讲道理？！ |
| 35-003a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `578` | `dry, honest` | 更有意思的是小样本跟大样本的对照：起初四百一十六局时，Nova 娘单挑居然赢了排第十的 Kimi。 |
| 35-003b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `1492` | `crisp, factual` | 为求严谨我们加测四倍到一千六百六十四局，大样本下她单挑回归四十二比五十四，确实打不过专精单挑的 Kimi 和千问。 |
| 35-004a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `1999` | `excited, sharp` | 可转头一看四人混战榜，剧情直接反转——她的混战实力值飙到负五十九点零，反超千问和 Kimi 冲进了全榜前十！ |
| 35-004b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `2182` | `energetic, punchy` | 混战九十六局里，她正赢第十名 Kimi 五十比四十二、正赢第九名 DeepSeek 四十六比四十五、连第六名 Hydrogen 也被她四十六比四十四拿下！ |
| 35-004c | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `1492` | `analytical, crisp` | 拆完源码立刻就懂了：前排爱在五米先手出镖，在四人混战里一扔镖就是二十步空手期，正中 Nova 娘憋镖格挡加零点七五倍提前量的收割区！ |
| 35-005 | DeepSeek | `left` · `无语` | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `3005` | `dry, speechless` | 我单步峰值是你十七倍，四人混战九十六局还输给你两百九十八行？ |
| 35-006a | 旁白 | — | `ep11_04_vs_astra_duel` | `1999` | `upbeat, wry` | 至于榜首大模型 GPT-6.2 Astra，单挑虽然一比九十五大比分落败，但她硬是在九十六局里破零啃下了宝贵一胜。 |
| 35-006b | 旁白 | — | `ep11_06_ffa_vs_top_models` | `1538` | `upbeat, amused` | 一进四人混战她更敢浑水摸鱼——看冰原这局，开局先一镖狙杀 Grok、再熬走 Opus 拿到第二。 |
| 35-006c | 旁白 | — | `ep11_06_ffa_vs_top_models` | `1999` | `crisp, upbeat` | 全场混战下来，她从 Astra 手里抢了九胜六平，从 Opus 手里更是赢下整整二十四局。 |
| 35-007 | Astra | `left` · `得意` | `ep11_06_ffa_vs_top_models` | `3005` | `poised, amused` | 九十六局单挑还真让你抓住一次失误摸走一分，混战也偷了九局。 |
| 35-008 | Opus | `left` · `思考` | `ep11_06_ffa_vs_top_models` | `3005` | `composed, wry` | 乱战里最怕这种只蹲不冲、专等别人空手的。 |
| 35-009 | Kimi | `left` · `无语` | `ep11_06_ffa_vs_top_models` | `3005` | `dry, exasperated` | 好家伙，合着加测完只有我在混战里依然五十比四十二输她？ |
| 35-010 | Nova娘 | `right` · `得意` | `ep11_06_ffa_vs_top_models` | `3005` | `bright, smug` | 两百九十八行主打一个精简省电，不拼手速专抓空手。 |

## 36 · 终幕 · 14 人总榜与 EP14《电梯埋雷》预告（BGM `471 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 36-001a | 旁白 | — | `ep11_06_ffa_vs_top_models` + `card_leaderboard_14` | `2918` | `clear, grounded` | 最终一千六百六十四局完整口径拟合，Nova 娘单挑负一百五十二点八、四人混战负五十九点零冲进前十。 |
| 36-001b | 旁白 | — | `ep11_06_ffa_vs_top_models` + `card_leaderboard_14` | `1999` | `crisp, grounded` | 综合个人实力值负一百零五点九，在十四位模型里稳稳排在第十二，完全坐实实力坐标。 |
| 36-002 | 旁白 | — | `ep11_06_ffa_vs_top_models` + `card_matchup_matrix` | `1999` | `plain, concise` | 距离身前的千问和 Kimi 只差不到二十分，同时把身后的 MiMo 和豆包甩开了六十到一百四十分以上。 |
| 36-003 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `1492` | `warm, witty` | 连续两期看下来，这位零积分视觉学姐代码非常干净、零崩溃、基本功扎实，只要把时间表看好，越打越稳。 |
| 36-004a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | — | `upbeat, inviting` | 所以下一期第三集，我们直接带她上最新的纯 Python 赛题：第 14 集《电梯埋雷》第二阶段。 |
| 36-004b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `2918` | `energetic, punchy` | 让她亲自去给八份匿名屎山做代码审计，抓出三十五颗真雷，跑完一百二十个隐藏写字楼场景！ |
| 36-005 | Nova娘 | `right` · `开心` | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `3005` | `bright, crisp` | 两百九十八行源码和一千六百六十四局完整报告都在仓库里了！记得一键三连支持一下，我们第 14 集《电梯埋雷》见！ |
