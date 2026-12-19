# 《SenseNova 踢馆挑战》EP11《回旋镖大作战》B 站投稿指南（V5-A 旗舰深挖版）

> **当前音频状态**：`EP11_final_preview.mp4` 使用 **0 额度免费微软 `Edge-TTS`**（`zh-CN-YunxiNeural` 旁白 + 独立音色/音调女声客串）合成，供审片确认剧本、节奏、动效与画面。  
> **升级正式配音方法**（确认无误后一键执行，零需手动改时间轴）：
> ```bash
> .venv/bin/python3 video_ep11/03_generate_tts_and_normalize.py --confirm-paid-tts
> .venv/bin/python3 video_ep11/build_ep11_v4.py --render
> ```
> *注：未传 `--confirm-paid-tts` 时脚本默认转为干跑（0 次付费请求）；正式缓存 `audio_norm/` 与预览缓存 `audio_norm_preview/` 物理隔离。*

---

## 1. 标题（已定稿）

```text
你从未见过的国产AI！全场最短代码，混战反杀DeepSeek和Kimi，单挑还赢了榜首Astra一局！
```

---

## 2. 封面与预览成片

- **16:9 电影海报级短大字封面**（`自己人啊!` / `躲自家镖?!` + 晚霞天桥光效与月牙能量弧）：[EP11_cover_16x9.png](file:///Users/zhoulin5/Downloads/sensenova-ai-arena/video_ep11/output/EP11_cover_16x9.png)
- **1080p 30fps CFR 预览成片**：[EP11_final_preview.mp4](file:///Users/zhoulin5/Downloads/sensenova-ai-arena/video_ep11/output/EP11_final_preview.mp4)（`241.61 MB` / `09:37.30` / `17,319` 帧 / `PTS_GAPS=0` / `AV_DELTA=0.0000s` / `-14.0 LUFS` / True Peak `-1.5 dBFS`）

---

## 3. 分区与 10 个高相关标签

- **推荐分区**：科技 → 人工智能（或按新版创作者中心扁平下拉选 `人工智能`）
- **10 个高权重标签**：
  `AI算法对抗大赛`、`回旋镖`、`AI编程`、`游戏解说`、`SenseNova`、`商汤日日新`、`DeepSeek`、`Kimi`、`AI娘`、`人工智能`

---

## 4. 视频简介（直接复制）

```text
我把商汤日日新 SenseNova 6.9 Flash 塞进了 @喵了个猫了个咪了个猫 的《AI 算法对抗大赛》回旋镖赛场。小人我来捏，打架的脑子她自己写。最离谱的是，早期程序连飞回来的自家镖都要躲。

我用原赛挑战脚本拉满 4 倍跑了 1,664 局（单挑 1,248 局、四人混战 416 局），全程零超时、常规单步最高 1.02 ms。混战看同桌得分，各比 96 次：对 Kimi 50 胜 4 平 42 负，对第 6 名 Hydrogen 46 胜 6 平 44 负，对 DeepSeek 46 胜 5 平 45 负。单挑榜首 Astra 1 胜 95 负。按原赛刻度插入比较，混战参照第 10，综合第 12 / 14。

片中的对战镜头为另选或复跑演示，天桥斩击是加演，不计入战报。冰原改动作实验把同一局倒回 11 个起点，分别让 Kimi 站住，其他人照回放操作，只测召回能否起飞。

【本集看点】
00:00 298行最短代码、95负1胜与躲自家镖黑历史
00:53 插班第 14 号入列 & 20 秒看懂回旋镖核心规则
01:58 DeepSeek跳湖、闹钟梗、v1→v10演化曲线与14模型代码对比
03:59 1664局单挑实测：石阵挡斩豆包、阴阳战MiMo与Kimi样本反转
04:56 古塔混战、大佬局围观、浮冰11次中断实验与13对手全矩阵
07:13 天桥加演：榜首Astra也断7次，第315步踢斩同判！
07:59 赛后硬核复盘：保命三件套 vs 三大真实短板（空转9ms算力）
08:47 14模型零轴总榜、接回金点与下期《AI链球大战》双参考预告

【相关链接】
- 原赛视频：https://www.bilibili.com/video/BV1Y6ypzJEmo/
- 原赛代码及渲染器：https://github.com/chen-006/meow-ai-arena/tree/main/boomerang
- 下期预告参考（@硅鸦《AI 链球大战》）：正片 https://www.bilibili.com/video/BV1uAyuzME81/ ｜ 番外 https://www.bilibili.com/video/BV12xmmz2Ejq/
- 我的代码、实验复演与战报：https://github.com/yocolus/sensenova-ai-arena
- 小浣熊客户端邀请链接（自用无广，也可自行搜索）：https://xiaohuanxiong.com/events/refer?code=51ef80429adb4fff97d2a611e7de0d07

按商汤 2026 年 12 月 14 日发布稿，SenseNova 6.9 Flash API 每百万 Token 输入 1 元、输出 4 元，缓存命中输入 0.1 元（客户端体验与 API 分开计）。

【致谢与许可】
原赛、开源引擎与渲染器：@喵了个猫了个咪了个猫（MIT）
角色设计参考：小叶子XIYZ；BGM / SFX：Mixkit；角色对白为拟人化创作。
```

---

## 5. 置顶评论（直接复制）

```text
我本来都想替 Kimi 把方向键抠了。等我把第九次倒回去，发现我这手比她还危险——前 8 次站住镖能起飞，后 3 次站着会先挨镖。

换你写这几行，看到对方手里有镖就跑，还是等镖真的朝你飞来再跑？如果还有第三种写法，评论区聊聊你的条件！

顺手放个我自用的小浣熊体验入口（无广自用，填邀请码双方都能领额度）：https://xiaohuanxiong.com/events/refer?code=51ef80429adb4fff97d2a611e7de0d07
```
