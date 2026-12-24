// player.cpp —— 延迟信念粒子滤波 + 引擎滚动推演的格斗 AI
#include "fight.hpp"
#include <ctime>
#include <algorithm>
#include <cmath>
#include <cstring>
using namespace fight;

static inline void clone_into(Game& dst, const Game& src) {
    dst.t = src.t;
    dst.n = src.n;
    dst.over = src.over;
    dst.winner_team = src.winner_team;
    dst.winner = src.winner;
    dst.reason = src.reason;
    dst.no = src.no;
    std::memcpy(dst.p, src.p, sizeof(Player) * MAXP);
    std::memcpy(dst.o, src.o, sizeof(Obj) * MAXOBJ);
    std::memcpy(dst.lasthit, src.lasthit, sizeof(src.lasthit));
    std::memcpy(dst.dead_t, src.dead_t, sizeof(src.dead_t));
    std::memcpy(dst.killer, src.killer, sizeof(src.killer));
}

static inline bool on_ground(const Player& P) { return P.plat >= -1; }
static inline bool air_skill_ok(int sk) { return sk != K_COUNTER && sk != K_RUSH; }

struct Cand {
    int s_mx, s_my, s_act, d;
    int mx, my, act, L;
};

struct Bot {
    long dbg_c_act=0, dbg_ci_end=0, dbg_np=0, dbg_steps=0, dbg_can=0, dbg_el_us=0;
    int chosen_skill = K_BLINK;
    Config cf;
    int my_seat = 0, n = 2, my_team = 0;
    Game proto;
    Game g0_buf;
    Game beam_a[24], beam_b[24];
    Game cand_buf[280];
    Game part_buf[16];
    Game sim_buf[16];
    Game* curp[24];
    Game* nexp[24];
    double cur_pen[24], next_pen[24];

    Player self_h[64];
    Player ally_h[MAXP][64];
    bool obs_hv[64] = {};
    Action self_a[64];
    Obj ally_o[64][MAXOBJ];
    int ally_no[64] = {};

    Player rb[8][MAXP];
    Action en_cur[MAXP];
    int en_hold[MAXP];
    Action acts[MAXP];

    Cand cands[96];
    int cands_n = 0;

    int choose_skill(const GameInfo& gi) {
        if (gi.cf.mode == 2) {
            if (gi.boss() == gi.me()) return K_BLINK;
            return K_CHAIN;
        }
        return chosen_skill;
    }

    void init(const GameInfo& gi) {
        cf = gi.cf;
        my_seat = gi.seat;
        n = gi.n;
        my_team = gi.team_of(my_seat);
        chosen_skill = gi.skill[my_seat];
        proto = Game(gi.cf, gi.map, gi.skill, 0, false);
        proto.keep_hist = false;
        proto.record = false;
        proto.hist.clear();
        proto.events.clear();
        g0_buf = proto;
        for (int i = 0; i < 24; ++i) {
            beam_a[i] = proto; beam_b[i] = proto;
            curp[i] = &beam_a[i]; nexp[i] = &beam_b[i];
        }
        for (int i = 0; i < 280; ++i) cand_buf[i] = proto;
        for (int i = 0; i < 16; ++i) { part_buf[i] = proto; sim_buf[i] = proto; }
        for (int i = 0; i < 64; ++i) { obs_hv[i] = false; self_a[i] = Action(); ally_no[i] = 0; }
        for (int i = 0; i < MAXP; ++i) { en_cur[i] = Action(); en_hold[i] = 0; }
    }

    static unsigned h32(unsigned x) {
        x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
        return x;
    }

    static bool can_canc(const Game& g, const Player& P) {
        const int m = attack_move(P.st);
        return m >= 0 && P.hit != 0 && P.f > g.mv(m).s;
    }

    bool throw_ok(const Player& Q) const {
        if (Q.tprot != 0 || !on_ground(Q)) return false;
        switch (Q.st) {
            case S_IDLE: case S_GUARD: case S_LAND: case S_BREAK: case S_DASH: case S_JUMPSQ: return true;
            default: return (Q.skill == K_COUNTER && Q.st == S_SKILL);
        }
    }

