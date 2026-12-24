// 武林大会 · 格斗对决选手程序
// 核心：延迟补偿 + 前向推演（用裁判同一份引擎 Game::step）选动作。
#include "fight.hpp"
#include <chrono>
#include <vector>
using namespace fight;

struct Bot {
    static const int SKILL = K_CHAIN;

    int N = 2, SEAT = 0, BOSS = -1, MODE = 0;
    int TEAM[MAXP];
    i64 MAXHP[MAXP], INITHP[MAXP], W = 0;
    std::chrono::steady_clock::time_point T0;
    int budget_ms = 6;

    void init(const GameInfo& gi) {
        N = gi.n; SEAT = gi.me(); BOSS = gi.boss(); MODE = gi.cf.mode;
        W = gi.M().w;
        for (int i = 0; i < N; ++i) { TEAM[i] = gi.team_of(i); MAXHP[i] = gi.max_hp(i); INITHP[i] = gi.initial_hp(i); }
        budget_ms = N <= 2 ? 7 : (N <= 4 ? 6 : 5);
    }
    bool mate(int i, int j) const { return TEAM[i] == TEAM[j]; }
    bool timeup(int ms) const {
        return std::chrono::duration_cast<std::chrono::milliseconds>(
                   std::chrono::steady_clock::now() - T0).count() >= ms;
    }

    // ---------- 敌人当前位置 / 状态的估计：把 6 步前的样子往前推 ----------
    void predict(Player& e, const Config& cf, i64 d) const {
        if (e.len > 0) {
            i64 f2 = e.f + d;
            if (f2 > e.len) {
                // 状态已结束：多半回到自由；空中攻击打完落到地上
                if (e.plat == -2 && e.st >= S_AIRL && e.st <= S_SLAM) { e.st = S_IDLE; e.y = imax(0, e.y); }
                else if (e.plat == -2) { e.st = S_IDLE; }
                else e.st = S_IDLE;
                e.f = 1; e.len = 0; e.hit = 0; e.sub = 0; e.combo = 0;
            } else e.f = f2;
        }
        if (e.plat == -2) {
            i64 y = e.y, vy = e.vy, x = e.x;
            for (i64 s = 0; s < d; ++s) {
                vy -= cf.grav; if (vy < -cf.fall_max) vy = -cf.fall_max;
                y += vy; x += e.vx;
                if (y <= 0) { y = 0; vy = 0; }
            }
            e.y = y; e.x = x; e.vy = vy;
        } else {
            e.x += e.vx * d;
        }
        e.x = iclamp(e.x, cf.half_w, W - cf.half_w);
    }

    // 对方现在能不能出新招 / 是不是在无敌
    bool vuln(const Player& p) const {
        switch (p.st) {
            case S_IDLE: case S_GUARD: case S_DOWN: case S_GETUP: case S_KO: return false;
            case S_DASH: return p.f > 4;
            default: return true;
        }
    }

    // ---------- 通用策略（推演里的敌人 / 我自己的后续动作）----------
    Action pol(const Game& g, const Player* view, int j, int model, i64 t) const {
        Action a;
        const Player& e = g.p[j];
        if (!g.alive(j)) return a;
        const Config& cf = g.cf;
        int tg = -1; i64 bd = 0;
        for (int q = 0; q < g.n; ++q) {
            if (q == j || !g.alive(q) || mate(q, j)) continue;
            i64 d = iabs(g.p[q].x - e.x) + iabs(g.p[q].y - e.y);
            if (tg < 0 || d < bd) { tg = q; bd = d; }
        }
        if (tg < 0) return a;
        const Player& T = view ? view[tg] : g.p[tg];
        a.face = (T.x >= e.x) ? 1 : -1;
        const i64 dx = iabs(T.x - e.x), dy = T.y - e.y;
        const bool gr = e.plat >= -1;

        if (is_attack(e.st) && e.hit == 1 && g.can_cancel(e)) {
            if (e.en >= 3 * cf.en_bar && (gr || g.skill_air_ok((int)e.skill, true))) { a.act = A_SUPER; return a; }
            if (e.st == S_L1 || e.st == S_L2) { a.act = A_LIGHT; return a; }
            if (e.st == S_AIRL) { a.act = A_HEAVY; return a; }
            return a;
        }
        if ((e.st == S_HIT || e.st == S_AIRHIT || e.st == S_PULLED) && e.en >= cf.en_bar && e.combo >= 1 && !e.kd && model != 0) {
            a.act = A_BURST; return a;
        }
        if (!can_act(e)) return a;

        if (model == 0) {  // 压迫型
            if (gr && dx <= 1250 && iabs(dy) <= 500) {
                if (T.st == S_GUARD || T.st == S_GSTUN) { a.act = A_THROW; return a; }
                a.act = A_LIGHT; return a;
            }
            if (gr && e.en >= cf.en_bar && e.scd == 0 && dx > 1500 && dx <= 9000 && iabs(dy) <= 300 &&
                (int)e.skill == K_CHAIN) { a.act = A_SKILL; return a; }
            if (dx > 850) a.mx = a.face;
            if (dy > 1600 && gr) a.my = 1;
            else if (dy < -1600 && e.plat >= 0) a.my = -1;
            return a;
        }
        if (model == 1) {  // 稳健 / 抓破绽
            bool v = vuln(T);
            if (gr && v && dx <= 1300 && iabs(dy) <= 500) { a.act = A_LIGHT; return a; }
            if (gr && dx <= 950 && iabs(dy) <= 300 && (T.st == S_GUARD || T.st == S_GSTUN)) { a.act = A_THROW; return a; }
            if (dx > 1150) { a.mx = a.face; if (dy > 1600 && gr) a.my = 1; else if (dy < -1600 && e.plat >= 0) a.my = -1; return a; }
            if (gr) { a.act = A_GUARD; return a; }
            return a;
        }
        // model 2：龟缩 + 反击
        {
            bool v = vuln(T);
            if (gr && v && dx <= 1250 && iabs(dy) <= 500) { a.act = A_LIGHT; return a; }
            if (gr && dx <= 900 && (T.st == S_GUARD || T.st == S_GSTUN)) { a.act = A_THROW; return a; }
            if (gr) { a.act = A_GUARD; return a; }
            if (dx > 600) a.mx = a.face;
            return a;
        }
    }

