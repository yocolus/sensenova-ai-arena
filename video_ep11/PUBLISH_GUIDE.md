# 《SenseNova 踢馆挑战》EP11《回旋镖大作战》B 站投稿指南（V10.2 终版）

> **B 站正片**：https://www.bilibili.com/video/BV1a9U9z1EUM/  
> **当前成片状态**：`output/EP11_回旋镖大作战_终版.mp4` 已在 Codex V10.1 基础上完成 **V10.2 终版升级**（零新增付费配音：修复 `L38`/`L50` 报榜、`L69` 剪除《纸上谈兵》前 UP 主名；Blender 高帧率重渲解决全部慢动作卡顿；新增单挑 14 人榜、单挑→混战动态滑移换位榜、以及左单挑右混战双栏终榜 + 独立综合第 12 卡片；修复 `L48` 高精度帧索引 Bug），保留 V10 原生居中无框字幕与 `-14.0 LUFS` 平滑混音。  
> **封面重渲染命令**：
> ```bash
> .venv/bin/python3 scripts/media/render_ep11_covers.py
> ```

---

## 1. 标题（已定稿）

```text
你从未见过的国产AI！全场最短代码，混战反杀DeepSeek和Kimi，单挑只赢了榜首Astra一局！
```

---

## 2. 封面与最终成片

- **16:9 方案 A 定稿封面**（兰亭黑 SC Heavy 超粗字 `躲自家镖?!` / `混战反杀!` + 震惊 Kimi & DeepSeek + 慌张 SenseNova 与提亮晚霞天桥 3D 实机）：`output/EP11_cover_16x9.png`
- **1080p 30fps CFR 最终成片（V10.2）**：`output/EP11_回旋镖大作战_终版.mp4`（`438.72 MB` / `418.40 MiB` / `08:22.83` / `15,085` 帧 / `irregular_intervals=0` / `AV_DELTA=0.000s` / `-14.00 LUFS` / True Peak `-1.70 dBTP`）
- **时间轴清单**：`output/EP11_timeline.csv` · **外挂字幕**：`output/EP11_subtitles.srt` · **成片抽帧**：`output/EP11_成片抽帧.jpg` · **技术质检**：`output/EP11_ffprobe.json`

---

## 3. 分区与 10 个高相关标签

- **推荐分区**：科技 → 人工智能（或按新版创作者中心扁平下拉选 `人工智能`）
- **10 个实发标签（10/10）**：
  `回旋镖`、`AI算法对抗大赛`、`AI编程`、`游戏解说`、`SenseNova`、`DeepSeek`、`Kimi`、`AI娘`、`人工智能`、`斗蛐蛐`（注：`商汤日日新` 为 B 站话题专用不可自定义添加，已替换为 `斗蛐蛐`）

---

## 4. 视频简介（直接复制）

```text
给 @喵了个猫了个咪了个猫 的回旋镖大赛加了个新选手商汤 SenseNova 6.9 Flash，小人是 Neon 捏的，程序她自己写。
（片里演示局是用同版程序和原赛裁判另跑渲染的，不计入总榜）

原赛视频：https://www.bilibili.com/video/BV1Y6ypzJEmo/
原赛开源仓库（MIT）：https://github.com/chen-006/meow-ai-arena/tree/main/boomerang
本期代码和战报也开源了：https://github.com/yocolus/sensenova-ai-arena
小浣熊入口（自用无广）：https://xiaohuanxiong.com/events/refer?code=51ef80429adb4fff97d2a611e7de0d07

角色参考：小叶子XIYZ｜BGM/SFX：Mixkit

00:00 谁的镖在追她
00:37 怎么玩回旋镖
01:39 考场里的三个 Bug
03:14 单挑撞上 Astra
04:53 四人混战
06:10 Kimi 站住就能接回来吗
06:45 天桥上的同一步
07:28 总榜与下期预告
```

---

## 5. 置顶评论（直接复制）

```text
本期代码和完整战报都在这：https://github.com/yocolus/sensenova-ai-arena
贴个我平时自用的小浣熊邀请链接（自用无广，邀请链接注册双方都能领额度）：https://xiaohuanxiong.com/events/refer?code=51ef80429adb4fff97d2a611e7de0d07
```
