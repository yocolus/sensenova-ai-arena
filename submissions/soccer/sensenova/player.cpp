// player.cpp —— 2v2 简化足球（个人赛）
// 队名：Raccoon Press   战术核心：门侧卡位 + 边角反弹远射
#include "soccer.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <vector>

using namespace soccer;
using i64 = long long;

static Config CFG;
static int IDX = 0;
static i64 W_ = 12000, H_ = 8000, GY0_ = 3000, GY1_ = 5000;
static const i64 MAXU = 391;
static i64 GX_ = 0, GYc_ = 4000;  // 己方球门中心

static inline i64 d2(i64 x, i64 y) { return x * x + y * y; }
static inline i64 clampi(i64 v, i64 lo, i64 hi) { return v < lo ? lo : (v > hi ? hi : v); }

static i64 USTAB[1002];

static i64 stopDist(i64 v) {
    i64 d = 0;
    while (v > 0) {
        i64 a = -40;
        if (v + a < 0) a = -v;
        i64 u = v + a;
        d += u;
        v = (u * 9) / 10;
    }
    return d;
}

static void initTab() {
    for (int i = 0; i <= 1000; ++i) {
        i64 D = (i64)i * 10;
        i64 best = 0;
        for (i64 u = 0; u <= MAXU; ++u) {
            if (stopDist(u) <= D)
                best = u;
            else
                break;
        }
        USTAB[i] = best;
    }
    USTAB[1001] = MAXU;
}

static void seek(i64 px, i64 py, i64 vx, i64 vy, i64 tx, i64 ty, i64& ax, i64& ay) {
    i64 dx = tx - px, dy = ty - py;
    double d = std::sqrt((double)dx * dx + (double)dy * dy);
    i64 u = (d >= 10000.0) ? MAXU : USTAB[(int)(d / 10)];
    if (d < 70.0) u = 0;
    double ux = (d > 1e-9) ? dx / d : 0.0, uy = (d > 1e-9) ? dy / d : 0.0;
    double dvx = ux * (double)u - (double)vx;
    double dvy = uy * (double)u - (double)vy;
    double m = std::sqrt(dvx * dvx + dvy * dvy);
    if (m > 40.0) {
        dvx *= 40.0 / m;
        dvy *= 40.0 / m;
    }
    ax = (i64)std::llround(dvx);
    ay = (i64)std::llround(dvy);
}

struct S {
    i64 t = 0, left = 0, ms = 0, os = 0, msg = 0;
    i64 bx = 0, by = 0, bvx = 0, bvy = 0;
    i64 x[4] = {}, y[4] = {}, vx[4] = {}, vy[4] = {}, cd[4] = {};
};

struct Act {
    i64 ax = 0, ay = 0, kx = 0, ky = 0, msg = 0;
};

static std::vector<BallPt> g_path;
static int g_n = 0;

static int chaseStep(const S& s, int who, int maxSteps, i64 rad) {
    i64 px = s.x[who], py = s.y[who], vx = s.vx[who], vy = s.vy[who];
    for (int k = 0; k < maxSteps; ++k) {
        i64 tx = s.bx, ty = s.by;
        if (k > 0) {
            int j = std::min(k - 1, g_n - 1);
            if (j >= 0) {
                tx = g_path[j].x;
                ty = g_path[j].y;
            }
        }
        if (d2(px - tx, py - ty) <= rad * rad) return k;
        i64 ax, ay;
        seek(px, py, vx, vy, tx, ty, ax, ay);
        vx += ax;
        vy += ay;
        px += vx;
        py += vy;
        vx = vx * 9 / 10;
        vy = vy * 9 / 10;
    }
    return maxSteps;
}

static inline bool canKick(const S& s, int who) {
    return s.cd[who] == 0 && d2(s.x[who] - s.bx, s.y[who] - s.by) <= 500 * 500;
}

static bool blockedBy(const S& s, int who, const std::vector<BallPt>& p, int upto, i64 rad) {
    i64 px = s.x[who], py = s.y[who], vx = s.vx[who], vy = s.vy[who];
    for (int k = 0; k < upto && k < (int)p.size(); ++k) {
        i64 ax, ay;
        seek(px, py, vx, vy, p[k].x, p[k].y, ax, ay);
        vx += ax;
        vy += ay;
        px += vx;
        py += vy;
        vx = vx * 9 / 10;
        vy = vy * 9 / 10;
        if (d2(px - p[k].x, py - p[k].y) <= rad * rad) return true;
    }
    return false;
}

static void dirVec(i64 fx, i64 fy, i64 tx, i64 ty, i64 len, i64& ox, i64& oy) {
    double dx = (double)(tx - fx), dy = (double)(ty - fy);
    double d = std::sqrt(dx * dx + dy * dy);
    if (d < 1e-9) {
        ox = 0;
        oy = 0;
        return;
    }
    ox = (i64)std::llround(dx / d * (double)len);
    oy = (i64)std::llround(dy / d * (double)len);
    clamp_len(ox, oy, len);
}

