# 客串 AI 娘立绘与表情差分署名说明（MIT License）

本目录下的客串角色透明底表情差分均自动同步自开源仓库 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（MIT License）：

- **角色形象设计参考**：小叶子XIYZ（B 站）
- **美术和制作**：喵了个猫了个咪了个猫
- **规范声明**（源自原仓 `art/README.md`）：新形象参考自小叶子XIYZ 的设计，由节目组制作。

## 说明

- `DeepSeek/`、`Kimi/`、`Opus/`、`Grok/`、`MiMo/`、`Qwen/` 同步自原仓 `art/v2/expressions/`（已去掉文件名前的 `01_`–`12_` 序号前缀，方便按表情名直接索引）。
- `Astra/`、`Sol/` 同步自原仓 `art/expressions/GPT_大_Astra/` 与 `GPT_小_Sol/`。
- **关于豆包**：原仓 `art/` 未收录豆包表情包；如需在视频中展示豆包立绘，可将透明底 PNG（如 `得意.png`、`流口水.png`、`委屈.png`、`常态.png`）放入 `art/guest_expressions/豆包/`。若未提供，自动化粗剪管线会自动渲染橙色角色徽章占位，不影响流水线运行。
