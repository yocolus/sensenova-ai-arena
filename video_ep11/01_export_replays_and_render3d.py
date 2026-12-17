#!/usr/bin/env python3
"""第一步：导出第 11 集《回旋镖大作战》DART-REPLAY 2 回放文件，并按需调用 Blender 官方渲染器出 1080p MP4。

说明：
- 在 macOS / Linux 下，本脚本会用官方 `boomerang/workspace/dart.hpp` 自动编译轻量回放导出器，
  生成标准 `DART-REPLAY 2` `.txt` 回放文件；可直接拖进 `boomerang/workspace/viewer.html` 预览或录屏。
- 若本机已安装 Blender 5.2+（或配置了环境变量 `DART_BLENDER`），加 `--render` 参数即可自动调用
  `boomerang/renderer/render_game.py` 渲染 1080p 30fps 体素 3D 成片。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
BOOM = ROOT / "boomerang"
WS = BOOM / "workspace"
CLIPS_JSON = BASE_DIR / "render_clips.json"
BUILD_DIR = BASE_DIR / "_build"
REPLAY_DIR = BASE_DIR / "replays"
RENDER_DIR = BASE_DIR / "renders"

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
    // Usage: replay_exporter <mode> <seed> <map_path> <out_replay> <name0:exe0> <name1:exe1> ...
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
    cxx = os.environ.get("CXX", "g++")
    subprocess.run([cxx, "-std=c++17", "-O2", f"-I{WS}", str(src), "-o", str(out_bin)], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--render", action="store_true", help="同时调用 Blender 渲染 1080p MP4（需已安装 Blender 5.2+）")
    ap.add_argument("--procs", type=int, default=3, help="Blender 并行进程数")
    args = ap.parse_args()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)

    clips = json.loads(CLIPS_JSON.read_text(encoding="utf-8"))
    if os.name == "nt":
        print("Windows 环境请直接用 boomerang/workspace/match.py 导出回放，或直接调用 boomerang/renderer/render_game.py。")
        return

    exporter_src = BUILD_DIR / "replay_exporter.cpp"
    exporter_bin = BUILD_DIR / "replay_exporter"
    exporter_src.write_text(POSIX_REPLAY_EXPORTER, encoding="utf-8")
    compile_cpp(exporter_src, exporter_bin)

    needed_bots = sorted({seat for c in clips for seat in c["seats"]})
    bot_bins = {}
    for name in needed_bots:
        src = BOT_PATHS[name]
        out_bin = BUILD_DIR / f"bot_{name}"
        compile_cpp(src, out_bin)
        bot_bins[name] = out_bin
        print(f"[编译] {name} -> {out_bin.name}")

    for c in clips:
        replay_path = REPLAY_DIR / f"{c['id']}.txt"
        specs = [f"{s}:{bot_bins[s]}" for s in c["seats"]]
        cmd = [
            str(exporter_bin),
            str(c["mode"]),
            str(c["seed"]),
            str(ROOT / c["map"]),
            str(replay_path),
        ] + specs
        subprocess.run(cmd, check=True)
        print(f"[回放] {c['id']} -> {replay_path.name}（可用 boomerang/workspace/viewer.html 打开预览）")

        if args.render:
            blender = os.environ.get("DART_BLENDER") or shutil.which("blender")
            if not blender:
                print("⚠️ 未检测到 Blender，跳过 3D 渲染；可将 replays/*.txt 拷贝到 Windows + Blender 环境运行 render_game.py。")
                continue
            mp4_out = RENDER_DIR / f"{c['id']}.mp4"
            env = os.environ.copy()
            env["DART_LABELS"] = c["labels"]
            subprocess.run([
                sys.executable,
                str(BOOM / "renderer/render_game.py"),
                str(replay_path),
                "-o", str(mp4_out),
                "--roster", c["roster"],
                "--samples", str(c.get("samples", 6)),
                "--procs", str(args.procs),
            ], cwd=str(BOOM), env=env, check=True)
            print(f"[3D成片] {mp4_out.name}")

    print(f"\n✅ 全部 {len(clips)} 份回放已导出至 {REPLAY_DIR}")


if __name__ == "__main__":
    main()
