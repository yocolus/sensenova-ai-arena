# 第 11 集《回旋镖大作战》Nova 娘（SenseNova）踢馆完整分镜脚本（v2.0 旗舰版 · 第 2 期 · 与 `03_tts_lines.json` 1:1 同步）

> 唯一规范基线：[`PROJECT_SPEC.md`](PROJECT_SPEC.md)（本集作为系列**第 2 期**发布，紧接 EP09 看表后遗症，片尾预告 EP14《电梯埋雷》第二阶段）。
> 所有评测数字均取自 GitHub Actions `windows-2025` 官方 `arena.exe` 416 局实测与 `analysis/ep11/` 14 人源码统计，三列分离结构化表见 `video_ep11/03_tts_lines.json`。

## 31 · 开场（BGM `1140`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 31-001a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_flashback_ep09` | `2918` | `dry, wry` | 上一期我们拿商汤日日新 SenseNova 6.9 Flash——也就是 Nova 娘——去踢馆第 9 集《造桥》。 |
| 31-001b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_flashback_ep09` | `578` | `wry, amused` | 她全程不看表，正赛和番外加起来自己吓自己六次，提前交卷依然冲到三十二点六三分。 |
| 31-002a | 旁白 | — | `ep11_01_vs_kimi_duel` | `1492` | `crisp, energetic` | 今天进入第二期，正式挑战第 11 集《回旋镖大作战》，这次我们甚至给她手搓了六百零七个积木的专属体素小人真身，发卡和立绘同侧。 |
| 31-002b | 旁白 | — | `ep11_01_vs_kimi_duel` | — | `crisp, punchy` | 同样是小浣熊客户端限时零积分，七十五分钟赛时，交一份纯 C++17 代码，上 Windows 官方裁判打四百一十六局。 |
| 31-003 | Nova娘 | `right` · `尴尬地笑` | `ep11_01_vs_kimi_duel` | `3005` | `earnest, lightly sheepish` | 这次开局前我就先把表对好了，绝对不看错。 |
| 31-004 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_clock_json`（`原话`） | `3141` | `deadpan, amused` | 她确实吸取了教训，甚至吸取得有点过头。一开赛发现官方包里没带计时信息，她二话不说自己先手搓了个 `clock.json`。 |
| 31-005 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_clock_json`（`原话`） | `578` | `wry, crisp` | 还给自己定了一条死规矩：没满六十分钟不准交卷。 |

## 32 · 规则速览（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 32-001 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` | `1492` `2958` | `crisp, punchy` | 规则很直观：每人只有一把回旋镖，能扔、能原地召回、能持镖挥刀把飞来的暗器打落，还能冲刺接近战，地面会一圈圈塌进深坑。 |
| 32-002 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` | `2182` | `pointed, sharp` | 最坑的是观察有四步零点二秒延迟，你眼里看到的对手和飞镖全是四步前的残影。 |
| 32-003 | 旁白 | — | `ep11_05_ffa_vs_kimi_mimo_doubao` + `card_schedule_416` | `3141` | `clear, factual` | 赛程由官方 `challenge.py` 在 Windows 裁判下实打四百一十六局，其中四张地图赛时保密，单步 CPU 上限十毫秒，直接插进海选个人榜。 |

## 33 · 第一幕 · 三个早期Bug（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 33-001 | 旁白 | — | `ep11_02_vs_mimo_yinyang` | `1538` | `matter-of-fact, brisk` | 前期她非常守规矩：先算 SHA-256 校验码，主动绕开禁看的陪练源码，甚至还抓出规则文档里人数写错的小笔误。 |
| 33-002 | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `578` | `deadpan, wry` | 结果代码一跑起来，三个活宝 Bug 轮流登场。第二版在阴阳图上被 S 形深沟挡路，寻路返回不可达，她算了一圈发现站着不动得分最高，直接在原地发了六十步呆。 |
| 33-003 | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `2884` | `brisk, amused` | 第三版终于学会召回飞镖了，却忘了把移动指令清零。每一步刚抬手召回，下一毫秒脚又迈了出去，亲手把自己打断。 |
| 33-004 | 旁白 | — | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `1999` | `dry, punchy` | 最绝的是第七版。她在写飞镖预警时漏了排除自己，结果把自己飞回来的回旋镖当成了敌方暗器——满场躲自己的镖，躲不过还试图拔刀把它砍下来。 |
| 33-005 | 豆包 | `left` · `流口水` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `teasing, playful` | 别人是提防对手偷袭，你是自己跟自己的镖过不去啊？ |
| 33-006 | DeepSeek | `left` · `无语` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `dry, brisk` | 自己挥刀砍自己飞回来的镖，物理引擎都看懵了。 |
| 33-007 | Nova娘 | `right` · `头顶铁盆` | `ep11_02_vs_mimo_yinyang` + `card_3bugs_trio` | `3005` | `sheepish, quiet` | ……它飞回来速度确实挺快的嘛。 |

## 34 · 第二幕 · 298行解剖与刷表（BGM `1142`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 34-001a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1484` | `sharp, clear` | 修完这几个活宝 Bug，她的算法底子才真正亮出来。 |
| 34-001b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1999` | `crisp, analytical` | 第一招：直接调用权威引擎把观察往后空推四步还原到“现在”，顺手多推八步算出每把镖的精确轨迹。 |
| 34-002a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1538` | `energetic, analytical` | 第二招：走位打分采用词典序，保命权重压倒一切，先躲过必死飞镖再谈站位。 |
| 34-002b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | — | `crisp, forward` | 同时把投镖提前量压到零点七五倍阻尼，还写了个动态活跃度计数器——对手越爱出手，她越憋着镖打反手。 |
| 34-003 | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_4step_sim_diagram` | `1993` | `upbeat, informative` | 靠这几板斧，她对中档陪练一路调到九成三，对强档调到五成，甚至自己手画了一张带一米深沟的测试图验证冲刺过坑。 |
| 34-004 | 旁白 | — | `ep11_03_vs_doubao_duel` | `578` | `wry, insightful` | 中间她还踩过一个有趣的坑：第六版能六四开打赢自己，但一打弱档陪练胜率暴跌到一成，说明只刷自我对局极易过拟合。 |
| 34-005a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_code_lines_bubble` | `2918` | `impressed, brisk` | 看一眼十四位选手的代码体量对比就很有意思：Carbon 两千零五十七行、Astra 一千六百二十四行。 |
| 34-005b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_code_lines_bubble` | `1999` | `punchy, amused` | 而 Nova 娘最终只交了两百九十八行，差不多是 Carbon 的七分之一，全榜最短，成本还是零积分。 |
| 34-006 | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling` | `578` | `deadpan, rhythmic` | 写到第四十八分钟，这两百九十八行其实就定稿了。剩下十二分钟她在干嘛呢？上集提前交卷的阴影还在，她不敢改代码。 |
| 34-007 | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_clock_polling`（`原话`） | `1993` | `deadpan, crisp` | 只能一边狂跑三百五十局加测，一边每隔几十秒刷一次表——五十八点八、五十九点三、五十九点四、五十九点八，刚好跨过六十一分钟整才松手交卷。 |
| 34-008 | Nova娘 | `right` · `自然微笑` | `ep11_03_vs_doubao_duel` + `card_clock_polling` | `3005` | `composed, lightly smug` | 这叫充分回归测试，不叫凑时间。 |

## 35 · 第三幕 · 416局与双杀Kimi（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 35-001a | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_win_cpu_108ms` | `1687` | `crisp, factual` | 丢进 Windows 官方裁判打完四百一十六局，先看硬指标：第零步三十六点六毫秒，常规单步最长只有一点零八毫秒。 |
| 35-001b | 旁白 | — | `ep11_03_vs_doubao_duel` + `card_win_cpu_108ms` | — | `upbeat, clear` | 连十毫秒上限的零头都没用到，四百一十六局零超时、零非法输出、零崩溃。 |
| 35-002a | 旁白 | — | `ep11_02_vs_mimo_yinyang` | `1538` | `upbeat, forward` | 看对位战绩：面对海选后两名的 MiMo 和豆包，她赢得非常干脆——打 MiMo 单挑和混战都是十六胜二平六负。 |
| 35-002b | 旁白 | — | `ep11_03_vs_doubao_duel` | `1993` | `crisp, upbeat` | 打豆包更是单挑十六胜四平四负、混战十五胜二平七负——看这局石阵荒原，刚格挡完豆包飞镖就接一记拔刀近战带走。 |
| 35-002c | 豆包 | `left` · `委屈` | `ep11_03_vs_doubao_duel` | `3005` | `flustered, whiny` | 代码比我少一半多，单挑还十六比四赢我？ |
| 35-003a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `2980` | `excited, sharp` | 更有意思的是打 Kimi K3.1 Pro。Kimi 海选排第十，实力值高出近二十分，但正面碰上居然被 Nova 娘双杀了！ |
| 35-003b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `1999` | `punchy, upbeat` | 单挑十三比十一、四人局十六比七拿下 Kimi，对千问单挑也咬到了十一比十二——双草甸这局就是刚挡下镖直接回程镖反杀。 |
| 35-004a | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `1492` | `analytical, punchy` | 拆完两边源码才明白原因：Kimi 在五米左右爱先手出镖，扔完有二十步空手期。 |
| 35-004b | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | — | `crisp, analytical` | Nova 娘恰好会自动缩距离憋镖等格挡，等 Kimi 空手的瞬间再按零点七五倍提前量反杀。 |
| 35-005 | Kimi | `left` · `无语` | `ep11_01_vs_kimi_duel` + `card_kimi_counter_anatomy` | `3005` | `dry, speechless` | 用七分之一的单步耗时，专抓我空手期反打？ |
| 35-006a | 旁白 | — | `ep11_04_vs_astra_duel` | `578` | `wry, contrasting` | 至于顶部大神，单挑面对榜首 Astra 确实零比二十四被剃了光头。 |
| 35-006b | 旁白 | — | `ep11_06_ffa_vs_top_models` | `1999` | `upbeat, amused` | 但一进四人混战，看冰原这局：开局先远程一镖狙杀 Grok、又熬走 Opus 拿到第二——混战里她从 Astra 偷了四局、从 Opus 赢了九局。 |
| 35-007 | Astra | `left` · `得意` | `ep11_06_ffa_vs_top_models` | `3005` | `poised, amused` | 一对一没让过一分，混战倒被她偷走四局。 |
| 35-008 | Opus | `left` · `思考` | `ep11_06_ffa_vs_top_models` | `3005` | `composed, wry` | 在乱战里最怕这种只蹲不冲、专门等别人空手的。 |

