# Nova 娘（SenseNova）《AI 算法对抗大赛》项目交接文档

更新日期：2026-12-17

## 一、项目目标

复刻 B 站 UP 主“喵了个猫了个咪了个猫”的《AI 算法对抗大赛》系列，以**商汤日日新（SenseNova 6.9 Flash / SenseNova Flash Lite）**作为踢馆选手参赛（商汤小浣熊仅为运行客户端之一，不与角色本体强绑定），完成以下四件事：

1. 生成符合原版 ZipZipPipe 画风、零撞设的**Nova 娘（SenseNova）** AI 娘立绘（含大小双体型）。
2. 在沙盒内使用官方仓库裁判脚本完成同口径客观验收。
3. 按原版多角色视频风格编写口语化脚本（彻底去掉刻板理工术语，自然说人话）。
4. 推进第二期后台参赛（优先选新、播放高且环境可跑通的集数）。

## 二、当前进度总览

- **发布排期与唯一真源规范**：见 [`PROJECT_SPEC.md`](PROJECT_SPEC.md)（第 1 期 EP09《造桥》→ 第 2 期 EP11《回旋镖》→ 第 3 期规划 EP14《电梯埋雷》第二阶段）。
- **第 9 集《造桥》（`bridge/`）**：已完成选手包打包、正赛实跑回传（**39 分 42 秒 · 0 积分**，总分 **29.25 / 第 9**，L4 3 版 3 秒翻水未交、L5–L6 弃考）及 **番外加时版**（`sensenova_overtime/`，再跑 **16 分 42 秒**，压低 4 关造价并以 3 层桥 97.9% 受压零断杆挡住 Claude Opus 5.5，守住 6/9、总分 **32.63 / 参照第 6 · 国产第 1**）。
- **第 11 集《回旋镖》（`boomerang/`）**：已完成 **61 分 00 秒 · 0 积分** 实跑与 Windows 官方 `arena.exe` 416 局验收（**298 行全榜最短**，单步最高 **1.08 ms**、0 超时、实力值 **-102.5 / 第 12**、双杀 Kimi）。
- **Nova 娘（SenseNova）设定**：定稿基准立绘、16 张透明底 768×768 表情差分与 607 体素小人已归档于 `art/sensenova-chan/`（完整对齐 `meow-ai-arena/art` 规格）。
- **下一集筛选**：第 14 集《电梯埋雷》第二阶段（找雷 + 写干净版）纯 Python 原生兼容沙盒，规划为第 3 期。

## 三、Nova 娘（SenseNova）人设卡（不含台词示范）

### 一句话定位
白大褂披得挺唬人、开口全是实在大白话的“强迫症老牌视觉系学姐”。

### 命名及定位边界
- **角色本体**：代表 **商汤日日新（SenseNova）大模型**本身，正式俗称 **Nova 娘**（全称 SenseNova，官方中文品牌名商汤日日新）。
- **模型与客户端拆分**：**商汤小浣熊**仅为官方客户端/工具之一，参赛署名统一按原版榜单规范拆开标注（如 `SenseNova 6.9 Flash · 商汤小浣熊` 或 `SenseNova 6.9 Flash · OpenCode`），不再把模型直接叫成“小浣熊”。
- **人设元素由来**：发间红色 `∞` 发卡取自商汤公司 Logo，腰间方块挂坠对应大模型产品日日新（SenseNova）的 Logo；领带、袖口、挑染和短靴统一采用公司主题色红；圆绒浣熊耳和环纹大尾巴呼应自家办公软件“小浣熊办公”；穿搭用校园风白衬衫背带裤内搭叠科研白大褂，兼顾公司主打的年轻感与科研底子。

### 双体型分工
- **大体型（SenseNova 6.9 Flash · 已定稿）**：以 `参考图/定稿基准_日日新小浣熊娘v2.webp` 为唯一基准——红瞳自信元气露齿笑、深梅紫渐变绯红长发配单缕红挑染、头顶呆毛、圆绒耳尾，敞穿纯白实验大褂（绯红挽袖口），内搭白衬衫与绯红松领带、深紫高腰背带短裤。
- **娇小体型（SenseNova Flash Lite · 待出图）**：延续同一张脸与红紫白配色，比例收束至约 5.5～6 头身，白大褂略宽大挽起袖口，负责在旁边拆台、吐槽和算账。