    // style 为固定性格（整个推演保持不变），不随帧随机跳变，保证推演轨迹平滑可比
    Action policy(const Game& g, int i, const Player* view, int style, bool is_enemy_model = false) const {
        const Player& P = g.p[i];
        Action a;
        if (P.st == S_KO || P.hp <= 0) return a;

        if ((P.st == S_HIT || P.st == S_AIRHIT || P.st == S_PULLED) && !P.kd && P.en >= cf.en_bar && P.combo >= 1) {
            if (P.combo >= 3 || (P.combo >= 2 && P.hp < 260) || (P.st == S_PULLED && P.en >= 2 * cf.en_bar && is_enemy_model)) {
                a.act = A_BURST; return a;
            }
        }

        const bool gr = on_ground(P);
        if (can_canc(g, P)) {
            if (P.hit == 1) {
                if (P.st == S_L1) { a.act = A_LIGHT; return a; }
                if (P.st == S_L2) {
                    if (P.en >= 3 * cf.en_bar && P.skill != K_MINE && style != 2) { a.act = A_SUPER; return a; }
                    a.act = A_LIGHT; return a;
                }
                if (P.st == S_AIRL) { a.act = A_HEAVY; a.my = 0; return a; }
                if (P.st == S_UPPER) {
                    if (P.f > cf.mv[M_UPPER].s + cf.mv[M_UPPER].a) a.my = 1;
                    return a;
                }
                return a;
            } else {
                // 被防住：普通攻击后收招（is_enemy_model 的激进性格继续压 L2）
                if (is_enemy_model && style == 1 && P.st == S_L1) a.act = A_LIGHT;
                return a;
            }
        }
        if (!can_act(P)) return a;

        int te = -1;
        i64 bestd = 0;
        for (int j = 0; j < n; ++j) {
            if (j == i || !g.alive(j)) continue;
            if (team(cf, i) == team(cf, j)) continue;
            i64 d = iabs(view[j].x - P.x) + iabs(view[j].y - P.y);
            if (te < 0 || d < bestd) { te = j; bestd = d; }
        }
        if (te < 0) return a;
        const Player& Qv = view[te];
        i64 dx = Qv.x - P.x, adx = iabs(dx);
        i64 dy = Qv.y - P.y, ady = iabs(dy);
        i64 dir = dx >= 0 ? 1 : -1;
        a.face = dir;

        // 防飞行道具（地面）
        if (gr) {
            for (int k = 0; k < g.no; ++k) {
                const Obj& w = g.o[k];
                if (w.kind != O_WAVE) continue;
                if (team(cf, (int)w.owner) == team(cf, i)) continue;
                if ((P.x - w.x) * w.vx <= 0) continue;
                i64 dist = iabs(w.x - P.x);
                if (dist > 450 && dist < 2200 && w.y + 300 >= P.y && w.y - 300 <= P.y + 1800) {
                    if (P.skill == K_COUNTER && P.scd == 0 && P.en >= cf.en_bar && dist > 1000 && style == 2) {
                        a.act = A_SKILL; a.face = w.vx > 0 ? -1 : 1; return a;
                    }
                    a.act = A_GUARD; a.face = w.vx > 0 ? -1 : 1; return a;
                }
            }
        }

        // 大招威胁规避（模拟双方都能看到当前真实位置的即时危险，提前跳/冲）
        for (int j = 0; j < n; ++j) {
            if (j == i || !g.alive(j) || team(cf, j) == team(cf, i)) continue;
            const Player& Q = is_enemy_model ? view[j] : g.p[j];
            if (Q.st == S_SUPER && Q.f <= cf.mv[M_XBLINK + Q.skill].s) {
                if (Q.skill == K_WAVE) {
                    i64 rel = (P.x - Q.x) * Q.face;
                    if (rel > -100 && adx < 14000 && P.y < Q.y + 1700 && P.y > Q.y - 1600 && gr) {
                        a.act = A_NONE; a.my = 1; a.mx = 0; return a;
                    }
                }
            }
        }

        if (gr) {
            // 近战区间
            if (adx <= 1250 && dy > -1100 && dy < 1500) {
                if (g.invul(Qv)) {
                    // 对方倒地/起身无敌：不挥空，调整身位或原地防起身上前
                    if (Qv.st == S_DOWN || Qv.st == S_GETUP) {
                        if (adx > 1050) { a.mx = dir; a.act = A_NONE; return a; }
                        a.act = A_GUARD; a.mx = 0; return a;
                    }
                    a.mx = dir; a.act = A_NONE; return a;
                }
                bool q_counter = (Qv.st == S_SKILL || Qv.st == S_SUPER) && Qv.skill == K_COUNTER;
                if (q_counter && Qv.f <= 32) {
                    if (adx <= 1050 && ady <= 250 && throw_ok(Qv)) { a.act = A_THROW; a.mx = dir; return a; }
                    a.mx = -dir; a.act = A_NONE; return a;
                }
                if (Qv.st == S_GUARD && adx <= 1050 && ady <= 250 && Qv.tprot == 0) {
                    if (style == 0 || style == 1) { a.act = A_THROW; a.mx = dir; return a; }
                }
                // 对空挑飞
                if (Qv.plat == -2 && dy > 350 && dy < 2600 && adx < 1050) {
                    a.act = A_HEAVY; a.my = 1; return a;
                }
                // 敌方正在出重招且我们防守性格：防
                if (style == 2 && is_attack(Qv.st) && Qv.f <= cf.mv[attack_move(Qv.st)].s + cf.mv[attack_move(Qv.st)].a && adx < 1100) {
                    a.act = A_GUARD; return a;
                }
                if (is_enemy_model && style == 1 && P.en >= 3 * cf.en_bar && P.skill != K_COUNTER) {
                    a.act = A_SUPER; return a;
                }
                if (P.skill == K_COUNTER && is_enemy_model && P.scd == 0 && P.en >= cf.en_bar && is_attack(Qv.st)) {
                    a.act = A_SKILL; return a;
                }
                a.act = A_LIGHT; a.mx = 0; return a;
            }

            // 中远程技能（受 scd 自然限频，不乱放瞬身耗蓝）
            if (P.en >= cf.en_bar && P.scd == 0 && ady < 1200 && (is_enemy_model || P.en < 2600)) {
                if (P.skill == K_WAVE && adx > 3600 && adx < 13000 && ady < 600 && (style == 3 || adx > 7000)) { a.act = A_SKILL; return a; }
                if (P.skill == K_CHAIN && adx > 2400 && adx < 8800 && dy > -1100 && dy < 1500 && (is_enemy_model || style != 2)) { a.act = A_SKILL; return a; }
                if (P.skill == K_RUSH && adx > 3000 && adx < 6000 && ady < 900 && (is_enemy_model || (style == 1 || style == 3))) { a.act = A_SKILL; return a; }
            }
            if (is_enemy_model && P.en >= 3 * cf.en_bar) {
                if (P.skill == K_WAVE && ady < 700 && adx > 2800 && (style == 3)) { a.act = A_SUPER; return a; }
                if (P.skill == K_BLINK && style == 1 && adx < 6800) { a.act = A_SUPER; return a; }
                if (P.skill == K_CHAIN && style == 3 && adx < 12000 && dy < 1700 && dy > -1300) { a.act = A_SUPER; return a; }
                if (P.skill == K_RUSH && style == 1 && adx < 10000 && ady < 1100) { a.act = A_SUPER; return a; }
            }

            // 平台高度差
            if (dy > 1300) {
                if (P.skill == K_BLINK && P.en >= cf.en_bar && P.scd == 0 && adx + ady < 6800 && (style == 3 || ady > 4500)) { a.act = A_SKILL; return a; }
                a.my = 1; a.mx = dir; a.act = A_NONE; return a;
            }
            if (dy < -1300) {
                if (P.plat >= 0) { a.my = -1; a.act = A_NONE; return a; }
                a.mx = dir; a.act = A_NONE; return a;
            }
            // 同层接近
            if (adx > 1100) {
                if (P.dcd == 0 && adx > 2400 && adx < 4800 && style == 1) { a.act = A_DASH; a.mx = dir; return a; }
                a.mx = dir; a.act = A_NONE; return a;
            }
            a.mx = dir; a.act = A_NONE; return a;
        } else {
            // 空中
            if (dy > 1100 && !P.jumps && P.jt >= cf.jump2_gap) { a.my = 1; a.mx = dir; a.act = A_NONE; return a; }
            if (adx < 1050 && dy > -700 && dy < 1300 && !g.invul(Qv)) { a.act = A_LIGHT; return a; }
            if (adx < 800 && dy < -900 && P.vy <= 0) { a.act = A_HEAVY; a.my = -1; return a; }
            if (P.skill == K_BLINK && P.en >= cf.en_bar && P.scd == 0 && adx + ady < 6800 && adx + ady > 1500 && dy > 1200) {
                a.act = A_SKILL; return a;
            }
            a.mx = (adx < 380) ? 0 : dir; a.act = A_NONE; return a;
        }
    }

