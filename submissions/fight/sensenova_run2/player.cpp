// player.cpp —— 武林大会 · 格斗对决
#include "fight.hpp"
using namespace fight;

struct Bot {
    static const int SKILL = 0;

    int seat = 0, n = 2, mode = 0, boss = -1;
    Config cf;
    std::shared_ptr<const Map> mp;
    int tm[MAXP] = {0, 1, 2, 3, 4, 5};
    int amask = 0;
    i64 lastWhiff = -200;
    i64 hurtEnd = -200;

    void init(const GameInfo& gi) {
        seat = gi.me(); n = gi.n; mode = gi.cf.mode; boss = gi.boss();
        cf = gi.cf; mp = gi.map; amask = 0;
        for (int i = 0; i < n; ++i) { tm[i] = gi.team_of(i); if (tm[i] == tm[seat]) amask |= 1 << i; }
    }
    bool isAlly(int i) const { return i >= 0 && i < n && ((amask >> i) & 1) != 0; }
    bool isEnemy(int i) const { return i >= 0 && i < n && !isAlly(i); }
    static bool freeSt(i64 s) { return s == S_IDLE || s == S_GUARD; }
    bool superAirOk() const { return SKILL == K_BLINK || SKILL == K_CHAIN; }
    bool skillAirOk() const { return SKILL == K_BLINK || SKILL == K_WAVE || SKILL == K_CHAIN || SKILL == K_MINE; }
    bool invulSt(const Player& P) const {
        if (P.inv > 0) return true;
        switch (P.st) {
            case S_DOWN: case S_GETUP: case S_THROWN: case S_THROWING: case S_COUNTER: case S_BURST: case S_KO:
            case S_LOCKED: return true;
            case S_DASH: return P.f <= cf.dash_inv;
            case S_SUPER: return P.f <= cf.mv[M_XBLINK + (int)P.skill].s || P.sub == 3;
            case S_SKILL: return P.skill == K_BLINK && P.f <= cf.mv[M_BLINK].s;
            default: return false;
        }
    }

    // ---------------- 预测：把敌人从 6 步前推到现在 ----------------
    Game buildNow(const Obs& o) {
        Game g(info(), o);
        int steps = (int)cf.delay;
        if (steps > (int)o.t) steps = (int)o.t;
        g.t = o.t - steps;
        for (int s = 0; s < steps; ++s) {
            Action acts[MAXP];
            for (int j = 0; j < n; ++j) {
                if (isAlly(j)) continue;
                const Player& P = g.p[j];
                Action aa;
                if (P.st == S_IDLE) {
                    i64 mx = isign(P.vx);
                    if (mx) aa.mx = mx;
                } else if (P.st == S_GUARD) {
                    aa.act = A_GUARD;
                }
                acts[j] = aa;
            }
            g.step(acts);
        }
        for (int j = 0; j < n; ++j)
            if (isAlly(j)) g.p[j] = o.p[j];
        return g;
    }

    int chooseTarget(const Obs& o, const Game& now) {
        const Player& me = o.me();
        int best = -1; i64 bd = 0;
        for (int j = 0; j < n; ++j) {
            if (!isEnemy(j)) continue;
            const Player& E = now.p[j];
            if (E.st == S_KO || E.hp <= 0) continue;
            i64 d = iabs(E.x - me.x) + iabs(E.y - me.y);
            if (is_attack(E.st)) {
                int m = attack_move(E.st);
                if (E.f > cf.mv[m].s + cf.mv[m].a) d -= 300;
            }
            if (d < bd || best < 0) { best = j; bd = d; }
        }
        return best;
    }

    bool allyRisk(const Obs& o, int dir, i64 reach, i64 ylo, i64 yhi) {
        if (mode != 2) return false;
        const Player& me = o.me();
        for (int j = 0; j < n; ++j) {
            if (j == seat || !isAlly(j)) continue;
            const Player& A = o.p[j];
            if (A.st == S_KO || A.hp <= 0) continue;
            i64 ax0 = A.x - cf.half_w, ax1 = A.x + cf.half_w;
            i64 ay0 = A.y, ay1 = A.y + cf.body_h;
            i64 hx0 = dir > 0 ? me.x : me.x - reach;
            i64 hx1 = dir > 0 ? me.x + reach : me.x;
            if (ax1 >= hx0 && ax0 <= hx1 && ay1 >= me.y + ylo && ay0 <= me.y + yhi) return true;
        }
        return false;
    }

