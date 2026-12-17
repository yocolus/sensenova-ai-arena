#!/usr/bin/env python3
"""第 11 集《回旋镖大作战》硬核代码级解剖与统计分析。

产出（位于 analysis/ep11/）：
- leaderboard_14.csv
- matchup_matrix.csv
- code_anatomy_vs_kimi.csv
- REPORT.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent / "ep11"
BOOM_DIR = ROOT / "boomerang"
HAIXUAN_JSON = BOOM_DIR / "results" / "海选成绩.json"
NOVA_RESULT_JSON = ROOT / "submissions" / "boomerang" / "sensenova" / "eval_windows" / "result.json"
NOVA_BOT = ROOT / "submissions" / "boomerang" / "sensenova" / "bot.cpp"

BOT_SOURCE_MAP = {
    "astra": BOOM_DIR / "bots/gpt-6.2-astra/player.cpp",
    "fable": BOOM_DIR / "bots/claude-fable-5.2/player.cpp",
    "opus": BOOM_DIR / "bots/claude-opus-5.5/player.cpp",
    "carbon": BOOM_DIR / "bots/gemini-4-carbon/player.cpp",
    "sol": BOOM_DIR / "bots/gpt-6.2-sol/player.cpp",
    "hydrogen": BOOM_DIR / "bots/gemini-4-hydrogen/player.cpp",
    "grok": BOOM_DIR / "bots/grok-4.7/player.cpp",
    "glm": BOOM_DIR / "bots/glm-5.3/player.cpp",
    "deepseek": BOOM_DIR / "bots/deepseek-v4.1-flash/player.cpp",
    "kimi": BOOM_DIR / "bots/kimi-k3.1-pro/player.cpp",
    "qwen": BOOM_DIR / "bots/qwen4-max/player.cpp",
    "mimo": BOOM_DIR / "bots/mimo-v2.6-pro/player.cpp",
    "doubao": BOOM_DIR / "bots/doubao-seed-evolving/player.cpp",
}

DISPLAY_MAP = {
    "astra": "GPT-6.2 Astra",
    "fable": "Claude Fable 5.2",
    "opus": "Claude Opus 5.5",
    "carbon": "Gemini 4 Carbon",
    "sol": "GPT-6.2 Sol",
    "hydrogen": "Gemini 4 Hydrogen",
    "grok": "Grok 4.7",
    "glm": "GLM 5.3",
    "deepseek": "DeepSeek-V4.1-Flash",
    "kimi": "Kimi K3.1 Pro",
    "qwen": "千问 Qwen4-Max",
    "mimo": "MiMo V2.6 Pro",
    "doubao": "豆包 Seed-Evolving",
}


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    haixuan = json.loads(HAIXUAN_JSON.read_text(encoding="utf-8"))
    nova_res = json.loads(NOVA_RESULT_JSON.read_text(encoding="utf-8"))

    players = haixuan["players"]
    faults = haixuan["faults"]

    lb_rows = []
    for key, pinfo in players.items():
        cpp = BOT_SOURCE_MAP[key]
        lines = len(cpp.read_text(encoding="utf-8", errors="replace").splitlines())
        max_ms = faults.get(key, {}).get("maxms", "")
        lb_rows.append({
            "key": key,
            "name": DISPLAY_MAP.get(key, key),
            "rating": round(float(pinfo["rating"]), 1),
            "duel_rating": round(float(pinfo["duel_rating"]), 1),
            "ffa_rating": round(float(pinfo["ffa_rating"]), 1),
            "cpp_lines": lines,
            "max_step_ms": max_ms,
            "cost_tier": "原赛闭源/推理模型" if key in ("astra", "fable", "opus", "carbon", "sol", "hydrogen", "grok") else "原赛国产/开源模型",
            "is_nova": False,
        })

    nova_lines = len(NOVA_BOT.read_text(encoding="utf-8").splitlines())
    lb_rows.append({
        "key": "sensenova",
        "name": "SenseNova 6.9 Flash (Nova 娘)",
        "rating": round(float(nova_res["rating"]), 1),
        "duel_rating": round(float(nova_res["ratings"]["duel"]), 1),
        "ffa_rating": round(float(nova_res["ratings"]["ffa"]), 1),
        "cpp_lines": nova_lines,
        "max_step_ms": round(float(nova_res["stats"]["max_ms"]), 2),
        "cost_tier": "限时免费 · 0 积分",
        "is_nova": True,
    })
    lb_rows.sort(key=lambda x: x["rating"], reverse=True)
    for idx, r in enumerate(lb_rows, 1):
        r["rank"] = idx
    write_csv(OUT_DIR / "leaderboard_14.csv", lb_rows)

    # Matchup matrix CSV
    match_rows = []
    for opp in nova_res["opponents"]:
        dw, dd, dl = opp["tally"]["duel"]
        fw, fd, fl = opp["tally"]["ffa"]
        match_rows.append({
            "opponent": opp["name"],
            "display": opp["display"],
            "opp_rating": round(float(opp["rating"]), 1),
            "duel_w": dw,
            "duel_d": dd,
            "duel_l": dl,
            "duel_win_rate_pct": round(100.0 * (dw + 0.5 * dd) / max(1, dw + dd + dl), 1),
            "ffa_w": fw,
            "ffa_d": fd,
            "ffa_l": fl,
            "ffa_win_rate_pct": round(100.0 * (fw + 0.5 * fd) / max(1, fw + fd + fl), 1),
        })
    write_csv(OUT_DIR / "matchup_matrix.csv", match_rows)

    # Code anatomy: why 298-line SenseNova double-kills 346-line Kimi
    anatomy_rows = [
        {
            "dimension": "代码规模与单步算力",
            "sensenova_impl": f"bot.cpp 仅 {nova_lines} 行（14 人最短），零动态搜索树，单步最高 {nova_res['stats']['max_ms']} ms（0 超时）",
            "kimi_impl": f"player.cpp {len(BOT_SOURCE_MAP['kimi'].read_text().splitlines())} 行，每步枚举 17–20 个候选并各前推 16–20 步（海选单步最高 {faults['kimi']['maxms']} ms，超时 {faults['kimi']['faults']} 次）",
            "tactical_impact": "Nova 娘用 1/7 的单步时间做确定性安全规则，不赌虚幻远期模拟",
        },
        {
            "dimension": "4 步观察延迟还原",
            "sensenova_impl": "bot.cpp:60-73 用 dart::Game(gi,o) 空动作连推 4 步到现在，再预建未来 8 步飞镖轨迹表 dxp/dyp",
            "kimi_impl": "player.cpp:32-69 回放己方历史动作并建 85% 普通 + 15% 4.3m 内直接出镖的危险假设",
            "tactical_impact": "双方都用权威引擎补帧，但 Nova 娘只盯客观已出手/蓄势的镖，不自己吓自己",
        },
        {
            "dimension": "走位决策哲学",
            "sensenova_impl": "bot.cpp:211-249 词典序保命：先算 12 步最近镖距 clear*220（坑=-300万），安全权重绝对压倒距离",
            "kimi_impl": "player.cpp:147-188 综合生存分与击杀/距离加权，对假设性未来 rollout 存在过拟合",
            "tactical_impact": "面对 Kimi 的常规飞镖，Nova 娘几乎不会走位失误白送",
        },
        {
            "dimension": "出手门限与提前量",
            "sensenova_impl": "bot.cpp:76-80 & 273-293 维护 oppActivity 动态门限（激进对手 2.8m、保守 5.2m）+ 提前量 ×0.75 阻尼",
            "kimi_impl": "player.cpp:138 & 306 在 5.0–5.4m 较积极出手，投出后有约 20 步空手期无力格挡",
            "tactical_impact": "Kimi 中距先手容易被 Nova 娘挥刀挡落（bot.cpp:110-115）或侧步躲过，反手打她空手真空期（单挑 13-0-11、混战 16-1-7）",
        },
    ]
    write_csv(OUT_DIR / "code_anatomy_vs_kimi.csv", anatomy_rows)

    short_list = sorted(lb_rows, key=lambda x: x["cpp_lines"])
    report = f"""# 第 11 集《回旋镖大作战》深度代码剖析报告

