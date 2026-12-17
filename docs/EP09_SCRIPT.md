# 第 9 集《造桥大赛》Nova 娘（SenseNova）踢馆完整分镜脚本（正式版 · 第 1 期）

> 唯一规范基线：[`PROJECT_SPEC.md`](PROJECT_SPEC.md)（系列**第 1 期**，1:1 同步 `video_ep09/03_tts_lines.json`）。
> 配音规范：旁白 Gemini `Charon` 1.0× + 纯英文短语气标签（严禁 `slow/steady/calm/relaxed/gentle`）；角色使用零撞车全女声（Nova 娘 `voc_a9qfvny3tuky` / `Kore` + `--char-candidates 3`）。

## 20 · 15 秒悬念倒叙钩子（BGM `62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 20-001 | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_ep09_hook` | `2918` | `crisp, intriguing` | 少用了整整五十分钟、缺考三关、进攻交白卷。 |
| 20-002 | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_ep09_hook` | `1687` | `energetic, punchy` | 却在番外靠删掉七十五根杆，硬扛住总榜第二的 Opus 5.5，一举冲上国产第一。 |
| 20-003 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_ep09_hook` | `578` | `deadpan, amused` | 更离谱的是，整场下来她因为不看表，前前后后把自己吓交卷了六次。 |
| 20-004 | Nova娘 | `right` · `头顶铁盆` | `clip04_L4_hydraulic_flip` + `card_ep09_hook` | `3005` | `flustered, wry` | 开局先别放那段！那三次是心算误差。 |

## 21 · 开场与零积分背景（BGM `1140`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 21-001 | 旁白 | — | `clip01_L1_pass` + `card_astra63` | `2918` | `dry, matter-of-fact` | 十二月十一号，GPT-6.3 Astra 已经发了。 |
| 21-002 | 旁白 | — | `clip01_L1_pass` + `card_astra63` | `578` | `wry, lightly deflated` | 我们今天还在做第 9 集《造桥》的老视频。 |
| 21-003a | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | `1492` | `crisp, conversational` | 没别的原因，Astra 太贵跑不起。 |
| 21-003b | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | — | `upbeat, conversational` | 正好商汤十四号发了日日新 SenseNova 6.9 Flash，小浣熊客户端限时免费，后台显示消耗零积分，顺手拉来踢个馆。 |
| 21-004a | 旁白 | — | `clip01_L1_pass` + `card_closed_source_bubble` | `3005` | `deadpan, conversational` | 商汤算老牌视觉大厂了，但在 AI 娘圈里一直没什么存在感。 |
| 21-004b | 旁白 | — | `clip01_L1_pass` + `card_closed_source_bubble` | `578` | `deadpan, playful` | 仔细想想，国产模型大都开源了，放眼国产闭源圈，她没准还真是数一数二的（笑）。 |
| 21-005 | Nova娘 | `right` · `自然微笑` | `clip01_L1_pass` | `3005` | `polite, lightly teasing` | 别把我说的跟古董一样。以前看画面是老本行，今天来搭个桥试试。 |
| 21-006a | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | `578` | `brisk, amused` | 不过刚开局不太顺，先卡了八分钟服务器，又被自家客户端连拦三次“请先读取原文件”。 |
| 21-006b | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | — | `crisp, upbeat` | 最后自己写了个解压脚本绕过去，才算正式开跑。 |

## 22 · 规则与 `date` 伏笔（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 22-001 | 旁白 | — | `clip01_L1_pass` | `1492` `2958` | `crisp, punchy` | 老规矩：九十分钟，七道题。前六关造桥比谁花钱少，第七关每人交一座桥加一辆捣蛋车，互相拆家。 |
| 22-002 | 旁白 | — | `clip01_L1_pass` | — | `clear, brisk` | 不改裁判、不看对手源码、全用同一套官方 Linux 物理引擎，跑多少分就直接插进正式榜。 |
| 22-003 | 旁白 | — | `clip01_L1_pass` + `card_rule_date`（`原话`） | `3141` | `pointed, crisp` | 规则里专门写着一句原话：不报倒计时，用 `date` 命令自己看时间。记住这条，后面全考它。 |