    Action infer_ally_action(const Player& prev, const Player& nxt) const {
        Action a;
        if (prev.st == S_KO || prev.hp <= 0) return a;
        if (nxt.st == S_BURST) { a.act = A_BURST; return a; }
        if (nxt.st == S_JUMPSQ) { a.my = 1; a.mx = nxt.aux; a.face = nxt.face != prev.face ? nxt.face : 0; return a; }
        if (prev.plat >= 0 && nxt.plat == -2 && nxt.y < prev.y && nxt.st == prev.st) { a.my = -1; return a; }
        if (prev.st != nxt.st) {
            switch (nxt.st) {
                case S_L1: case S_AIRL: case S_L2: case S_L3: a.act = A_LIGHT; break;
                case S_UPPER: a.act = A_HEAVY; a.my = 1; break;
                case S_SLAM: a.act = A_HEAVY; a.my = -1; break;
                case S_HEAVY: case S_AIRH: a.act = A_HEAVY; break;
                case S_THROW: a.act = A_THROW; a.mx = nxt.aux; break;
                case S_DASH: a.act = A_DASH; a.mx = nxt.aux; break;
                case S_SKILL: a.act = A_SKILL; break;
                case S_SUPER: a.act = A_SUPER; break;
                case S_GUARD: a.act = A_GUARD; break;
                default: break;
            }
        } else if (nxt.st == S_IDLE) {
            a.mx = (int)nxt.aux;
        } else if (nxt.st == S_GUARD) {
            a.act = A_GUARD;
        }
        a.face = nxt.face != prev.face ? nxt.face : 0;
        return a;
    }

    double mismatch_cost(const Game& g, const Obs& o) const {
        const int s = (int)g.t;
        if (s <= 0 || s >= 1800) return 0;
        const int idx = s & 63;
        double pen = 0.0;
        if (obs_hv[idx]) {
            const Player& a = g.p[my_seat];
            const Player& b = self_h[idx];
            pen += iabs(a.hp - b.hp) * 1.5;
            if (a.st != b.st) {
                auto ishurt = [](int st) {
                    return hurt_state(st) || st == S_DOWN || st == S_GSTUN || st == S_BREAK || st == S_THROWN || st == S_LOCKED || st == S_PULLED;
                };
                pen += (ishurt(a.st) != ishurt(b.st)) ? 240.0 : 70.0;
            }
            pen += iabs(a.x - b.x) * 0.06 + iabs(a.y - b.y) * 0.06;
            pen += iabs(a.en - b.en) * 0.15;
            pen += iabs(a.gd - b.gd) * 0.03;

            for (int j = 0; j < n; ++j) {
                if (j == my_seat || !o.ally(j)) continue;
                const Player& aj = g.p[j];
                const Player& bj = ally_h[j][idx];
                if (aj.st == S_KO || bj.st == S_KO) continue;
                pen += iabs(aj.hp - bj.hp) * 1.2;
                if (aj.st != bj.st) pen += 50.0;
                pen += (iabs(aj.x - bj.x) + iabs(aj.y - bj.y)) * 0.04;
            }
            // 己方飞行物一致性
            int bad = 0;
            for (int u = 0; u < ally_no[idx]; ++u) {
                const Obj& so = ally_o[idx][u];
                bool found = false;
                for (int v = 0; v < g.no; ++v) {
                    const Obj& go = g.o[v];
                    if (go.owner == so.owner && go.kind == so.kind && iabs(go.x - so.x) < 900) { found = true; break; }
                }
                if (!found) bad++;
            }
            pen += imin(bad, 3) * 50.0;
        }
        return pen;
    }

