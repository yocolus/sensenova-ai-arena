// player.cpp —— 2v2 简化足球（手写规则 + 轨迹搜索）
//
// 视角：永远"自己向右进攻"（对方球门 x=W，自己球门 x=0）。
// 两名球员运行同一份程序，靠开局 IDX 区分自己；两人看到的是同一个局面（自己/队友对调），
// 因此只要用对称、确定的规则分工，不需要通信也能保持一致。

#include "soccer.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

using namespace soccer;
typedef long long ll;

static Config CFG;
static int IDX = 0;
static ll cum[80];
static ll GY0 = 3000, GY1 = 5000;
static ll MIDY = 4000;
static int TUNE = 72;
static bool DBG = false;

static inline double dl(ll dx, ll dy) { return std::sqrt((double)(dx * dx + dy * dy)); }

struct P { ll x, y, vx, vy, cd; };
struct St {
    ll bx, by, bvx, bvy;
    P me, mate, op[2];
    ll t, left;
};

static void initCum() {
    ll v = 0, d = 0;
    cum[0] = 0;
    for (int k = 1; k < 80; ++k) {
        v += CFG.acc_max;
        d += v;
        v = v * CFG.pf_n / CFG.pf_d;
        cum[k] = d;
    }
}

// 走到 (tx,ty) 大约需要几步（含当前速度的方向性）
static int stepsToReach(const P& p, ll tx, ll ty, double margin = 0.0) {
    double ddx = (double)(tx - p.x), ddy = (double)(ty - p.y);
    double dd = std::sqrt(ddx * ddx + ddy * ddy);
    double d = dd - margin;
    if (d < 0) return 1;
    double vpar = dd > 1e-9 ? ((double)p.vx * ddx + (double)p.vy * ddy) / dd : 0.0;
    double boost = (TUNE == 61) ? (vpar > 0 ? vpar * 0.6 : vpar * 2.0)
                 : (TUNE == 62) ? (vpar > 0 ? vpar * 2.0 : vpar * 3.5)
                 : (vpar > 0 ? vpar * 1.2 : vpar * 2.5);
    for (int k = 1; k < 70; ++k) {
        double c = (double)cum[k] + boost;
        if (c >= d) return k;
    }
    return 70;
}

struct Traj { int n; ll x[110], y[110]; int goal; };

static void ballTraj(const St& s, ll vx0, ll vy0, Traj& T) {
    static std::vector<BallPt> out;
    T.goal = predict_ball(CFG, s.bx, s.by, vx0, vy0, 100, out);
    T.n = (int)out.size();
    if (T.n > 110) T.n = 110;
    for (int i = 0; i < T.n; ++i) { T.x[i] = out[i].x; T.y[i] = out[i].y; }
}

// 轨迹上最合算的点（最早能赶到；都赶不上取最不迟到）
static int bestPoint(const P& p, const Traj& T, ll lo = -1, ll hi = 1000000000LL) {
    int bestI = -1;
    double bestVal = 1e18;
    for (int i = 0; i < T.n; ++i) {
        if (T.x[i] < lo || T.x[i] > hi) continue;
        double v = (double)stepsToReach(p, T.x[i], T.y[i], 300.0) - (double)(i + 1);
        if (v <= 0) return i;
        if (v < bestVal) { bestVal = v; bestI = i; }
    }
    return bestI;
}

static int bestLate(const P& p, const Traj& T, double maxLate) {
    for (int i = 0; i < T.n; ++i) {
        double v = (double)stepsToReach(p, T.x[i], T.y[i], 300.0) - (double)(i + 1);
        if (v <= maxLate) return i;
    }
    return -1;
}

