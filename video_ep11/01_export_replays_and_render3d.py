#!/usr/bin/env python3
"""第一步：导出第 11 集《回旋镖大作战》DART-REPLAY 2 回放文件，自动注入 Nova 娘专属体素小人与头像并按需调用 Blender 出片。

支持双平台：
- macOS / Linux：编译轻量 `replay_exporter` 导出标准 `DART-REPLAY 2` `.txt` 回放；
- Windows：调用官方 `boomerang/workspace/match.py` 的 `run_batch()` 导出标准回放。

启用 `--render` 时支持通过环境变量 `MEOW_ARENA_DIR` 定位外部 `meow-ai-arena/boomerang/renderer/`，
并幂等注入本仓 `art/sensenova-chan/05_体素小人/sensenova.py` 与顶栏头像 `头像_方.png`。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
BOOM = ROOT / "boomerang"
WS = BOOM / "workspace"
CLIPS_JSON = BASE_DIR / "render_clips.json"
BUILD_DIR = BASE_DIR / "_build"
REPLAY_DIR = BASE_DIR / "replays"
RENDER_DIR = BASE_DIR / "renders"

VOXEL_SRC = ROOT / "art/sensenova-chan/05_体素小人/sensenova.py"
AVATAR_SRC = ROOT / "art/sensenova-chan/06_视频立绘与表情/portraits/SenseNova.png"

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
    cxx = os.environ.get("CXX") or "g++"
    subprocess.run([cxx, "-std=c++17", "-O2", f"-I{WS}", str(src), "-o", str(out_bin)], check=True)


def find_renderer_script() -> Path | None:
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "boomerang/renderer/render_game.py",
        ROOT.parent / "meow-ai-arena/boomerang/renderer/render_game.py",
        Path.home() / "Downloads/meow-ai-arena/boomerang/renderer/render_game.py",
        BOOM / "renderer/render_game.py",
    ]
    return next((p for p in candidates if str(p) and p.is_file()), None)


def inject_sensenova_into_renderer(renderer_root: Path):
    """幂等注入 Nova 娘专属 607 体素小人与顶栏方形头像到外部 boomerang/renderer/。"""
    vox_dst = renderer_root / "src/voxchars/sensenova.py"
    init_py = renderer_root / "src/voxchars/__init__.py"
    cast_py = renderer_root / "src/cast.py"
    avatar_dst = renderer_root / "assets/avatars/SenseNova.png"

    if VOXEL_SRC.is_file() and vox_dst.parent.is_dir():
        shutil.copy2(VOXEL_SRC, vox_dst)
    if AVATAR_SRC.is_file():
        avatar_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(AVATAR_SRC, avatar_dst)

    if init_py.is_file():
        txt = init_py.read_text(encoding="utf-8")
        if '"sensenova"' not in txt and "'sensenova'" not in txt:
            new_txt = re.sub(
                r'(EXTRA\s*=\s*\[[^\]]*)\]',
                lambda m: m.group(1) + (', "sensenova"]' if m.group(1).strip() != 'EXTRA = [' else '"sensenova"]'),
                txt,
                count=1,
            )
            if new_txt != txt:
                init_py.write_text(new_txt, encoding="utf-8")

    if cast_py.is_file():
        ctxt = cast_py.read_text(encoding="utf-8")
        changed = False
        if '"sensenova"' not in ctxt and "'sensenova'" not in ctxt:
            ctxt_new = re.sub(
                r'(ART12\s*=\s*\{[^}]*)\}',
                lambda m: m.group(1) + ', "sensenova": "SenseNova.png"}',
                ctxt,
                count=1,
            )
            ctxt_new = re.sub(
                r'(ART_TWEAK12\s*=\s*\{[^}]*)\}',
                lambda m: m.group(1) + ', "sensenova": (0.0, 0.06, 0.86)}',
                ctxt_new,
                count=1,
            )
            if ctxt_new != ctxt:
                cast_py.write_text(ctxt_new, encoding="utf-8")
                changed = True
        print(f"[体素注入] 已同步 sensenova.py 与 SenseNova.png 至 {renderer_root}" + ("（已更新 cast.py）" if changed else "（配置已存在）"))


def export_replays_posix(clips: list[dict], dry_run: bool = False):
    needed_bots = sorted({seat for c in clips for seat in c["seats"]})
    if dry_run:
        for name in needed_bots:
            if not BOT_PATHS[name].is_file():
                raise FileNotFoundError(f"缺少 bot 源码: {BOT_PATHS[name]}")
        for c in clips:
            mp = ROOT / c["map"]
            if not mp.is_file():
                raise FileNotFoundError(f"缺少地图文件: {mp}")
            print(f"[DRY-RUN][POSIX] {c['id']} seed={c['seed']} roster={c['roster']}")
        return

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    exporter_src = BUILD_DIR / "replay_exporter.cpp"
    exporter_bin = BUILD_DIR / "replay_exporter"
    exporter_src.write_text(POSIX_REPLAY_EXPORTER, encoding="utf-8")
    compile_cpp(exporter_src, exporter_bin)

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
        print(f"[回放] {c['id']} -> {replay_path.name}")


def export_replays_windows(clips: list[dict], dry_run: bool = False):
    if dry_run:
        for c in clips:
            print(f"[DRY-RUN][Windows] {c['id']} seed={c['seed']} roster={c['roster']}")
        return
    sys.path.insert(0, str(WS))
    import match as M  # noqa: E402

    progs = [(name, str(BOT_PATHS[name])) for name in sorted({s for c in clips for s in c["seats"]})]
    resolved = {name: M.resolve(path) for name, path in progs}
    entries, _ = M.entries_for(list(resolved.values()))
    entry_idx = {str(exe): i for i, (_, exe) in enumerate(entries)}

    games = []
    for idx, c in enumerate(clips, start=1):
        seat_idxs = [entry_idx[str(resolved[s][1])] for s in c["seats"]]
        mp = str((ROOT / c["map"]).resolve())
        games.append((idx, int(c["seed"]), seat_idxs, int(c["mode"]), mp))

    with tempfile.TemporaryDirectory(prefix="ep11_win_export_") as tmp:
        tmp_dir = Path(tmp)
        M.run_batch(entries, games, workers=min(4, os.cpu_count() or 2), extra=["--step-ms", "10", "--sandbox", "strict"], replay_dir=tmp_dir)
        for idx, c in enumerate(clips, start=1):
            src = tmp_dir / f"g{idx}.txt"
            dst = REPLAY_DIR / f"{c['id']}.txt"
            shutil.copy2(src, dst)
            print(f"[回放] {c['id']} -> {dst.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--render", action="store_true", help="同时注入 Nova 娘体素并调用 Blender 渲染 1080p MP4")
    ap.add_argument("--skip-export", action="store_true", help="跳过回放导出，仅渲染现有 replays/*.txt")
    ap.add_argument("--dry-run", action="store_true", help="仅检查文件、路径、roster 与参数，不编译或运行")
    ap.add_argument("--force", action="store_true", help="强制重渲已存在的 MP4")
    ap.add_argument("--procs", type=int, default=3, help="Blender 并行进程数")
    args = ap.parse_args()

    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)

    clips = json.loads(CLIPS_JSON.read_text(encoding="utf-8"))
    for c in clips:
        if "sol," in c.get("roster", "") and "sol" not in c.get("seats", []):
            raise ValueError(f"{c['id']} 仍在使用 sol 冒充 Nova 娘，请修正 render_clips.json")

    if not args.skip_export:
        if os.name == "nt":
            export_replays_windows(clips, dry_run=args.dry_run)
        else:
            export_replays_posix(clips, dry_run=args.dry_run)
        print(f"\n✅ 全部 {len(clips)} 份回放已就绪: {REPLAY_DIR}")

    if args.render:
        render_script = find_renderer_script()
        if render_script is None:
            raise SystemExit(
                "❌ 未找到 boomerang/renderer/render_game.py；请克隆 chen-006/meow-ai-arena 并设置 MEOW_ARENA_DIR。"
            )
        renderer_root = render_script.parent
        if args.dry_run:
            print(f"[DRY-RUN] 将注入 Nova 娘体素并调用 {render_script}")
            return
        inject_sensenova_into_renderer(renderer_root)
        blender = (
            os.environ.get("DART_BLENDER")
            or shutil.which("blender")
            or next((p for p in ("/Applications/Blender.app/Contents/MacOS/Blender", "/opt/homebrew/bin/blender") if Path(p).is_file()), None)
        )
        if not blender:
            raise SystemExit("⚠️ 未检测到 Blender 5.2+（或未配置 DART_BLENDER），无法执行 --render。")
        mac_font = next(
            (p for p in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/STHeiti Medium.ttc") if Path(p).is_file()),
            None,
        )
        for c in clips:
            replay_path = REPLAY_DIR / f"{c['id']}.txt"
            mp4_out = RENDER_DIR / f"{c['id']}.mp4"
            if not args.force and mp4_out.is_file() and mp4_out.stat().st_size > 50_000:
                print(f"[跳过已渲染] {mp4_out.name}")
                continue
            env = os.environ.copy()
            env["DART_BLENDER"] = blender
            env["DART_PYTHON"] = sys.executable
            if mac_font and not env.get("DART_FONT"):
                env["DART_FONT"] = mac_font
            env["DART_LABELS"] = c["labels"]
            subprocess.run([
                sys.executable,
                str(render_script),
                str(replay_path),
                "-o", str(mp4_out),
                "--roster", c["roster"],
                "--samples", str(c.get("samples", 6)),
                "--procs", str(args.procs),
            ], cwd=str(render_script.parent.parent), env=env, check=True)
            print(f"[3D成片] {mp4_out.name}")


if __name__ == "__main__":
    main()