    void prior_actions(const Game& g, int e, Action* out, int& cnt) const {
        const Player& P = g.p[e];
        cnt = 0;
        out[cnt++] = Action();
        if (P.st == S_KO || P.hp <= 0) return;
        if (can_canc(g, P)) {
            if (P.hit == 1) {
                if (P.st == S_L1 || P.st == S_L2) out[cnt++].act = A_LIGHT;
                if (P.st == S_AIRL) out[cnt++].act = A_HEAVY;
                if (P.en >= 3 * cf.en_bar) out[cnt++].act = A_SUPER;
            } else {
                if (P.st == S_L1) out[cnt++].act = A_LIGHT;
            }
            if (P.en >= cf.en_bar) out[cnt++].act = A_SKILL;
            return;
        }
        if ((P.st == S_HIT || P.st == S_AIRHIT || P.st == S_PULLED) && !P.kd && P.en >= cf.en_bar && P.combo >= 1) {
            out[cnt].act = A_BURST; cnt++; return;
        }
        if (!can_act(P)) return;

        int te = g.nearest(e);
        if (te < 0) return;
        i64 dx = g.p[te].x - P.x, adx = iabs(dx), dy = g.p[te].y - P.y, ady = iabs(dy);
        i64 dir = dx >= 0 ? 1 : -1;
        bool gr = on_ground(P);
        auto add = [&](i64 mx, i64 my, i64 act) {
            if (cnt >= 11) return;
            Action a; a.mx = mx; a.my = my; a.act = act; a.face = dir;
            out[cnt++] = a;
        };
        add(dir, 0, 0);
        add(-dir, 0, 0);
        add(0, 0, A_GUARD);
        if (gr) {
            add(0, 0, A_DASH);
            add(dir, 1, 0);
            if (adx < 1600 && ady < 1600) {
                add(0, 0, A_LIGHT);
                add(0, 0, A_HEAVY);
                add(dir, 0, A_THROW);
            }
            if (P.en >= cf.en_bar && P.scd == 0) add(dir, 0, A_SKILL);
            if (P.en >= 3 * cf.en_bar) add(dir, 0, A_SUPER);
            if (dy > -200 && dy < 2600 && adx < 1600 && cnt < 11) add(0, 1, A_HEAVY);
            if (P.plat >= 0 && cnt < 11) add(0, -1, 0);
        } else {
            add(dir, 0, A_LIGHT);
            add(0, -1, A_HEAVY);
            if (!P.jumps && P.jt >= cf.jump2_gap) add(dir, 1, 0);
            if (P.en >= cf.en_bar && P.scd == 0 && air_skill_ok((int)P.skill)) add(dir, 0, A_SKILL);
            if (P.en >= 3 * cf.en_bar && air_skill_ok((int)P.skill)) add(dir, 0, A_SUPER);
        }
    }

    Action enemy_rollout_act(const Game& g, int e, const Player* view, int variant) {
        return policy(g, e, view, variant, true);
    }

