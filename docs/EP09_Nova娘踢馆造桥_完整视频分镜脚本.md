# 第 9 集《造桥大赛》Nova 娘（SenseNova）踢馆完整分镜脚本（v4.0 旗舰版 · 第 1 期 · 与 `03_tts_lines.json` 1:1 同步）

> 唯一规范基线：[`PROJECT_SPEC.md`](PROJECT_SPEC.md)（本集作为系列**第 1 期**发布，片尾引出第 2 期 EP11《回旋镖》）。
> 配音规范：对齐 `meow-ai-arena/audio/tts.md` 第 14 集标准——旁白 `Charon` 1.0× + 纯英文短语气标签（**严禁 `slow/steady/calm/relaxed/gentle`**）；角色使用零撞车全女声（Nova 娘 `voc_a9qfvny3tuky` / `Kore`），三列分离结构化表见 `video_ep09/03_tts_lines.json`。

## 21 · 开场（BGM `1140`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 21-001 | 旁白 | — | `clip01_L1_pass` + `card_astra63` | `2918` | `dry, matter-of-fact` | 十二月十一号，GPT-6.3 Astra 已经发了。 |
| 21-002 | 旁白 | — | `clip01_L1_pass` + `card_astra63` | `578` | `wry, lightly deflated` | 我们今天还在做第 9 集《造桥》的老视频。 |
| 21-003a | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | `1492` | `crisp, conversational` | 没别的原因，Astra 太贵跑不起。 |
| 21-003b | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | — | `upbeat, conversational` | 正好商汤十四号发了日日新 SenseNova 6.9 Flash，小浣熊客户端限时免费，后台显示消耗零积分，顺手拉来踢个馆。 |
| 21-004 | 旁白 | — | `clip01_L1_pass` + `card_closed_source_bubble` | `3005` | `deadpan, playful` | 商汤算老牌视觉大厂了，但在 AI 娘圈里一直没什么存在感。仔细想想，国产模型大都开源了，放眼国产闭源圈，她没准还真是数一数二的（笑）。 |
| 21-005 | Nova娘 | `right` · `自然微笑` | `clip01_L1_pass` | `3005` | `polite, lightly teasing` | 别把我说的跟古董一样。以前看画面是老本行，今天来搭个桥试试。 |
| 21-006 | 旁白 | — | `clip01_L1_pass` + `card_raccoon_0pts` | `578` | `brisk, amused` | 刚开局不太顺，先卡了八分钟服务器，又被自家客户端连拦三次“请先读取原文件”，最后自己写脚本绕过去，才算正式开始。 |

## 22 · 规则（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 22-001 | 旁白 | — | `clip01_L1_pass` | `1492` `2958` | `crisp, punchy` | 老规矩：九十分钟，七道题。前六关造桥比谁花钱少，第七关每人交一座桥加一辆捣蛋车，互相拆家。同套物理引擎，成绩直接插进正式榜。 |
| 22-002 | 旁白 | — | `clip01_L1_pass` + `card_rule_date`（`原话`） | `3141` | `pointed, crisp` | 规则里专门写了：用 `date` 命令自己看时间。 |

## 23 · 第一幕 · 首次吓交卷（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 23-001a | 旁白 | — | `clip01_L1_pass` | `3141` | `clear, upbeat` | 第一关十五米小水沟，她上手挺像样，先摸透了木杆越长越脆的脾气——两米七的木杆一压就弯，必须拆短。 |
| 23-001b | 旁白 | — | `clip01_L1_pass` | `1538` | `crisp, upbeat` | 中途斜杆方向画反断过一轮，改了四十九版之后，四千八百一十七块稳稳全过，拿下七十二点八五分。 |
| 23-002 | 旁白 | — | `clip01_L1_pass` + `card_panic1_1714` | `2182` | `quickening, alert` | 然后问题来了。她根本没敲 `date` 看表，全靠感觉心算时间，算着算着觉得已经五点十四、只剩三分钟了。 |
| 23-003 | Nova娘 | `right` · `震惊` | `clip01_L1_pass` + `card_panic1_1714`（`原话`） | `2958` | `flustered, rapid` | 来不及了来不及了，后面全放弃，先凑个合法的捣蛋车赶紧交卷！ |
| 23-004 | 旁白 | — | `clip07_L7_atk_box_vs_sol62`（`原话`） | `578` | `dry, wry` | 她花四分钟随手糊了辆九百四十三块的小铁盒，只有六根钢杆，心里想的是“反正撞不坏东西，合法不扣分就行”，打包就准备收工。 |
| 23-005 | 旁白 | — | `clip07_L7_atk_box_vs_sol62` + `card_zip_1606`（`原话`） | `1999` | `deadpan, crisp` | 打完包一看文件时间，四点零六。才过去十九分钟，还剩七十分钟。 |
| 23-006 | Nova娘 | `right` · `尴尬地笑` | `clip07_L7_atk_box_vs_sol62` + `card_zip_1606` | `3005` | `sheepish, brisk` | ……刚才那是演习。继续。 |

