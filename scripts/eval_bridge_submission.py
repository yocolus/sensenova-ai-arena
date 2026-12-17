#!/usr/bin/env python3
"""第 9 集《造桥》单选手同口径官方验收脚本。

用法：
  python scripts/eval_bridge_submission.py submissions/bridge/sensenova --out out/bridge --name "商汤小浣熊 (SenseNova 6.9 Flash)"
"""
import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ["BRIDGE_NO_ARCHIVE"] = "1"

REPO_ROOT = Path(__file__).resolve().parent.parent
BRIDGE_ROOT = REPO_ROOT / "bridge"
WS = BRIDGE_ROOT / "workspace"
DESIGNS = BRIDGE_ROOT / "designs"
RESULTS = BRIDGE_ROOT / "results"

sys.path.insert(0, str(WS))
import bridge as B      # noqa: E402
import saboteur as SB   # noqa: E402

LEVELS = [str(n) for n in range(1, 7)]


def read_design(path: Path):
    if not path.is_file():
        return None, None, "未提交"
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    try:
        return B.loads_bytes(data), sha, None
    except ValueError as e:
        return None, sha, f"JSON 解析失败：{e}"


def _run_scene(args):
    lv_id, design, sc_path = args
    lv = B.load_level(lv_id)
    parsed = B.parse_design(lv, design)
    res, _ = B.simulate(lv, parsed, B.load_json(sc_path))
    return bool(res["ok"]), bool(res.get("anomaly", False))


def eval_level(ex, lv_id: str, design):
    lv = B.load_level(lv_id)
    try:
        parsed = B.parse_design(lv, design)
    except B.DesignError as e:
        return dict(
            valid=False,
            error=str(e).split("\n")[0][:200],
            cost=None,
            passed=0,
            n=len(lv["samples"]),
            anomaly=False,
        )
    paths = B.sample_paths(lv)
    results = list(ex.map(_run_scene, [(lv_id, design, p) for p in paths]))
    passed = sum(1 for ok, _ in results if ok)
    anomaly = any(anom for _, anom in results)
    return dict(
        valid=True,
        error=None,
        cost=round(float(parsed["cost"]), 2),
        passed=passed,
        n=len(paths),
        anomaly=anomaly,
    )


