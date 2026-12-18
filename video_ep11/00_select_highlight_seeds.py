#!/usr/bin/env python3
"""自动扫描并筛选第 11 集《回旋镖大作战》高光对局种子，避免盲填种子渲出开局秒死废片。

用法：
  python3 video_ep11/00_select_highlight_seeds.py           # 仅输出 selected_replays.json
  python3 video_ep11/00_select_highlight_seeds.py --apply   # 同时回写更新 render_clips.json 的 seed
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
BOOM = ROOT / "boomerang"
WS = BOOM / "workspace"
CLIPS_JSON = BASE_DIR / "render_clips.json"
SELECTED_JSON = BASE_DIR / "selected_replays.json"
BUILD_DIR = BASE_DIR / "_build"

BOT_PATHS = {
    "sensenova": ROOT / "submissions/boomerang/sensenova/bot.cpp",
    "astra": BOOM / "bots/gpt-6.2-astra/player.cpp",
    "fable": BOOM / "bots/claude-fable-5.2/player.cpp",
    "opus": BOOM / "bots/claude-opus-5.5/player.cpp",
    "carbon": BOOM / "bots/gemini-4-carbon/player.cpp",
    "sol": BOOM / "bots/gpt-6.2-sol/player.cpp",
    "hydrogen": BOOM / "bots/gemini-4-hydrogen/player.cpp",
    "grok": BOOM / "bots/grok-4.7/player.cpp",
    "glm": BOOM / "bots/glm-5.3/player.cpp",
    "deepseek": BOOM / "bots/deepseek-v4.1-flash/player.cpp",
    "kimi": BOOM / "bots/kimi-k3.1-pro/player.cpp",
    "qwen": BOOM / "bots/qwen4-max/player.cpp",
    "mimo": BOOM / "bots/mimo-v2.6-pro/player.cpp",
    "doubao": BOOM / "bots/doubao-seed-evolving/player.cpp",
}

POSIX_REPLAY_EXPORTER = r'''#include "dart.hpp"
#include <fcntl.h>
#include <fstream>
#include <iostream>
#include <memory>
#include <poll.h>
#include <signal.h>
#include <sstream>
#include <string>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

struct BotProc {
    pid_t pid = -1;
    int fd_in = -1, fd_out = -1;
    std::string buf;
    bool dead = false;

    bool start(const std::string& exe, const std::string& header) {
        int p2c[2], c2p[2];
        if (pipe(p2c) != 0 || pipe(c2p) != 0) return false;
        pid = fork();
        if (pid < 0) return false;
        if (pid == 0) {
            dup2(p2c[0], STDIN_FILENO);
            dup2(c2p[1], STDOUT_FILENO);
            int dn = open("/dev/null", O_WRONLY);
            if (dn >= 0) { dup2(dn, STDERR_FILENO); close(dn); }
            close(p2c[0]); close(p2c[1]); close(c2p[0]); close(c2p[1]);
            char* argv[] = { const_cast<char*>(exe.c_str()), nullptr };
            execv(exe.c_str(), argv);
            _exit(127);
        }
        close(p2c[0]); close(c2p[1]);
        fd_in = p2c[1]; fd_out = c2p[0];
        fcntl(fd_out, F_SETFL, O_NONBLOCK);
        return write_all(header);
    }

    bool write_all(const std::string& s) {
        if (dead || fd_in < 0) return false;
        const char* p = s.data();
        size_t left = s.size();
        while (left > 0) {
            ssize_t w = write(fd_in, p, left);
            if (w <= 0) { if (w < 0 && errno == EINTR) continue; dead = true; return false; }
            p += w; left -= size_t(w);
        }
        return true;
    }

    bool read_line(std::string& out, int timeout_ms) {
        while (true) {
            size_t nl = buf.find('\n');
            if (nl != std::string::npos) { out = buf.substr(0, nl); buf.erase(0, nl + 1); return true; }
            struct pollfd pfd{fd_out, POLLIN, 0};
            int r = poll(&pfd, 1, timeout_ms);
            if (r <= 0) { if (r < 0 && errno == EINTR) continue; return false; }
            char tmp[4096];
            ssize_t n = read(fd_out, tmp, sizeof(tmp));
            if (n > 0) buf.append(tmp, size_t(n));
            else if (n == 0) { dead = true; return false; }
        }
    }

    void cleanup() {
        if (fd_in >= 0) { close(fd_in); fd_in = -1; }
        if (fd_out >= 0) { close(fd_out); fd_out = -1; }
        if (pid > 0) { kill(pid, SIGKILL); int st = 0; waitpid(pid, &st, 0); pid = -1; }
    }
    ~BotProc() { cleanup(); }
};

int main(int argc, char** argv) {
    signal(SIGPIPE, SIG_IGN);
    if (argc < 7) return 1;
    int mode = std::atoi(argv[1]);
    dart::i64 seed = std::atoll(argv[2]);
    std::string map_path = argv[3], out_path = argv[4];

    std::ifstream mf(map_path, std::ios::binary);
    if (!mf) return 2;
    std::ostringstream ss; ss << mf.rdbuf();
    std::string mtext = ss.str();
    if (mtext.size() >= 3 && (unsigned char)mtext[0] == 0xEF && (unsigned char)mtext[1] == 0xBB && (unsigned char)mtext[2] == 0xBF)
        mtext.erase(0, 3);
    dart::Map M;
    if (!dart::parse_map(mtext, M).empty()) return 3;
    auto mptr = std::make_shared<const dart::Map>(M);

    dart::Config cfg; cfg.mode = mode;
    dart::Game g(cfg, mptr, true, seed);
    const int nc = g.n;
    std::string names[dart::MAXP];
    std::vector<std::unique_ptr<BotProc>> bots;
    for (int p = 0; p < nc; ++p) {
        std::string spec = argv[5 + p];
        size_t pos = spec.find(':');
        names[p] = spec.substr(0, pos);
        std::string exe = spec.substr(pos + 1);
        bots.emplace_back(new BotProc());
        bots[p]->start(exe, dart::protocol_header(g.info_for(p, 10, 1000)));
    }

    std::string rep = dart::replay_header(g, names) + "LIMITS 10.00 1000.00\n";
    size_t ev_done = 0;
    while (!g.over) {
        const dart::i64 t = g.t;
        rep += dart::replay_state(g);
        dart::Action acts[dart::MAXP];
        for (int p = 0; p < nc; ++p) if (!bots[p]->dead) bots[p]->write_all(dart::protocol_step(g.observe(p)));
        int lim = (t == 0) ? 2000 : 200;
        for (int p = 0; p < nc; ++p) {
            if (bots[p]->dead) { g.retire(p); continue; }
            std::string line;
            if (bots[p]->read_line(line, lim)) {
                dart::Action a = dart::parse_action(line, g.cf);
                if (a.ok) acts[p] = a;
            }
            if (bots[p]->dead) g.retire(p);
        }
        g.step(acts);
        rep += dart::replay_actions(t, acts, nc, g.cf);
        for (; ev_done < g.events.size(); ++ev_done) rep += dart::replay_event(g.events[ev_done]);
    }
    rep += dart::replay_end(g);
    std::ofstream out(out_path, std::ios::binary);
    out << rep;
    for (int p = 0; p < nc; ++p) bots[p]->cleanup();
    return 0;
}
'''


def compile_cpp(src: Path, out_bin: Path):
    if out_bin.exists() and out_bin.stat().st_mtime >= src.stat().st_mtime:
        return
    cxx = os.environ.get("CXX") or ("g++" if os.name == "nt" else "g++")
    flags = [cxx, "-std=c++17", "-O2", f"-I{WS}", str(src), "-o", str(out_bin)]
    if os.name == "nt":
        flags.append("-static")
    subprocess.run(flags, check=True)


def parse_replay_summary(replay_path: Path, seats: list[str]) -> dict:
    steps = 0
    reason = ""
    results = {}
    events = {"BLOCK": 0, "CLASH": 0, "CUT": 0, "HIT": 0, "FALL": 0, "DASH": 0}
    nova_blocks = 0
    nova_cuts = 0
    nova_hits = 0

    for ln in replay_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith("E "):
            p = ln.split()
            etype = p[2]
            if etype in events:
                events[etype] += 1
            if etype == "BLOCK" and len(p) > 3 and p[3] == "0":
                nova_blocks += 1
            elif etype == "CUT" and len(p) > 3 and p[3] == "0":
                nova_cuts += 1
            elif etype == "HIT" and len(p) > 3 and p[3] == "0":
                nova_hits += 1
        elif ln.startswith("END "):
            p = ln.split()
            steps = int(p[1])
            reason = p[4] if len(p) > 4 else ""
        elif ln.startswith("RESULT "):
            # RESULT seat rank dead_t cause killer kills
            p = ln.split()
            seat = int(p[1])
            results[seat] = {
                "name": seats[seat] if seat < len(seats) else str(seat),
                "rank": int(p[2]),
                "dead_t": int(p[3]),
                "cause": int(p[4]),
                "killer": int(p[5]),
                "kills": int(p[6]),
            }

    nova = results.get(0, {"rank": 9, "dead_t": -1, "cause": 0, "killer": -1, "kills": 0})
    opp_cause = results.get(1, {}).get("cause", 0)
    return {
        "steps": steps,
        "duration_s": round(steps / 20.0, 1),
        "end_reason": reason,
        "nova_rank": nova["rank"],
        "nova_kills": nova["kills"],
        "nova_cause": nova["cause"],
        "opp_cause": opp_cause,
        "nova_blocks": nova_blocks,
        "nova_cuts": nova_cuts,
        "nova_hits": nova_hits,
        "events": events,
        "results": results,
    }


def score_candidate(clip_id: str, s: dict) -> float:
    steps = s["steps"]
    nova_rank = s["nova_rank"]
    kills = s["nova_kills"]
    action_bonus = s["nova_blocks"] * 12 + s["nova_cuts"] * 8 + s["nova_hits"] * 6 + s["events"]["CLASH"] * 4
    dur_ok = 80 <= steps <= 340
    dur_score = 20 if dur_ok else (5 if steps >= 50 else -100)

    if clip_id == "ep11_04_vs_astra_duel":
        # 对照镜头：被 Astra 击杀，但有来有回不要开局秒死
        win_match = 100 if (nova_rank == 2 and s["nova_cause"] in (1, 2)) else -50
        return win_match + dur_score + min(steps, 220) * 0.15 + action_bonus

    # 其余 5 个槽位均要求 SenseNova 胜出（第 1 名）
    win_match = 120 if nova_rank == 1 else -150
    kill_bonus = kills * 25
    # 避免纯对手无厘头自杀落坑（优先飞镖/挥砍正杀）
    clean_kill = 25 if (kills > 0 and s["opp_cause"] in (1, 2)) else (-15 if kills == 0 else 0)
    if clip_id == "ep11_06_ffa_vs_top_models":
        # 混战大神局：赢下第一或高击杀偷局都大加分
        win_match = 150 if nova_rank == 1 else (40 if nova_rank == 2 and kills >= 1 else -120)
        dur_score = 25 if 120 <= steps <= 460 else 0
    return win_match + kill_bonus + clean_kill + dur_score + action_bonus


def candidate_seeds_for(clip_id: str, base_seed: int) -> list[int]:
    if clip_id == "ep11_06_ffa_vs_top_models":
        return list(range(62001, 62041))
    if clip_id == "ep11_05_ffa_vs_kimi_mimo_doubao":
        return list(range(62001, 62033))
    return list(range(61001, 61033))


def export_one_posix(exporter_bin: Path, clip: dict, seed: int, bot_bins: dict, out_path: Path):
    specs = [f"{s}:{bot_bins[s]}" for s in clip["seats"]]
    cmd = [
        str(exporter_bin),
        str(clip["mode"]),
        str(seed),
        str(ROOT / clip["map"]),
        str(out_path),
    ] + specs
    subprocess.run(cmd, check=True)


def run_batch_windows(clips: list[dict], seeds_map: dict[str, list[int]], tmp_dir: Path) -> dict[tuple[str, int], Path]:
    sys.path.insert(0, str(WS))
    import match as M  # noqa: E402

    progs = [(name, str(BOT_PATHS[name])) for name in sorted({s for c in clips for s in c["seats"]})]
    resolved = {name: M.resolve(path) for name, path in progs}
    entries, _ = M.entries_for(list(resolved.values()))
    entry_idx = {str(exe): i for i, (_, exe) in enumerate(entries)}

    games = []
    gid_map = {}
    gid = 1
    for c in clips:
        seat_idxs = [entry_idx[str(resolved[s][1])] for s in c["seats"]]
        mp = str((ROOT / c["map"]).resolve())
        for sd in seeds_map[c["id"]]:
            games.append((gid, sd, seat_idxs, c["mode"], mp))
            gid_map[gid] = (c["id"], sd)
            gid += 1

    extra = ["--step-ms", "10", "--sandbox", "strict"]
    M.run_batch(entries, games, workers=min(6, os.cpu_count() or 4), extra=extra, replay_dir=tmp_dir)
    return {pair: tmp_dir / f"g{g}.txt" for g, pair in gid_map.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="将筛选出的最佳种子回写到 video_ep11/render_clips.json")
    args = ap.parse_args()

    clips = json.loads(CLIPS_JSON.read_text(encoding="utf-8"))
    seeds_map = {c["id"]: candidate_seeds_for(c["id"], c["seed"]) for c in clips}
    needed_bots = sorted({seat for c in clips for seat in c["seats"]})

    selected = []
    with tempfile.TemporaryDirectory(prefix="ep11_seed_scan_") as tmp:
        tmp_dir = Path(tmp)
        if os.name == "nt":
            replay_paths = run_batch_windows(clips, seeds_map, tmp_dir)
        else:
            BUILD_DIR.mkdir(parents=True, exist_ok=True)
            exporter_src = BUILD_DIR / "replay_exporter.cpp"
            exporter_bin = BUILD_DIR / "replay_exporter"
            exporter_src.write_text(POSIX_REPLAY_EXPORTER, encoding="utf-8")
            compile_cpp(exporter_src, exporter_bin)
            bot_bins = {}
            for name in needed_bots:
                out_bin = BUILD_DIR / f"bot_{name}"
                compile_cpp(BOT_PATHS[name], out_bin)
                bot_bins[name] = out_bin
            replay_paths = {}
            for c in clips:
                for sd in seeds_map[c["id"]]:
                    rp = tmp_dir / f"{c['id']}_{sd}.txt"
                    export_one_posix(exporter_bin, c, sd, bot_bins, rp)
                    replay_paths[(c["id"], sd)] = rp

        for c in clips:
            cid = c["id"]
            candidates = []
            for sd in seeds_map[cid]:
                rp = replay_paths[(cid, sd)]
                summary = parse_replay_summary(rp, c["seats"])
                sc = score_candidate(cid, summary)
                candidates.append({"seed": sd, "score": round(sc, 2), **summary})
            candidates.sort(key=lambda x: x["score"], reverse=True)
            best = candidates[0]
            top3 = [
                {
                    "seed": x["seed"],
                    "score": x["score"],
                    "steps": x["steps"],
                    "duration_s": x["duration_s"],
                    "nova_rank": x["nova_rank"],
                    "nova_kills": x["nova_kills"],
                    "blocks": x["nova_blocks"],
                    "cuts": x["nova_cuts"],
                    "hits": x["nova_hits"],
                }
                for x in candidates[:3]
            ]
            selected.append({
                "id": cid,
                "title": c["title"],
                "map": c["map"],
                "seats": c["seats"],
                "scanned": len(candidates),
                "selected_seed": best["seed"],
                "selected_summary": top3[0],
                "top3": top3,
            })
            print(
                f"[{cid}] 扫描 {len(candidates)} 局 -> 选中 seed={best['seed']} "
                f"(rank={best['nova_rank']}, kills={best['nova_kills']}, steps={best['steps']} [{best['duration_s']}s], "
                f"blocks={best['nova_blocks']}, cuts={best['nova_cuts']}, hits={best['nova_hits']})"
            )

    SELECTED_JSON.write_text(json.dumps(selected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n✅ 已写入高光种子筛选结果: {SELECTED_JSON}")

    if args.apply:
        sel_map = {x["id"]: x["selected_seed"] for x in selected}
        for c in clips:
            if c["id"] in sel_map:
                c["seed"] = sel_map[c["id"]]
        CLIPS_JSON.write_text(json.dumps(clips, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✅ 已同步更新 {CLIPS_JSON} 中的 seed 字段")


if __name__ == "__main__":
    main()