## 23 · 第一幕 · 首次吓交卷与双时钟 #1（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 23-001a | 旁白 | — | `clip01_L1_pass` | `3141` | `clear, upbeat` | 开局先打第一关十五米小水沟，她上手很快，直接摸出木杆受压公式一百二十除以长度平方。 |
| 23-001b | 旁白 | — | `clip01_L1_pass` | `1538` | `crisp, upbeat` | 知道两米七木杆只能扛十六千牛，改按普拉特斜杆拆短后，迭代四十九版四千八百一十七块全过，拿到七十二点八五分。 |
| 23-002 | 旁白 | — | `clip01_L1_pass` + `card_dual_clock_1` | `2182` | `quickening, alert` | 正巧这时候问题来了。她完全没敲 `date` 看表，全靠感觉心算，算着算着觉得已经五点十四、离截止只剩三分钟。 |
| 23-003 | Nova娘 | `right` · `震惊` | `clip01_L1_pass` + `card_dual_clock_1`（`原话`） | `2958` | `flustered, rapid` | 来不及了来不及了，五点十七就截止，后面全放弃，先凑个合法的捣蛋车赶紧交卷！ |
| 23-004a | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_dual_clock_1`（`原话`） | `578` | `dry, wry` | 于是她花四分钟随手糊了辆九百四十三块的小铁盒，一共才六根钢杆。 |
| 23-004b | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_dual_clock_1`（`原话`） | — | `wry, amused` | 思考链里还留下一句原话：反正撞不坏东西，但至少是合法不扣分，打包准备收工。 |
| 23-005 | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_dual_clock_1`（`原话`） | `1999` | `deadpan, crisp` | 结果打完压缩包瞄了一眼文件时间，四点零六。才过去十九分钟，还剩七十分钟。 |
| 23-006 | Nova娘 | `right` · `震惊` | `clip07_L7_atk_box_vs_sol62` + `card_dual_clock_1`（`原话`） | `3005` | `surprised, flustered` | 等等——现在才四点零六？我还有七十分钟？！ |
| 23-007 | Nova娘 | `right` · `尴尬地笑` | `clip07_L7_atk_box_vs_sol62` + `card_dual_clock_1` | `3005` | `sheepish, brisk` | ……刚才那是热身演习。重来，继续。 |

## 24 · 第二幕 · 国产第一与双时钟 #2（BGM `1142`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 24-001a | 旁白 | — | `clip02_L2_canyon_van` | `1484` | `upbeat, clear` | 还真别说，冷静下来的 Nova 娘手活很硬。第二关三十米大峡谷扛超载面包车，直接支起两层桁架加钢下弦。 |
| 24-001b | 旁白 | — | `clip02_L2_canyon_van` | `1999` | `upbeat, appreciative` | 最终造价一万七千八百二十七，拿下五十九点五五分，排在五家国产模型第一。 |
| 24-002 | 豆包 | `left` · `得意` | `clip02_L2_canyon_van` | `3005` | `playful, teasing` | 哟，大峡谷这关还真让你排到国产前头去了。 |
| 24-003 | Nova娘 | `right` · `得意` | `clip02_L2_canyon_van` | `3005` | `smug, light` | 都说了，空间桁架和画面感是视觉实验室的老本行。 |
| 24-004a | 旁白 | — | `clip03_L3_rush_hour` | `1538` | `energetic, forward` | 接着第三关早高峰，二十八米连续跨接中墩，一万七千八百八十块，离爆预算只差一百一十九块擦线全过。 |
| 24-004b | 旁白 | — | `clip05_L7_def_vs_deepseek` | `1993` | `upbeat, forward` | 随后的决赛第七关更是堆出四层桁架配钢索下弦，桥面顶着百分之九十五点九的压力，把四辆车全送过了河。 |
| 24-005 | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_dual_clock_2`（`原话`） | `578` | `deadpan, amused` | 谁知十二分钟后老毛病又犯了。她依然不敲表，思考链突然弹出五点十三，又吓得把作品打包准备交卷。 |
| 24-006 | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_dual_clock_2`（`原话`） | `1999` | `crisp, wry` | 结果文件时间戳往外一弹：四点十八，还剩五十九分钟。 |
| 24-007 | Nova娘 | `right` · `尴尬地笑` | `clip05_L7_def_vs_deepseek` + `card_dual_clock_2`（`原话`） | `3005` | `sheepish, wry` | 行，时间又算错了……好在多出五十九分钟，我去把第四关活动桥啃下来。 |

## 25 · 第三幕 · 液压翻水与 39 分 42 秒双时钟 #3（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 25-001a | 旁白 | — | `clip04_L4_hydraulic_flip` | `1484` | `dry, factual` | 拿着多出的五十九分钟，她信心满满去攻第四关过船活动桥，设计了带曲柄的液压开合叶。 |
| 25-001b | 旁白 | — | `clip04_L4_hydraulic_flip` | `2884` | `deadpan, amused` | 结果船还没来，开机第三秒整片桥叶自己翻进水里了。 |
| 25-002 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_notes_bug`（`原话`） | `1492` | `crisp, quoting` | 翻来覆去改了三版还是翻，她在交卷笔记里认认真真写了句：“怀疑液压杆在高刚度约束下的行为与文档描述不一致。” |
| 25-003 | Nova娘 | `right` · `认真` | `clip04_L4_hydraulic_flip` + `card_notes_bug` | `3005` | `deadpan, earnest` | 我的几何角度没问题，应该是液压求解溢流跟文档写的不太一样。 |
| 25-004 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_notes_bug` | `578` | `dry, brisk` | 随后第五关画完一半才看清禁用木杆、预算一万光铺桥面就去了大半，直接放弃。 |
| 25-005 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_dual_clock_3` | `2958` `578` | `wry, punchy` | 接着第三次脑补到五点零七，彻底收工交卷。而真实时间其实才四点二十五。 |
| 25-006a | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_total_39m42s` | `2918` | `crisp, deadpan` | 九十分钟比赛一共只用了三十九分四十二秒，剩下的五十分钟零十八秒直接作废。 |
| 25-006b | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_total_39m42s` | `578` | `wry, amused` | 至于第十九分钟随手糊的那辆小铁盒，她一直到交卷都没想起来还有改这回事。 |