// ------------------------------------------------------------------ 踢球评估
//
// 结果按"谁先碰到球、在哪里碰到"打分：
//   进球 +1000；我方先碰 +50 + X/100；对方先碰 -100 + X/50；无人碰到 +30 + X/100
static int evalBall(const St& s, ll vx0, ll vy0, bool kickerIsMe) {
    Traj T;
    ballTraj(s, vx0, vy0, T);
    const int LIM = std::min(T.n, (TUNE == 37 || TUNE == 41) ? 20 : (TUNE == 38 ? 8 : (TUNE == 39 ? 30
                    : (TUNE == 40 ? 16 : (TUNE == 42 ? 26 : (TUNE == 43 ? 24 : (TUNE == 65 ? 18 : ((TUNE == 66 || TUNE == 71 || TUNE == 72 || TUNE == 73 || TUNE == 74 || TUNE == 75 || TUNE == 76 || TUNE == 77 || TUNE == 82) ? 22 : (TUNE == 83) ? 20 : (TUNE == 84) ? 24 : (TUNE == 67 ? 23 : (TUNE == 68 ? 26 : (TUNE == 69 ? 21 : (TUNE == 70 ? 25 : 12))))))))))));
    for (int i = 0; i < LIM; ++i) {
        const ll X = T.x[i], Y = T.y[i];
        const double MG = (TUNE == 44 || TUNE == 73) ? 450.0 : (TUNE == 45 || TUNE == 72) ? 350.0 : (TUNE == 74) ? 325.0 : (TUNE == 75) ? 375.0 : (TUNE == 76 || TUNE == 77) ? 350.0 : (TUNE == 82) ? 300.0 : (TUNE == 83 || TUNE == 84 || TUNE == 100 || TUNE == 101 || TUNE == 102 || TUNE == 103 || TUNE == 104 || TUNE == 105 || TUNE == 106 || TUNE == 107 || TUNE == 108 || TUNE == 109) ? 350.0 : 400.0;
        int oppT = 99;
        for (int j = 0; j < 2; ++j) oppT = std::min(oppT, stepsToReach(s.op[j], X, Y, MG));
        int ourT = stepsToReach(s.mate, X, Y, MG);
        if (!(kickerIsMe && i < 5)) ourT = std::min(ourT, stepsToReach(s.me, X, Y, MG));
        bool ourFirst = ourT <= i;
        bool oppFirst = (oppT <= i);
        if (TUNE == 96 && i >= 15) { oppFirst = false; }
        if (TUNE == 97 && i >= 18) { oppFirst = false; }
        if (ourFirst && (!oppFirst || ourT <= oppT)) {
            if (i == T.n - 1 && T.goal > 0) {
                if (TUNE == 20) return 1400 - (int)((CFG.w - s.bx) / 8);
                return 1000 - T.n / 4;
            }
            return (TUNE == 28 ? 120 + (int)(X / 60) : TUNE == 23 ? 130 + (int)(X / 50)
                    : (TUNE == 37 || TUNE == 42 || TUNE == 7 || TUNE == 71) ? 50 + (int)(X / 50)
                    : (TUNE == 46) ? 60 + (int)(X / 40) : (TUNE == 57 || TUNE == 76) ? 80 + (int)(X / 60) : (TUNE == 58) ? 60 + (int)(X / 80) : (TUNE == 77) ? 40 + (int)(X / 60) : (TUNE == 6 || TUNE == 41 || TUNE == 43) ? 60 + (int)(X / 60) : 100 + (int)(X / 100));
        }
        if (oppFirst) return (TUNE == 28 ? -100 + (int)(X / 50)
                              : (TUNE == 37 || TUNE == 42 || TUNE == 7 || TUNE == 71) ? -20 + (int)(X / 30)
                              : (TUNE == 76) ? -60 + (int)(X / 40) : (TUNE == 77) ? -40 + (int)(X / 40) : (TUNE == 6 || TUNE == 41 || TUNE == 43) ? -50 + (int)(X / 40) : (TUNE == 86) ? -250 + (int)(X / 100) : (TUNE == 87) ? -150 + (int)(X / 100) : -200 + (int)(X / 100));
    }
    if (T.goal > 0 && (LIM == T.n || TUNE == 95)) return 1000 - T.n / 4;
    if (T.goal < 0) return -1000;
    ll X = LIM > 0 ? T.x[LIM - 1] : s.bx;
    ll Y = LIM > 0 ? T.y[LIM - 1] : s.by;
    if (TUNE == 30) return 40 + (int)(X / 100) - (int)(std::llabs(Y - MIDY) / 80);
    if (TUNE == 100) { ll mx = 0; for (int k = 0; k < LIM; ++k) mx = std::max(mx, T.x[k]); return 40 + (int)(mx / 100); }
    return (TUNE == 28 ? 80 + (int)(X / 70) : TUNE == 47 ? 40 + (int)(X / 60) : 40 + (int)(X / 100));
}

struct Cand { ll kx, ky; };