    // ---------------- 评估 ----------------
    i64 evalGame(const Game& g) {
        if (g.over) {
            if (mode == 2) {
                if (g.winner_team == tm[seat]) return 1000000;
                if (g.winner_team < 0) return 0;
                return -1000000;
            }
            if (g.winner == seat) return 1000000;
            if (g.winner < 0) return 0;
            return -1000000;
        }
        i64 s = 0;
        for (int j = 0; j < n; ++j) {
            i64 v = g.p[j].hp;
            if (!g.alive(j)) v -= 4000;
            if (tm[j] == tm[seat]) s += (mode == 1 && j == seat) ? v * 3 / 2 : v;
            else s -= v;
            i64 e = g.p[j].en / 40;
            if (tm[j] == tm[seat]) s += e; else s -= e;
        }
        int k = -1; i64 bd = 0;
        for (int j = 0; j < n; ++j) {
            if (tm[j] == tm[seat] || !g.alive(j)) continue;
            i64 d = iabs(g.p[j].x - g.p[seat].x) + iabs(g.p[j].y - g.p[seat].y);
            if (k < 0 || d < bd) { k = j; bd = d; }
        }
        if (k >= 0 && bd > 1500) s -= (bd - 1500) / 40;
        return s;
    }

    // ---------------- 推演里用的策略 ----------------
    Action polAct(const Player& S, const Player* V, int j, int md, int& hold, i64 t) {
        Action a;
        int tmv = tm[j];
        int k = -1; i64 bd = 0;
        for (int q = 0; q < n; ++q) {
            if (tm[q] == tmv) continue;
            const Player& Q = V[q];
            if (Q.st == S_KO || Q.hp <= 0) continue;
            i64 d = iabs(Q.x - S.x) + iabs(Q.y - S.y);
            if (k < 0 || d < bd) { k = q; bd = d; }
        }
        if (k < 0) return a;
        const Player& E = V[k];
        i64 dx = E.x - S.x, dy = E.y - S.y;
        i64 adx = iabs(dx), ady = iabs(dy);
        int dir = dx >= 0 ? 1 : -1;
        if (freeSt(S.st)) a.face = dir;
        if (is_attack(S.st)) {
            if (S.hit == 1) {
                if (S.st == S_L1 || S.st == S_L2) a.act = A_LIGHT;
                else if (S.st == S_AIRL) a.act = A_HEAVY;
            }
            return a;
        }
        if (!freeSt(S.st)) return a;
        bool gr = S.plat >= -1;
        if (hold > 0) { --hold; a.act = A_GUARD; return a; }
        bool inR = adx <= 1150 && ady < 600 && gr;
        u64 h = (u64)t * 2654435761u + (u64)j * 97u + (u64)(S.x + S.y) * 31u;
        int r = (int)((h >> 4) & 255);
        if (inR) {
            if (md == 0) a.act = A_LIGHT;
            else if (md == 1) {
                if (r < 145) a.act = A_LIGHT;
                else if (r < 225) { a.act = A_GUARD; hold = 5; }
                else a.act = A_THROW;
            } else {
                if (r < 110) { a.act = A_GUARD; hold = 6; }
                else if (r < 200) a.act = A_LIGHT;
                else a.act = A_THROW;
            }
        } else {
            if (adx > 1250) a.mx = dir;
            if (dy > 700 && gr && ady < 3200 && E.plat != -2) { a.my = 1; a.mx = dir; }
            else if (dy < -700 && S.plat >= 0) a.my = -1;
        }
        return a;
    }

    struct Roll {
        Game g;
        Player view[40][MAXP];
        int hold[MAXP];
    };

    i64 runRoll(const Game& start, Action first, int oppMode, int H) {
        Roll R;
        R.g = start;
        for (int j = 0; j < MAXP; ++j) R.hold[j] = 0;
        for (int j = 0; j < n; ++j) R.view[0][j] = R.g.p[j];
        int dl = (int)cf.delay;
        for (int s = 0; s < H; ++s) {
            if (R.g.over) break;
            Action acts[MAXP];
            for (int j = 0; j < n; ++j) {
                if (j == seat && s == 0) { acts[j] = first; continue; }
                int vi = s - dl; if (vi < 0) vi = 0;
                int md = (j == seat) ? 0 : oppMode;
                acts[j] = polAct(R.g.p[j], R.view[vi], j, md, R.hold[j], R.g.t);
            }
            R.g.step(acts);
            if (s + 1 < 40)
                for (int j = 0; j < n; ++j) R.view[s + 1][j] = R.g.p[j];
        }
        return evalGame(R.g);
    }

