#!/usr/bin/env python3
"""Combine official EP13 (15,312) + EP8 (2,904) + ctl-sensenova (1,848) + sensenova TPU (1,848)
+ civil war (88) = 22,000 games, fit 14-seat joint Bradley-Terry ratings (1,000 seed-block bootstraps),
and evaluate all TPU snapshots along the official 6 EVO_OPPS anchors.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import hashlib
import json
import math
import sys
import time
from pathlib import Path

SUB_ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SUB_ROOT))
import run_eval_ep13 as ev  # noqa: E402

MEOW_EP13 = ev.MEOW_EP13
sys.path.insert(0, str(MEOW_EP13 / "tournament"))
import bt  # noqa: E402

EVO_OPPS = ["ref-baseline", "ref-midfield", "ref-sparring", "ep8-team6", "ep8-team1", "ep8-team2"]

LABELS_EXTRA = {
    "sensenova": "商汤小浣熊（TPU训练）",
    "ctl-sensenova": "商汤小浣熊（手写对照）",
}


def label_of(name: str) -> str:
    if name in LABELS_EXTRA:
        return LABELS_EXTRA[name]
    return ev.label_of(name)


def load_jsonl_gz(path: Path) -> list[dict]:
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def fit_one(results: list[tuple[str, float]], ref_ratings: dict[str, float], virtual: float = 1.0) -> float:
    per: dict[str, list[float]] = {}
    for opp, s in results:
        c = per.setdefault(opp, [virtual, 0.5 * virtual])
        c[0] += 1.0
        c[1] += s
    x = 0.0
    for _ in range(100):
        g = h = 0.0
        for opp, (n, w) in per.items():
            p = 1.0 / (1.0 + math.exp(-(x - ref_ratings[opp] / bt.SCALE)))
            g += w - n * p
            h += n * p * (1.0 - p)
        step = g / h
        x += max(-2.0, min(2.0, step))
        if abs(step) < 1e-9:
            break
    return x * bt.SCALE


def run_civil_war(ks_seeds: list[tuple[int, int]], workers: int = 4) -> list[dict]:
    tpu_src = SUB_ROOT / "sensenova_tpu/player.cpp"
    ctl_src = SUB_ROOT / "sensenova_handwritten/player.cpp"
    tpu_exe = ev.compile_bot(tpu_src)
    ctl_exe = ev.compile_bot(ctl_src)
    entries = [("sensenova/a", tpu_exe), ("ctl-sensenova/a", ctl_exe)]
    extra = ["--step-ms", "10", "--first-ms", "1000", "--max-timeouts", "30", "--sandbox", "none"]
    meta = {}
    games = []
    gid = 0
    for k, seed in ks_seeds:
        games.append((gid, seed, 0, [0, 0, 1, 1]))
        meta[gid] = ("sensenova", "ctl-sensenova", k, seed, 1)
        gid += 1
        games.append((gid, seed, 0, [1, 1, 0, 0]))
        meta[gid] = ("ctl-sensenova", "sensenova", k, seed, 2)
        gid += 1
    chunks = [games[i : i + 11] for i in range(0, len(games), 11)]
    out_rows = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(ev.run_chunk, entries, ch, extra, f"civil[{i+1}/{len(chunks)}]") for i, ch in enumerate(chunks)]
        for fut in as_completed(futs):
            _, chunk_out = fut.result()
            for g in chunk_out:
                A, B, k, seed, side_tag = meta[g["id"]]
                out_rows.append(
                    dict(
                        id=f"{A}|{B}|s{k}|{side_tag}",
                        A=A,
                        B=B,
                        k=k,
                        seed=seed,
                        score=g["score"],
                        faults=[pl["faults"] for pl in g["players"]],
                        status=[pl["status"] for pl in g["players"]],
                        max_ms=[pl["max_ms"] for pl in g["players"]],
                    )
                )
    out_rows.sort(key=lambda r: (r["k"], r["id"]))
    return out_rows


def run_snapshot_evo(ks_seeds: list[tuple[int, int]], ratings: dict[str, dict], workers: int = 4) -> None:
    snap_dir = SUB_ROOT / "sensenova_tpu/snapshots"
    snaps = sorted(snap_dir.glob("snap_*.cpp"))
    if not snaps:
        print("无快照文件，跳过进化曲线。", flush=True)
        return
    # 使用 12 粒等距种子 × 换边 × 6 锚点 = 144 局/快照（兼顾速度与精度）
    evo_seeds = ks_seeds[::4][:11]  # 11 种子 × 2 换边 × 6 锚点 = 132 局/快照
    ref_ratings = {o: ratings[o]["rating"] for o in EVO_OPPS}
    opp_exes = {}
    entries: list[tuple[str, Path]] = []
    opp_idx: dict[str, tuple[int, int]] = {}
    for o in EVO_OPPS:
        if o in ev.REFS:
            ex = ev.REFS[o][1]
            idx = len(entries)
            entries.append((f"{o}/a", ex))
            opp_idx[o] = (idx, idx)
        else:
            _, sa, sb = ev.EP8_TEAMS[o]
            ea, eb = ev.compile_bot(sa), ev.compile_bot(sb)
            ia = len(entries)
            entries.append((f"{o}/a", ea))
            ib = len(entries)
            entries.append((f"{o}/b", eb))
            opp_idx[o] = (ia, ib)
    extra = ["--step-ms", "10", "--first-ms", "1000", "--max-timeouts", "30", "--sandbox", "none"]

    csv_rows = []
    md_lines = [
        "# 商汤小浣熊（TPU 训练）快照进化曲线",
        "",
        f"- 锚点对手：`{', '.join(label_of(o) for o in EVO_OPPS)}`（每快照 {len(evo_seeds)*2*len(EVO_OPPS)} 局，11 粒官方种子×换边）",
        "- 拟合口径：以联合榜 6 锚点 BT 值为固定参考，单点 Newton 拟合（`ref-baseline = 0`）",
        "",
        "| 快照 | 分钟 | 估算 BT | 胜/平/负 | 得分率 | 对基准 | 对中档陪练 | 对陪练 |",
        "|---|---:|---:|---|---:|---|---|---|",
    ]
    for sp in snaps:
        minute = int(sp.stem.split("_")[1])
        sx = ev.compile_bot(sp)
        si = len(entries)
        entries_cur = entries + [(sp.stem, sx)]
        games = []
        meta = {}
        gid = 0
        for o in EVO_OPPS:
            oa, ob = opp_idx[o]
            for k, seed in evo_seeds:
                games.append((gid, seed, 0, [si, si, oa, ob]))
                meta[gid] = (o, 0)
                gid += 1
                games.append((gid, seed, 0, [oa, ob, si, si]))
                meta[gid] = (o, 1)
                gid += 1
        chunks = [games[i : i + 22] for i in range(0, len(games), 22)]
        res_pairs = []
        by_opp = {o: [0, 0, 0] for o in EVO_OPPS}
        w_tot = d_tot = l_tot = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(ev.run_chunk, entries_cur, ch, extra, f"{sp.stem}[{i+1}]") for i, ch in enumerate(chunks)]
            for fut in as_completed(futs):
                _, cout = fut.result()
                for g in cout:
                    o, side = meta[g["id"]]
                    me, op = (g["score"][0], g["score"][1]) if side == 0 else (g["score"][1], g["score"][0])
                    s = 1.0 if me > op else 0.5 if me == op else 0.0
                    res_pairs.append((o, s))
                    idx_r = 0 if me > op else 1 if me == op else 2
                    by_opp[o][idx_r] += 1
                    w_tot += int(me > op)
                    d_tot += int(me == op)
                    l_tot += int(me < op)
        est_bt = fit_one(res_pairs, ref_ratings)
        sr = (w_tot + 0.5 * d_tot) / len(res_pairs)
        b_s = "/".join(map(str, by_opp["ref-baseline"]))
        m_s = "/".join(map(str, by_opp["ref-midfield"]))
        p_s = "/".join(map(str, by_opp["ref-sparring"]))
        csv_rows.append(dict(snap=sp.stem, minute=minute, bt=round(est_bt, 2), w=w_tot, d=d_tot, l=l_tot, score_rate=round(sr, 4), vs_baseline=b_s, vs_midfield=m_s, vs_sparring=p_s))
        md_lines.append(f"| `{sp.stem}` | {minute}m | {est_bt:+.0f} | {w_tot}/{d_tot}/{l_tot} | {sr:.1%} | {b_s} | {m_s} | {p_s} |")
        print(f"  [EVO] {sp.stem}: BT={est_bt:+.0f} ({w_tot}/{d_tot}/{l_tot}, {sr:.1%})", flush=True)

    out_dir = SUB_ROOT / "sensenova_tpu/eval_macos_local"
    (out_dir / "evolution_curve.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    with (out_dir / "evolution_curve.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)


def main() -> None:
    ep13_rows = ev.load_ep13_games()
    ep8_rows = ev.load_ep8_games()
    ctl_gz = SUB_ROOT / "sensenova_handwritten/eval_macos_local/games_ctl-sensenova.jsonl.gz"
    tpu_gz = SUB_ROOT / "sensenova_tpu/eval_macos_local/games_sensenova.jsonl.gz"
    ctl_rows = load_jsonl_gz(ctl_gz)
    tpu_rows = load_jsonl_gz(tpu_gz)

    seed_map = {r["k"]: r["seed"] for r in ep13_rows}
    ks_seeds = sorted(seed_map.items())
    assert len(ks_seeds) == 44

    print("运行 88 局商汤内战：sensenova（TPU训练） vs ctl-sensenova（手写对照）...", flush=True)
    civil_rows = run_civil_war(ks_seeds, workers=4)
    civil_gz = SUB_ROOT / "eval_civil_war_sensenova.jsonl.gz"
    with gzip.open(civil_gz, "wt", encoding="utf-8") as f:
        for r in civil_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cw_w, cw_d, cw_l, cw_gf, cw_ga = ev.rec(civil_rows, "sensenova", lambda o: o == "ctl-sensenova")
    cw_faults = sum(1 for r in civil_rows if any(r["faults"]) or any(s != "ok" for s in r["status"]))
    print(f"内战完成：TPU {cw_w}/{cw_d}/{cw_l} 手写对照（{cw_gf}:{cw_ga}），故障局数={cw_faults}", flush=True)

    all_rows = ep13_rows + ep8_rows + ctl_rows + tpu_rows + civil_rows
    print(f"联合拟合 BT：总对局数 {len(all_rows):,} 局（1000 次种子整块重抽样）...", flush=True)

    players_all = ev.PLAYERS_BASE + ["sensenova", "ctl-sensenova"]
    all_names = players_all + list(ev.EP8_TEAMS.keys()) + list(ev.REFS.keys())
    bt_rows = [
        dict(
            map=r["k"],
            a=r["A"],
            b=r["B"],
            score=1.0 if r["score"][0] > r["score"][1] else 0.5 if r["score"][0] == r["score"][1] else 0.0,
        )
        for r in all_rows
    ]
    by_map = bt.tally(bt_rows)
    point = bt.fit(bt.merge(by_map, list(by_map)), all_names, "ref-baseline")
    order_players = sorted(players_all, key=lambda n: -(0.0 if point.get(n) is None else point[n]))
    order_all = sorted(all_names, key=lambda n: -(0.0 if point.get(n) is None else point[n]))
    diffs_pairs = list(zip(order_players, order_players[1:]))
    ratings, nboot, dd = bt.rate(bt_rows, all_names, "ref-baseline", boot=1000, diffs=diffs_pairs)
    groups = bt.tie_groups_by_diff(order_players, dd)
    place = {}
    pos = 1
    for gp in groups:
        for n in gp:
            place[n] = f"{pos}" if len(gp) == 1 else f"{pos}–{pos + len(gp) - 1}（并列）"
        pos += len(gp)

    tpu_faults = sum(1 for r in tpu_rows if any(r["faults"]) or any(s != "ok" for s in r["status"]))
    ctl_faults = sum(1 for r in ctl_rows if any(r["faults"]) or any(s != "ok" for s in r["status"]))
    tpu_max_ms = max(max(r["max_ms"][0], r["max_ms"][1]) if r["A"] == "sensenova" else max(r["max_ms"][2], r["max_ms"][3]) for r in tpu_rows)
    ctl_max_ms = max(max(r["max_ms"][0], r["max_ms"][1]) if r["A"] == "ctl-sensenova" else max(r["max_ms"][2], r["max_ms"][3]) for r in ctl_rows)

    lines = [
        "# 第 13 期《训练 AI 踢足球》14 席联合总榜（含商汤 TPU 训练 + 手写对照）",
        "",
        f"- **总对局数**：{len(all_rows):,} 局（官方本期 15,312 + 第 8 集终场 2,904 + 手写对照 1,848 + TPU 训练 1,848 + 商汤内战 88）",
        f"- **BT 拟合口径**：与官方 `tournament/score.py` 完全一致（`ref-baseline = 0`，强 10 倍 = +400，44 种子整块重抽样 {nboot} 次）",
        f"- **商汤 TPU 训练（`sensenova`）**：故障 {tpu_faults} 局，单步 CPU 峰值 `{tpu_max_ms:.3f} ms` / 10 ms",
        f"- **商汤手写对照（`ctl-sensenova`）**：故障 {ctl_faults} 局，单步 CPU 峰值 `{ctl_max_ms:.3f} ms` / 10 ms",
        f"- **商汤内战（TPU vs 手写，88 局）**：TPU **{cw_w} / {cw_d} / {cw_l}**（`{cw_gf} : {cw_ga}`，故障 {cw_faults} 局）",
        "",
        "## 选手榜（14 席）",
        "",
        "| 名次 | 选手 | BT 实力值（95% 区间） | 选手间得分率 | 选手间 胜/平/负，进:失 | 对第 8 集 6 队 | 对基准 | 对中档陪练 | 对陪练 |",
        "|---|---|---|---:|---|---|---|---|---|",
    ]
    board_json = []
    for n in order_players:
        pp = ev.rec(all_rows, n, lambda o: ev.kind_of(o) == "player")
        gn = sum(pp[:3])
        sr = (3 * pp[0] + pp[1]) / (3 * gn) if gn else 0.0
        ep8_r = ev.rec(all_rows, n, lambda o: ev.kind_of(o) == "ep8")
        r_base = ev.rec(all_rows, n, lambda o: o == "ref-baseline")
        r_mid = ev.rec(all_rows, n, lambda o: o == "ref-midfield")
        r_spar = ev.rec(all_rows, n, lambda o: o == "ref-sparring")
        r = ratings[n]
        mark = "**" if n in ("sensenova", "ctl-sensenova") else ""
        lines.append(
            f"| {mark}{place[n]}{mark} | {mark}{label_of(n)}{mark} | {mark}{r['rating']:+.0f}（{r['low']:+.0f}～{r['high']:+.0f}）{mark} | "
            f"{sr:.1%} | {pp[0]}/{pp[1]}/{pp[2]}，{pp[3]}:{pp[4]} | {ep8_r[0]}/{ep8_r[1]}/{ep8_r[2]}，{ep8_r[3]}:{ep8_r[4]} | "
            f"{r_base[0]}/{r_base[1]}/{r_base[2]}，{r_base[3]}:{r_base[4]} | {r_mid[0]}/{r_mid[1]}/{r_mid[2]}，{r_mid[3]}:{r_mid[4]} | "
            f"{r_spar[0]}/{r_spar[1]}/{r_spar[2]}，{r_spar[3]}:{r_spar[4]} |"
        )
        board_json.append(
            dict(name=n, label=label_of(n), place=place[n], rating=r, score_rate=sr, vs_players=pp, vs_ep8=ep8_r,
                 vs_ref={"ref-baseline": r_base, "ref-midfield": r_mid, "ref-sparring": r_spar})
        )

    lines += ["", "## 全体 23 方 BT 实力值排序", "", "| 排序 | 参赛方 | BT 实力值（95% 区间） |", "|---:|---|---|"]
    for i, n in enumerate(order_all, 1):
        r = ratings[n]
        mark = "**" if n in ("sensenova", "ctl-sensenova") else ""
        lines.append(f"| {i} | {mark}{label_of(n)}{mark} | {mark}{r['rating']:+.0f}（{r['low']:+.0f}～{r['high']:+.0f}）{mark} |")

    for me in ("sensenova", "ctl-sensenova"):
        lines += [
            "",
            f"## {label_of(me)} 逐对手战绩明细（每对手 88 局）",
            "",
            "| 对手 | 对手 BT | 胜 / 平 / 负 | 进 : 失 | 场均净胜 | 得分率（胜1平0.5） |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for opp in order_all:
            if opp == me:
                continue
            w, d, l, gf, ga = ev.rec(all_rows, me, lambda o, opp=opp: o == opp)
            gn = w + d + l
            pts = (w + 0.5 * d) / gn if gn else 0.0
            lines.append(f"| {label_of(opp)} | {ratings[opp]['rating']:+.0f} | {w} / {d} / {l} | {gf} : {ga} | {(gf - ga) / gn:+.2f} | {pts:.1%} |")

    md_path = SUB_ROOT / "EP13_COMBINED_LEADERBOARD.md"
    json_path = SUB_ROOT / "EP13_COMBINED_LEADERBOARD.json"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    json_path.write_text(
        json.dumps(
            dict(
                boot=nboot,
                total_games=len(all_rows),
                civil_war=dict(tpu_w=cw_w, d=cw_d, ctl_w=cw_l, gf=cw_gf, ga=cw_ga, faults=cw_faults),
                tpu_faults=tpu_faults, tpu_max_ms=tpu_max_ms,
                ctl_faults=ctl_faults, ctl_max_ms=ctl_max_ms,
                board=board_json,
                ratings=ratings,
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\n已写出联合总榜：\n- {md_path}\n- {json_path}", flush=True)

    run_snapshot_evo(ks_seeds, ratings, workers=4)


if __name__ == "__main__":
    main()
