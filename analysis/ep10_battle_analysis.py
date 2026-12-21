#!/usr/bin/env python3
"""EP10《纸上谈兵》全量数据分析与反事实复算脚本。

读取：
- 官方 9 位选手成绩：battle/results/{总榜,闯关榜,对抗榜}.json
- 官方 9 位选手阵容与代码：battle/bots/*/
- SenseNova 官方 Windows war.exe 三轮终验报告：
  - 正式赛：submissions/battle/sensenova/eval_windows/result.json
  - 番外一（跨平台适配空壳试跑）：submissions/battle/sensenova_round1_easter_egg/eval_windows/result.json
  - 番外二（跨平台时钟异常试跑）：submissions/battle/sensenova_round2_easter_egg/eval_windows/result.json

输出：
- analysis/ep10/summary.json
- analysis/ep10/REPORT.md
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "battle" / "results"
BOTS = ROOT / "battle" / "bots"
SUBS = ROOT / "submissions" / "battle"
OUT = ROOT / "analysis" / "ep10"

UNIT_COSTS = {
    "新兵": 10,
    "盾卫": 25,
    "长枪兵": 25,
    "弓手": 30,
    "骑兵": 80,
    "大锤": 40,
    "炮仗兵": 35,
    "投石车": 120,
    "大块头": 350,
}

ORDER_UNITS = ["大块头", "投石车", "骑兵", "大锤", "炮仗兵", "弓手", "盾卫", "长枪兵", "新兵"]


EN_TO_ZH = {
    "militia": "新兵",
    "shield": "盾卫",
    "spear": "长枪兵",
    "archer": "弓手",
    "cavalry": "骑兵",
    "hammer": "大锤",
    "bomber": "炮仗兵",
    "catapult": "投石车",
    "giant": "大块头",
}

def summarize_deploy(path: Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    cnt = Counter(EN_TO_ZH.get(u["type"], u["type"]) for u in d["units"])
    cost = sum(UNIT_COSTS.get(k, 0) * v for k, v in cnt.items())
    parts = [f"{v}{k}" for k in ORDER_UNITS if (v := cnt.get(k, 0))]
    return {
        "counts": dict(cnt),
        "n_units": len(d["units"]),
        "cost": cost,
        "giants": cnt.get("大块头", 0),
        "summary": " + ".join(parts),
    }


def level_score(cost: float, best_cost: float, passed: bool) -> float:
    if not passed:
        return 0.0
    if cost <= best_cost:
        return 100.0
    ratio = cost / best_cost
    return max(20.0, 100.0 - 25.0 * math.log2(ratio))


def count_code_lines(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    return len(text.splitlines())


def count_nonempty_code_lines(path: Path) -> int:
    lines = path.read_text(encoding="utf-8").splitlines()
    return sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("//"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    roster = json.loads((BOTS / "roster.json").read_text(encoding="utf-8"))["players"]
    total_j = json.loads((RESULTS / "总榜.json").read_text(encoding="utf-8"))
    lvl_j = json.loads((RESULTS / "闯关榜.json").read_text(encoding="utf-8"))
    pvp_j = json.loads((RESULTS / "对抗榜.json").read_text(encoding="utf-8"))

    sn_formal = json.loads((SUBS / "sensenova" / "eval_windows" / "result.json").read_text(encoding="utf-8"))
    sn_r1 = json.loads((SUBS / "sensenova_round1_easter_egg" / "eval_windows" / "result.json").read_text(encoding="utf-8"))
    sn_r2 = json.loads((SUBS / "sensenova_round2_easter_egg" / "eval_windows" / "result.json").read_text(encoding="utf-8"))

    # Inspect schema safely
    best_costs = {str(k): lvl_j["best_costs"][str(k)] for k in range(1, 6)} if "best_costs" in lvl_j else {
        str(k): sn_formal["levels"][str(k)]["best_cost"] for k in range(1, 6)
    }
    ref_costs = {str(k): sn_formal["levels"][str(k)]["reference_cost"] for k in range(1, 6)}

    # Collect bot specs
    bot_specs = {}
    for p in roster:
        bdir = BOTS / p["dir"]
        bot_specs[p["display"]] = {
            "seat": p["seat"],
            "dir": p["dir"],
            "model": p["model"],
            "cpp_lines": count_code_lines(bdir / "commander.cpp"),
            "cpp_code_lines": count_nonempty_code_lines(bdir / "commander.cpp"),
            "duel": summarize_deploy(bdir / "duel.json"),
            "melee": summarize_deploy(bdir / "melee.json"),
        }

    sn_specs = {
        "正式赛 (sensenova)": {
            "cpp_lines": count_code_lines(SUBS / "sensenova" / "commander.cpp"),
            "cpp_code_lines": count_nonempty_code_lines(SUBS / "sensenova" / "commander.cpp"),
            "duel": summarize_deploy(SUBS / "sensenova" / "duel.json"),
            "melee": summarize_deploy(SUBS / "sensenova" / "melee.json"),
            "scores": sn_formal["scores"],
            "levels": sn_formal["levels"],
        },
        "番外一 (空壳纯摆阵)": {
            "cpp_lines": count_code_lines(SUBS / "sensenova_round1_easter_egg" / "commander.cpp"),
            "cpp_code_lines": count_nonempty_code_lines(SUBS / "sensenova_round1_easter_egg" / "commander.cpp"),
            "duel": summarize_deploy(SUBS / "sensenova_round1_easter_egg" / "duel.json"),
            "melee": summarize_deploy(SUBS / "sensenova_round1_easter_egg" / "melee.json"),
            "scores": sn_r1["scores"],
            "levels": sn_r1["levels"],
        },
        "番外二 (47年时钟)": {
            "cpp_lines": count_code_lines(SUBS / "sensenova_round2_easter_egg" / "commander.cpp"),
            "cpp_code_lines": count_nonempty_code_lines(SUBS / "sensenova_round2_easter_egg" / "commander.cpp"),
            "duel": summarize_deploy(SUBS / "sensenova_round2_easter_egg" / "duel.json"),
            "melee": summarize_deploy(SUBS / "sensenova_round2_easter_egg" / "melee.json"),
            "scores": sn_r2["scores"],
            "levels": sn_r2["levels"],
        },
    }

    # Build unified 10-player ranking table
    rows = []
    # Official 9 from total_j
    t_list = total_j["rows"] if "rows" in total_j else total_j.get("ranking", [])
    for r in t_list:
        name = r.get("name") or r.get("display") or r.get("选手")
        rows.append({
            "name": name,
            "total": float(r.get("total", r.get("总分", 0))),
            "levels": float(r.get("levels", r.get("闯关分", 0))),
            "pvp": float(r.get("pvp", r.get("对抗分", 0))),
            "duel": float(r.get("duel", r.get("1v1分", 0))),
            "melee": float(r.get("melee", r.get("混战分", 0))),
            "passed": int(r.get("passed", r.get("过关数", 0))),
            "cost_sum": float(r.get("cost_sum", r.get("过关造价和", r.get("过了的关造价和", 0)))),
            "is_sn": False,
        })

    rows.append({
        "name": "SenseNova 6.9 Flash (正式赛)",
        "total": round(sn_formal["scores"]["总分"], 4),
        "levels": round(sn_formal["scores"]["闯关分"], 4),
        "pvp": round(sn_formal["scores"]["对抗分"], 4),
        "duel": round(sn_formal["scores"]["1v1分"], 4),
        "melee": round(sn_formal["scores"]["混战分"], 4),
        "passed": sn_formal["scores"]["过关数"],
        "cost_sum": sn_formal["scores"]["过关造价和"],
        "is_sn": True,
    })

    def sort_key(x, field):
        return (-round(x[field], 1), -x["passed"], -x["pvp"], x["cost_sum"])

    total_sorted = sorted(rows, key=lambda x: (-x["total"], -x["passed"], -x["pvp"], x["cost_sum"]))
    lvl_sorted = sorted(rows, key=lambda x: (-x["levels"], -x["passed"], x["cost_sum"]))
    pvp_sorted = sorted(rows, key=lambda x: -x["pvp"])
    duel_sorted = sorted(rows, key=lambda x: -x["duel"])
    melee_sorted = sorted(rows, key=lambda x: -x["melee"])

    # Counterfactual: formal submission + verified R1 L3 (365) + verified R2 L4 (330)
    l1_s = sn_formal["levels"]["1"]["score"]
    l2_s = sn_formal["levels"]["2"]["score"]
    l3_cf_s = sn_r1["levels"]["3"]["score"]  # 365 -> 87.7654
    l4_cf_s = sn_r2["levels"]["4"]["score"]  # 330 -> 95.9502
    l5_s = 0.0
    pvp_s = sn_formal["scores"]["对抗分"]

    cf_levels_only_l4 = (l1_s + l2_s + l4_cf_s) / 5.0
    cf_total_only_l4 = cf_levels_only_l4 * 0.6 + pvp_s * 0.4

    cf_levels_both = (l1_s + l2_s + l3_cf_s + l4_cf_s + l5_s) / 5.0
    cf_total_both = cf_levels_both * 0.6 + pvp_s * 0.4

    # Also best cost across all 3 runs for each level
    l1_best_sn = sn_r1["levels"]["1"]["score"]  # 400 -> 75.0
    l2_best_sn = sn_r1["levels"]["2"]["score"]  # 290 -> 43.1745
    cf_levels_allbest = (l1_best_sn + l2_best_sn + l3_cf_s + l4_cf_s) / 5.0
    cf_total_allbest = cf_levels_allbest * 0.6 + pvp_s * 0.4

    # Compute exact counterfactual rank in 10-player board
    def rank_of(val: float, field: str) -> int:
        others = [r[field] for r in rows if not r["is_sn"]]
        return sum(1 for x in others if x > val) + 1

    # Domestic 6 breakdown in 1v1
    domestic_seats = ["qwen", "deepseek", "kimi", "doubao", "ernie"]
    sn_vs_dom_w = sum(sn_formal["duel"]["vs_opponents"][s]["win"] for s in domestic_seats)
    sn_vs_dom_d = sum(sn_formal["duel"]["vs_opponents"][s]["draw"] for s in domestic_seats)
    sn_vs_dom_l = sum(sn_formal["duel"]["vs_opponents"][s]["loss"] for s in domestic_seats)

    # International 4 breakdown
    intl_seats = ["sol", "fable", "gemini_carbon", "gemini_hydrogen"]
    sn_vs_intl_w = sum(sn_formal["duel"]["vs_opponents"][s]["win"] for s in intl_seats)
    sn_vs_intl_d = sum(sn_formal["duel"]["vs_opponents"][s]["draw"] for s in intl_seats)
    sn_vs_intl_l = sum(sn_formal["duel"]["vs_opponents"][s]["loss"] for s in intl_seats)

    # Melee official ranks check
    summary = {
        "best_costs": best_costs,
        "ref_costs": ref_costs,
        "total_ranking": total_sorted,
        "sensenova_ranks": {
            "total": next(i for i, r in enumerate(total_sorted, 1) if r["is_sn"]),
            "levels": next(i for i, r in enumerate(lvl_sorted, 1) if r["is_sn"]),
            "pvp": next(i for i, r in enumerate(pvp_sorted, 1) if r["is_sn"]),
            "duel": next(i for i, r in enumerate(duel_sorted, 1) if r["is_sn"]),
            "melee": next(i for i, r in enumerate(melee_sorted, 1) if r["is_sn"]),
        },
        "sn_1v1_split": {
            "vs_domestic": {"w": sn_vs_dom_w, "d": sn_vs_dom_d, "l": sn_vs_dom_l},
            "vs_intl": {"w": sn_vs_intl_w, "d": sn_vs_intl_d, "l": sn_vs_intl_l},
            "vs_opponents": sn_formal["duel"]["vs_opponents"],
        },
        "counterfactuals": {
            "formal": {
                "levels": round(sn_formal["scores"]["闯关分"], 2),
                "total": round(sn_formal["scores"]["总分"], 2),
                "levels_rank": rank_of(sn_formal["scores"]["闯关分"], "levels"),
                "total_rank": rank_of(sn_formal["scores"]["总分"], "total"),
            },
            "keep_r2_l4_330": {
                "levels": round(cf_levels_only_l4, 2),
                "total": round(cf_total_only_l4, 2),
                "levels_rank": rank_of(cf_levels_only_l4, "levels"),
                "total_rank": rank_of(cf_total_only_l4, "total"),
            },
            "keep_r1_l3_365_and_r2_l4_330": {
                "levels": round(cf_levels_both, 2),
                "total": round(cf_total_both, 2),
                "levels_rank": rank_of(cf_levels_both, "levels"),
                "total_rank": rank_of(cf_total_both, "total"),
            },
            "cherry_pick_all_3_rounds_levels": {
                "levels": round(cf_levels_allbest, 2),
                "total": round(cf_total_allbest, 2),
                "levels_rank": rank_of(cf_levels_allbest, "levels"),
                "total_rank": rank_of(cf_total_allbest, "total"),
            },
        },
        "bot_specs": bot_specs,
        "sn_specs": {
            k: {
                "cpp_lines": v["cpp_lines"],
                "cpp_code_lines": v["cpp_code_lines"],
                "duel": v["duel"],
                "melee": v["melee"],
            }
            for k, v in sn_specs.items()
        },
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build Markdown report
    lines = []
    lines.append("# EP10《纸上谈兵》全量数据分析报告（Windows 官方 war.exe 口径）")
    lines.append("")
    lines.append("> 定位说明：**正式赛** = `submissions/battle/sensenova/`（545 场 Windows `war.exe` 同口径验收）；")
    lines.append("> **番外一**（`sensenova_round1_easter_egg/`）与 **番外二**（`sensenova_round2_easter_egg/`）为 macOS 跨平台适配与考前沙箱联调阶段留存的两份独立试跑存档，均已通过官方 Windows `war.exe` 复验，严格**不计入正式总榜**。")
    lines.append("")
    lines.append("## 1. 十人同口径总榜（正式赛插入参照）")
    lines.append("")
    lines.append("| 总榜 | 选手 | 总分 | 闯关分 (60%) | 过关 | 对抗分 (40%) | 1v1 分 | 混战分 | 过关造价和 |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for idx, r in enumerate(total_sorted, 1):
        star = "**" if r["is_sn"] else ""
        lines.append(
            f"| {idx} | {star}{r['name']}{star} | {star}{r['total']:.1f}{star} | {r['levels']:.1f} | {r['passed']}/5 | {r['pvp']:.1f} | {r['duel']:.1f} | {r['melee']:.1f} | {int(r['cost_sum'])} |"
        )
    lines.append("")
    lines.append(
        f"- **SenseNova 正式赛单项参照名次**：总榜 **#{summary['sensenova_ranks']['total']}/10**｜闯关 **#{summary['sensenova_ranks']['levels']}/10**｜对抗 **#{summary['sensenova_ranks']['pvp']}/10**（国产第一）｜**1v1 #{summary['sensenova_ranks']['duel']}/10（季军）**｜混战 **#{summary['sensenova_ranks']['melee']}/10**。"
    )
    lines.append(
        f"- **1v1 分群战绩**：对 5 家国产 **{sn_vs_dom_w} 胜 {sn_vs_dom_d} 平 {sn_vs_dom_l} 负**（全部 4:0 横扫，20:0）；对 4 家海外 **{sn_vs_intl_w} 胜 {sn_vs_intl_d} 平 {sn_vs_intl_l} 负**（2:2 平 Hydrogen、1-1-2 咬住 Carbon、0:4 负 Sol / Fable）。"
    )
    lines.append("")

    lines.append("## 2. 正式赛 vs 两份跨平台联调番外（全部 Windows war.exe 已复验）")
    lines.append("")
    lines.append("| 轮次 | 代码行数 | L1 草甸 | L2 断龙桥 | L3 拔炮台 | L4 一线天 | L5 镇山兽 | 过关 | 闯关分 |")
    lines.append("|---|---:|---|---|---|---|---|---:|---:|")
    for label, sub in [
        ("**正式赛** (`sensenova`)", sn_formal),
        ("番外一 (`round1` 空壳)", sn_r1),
        ("番外二 (`round2` 47年表)", sn_r2),
    ]:
        cells = []
        for k in ["1", "2", "3", "4", "5"]:
            lv = sub["levels"][k]
            if lv["state"] == "过关":
                cells.append(f"过 **{int(lv['cost'])}** ({lv['score']:.1f})")
            else:
                cells.append(f"没过 {int(lv['cost'])} ({lv['secs']:.1f}s)")
        lines.append(
            f"| {label} | {sub['commander_lines']} | " + " | ".join(cells) + f" | {sub['scores']['过关数']}/5 | {sub['scores']['闯关分']:.1f} |"
        )
    lines.append("")

    lines.append("## 3. 反事实复算：如果把番外里自己的最优过关解带进正式赛")
    lines.append("")
    lines.append("| 假设组合（沿用正式赛对抗分 48.0） | 闯关分 | 闯关名次 | 总分 | 总榜名次 |")
    lines.append("|---|---:|---:|---:|---:|")
    for label, key in [
        ("正式赛实际提交（L1 450 + L2 435）", "formal"),
        ("若保留番外二 L4（330 / 96.0 分）", "keep_r2_l4_330"),
        ("若保留番外一 L3（365 / 87.8）+ 番外二 L4（330 / 96.0）", "keep_r1_l3_365_and_r2_l4_330"),
        ("若三轮闯关各取自己最优（L1 400 + L2 290 + L3 365 + L4 330）", "cherry_pick_all_3_rounds_levels"),
    ]:
        c = summary["counterfactuals"][key]
        lines.append(f"| {label} | {c['levels']:.1f} | #{c['levels_rank']}/10 | **{c['total']:.1f}** | **#{c['total_rank']}/10** |")
    lines.append("")
    lines.append("> 说明：反事实复算仅用于展示“她自己曾经找到过、却没带进正式版”的落差，**绝不替换正式赛成绩**。")
    lines.append("")

    lines.append("## 4. 十位选手对抗阵容与代码规模总览")
    lines.append("")
    lines.append("| 选手 | 代码行数 (去空行/注释) | 1v1 阵容（造价 / 人数 / 大块头） | 1v1 分 | 混战阵容（造价 / 人数 / 大块头） | 混战分 |")
    lines.append("|---|---:|---|---:|---|---:|")
    for r in duel_sorted:
        if r["is_sn"]:
            sp = sn_specs["正式赛 (sensenova)"]
        else:
            sp = bot_specs[r["name"]]
        d = sp["duel"]
        m = sp["melee"]
        lines.append(
            f"| {r['name']} | {sp['cpp_lines']} ({sp['cpp_code_lines']}) | {d['summary']}（{d['cost']} / {d['n_units']}人 / {d['giants']}巨） | {r['duel']:.1f} | {m['summary']}（{m['cost']} / {m['n_units']}人 / {m['giants']}巨） | {r['melee']:.1f} |"
        )
    lines.append("")

    lines.append("## 5. SenseNova 1v1 逐对手详情（正式赛 Windows war.exe 36 场）")
    lines.append("")
    lines.append("| 对手 | 胜-平-负 | 得分 / 4 | 对手 1v1 阵容 |")
    lines.append("|---|---:|---:|---|")
    for p in roster:
        seat = p["seat"]
        vo = sn_formal["duel"]["vs_opponents"][seat]
        d = bot_specs[p["display"]]["duel"]
        lines.append(f"| {p['display']} | {vo['win']}-{vo['draw']}-{vo['loss']} | {vo['points']:.1f} | {d['summary']}（{d['cost']}） |")
    lines.append("")

    (OUT / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'REPORT.md'} and {OUT / 'summary.json'}")
    print("\n".join(lines[:50]))


if __name__ == "__main__":
    main()