    i64 score(const Game& g) const {
        i64 sc = 0;
        for (int j = 0; j < N; ++j) {
            i64 lost = INITHP[j] - g.p[j].hp;
            if (lost < 0) lost = 0;
            if (mate(SEAT, j)) sc -= lost * 5;
            else sc += lost * 3;
        }
        for (int j = 0; j < N; ++j) {
            bool dead = (g.p[j].st == S_KO || g.p[j].hp <= 0);
            if (dead) { if (mate(SEAT, j)) sc -= 30000; else sc += 9000; }
        }
        const Player& me = g.p[SEAT];
        if (me.st == S_KO || me.hp <= 0) sc -= 40000;
        sc += me.en / 8;

        // 贴墙不好
        i64 lo = g.wall_lo() + 900, hi = g.wall_hi() - 900;
        if (me.x < lo) sc -= (lo - me.x) / 30;
        if (me.x > hi) sc -= (me.x - hi) / 30;
        return sc;
    }

    // 一次推演：按时间衰减加权累计伤害差，早期后果权重更高
    i64 simulate(const Game& base, const Action& first, int model, int K) const {
        Game g = base;
        Player ring[8][MAXP];
        for (int s = 0; s < 8; ++s)
            for (int j = 0; j < N; ++j) ring[s][j] = g.p[j];
        Action acts[MAXP];
        i64 prev[MAXP];
        bool deadk[MAXP];
        for (int j = 0; j < N; ++j) { prev[j] = g.p[j].hp; deadk[j] = false; }
        i64 tot = 0;
        for (int s = 0; s < K; ++s) {
            for (int j = 0; j < N; ++j) acts[j] = Action();
            for (int j = 0; j < N; ++j) {
                if (j == SEAT) acts[j] = (s == 0) ? first : pol(g, ring[(s - 6) & 7], j, 1, s);
                else acts[j] = pol(g, (s >= 6 ? ring[(s - 6) & 7] : (const Player*)nullptr), j, model, s);
            }
            g.step(acts);
            for (int j = 0; j < N; ++j) ring[s & 7][j] = g.p[j];
            const i64 w = s < 8 ? 4 : (s < 18 ? 2 : 1);
            for (int j = 0; j < N; ++j) {
                i64 d = prev[j] - g.p[j].hp;
                if (d > 0) tot += (mate(SEAT, j) ? -5 : 3) * d * w / 2;
                prev[j] = g.p[j].hp;
                bool dead = (g.p[j].st == S_KO || g.p[j].hp <= 0);
                if (dead && !deadk[j]) { deadk[j] = true; tot += mate(SEAT, j) ? -40000 : 9000; }
            }
            if (g.over) break;
        }
        const Player& me = g.p[SEAT];
        if (me.st == S_KO || me.hp <= 0) tot -= 40000;
        tot += me.en / 8;
        i64 lo = g.wall_lo() + 900, hi = g.wall_hi() - 900;
        if (me.x < lo) tot -= (lo - me.x) / 30;
        if (me.x > hi) tot -= (me.x - hi) / 30;
        return tot;
    }

    void addcand(std::vector<Action>& v, Action a) { v.push_back(a); }

