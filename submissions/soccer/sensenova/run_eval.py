"""macOS 本地复现 EP08《2v2 简化足球》官方个人赛挑战评测（复用 meow-ai-arena/soccer/challenge.py 赛程、哈希核验与固定参照 Bradley-Terry 拟合）。"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

MEOW_ROOT = Path("/Users/zhoulin5/Downloads/meow-ai-arena")
MEOW_SOCCER = MEOW_ROOT / "soccer"
MAC_WS = Path("/Users/zhoulin5/RaccoonWork/soccer/workspace")
SUB_DIR = Path(__file__).resolve().parent

sys.dont_write_bytecode = True
sys.path.insert(0, str(MAC_WS))
import build  # noqa: E402
import match  # noqa: E402

sys.path.insert(0, str(MEOW_SOCCER))
import challenge  # noqa: E402


def run_single_worker_batch(entries, chunk_games, extra, label):
    """用 --workers 1 运行单组对局，附带 15s 超时自动重试以兜底 macOS 偶发进程挂起。"""
    lines = [f"BOT {i} {n} {p}" for i, (n, p) in enumerate(entries)]
    lines += [f"GAME {gid} {seed} {fk} " + " ".join(str(x) for x in seats) for gid, seed, fk, seats in chunk_games]
    payload = "\n".join(lines) + "\n"
    cmd = [str(match.arena_exe()), "batch", "--workers", "1", *match.with_sandbox(extra)]
    last_err = None
    for attempt in range(1, 6):
        try:
            r = subprocess.run(
                cmd,
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
        except subprocess.TimeoutExpired:
            print(f"  [重试 {attempt}/5] {label} 超过 15s，自动重跑...", flush=True)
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


def main():
    ap = argparse.ArgumentParser(description="macOS 本地官方口径 EP08 2v2 足球挑战评测")
    ap.add_argument("bot", nargs="?", default=str(SUB_DIR / "player.cpp"))
    ap.add_argument("--full", action="store_true", help="跑满 480 局（每对手 16 种子 × 换边 = 32 局）")
    ap.add_argument("--out", default=str(SUB_DIR / "eval_macos_local"))
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    mine = Path(args.bot).resolve()
    run_dir = Path(args.out).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    budget = {"budget_kind": "cpu", "step_ms": 10, "first_ms": 1000, "max_timeouts": 30}
    source_sha = hashlib.sha256(mine.read_bytes()).hexdigest()
    ratings, display, programs = challenge.load_reference(MEOW_ROOT)
    games = challenge.schedule(args.full)

    print(
        f"参赛程序：{mine}\n"
        f"对手：12 支官方个人队 + 3 支参考队（共 15 个）\n"
        f"赛程：共 {len(games)} 局（每对手 {challenge.SEEDS * (4 if args.full else 1)} 种子 × 换边），"
        f"正式 CPU 预算 10ms/步，并行 {args.workers} 进程\n",
        flush=True,
    )

    t0 = time.time()
    exes = {"me": build.compile_cpp(mine)}
    compiled_cache = {}
    for label, (src, sha) in programs.items():
        path = MEOW_SOCCER / src
        actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_sha != sha:
            raise SystemExit(f"官方程序 {src} 哈希不符：{actual_sha} != {sha}")
        if src not in compiled_cache:
            compiled_cache[src] = build.compile_cpp(path, quiet=True)
        exes[label] = compiled_cache[src]

    for ref, bot in challenge.REFS.items():
        ref_exe = MAC_WS / "bots" / f"{bot}.exe"
        if not ref_exe.is_file():
            raise SystemExit(f"缺少参考 bot：{ref_exe}")
        exes[f"{ref}/a"] = exes[f"{ref}/b"] = ref_exe

    match.arena_exe()
    print(f"编译完成（{time.time() - t0:.1f}s），开始对局...", flush=True)

    entries = list(zip(challenge.entry_names(), [exes["me"]] + [exes[f"{o}/{s}"] for o in challenge.OPPONENTS for s in "ab"]))
    index = challenge.entry_index()
    extra = [
        "--step-ms", str(budget["step_ms"]),
        "--first-ms", str(budget["first_ms"]),
        "--max-timeouts", str(budget["max_timeouts"]),
        "--sandbox", "none",
    ]

    by_opp = {opp: [] for opp in challenge.OPPONENTS}
    for i, (opp, seed, _, seats) in enumerate(games):
        by_opp[opp].append((i, seed, 0, [index[s] for s in seats]))

    t1 = time.time()
    recs = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_single_worker_batch, entries, by_opp[opp], extra, opp) for opp in challenge.OPPONENTS]
        done = 0
        for fut in as_completed(futs):
            opp_name, chunk_recs = fut.result()
            recs.extend(chunk_recs)
            done += len(chunk_recs)
            print(f"  完成 {opp_name:<14s}（累计 {done}/{len(games)} 局，{time.time() - t1:.1f}s）", flush=True)

    recs = sorted(recs, key=lambda r: r.get("id") if type(r.get("id")) is int else -1)
    print(f"\n全部 {len(recs)} 局完成，耗时 {time.time() - t1:.1f}s。\n", flush=True)

    doc = challenge.make_result(games, recs, ratings, display, source_sha, args.full, budget)
    report = challenge.render_report(doc)
    (run_dir / "report.md").write_text(report, encoding="utf-8")
    (run_dir / "result.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report)
    print(f"已写入：{run_dir / 'result.json'}\n已写入：{run_dir / 'report.md'}")


if __name__ == "__main__":
    main()
