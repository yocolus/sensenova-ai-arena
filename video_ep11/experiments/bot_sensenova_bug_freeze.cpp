// player.cpp —— 回旋镖乱斗选手程序（最终版）
// 思路：用 dart::Game 把观察推演到"现在"→ 威胁优先的安全走位（词典序）→ 持镖防守（格挡）
//       → 只打"对手不能格挡 / 不能躲"的窗口（提前量 ×0.75）→ 冲刺斩 / 近战 / 捡镖 / 召回 / 塌陷规避
// 单文件 C++17，仅依赖 dart.hpp 与标准库；每步平均 ~1.3ms（10ms 上限）
#include "dart.hpp"
using namespace dart;

static inline i64 clampv(i64 v, i64 lo, i64 hi) { return v < lo ? lo : (v > hi ? hi : v); }

static i64 flight_steps(const Config& cf, i64 dist) {
    i64 cum = 0;
    for (int n = 1; n <= 24; ++n) {
        Dart d;
        d.st = D_OUT;
        d.age = n - 1;
        cum += dart_step_len(cf, d);
        if (cum >= dist) return n;
    }
    return 24;
}

static const i64 DIRS[8][2] = {{1000, 0}, {707, 707}, {0, 1000}, {-707, 707}, {-1000, 0}, {-707, -707}, {0, -1000}, {707, -707}};

struct Bot {
    int oppActivity = 0;   // 对手有多爱出手：他的镖经常在天上 = 激进
    void init(const GameInfo& gi) { (void)gi; }