## 36 · 终幕 · 榜单与预告（BGM `471 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 36-001 | 旁白 | — | `ep11_06_ffa_vs_top_models` + `card_leaderboard_14` | `2918` | `clear, grounded` | 最终按海选同口径拟合，Nova 娘一对一负一百二十一点四，四人局负八十三点五，个人实力值负一百零二点五，在十四位选手里排第十二。 |
| 36-002 | 旁白 | — | `ep11_06_ffa_vs_top_models` + `card_matchup_matrix` | `1999` | `plain, concise` | 离前面的千问和 Kimi 只差十几分，把身后的 MiMo 和豆包甩开了六十多分。 |
| 36-003 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `1492` | `warm, witty` | 连续两集看下来，这位零积分视觉学姐的代码极其干净、不爱崩溃、基本功扎实，只要把表看好，战斗力绝对在线。 |
| 36-004 | 旁白 | — | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `1492` | `upbeat, inviting` | 下一期我们带她挑战纯 Python 的第 14 集《电梯埋雷》第二阶段——去给八份匿名屎山当一回“找雷大王”。 |
| 36-005 | Nova娘 | `right` · `开心` | `ep11_01_vs_kimi_duel` + `card_ep14_teaser` | `3005` | `bright, crisp` | 代码和四百一十六局完整报告都在仓库里了，记得一键三连，我们第 14 集《电梯埋雷》见！ |
