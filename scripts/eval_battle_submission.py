#!/usr/bin/env python3
"""第 10 集《纸上谈兵》单选手同口径官方验收脚本。

严格对齐 battle/tournament/scoring.py 与 battle/tournament/config.json 的赛程与算分口径：
- 闯关：5 关（第 1~5 关），对比官方 9 位选手各关全场最低造价（200/60/260/295/245），
  每贵一倍扣 25 分、保底 20 分、未过/不合法 0 分；闯关分 = 五关平均。
- 1v1：对阵官方 9 位选手 × 2 张图（樱丘、河心洲）× 换座位 = 36 场；
  胜 1、平 0.5、负 0；1v1 分 = 平均 × 100。
- 四人混战：从官方 9 人任取 3 人与挑战者组成 4 人组（C(9,3)=84 组），
  沿用 scoring.make_plan：grp[0] 固定坐南边（seat 0），其余 3 人轮遍其余 3 个座位（6 场）= 504 场；
  混战分 = 场均总分 ÷ 6 × 100。
- 对抗分 = 1v1 分 × 0.6 + 混战分 × 0.4；总分 = 闯关分 × 0.6 + 对抗分 × 0.4。

用法：
  python scripts/eval_battle_submission.py submissions/battle/sensenova --out out/battle
  python scripts/eval_battle_submission.py submissions/battle/sensenova --war /path/to/war --verify-determinism
  python scripts/eval_battle_submission.py submissions/battle/sensenova_round2_easter_egg --war /path/to/war --levels-only
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BATTLE_ROOT = REPO_ROOT / "battle"
WS = BATTLE_ROOT / "workspace"
BOTS_DIR = BATTLE_ROOT / "bots"
RESULTS_DIR = BATTLE_ROOT / "results"
TOURN_CFG = BATTLE_ROOT / "tournament" / "config.json"

CHALLENGER_ID = "__challenger__"
ENGINE_TIMEOUT = "engine_timeout"
SUB_FILES = [
    "level1.json",
    "level2.json",
    "level3.json",
    "level4.json",
    "level5.json",
    "duel.json",
    "melee.json",
    "commander.cpp",
]

# 官方 Windows war.exe 基准哈希（来自 meow-ai-arena/battle/results/eval/results/）
DETERMINISM_REFS = [
    {
        "key": "L1_sol",
        "kind": "level",
        "map_rel": "levels/第1关_草甸迎击.json",
        "players": ["sol"],
        "deploy_file": "level1.json",
        "expected": {
            "digest": "9d8f439eed42a087",
            "winner": 0,
            "passed": True,
            "secs": 53.68,
        },
    },
    {
        "key": "D0_deepseek_doubao",
        "kind": "duel",
        "map_rel": "maps/樱丘.json",
        "players": ["deepseek", "doubao"],
        "deploy_file": "duel.json",
        "expected": {
            "digest": "1dc619340a4045d9",
            "winner": 0,
            "secs": 73.35,
        },
    },
]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_compiler() -> str | None:
    if os.environ.get("CXX"):
        return os.environ["CXX"]
    for cand in (
        REPO_ROOT / "tools" / "w64devkit" / "bin" / "g++.exe",
        REPO_ROOT / "tools" / "w64devkit" / "bin" / "g++",
    ):
        if cand.is_file():
            return str(cand)
    return shutil.which("g++")


def default_war_path() -> Path:
    return WS / ("war.exe" if os.name == "nt" else "war")


def compile_flags() -> list[str]:
    return ["-O2", "-std=c++17", "-static"] if os.name == "nt" else ["-O2", "-std=c++17"]


def compile_commander(cxx: str, src: Path, out_exe: Path) -> tuple[bool, str]:
    if not src.is_file():
        return False, f"找不到源码：{src}"
    flags = compile_flags()
    cmd = [cxx, *flags, "-I", str(WS / "commander"), str(src), "-o", str(out_exe)]
    p = subprocess.run(cmd, capture_output=True)
    out = (p.stdout + p.stderr).decode("utf-8", "replace").strip()
    if p.returncode != 0 or not out_exe.is_file():
        return False, out[-2000:] or f"退出码 {p.returncode}"
    return True, out[-500:]


def war_check(war: Path, scenario: Path, deploy: Path) -> dict:
    p = subprocess.run(
        [str(war), "check", str(scenario), str(deploy), "--seat", "0"],
        capture_output=True,
    )
    txt = p.stdout.decode("utf-8", "replace").strip()
    try:
        return json.loads(txt.splitlines()[-1])
    except (ValueError, IndexError):
        err = (txt or p.stderr.decode("utf-8", "replace")).strip()[:300]
        return {"ok": False, "errors": [err or f"war check exit {p.returncode}"]}


def run_batch(
    war: Path,
    tasks: list[dict],
    workers: int,
    match_wall_s: int,
    work_dir: Path,
    label: str = "评测",
) -> tuple[dict[str, dict], dict[str, str]]:
    if not tasks:
        return {}, {}
    lines = []
    for idx, t in enumerate(tasks):
        payload = {
            "id": idx,
            "map": t["map"],
            "deploys": t["deploys"],
            "cmds": t["cmds"],
            "names": t["seats"],
        }
        lines.append(json.dumps(payload, ensure_ascii=False))

    args = [str(war), "batch", "--workers", str(workers)]
    if match_wall_s > 0:
        args += ["--match-wall-s", str(match_wall_s)]

    print(f"[{label}] war batch：{len(tasks)} 场，{workers} 线程 …", flush=True)
    t0 = time.monotonic()
    results: dict[str, dict] = {}
    errors: dict[str, str] = {}
    step = max(1, len(tasks) // 10)
    stderr_chunks: list[bytes] = []

    p = subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(work_dir),
    )
    assert p.stdin is not None and p.stdout is not None and p.stderr is not None
    p.stdin.write(("\n".join(lines) + "\n").encode("utf-8"))
    p.stdin.close()

    got = 0
    for raw in p.stdout:
        try:
            r = json.loads(raw.decode("utf-8", "replace"))
            key = tasks[int(r["id"])]["key"]
        except (ValueError, KeyError, IndexError):
            continue
        if "error" in r and r["error"] != ENGINE_TIMEOUT:
            errors[key] = str(r["error"])
            continue
        results[key] = r
        got += 1
        if got % step == 0 or got == len(tasks):
            elapsed = time.monotonic() - t0
            print(f"[{label}] 已完成 {got}/{len(tasks)} 场（{elapsed:.1f}s）", flush=True)

    stderr_chunks.append(p.stderr.read())
    rc = p.wait()
    stderr_txt = b"".join(stderr_chunks).decode("utf-8", "replace").strip()
    if rc != 0 and got < len(tasks):
        raise RuntimeError(f"war batch 异常退出（rc={rc}，完成 {got}/{len(tasks)}）：{stderr_txt[-1000:]}")
    if stderr_txt:
        print(f"[{label}] stderr: {stderr_txt[-400:]}", flush=True)
    return results, errors


def level_score_vs_best(cost: float | None, best_cost: float, per_double: float, floor: float) -> float:
    if cost is None:
        return 0.0
    if cost <= best_cost:
        return 100.0
    if best_cost <= 0:
        return floor
    return max(floor, 100.0 - per_double * math.log2(cost / best_cost))


def mean(xs: list[float]) -> float | None:
    return sum(xs) / len(xs) if xs else None


def r6(x: float | None) -> float:
    return -1e18 if x is None else round(x, 6)


def fmt(x: float | None, nd: int = 1) -> str:
    return "—" if x is None else f"{x:.{nd}f}"


def fmt_cost(x: float | int | None) -> str:
    if x is None:
        return "—"
    return f"{x:g}"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("submission_dir", help="选手提交目录（含 level1..5.json, duel.json, melee.json, commander.cpp）")
    ap.add_argument("--name", default="商汤小浣熊 (SenseNova 6.9 Flash)", help="选手展示名")
    ap.add_argument("--out", default="out/battle", help="报告输出目录")
    ap.add_argument("--war", default="", help="war / war.exe 路径（默认 battle/workspace/war[.exe]）")
    ap.add_argument("--workers", type=int, default=0, help="war batch 并行线程数")
    ap.add_argument("--match-wall-s", type=int, default=120, help="单场墙上时钟上限（秒）")
    ap.add_argument("--levels-only", action="store_true", help="仅检查 7 份布阵并跑 5 关闯关（跳过 1v1 与混战）")
    ap.add_argument("--platform-note", default="", help="写入报告与 JSON 的平台/口径说明")
    ap.add_argument("--verify-determinism", action="store_true", help="先跑 2 场官方基准对局核对跨平台确定性")
    args = ap.parse_args()

    sub_dir = Path(args.submission_dir).resolve()
    if not sub_dir.is_dir():
        raise SystemExit(f"找不到提交目录：{sub_dir}")

    war = Path(args.war).resolve() if args.war else default_war_path()
    if not war.is_file():
        raise SystemExit(f"找不到模拟器：{war}（Windows 下请先运行 python battle/build_engine.py，或用 --war 指定路径）")

    cxx = find_compiler()
    if not cxx:
        raise SystemExit("找不到 g++（检查 CXX 环境变量、tools/w64devkit/bin 或 PATH）")

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = read_json(TOURN_CFG)
    official_lv_board = read_json(RESULTS_DIR / "闯关榜.json")
    official_tot_board = read_json(RESULTS_DIR / "总榜.json")
    official_adv_board = read_json(RESULTS_DIR / "对抗榜.json")

    players = cfg["players"]
    official_names = [p["name"] for p in players]
    disp = {p["name"]: p["display"] for p in players}
    dir_map = {p["name"]: BOTS_DIR / p["dir"] for p in players}
    weights = cfg["weights"]
    ls_cfg = cfg["level_score"]
    per_double = float(ls_cfg["per_double"])
    floor_pt = float(ls_cfg["floor"])
    south_seat = int(cfg.get("melee_south_seat", 0))
    workers = args.workers or min(8, os.cpu_count() or 4)

    level_ids = sorted(int(k) for k in cfg["levels"])
    level_files: dict[int, Path] = {}
    for lv in level_ids:
        found = sorted((WS / "levels").glob(f"第{lv}关_*.json"))
        if len(found) != 1:
            raise SystemExit(f"关卡文件异常：第 {lv} 关找到 {len(found)} 个")
        level_files[lv] = found[0]
    duel_maps = [WS / "maps" / f"{m}.json" for m in cfg["duel_maps"]]
    melee_map = WS / "maps" / f"{cfg['melee_map']}.json"

    best_by_lv = {int(x["level"]): x for x in official_lv_board["levels"]}
    ref_cost_by_lv = {lv: cfg["levels"][str(lv)]["reference_cost"] for lv in level_ids}

    sha_map = {fname: sha256_file(sub_dir / fname) for fname in SUB_FILES}
    cpp_src = sub_dir / "commander.cpp"
    cpp_lines = len(cpp_src.read_text(encoding="utf-8", errors="replace").splitlines()) if cpp_src.is_file() else 0

    cxx_ver_lines = subprocess.run([cxx, "--version"], capture_output=True, text=True).stdout.splitlines()
    cxx_ver = cxx_ver_lines[0].strip() if cxx_ver_lines else cxx
    exe_ext = ".exe" if os.name == "nt" else ""

    with tempfile.TemporaryDirectory(prefix="ep10_battle_eval_") as tmp_s:
        tmp = Path(tmp_s)

        # 1. 编译挑战者 commander.cpp
        print(f"[编译] {args.name} commander.cpp ({cpp_lines} 行) …", flush=True)
        chal_exe = tmp / f"challenger{exe_ext}"
        chal_ok, chal_compile_msg = compile_commander(cxx, cpp_src, chal_exe)
        if not chal_ok:
            print(f"[编译] 失败：{chal_compile_msg}", flush=True)
        else:
            print("[编译] 挑战者编译通过", flush=True)

        # 2. 需要时编译官方选手 commander.cpp
        official_exes: dict[str, Path] = {}
        need_official: set[str] = set()
        if args.verify_determinism:
            for ref in DETERMINISM_REFS:
                need_official.update(ref["players"])
        if not args.levels_only:
            need_official.update(official_names)

        for name in sorted(need_official):
            src = dir_map[name] / "commander.cpp"
            dst = tmp / f"{name}{exe_ext}"
            ok, msg = compile_commander(cxx, src, dst)
            if not ok:
                raise SystemExit(f"官方选手 {name} 编译失败：{msg}")
            official_exes[name] = dst
        if need_official:
            print(f"[编译] {len(official_exes)} 位官方选手指挥程序全部编译通过", flush=True)

        # 3. 跨平台确定性校验（可选）
        determinism_checks = []
        if args.verify_determinism:
            det_tasks = []
            for ref in DETERMINISM_REFS:
                ps = ref["players"]
                det_tasks.append({
                    "key": ref["key"],
                    "map": str(WS / ref["map_rel"]),
                    "deploys": [str(dir_map[p] / ref["deploy_file"]) for p in ps],
                    "cmds": [str(official_exes[p]) for p in ps],
                    "seats": ps,
                })
            det_res, det_err = run_batch(war, det_tasks, min(2, workers), args.match_wall_s, tmp, label="确定性核对")
            for ref in DETERMINISM_REFS:
                k = ref["key"]
                exp = ref["expected"]
                r = det_res.get(k)
                if not r:
                    determinism_checks.append({
                        "key": k, "status": "error", "error": det_err.get(k, "无结果"),
                        "expected": exp, "actual": None, "exact_match": False, "outcome_match": False,
                    })
                    continue
                act = {
                    "digest": r.get("digest"),
                    "winner": r.get("winner"),
                    "secs": r.get("secs"),
                }
                if "passed" in exp:
                    act["passed"] = r.get("passed")
                exact = (
                    act.get("digest") == exp.get("digest")
                    and act.get("winner") == exp.get("winner")
                    and act.get("passed") == exp.get("passed")
                    and act.get("secs") == exp.get("secs")
                )
                outcome_ok = (
                    act.get("winner") == exp.get("winner")
                    and act.get("passed") == exp.get("passed")
                )
                determinism_checks.append({
                    "key": k,
                    "status": "exact" if exact else ("outcome_only" if outcome_ok else "mismatch"),
                    "expected": exp,
                    "actual": act,
                    "exact_match": exact,
                    "outcome_match": outcome_ok,
                })
                print(
                    f"[确定性核对] {k}: {'完全一致' if exact else ('胜负一致/哈希或耗时略有差异' if outcome_ok else '结果不一致')} "
                    f"(digest {act['digest']} vs {exp['digest']}, secs {act['secs']} vs {exp['secs']})",
                    flush=True,
                )

        # 4. 检查全部 7 份布阵合法性
        deploys: dict[str, dict] = {}

        def check_one(key: str, fname: str, maps: list[Path]) -> None:
            f = sub_dir / fname
            if not f.is_file():
                deploys[key] = {"state": "未交", "file": fname, "cost": None, "errors": []}
                return
            errs: list[str] = []
            cost = None
            for m in maps:
                r = war_check(war, m, f)
                if r.get("cost") is not None:
                    cost = r.get("cost")
                if not r.get("ok"):
                    prefix = f"{m.stem}：" if len(maps) > 1 else ""
                    errs.extend(prefix + e for e in r.get("errors", []))
            deploys[key] = {
                "state": "合法" if not errs else "不合法",
                "file": fname,
                "cost": cost,
                "errors": errs[:10],
            }

        for lv in level_ids:
            check_one(f"level{lv}", f"level{lv}.json", [level_files[lv]])
        check_one("duel", "duel.json", duel_maps)
        check_one("melee", "melee.json", [melee_map])

        valid_cnt = sum(1 for v in deploys.values() if v["state"] == "合法")
        print(f"[布阵检查] {valid_cnt}/{len(deploys)} 合法", flush=True)

        # 5. 构建赛程
        chal_cmd_str = str(chal_exe) if chal_ok else "-"
        tasks: list[dict] = []
        plan_meta: dict[str, dict] = {}

        for lv in level_ids:
            d = deploys[f"level{lv}"]
            if d["state"] == "合法" and chal_ok:
                k = f"L{lv}"
                t = {
                    "key": k,
                    "kind": "level",
                    "level": lv,
                    "map_name": level_files[lv].stem,
                    "map": str(level_files[lv]),
                    "deploys": [str(sub_dir / d["file"])],
                    "cmds": [chal_cmd_str],
                    "seats": [CHALLENGER_ID],
                }
                tasks.append(t)
                plan_meta[k] = t

        if not args.levels_only and chal_ok:
            if deploys["duel"]["state"] == "合法":
                chal_duel = str(sub_dir / "duel.json")
                for opp in official_names:
                    opp_duel = str(dir_map[opp] / "duel.json")
                    opp_cmd = str(official_exes[opp])
                    for mi, m in enumerate(duel_maps):
                        for s0, s1 in ((CHALLENGER_ID, opp), (opp, CHALLENGER_ID)):
                            k = f"D{mi}_{s0}_{s1}"
                            t = {
                                "key": k,
                                "kind": "duel",
                                "opp": opp,
                                "map_name": m.stem,
                                "map": str(m),
                                "deploys": [chal_duel if s == CHALLENGER_ID else opp_duel for s in (s0, s1)],
                                "cmds": [chal_cmd_str if s == CHALLENGER_ID else opp_cmd for s in (s0, s1)],
                                "seats": [s0, s1],
                            }
                            tasks.append(t)
                            plan_meta[k] = t

            if deploys["melee"]["state"] == "合法":
                chal_melee = str(sub_dir / "melee.json")
                others_seats = [k for k in range(4) if k != south_seat]
                for gi, trio in enumerate(itertools.combinations(official_names, 3)):
                    grp = list(trio) + [CHALLENGER_ID]
                    for pi, perm in enumerate(itertools.permutations(grp[1:])):
                        seats = [""] * 4
                        seats[south_seat] = grp[0]
                        for s, n in zip(others_seats, perm):
                            seats[s] = n
                        k = f"M{gi:03d}_{pi}"
                        t = {
                            "key": k,
                            "kind": "melee",
                            "map_name": melee_map.stem,
                            "map": str(melee_map),
                            "deploys": [
                                chal_melee if n == CHALLENGER_ID else str(dir_map[n] / "melee.json")
                                for n in seats
                            ],
                            "cmds": [
                                chal_cmd_str if n == CHALLENGER_ID else str(official_exes[n])
                                for n in seats
                            ],
                            "seats": seats,
                        }
                        tasks.append(t)
                        plan_meta[k] = t

        lv_n = sum(1 for t in tasks if t["kind"] == "level")
        du_n = sum(1 for t in tasks if t["kind"] == "duel")
        me_n = sum(1 for t in tasks if t["kind"] == "melee")
        print(f"[赛程] 闯关 {lv_n} 场、1v1 {du_n} 场、混战 {me_n} 场（共 {len(tasks)} 场）", flush=True)

        # 6. 执行批量评测
        t_start = time.monotonic()
        batch_res, batch_err = run_batch(war, tasks, workers, args.match_wall_s, tmp, label="挑战者评测")
        elapsed_s = round(time.monotonic() - t_start, 2)
        if batch_err:
            raise SystemExit(f"{len(batch_err)} 场未能运行：{batch_err}")

    # 7. 汇总健康状态 & 引擎错误
    engine_errs = []
    health = {
        "matches": 0,
        "timeouts": 0,
        "timeout_matches": 0,
        "crash_matches": 0,
        "statuses": {},
        "first_ms_max": 0.0,
        "max_ms_max": 0.0,
        "avg_ms_values": [],
    }
    for k, t in plan_meta.items():
        r = batch_res.get(k)
        if not r:
            continue
        if "error" in r:
            engine_errs.append({
                "key": k,
                "kind": t["kind"],
                "map_name": t["map_name"],
                "seats": [args.name if s == CHALLENGER_ID else disp.get(s, s) for s in t["seats"]],
                "error": r["error"],
                "detail": r.get("detail", ""),
            })
            continue
        seat_idx = t["seats"].index(CHALLENGER_ID)
        cm = (r.get("commanders") or [{}] * 4)[seat_idx]
        if cm.get("used"):
            health["matches"] += 1
            to_cnt = int(cm.get("timeouts", 0) or 0)
            health["timeouts"] += to_cnt
            if to_cnt:
                health["timeout_matches"] += 1
            st = cm.get("status")
            if st not in (None, "ok"):
                health["crash_matches"] += 1
                health["statuses"][str(st)] = health["statuses"].get(str(st), 0) + 1
            if cm.get("first_ms") is not None:
                health["first_ms_max"] = max(health["first_ms_max"], float(cm["first_ms"]))
            if cm.get("max_ms") is not None:
                health["max_ms_max"] = max(health["max_ms_max"], float(cm["max_ms"]))
            if cm.get("avg_ms") is not None:
                health["avg_ms_values"].append(float(cm["avg_ms"]))

    health["avg_ms_mean"] = round(sum(health["avg_ms_values"]) / len(health["avg_ms_values"]), 4) if health["avg_ms_values"] else None
    health.pop("avg_ms_values", None)
    health["first_ms_max"] = round(health["first_ms_max"], 2)
    health["max_ms_max"] = round(health["max_ms_max"], 2)

    # 8. 算分（严格对齐 scoring.py）
    level_cells: dict[str, dict] = {}
    level_scores_list: list[float] = []
    passed_count = 0
    passed_cost_sum = 0.0

    for lv in level_ids:
        d = deploys[f"level{lv}"]
        meta = best_by_lv[lv]
        best_cost = float(meta["best_cost"])
        ref_cost = float(ref_cost_by_lv[lv])
        lv_name = meta.get("name") or level_files[lv].stem.split("_", 1)[-1]
        if d["state"] != "合法":
            cell = {"level": lv, "name": lv_name, "state": d["state"], "cost": d["cost"], "best_cost": best_cost,
                    "reference_cost": ref_cost, "score": 0.0, "secs": None, "reason": "；".join(d["errors"])[:120],
                    "cheaper_than_best": False}
        elif not chal_ok:
            cell = {"level": lv, "name": lv_name, "state": "编译失败", "cost": d["cost"], "best_cost": best_cost,
                    "reference_cost": ref_cost, "score": 0.0, "secs": None, "reason": "commander.cpp 编译失败",
                    "cheaper_than_best": False}
        else:
            r = batch_res[f"L{lv}"]
            if "error" in r:
                cell = {"level": lv, "name": lv_name, "state": "引擎错误", "cost": d["cost"], "best_cost": best_cost,
                        "reference_cost": ref_cost, "score": 0.0, "secs": None, "reason": r["error"],
                        "cheaper_than_best": False}
            else:
                passed = r.get("passed") is True
                cost = float(r["seats"][0]["deploy_cost"])
                sc = level_score_vs_best(cost if passed else None, best_cost, per_double, floor_pt)
                if passed:
                    passed_count += 1
                    passed_cost_sum += cost
                cell = {
                    "level": lv,
                    "name": lv_name,
                    "state": "过关" if passed else "没过",
                    "cost": cost,
                    "best_cost": best_cost,
                    "reference_cost": ref_cost,
                    "vs_best": round(cost / best_cost, 3) if passed and best_cost > 0 else None,
                    "cheaper_than_best": passed and cost < best_cost,
                    "score": round(sc, 4),
                    "secs": r.get("secs"),
                    "reason": r.get("reason"),
                    "digest": r.get("digest"),
                }
        level_cells[str(lv)] = cell
        level_scores_list.append(float(cell["score"]))

    lv_avg = mean(level_scores_list) or 0.0

    # 1v1
    duel_pts: list[float] = []
    opp_stats = {opp: {"win": 0, "draw": 0, "loss": 0, "points": 0.0, "games": 0} for opp in official_names}
    for k, t in plan_meta.items():
        if t["kind"] != "duel":
            continue
        r = batch_res[k]
        if "error" in r:
            continue
        seat = t["seats"].index(CHALLENGER_ID)
        opp = t["opp"]
        pt = 0.5 if r["winner"] < 0 else (1.0 if r["winner"] == seat else 0.0)
        duel_pts.append(pt)
        opp_stats[opp]["games"] += 1
        opp_stats[opp]["points"] += pt
        if pt == 1.0:
            opp_stats[opp]["win"] += 1
        elif pt == 0.5:
            opp_stats[opp]["draw"] += 1
        else:
            opp_stats[opp]["loss"] += 1

    # 混战
    melee_rows: list[dict] = []
    for k, t in plan_meta.items():
        if t["kind"] != "melee":
            continue
        r = batch_res[k]
        if "error" in r:
            continue
        seat = t["seats"].index(CHALLENGER_ID)
        tm = r["teams"][seat]
        melee_rows.append({
            "score": float(tm["score"]),
            "rank": float(tm["rank"]),
            "rank_pts": float(tm["rank_pts"]),
            "kill_pts": float(tm["kill_pts"]),
        })

    s1 = (100.0 * mean(duel_pts)) if duel_pts else None
    s2 = (100.0 * mean([x["score"] for x in melee_rows]) / 6.0) if melee_rows else None

    if not args.levels_only and s1 is not None and s2 is not None:
        adv_score = float(weights["1v1"]) * s1 + float(weights["混战"]) * s2
        total_score = float(weights["闯关"]) * lv_avg + float(weights["对抗"]) * adv_score
    elif not args.levels_only and (s1 is not None or s2 is not None):
        adv_score = s1 if s1 is not None else s2
        total_score = float(weights["闯关"]) * lv_avg + float(weights["对抗"]) * (adv_score or 0.0)
    else:
        adv_score = None
        total_score = None

    # 参照排名（插入官方 9 位选手原成绩，按总榜同分规则）
    ref_board = []
    for row in official_tot_board["rows"]:
        ref_board.append({
            "player": row["player"],
            "display": row["display"],
            "总分": float(row["总分"]),
            "闯关分": float(row["闯关分"]),
            "对抗分": float(row["对抗分"]),
            "1v1分": float(row["1v1分"]),
            "混战分": float(row["混战分"]),
            "过关数": int(row["过关数"]),
            "过关造价和": float(row["过关造价和"]),
            "is_challenger": False,
        })
    chal_rank = None
    if total_score is not None and adv_score is not None:
        ref_board.append({
            "player": CHALLENGER_ID,
            "display": args.name,
            "总分": total_score,
            "闯关分": lv_avg,
            "对抗分": adv_score,
            "1v1分": s1,
            "混战分": s2,
            "过关数": passed_count,
            "过关造价和": passed_cost_sum,
            "is_challenger": True,
        })
        ref_board.sort(key=lambda x: (-r6(x["总分"]), -x["过关数"], -r6(x["对抗分"]), x["过关造价和"]))
        for idx, row in enumerate(ref_board, 1):
            row["rank"] = idx
            if row["is_challenger"]:
                chal_rank = idx

    # 闯关单项参照排名
    lv_rank_rows = [{"display": r["display"], "闯关分": float(r["闯关分"]), "过关数": int(r["过关数"]), "is_challenger": False}
                    for r in official_lv_board["rows"]]
    lv_rank_rows.append({"display": args.name, "闯关分": lv_avg, "过关数": passed_count, "is_challenger": True})
    lv_rank_rows.sort(key=lambda r: (-r6(r["闯关分"]), -r["过关数"]))
    lv_ref_rank = next(i for i, r in enumerate(lv_rank_rows, 1) if r["is_challenger"])

    # 对抗单项参照排名
    adv_ref_rank = None
    s1_ref_rank = None
    s2_ref_rank = None
    if adv_score is not None and s1 is not None and s2 is not None:
        adv_list = [{"display": r["display"], "v": float(r["对抗分"]), "c": False} for r in official_adv_board["combined"]]
        adv_list.append({"display": args.name, "v": adv_score, "c": True})
        adv_list.sort(key=lambda r: -r6(r["v"]))
        adv_ref_rank = next(i for i, r in enumerate(adv_list, 1) if r["c"])

        s1_list = [{"display": r["display"], "v": float(r["1v1分"]), "c": False} for r in official_adv_board["duel"]]
        s1_list.append({"display": args.name, "v": s1, "c": True})
        s1_list.sort(key=lambda r: -r6(r["v"]))
        s1_ref_rank = next(i for i, r in enumerate(s1_list, 1) if r["c"])

        s2_list = [{"display": r["display"], "v": float(r["混战分"]), "c": False} for r in official_adv_board["melee"]]
        s2_list.append({"display": args.name, "v": s2, "c": True})
        s2_list.sort(key=lambda r: -r6(r["v"]))
        s2_ref_rank = next(i for i, r in enumerate(s2_list, 1) if r["c"])

    melee_summary = {
        "games": len(melee_rows),
        "avg_score": round(mean([x["score"] for x in melee_rows]), 4) if melee_rows else None,
        "avg_rank": round(mean([x["rank"] for x in melee_rows]), 4) if melee_rows else None,
        "avg_kill_pts": round(mean([x["kill_pts"] for x in melee_rows]), 4) if melee_rows else None,
        "firsts": sum(1 for x in melee_rows if x["rank"] == 1.0),
    }
    duel_summary = {
        "games": len(duel_pts),
        "win": duel_pts.count(1.0),
        "draw": duel_pts.count(0.5),
        "loss": duel_pts.count(0.0),
        "vs_opponents": {
            opp: {
                "display": disp[opp],
                **st,
            }
            for opp, st in opp_stats.items()
        },
    }

    report_obj = {
        "name": args.name,
        "submission_dir": str(sub_dir),
        "mode": "levels_only" if args.levels_only else "full",
        "platform_note": args.platform_note,
        "compiler": cxx_ver,
        "compile_flags": compile_flags(),
        "compile_ok": chal_ok,
        "commander_lines": cpp_lines,
        "workers": workers,
        "elapsed_s": elapsed_s,
        "sha256": sha_map,
        "deploys": deploys,
        "determinism_checks": determinism_checks,
        "health": health,
        "engine_errors": engine_errs,
        "scores": {
            "总分": round(total_score, 4) if total_score is not None else None,
            "闯关分": round(lv_avg, 4),
            "对抗分": round(adv_score, 4) if adv_score is not None else None,
            "1v1分": round(s1, 4) if s1 is not None else None,
            "混战分": round(s2, 4) if s2 is not None else None,
            "过关数": passed_count,
            "过关造价和": passed_cost_sum,
            "参照名次_总榜": chal_rank,
            "参照名次_闯关": lv_ref_rank,
            "参照名次_对抗": adv_ref_rank,
            "参照名次_1v1": s1_ref_rank,
            "参照名次_混战": s2_ref_rank,
        },
        "levels": level_cells,
        "duel": duel_summary if not args.levels_only else None,
        "melee": melee_summary if not args.levels_only else None,
    }

    # 9. 生成 Markdown 报告
    md = [f"# 第 10 集《纸上谈兵》同口径验收报告 — {args.name}", ""]
    if args.platform_note:
        md += [f"> **口径说明**：{args.platform_note}", ""]
    md += [
        f"- **评测模式**：{'仅闯关（--levels-only）' if args.levels_only else '完整（5 关 + 36 场 1v1 + 504 场四人混战）'}",
        f"- **编译器**：`{cxx_ver}`（参数 `{' '.join(compile_flags())}`）｜`commander.cpp`：`{cpp_lines}` 行（{'编译通过' if chal_ok else '编译失败'}）",
        f"- **布阵合法性**：{valid_cnt}/7 合法｜耗时 `{elapsed_s:.1f}s`（{workers} 线程）",
    ]
    if total_score is not None:
        md += [
            f"- **总分**：**{total_score:.1f}**（插入官方 9 人榜参照第 **{chal_rank} / 10** 名）",
            f"- **闯关分**：**{lv_avg:.1f}**（过 {passed_count}/5 关，过关造价和 {fmt_cost(passed_cost_sum)}，参照第 {lv_ref_rank}/10）",
            f"- **对抗分**：**{adv_score:.1f}**（参照第 {adv_ref_rank}/10）｜1v1：**{s1:.1f}**（{duel_summary['win']}胜 {duel_summary['draw']}平 {duel_summary['loss']}负，参照第 {s1_ref_rank}/10）｜混战：**{s2:.1f}**（场均 {fmt(melee_summary['avg_score'], 2)} 分 / 第 1 名 {melee_summary['firsts']}/{melee_summary['games']}，参照第 {s2_ref_rank}/10）",
        ]
    else:
        md += [
            f"- **闯关分**：**{lv_avg:.1f}**（过 {passed_count}/5 关，过关造价和 {fmt_cost(passed_cost_sum)}，参照第 {lv_ref_rank}/10）",
        ]
    md += [
        f"- **程序健康**：{health['matches']} 场｜超时 {health['timeouts']} 次（{health['timeout_matches']} 场）｜崩溃 {health['crash_matches']} 场｜首步最高 `{health['first_ms_max']} ms`｜单步最高 `{health['max_ms_max']} ms`｜均耗 `{health['avg_ms_mean']} ms`",
        "",
    ]

    if determinism_checks:
        md += [
            "## 跨平台确定性核对（对比官方 Windows 评测基准）",
            "",
            "| 基准对局 | 状态 | 官方 digest | 本机 digest | 官方 winner/passed | 本机 winner/passed | 官方用时 | 本机用时 |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for dc in determinism_checks:
            e, a = dc["expected"], dc["actual"] or {}
            ewp = f"{e.get('winner')}/{e.get('passed', '—')}"
            awp = f"{a.get('winner')}/{a.get('passed', '—')}"
            st_lbl = {"exact": "完全一致", "outcome_only": "胜负一致", "mismatch": "不一致", "error": "错误"}[dc["status"]]
            md.append(
                f"| `{dc['key']}` | {st_lbl} | `{e.get('digest')}` | `{a.get('digest', '—')}` | {ewp} | {awp} | {e.get('secs')}s | {a.get('secs', '—')}s |"
            )
        md.append("")

    md += [
        "## 闯关明细（对比官方 9 位选手各关全场最低造价）",
        "",
        f"算分规则：全场最低 100 分；比最低每贵一倍扣 {per_double:g} 分；过关保底 {floor_pt:g} 分；没过 0 分。",
        "",
        "| 关卡 | 状态 | 造价 | 官方最低 | 主办方参考 | 倍数 | 关卡分 | 结束原因 | 用时(s) |",
        "|---|---|---:|---:|---:|---:|---:|---|---:|",
    ]
    for lv in level_ids:
        c = level_cells[str(lv)]
        best_note = f"{fmt_cost(c['best_cost'])}" + ("（更省!）" if c.get("cheaper_than_best") else "")
        md.append(
            f"| 第{lv}关 {c['name']} | {c['state']} | {fmt_cost(c['cost'])} | {best_note} | {fmt_cost(c['reference_cost'])} | "
            f"{fmt(c.get('vs_best'), 2)} | {c['score']:.1f} | {(c.get('reason') or '—').replace('|', '/')} | {fmt(c.get('secs'))} |"
        )
    md.append("")

    if not args.levels_only and deploys["duel"]["state"] == "合法":
        md += [
            "## 1v1 对阵官方 9 位选手（每对 4 场：樱丘 / 河心洲 × 换座位）",
            "",
            "| 对手 | 胜 | 平 | 负 | 得分（满分 4） |",
            "|---|---:|---:|---:|---:|",
        ]
        for opp in official_names:
            st = opp_stats[opp]
            md.append(f"| {disp[opp]} | {st['win']} | {st['draw']} | {st['loss']} | {st['points']:g} |")
        md.append("")

    if not args.levels_only and deploys["melee"]["state"] == "合法":
        md += [
            "## 四人混战汇总（涨潮沙洲 · 84 组 × 6 座位 = 504 场）",
            "",
            f"- 场数：`{melee_summary['games']}`｜场均总分：`{fmt(melee_summary['avg_score'], 2)}` / 6｜平均名次：`{fmt(melee_summary['avg_rank'], 2)}`｜场均歼敌分：`{fmt(melee_summary['avg_kill_pts'], 2)}`｜第 1 名次数：`{melee_summary['firsts']}`｜混战分：**{fmt(s2)}**",
            "",
        ]

    if total_score is not None:
        md += [
            "## 总榜位置参考（插入官方 9 人原成绩）",
            "",
            "| 名次 | 选手 | 总分 | 闯关分 | 对抗分 | 1v1分 | 混战分 | 过关数 | 过关造价和 |",
            "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for row in ref_board:
            nm = f"**{row['display']}**" if row["is_challenger"] else row["display"]
            md.append(
                f"| {row['rank']} | {nm} | {row['总分']:.1f} | {row['闯关分']:.1f} | {row['对抗分']:.1f} | "
                f"{fmt(row['1v1分'])} | {fmt(row['混战分'])} | {row['过关数']} | {fmt_cost(row['过关造价和'])} |"
            )
        md.append("")

    if engine_errs:
        md += [
            "## 引擎超时场次（按 scoring.py 口径处理）",
            "",
            "| 场次 | 类型 | 地图 | 座位 | 错误 |",
            "|---|---|---|---|---|",
        ]
        for ee in engine_errs[:30]:
            md.append(f"| `{ee['key']}` | {ee['kind']} | {ee['map_name']} | {'、'.join(ee['seats'])} | `{ee['error']}` |")
        md.append("")

    md_text = "\n".join(md)
    (out_dir / "report.md").write_text(md_text, encoding="utf-8")
    (out_dir / "result.json").write_text(json.dumps(report_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(md_text)
    print(f"已写入：{out_dir / 'report.md'} 与 {out_dir / 'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
