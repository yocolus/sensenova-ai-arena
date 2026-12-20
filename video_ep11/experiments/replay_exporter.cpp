#include "dart.hpp"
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