static void genCands(const St& s, std::vector<Cand>& c) {
    const ll W = CFG.w;
    for (int yt = 3050; yt <= 4950; yt += (TUNE == 85 ? 150 : 200)) {
        ll dx = W - s.bx, dy = yt - s.by;
        double d = dl(dx, dy);
        if (d < 1) continue;
        c.push_back({(ll)std::llround(dx / d * (double)CFG.kick_max), (ll)std::llround(dy / d * (double)CFG.kick_max)});
        if (TUNE == 56) {
            for (double sp : {620.0, 720.0})
                c.push_back({(ll)std::llround(dx / d * sp), (ll)std::llround(dy / d * sp)});
        }
    }
    for (int xt = 6000; xt <= 11500; xt += 1000) {
        for (int wi = 0; wi < 2; ++wi) {
            ll wy = wi == 0 ? 0 : CFG.h;
            ll dx = xt - s.bx, dy = wy - s.by;
            double d = dl(dx, dy);
            if (d < 1) continue;
            c.push_back({(ll)std::llround(dx / d * (double)CFG.kick_max), (ll)std::llround(dy / d * (double)CFG.kick_max)});
        }
    }
    {
        int lead = (TUNE == 103) ? 6 : (TUNE == 104 ? 1 : 3);
        ll mx = s.mate.x + s.mate.vx * lead, my = s.mate.y + s.mate.vy * lead;
        ll dx = mx - s.bx, dy = my - s.by;
        double d = dl(dx, dy);
        if (d > 1) {
            c.push_back({(ll)std::llround(dx / d * (double)CFG.kick_max), (ll)std::llround(dy / d * (double)CFG.kick_max)});
            c.push_back({(ll)std::llround(dx / d * 700.0), (ll)std::llround(dy / d * 700.0)});
        }
    }
    const int ND = (TUNE == 48) ? 32 : 16;
    for (int a = 0; a < ND; ++a) {
        double ang = a * 2.0 * 3.14159265358979323846 / ND;
        double cx = std::cos(ang), cy = std::sin(ang);
        for (int si = 0; si < 2; ++si) {
            double sp = si == 0 ? 550.0 : 800.0;
            c.push_back({(ll)std::llround(cx * sp), (ll)std::llround(cy * sp)});
        }
    }
}

static void moveTo(const P& me, ll tx, ll ty, ll& ax, ll& ay) {
    ll dx = tx - me.x, dy = ty - me.y;
    double d = dl(dx, dy);
    if (d > (TUNE == 27 ? 350.0 : (TUNE == 81 ? 600.0 : 900.0))) {
        ax = (ll)std::llround(dx / d * (double)CFG.acc_max);
        ay = (ll)std::llround(dy / d * (double)CFG.acc_max);
        return;
    }
    double sp = std::min(391.0, std::sqrt(80.0 * d));
    ll dvx = 0, dvy = 0;
    if (d > 1.0) {
        dvx = (ll)std::llround(dx / d * sp);
        dvy = (ll)std::llround(dy / d * sp);
    }
    ax = dvx - me.vx;
    ay = dvy - me.vy;
    clamp_len(ax, ay, CFG.acc_max);
}

// ------------------------------------------------------------------ 主逻辑

