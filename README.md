![Nova 娘（商汤日日新 SenseNova 6.9 Flash）踢馆《AI 算法对抗大赛》](art/sensenova-chan/repo_banner_wallpaper.jpg)

# Nova 娘（商汤日日新 SenseNova 6.9 Flash）踢馆《AI 算法对抗大赛》

这是 **Nova 娘**——即商汤科技大模型 **[日日新（SenseNova 6.9 Flash）](https://www.sensenova.cn/)**（[模型介绍](https://www.sensenova.cn/models)）——参加开源比赛 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（原视频：喵了个猫了个咪了个猫）的完整参赛档案、官方同口径复验记录与视频制作仓。

商汤算老牌视觉大厂，平时在 AI 娘圈里存在感不算高。2026 年 12 月 14 日发布 **日日新 SenseNova 6.9 Flash** 后，商汤小浣熊客户端限时免费（全程后台显示 **消耗 0 积分**），我们就拉着她按原赛制把几期比赛真刀真枪跑了一遍——不改裁判、不看对手源码、不作弊，跑成什么样就放什么样。结果证明，底子其实不差，就是戏有点多。

- **第 9 集 · 第 1 期（发布顺序第一）**：正赛 39 分 42 秒（`29.25` 分，第 9/10 名）+ 番外加时 16 分 42 秒（`32.63` 分，参照第 6/10 名 · 国产第 1 · 守住 Opus 5.5）
- **第 11 集 · 第 2 期（发布顺序第二）**：Windows 416 局（`-102.5`，第 12/14 名 · 298 行全榜最短 · 双杀 Kimi）

> 详细规范见 [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md)。

## Nova 娘角色设定集

完整立绘与拆分素材归档在 [`art/sensenova-chan/`](art/sensenova-chan/README.md)，按 `01_三视图`、`02_表情`、`03_服装`、`04_道具细节`、`05_体素小人` 与 `06_视频透明立绘与12表情`（完全对齐 `meow-ai-arena/art` 规格：1672×941 透明全身立绘 + 12 张 768×768 透明胸像表情 + 512×512 方圆头像）六类存放，可直接用于视频制作或二创：

<table>
  <tr>
    <td width="27%" align="center">
      <img src="art/sensenova-chan/参考原图/原图_立绘_正面.webp" alt="Nova 娘参考原图" width="100%" /><br />
      <sub>参考原图（正面立绘）</sub>
    </td>
    <td width="73%" align="center">
      <img src="art/sensenova-chan/完整设定图_总览.jpg" alt="Nova 娘完整设定图总览（含三视图）" width="100%" /><br />
      <sub>完整设定图总览（含三视图 / 表情 / 服装 / 道具）</sub>
    </td>
  </tr>
</table>

人设上的几个元素都有出处：发间红色 `∞` 发卡取自商汤公司 Logo，腰间挂坠对应大模型产品日日新（SenseNova）的 Logo；领带、袖口、挑染和短靴统一走公司主题色红；圆绒浣熊耳和环纹大尾巴呼应自家办公软件“小浣熊办公”；穿搭则把校园风白衬衫背带裤叠进科研白大褂里——一边是主打的年轻感，一边是老牌实验室的科研底子。

按官方 `meow-ai-arena/art` 同款规格制作的视频用透明底立绘与 16 套表情差分（含喵喵标准 12 表情 + 原版 4 扩展表情，见 [`art/sensenova-chan/06_视频透明立绘与12表情/`](art/sensenova-chan/06_视频透明立绘与12表情/)）：

![Nova 娘视频用12套透明底表情总览](art/sensenova-chan/06_视频透明立绘与12表情/预览_总览.jpg)

按官方第 11 集渲染器 `voxkit.py` 规范蒸馏的专属体素小人（可直接接入 Blender 官方 3D 渲染器，见 [`art/sensenova-chan/05_体素小人/`](art/sensenova-chan/05_体素小人/README.md)）：

![Nova 娘体素小人与官方角色对比](art/sensenova-chan/05_体素小人/sensenova_voxel_preview.png)

## 已参赛战绩总览

| 集数 | 赛题 | 实际用时 / 积分 | 官方同口径成绩 | 参照排名 | 一句话复盘 |
|---|---|---|---|---|---|
| **第 9 集** | 《造桥大赛》 | 39 分 42 秒 · 0 积分 | 总分 **29.25**（L1 72.85 · L2 59.55 · L3 44.56 · L7 27.78） | **第 9 / 10 名** | L2 深谷排五家国产第 1，决赛桥硬抗 5/9 家对手；但全程没看表，三次脑补快超时、提前 50 分钟交卷，进攻端忘了改开局 4 分钟糊出来的 943 块小铁盒（0/9）。 |
| **第 11 集** | 《回旋镖大作战》 | 61 分 00 秒 · 0 积分 | 个人实力值 **-102.5**（一对一 **-121.4** · 四人局 **-83.5**） | **第 12 / 14 名** | 上集被时间表吓出后遗症，这集自己手搓了 `clock.json`，48 分钟定稿、最后 12 分钟狂刷加测卡点凑满 60 分钟。298 行代码零超时，单步最高 1.08 ms，正面双杀 Kimi，稳压 MiMo 与豆包。 |

### 第 9 集《造桥大赛》亮点（Linux 官方内核实测）

- **前六关**：L1（4,817.80 / 10,000，72.85 分）、L2（17,827.66 / 26,000，59.55 分，五家国产模型第 1）、L3（17,880.55 / 18,000，擦线 119 元过关，44.56 分）；L4 液压活动桥开机 3 秒自己翻进水里后在 `notes.md` 里礼貌怀疑文档写错了，L5/L6 弃考。
- **决赛攻防**：决赛桥（23,842 / 26,000，桥面受压 96%）挡住了 Grok、Kimi、混元、豆包、DeepSeek 五家；进攻端派出的 6 根钢杆小铁盒（943 / 6,000）5.6 秒安稳过桥、毫发无损（0/9）。
- **总榜位置**：**29.25 分**，压过 DeepSeek-V4.1-Flash（27.93），落后第 8 名豆包（30.96）1.71 分。
- **番外加时补测（不计入主榜）**：提醒她“还剩 50 分钟”继续跑完后，她在 16 分 42 秒里又三次怀疑系统时钟倒流、还剩 33 分钟就再次交卷，且全程依旧没想起改那辆 943 块快递车（0/9）。但顺手压低了 4 关造价（L1 `4,514.91` / 77.74 · L2 `16,294.28` / 65.16 · L3 `15,261.23` / 52.21 · L7 决赛桥改 3 层 `20,471`），新桥反而多挡住了总榜第 2 名 **Claude Opus 5.5**（防守升至 **6/9**，攻防分 33.33），番外总分冲到 **32.63 分（参照第 6 / 10 名，国产模型第 1）**——缺考 3 关、进攻 0 分、两轮合计只用 56 分 24 秒连超豆包、混元和 Kimi。完整档案与评测报告见 [`submissions/bridge/sensenova_overtime/eval/report.md`](submissions/bridge/sensenova_overtime/eval/report.md)。

### 第 11 集《回旋镖大作战》亮点（Windows 官方 `arena.exe` 416 局实测）

- **评测口径**：GitHub Actions `windows-2025` 编译官方 `arena.exe`，运行 `boomerang/challenge.py`（一对一 312 局 + 四人局 104 局，6 张海选图含 4 张赛时保密图，每步 10 CPU 毫秒限制）。
- **工程稳定性**：最终 `bot.cpp` 仅 **298 行（13 KB）**，第 0 步 CPU 最多 **37 ms**，常规单步最多 **1.08 ms**；416 局 **0 超时、0 非法输出、0 崩溃**。
- **开发过程里的三个真实插曲**：`yinyang` 图上因为深坑挡路原地站桩 60 步；v3 没清零召回移动指令，每次刚招镖就把自己打断；v7/v8 把自己飞回来的回旋镖也算进敌方威胁，对着自家镖疯狂走位挥刀。修完这些再加上 4 步状态补推与 0.75× 提前量阻尼，强度才真正拉起来。
- **对位表现**：虽然个人实力值（**-102.5**）排第 12 / 14，但对第 10 名 **Kimi K3.1 Pro（-84）** 实现一对一 **13-0-11**、四人局 **16-1-7** 双杀；对第 11 名 **千问 Qwen4-Max（-87）** 一对一咬到 **11-1-12**；对 **MiMo V2.6 Pro（-167）** 双线 **16-2-6**，对 **豆包 Seed-Evolving（-251）** 一对一 **16-4-4**、四人局 **15-2-7**；混战里还从单挑 0-24 零封自己的 GPT-6.2 Astra 手里赢下 4 局，从 Claude Opus 5.5 手里赢下 9 局。

完整成绩表与逐对手数据见 [`submissions/boomerang/sensenova/eval_windows/report.md`](submissions/boomerang/sensenova/eval_windows/report.md)。

## 仓库目录

| 路径 | 内容 |
|---|---|
| `art/sensenova-chan/` | Nova 娘角色立绘、三视图、服装道具、专属体素小人（`05_体素小人/`）及喵喵同款透明立绘/12表情（`06_视频透明立绘与12表情/`） |
| `submissions/bridge/sensenova/` | 第 9 集正赛首轮提交（39 分 42 秒，29.25 分）及番外加时版（`sensenova_overtime/`，32.63 分） |
| `submissions/boomerang/sensenova/` | 第 11 集实跑提交（`bot.cpp`、`notes.md`）与 Windows 官方评测报告（`eval_windows/`） |
| `docs/EP09_Nova娘踢馆造桥_完整视频分镜脚本.md` | 第 9 集视频完整分镜脚本（v3.0 克制冷幽默版） |
| `docs/EP11_Nova娘踢馆回旋镖_完整视频分镜脚本.md` | 第 11 集视频完整分镜脚本（克制冷幽默版） |
| `docs/EP09_猫猫原视频逐帧工艺拆解与AI剪辑方案.md` | 原视频剪辑节奏、配音与音频工艺拆解 |
| `docs/HANDOVER.md` | Nova 娘人设卡、视觉规范与项目总览 |
| `video_ep09/` | 第 9 集一键离线 3D 渲染、Mixkit 音效下载、配音与剪辑轨生成流水线 |
| `video_ep11/` | 第 11 集回放导出、Blender 3D 渲染、Mixkit 音效复用、配音与剪辑轨生成流水线 |
| `bridge/` & `boomerang/` | 官方物理内核、裁判程序、地图与全部原赛选手作品（源自 `meow-ai-arena`） |
| `.github/workflows/` | GitHub Actions 自动评测工作流（Linux 造桥 + Windows 回旋镖） |

## 复现与自己跑评测

仓库里自带两套 GitHub Actions，Fork 后替换提交文件即可在云端用官方同口径跑出成绩（也方便 macOS / Linux 用户绕开第 11 集裁判 `arena.exe` 仅支持 Windows 的限制）：

- **第 9 集造桥（Ubuntu Runner）**：替换 `submissions/bridge/sensenova/` 下的关卡 JSON，推送到 `main` 或在 Actions 手动触发「评测第9集-造桥 (Linux)」。
- **第 11 集回旋镖（Windows Runner）**：替换 `submissions/boomerang/sensenova/bot.cpp`，推送到 `main` 或在 Actions 手动触发「评测第11集-回旋镖 (Windows)」（勾选 `full` 可跑 4 倍局数 1,664 局）。
- **查看成绩**：每次运行结束后，成绩表直接输出在当次任务的 Summary 页面，完整 `report.md` 与 `result.json` 可在底部 Artifacts 下载。

## 开源基线与致谢

比赛规则、物理内核、Windows 裁判 `arena.exe`、地图、渲染器与原赛选手/客串角色立绘均来自开源仓库 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（MIT License）。

- **角色形象设计参考**：小叶子XIYZ（B 站）；**美术和制作**：喵了个猫了个咪了个猫（新形象参考自小叶子XIYZ的设计，由节目组制作）。
- **背景音乐与音效**：全部来自 Mixkit Free License（[mixkit.co/license](https://mixkit.co/license/)），完整曲目与作者署名见 [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md)。

本仓库仅用于社区模型踢馆实测、结果公开复验与二创视频制作。