    double evaluate(const Game& g, const double* hp0, i64 t0) const {
        const bool me_alive = g.alive(my_seat);
        if (cf.mode == 0) {
            int opp = -1;
            for (int j = 0; j < n; ++j) if (j != my_seat) { opp = j; break; }
            bool opp_alive = opp >= 0 && g.alive(opp);
            if (!me_alive && !opp_alive) return -25000.0;
            if (!opp_alive) return 60000.0 - (g.t - t0) * 4.0;
            if (!me_alive) return -60000.0 - (g.t - t0) * 4.0;
            if (g.over) {
                if (g.winner == my_seat) return 60000.0;
                if (g.winner == -1) return -15000.0;
                return -60000.0;
            }
            const Player& me = g.p[my_seat];
            const Player& op = g.p[opp];
            double dealt = hp0[opp] - op.hp;
            double taken = hp0[my_seat] - me.hp;
            double sc = 2.6 * dealt - 2.7 * taken;
            i64 adx = iabs(me.x - op.x), ady = iabs(me.y - op.y);
            sc -= imin(adx, 8000) * 0.014;
            if (ady > 2000) sc -= 25.0;
            if ((op.st == S_HIT || op.st == S_GSTUN || op.st == S_AIRHIT || op.st == S_PULLED || op.st == S_BREAK) && can_act(me)) sc += 35.0;
            if ((me.st == S_HIT || me.st == S_GSTUN || me.st == S_BREAK) && can_act(op)) sc -= 45.0;
            auto en_u = [&](double e) -> double {
                if (e <= 1000) return e * 0.035;
                if (e <= 2000) return 35.0 + (e - 1000) * 0.045;
                return 80.0 + (e - 2000) * 0.065;
            };
            sc += en_u(me.en) - 0.5 * en_u(op.en);
            sc += (me.gd - cf.guard_max) * 0.03;
            if (op.en >= 3 * cf.en_bar) sc -= 50.0;
            auto vuln_frames = [&](const Player& P) -> i64 {
                if (P.st == S_KO) return 0;
                if (hurt_state(P.st) || P.st == S_GSTUN || P.st == S_BREAK || P.st == S_LAND || P.st == S_GETUP || P.st == S_THROWING) {
                    return P.len > P.f ? (P.len - P.f) : 4;
                }
                if (P.st == S_DOWN) return P.len > P.f ? (P.len - P.f) : 0; // 倒地算安全恢复（返回0表示不可打也不罚）
                int m = attack_move(P.st);
                if (m >= 0) {
                    if (P.hit == 1) return 0; // 命中可取消，不算破绽
                    const MoveData& md = cf.mv[m];
                    i64 act_end = (P.st == S_SLAM ? md.s : md.s + md.a);
                    if (P.f > act_end && P.len > P.f) return (P.len - P.f); // 挥空/被防后的不可取消后摇
                    return 0;
                }
                if (P.st == S_THROW || P.st == S_SKILL) {
                    if (P.st == S_THROW && P.hit == 1) return 0;
                    const MoveData& md = cf.mv[P.st == S_THROW ? M_THROW : (M_BLINK + P.skill)];
                    if (P.f > md.s + md.a && P.len > P.f) return P.len - P.f;
                    return 0;
                }
                return 0;
            };
            i64 myv = vuln_frames(me), opv = vuln_frames(op);
            bool me_free = can_act(me), op_free = can_act(op);
            if (opv > 0 && (me_free || myv == 0)) sc += 3.2 * imin((i64)25, opv) + 25.0; // 对手破绽=白打机会
            if (myv > 0 && op_free) sc -= 3.0 * imin((i64)25, myv) + 20.0; // 自己有破绽且对手能抓
            return sc;
        } else if (cf.mode == 1) {
            int rk[MAXP];
            g.ranks(rk);
            if (!me_alive) return -26000.0 + (double)(g.t - t0) * 6.0;
            double sc = (n - rk[my_seat]) * 420.0;
            int myk = 0, close_en = 0;
            double dealt = 0.0;
            i64 md = 9000000;
            for (int j = 0; j < n; ++j) {
                if (j == my_seat) continue;
                if (!g.alive(j)) {
                    if (g.dead_t[j] >= t0) sc += (g.killer[j] == my_seat ? 2500.0 : 700.0);
                    continue;
                }
                i64 adxj = iabs(g.p[j].x - g.p[my_seat].x), adyj = iabs(g.p[j].y - g.p[my_seat].y);
                md = imin(md, adxj + adyj);
                if (adyj < 1800 && adxj < 2400) close_en++;
                double dj = imax((i64)0, (i64)hp0[j] - g.p[j].hp);
                double w = (g.p[j].hp < 280 ? 2.3 : 1.0);
                dealt += w * dj;
            }
            if (close_en >= 2) sc -= (110.0 * (close_en - 1)) * (g.p[my_seat].hp < 600 ? 1.6 : 1.0);
            double taken = imax((i64)0, hp0[my_seat] - g.p[my_seat].hp);
            sc += 1.8 * dealt - 2.4 * taken;
            if (g.over && rk[my_seat] == 1) sc += 8000.0;
            if (md < 9000000) sc -= imin(md, 8000) * (close_en >= 2 ? 0.004 : 0.012);
            { double e = g.p[my_seat].en; sc += (e <= 1000 ? e * 0.035 : (e <= 2000 ? 35.0 + (e-1000)*0.045 : 80.0 + (e-2000)*0.065)); }
            return sc;
        } else {
            i64 my_hp_now = 0, en_hp_now = 0, my_hp0 = 0, en_hp0 = 0;
            int my_alive = 0, en_alive = 0;
            for (int j = 0; j < n; ++j) {
                if (team(cf, j) == my_team) { my_hp_now += g.p[j].hp; my_hp0 += (i64)hp0[j]; if (g.alive(j)) my_alive++; }
                else { en_hp_now += g.p[j].hp; en_hp0 += (i64)hp0[j]; if (g.alive(j)) en_alive++; }
            }
            if (g.over) {
                if (g.winner_team == my_team) return 80000.0 - (g.t - t0) * 2.0;
                if (g.winner_team == -1) return -8000.0 + (my_hp_now - en_hp_now);
                return -80000.0 - (g.t - t0);
            }
            if (!me_alive) return -20000.0 - (my_hp0 - my_hp_now) + (en_hp0 - en_hp_now);
            double sc = 2.2 * ((en_hp0 - en_hp_now) - (my_hp0 - my_hp_now));
            sc += en_alive * (-350.0) + my_alive * 500.0;
            i64 md = 9000000;
            for (int j = 0; j < n; ++j) if (g.alive(j) && team(cf, j) != my_team) md = imin(md, iabs(g.p[j].x - g.p[my_seat].x) + iabs(g.p[j].y - g.p[my_seat].y));
            if (md < 9000000) sc -= imin(md, 9000) * 0.008;
            { double e = g.p[my_seat].en; sc += (e <= 1000 ? e * 0.035 : (e <= 2000 ? 35.0 + (e-1000)*0.045 : 80.0 + (e-2000)*0.065)); }
            return sc;
        }
    }

    Action build_macro_act(const Cand& c, int k, i64 dir) const {
        Action a;
        a.face = dir;
        int use_mx = 0, use_my = 0, use_act = 0;
        if (k < c.d) {
            use_mx = c.s_mx; use_my = c.s_my; use_act = c.s_act;
        } else {
            use_mx = c.mx; use_my = c.my; use_act = c.act;
        }
        a.mx = (use_mx == 1 ? dir : (use_mx == -1 ? -dir : 0));
        a.my = use_my;
        a.act = use_act;
        return a;
    }