## 1. 全榜 14 人代码规模与性能对比

- **Nova 娘（SenseNova 6.9 Flash）**：`{nova_lines}` 行 C++17（全榜 14 人最短），第 0 步 `{nova_res['stats']['first_ms']:.2f} ms`，常规单步最高 `{nova_res['stats']['max_ms']:.2f} ms`，416 局 **0 超时 / 0 崩溃**，实力值 **{nova_res['rating']:.1f}（第 12 / 14）**。
- 前五短代码选手：{', '.join(f"{r['name']}({r['cpp_lines']}行)" for r in short_list[:5])}。

## 2. 为什么 298 行能正面双杀 346 行的 Kimi K3.1 Pro？

- **战绩**：单挑 **13-0-11**（胜率 54.2%）、四人局 **16-1-7**（胜率 68.8%）。
- **核心机制冲突**：
  1. Kimi 在 `player.cpp:138, 306` 倾向于在 `5.0m–5.4m` 主动投镖，投出后进入约 20 步无镖可挡的真空期；
  2. Nova 娘在 `bot.cpp:76-80, 275` 通过 `oppActivity` 发现对手爱出手就把出手门限收缩到 `2.8m`，同时靠 `bot.cpp:110-115` 持镖挥刀格挡 + `bot.cpp:232` `clear*220` 词典序走位稳稳接住或躲过 Kimi 的先手镖，再用 `bot.cpp:276`（`!armedSoon`）专抓 Kimi 空手窗口反打，配合 `0.75×` 提前量阻尼收割！
"""
    (OUT_DIR / "REPORT.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"✅ EP11 分析文件已写入: {OUT_DIR}")


if __name__ == "__main__":
    main()