// ------------------------------------------------------------------ 踢球评估

struct KC {
    double sc = -1e18;
    i64 kx = 0, ky = 0;
};

static void consider(const S& s, int mate, i64 kx, i64 ky, double bonus, double penalty, KC& best) {
    if (kx == 0 && ky == 0) return;
    // 不能把自己挡住
    if (d2(s.x[0] - (s.bx + kx), s.y[0] - (s.by + ky)) <= 470 * 470) return;
    std::vector<BallPt> p;
    int r = predict_ball(CFG, s.bx, s.by, kx, ky, 70, p);
    int n = (int)p.size();
    double sc;
    if (r > 0) {
        bool blk = blockedBy(s, 2, p, n, 470) || blockedBy(s, 3, p, n, 470);
        bool mblk = blockedBy(s, mate, p, n, 470);
        sc = 500.0 - (double)n * 5.0;
        if (blk) sc -= 300.0;
        if (mblk) sc -= 150.0;
    } else if (r < 0) {
        sc = -1e6;
    } else {
        i64 ex = n ? p[n - 1].x : s.bx;
        i64 ey = n ? p[n - 1].y : s.by;
        double dUs = std::min(std::sqrt((double)d2(ex - s.x[0], ey - s.y[0])),
                              std::sqrt((double)d2(ex - s.x[1], ey - s.y[1])));
        double dTh = std::min(std::sqrt((double)d2(ex - s.x[2], ey - s.y[2])),
                              std::sqrt((double)d2(ex - s.x[3], ey - s.y[3])));
        sc = (dTh - dUs) * 0.025 + (double)(ex - 6000) * 0.015;
        if (ex < 1600) sc -= 60.0;
    }
    sc += bonus - penalty;
    if (sc > best.sc) {
        best.sc = sc;
        best.kx = kx;
        best.ky = ky;
    }
}

static void chooseKick(const S& s, int mate, bool keeperRole, i64& kx, i64& ky) {
    kx = ky = 0;
    if (!canKick(s, 0)) return;
    KC best;
    // 1) 直射（含近角/远角）
    for (i64 gy = GY0_ + 120; gy <= GY1_ - 120; gy += 160) {
        i64 vx, vy;
        dirVec(s.bx, s.by, W_ + 300, gy, 800, vx, vy);
        consider(s, mate, vx, vy, 0.0, 0.0, best);
    }
    // 2) 上下墙反弹射门
    const i64 wy1 = H_ - 150, wy0 = 150;
    for (i64 gy = GY0_ + 150; gy <= GY1_ - 150; gy += 250) {
        i64 vx, vy;
        dirVec(s.bx, s.by, W_ + 400, 2 * wy1 - gy, 800, vx, vy);
        consider(s, mate, vx, vy, 0.0, 45.0, best);
        dirVec(s.bx, s.by, W_ + 400, 2 * wy0 - gy, 800, vx, vy);
        consider(s, mate, vx, vy, 0.0, 45.0, best);
    }
    // 3) 带球/出球方向：朝对方半场若干点
    for (i64 tx : {W_ - 600, W_ - 2500, W_ - 4500, (i64)7000, (i64)4000}) {
        for (i64 ty : {1500, 3000, 4000, 5000, 6500}) {
            if (tx == W_ - 600 && (ty == 4000)) continue;
            for (i64 spd : {(i64)520, (i64)760}) {
                i64 vx, vy;
                dirVec(s.bx, s.by, tx, ty, spd, vx, vy);
                consider(s, mate, vx, vy, 0.0, keeperRole ? 10.0 : 0.0, best);
            }
        }
    }
    if (best.sc > 0.0) {
        kx = best.kx;
        ky = best.ky;
    }
}

// ------------------------------------------------------------------ 站位

static void goalSidePoint(i64 bx, i64 by, i64 off, i64& tx, i64& ty) {
    double dx = (double)(GX_ - bx), dy = (double)(GYc_ - by);
    double d = std::sqrt(dx * dx + dy * dy);
    if (d < 1.0) d = 1.0;
    tx = bx + (i64)std::llround(dx / d * (double)off);
    ty = by + (i64)std::llround(dy / d * (double)off);
}