    void gen_cands(const Obs& o) {
        const Player& P = o.me();
        cands_n = 0;
        auto add = [&](int s_mx, int s_my, int s_act, int d, int mx, int my, int act, int L) {
            if (cands_n >= 96) return;
            Cand c{s_mx, s_my, s_act, d, mx, my, act, L};
            cands[cands_n++] = c;
        };
        bool gr = on_ground(P);
        bool c_act = can_act(P);
        const int am = attack_move(P.st);
        bool c_canc = (am >= 0 && P.hit != 0 && P.f > cf.mv[am].s);
        bool can_b = (P.st == S_HIT || P.st == S_AIRHIT || P.st == S_PULLED) && !P.kd && P.en >= cf.en_bar && P.combo >= 1 && (P.combo >= 2);
        bool sok_n = air_skill_ok((int)P.skill);

        if (can_b) {
            add(0, 0, 0, 0, 0, 0, A_BURST, 1);
            add(0, 0, 0, 0, 0, 0, 0, 10);
            return;
        }
        if (c_canc) {
            if (P.st == S_L1 || P.st == S_L2) add(0, 0, 0, 0, 0, 0, A_LIGHT, 1);
            if (P.st == S_L1 || P.st == S_L2 || P.st == S_AIRL) { add(0, 0, 0, 0, 0, 0, A_HEAVY, 1); if (gr) add(0, 0, 0, 0, 0, 1, A_HEAVY, 1); }
            if (P.en >= cf.en_bar && P.scd == 0 && (gr || sok_n)) add(0, 0, 0, 0, 0, 0, A_SKILL, 1);
            if (P.en >= 3 * cf.en_bar && (gr || sok_n)) add(0, 0, 0, 0, 0, 0, A_SUPER, 1);
            add(0, 0, 0, 0, 0, 0, 0, 1);
            add(0, 0, A_GUARD, 2, 0, 0, A_GUARD, 8);
            return;
        }
        if (!c_act) {
            add(0, 0, 0, 0, 0, 0, 0, 4);
            return;
        }
        if (gr) {
            add(0, 0, 0, 0, 0, 0, 0, 2);
            add(0, 0, 0, 0, 0, 0, A_GUARD, 8);
            add(0, 0, 0, 0, 0, 0, A_GUARD, 20);
            add(0, 0, 0, 0, 1, 0, 0, 5);
            add(0, 0, 0, 0, 1, 0, 0, 12);
            add(0, 0, 0, 0, -1, 0, 0, 6);
            add(0, 0, 0, 0, 1, 0, A_DASH, 1);
            add(0, 0, 0, 0, -1, 0, A_DASH, 1);
            add(0, 0, 0, 0, 0, 1, 0, 8);
            add(0, 0, 0, 0, 1, 1, 0, 8);
            add(0, 0, 0, 0, -1, 1, 0, 6);
            if (P.plat >= 0) add(0, 0, 0, 0, 0, -1, 0, 2);
            add(0, 0, 0, 0, 0, 0, A_LIGHT, 1);
            add(1, 0, 0, 3, 0, 0, A_LIGHT, 1);
            add(1, 0, 0, 6, 0, 0, A_LIGHT, 1);
            add(0, 0, 0, 0, 0, 0, A_HEAVY, 1);
            add(0, 0, 0, 0, 0, 1, A_HEAVY, 1);
            add(0, 0, 0, 0, 1, 0, A_THROW, 1);
            if (P.en >= cf.en_bar && P.scd == 0) add(0, 0, 0, 0, 0, 0, A_SKILL, 1);
            if (P.en >= 3 * cf.en_bar) add(0, 0, 0, 0, 0, 0, A_SUPER, 1);
            add(0, 0, A_GUARD, 4, 0, 0, A_LIGHT, 1);
            add(0, 0, A_GUARD, 4, -1, 0, A_DASH, 1);
            add(0, 0, A_GUARD, 5, 1, 0, A_THROW, 1);
            add(1, 0, 0, 4, 0, 0, A_HEAVY, 1);
            add(1, 0, 0, 4, 1, 0, A_THROW, 1);
            add(0, 1, 0, 7, 0, 0, A_LIGHT, 1); // 起跳后 7 步空轻
            add(0, 1, 0, 9, 0, 0, A_HEAVY, 1); // 起跳后空重
        } else {
            add(0, 0, 0, 0, 1, 0, 0, 5);
            add(0, 0, 0, 0, -1, 0, 0, 5);
            add(0, 0, 0, 0, 0, 0, 0, 4);
            add(0, 0, 0, 0, 1, 1, 0, 5);
            add(0, 0, 0, 0, 0, 1, 0, 5);
            add(0, 0, 0, 0, 0, 0, A_LIGHT, 1);
            add(0, 0, 0, 0, 0, 0, A_HEAVY, 1);
            add(0, 0, 0, 0, 0, -1, A_HEAVY, 1);
            if (P.en >= cf.en_bar && P.scd == 0 && sok_n) add(0, 0, 0, 0, 0, 0, A_SKILL, 1);
            if (P.en >= 3 * cf.en_bar && sok_n) add(0, 0, 0, 0, 0, 0, A_SUPER, 1);
            add(1, 0, 0, 3, 0, 0, A_LIGHT, 1);
        }
    }