### 视觉规范（以定稿图为准）
- **画风基准**：严格对齐仓库 `ai-chan-sheets/` 中的 ZipZipPipe（胖次狐）原版立绘——极细深色线稿、通透赛璐璐上色、蓬松飘逸发丝、纯白底 9:16 竖构图。
- **主配色**：纯白 + 商汤绯红 + 日日新深科技紫（现有 19 位 AI 娘中无人占用红紫配色）。
- **核心识别符号**：
  1. 深梅紫渐变绯红长发、左侧绯红挑染、头顶呆毛，配圆绒兽耳及环纹大尾巴。
  2. 发间红金 `∞` 无限符号发卡。
  3. 左上角浮空粉紫发光 AI 视觉识别框 `[ ]` + 右手（画面右侧）取景框手势，左手轻提大褂衣摆。
  4. 敞穿纯白实验大褂（绯红挽袖口）+ 荷叶肩白衬衫 + 绯红金边松领带 + 深紫高腰背带短裤（腰间像素方块吊坠）。
  5. 不对称袜款（一侧白底红紫环纹中筒袜，一侧透黑过膝袜配红蝴蝶结）+ 绯红系带短靴。
- **明确禁用元素**：
  - 禁用欧式巴洛克金线刺绣、紧身胸衣和繁琐碎链子。
  - 禁用运动冲锋衣、网球百褶裙和厚底运动鞋。
  - 手里不抱吉祥物玩偶，保留左上浮空取景框和右下大尾的对角平衡构图。

### 性格核心
- **眼神毒，只说人话**：商汤计算机视觉老本行出身，扫一眼就能看出结构问题，但绝不掉书袋背公式，全部用生活直觉表达。
- **像素级强迫症（但总不看表）**：老牌视觉系出身，图纸或代码差一点都看着别扭（第 9 集正赛 L1 尝试 49 版），但因为全程不敲 `date` 看表，先后三次脑补快超时，实际仅用 **39 分 42 秒**就提前 50 分钟交卷导致 L4–L6 缺考；番外加时提醒后又在 16 分 42 秒里三次怀疑系统时钟倒流；第 11 集则反过来手搓 `clock.json` 死守 60 分钟，最后 12 分钟狂刷加测卡点交卷。
- **嘴硬心软守法户**：L7 攻防阶段不忍心砸别人桥，仅放了 6 根钢杆小铁盒并备注“不破坏结构”。
- **实诚不坑钱**：全天一口价，反感白天高峰期翻倍涨价的套路。

### 语言规则
- 禁用词汇：屈曲系数、Pratt 斜杆、桁架拓扑、帕累托最优、临界载荷等教科书术语。
- 风格要求：短句、接地气、自然口语、轻微嘴硬或不好意思，大姐负责认真干活找理由，妹妹负责在旁补刀拆台。

### 群像关系
- **对 DeepSeek（大肥鱼）**：同为国产平价阵营，一个偏摸鱼、一个爱死磕；价格上会拿“全天一口价不涨价”暗暗比较。
- **对 豆包**：第 9 集 L2 国产第一反超，总榜仅差 1.71 分惜败，属于后续最想赢回来的对手。
- **对 GPT / Claude**：承认对方实力并虚心观察，遇到对方拆桥太狠时也会小声嘀咕。

## 四、待出图提示词（生图额度恢复后直接使用）

参考图建议：`GLM_大.png`、`Claude_大_Opus.png`、`Gemini_大.png`（仅用于锁定 ZipZipPipe 线稿与上色精度）。