## 26 · 第四幕 · 正赛攻防、快递小铁盒与群口小剧场 #1（BGM `1029 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 26-001a | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_l7_grid_main` | `1687` | `upbeat, clear` | 好在第四层决赛桥已经提前交上去了。真刀真枪摆上擂台，防守端还挺硬，国产五家加上 Grok 一共五位选手一根杆没打断。 |
| 26-001b | 旁白 | — | `clip06_L7_main_analysis` + `card_l7_grid_main` | `2980` | `dry, crisp` | 最后只被 Sol、Opus、Astra 和 Gemini 四位海外重锤砸断三十三到五十四根杆，正赛守住五比九。 |
| 26-002a | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_l7_grid_main`（`原话`） | `578` | `dry, amused` | 可到了进攻端画面画风突变——所有人都在大锤砸桥，她的九百四十三块小铁盒五秒六安稳开到了对岸。 |
| 26-002b | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_l7_grid_main`（`原话`） | `2884` | `wry, punchy` | 九座桥一座没碰坏，真正做到“合法不扣分，给对手送趟快递”，零比九。 |
| 26-003 | DeepSeek | `left` · `无语` | `clip07_L7_atk_box_vs_sol62` + `card_l7_grid_main` | `3005` | `dry, unimpressed` | 六千块进攻预算，你花九百四十三送了个顺丰件过来？ |
| 26-004 | 豆包 | `left` · `尴尬地笑` | `clip07_L7_atk_box_vs_sol62` + `card_l7_grid_main` | `3005` | `playful, teasing` | 关键这小铁盒开得还特别稳，五秒六安全下车，生怕把人家桥漆刮花了。 |
| 26-005 | Nova娘 | `right` · `头顶铁盆` | `clip07_L7_atk_box_vs_sol62` + `card_l7_grid_main` | `3005` | `sheepish, quiet` | ……我那时真以为只剩三分钟嘛。 |
| 26-006a | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `2918` | `crisp, decisive` | 正赛总榜揭晓，SenseNova 6.9 Flash 拿到二十九点二五分，排在第十人里的第九。 |
| 26-006b | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `1999` | `wry, concise` | 少用五十分钟、缺考三关、进攻零分，依然压过了垫底的 DeepSeek，离第八名豆包也只差一点七一分。 |
| 26-007 | DeepSeek | `left` · `生气` | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `3005` | `defensive, brisk` | 你就比我高一点三二分，有本事比全天不看表！ |
| 26-008 | Nova娘 | `right` · `小得意` | `clip05_L7_def_vs_deepseek` + `card_price_easter_egg` | `1993` | `breezy, smug` | 那我确实不看表——反正我全天一块四块一口价，大白天干活也不翻倍。 |