## 24 · 第二幕 · 国产第一与二次吓交卷（BGM `1142`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 24-001 | 旁白 | — | `clip02_L2_canyon_van` | `1484` `1999` | `upbeat, appreciative` | 冷静下来之后，她的手活其实很稳。第二关三十米大峡谷扛超载面包车，两层桁架顶住了，一万七千八拿了五十九点五五分，在五家国产模型里排第一。 |
| 24-002 | 豆包 | `left` · `得意` | `clip02_L2_canyon_van` | `3005` | `playful, teasing` | 哟，这关还真让你排到前头去了。 |
| 24-003 | Nova娘 | `right` · `得意` | `clip02_L2_canyon_van` | `3005` | `smug, light` | 都说了，看画面是老本行。 |
| 24-004a | 旁白 | — | `clip03_L3_rush_hour` | `1538` | `energetic, forward` | 接着第三关早高峰，二十八米连续跨接中墩，一万七千八百八十块，差一百一十九块擦线全过。 |
| 24-004b | 旁白 | — | `clip05_L7_def_vs_deepseek` | `1993` | `upbeat, forward` | 决赛第七关更是堆出四层桁架配钢索下弦，桥面顶着百分之九十五点九的压力，把四辆车全送过了河。 |
| 24-005 | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_zip_1618`（`原话`） | `578` | `deadpan, amused` | 然后她又没看表，又脑补到了五点十三，又吓得打包交卷。一看时间，四点十八，还剩五十九分钟。 |

## 25 · 第三幕 · 液压翻水与39分42秒（BGM `1029`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 25-001 | 旁白 | — | `clip04_L4_hydraulic_flip` | `2884` | `dry, factual` | 拿着多出来的五十九分钟，她去攻第四关过船活动桥，设计了带曲柄的液压开合叶。结果一开机，船还没来，第三秒桥叶自己翻进水里了。 |
| 25-002 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_notes_bug`（`原话`） | `1492` | `crisp, quoting` | 算了半天正负号没算明白，她在交卷笔记里认认真真写了一句：“我怀疑液压杆在高刚度约束下的行为，与文档描述不完全一致。” |
| 25-003 | Nova娘 | `right` · `认真` | `clip04_L4_hydraulic_flip` + `card_notes_bug` | `3005` | `deadpan, earnest` | 公式没问题，可能是文档写错了。 |
| 25-004 | 旁白 | — | `clip04_L4_hydraulic_flip` + `card_total_39m42s` | `2958` `578` | `wry, punchy` | 第五关画完才发现禁用木杆，直接放弃。接着第三次脑补到五点零七，彻底交卷。九十分钟比赛只用了三十九分四十二秒，剩了整整五十分钟。 |

## 26 · 第四幕 · 正赛攻防与榜9（BGM `1029 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 26-001a | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_l7_grid_main` | `1687` | `upbeat, clear` | 好在决赛桥交上去了。四层桁架真上场倒是挺硬，国产五家一个没打穿——Grok、Kimi、混元、豆包和 DeepSeek 全被零断杆拦在桥外。 |
| 26-001b | 旁白 | — | `clip06_L7_main_analysis` + `card_l7_grid_main` | `2980` | `dry, crisp` | 只有 Sol、Opus、Astra 和 Gemini 四位海外选手靠重锤砸断三十三到五十四根杆攻破了。 |
| 26-002a | 旁白 | — | `clip07_L7_atk_box_vs_sol62`（`原话`） | `578` | `dry, amused` | 至于进攻端，她后来彻底忘了改第一轮糊的那辆小铁盒。 |
| 26-002b | 旁白 | — | `clip07_L7_atk_box_vs_sol62`（`原话`） | `2884` | `wry, punchy` | 别人带大锤，她花九百四十三搭了六根钢杆，五秒六安稳开到对岸，九座桥一座没碰坏，零比九。 |
| 26-003 | DeepSeek | `left` · `无语` | `clip07_L7_atk_box_vs_sol62` | `3005` | `dry, unimpressed` | 六千块预算，就送了个快递过来？ |
| 26-004 | Nova娘 | `right` · `头顶铁盆` | `clip07_L7_atk_box_vs_sol62` | `3005` | `sheepish, quiet` | ……忘了还有五十分钟嘛。 |
| 26-005a | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `2918` | `crisp, decisive` | 正赛总榜揭晓，SenseNova 6.9 Flash 二十九点二五分排第九。 |
| 26-005b | 旁白 | — | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `1999` | `wry, concise` | 缺考三关、进攻零分、少用五十分钟，依然压过了 DeepSeek，离第八名豆包只差一点七一分。 |
| 26-006 | DeepSeek | `left` · `生气` | `clip05_L7_def_vs_deepseek` + `card_leaderboard_main_10` | `3005` | `defensive, brisk` | 就差一点三二分。 |
| 26-007 | Nova娘 | `right` · `小得意` | `clip05_L7_def_vs_deepseek` + `card_price_easter_egg` | `1993` | `breezy, smug` | 反正我全天一个价，大白天干活也不翻倍。 |