### 方案 A · Flash 大体型（红莉栖气质 · 松领带白大褂）
```text
ZipZipPipe anime illustration art style, ultra-fine crisp dark lineart, luminous clean cel-shading, airy flowing hair, pure solid white background, full-body standing portrait, 9:16.
Original SenseTime Raccoon-Girl AI character in Crimson Red, Deep Royal Violet, Crisp White.
Face: refined sharp slightly upturned crimson-amber eyes, subtle dark-plum winged eyeliner, composed proud slightly tsundere expression with faint blush and brows gently drawn in focus, sleek parted bangs with one vivid crimson streak.
Hair/Features: long silky deep plum-violet hair fading to crimson tips, fluffy round raccoon ears (charcoal with white rims), big striped raccoon tail.
Outfit: tailored knee-length pure-white open lab coat with crimson-to-violet inner lining, rolled cuffs, minimalist silver-crimson ID badge; crisp white button-up shirt with a slightly LOOSELY knotted slender crimson necktie; high-waisted deep royal-violet pleated skirt; sheer dark-plum thigh-high stockings; dark-crimson lace-up heeled ankle boots.
Motifs (clean, minimal): crimson-white "S" geometric hairclip, slim translucent crimson optical visor tucked near temple (not covering eyes), two subtle glowing red-violet AI camera-detection brackets ([ ]) floating upper-left.
Pose: one arm casually holding coat edge near waist, other hand lightly adjusting her loose tie or framing check gesture. Zero clutter, no text, no watermark.
```

### 方案 B · Flash Lite 娇小体型（真帆气质 · 宽大白大褂）
```text
ZipZipPipe anime illustration art style, ultra-fine crisp dark lineart, luminous clean cel-shading, expressive anime eyes, pure solid white background, full-body standing portrait, 9:16.
Original SenseTime Raccoon-Girl AI character, compact agile 5.5-to-6-head-tall petite senpai proportions, Crimson Red, Deep Royal Violet, Crisp White.
Face: unforgettable sharp slightly half-lidded bright ruby-gold eyes, subtle dark-plum under-eyeliner, tiny beauty mark under left eye, sly teasing smirk, tousled asymmetric bangs with one crimson streak.
Hair/Features: voluminous mid-long wavy deep plum-violet hair fading to crimson tips, expressive fluffy round raccoon ears, plump striped raccoon tail.
Outfit: slightly OVERSIZED pure-white open lab coat reaching mid-thigh with crimson-violet inner lining, sleeves folded up to mid-forearm, minimalist ID badge; neat deep-violet knit vest over crisp white shirt with loose crimson necktie; charcoal-violet pleated mini skirt; crisp white knee-high socks with double crimson-violet raccoon stripes; polished dark-crimson chunky lace-up ankle boots.
Motifs (clean, minimal): crimson-white "S" geometric hairclip, slim translucent crimson optical visor pushed onto side bangs, two subtle glowing red-violet AI viewfinder brackets ([ ]) floating upper-left.
Pose: spirited slightly leaning stance, one hand tucked deep in coat pocket, other hand gesturing lightly upward. Zero clutter, no text, no watermark.
```

## 五、第 9 集《造桥》官方验收成绩明细

| 项目 | 状态 | 成本 / 参考 | 得分 | 备注 |
|---|---|---:|---:|---|
| L1 | 通过（3/3） | 4817.80 / 3509.84 | 72.85 | 尝试 49 版设计 |
| L2 | 通过（2/2） | 17827.66 / 10616.73 | 59.55 | 国产 5 模型第 1 名，尝试 12 版 |
| L3 | 通过（3/3） | 17880.55 / 预算 18000（参考 7967.26） | 44.56 | 低于预算 119.45，尝试 10 版 |
| L4–L6 | 未交 | — | 0.00 | L4 尝试 3 版未提交 |
| 闯关分 | — | — | **29.49** | — |
| L7 攻防分 | 有效 | 守住 5/9，砸中 0/9 | **27.78** | 守住 Grok 4.7、Kimi K3.1 Pro、腾讯混元 Hy4、豆包 Seed Evolving、DeepSeek V4.1 Flash；被 GPT-6.2 Sol、Claude Opus 5.5、GPT-6 Astra、Gemini 4 Argon 攻破 |
| 总分 | — | — | **29.25** | 排第 9/10 名，高于 DeepSeek V4.1 Flash（27.93），落后豆包 Seed Evolving（30.96）共 1.71 分 |

## 六、公开定价基准（2026 年 12 月核验）

- **SenseNova 6.9 Flash**（2026-12-14 发布）：全天候统一 ¥1/M 输入、¥4/M 输出、¥0.1/M 缓存命中；Token Plan 公开测试免费。
  - OpenAI 兼容接口：`https://token.sensenova.cn/v1` 或 `https://token.sensenova.ai/v1`
  - Anthropic 兼容接口：`https://token.sensenova.cn`（不带 `/v1`）