    Action decide(const Obs& o) {
        T0 = std::chrono::steady_clock::now();
        Action out;
        const Config& cf = info().cf;
        const Player& me = o.me();
        if (me.st == S_KO || me.hp <= 0) return out;
        const int k = o.nearest();
        if (k < 0) return out;

        Game base(info(), o);
        for (int j = 0; j < N; ++j)
            if (!o.ally(j)) predict(base.p[j], cf, cf.delay);

        int dir = base.p[k].x >= me.x ? 1 : -1;

        // ---- 连段确认
        if (is_attack(me.st) && base.can_cancel(me)) {
            out.face = dir;
            if (me.hit == 1) {
                if (me.en >= 3 * cf.en_bar && (me.plat >= -1 || base.skill_air_ok((int)me.skill, true))) {
                    out.act = A_SUPER; out.say = "龙吟九天"; return out;
                }
                if (me.st == S_L1 || me.st == S_L2) { out.act = A_LIGHT; return out; }
                if (me.st == S_AIRL) { out.act = A_HEAVY; return out; }
                return out;
            }
            if (me.hit == 2) {
                if (me.scd == 0 && me.en >= cf.en_bar && me.plat >= -1) { out.act = A_SKILL; return out; }
                return out;
            }
        }
        if (me.st == S_HIT || me.st == S_AIRHIT) {
            if (me.combo >= 2 && me.en >= cf.en_bar && !me.kd && me.hp > 0) out.act = A_BURST;
            return out;
        }
        if (!can_act(me)) return out;

        // ---- 候选动作
        std::vector<Action> v;
        v.reserve(20);
        {
            Action a; a.face = dir;
            addcand(v, a); a.act = A_GUARD; addcand(v, a);
            a = Action(); a.face = dir; a.act = A_LIGHT; addcand(v, a);
            a = Action(); a.face = dir; a.act = A_HEAVY; addcand(v, a);
            a = Action(); a.face = dir; a.my = 1; a.act = A_HEAVY; addcand(v, a);
            a = Action(); a.face = dir; a.act = A_THROW; addcand(v, a);
            a = Action(); a.face = dir; a.act = A_DASH; a.mx = dir; addcand(v, a);
            a = Action(); a.face = dir; a.mx = dir; addcand(v, a);
            a = Action(); a.face = dir; a.mx = -dir; addcand(v, a);
            a = Action(); a.face = dir; a.my = 1; a.mx = dir; addcand(v, a);
            a = Action(); a.face = dir; a.act = A_DASH; a.mx = -dir; addcand(v, a);
            a = Action(); a.face = dir; a.my = 1; a.mx = -dir; addcand(v, a);
            if (me.plat >= 0) { a = Action(); a.face = dir; a.my = -1; addcand(v, a); }
            if (me.en >= cf.en_bar && me.scd == 0 && (me.plat >= -1 || base.skill_air_ok((int)me.skill, false))) {
                a = Action(); a.face = dir; a.act = A_SKILL; addcand(v, a);
            }
            if (me.en >= 3 * cf.en_bar && (me.plat >= -1 || base.skill_air_ok((int)me.skill, true))) {
                a = Action(); a.face = dir; a.act = A_SUPER; addcand(v, a);
            }
            if (me.plat == -2) {
                a = Action(); a.face = dir; a.act = A_LIGHT; addcand(v, a);
                a = Action(); a.face = dir; a.act = A_HEAVY; addcand(v, a);
                a = Action(); a.face = dir; a.my = -1; a.act = A_HEAVY; addcand(v, a);
                a = Action(); a.face = dir; a.mx = dir; addcand(v, a);
            }
        }

        int K = N <= 2 ? 21 : (N <= 4 ? 22 : 18);
        int models[4] = {0, 2, 1, 3};
        int nm = N <= 2 ? 2 : (N <= 4 ? 2 : 2);

        i64 best = 0; int bi = -1;
        bool any = false;
        for (size_t ci = 0; ci < v.size(); ++ci) {
            i64 tot = 0;
            for (int mi = 0; mi < nm; ++mi) tot += simulate(base, v[ci], models[mi], K);
            if (!any || tot > best) { best = tot; bi = (int)ci; any = true; }
            if (timeup(budget_ms) && ci + 1 < v.size()) break;
        }
        if (bi < 0) bi = 0;
        out = v[bi];
        out.face = dir;
        if (o.t == 0) {
            out.victory = "武林之巅，不过如此";
            out.last_words = "技不如人，甘拜下风";
            out.say = "请多指教";
        }
        if (out.act == A_SKILL) out.say = "锁链·缚";
        if (out.act == A_SUPER) out.say = "龙吟九天";
        return out;
    }
};

FIGHT_MAIN(Bot)