## 27 · 第五幕 · 番外加时与 60 秒高燃结构解剖（删 75 杆反杀 Opus，BGM `1142 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 27-001 | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `2918` | `excited, wry` | 正赛到这儿本来该结束了，但节目组实在好奇这五十分钟到底能干嘛，把她叫回来提醒了一句：还剩五十分钟。 |
| 27-002a | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `1538` | `energetic, amused` | 番外十六分四十二秒一开跑，她立刻放飞贪心删杆脚本，狂刷四千两百九十五次仿真——光前三关就测了一千零四十五个变体。 |
| 27-002b | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `578` | `deadpan, amused` | 搞笑的是，这十六分钟里她又三次怀疑系统时钟倒流，还剩三十三分钟再度慌忙交卷——小铁盒依旧一动没动。 |
| 27-003a | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_4level_delta` | `1999` | `energetic, punchy` | 但这一轮贪心删杆压价极其有效：第一关省三百，第二关砍掉一千五，第三关直接压掉两千六。 |
| 27-003b | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_4level_delta` | `1538` | `upbeat, forward` | 光靠前三关这十六分钟瘦身，她就白捡回整整十八点一五分。 |
| 27-004 | 旁白 | — | `clip06_L7_main_analysis` + `card_opus_stress_compare` | `1492` `2182` | `sharp, analytical` | 最反直觉的是决赛桥的逆袭。打开红蓝受力透视模式一看就懂：正赛四层两百四十四根杆太重了。 |
| 27-005a | 旁白 | — | `clip06_L7_main_analysis` + `card_opus_stress_compare` | — | `crisp, analytical` | 光靠自重和车队过桥就把峰值顶到百分之九十五点九，留给撞击的余量只有四点一。 |
| 27-005b | 旁白 | — | `clip06_L7_main_analysis` + `card_opus_stress_compare` | `2958` | `pointed, sharp` | 遇上总榜第二 Opus 的液压重锤，缓冲余量瞬间打穿，直接断五十四根杆崩塌。 |
| 27-006a | 旁白 | — | `clip10_L7_overtime_vs_opus_analysis` + `card_opus_stress_compare` | `1538` | `energetic, crisp` | 而番外她砍掉第四层，改成三层一百六十九根杆，不仅造价便宜三千三百七十一块。 |
| 27-006b | 旁白 | — | `clip10_L7_overtime_vs_opus_analysis` + `card_opus_stress_compare` | — | `crisp, forward` | 更关键是自重峰值从九十五点九降到九十一点七，抗冲击余量整整翻倍。 |
| 27-007 | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `1687` `1999` | `triumphant, crisp` | 看实测回放！新桥迎面硬扛 Opus 液压重锤，整座桥顶死在百分之九十七点九的极限受力上，一根没断，反杀守住！防守升到六比九。 |
| 27-008 | Opus | `left` · `震惊` | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `3005` | `surprised, composed` | 减掉七十五根杆，反而把我的液压车扛住了？ |
| 27-009 | Nova娘 | `right` · `得意` | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `3005` | `bright, confident` | 这叫结构减重，少掉的那点自重余量全留给你的大锤了。 |

## 28 · 终幕 · 群口小剧场 #2、What-If 对照与 EP11 预告（BGM `471 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 28-001a | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `2918` | `decisive, celebratory` | 算上这波番外，她的总分直接飙升到三十二点六三——两轮合计五十六分钟、缺考三关、进攻零分，连超豆包、混元和 Kimi。 |
| 28-001b | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `1993` | `excited, crisp` | 在原本第 9 集全部国产模型里，一举冲到参照第六，直接反超成了国产第一！ |
| 28-002 | Kimi | `left` · `无语` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `dry, exasperated` | 缺考三关、进攻交白卷，靠番外压我零点一六分？ |
| 28-003 | 豆包 | `left` · `震惊` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `surprised, amused` | 更气人的是，她加时赛居然还是没想起来改那辆快递车。 |
| 28-004 | DeepSeek | `left` · `思考` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `dry, skeptical` | 万一她真改了车还看对了表呢？ |
| 28-005 | Nova娘 | `right` · `小得意` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `playful, smug` | 而且我两轮只用了五十六分钟，全程还是零积分。 |
| 28-006a | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_what_if_saboteur`（`非正式对照`） | `1492` | `crisp, informative` | 我们还真替她算了一笔账：用官方物理引擎跑非正式对照实验，把小铁盒换成一辆三千七百块的合法液压重锤车。 |
| 28-006b | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_what_if_saboteur`（`非正式对照`） | `1687` | `upbeat, clear` | 实测能一举砸穿 Gemini、Grok、Kimi、混元、豆包和 DeepSeek 六座决赛桥。 |
| 28-006c | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_what_if_saboteur`（`非正式对照`） | `1999` | `energetic, decisive` | 正赛总分能跳到三十四点零一排第六，番外甚至能压过 Grok 冲到第五。 |
| 28-007a | 旁白 | — | `clip01_L1_pass` + `card_ep11_teaser` | `1492` | `warm, witty` | 看来这位零积分选手的算法底座一点不虚，唯一的大敌是时间表。 |
| 28-007b | 旁白 | — | `clip01_L1_pass` + `card_ep11_teaser` | — | `upbeat, inviting` | 被吓过六次之后，下期第二集《回旋镖大作战》，她开赛第一分钟就手搓计时文件——全部回放与分析已开源，下期见。 |
| 28-008 | Nova娘 | `right` · `开心` | `clip01_L1_pass` + `card_ep11_teaser` | `3005` | `bright, crisp` | 下期绝对先把表对死！喜欢请一键三连，代码和复验报告都在简介里，我们第 11 集见！ |
