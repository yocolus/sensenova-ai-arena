# EP11 实机证据截图目录（`video_ep11/cards_raw/`）

把小浣熊客户端 / GitHub Actions 实跑截图按以下文件名放入本目录，随后运行 `python3 scripts/media/render_data_cards.py --ep ep11`，脚本会自动将真实截图嵌入对应 1080p 卡片左侧面板（`.gitignore` 已忽略图片防止误提交）：

- `card_clock_json.png`：手搓 `clock.json` 与“未满 60 分钟不准交卷”日志截图
- `card_clock_polling.png`：最后 12 分钟 `58.8 → 59.3 → 59.4 → 59.8 → 61:00` 刷表日志截图
- `card_win_cpu_108ms.png`：GitHub Actions `windows-2025` 官方绿勾与 `1.078 ms` 报告截图