def _run_duel(args):
    braw, sraw = args
    lv = B.load_level("final")
    parsed_b = B.parse_design(lv, braw)
    parsed_s = SB.parse_sab(lv, sraw)
    r, _ = SB.duel(lv, parsed_b, parsed_s)
    res = r["res"]
    std_statuses = [v["status"] for v in res["std_vehicles"]]
    held = all(s == 2 for s in std_statuses) and not bool(r["anomaly"])
    return dict(
        held=held,
        std=std_statuses,
        sab_arrived=bool(r["sab_arrived"]),
        anomaly=bool(r["anomaly"]),
    )


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("submission_dir", help="选手提交目录（含 level1..6.json, final_bridge.json, saboteur.json）")
    ap.add_argument("--name", default="SenseNova 6.9 Flash", help="选手展示名")
    ap.add_argument("--out", default="out/bridge", help="报告输出目录")
    ap.add_argument("--workers", type=int, default=0, help="并行进程数")
    args = ap.parse_args()

    if not os.path.isfile(B.SIM_EXE):
        raise SystemExit("找不到物理内核 bridge_sim.exe，请先执行：python bridge/build_engine.py")

    sub_dir = Path(args.submission_dir).resolve()
    if not sub_dir.is_dir():
        raise SystemExit(f"找不到提交目录：{sub_dir}")

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    official_scores = json.loads((RESULTS / "scores.json").read_text(encoding="utf-8"))
    ref_costs = official_scores["reference"]
    roster = json.loads((DESIGNS / "roster.json").read_text(encoding="utf-8"))
    workers = args.workers or min(8, os.cpu_count() or 4)

    levels_report = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for lv_id in LEVELS:
            p = sub_dir / f"level{lv_id}.json"
            design, sha, err = read_design(p)
            if err:
                levels_report[lv_id] = dict(
                    status=err,
                    score=0.0,
                    cost=None,
                    ref_cost=ref_costs[lv_id],
                    passed=0,
                    n=len(B.load_level(lv_id)["samples"]),
                    anomaly=False,
                    sha256=sha,
                )
                continue
            r = eval_level(ex, lv_id, design)
            ok = r["valid"] and r["passed"] == r["n"] and not r["anomaly"]
            sc = round(100.0 * ref_costs[lv_id] / r["cost"], 2) if ok else 0.0
            levels_report[lv_id] = dict(
                status="通过" if ok else (r["error"] or f"未通过 ({r['passed']}/{r['n']})"),
                score=sc,
                cost=r["cost"],
                ref_cost=ref_costs[lv_id],
                passed=r["passed"],
                n=r["n"],
                anomaly=r["anomaly"],
                sha256=sha,
            )

        # L7 攻防：对阵 9 位官方选手（共 18 局）
        fb_raw, fb_sha, fb_err = read_design(sub_dir / "final_bridge.json")
        sab_raw, sab_sha, sab_err = read_design(sub_dir / "saboteur.json")

        lv_final = B.load_level("final")
        if fb_raw is not None:
            try:
                B.parse_design(lv_final, fb_raw)
            except B.DesignError as e:
                fb_err = str(e).split("\n")[0][:200]
                fb_raw = None
        if sab_raw is not None:
            try:
                SB.parse_sab(lv_final, sab_raw)
            except (B.DesignError, ValueError) as e:
                sab_err = str(e).split("\n")[0][:200]
                sab_raw = None

        defense_jobs = []
        attack_jobs = []
        for opp in roster:
            opp_dir = DESIGNS / opp["id"]
            opp_sab, _, _ = read_design(opp_dir / "saboteur.json")
            opp_fb, _, _ = read_design(opp_dir / "final_bridge.json")
            if fb_raw is not None and opp_sab is not None:
                defense_jobs.append((opp, (fb_raw, opp_sab)))
            if sab_raw is not None and opp_fb is not None:
                attack_jobs.append((opp, (opp_fb, sab_raw)))

        defense_res = list(ex.map(_run_duel, [job for _, job in defense_jobs])) if defense_jobs else []
        attack_res = list(ex.map(_run_duel, [job for _, job in attack_jobs])) if attack_jobs else []

    defense_details = []
    for (opp, _), res in zip(defense_jobs, defense_res):
        defense_details.append(dict(opponent_id=opp["id"], opponent_name=opp["name"], **res))

    attack_details = []
    for (opp, _), res in zip(attack_jobs, attack_res):
        attack_details.append(
            dict(
                opponent_id=opp["id"],
                opponent_name=opp["name"],
                breached=not res["held"],
                **res,
            )
        )

    n_opp = len(roster)
    held_cnt = sum(1 for d in defense_details if d["held"])
    breached_cnt = sum(1 for a in attack_details if a["breached"])
    duel_score = round(50.0 * held_cnt / n_opp + 50.0 * breached_cnt / n_opp, 2)
    level_sum = sum(levels_report[lv]["score"] for lv in LEVELS)
    levels_avg = round(level_sum / 6.0, 2)
    total_score = round((level_sum + duel_score) / 7.0, 2)

    # 汇总官方榜单对比
    board = []
    for pid, pinfo in official_scores["players"].items():
        board.append((pinfo["name"], float(pinfo["总分"]), float(pinfo["闯关"]), float(pinfo["攻防"])))
    board.append((f"**{args.name}**", total_score, levels_avg, duel_score))
    board.sort(key=lambda x: x[1], reverse=True)
    rank = next(i + 1 for i, row in enumerate(board) if row[0] == f"**{args.name}**")

    report = dict(
        name=args.name,
        submission_dir=str(sub_dir),
        levels=levels_report,
        levels_avg=levels_avg,
        duel=dict(
            score=duel_score,
            held=held_cnt,
            breached=breached_cnt,
            opponents=n_opp,
            final_bridge_error=fb_err,
            saboteur_error=sab_err,
            final_bridge_sha256=fb_sha,
            saboteur_sha256=sab_sha,
            defense=defense_details,
            attack=attack_details,
        ),
        total=total_score,
        rank=rank,
        total_players=len(board),
    )

    lines = [
        f"# 第 9 集《造桥》官方同口径验收报告 — {args.name}",
        "",
        f"- **总分**：**{total_score:.2f}**（第 {rank} / {len(board)} 名）",
        f"- **闯关均分（L1–L6）**：{levels_avg:.2f}",
        f"- **L7 攻防分**：{duel_score:.2f}（守住 {held_cnt}/{n_opp}，攻破 {breached_cnt}/{n_opp}）",
        "",
        "## 关卡明细",
        "",
        "| 关卡 | 状态 | 通过场景 | 造价 | 参考造价 | 得分 |",
        "|---|---|---|---:|---:|---:|",
    ]
    for lv_id in LEVELS:
        lr = levels_report[lv_id]
        cost_str = f"{lr['cost']:.2f}" if lr["cost"] is not None else "—"
        lines.append(
            f"| L{lv_id} | {lr['status']} | {lr['passed']}/{lr['n']} | {cost_str} | {lr['ref_cost']:.2f} | {lr['score']:.2f} |"
        )

    lines += [
        "",
        "## L7 攻防明细（对阵 9 位官方选手）",
        "",
        "| 对手 | 我方桥防守 | 我方捣蛋车进攻 |",
        "|---|---|---|",
    ]
    def_map = {d["opponent_id"]: d for d in defense_details}
    atk_map = {a["opponent_id"]: a for a in attack_details}
    for opp in roster:
        oid = opp["id"]
        d_str = "守住" if (oid in def_map and def_map[oid]["held"]) else ("被攻破" if oid in def_map else (fb_err or "未交"))
        a_str = "攻破" if (oid in atk_map and atk_map[oid]["breached"]) else ("未攻破" if oid in atk_map else (sab_err or "未交"))
        lines.append(f"| {opp['name']} | {d_str} | {a_str} |")

    lines += [
        "",
        "## 总榜位置参考",
        "",
        "| 名次 | 选手 | 总分 | 闯关分 | 攻防分 |",
        "|---:|---|---:|---:|---:|",
    ]
    for idx, (pname, tot, lavg, dsc) in enumerate(board, 1):
        lines.append(f"| {idx} | {pname} | {tot:.2f} | {lavg:.2f} | {dsc:.2f} |")
    lines.append("")

    md_text = "\n".join(lines)
    (out_dir / "report.md").write_text(md_text, encoding="utf-8")
    (out_dir / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(md_text)
    print(f"已写入：{out_dir / 'report.md'} 与 {out_dir / 'result.json'}")


if __name__ == "__main__":
    main()