int main() {
    std::ios::sync_with_stdio(false);
    std::string magic;
    ll ver;
    ll W, H, GOAL, CHAMFER, RP, RB;
    ll ACC_MAX, PF_N, PF_D, BF_N, BF_D;
    ll KICK_MAX, KICK_REACH, KICK_COOLDOWN;
    ll ew_n, ew_d, eb_n, eb_d, ep_n, ep_d;
    ll STEPS, STALL, MSG_MAX;
    ll STEP_MS, FIRST_MS;
    if (!(std::cin >> magic >> ver)) return 0;
    std::cin >> W >> H >> GOAL >> CHAMFER >> RP >> RB;
    std::cin >> ACC_MAX >> PF_N >> PF_D >> BF_N >> BF_D;
    std::cin >> KICK_MAX >> KICK_REACH >> KICK_COOLDOWN;
    std::cin >> ew_n >> ew_d >> eb_n >> eb_d >> ep_n >> ep_d;
    std::cin >> STEPS >> STALL >> MSG_MAX;
    std::cin >> IDX >> STEP_MS >> FIRST_MS;
    (void)ver; (void)CHAMFER; (void)MSG_MAX; (void)STEP_MS; (void)FIRST_MS; (void)KICK_COOLDOWN;

    CFG.w = W; CFG.h = H; CFG.goal = GOAL; CFG.chamfer = CHAMFER; CFG.rp = RP; CFG.rb = RB;
    CFG.acc_max = ACC_MAX; CFG.pf_n = PF_N; CFG.pf_d = PF_D; CFG.bf_n = BF_N; CFG.bf_d = BF_D;
    CFG.kick_max = KICK_MAX; CFG.kick_reach = KICK_REACH;
    CFG.e_wall_n = ew_n; CFG.e_wall_d = ew_d; CFG.e_ball_n = eb_n; CFG.e_ball_d = eb_d;
    CFG.e_pp_n = ep_n; CFG.e_pp_d = ep_d;
    CFG.steps = STEPS; CFG.stall = STALL;
    GY0 = CFG.gy0(); GY1 = CFG.gy1(); MIDY = (GY0 + GY1) / 2;
    { const char* e = getenv("TUNE"); if (e) TUNE = atoi(e); DBG = getenv("DBG") != nullptr; }
    initCum();

    ll T, LEFT, MY, OPP, MATE_MSG;
    P pl[4];
    std::vector<Cand> cands;
    cands.reserve(64);
    while (std::cin >> T >> LEFT >> MY >> OPP >> MATE_MSG >> pl[0].x >> pl[0].y >> pl[0].vx >> pl[0].vy) {
        ll bx = pl[0].x, by = pl[0].y, bvx = pl[0].vx, bvy = pl[0].vy;
        for (int i = 0; i < 4; ++i) std::cin >> pl[i].x >> pl[i].y >> pl[i].vx >> pl[i].vy >> pl[i].cd;
        (void)LEFT; (void)MY; (void)OPP; (void)MATE_MSG;

        St s;
        s.bx = bx; s.by = by; s.bvx = bvx; s.bvy = bvy;
        s.me = pl[0]; s.mate = pl[1]; s.op[0] = pl[2]; s.op[1] = pl[3];
        s.t = T; s.left = LEFT;

        Traj T0;
        ballTraj(s, s.bvx, s.bvy, T0);

        int iMe = bestPoint(s.me, T0);
        int iMate = bestPoint(s.mate, T0);
        double vm = 1e18, vq = 1e18;
        if (iMe >= 0) vm = (double)stepsToReach(s.me, T0.x[iMe], T0.y[iMe], 300.0) - (iMe + 1);
        if (iMate >= 0) vq = (double)stepsToReach(s.mate, T0.x[iMate], T0.y[iMate], 300.0) - (iMate + 1);
        bool presser = (vm < vq) || (vm == vq && IDX == 0);
        if (TUNE == 33 || TUNE == 35) {
            if (TUNE == 35 && s.bx < 3500) {
                // 本方三区：按谁离球近
            } else if (s.me.x > s.mate.x + 300) presser = true;
            else if (s.mate.x > s.me.x + 300) presser = false;
        }

        ll ax = 0, ay = 0, kx = 0, ky = 0;
        ll dx = s.bx - s.me.x, dy = s.by - s.me.y;
        bool inReach = (dx * dx + dy * dy <= CFG.kick_reach * CFG.kick_reach);

        bool kickoffState = (s.bvx == 0 && s.bvy == 0 && std::llabs(s.bx - CFG.w / 2) < 1000 &&
                             s.me.vx == 0 && s.me.vy == 0 && s.mate.vx == 0 && s.mate.vy == 0 &&
                             s.op[0].vx == 0 && s.op[0].vy == 0 && s.op[1].vx == 0 && s.op[1].vy == 0);

        if (presser) {
            if (kickoffState && inReach && s.me.cd == 0) {
                // 开球：把球传回给队友，保住球权
                ll ddx = s.mate.x - s.bx, ddy = s.mate.y - s.by;
                double dd = dl(ddx, ddy);
                if (dd > 1) {
                    double ksp = (TUNE == 98) ? 600.0 : (double)CFG.kick_max;
                    kx = (ll)std::llround(ddx / dd * ksp);
                    ky = (ll)std::llround(ddy / dd * ksp);
                }
                if (DBG) std::cerr << T << " KICKOFFPASS\n";
            } else if (inReach && s.me.cd == 0) {
                genCands(s, cands);
                int best = -1000000;
                ll bkx = 0, bky = 0;
                for (const Cand& q : cands) {
                    int sc = evalBall(s, q.kx, q.ky, true);
                    if (sc > best) { best = sc; bkx = q.kx; bky = q.ky; }
                }
                if (DBG)
                    std::cerr << T << " PICK " << best << " k=" << bkx << "," << bky << "\n";
                if (best > -300) { kx = bkx; ky = bky; }
                if (kx == 0 && ky == 0) {
                    ll tx = std::min<ll>(CFG.w - 600, s.bx + 2000), ty = MIDY;
                    moveTo(s.me, tx, ty, ax, ay);
                }
            } else {
                int i = (iMe >= 0) ? iMe : (T0.n ? T0.n - 1 : -1);
                if (TUNE == 91 && iMe >= 0) i = std::min<int>(T0.n - 1, iMe + 1);
                if (TUNE == 92 && iMe >= 0) i = std::max<int>(0, iMe - 1);
                if (TUNE == 36) {
                    int bestI = -1; ll bestX = -1;
                    for (int k = 0; k < T0.n; ++k) {
                        double late = (double)stepsToReach(s.me, T0.x[k], T0.y[k], 300.0) - (k + 1);
                        if (late <= 1.0 && T0.x[k] > bestX) { bestX = T0.x[k]; bestI = k; }
                    }
                    if (bestI >= 0) i = bestI;
                }
                ll tx = s.bx, ty = s.by;
                if (i >= 0) { tx = T0.x[i]; ty = T0.y[i]; }
                if (TUNE == 22) {
                    double late = (i >= 0) ? (double)stepsToReach(s.me, tx, ty, 300.0) - (i + 1) : 99;
                    if (late > 3.0) {
                        tx = std::max<ll>(400, s.bx - 2000);
                        ty = MIDY + (s.by - MIDY) / 2;
                        ty = std::max<ll>(GY0 + 250, std::min<ll>(GY1 - 250, ty));
                    }
                }
                moveTo(s.me, tx, ty, ax, ay);
            }
        } else {
            // 后卫：先看能不能拦住球的轨迹；拦不住就站在球门角度平分线上
            ll pbx = s.bx, pby = s.by;
            if (TUNE == 105) { pbx += s.bvx; pby += s.bvy; pbx = std::max<ll>(300, pbx); pby = std::max<ll>(200, std::min<ll>(CFG.h - 200, pby)); }
            if (TUNE == 54) { pbx += s.bvx * 2; pby += s.bvy * 2; pbx = std::max<ll>(300, pbx); pby = std::max<ll>(200, std::min<ll>(CFG.h - 200, pby)); }
            ll kx0 = 650 + std::max<ll>(0, std::min<ll>(500, (pbx - 3000) / 6));
            if (TUNE == 17) kx0 = 400 + std::max<ll>(0, std::min<ll>(300, (s.bx - 3000) / 8));
            double fr = (pbx > 1) ? (1.0 - (double)kx0 / (double)pbx) : 0.0;
            if (fr < 0) fr = 0;
            if (fr > 1) fr = 1;
            ll y1 = pby + (ll)std::llround((double)(GY0 - pby) * fr);
            ll y2 = pby + (ll)std::llround((double)(GY1 - pby) * fr);
            ll ty = (y1 + y2) / 2;
            ll ylo = GY0 + 250, yhi = GY1 - 250;
            if ((TUNE == 16 || TUNE == 19) && s.bx > 3000) { ylo = MIDY - 420; yhi = MIDY + 420; }
            if (TUNE == 24 && s.bx > 3000) { ylo = MIDY - 700; yhi = MIDY + 700; }
            if (TUNE == 25) { kx0 = 1600 + std::max<ll>(0, std::min<ll>(500, (s.bx - 3000) / 6)); }
            if (TUNE == 49) kx0 = 450 + std::max<ll>(0, std::min<ll>(400, (s.bx - 3000) / 7));
            if (TUNE == 78) kx0 = 520 + std::max<ll>(0, std::min<ll>(450, (s.bx - 3000) / 6));
            if (TUNE == 50) kx0 = 850 + std::max<ll>(0, std::min<ll>(500, (s.bx - 3000) / 6));
            ty = std::max<ll>(ylo, std::min<ll>(yhi, ty));

            bool danger = (T0.goal < 0) || (s.bx < (TUNE == 59 ? 6000 : (TUNE == 79 ? 3500 : 4500))) || (s.bvx < -150 && s.bx < (TUNE == 90 ? 10000 : (TUNE == 102 ? 6000 : 8000)));
            int iSave = danger ? bestPoint(s.me, T0, -100000, (TUNE == 26 && T0.goal < 0) ? 7000 : 2600) : -1;
            double late = 1e9;
            if (iSave >= 0) late = (double)stepsToReach(s.me, T0.x[iSave], T0.y[iSave], 300.0) - (iSave + 1);

            bool weHave = (dl(s.bx - s.me.x, s.by - s.me.y) < dl(s.bx - s.op[0].x, s.by - s.op[0].y) + 200 &&
                           dl(s.bx - s.me.x, s.by - s.me.y) < dl(s.bx - s.op[1].x, s.by - s.op[1].y) + 200) ||
                          (dl(s.bx - s.mate.x, s.by - s.mate.y) < dl(s.bx - s.op[0].x, s.by - s.op[0].y) &&
                           dl(s.bx - s.mate.x, s.by - s.mate.y) < dl(s.bx - s.op[1].x, s.by - s.op[1].y));
            if (TUNE == 5) {
                ll homeX = (IDX == 0) ? 6100 : 4400;
                ll ddx = s.bx - s.me.x, ddy = s.by - s.me.y;
                double db = dl(ddx, ddy);
                if (db < 1800 && s.me.cd == 0) {
                    kx = 0; ky = 0;  // 近身就等下一步踢
                }
                ll ty = MIDY + (s.by - MIDY) * 3 / 4;
                ty = std::max<ll>(GY0 + 300, std::min<ll>(GY1 - 300, ty));
                ll tx = homeX;
                if (db < 2200) { tx = s.bx; ty = s.by; }
                moveTo(s.me, tx, ty, ax, ay);
            } else if (TUNE == 1 && !inReach && weHave && s.bx > 5500) {
                ll sx = std::min<ll>(5000, s.bx - 2000);
                ll sy = MIDY + (s.by - MIDY) / 3;
                sy = std::max<ll>(GY0 + 200, std::min<ll>(GY1 - 200, sy));
                moveTo(s.me, sx, sy, ax, ay);
            } else if (TUNE == 2 && !inReach) {
                int i = (iMate >= 0) ? iMate : (T0.n ? T0.n - 1 : -1);
                if (i >= 0) moveTo(s.me, T0.x[i], T0.y[i], ax, ay);
                else moveTo(s.me, s.bx, s.by, ax, ay);
            } else if (TUNE == 3 && !inReach) {
                int i = bestLate(s.me, T0, 2.0);
                ll lim = std::max<ll>(1200, s.bx - 800);
                ll tx = (i >= 0 && T0.x[i] <= lim) ? T0.x[i] : std::min<ll>(lim, s.bx);
                ll ty = (i >= 0 && T0.x[i] <= lim) ? T0.y[i] : s.by;
                moveTo(s.me, tx, std::max<ll>(GY0 + 250, std::min<ll>(GY1 - 250, ty)), ax, ay);
            } else if (inReach && s.me.cd == 0 && s.bx < 5000) {
                genCands(s, cands);
                int best = -1000000;
                ll bkx = 0, bky = 0;
                for (const Cand& q : cands) {
                    int sc = evalBall(s, q.kx, q.ky, false);
                    if (sc > best) { best = sc; bkx = q.kx; bky = q.ky; }
                }
                if (DBG) std::cerr << T << " GKICK " << best << " k=" << bkx << "," << bky << "\n";
                if (best > -300) { kx = bkx; ky = bky; }
                if (kx == 0 && ky == 0) moveTo(s.me, 1500, MIDY, ax, ay);
            } else if (iSave >= 0 && late <= (TUNE == 93 ? 0.0 : (TUNE == 94 ? 1.5 : 0.5))) {
                moveTo(s.me, T0.x[iSave], T0.y[iSave], ax, ay);
            } else {
                if (TUNE == 19 && s.bx > 7000) {
                    ll sx = std::min<ll>(3000, s.bx - 2500);
                    ll sy = MIDY + (s.by - MIDY) / 3;
                    moveTo(s.me, sx, std::max<ll>(GY0 + 200, std::min<ll>(GY1 - 200, sy)), ax, ay);
                } else {
                    moveTo(s.me, kx0, ty, ax, ay);
                }
            }
        }

        std::cout << ax << ' ' << ay << ' ' << kx << ' ' << ky << ' ' << 0 << std::endl;
    }
    return 0;
}