static void keeperTarget(const S& s, i64& tx, i64& ty) {
    // 球到我方球门的投影 y
    i64 projY = s.by;
    for (int k = 0; k < g_n; ++k) {
        if (g_path[k].x < 600) {
            projY = g_path[k].y;
            break;
        }
    }
    i64 yc = clampi(projY, GY0_, GY1_);
    // 靠球门一侧收一点，兼顾远角
    i64 y = yc;
    y = clampi(y, GY0_ + 80, GY1_ - 80);
    i64 x = 560;
    // 球逼近时贴身封堵
    double db = std::sqrt((double)d2(s.bx - GX_, s.by - GYc_));
    if (db < 1600) {
        i64 px, py;
        goalSidePoint(s.bx, s.by, 430, px, py);
        px = std::max<i64>(px, 340);
        tx = px;
        ty = py;
        return;
    }
    tx = x;
    ty = y;
    // 出击：如果能在 8 步内于 x<1300 处截到球路，就去截
    i64 px = s.x[0], py = s.y[0], vx = s.vx[0], vy = s.vy[0];
    for (int k = 1; k <= 10 && k < g_n; ++k) {
        i64 qx = g_path[k - 1].x, qy = g_path[k - 1].y;
        i64 ax, ay;
        seek(px, py, vx, vy, qx, qy, ax, ay);
        vx += ax; vy += ay; px += vx; py += vy; vx = vx * 9 / 10; vy = vy * 9 / 10;
        if (qx < 1600 && d2(px - qx, py - qy) <= 400 * 400) {
            tx = px;
            ty = py;
            break;
        }
    }
}

static Act decide(const S& s, int me, int mate) {
    Act A;
    g_n = (int)g_path.size();
    int tMe = chaseStep(s, me, 50, 400);

    bool keeperRole = (IDX == 1);
    i64 tx, ty;

    if (keeperRole) {
        keeperTarget(s, tx, ty);
    } else {
        // 前锋：抢球（门侧接近点）
        i64 bx = s.bx, by = s.by;
        if (tMe < 50 && g_n > 0) {
            int j = std::min(tMe, g_n - 1);
            bx = g_path[j].x;
            by = g_path[j].y;
        } else if (g_n > 0) {
            bx = g_path[g_n - 1].x;
            by = g_path[g_n - 1].y;
        }
        i64 extra = (bx > 5500) ? (bx - 5500) * 7 / 10 : 0;
        goalSidePoint(bx, by, 420 + extra, tx, ty);
        tx = clampi(tx, 200, W_ - 200);
        ty = clampi(ty, 200, H_ - 200);
    }

    if (canKick(s, me)) {
        i64 kx, ky;
        chooseKick(s, mate, keeperRole, kx, ky);
        A.kx = kx;
        A.ky = ky;
    }
    seek(s.x[me], s.y[me], s.vx[me], s.vy[me], tx, ty, A.ax, A.ay);
    int role = keeperRole ? 0 : 2;
    A.msg = role * 64 + clampi(tx / 200, 0, 63);
    return A;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::string magic;
    long long ver;
    long long W, H, GOAL, CHAMFER, RP, RB;
    long long ACC_MAX, PF_N, PF_D, BF_N, BF_D;
    long long KICK_MAX, KICK_REACH, KICK_COOLDOWN;
    long long ew_n, ew_d, eb_n, eb_d, ep_n, ep_d;
    long long STEPS, STALL, MSG_MAX;
    long long STEP_MS, FIRST_MS;
    if (!(std::cin >> magic >> ver)) return 0;
    std::cin >> W >> H >> GOAL >> CHAMFER >> RP >> RB;
    std::cin >> ACC_MAX >> PF_N >> PF_D >> BF_N >> BF_D;
    std::cin >> KICK_MAX >> KICK_REACH >> KICK_COOLDOWN;
    std::cin >> ew_n >> ew_d >> eb_n >> eb_d >> ep_n >> ep_d;
    std::cin >> STEPS >> STALL >> MSG_MAX;
    std::cin >> IDX >> STEP_MS >> FIRST_MS;

    CFG.w = W; CFG.h = H; CFG.goal = GOAL; CFG.chamfer = CHAMFER;
    CFG.rp = RP; CFG.rb = RB; CFG.acc_max = ACC_MAX;
    CFG.pf_n = PF_N; CFG.pf_d = PF_D; CFG.bf_n = BF_N; CFG.bf_d = BF_D;
    CFG.kick_max = KICK_MAX; CFG.kick_reach = KICK_REACH; CFG.kick_cooldown = KICK_COOLDOWN;
    CFG.steps = STEPS; CFG.stall = STALL; CFG.msg_max = MSG_MAX;
    W_ = W; H_ = H;
    GY0_ = (H - GOAL) / 2; GY1_ = (H + GOAL) / 2;
    GX_ = 0; GYc_ = H / 2;
    initTab();

    S s;
    while (std::cin >> s.t >> s.left >> s.ms >> s.os >> s.msg >> s.bx >> s.by >> s.bvx >> s.bvy) {
        for (int i = 0; i < 4; ++i) std::cin >> s.x[i] >> s.y[i] >> s.vx[i] >> s.vy[i] >> s.cd[i];
        predict_ball(CFG, s.bx, s.by, s.bvx, s.bvy, 90, g_path);
        Act a = decide(s, 0, 1);
        std::cout << a.ax << ' ' << a.ay << ' ' << a.kx << ' ' << a.ky << ' ' << a.msg << std::endl;
    }
    return 0;
}