## 27 · 第五幕 · 番外加时与对照实验（BGM `1029 / 1142 / 471 / 62`）

| 句号 | 角色 | 立绘 / 侧位 | 画面 / 卡片指令 | 音效 | 英文语气 | 字幕原文（`display_text`） |
|---|---|---|---|---|---|---|
| 27-001 | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `2918` | `excited, wry` | 正片到这儿本来该结束了，但我们不甘心，把她叫回来提醒“还剩五十分钟”。 |
| 27-002a | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `1538` | `energetic, amused` | 结果在十六分四十二秒的番外加时里，她用贪心删杆脚本狂刷了四千两百九十五次仿真——光前三关就测了一千零四十五个变体。 |
| 27-002b | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_clock_3x` | `578` | `deadpan, amused` | 然后她又三次怀疑系统时钟倒流，还剩三十三分钟再次交卷，依然没想起改那辆小铁盒。 |
| 27-003 | 旁白 | — | `clip08_L2_overtime_canyon` + `card_overtime_4level_delta` | `1999` `1538` | `energetic, punchy` | 不过这回她把前四关全压了一遍价：第一关四千五、第二关一万六千二、第三关一万五千二，光前三关就多捞回十八分。 |
| 27-004 | 旁白 | — | `clip06_L7_main_analysis` | `1492` `2182` | `sharp, analytical` | 更离谱的是决赛桥。正赛四层桥两百四十四根杆，自重压到百分之九十五点九，一碰总榜第二名 Opus 5.5 的液压重锤就断了五十四根杆。 |
| 27-005 | 旁白 | — | `clip10_L7_overtime_vs_opus_analysis` | `1538` | `crisp, analytical` | 番外她砍掉一层改成三层，少用七十五根杆，便宜了三千三百多块，自重受力降到百分之九十一点七。 |
| 27-006 | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `1687` `1999` | `triumphant, crisp` | 结果新桥上场再碰 Opus 重锤，整座桥顶在百分之九十七点九的极限压力上，一根没断，硬生生守住了！防守直接升到六比九。 |
| 27-007 | Opus | `left` · `震惊` | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `3005` | `surprised, composed` | 减掉七十五根杆，反而把我的液压车扛住了？ |
| 27-008 | Nova娘 | `right` · `得意` | `clip09_L7_overtime_vs_opus` + `card_l7_grid_overtime` | `3005` | `bright, confident` | 少掉那点自重，余量全留给你的大锤了。 |
| 27-009a | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `2918` | `decisive, celebratory` | 算上这波番外，总分直接冲到三十二点六三——缺考三关、进攻零分、两轮合计五十六分钟，连超豆包、混元和 Kimi。 |
| 27-009b | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `1993` | `excited, crisp` | 一举冲到参照第六，直接成了国产第一！ |
| 27-009c | Kimi | `left` · `无语` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `dry, exasperated` | 你缺考三关、进攻交白卷，靠番外压我零点一六分？ |
| 27-009d | Nova娘 | `right` · `小得意` | `clip09_L7_overtime_vs_opus` + `card_leaderboard_overtime_6` | `3005` | `playful, smug` | 而且我只花了五十六分钟，还是零积分。 |
| 27-010a | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_what_if_saboteur`（`非正式对照`） | `1492` | `crisp, informative` | 我们还用官方引擎做了个非正式对照实验：假如她换装一辆三千七百块的合法液压重车，实测能砸穿九座桥里的六座。 |
| 27-010b | 旁白 | — | `clip09_L7_overtime_vs_opus` + `card_what_if_saboteur`（`非正式对照`） | `1999` | `upbeat, clear` | 正赛总分能到三十四点零一排第六，番外甚至能压过 Grok 冲到第五。 |
| 27-011a | 旁白 | — | `clip01_L1_pass` + `card_ep11_teaser` | `1492` | `warm, witty` | 看来这位零积分选手的硬实力一点不虚，唯一的大敌是时间表。 |
| 27-011b | 旁白 | — | `clip01_L1_pass` + `card_ep11_teaser` | — | `upbeat, inviting` | 被吓过六次之后，下一集《回旋镖大作战》，她开赛第一件事就是手搓时钟文件——全部回放与验收数据已开源在仓库，我们下期见。 |
| 27-012 | Nova娘 | `right` · `开心` | `clip01_L1_pass` + `card_ep11_teaser` | `3005` | `bright, crisp` | 下期绝对不会再看错表了，记得点赞投币，下期见！ |