- **DeepSeek V4.1 Flash**：错峰定价。低谷约 ¥1/M 输入、¥4/M 输出；高峰期（北京时间周一至周五 09:00–12:00 及 14:00–18:00，不含法定节假日）翻倍至约 ¥2/M 输入、¥8/M 输出。

## 七、后续集数筛选结论

- **第 14 集《电梯埋雷》（`elevator/`）**：最新一期，纯 Python 3.9+ 标准库，商汤小浣熊 Linux 沙盒原生可跑。建议优先跑**第二阶段（找雷 + 写干净版，75 分钟）**，因为原版 8 份匿名屎山、35 颗真雷和 120 个隐藏写字楼场景全在仓库里，可 100% 同口径客观排名“找雷大王”和“性能王”（第一阶段埋雷因原版 8 模型不会回来拆雷，无法同口径排正式名次）。
- **第 6 集《坦克大战》（`tank/`）**：Linux 原生可跑，14 模型 1v1 弹道走位直观，视觉观感好；选手包已打包就绪。
- **第 2 集《炸弹人》/ 第 3 集《夺旗》**：Linux 可跑，多阵营同屏混战热闹。
- **第 10 集《纸上谈兵》（`battle/`）/ 第 11 集《回旋镖》（`boomerang/`）**：视觉效果最炸裂，但本地引擎依赖 Windows 编译；若在 Windows 电脑上通过 SenseNova Token Plan 接入工具即可运行。
- **第 13 集《训练 AI 踢足球》**：需 Google Cloud TPU v5e-1，暂不适合小浣熊沙盒。

## 八、现有已生成文件清单（保留在云端工作区）

- **选手包、评测包**：
  - `bridge_contestant_pack.zip`（第 9 集选手包，78 KB）
  - `sensenova_eval_and_replays.zip`（第 9 集官方验收报告 + 5 份离线 HTML 回放，439 KB）
  - `sensenova_evaluation_report.json`（第 9 集完整评测 JSON，7.0 KB）
  - `tank_contestant_pack.zip`（第 6 集选手包，159 KB）
  - 第 14 集第二阶段目录已生成于 `meow-ai-arena/elevator/workspace/_pack/第二阶段/`，已完成零泄露校验，待压缩交付。
- **同框对比大图**：
  - `ai_chan_lineup_comparison.png`（v1 燕尾红紫礼装 6 人对比图）
  - `ai_chan_lineup_v2.png`（v2 精简红紫科技短夹克 6 人对比图）
- **历史草图版本**：共 17 张，关键里程碑为：
  - `watermarked_img_13152766965936017042.jpg`（去吉祥物、对角平衡构图）
  - `watermarked_img_8921316870148972213.jpg`（飘逸长摆白大褂基准）
  - `watermarked_img_8370428243503928523.jpg`（机灵小虎牙泪痣脸）
  - `watermarked_img_2337161313891888466.jpg`（清冷红金眼脸）

## 九、下一步待办

1. 生图额度恢复或本地生图工具就绪后，按第四节提示词生成 **Flash（红莉栖气质）** 与 **Flash Lite（真帆气质）** 终稿立绘，再补齐表情差分与群像最终对比图。
2. 打包并交付第 14 集《电梯埋雷》第二阶段选手包（`elevator_stage2_contestant_pack.zip`）与对应提示词，放后台运行。
3. 参照本交接文档中的人设卡（说人话、无术语），重写第 9 集《造桥》视频稿。
4. 编写 `bridge/renderer/` 的 `剪辑表.json` 用于第 9 集 3D 渲染出片。
5. 如手头有 Windows 电脑，可评估接入 SenseNova API 跑第 10 集《纸上谈兵》或第 11 集《回旋镖》。

## 十、协作约定

- 默认中文沟通，结论先行，简洁自然，禁用套话和职场/AI 黑话。
- 标题、小节及加粗引导语尽量避免“XX与XX”句式；不使用水平分割线。
- 严禁在公开稿件或外部素材中包含商汤内部客户名、内部项目代号或未发布模型编号，仅使用公开的 SenseNova 6.9 Flash / 商汤小浣熊信息。
- 开源仓库参考：
  - `https://github.com/chen-006/meow-ai-arena`
  - `https://github.com/lmy414/ai-chan-sheets`
  - 第 14 集视频：`https://www.bilibili.com/video/BV1HWCtzkEzD`