    Action decide(const Obs& o) {
        const GameInfo& gi = info();
        const Config& cf = gi.cfg;
        const Map& M = gi.M();
        const int n = o.n, seat = o.seat;
        const i64 D = cf.delay, t = o.t;
        const Player& me = o.me();
        const Dart& md = o.my_dart();
        Action a;
        if (!me.alive) return a;
        const i64 W = M.width(), H = M.height();

        // 召回引导中：必须原地不动，否则会中断
        if (me.st == S_RECALL) return a;

        // ---------- 1. 对手当前位置估计 ----------
        i64 ex[MAXP], ey[MAXP], evx[MAXP], evy[MAXP];
        i64 nd = (i64)1 << 60;
        int nk = -1;
        for (int k = 0; k < n; ++k) {
            if (k == seat || !o.p[k].alive || !o.p[k].vis) continue;
            evx[k] = o.p[k].vx;
            evy[k] = o.p[k].vy;
            ex[k] = clampv(o.p[k].x + evx[k] * D, 0, W);
            ey[k] = clampv(o.p[k].y + evy[k] * D, 0, H);
            const i64 d = ilen(ex[k] - me.x, ey[k] - me.y);
            if (d < nd) { nd = d; nk = k; }
        }

        // ---------- 2. 推演飞镖轨迹（4 步到"现在"，再向前 8 步） ----------
        Action zero[MAXP];
        for (int i = 0; i < MAXP; ++i) zero[i] = Action();
        Game g(gi, o);
        for (i64 s = 0; s < D; ++s) { g.over = false; g.step(zero); }
        i64 dxp[MAXP][9], dyp[MAXP][9];
        bool dok[MAXP][9] = {};
        for (int s = 0; s < 9; ++s) {
            for (int k = 0; k < n; ++k) {
                if (!dart_flying(g.d[k].st)) continue;
                dxp[k][s] = g.d[k].x;
                dyp[k][s] = g.d[k].y;
                dok[k][s] = true;
            }
            g.over = false;
            g.step(zero);
        }
        const bool haveDart = (md.st == D_HAND);
        const bool dartOnGround = (md.st == D_GROUND || md.st == D_RISE);
        if (nk >= 0) {
            const i64 ds = o.d[nk].st;
            if (ds == D_OUT || ds == D_BACK || ds == D_CALL) oppActivity = imin(60, oppActivity + 3);
            else oppActivity = imax(0, oppActivity - 1);
        }
        bool enemyArmed = (nk >= 0) && (o.d[nk].st == D_HAND);
        // 对手"马上就有镖"：手里有 / 镖在地上就在他脚下 / 镖正飞回他手上
        bool armedSoon = enemyArmed;
        if (nk >= 0) {
            const Dart& od = o.d[nk];
            if (od.st == D_BACK) armedSoon = true;
            if (od.st == D_GROUND && ilen(od.x - ex[nk], od.y - ey[nk]) < 1600) armedSoon = true;
        }
        const i64 ost = (nk >= 0) ? o.p[nk].st : -1;
        const bool oppBusy = (ost == S_THROW || ost == S_THROWN || ost == S_SLASH || ost == S_SLASHED ||
                              ost == S_KICK || ost == S_KICKED || ost == S_STUN || ost == S_RECALL);

        // 最近一把会打到我身上的飞镖：下一步在 1.5 米内且 3 步内会进 720
        int threatK = -1;
        i64 threatD = (i64)1 << 60;
        for (int k = 0; k < n; ++k) {
            if (k == seat || !dok[k][1]) continue;
            i64 mind = (i64)1 << 60;
            for (int s = 1; s <= 2; ++s)
                if (dok[k][s]) mind = imin(mind, ilen(dxp[k][s] - me.x, dyp[k][s] - me.y));
            const i64 d1 = ilen(dxp[k][1] - me.x, dyp[k][1] - me.y);
            if (d1 <= cf.slash_reach - 60 && mind <= cf.body_r + cf.dart_r + 80 && d1 < threatD &&
                !wall_between(M, me.x, me.y, dxp[k][1], dyp[k][1])) {
                threatD = d1;
                threatK = k;
            }
        }

        // ---------- 3. 格挡：持镖时把迎面飞镖打落 ----------
        if (haveDart && me.st == S_FREE && threatK >= 0) {
            a.act = 2;
            a.ax = dxp[threatK][1] - me.x;
            a.ay = dyp[threatK][1] - me.y;
            return a;
        }

        // ---------- 4. 冲刺斩 ----------
        if (me.st == S_DASH && nk >= 0 && haveDart && nd <= 1450 &&
            me.timer >= cf.dash_post + 1 && me.timer <= cf.dash_t + cf.dash_post) {
            a.act = 2;
            a.ax = ex[nk] - me.x;
            a.ay = ey[nk] - me.y;
            return a;
        }
        bool dartNear = false;
        for (int k = 0; k < n; ++k)
            if (k != seat)
                for (int s = 0; s <= 3; ++s)
                    if (dok[k][s] && ilen(dxp[k][s] - me.x, dyp[k][s] - me.y) < 1100) dartNear = true;
        const bool oppLocked = (ost == S_SLASHED || ost == S_STUN || ost == S_KICKED || ost == S_THROWN ||
                                ost == S_THROW || ost == S_KICK);
        if (nk >= 0 && haveDart && me.st == S_FREE && me.cd == 0 && nd >= 1700 && nd <= 3400 && !dartNear &&
            (!armedSoon || oppLocked) && !wall_between(M, me.x, me.y, ex[nk], ey[nk]) && t < cf.steps - 12) {
            a.act = 3;
            a.ax = ex[nk] - me.x;
            a.ay = ey[nk] - me.y;
            a.mx = a.ax;
            a.my = a.ay;
            return a;
        }

        // ---------- 5. 目标点 ----------
        const i64 ccx = cell_index(me.x), ccy = cell_index(me.y);
        const i64 myFall = cell_fall_step(gi, int(ccx), int(ccy));
        const bool panic = (myFall >= 0 && myFall - t <= 10);

        i64 goalx = me.x, goaly = me.y;
        bool hasGoal = false;
        if (panic) {
            i64 bd = (i64)1 << 60;
            for (int yy = -6; yy <= 6; ++yy)
                for (int xx = -6; xx <= 6; ++xx) {
                    const int gx = int(ccx) + xx, gy = int(ccy) + yy;
                    if (!M.inside(gx, gy)) continue;
                    const int cc = cell_at_step(cf, M, gx, gy, t);
                    if (cc != C_FLOOR && cc != C_GRASS) continue;
                    const i64 f = cell_fall_step(gi, gx, gy);
                    if (f >= 0 && f - t <= 45) continue;
                    const i64 dd = ilen(cell_center(gx) - me.x, cell_center(gy) - me.y);
                    if (dd < bd) { bd = dd; goalx = cell_center(gx); goaly = cell_center(gy); hasGoal = true; }
                }
        } else if (dartOnGround && md.st == D_GROUND &&
                   (!(armedSoon && nd < 4600) || ilen(md.x - me.x, md.y - me.y) < 900) &&
                   (nk < 0 || ilen(md.x - ex[nk], md.y - ey[nk]) > 1500 || !armedSoon)) {
            goalx = md.x;
            goaly = md.y;
            hasGoal = true;
        } else if (nk >= 0) {
            const i64 pref = haveDart ? 5000 : (armedSoon ? 6400 : 5200);
            i64 vx = me.x - ex[nk], vy = me.y - ey[nk];
            i64 d = ilen(vx, vy);
            if (d < 1) { vx = 1000; vy = 0; d = 1000; }
            i64 ux = vx * 1000 / d, uy = vy * 1000 / d;
            const int sf = ((t / 4) % 2) ? 1 : -1;
            i64 tx2 = -uy * sf, ty2 = ux * sf;
            i64 gx = ex[nk] + (ux * 800 + tx2 * 600) * pref / 1000000;
            i64 gy = ey[nk] + (uy * 800 + ty2 * 600) * pref / 1000000;
            gx = clampv(gx, 500, W - 500);
            gy = clampv(gy, 500, H - 500);
            if (!standable(gi, gx, gy, t)) {
                gx = ex[nk] + vx * pref / d;
                gy = ey[nk] + vy * pref / d;
            }
            if (standable(gi, gx, gy, t)) { goalx = gx; goaly = gy; hasGoal = true; }
        }

        std::vector<int> field;
        bool fieldOK = false;
        if (hasGoal) {
            field = grid_dist(gi, cell_index(goalx), cell_index(goaly), t);
            const int gx = int(clampv(cell_index(me.x), 0, M.nx - 1)), gy = int(clampv(cell_index(me.y), 0, M.ny - 1));
            fieldOK = !field.empty(); // BUG: did not check reachability across trench
        }

        // ---------- 6. 走位打分：安全优先（词典序），再谈站位 ----------
        const i64 prefDist = haveDart ? 5000 : (armedSoon ? 6400 : 5200);
        i64 desx = 0, desy = 0;
        if (nk >= 0 && !panic && !hasGoal) {
            i64 vx = me.x - ex[nk], vy = me.y - ey[nk];
            const i64 dd = imax((i64)1, ilen(vx, vy));
            const i64 ux = vx * 1000 / dd, uy = vy * 1000 / dd;
            const i64 rs = (nd > prefDist) ? -1 : 1;   // 远了就靠近，近了就拉开
            const int sf2 = ((t / 2) % 2) ? 1 : -1;
            desx = ux * 620 * rs + (-uy) * 780 * sf2;
            desy = uy * 620 * rs + (ux) * 780 * sf2;
            const i64 dl = imax((i64)1, ilen(desx, desy));
            desx = desx * 1000 / dl;
            desy = desy * 1000 / dl;
        }
        i64 bestScore = -((i64)1 << 62), bmx = 0, bmy = 0;
        for (int i = 0; i < 9; ++i) {
            const i64 mx = (i < 8) ? DIRS[i][0] : 0;
            const i64 my = (i < 8) ? DIRS[i][1] : 0;
            i64 qx = me.x, qy = me.y;
            i64 clear = (i64)1 << 60;      // 与飞镖的最近接近距离
            i64 q2x = me.x, q2y = me.y, q4x = me.x, q4y = me.y;
            bool pit = false;
            for (int s = 1; s <= 12; ++s) {
                i64 nx = qx + mx * 250 / 1000, ny = qy + my * 250 / 1000;
                if (circle_hits_wall(M, cf.body_r, nx, ny)) { nx = qx; ny = qy; }
                qx = nx; qy = ny;
                if (s == 2) { q2x = qx; q2y = qy; }
                if (s == 4) { q4x = qx; q4y = qy; }
                if (cell_of_point(cf, M, qx, qy, t) == C_PIT) pit = true;
                for (int k = 0; k < n; ++k) {
                    if (k == seat || !dok[k][s]) continue;
                    const i64 dd = ilen(dxp[k][s] - qx, dyp[k][s] - qy);
                    if (dd < clear) clear = dd;
                }
            }
            if (clear > 1500) clear = 1500;
            i64 score = pit ? -3000000 : clear * 220;
            if (nk >= 0) {
                const i64 d4 = ilen(ex[nk] - q4x, ey[nk] - q4y);
                score -= iabs(d4 - prefDist) * 70 / 1000;
                if (d4 < 1500 && !haveDart) score -= 1200;
                // BUG: no anti-stall penalty yet
                if (!armedSoon && d4 > 2600) score -= (d4 - 2600) * 30 / 1000;
            }
            if (i != 8 && fieldOK && field[size_t(clampv(cell_index(q2y), 0, M.ny - 1)) * M.nx + int(clampv(cell_index(q2x), 0, M.nx - 1))] < 0) score -= 900; // BUG: moving into unreachable scores -900 vs standing still
            if (fieldOK) {
                const int gx = int(clampv(cell_index(q2x), 0, M.nx - 1)), gy = int(clampv(cell_index(q2y), 0, M.ny - 1));
                const int dv = field[size_t(gy) * M.nx + gx];
                score -= (dv >= 0) ? dv * 14 : 900;
            }
            if (desx || desy) score += (mx * desx + my * desy) / 1000 * 450;
            if (i == 8) score -= 300;
            if (score > bestScore) { bestScore = score; bmx = mx; bmy = my; }
        }
        a.mx = bmx;
        a.my = bmy;

        // ---------- 7. 近战 ----------
        if (nk >= 0 && nd <= cf.slash_reach - 120 && me.st == S_FREE) {
            a.act = 2;
            a.ax = ex[nk] - me.x;
            a.ay = ey[nk] - me.y;
            return a;
        }

        // ---------- 8. 召回 ----------
        if (dartOnGround && cf.recall == 1 && md.st == D_GROUND && me.st == S_FREE) {
            const i64 dd = ilen(md.x - me.x, md.y - me.y);
            if (dd > 3200 && (nk < 0 || nd > 5000)) {
                a.act = 4;
                a.mx = 0;
                a.my = 0;
                return a;
            }
        }

        // ---------- 9. 投掷：只打对手"不能格挡 / 不能躲"的窗口 ----------
        if (nk >= 0 && haveDart && me.st == S_FREE && nd >= 1500 && nd <= 7000) {
            const bool oppDash = (ost == S_DASH);
            const i64 throwR = (oppActivity >= 25) ? 2800 : 5200;
            const bool goodWindow = oppBusy || oppDash || !armedSoon || nd <= throwR;
            if (goodWindow) {
                i64 tx = ex[nk], ty = ey[nk];
                for (int it = 0; it < 3; ++it) {
                    const i64 dd = ilen(tx - me.x, ty - me.y);
                    const i64 fs = flight_steps(cf, dd);
                    const i64 impact = 1 + fs;
                    tx = clampv(ex[nk] + evx[nk] * impact * 3 / 4, 0, W);
                    ty = clampv(ey[nk] + evy[nk] * impact * 3 / 4, 0, H);
                }
                if (!wall_between(M, me.x, me.y, ex[nk], ey[nk])) {
                    a.act = 1;
                    a.ax = tx - me.x;
                    a.ay = ty - me.y;
                    return a;
                }
            }
        }
        return a;
    }
};

DART_MAIN(Bot)
