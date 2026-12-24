#!/usr/bin/env python3
"""macOS 本地复现 EP13《训练 AI 踢足球》官方全循环补赛评测：
让商汤小浣熊（手写对照，ctl-sensenova）与官方全部 21 方（12 位 EP13 选手 + 6 支第 8 集终场队 + 3 档内置陪练）
在官方完全一致的 44 粒种子 × 换边（每对手 88 局，共 1,848 局）上打满全循环，
并合入官方 15,312 局 + 第 8 集终场 2,904 局（共 20,064 局）联合拟合 Bradley-Terry 实力值与正式榜单。
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

MEOW_ROOT = Path("/Users/zhoulin5/Downloads/meow-ai-arena")
MEOW_EP13 = MEOW_ROOT / "soccer-train"
MEOW_EP8 = MEOW_ROOT / "soccer"
MAC_WS = Path("/Users/zhoulin5/RaccoonWork/soccer_train_ep13/workspace")
SUB_ROOT = Path(__file__).resolve().parent

sys.dont_write_bytecode = True
sys.path.insert(0, str(MAC_WS))
import build  # noqa: E402
import match  # noqa: E402

sys.path.insert(0, str(MEOW_EP13 / "tournament"))
import bt  # noqa: E402

EP13_BOT_MAP = {
    "astra": MEOW_EP13 / "bots/gpt-6.2-astra/player.cpp",
    "deepseek": MEOW_EP13 / "bots/deepseek-v4.1-flash/player.cpp",
    "doubao": MEOW_EP13 / "bots/doubao-seed-evolving/player.cpp",
    "glm": MEOW_EP13 / "bots/glm-5.4/player.cpp",
    "kimi": MEOW_EP13 / "bots/kimi-k3.1-pro/player.cpp",
    "neon": MEOW_EP13 / "bots/gemini-4-neon/player.cpp",
    "opus": MEOW_EP13 / "bots/claude-opus-5.5/player.cpp",
    "qwen": MEOW_EP13 / "bots/qwen4-max-preview/player.cpp",
    "minimax": MEOW_EP13 / "bots/minimax-m4/player.cpp",
    "ctl-astra": MEOW_EP13 / "control/gpt-6.2-astra/player.cpp",
    "ctl-deepseek": MEOW_EP13 / "control/deepseek-v4.1-flash/player.cpp",
    "ctl-neon": MEOW_EP13 / "control/gemini-4-neon/player.cpp",
}

EP8_TEAMS = {
    "ep8-team4": ("第8集第1名 Astra×Terra", MEOW_EP8 / "bots/half2/team4_a.cpp", MEOW_EP8 / "bots/half2/team4_b.cpp"),
    "ep8-team3": ("第8集第2名 Argon×豆包", MEOW_EP8 / "bots/half2/team3_a.cpp", MEOW_EP8 / "bots/half2/team3_b.cpp"),
    "ep8-team5": ("第8集第3名 Opus×GLM", MEOW_EP8 / "bots/half2/team5_a.cpp", MEOW_EP8 / "bots/half2/team5_b.cpp"),
    "ep8-team6": ("第8集第4名 DeepSeek×Haiku", MEOW_EP8 / "bots/half2/team6_a.cpp", MEOW_EP8 / "bots/half2/team6_b.cpp"),
    "ep8-team1": ("第8集第5名 Grok×混元", MEOW_EP8 / "bots/half2/team1_a.cpp", MEOW_EP8 / "bots/half2/team1_b.cpp"),
    "ep8-team2": ("第8集第6名 Kimi×Step", MEOW_EP8 / "bots/half2/team2_a.cpp", MEOW_EP8 / "bots/half2/team2_b.cpp"),
}

REFS = {
    "ref-baseline": ("基准", MAC_WS / "bots/baseline.exe"),
    "ref-midfield": ("中档陪练", MAC_WS / "bots/midfield.exe"),
    "ref-sparring": ("陪练", MAC_WS / "bots/sparring.exe"),
}

PLAYERS_BASE = [
    "astra", "deepseek", "doubao", "glm", "kimi", "neon", "opus", "qwen",
    "ctl-astra", "ctl-deepseek", "ctl-neon", "minimax",
]


def label_of(name: str) -> str:
    if name == "ctl-sensenova":
        return "商汤小浣熊（手写对照）"
    if name == "minimax":
        return "MiniMax M4"
    if name.startswith("ctl-"):
        return f"{name[4:]}（手写对照）"
    if name in EP8_TEAMS:
        return EP8_TEAMS[name][0]
    if name in REFS:
        return REFS[name][0]
    return name


def kind_of(name: str) -> str:
    if name in EP8_TEAMS:
        return "ep8"
    if name in REFS:
        return "ref"
    return "player"


def load_ep13_games() -> list[dict]:
    path = MEOW_EP13 / "results/games.jsonl.gz"
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_ep8_games() -> list[dict]:
    path = MEOW_EP8 / "results/final/results.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    rows = []
    for r in data["games"]:
        a = r["A"] if r["A"].startswith("ref-") else "ep8-" + r["A"]
        b = r["B"] if r["B"].startswith("ref-") else "ep8-" + r["B"]
        rows.append(dict(id="ep8:" + r["id"], A=a, B=b, k=r["k"], seed=r["seed"], score=r["score"], source="ep8"))
    return rows


def run_chunk(entries: list[tuple[str, Path]], chunk_games: list[tuple], extra: list[str], label: str) -> tuple[str, list[dict]]:
    lines = [f"BOT {i} {n} {p}" for i, (n, p) in enumerate(entries)]
    lines += [f"GAME {gid} {seed} {fk} " + " ".join(str(x) for x in seats) for gid, seed, fk, seats in chunk_games]
    payload = "\n".join(lines) + "\n"
    cmd = [str(match.arena_exe()), "batch", "--workers", "1", *match.with_sandbox(extra)]
    last_err = None
    for attempt in range(1, 5):
        try:
            r = subprocess.run(
                cmd,
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
            )
        except subprocess.TimeoutExpired:
            print(f"  [重试 {attempt}/4] {label} 超过 300s，重跑...", flush=True)
            last_err = f"[{label}] 多次超时"
            continue
        if r.returncode != 0:
            raise match.ArenaError(f"[{label}] arena 退出码 {r.returncode}：{r.stderr[-1000:]}")
        out = [json.loads(ln) for ln in r.stdout.splitlines() if ln.startswith("{")]
        probs = match.check_results(out, [g[0] for g in chunk_games])
        if probs:
            raise match.ArenaError(f"[{label}] 结果不完整：" + "；".join(probs), out)
        return label, out
    raise match.ArenaError(last_err or f"[{label}] 失败")


def rec(rows: list[dict], name: str, opp_filter) -> list[int]:
    w = d = l = gf = ga = 0
    for r in rows:
        if name not in (r["A"], r["B"]):
            continue
        o = r["B"] if r["A"] == name else r["A"]
        if not opp_filter(o):
            continue
        me, op = (r["score"][0], r["score"][1]) if r["A"] == name else (r["score"][1], r["score"][0])
        w += int(me > op)
        d += int(me == op)
        l += int(me < op)
        gf += me
        ga += op
    return [w, d, l, gf, ga]


def compile_bot(src: Path) -> Path:
    try:
        return build.compile_cpp(src, quiet=True)
    except build.BuildError:
        if sys.platform != "darwin":
            raise
    import shutil
    import tempfile

    src = Path(src).resolve()
    cxx = build.find_compiler()
    if not cxx:
        raise build.BuildError("未找到 C++ 编译器")
    data = src.read_bytes()
    hdr = (build.KIT / "soccer.hpp").read_bytes()
    flags = ["-arch", "x86_64", "-std=c++17", "-O2", "-Wl,-stack_size,0x4000000"]
    key = hashlib.sha256(data + hdr + " ".join(flags).encode()).hexdigest()[:16]
    build.BUILD.mkdir(exist_ok=True)
    cached = build.BUILD / f"{src.stem}-{key}-x86_64.exe"
    if not cached.is_file():
        work = Path(tempfile.mkdtemp(prefix="cx86-", dir=build.BUILD))
        try:
            (work / "player.cpp").write_bytes(data)
            (work / "soccer.hpp").write_bytes(hdr)
            shim_dir = work / "_sysinc" / "bits"
            shim_dir.mkdir(parents=True, exist_ok=True)
            (shim_dir / "stdc++.h").write_text(build.BITS_STDCPP_SHIM, encoding="utf-8")
            r = subprocess.run(
                [cxx, *flags, "-isystem", str(work / "_sysinc"), "player.cpp", "-o", "player.exe"],
                cwd=work,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
            )
            if r.returncode != 0 or not (work / "player.exe").is_file():
                raise build.BuildError(f"x86_64 回退编译失败（{src.name}）：\n{(r.stderr or r.stdout)[-2000:]}")
            (work / "player.exe").chmod(0o755)
            cached.write_bytes((work / "player.exe").read_bytes())
            cached.chmod(0o755)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    print(f"  [x86_64/Rosetta] {src.parent.name}/{src.name} -> {cached.name}", flush=True)
    return cached


def main() -> None:
    ap = argparse.ArgumentParser(description="EP13 2v2 足球官方口径补赛与联合榜单评测")
    ap.add_argument("--bot", default=str(SUB_ROOT / "sensenova_handwritten/player.cpp"))
    ap.add_argument("--name", default="ctl-sensenova")
    ap.add_argument("--out", default=str(SUB_ROOT / "sensenova_handwritten/eval_macos_local"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk-size", type=int, default=22)
    ap.add_argument("--boot", type=int, default=1000)
    args = ap.parse_args()

    me_name = args.name
    me_src = Path(args.bot).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    ep13_rows = load_ep13_games()
    ep8_rows = load_ep8_games()

    # 提取官方完全一致的 44 组 (k, seed)
    seed_map = {}
    for r in ep13_rows:
        seed_map[r["k"]] = r["seed"]
    ks_seeds = sorted(seed_map.items())
    assert len(ks_seeds) == 44, f"期望 44 粒种子，实际 {len(ks_seeds)}"

    print(f"参赛程序：{me_src}（{me_name}）", flush=True)
    print(f"对手：21 方（12 EP13 选手 + 6 第 8 集终场队 + 3 内置陪练）× 44 种子 × 换边 = {21 * 44 * 2} 局", flush=True)
    print(f"正式 CPU 预算：10 ms/步（第 0 步 1000 ms），并行 {args.workers} 进程\n", flush=True)

    t0 = time.time()
    exes: dict[str, tuple[Path, Path]] = {}
    me_exe = compile_bot(me_src)
    exes[me_name] = (me_exe, me_exe)

    for opp, src in EP13_BOT_MAP.items():
        exe = compile_bot(src)
        exes[opp] = (exe, exe)
    for opp, (_, src_a, src_b) in EP8_TEAMS.items():
        exes[opp] = (compile_bot(src_a), compile_bot(src_b))
    for opp, (_, exe) in REFS.items():
        if not exe.is_file():
            raise SystemExit(f"缺少参考 bot：{exe}")
        exes[opp] = (exe, exe)

    match.arena_exe()
    print(f"全部 22 方编译就绪（{time.time() - t0:.1f}s），开始正式 1,848 局补赛...", flush=True)

    # 构建 entries 列表
    entries: list[tuple[str, Path]] = []
    idx_pair: dict[str, tuple[int, int]] = {}
    for name, (ea, eb) in exes.items():
        ia = len(entries)
        entries.append((f"{name}/a", ea))
        if eb == ea:
            ib = ia
        else:
            ib = len(entries)
            entries.append((f"{name}/b", eb))
        idx_pair[name] = (ia, ib)

    opponents = PLAYERS_BASE + list(EP8_TEAMS.keys()) + list(REFS.keys())
    extra = ["--step-ms", "10", "--first-ms", "1000", "--max-timeouts", "30", "--sandbox", "none"]

    # 构建所有对局
    meta: dict[int, tuple[str, str, int, int, int]] = {}
    tasks: list[tuple[str, list[tuple]]] = []
    gid = 0
    for opp in opponents:
        opp_games = []
        ma, mb = idx_pair[me_name]
        oa, ob = idx_pair[opp]
        for k, seed in ks_seeds:
            # side 0: me as A, opp as B
            opp_games.append((gid, seed, 0, [ma, mb, oa, ob]))
            meta[gid] = (me_name, opp, k, seed, 1)
            gid += 1
            # side 1: opp as A, me as B
            opp_games.append((gid, seed, 0, [oa, ob, ma, mb]))
            meta[gid] = (opp, me_name, k, seed, 2)
            gid += 1
        for i in range(0, len(opp_games), args.chunk_size):
            chunk = opp_games[i : i + args.chunk_size]
            tasks.append((f"{opp}[{i // args.chunk_size + 1}/{(len(opp_games) + args.chunk_size - 1) // args.chunk_size}]", chunk))

    t1 = time.time()
    new_rows: list[dict] = []
    done_games = 0
    total_games = gid
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_chunk, entries, chunk, extra, lbl) for lbl, chunk in tasks]
        for fut in as_completed(futs):
            lbl, chunk_out = fut.result()
            for g in chunk_out:
                A, B, k, seed, side_tag = meta[g["id"]]
                new_rows.append(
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
            done_games += len(chunk_out)
            if done_games % 88 == 0 or done_games == total_games:
                print(f"  进度：{done_games}/{total_games} 局（{time.time() - t1:.1f}s，刚完成 {lbl}）", flush=True)

    new_rows.sort(key=lambda r: (r["k"], r["id"]))
    games_gz = out_dir / f"games_{me_name}.jsonl.gz"
    with gzip.open(games_gz, "wt", encoding="utf-8") as f:
        for r in new_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    fault_games = sum(1 for r in new_rows if any(f for f in r["faults"]) or any(s != "ok" for s in r["status"]))
    me_max_ms = max(
        max(r["max_ms"][0], r["max_ms"][1]) if r["A"] == me_name else max(r["max_ms"][2], r["max_ms"][3])
        for r in new_rows
    )
    print(f"\n全部 {len(new_rows)} 局完成（耗时 {time.time() - t1:.1f}s），故障局数：{fault_games}，我方单步峰值：{me_max_ms:.3f} ms。\n", flush=True)

    # 联合拟合 BT（20,064 局）
    all_rows = ep13_rows + new_rows + ep8_rows
    players_all = PLAYERS_BASE + [me_name]
    all_names = players_all + list(EP8_TEAMS.keys()) + list(REFS.keys())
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
    order_players = sorted(players_all, key=lambda n: -(point.get(n) or -1e9))
    order_all = sorted(all_names, key=lambda n: -(point.get(n) or -1e9))
    diffs_pairs = list(zip(order_players, order_players[1:]))
    ratings, nboot, dd = bt.rate(bt_rows, all_names, "ref-baseline", boot=args.boot, diffs=diffs_pairs)
    groups = bt.tie_groups_by_diff(order_players, dd)

    place = {}
    pos = 1
    for gp in groups:
        for n in gp:
            place[n] = f"{pos}" if len(gp) == 1 else f"{pos}–{pos + len(gp) - 1}（并列）"
        pos += len(gp)

    # 生成 Markdown 报告
    lines = [
        f"# 第 13 期《训练 AI 踢足球》联合排行榜（加入 {label_of(me_name)}）",
        "",
        f"- **总对局数**：{len(all_rows):,} 局（官方本期 15,312 局 + 新增 `{me_name}` 全循环 1,848 局 + 第 8 集终场 2,904 局）",
        f"- **新增对局故障**：{fault_games} 局（`{me_name}` 单步 CPU 峰值 {me_max_ms:.3f} ms / 预算 10 ms）",
        f"- **BT 拟合口径**：与官方 `tournament/score.py` 完全一致（`ref-baseline = 0`，强 10 倍 = +400，44 种子整块重抽样 {nboot} 次）",
        f"- **源码 SHA-256**：`{hashlib.sha256(me_src.read_bytes()).hexdigest()}`",
        "",
        "## 选手榜（13 席）",
        "",
        "| 名次 | 选手 | BT 实力值（95% 区间） | 选手间得分率 | 选手间 胜/平/负，进:失 | 对第 8 集 6 队 | 对基准 | 对中档陪练 | 对陪练 |",
        "|---|---|---|---:|---|---|---|---|---|",
    ]
    board_json = []
    for n in order_players:
        pp = rec(all_rows, n, lambda o: kind_of(o) == "player")
        gn = sum(pp[:3])
        sr = (3 * pp[0] + pp[1]) / (3 * gn) if gn else 0.0
        ep8_r = rec(all_rows, n, lambda o: kind_of(o) == "ep8")
        r_base = rec(all_rows, n, lambda o: o == "ref-baseline")
        r_mid = rec(all_rows, n, lambda o: o == "ref-midfield")
        r_spar = rec(all_rows, n, lambda o: o == "ref-sparring")
        r = ratings[n]
        mark = "**" if n == me_name else ""
        lines.append(
            f"| {mark}{place[n]}{mark} | {mark}{label_of(n)}{mark} | {mark}{r['rating']:+.0f}（{r['low']:+.0f}～{r['high']:+.0f}）{mark} | "
            f"{sr:.1%} | {pp[0]}/{pp[1]}/{pp[2]}，{pp[3]}:{pp[4]} | {ep8_r[0]}/{ep8_r[1]}/{ep8_r[2]}，{ep8_r[3]}:{ep8_r[4]} | "
            f"{r_base[0]}/{r_base[1]}/{r_base[2]}，{r_base[3]}:{r_base[4]} | {r_mid[0]}/{r_mid[1]}/{r_mid[2]}，{r_mid[3]}:{r_mid[4]} | "
            f"{r_spar[0]}/{r_spar[1]}/{r_spar[2]}，{r_spar[3]}:{r_spar[4]} |"
        )
        board_json.append(
            dict(
                name=n, label=label_of(n), place=place[n], rating=r, score_rate=sr,
                vs_players=pp, vs_ep8=ep8_r,
                vs_ref={"ref-baseline": r_base, "ref-midfield": r_mid, "ref-sparring": r_spar},
            )
        )

    lines += [
        "",
        "## 全体 22 方 BT 实力值排序",
        "",
        "| 排序 | 参赛方 | BT 实力值（95% 区间） |",
        "|---:|---|---|",
    ]
    for i, n in enumerate(order_all, 1):
        r = ratings[n]
        mark = "**" if n == me_name else ""
        lines.append(f"| {i} | {mark}{label_of(n)}{mark} | {mark}{r['rating']:+.0f}（{r['low']:+.0f}～{r['high']:+.0f}）{mark} |")

    lines += [
        "",
        f"## {label_of(me_name)} 逐对手战绩明细（每对手 88 局）",
        "",
        "| 对手 | 对手 BT | 胜 / 平 / 负 | 进 : 失 | 场均净胜 | 得分率（胜1平0.5） |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    h2h_json = {}
    for opp in order_all:
        if opp == me_name:
            continue
        w, d, l, gf, ga = rec(new_rows, me_name, lambda o, opp=opp: o == opp)
        gn = w + d + l
        pts = (w + 0.5 * d) / gn if gn else 0.0
        lines.append(f"| {label_of(opp)} | {ratings[opp]['rating']:+.0f} | {w} / {d} / {l} | {gf} : {ga} | {(gf - ga) / gn:+.2f} | {pts:.1%} |")
        h2h_json[opp] = dict(label=label_of(opp), w=w, d=d, l=l, gf=gf, ga=ga, score_rate=pts)

    md_text = "\n".join(lines) + "\n"
    md_path = out_dir / "leaderboard_ep13_with_sensenova.md"
    json_path = out_dir / "leaderboard_ep13_with_sensenova.json"
    md_path.write_text(md_text, encoding="utf-8")
    json_path.write_text(
        json.dumps(
            dict(
                me=me_name,
                boot=nboot,
                total_games=len(all_rows),
                new_games=len(new_rows),
                fault_games=fault_games,
                me_max_ms=me_max_ms,
                board=board_json,
                ratings=ratings,
                h2h=h2h_json,
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(md_text)
    print(f"已写入：\n- {games_gz}\n- {md_path}\n- {json_path}")


if __name__ == "__main__":
    main()