    // 附近有没有敌方气功波要打到我
    bool waveThreat(const Obs& o, const Player& me) {
        for (const Obj& b : o.objs) {
            if (b.kind != O_WAVE || isAlly((int)b.owner)) continue;
            i64 x = b.x + b.vx * cf.delay;
            i64 d = x - me.x;
            if (iabs(d) < 2600 && iabs(b.y - (me.y + 1000)) < 1300) {
                // 朝我飞来
                if ((d > 0) == (b.vx < 0)) return true;
            }
        }
        return false;
    }

    // ---------------- 决策 ----------------
    Action decideInner(const Obs& o) {
        Action a;
        const Player& me = o.me();
        if (me.st == S_KO) return a;
        if (o.t == 0) { a.say = "请多指教"; a.victory = "武林至尊，唯我独尊"; a.last_words = "山高水长，后会有期"; }

        if ((me.st == S_HIT || me.st == S_AIRHIT || me.st == S_PULLED) && !me.kd && me.en >= cf.en_bar && me.hp > 0) {
            bool want = (me.combo >= 3) || (me.st == S_PULLED && me.hp < 900) || (me.combo >= 2 && me.hp < 500);
            if (want) { a.act = A_BURST; return a; }
        }

        if (me.st == S_HIT || me.st == S_AIRHIT) hurtEnd = o.t + me.len - me.f + 1;
        if (is_attack(me.st)) {
            int m = attack_move(me.st);
            if (me.hit == 0 && me.f >= cf.mv[m].s + cf.mv[m].a + cf.mv[m].r - 1) lastWhiff = o.t;
            if (me.hit == 1 && !(mode == 2 && allyRisk(o, (int)me.face, 1300, 0, 2200))) {
                if (me.st == S_L1 || me.st == S_L2) {
                    bool air = me.plat == -2;
                    if (me.en >= 3 * cf.en_bar && (!air || superAirOk())) { a.act = A_SUPER; a.say = "接我一招！"; }
                    else a.act = A_LIGHT;
                    return a;
                }
                if (me.st == S_AIRL) { a.act = A_HEAVY; return a; }
            }
            return a;
        }

        Game now = buildNow(o);
        int k = chooseTarget(o, now);
        if (k < 0) return a;
        const Player& E = now.p[k];
        i64 dx = E.x - me.x, dy = E.y - me.y;
        i64 adx = iabs(dx), ady = iabs(dy);
        int dir = dx >= 0 ? 1 : -1;

        if (!freeSt(me.st)) return a;
        if (E.hp <= 160 && E.hp > 0) a.say = "倒下吧！";
        bool gr = me.plat >= -1;
        if (o.t <= hurtEnd + 2 && gr) { a.face = dir; a.act = A_GUARD; return a; }

        // 敌方瞬身大招：按无敌帧躲
        if (E.st == S_SUPER && E.skill == K_BLINK) {
            i64 sf = cf.mv[M_XBLINK].s;
            if (E.f >= sf - 2 && E.f <= sf && me.dcd == 0 && gr) { a.face = dir; a.act = A_DASH; a.mx = -dir; return a; }
        }

        // 气功波来了：挡
        if (gr && waveThreat(o, me)) { a.face = dir; a.act = A_GUARD; return a; }

        // 敌方无敌：别打，准备起身压
        if (invulSt(E)) {
            a.face = dir;
            if (E.st == S_GETUP) {
                i64 left = E.len - E.f + 1;
                if (left <= 5 && left >= 3 && adx < 1250 && ady < 500 && gr && !allyRisk(o, dir, 1250, 300, 1700)) {
                    a.act = A_LIGHT; return a;
                }
            }
            if (adx > 900 && gr) a.mx = dir;
            return a;
        }

        // 对空：敌人空中、正在下落、且在挑飞判定内 → 挑飞
        if (gr && E.plat == -2 && E.y > me.y + 600 && E.vy <= 100 && E.y + 7 * E.vy - 840 > 700 && adx < 1050 &&
            !allyRisk(o, dir, 1300, 0, 3200)) {
            a.face = dir; a.my = 1; a.act = A_HEAVY; return a;
        }

        // 敌人慢招起手：防
        {
            bool slow = false;
            if (E.st == S_HEAVY || E.st == S_UPPER) slow = E.f <= cf.mv[attack_move(E.st)].s;
            if (E.st == S_SKILL && E.skill == K_RUSH && E.f <= cf.mv[M_RUSH].s) slow = true;
            if (E.st == S_SKILL && E.skill == K_WAVE && E.f <= cf.mv[M_WAVE].s) slow = false;
            if (slow && adx < 2200 && ady < 700 && gr) { a.face = dir; a.act = A_GUARD; return a; }
        }

        // ---- 远距离：走位 ----
        if (adx > 2000 || ady > 900) {
            a.face = dir;
            if (me.en >= cf.en_bar && me.scd == 0 && gr) {
                if (SKILL == K_CHAIN && adx >= 1500 && adx <= 4600 && ady < 400 && E.plat >= -1 && E.st != S_DASH &&
                    !allyRisk(o, dir, 5000, -600, 1800)) { a.act = A_SKILL; return a; }
                if (SKILL == K_WAVE && adx >= 3000 && adx <= 9000 && ady < 500 && !allyRisk(o, dir, 9000, 0, 1500)) { a.act = A_SKILL; return a; }
                if (SKILL == K_RUSH && adx >= 2500 && adx <= 6500 && ady < 500 && !allyRisk(o, dir, 7000, 300, 1700)) { a.act = A_SKILL; return a; }
                if (SKILL == K_BLINK && adx >= 4000 && adx <= 7000 && ady < 700) { a.act = A_SKILL; return a; }
            }
            if (E.y > me.y + 700 && E.plat != -2) {
                if (me.plat >= -1) { a.my = 1; a.mx = dir; return a; }
                if (me.jumps == 0 && me.jt >= cf.jump2_gap) { a.my = 1; a.mx = dir; return a; }
            }
            if (E.y < me.y - 700) {
                if (me.plat >= 0) { a.my = -1; return a; }
            }
            if (adx > 2600 && me.dcd == 0 && gr) { a.act = A_DASH; a.mx = dir; return a; }
            a.mx = dir;
            return a;
        }

        // ---- 近距离：候选 + 推演 ----
        Action cands[20];
        int nc = 0;
        auto add = [&](i64 mx, i64 my, i64 act) {
            if (nc >= 20) return;
            Action c; c.mx = mx; c.my = my; c.act = act; c.face = dir;
            cands[nc++] = c;
        };
        bool enemyGuard = E.st == S_GUARD;
        if (gr) {
            if (!allyRisk(o, dir, 1250, 300, 1700)) add(0, 0, A_LIGHT);
            if (enemyGuard && adx <= 1050) add(0, 0, A_THROW);
            if (!allyRisk(o, dir, 1300, 300, 1800)) add(0, 0, A_HEAVY);
            add(0, 0, A_THROW);
            add(0, 0, A_GUARD);
            if (me.dcd == 0) { add(-dir, 0, A_DASH); add(dir, 0, A_DASH); }
            add(-dir, 0, A_NONE);
            add(dir, 0, A_NONE);
        } else {
            add(dir, 0, A_LIGHT);
            add(dir, 0, A_HEAVY);
            add(dir, -1, A_HEAVY);
            add(-dir, 0, A_NONE);
            add(dir, 0, A_NONE);
        }
        if (me.en >= cf.en_bar && me.scd == 0 && (gr || skillAirOk()) && !allyRisk(o, dir, 9000, -600, 2200))
            add(0, 0, A_SKILL);
        if (me.en >= 3 * cf.en_bar && (gr || superAirOk()) && !allyRisk(o, dir, 1600, 0, 2200)) add(0, 0, A_SUPER);

        i64 bestScore = 0; int bestI = -1;
        int H = 48;
        for (int i = 0; i < nc; ++i) {
            i64 sc = 0;
            sc += runRoll(now, cands[i], 0, H);
            sc += runRoll(now, cands[i], 1, H);
            sc -= i * 4;
            if (bestI < 0 || sc > bestScore) { bestScore = sc; bestI = i; }
        }
        if (bestI >= 0) a = cands[bestI];
        return a;
    }
    Action decide(const Obs& o) {
    Action a = decideInner(o);
    if (mode == 2) {
        int k = o.nearest();
        if (k >= 0) a.msg = Message{1, 0, k};
    }
    return a;
    }
};

FIGHT_MAIN(Bot)