    long sim_steps_dbg = 0;
    Action decide(const Obs& o) {
        clock_t c_start = clock();
        const i64 t = o.t;
        const int me = my_seat;
        int idx = (int)(t & 63);
        self_h[idx] = o.me();
        for (int j = 0; j < n; ++j) if (o.ally(j)) ally_h[j][idx] = o.p[j];
        obs_hv[idx] = true;
        ally_no[idx] = 0;
        for (const Obj& w : o.objs) {
            if (o.ally((int)w.owner) && ally_no[idx] < MAXOBJ) ally_o[idx][ally_no[idx]++] = w;
        }

        const int nearest_obs = o.nearest();
        i64 cons_x = nearest_obs >= 0 ? o.p[nearest_obs].x : o.me().x + o.me().face * 1000;
        i64 cons_y = nearest_obs >= 0 ? o.p[nearest_obs].y : o.me().y;

        // 1) 精确锚定 t0 = max(0, t - delay)
        const i64 t0 = imax(0, t - cf.delay);
        int i0 = (int)(t0 & 63);
        clone_into(g0_buf, proto);
        g0_buf.t = t0;
        g0_buf.over = false;
        for (int j = 0; j < n; ++j) {
            if (o.ally(j)) {
                g0_buf.p[j] = (obs_hv[i0] ? (j == me ? self_h[i0] : ally_h[j][i0]) : o.p[j]);
            } else {
                g0_buf.p[j] = o.p[j];
            }
            g0_buf.dead_t[j] = -1;
            g0_buf.killer[j] = -1;
            g0_buf.lasthit[j] = g0_buf.nearest(j);
        }
        g0_buf.no = 0;
        for (const Obj& w : o.objs) {
            if (!o.ally((int)w.owner) && g0_buf.no < MAXOBJ) g0_buf.o[g0_buf.no++] = w;
        }
        for (int k = 0; k < ally_no[i0] && g0_buf.no < MAXOBJ; ++k) g0_buf.o[g0_buf.no++] = ally_o[i0][k];

        // 2) 6 步信念 Beam Filter
        int Bmax = (n == 2) ? 20 : 14;
        int bcount = 1;
        clone_into(*curp[0], g0_buf);
        cur_pen[0] = 0.0;

        for (i64 s = t0; s < t; ++s) {
            int cn = 0;
            int b_off = 0;
            for (int bi = 0; bi < bcount; ++bi) {
                Game& cur = *curp[bi];
                int ens[6], ne = 0;
                for (int j = 0; j < n; ++j) if (!o.ally(j) && cur.alive(j)) ens[ne++] = j;
                int R = 0;
                Action al[12][MAXP];
                for (int j = 0; j < n; ++j) for (int r = 0; r < 12; ++r) al[r][j] = Action();
                b_off = (bi == 0 ? 0 : 1);
                (void)b_off;
                if (ne == 1) {
                    Action ea[16]; int ec = 0;
                    prior_actions(cur, ens[0], ea, ec);
                    R = ec < 11 ? ec : 11;
                    for (int r = 0; r < R; ++r) al[r][ens[0]] = ea[r];
                } else if (ne > 1) {
                    R = 10;
                    for (int r = 0; r < R; ++r) {
                        for (int e_i = 0; e_i < ne; ++e_i) {
                            int e = ens[e_i];
                            Action ea[16]; int ec = 0;
                            prior_actions(cur, e, ea, ec);
                            if (ec <= 0) continue;
                            if (r == 0) al[r][e] = ea[0];
                            else if (r == 1) al[r][e] = policy(cur, e, cur.p, bi + r, false);
                            else {
                                unsigned pk = h32((unsigned)(t * 7919 + s * 131 + bi * 37 + r * 17 + e * 3));
                                al[r][e] = ea[pk % (unsigned)ec];
                            }
                        }
                    }
                } else {
                    R = 1;
                }

                for (int r = 0; r < R && cn < 235; ++r) {
                    Game* dst = &cand_buf[cn];
                    clone_into(*dst, cur);
                    al[r][me] = (obs_hv[s & 63] ? self_a[s & 63] : Action());
                    al[r][me].ok = true;
                    for (int j = 0; j < n; ++j) {
                        if (j == me || !o.ally(j)) continue;
                        if (obs_hv[s & 63]) al[r][j] = infer_ally_action(ally_h[j][s & 63], ally_h[j][(s + 1) & 63]);
                    }
                    dst->step(al[r]);
                    double pen = cur_pen[bi] + mismatch_cost(*dst, o) + (r == 0 ? 0.0 : (r <= 2 ? 2.0 : 5.0));
                    // 新候选分配独立槽位（若替换已选则 clone_into 覆盖）
                    bool placed = false;
                    for (int q = 0; q < cn; ++q) {
                        // 仅与本轮已产生的候选中非常接近的去重由后面贪心做，这里直接追加
                        (void)q;
                    }
                    (void)placed;
                    // 用一个固定临时索引数组保存 penalty，存入外部静态数组
                    cn++;
                    // 保存 pen 到局部对齐数组（用静态数组避免栈大分配）
                    pen_store[cn - 1] = pen;
                }
            }
            // 贪心选 top Bmax 且按状态去重
            int chosen[24];
            double cpen[24];
            int nb = 0;
            bool used[280] = {};
            for (int pick = 0; pick < Bmax && nb < cn; ++pick) {
                int best_c = -1;
                double best_p = 1e30;
                for (int c = 0; c < cn; ++c) {
                    if (!used[c] && pen_store[c] < best_p) { best_p = pen_store[c]; best_c = c; }
                }
                if (best_c < 0) break;
                used[best_c] = true;
                // 与已选比较是否重复
                bool dup = false;
                for (int q = 0; q < nb; ++q) {
                    Game* pg = &cand_buf[chosen[q]];
                    Game* ng = &cand_buf[best_c];
                    bool same = true;
                    for (int j = 0; j < n; ++j) {
                        if (o.ally(j)) continue;
                        if (pg->p[j].st != ng->p[j].st || iabs(pg->p[j].x - ng->p[j].x) > 200 || iabs(pg->p[j].y - ng->p[j].y) > 200 || iabs(pg->p[j].f - ng->p[j].f) > 2) { same = false; break; }
                    }
                    if (same) { dup = true; break; }
                }
                if (dup) continue;
                chosen[nb] = best_c;
                cpen[nb] = best_p;
                nb++;
            }
            if (nb == 0) {
                // 极端兜底：直接推进一步默认动作
                Game* dst = nexp[0];
                clone_into(*dst, *curp[0]);
                Action dummy[MAXP];
                dst->step(dummy);
                nb = 1;
                cpen[0] = cur_pen[0];
            }
            for (int k = 0; k < nb; ++k) clone_into(*nexp[k], cand_buf[chosen[k]]);
            for (int k = 0; k < nb; ++k) {
                std::swap(curp[k], nexp[k]);
                cur_pen[k] = cpen[k];
            }
            bcount = nb;
        }

        // 3) 生成当前时刻 t 的粒子
        const int K = (n == 2) ? 8 : 5;
        int np = bcount < K ? bcount : K;
        if (np < 1) np = 1;
        double wsum = 0;
        for (int p_i = 0; p_i < np; ++p_i) {
            clone_into(part_buf[p_i], *curp[p_i]);
            part_buf[p_i].t = t;
            for (int j = 0; j < n; ++j) if (o.ally(j)) part_buf[p_i].p[j] = o.p[j];
            double wt = std::exp(-(cur_pen[p_i] - cur_pen[0]) / 100.0);
            partW_arr[p_i] = wt;
            wsum += wt;
        }
        for (int p_i = 0; p_i < np; ++p_i) partW_arr[p_i] = 0.65 * (partW_arr[p_i] / wsum) + 0.35 / np;

        // 共识目标位置
        {
            double cx = 0; int te0 = part_buf[0].nearest(me);
            if (te0 >= 0) {
                for (int p_i = 0; p_i < np; ++p_i) {
                    int tj = part_buf[p_i].nearest(me);
                    if (tj >= 0) cx += part_buf[p_i].p[tj].x * partW_arr[p_i];
                }
                cons_x = (i64)cx;
            }
        }

        // 4) 评估候选宏
        gen_cands(o);
        const int H = (n == 2) ? 24 : (n <= 4 ? 20 : 17);
        const double budget_ms = 5.6;

        Action best_a = policy(part_buf[0], me, part_buf[0].p, 0, false);
        best_a.face = (cons_x >= o.me().x) ? 1 : -1;
        double best_val = -1e30;

        int ci_end = 0;
        sim_steps_dbg = 0;
        for (int ci = 0; ci < cands_n; ++ci) {
            if (ci >= 2 && (ci & 3) == 0) {
                double elapsed = (double)(clock() - c_start) * 1000.0 / CLOCKS_PER_SEC;
                if (elapsed > budget_ms) break;
            }
            double val_sum = 0, val_min = 1e30;
            for (int p_i = 0; p_i < np; ++p_i) {
                Game& sg = sim_buf[p_i];
                clone_into(sg, part_buf[p_i]);
                sg.hits.clear();
                double hp0[MAXP];
                for (int j = 0; j < n; ++j) { hp0[j] = sg.p[j].hp; en_hold[j] = 0; en_cur[j] = Action(); }
                // 初始化 rb 覆盖 [t-7 .. t]
                for (int tau = (int)t - 7; tau <= (int)t; ++tau) {
                    int sl = tau & 7;
                    for (int j = 0; j < n; ++j) {
                        if (tau >= 0 && tau < (int)t && obs_hv[tau & 63] && o.ally(j)) {
                            rb[sl][j] = (j == me) ? self_h[tau & 63] : ally_h[j][tau & 63];
                        } else {
                            rb[sl][j] = sg.p[j];
                        }
                    }
                }

                for (int k = 0; k < H; ++k) {
                    i64 s_now = sg.t;
                    int tj = sg.nearest(me);
                    i64 dir = (tj >= 0 && sg.p[tj].x < sg.p[me].x) ? -1 : 1;

                    Action mya;
                    bool in_canc = can_canc(sg, sg.p[me]);
                    if (!in_canc && k < cands[ci].d + cands[ci].L) mya = build_macro_act(cands[ci], k, dir);
                    else mya = policy(sg, me, sg.p, p_i % 4, false);
                    mya.ok = true;
                    acts[me] = mya;

                    i64 s_view = s_now - cf.delay;
                    const Player* view_ptr = (s_view >= (i64)(t - 7)) ? rb[s_view & 7] : sg.p;
                    for (int j = 0; j < n; ++j) {
                        if (j == me) continue;
                        if (!o.ally(j)) acts[j] = enemy_rollout_act(sg, j, view_ptr, (p_i + j) % 4);
                        else acts[j] = policy(sg, j, view_ptr, 0, false);
                        acts[j].ok = true;
                    }

                    sg.step(acts);
                    sim_steps_dbg++;
                    for (int j = 0; j < n; ++j) rb[(sg.t) & 7][j] = sg.p[j];
                    if (sg.over) break;
                }
                double sc = evaluate(sg, hp0, t);
                val_sum += partW_arr[p_i] * sc;
                if (sc < val_min) val_min = sc;
            }
            ci_end = ci + 1;
            double val = 0.85 * val_sum + 0.15 * val_min;
            if (val > best_val) {
                best_val = val;
                i64 rdir = cons_x >= o.me().x ? 1 : -1;
                best_a = build_macro_act(cands[ci], 0, rdir);
                best_a.face = rdir;
                if (best_a.act == A_THROW && best_a.mx == 0) best_a.mx = rdir;
            }
        }

        // 保底实时连招确认（搜索未覆盖时也已覆盖，但这里确保命中必接）
        const int am = attack_move(o.me().st);
        if (am >= 0 && o.me().hit == 1 && o.me().f > cf.mv[am].s && best_a.act == A_NONE) {
            if (o.me().st == S_L1 || o.me().st == S_L2) { best_a = Action(); best_a.act = A_LIGHT; }
            else if (o.me().st == S_AIRL) { best_a = Action(); best_a.act = A_HEAVY; }
            best_a.face = (cons_x >= o.me().x) ? 1 : -1;
        }

        long el = (long)(clock() - c_start) * 1000000L / CLOCKS_PER_SEC;
        dbg_el_us += el;
        if (can_act(o.me()) && !can_canc(*curp[0], o.me())) { dbg_can++; dbg_ci_end += ci_end; dbg_np += np; dbg_steps += sim_steps_dbg; }
        best_a.ok = true;
        if (o.t == 0) {
            best_a.say = "武林大会，来者不拒";
            best_a.last_words = "此仇来日再报";
            best_a.victory = "还有谁，一起上吧";
        } else if (best_a.act == A_SUPER) {
            best_a.say = "接我这招试试！";
        }
        self_a[idx] = best_a;
        self_a[idx].ok = true;
        return best_a;
    }

private:
    double pen_store[280];
    double partW_arr[16];
};

FIGHT_MAIN(Bot)
