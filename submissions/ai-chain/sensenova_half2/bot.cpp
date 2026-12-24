// AI Chain Arena bot — "edge-side striker" (half 2).
// Protocol: aae-step-1 (NDJSON on stdin/stdout, logs to stderr only).
// Compile: g++ -std=c++17 -O2 -static -Iinclude submission/bot.cpp

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

#include "engine.hpp"

using namespace chain;

namespace {

constexpr double DT = 0.05;
constexpr double TAU = 6.28318530717958647692;
constexpr double CHAIN = 6.5;
constexpr double HIT_R = 1.62;      // ball_radius + player_radius
constexpr double SLIP_VR = 9.6;     // v_rel that breaks a fully braced guard

struct Obs {
    int tick = 0;
    int seat = 0;
    double arena_radius = 14.0;
    std::vector<Platform> platforms;
    std::vector<Platform> pits;
    std::vector<Pillar> pillars;
    std::vector<Wall> walls;
    std::vector<PlayerState> players;
    int me = -1;
};

Obs parse_obs(const chain_json::Value& o) {
    Obs v;
    v.tick = static_cast<int>(o.get_int("tick", 0));
    v.seat = static_cast<int>(o.get_int("seat", 0));
    v.arena_radius = o.get_number("arena_radius", 14.0);
    if (const auto* a = o.find("platforms"); a && a->is_array()) {
        for (const auto& pv : a->arr_val) {
            if (!pv.is_object()) continue;
            Vec2 u = normalize({pv.get_number("ux", 1.0), pv.get_number("uy", 0.0)}, {1.0, 0.0});
            v.platforms.push_back({pv.get_string("kind", "circle"), pv.get_string("role", "island"),
                                   pv.get_number("x"), pv.get_number("y"), pv.get_number("r"),
                                   pv.get_number("hx"), pv.get_number("hy"), u.x, u.y});
        }
    }
    if (const auto* a = o.find("pits"); a && a->is_array()) {
        for (const auto& pv : a->arr_val) {
            if (!pv.is_object()) continue;
            Vec2 u = normalize({pv.get_number("ux", 1.0), pv.get_number("uy", 0.0)}, {1.0, 0.0});
            v.pits.push_back({pv.get_string("kind", "circle"), "pit",
                              pv.get_number("x"), pv.get_number("y"), pv.get_number("r"),
                              pv.get_number("hx"), pv.get_number("hy"), u.x, u.y});
        }
    }
    if (const auto* a = o.find("pillars"); a && a->is_array()) {
        for (const auto& p : a->arr_val)
            if (p.is_object())
                v.pillars.push_back({p.get_number("x"), p.get_number("y"), p.get_number("r", 1.0)});
    }
    if (const auto* a = o.find("walls"); a && a->is_array()) {
        for (const auto& w : a->arr_val)
            if (w.is_object())
                v.walls.push_back({w.get_number("x1"), w.get_number("y1"), w.get_number("x2"),
                                   w.get_number("y2"), w.get_number("r", 0.8)});
    }
    if (const auto* a = o.find("players"); a && a->is_array()) {
        for (const auto& p : a->arr_val) {
            if (!p.is_object()) continue;
            PlayerState st;
            st.seat = static_cast<int>(p.get_int("seat"));
            st.team = static_cast<int>(p.get_int("team"));
            st.alive = p.get_bool("alive", true);
            st.pos = {p.get_number("x"), p.get_number("y")};
            st.vel = {p.get_number("vx"), p.get_number("vy")};
            st.hp = p.get_number("hp", 100.0);
            st.stamina = p.get_number("stamina", 100.0);
            st.stance = p.get_number("stance", 0.5);
            st.slipping = p.get_bool("slipping", false);
            v.players.push_back(st);
        }
    }
    if (const auto* a = o.find("balls"); a && a->is_array()) {
        for (const auto& b : a->arr_val) {
            if (!b.is_object()) continue;
            int owner = static_cast<int>(b.get_int("owner_seat", -1));
            for (auto& pl : v.players) {
                if (pl.seat != owner) continue;
                pl.ball_pos = {b.get_number("x"), b.get_number("y")};
                pl.ball_vel = {b.get_number("vx"), b.get_number("vy")};
                pl.ball_z = b.get_number("z", 0.65);
                pl.ball_vz = b.get_number("vz", 0.0);
                pl.embed_state = b.get_string("embed", "air");
                pl.extract_progress = b.get_number("extract", 0.0);
                pl.chain_wrap.clear();
                if (const auto* wr = b.find("wrap"); wr && wr->is_array()) {
                    for (const auto& wp : wr->arr_val) {
                        if (wp.is_array() && wp.arr_val.size() >= 2 && wp.arr_val[0].is_number() &&
                            wp.arr_val[1].is_number())
                            pl.chain_wrap.push_back({wp.arr_val[0].num_val, wp.arr_val[1].num_val});
                    }
                }
                break;
            }
        }
    }
    for (int i = 0; i < static_cast<int>(v.players.size()); ++i)
        if (v.players[i].seat == v.seat) v.me = i;
    return v;
}

[[maybe_unused]] bool in_pit(const Obs& v, const Vec2& p) {
    for (const auto& h : v.pits)
        if (platform_signed_dist(h, p) >= 0.0) return true;
    return false;
}

// Signed distance to the nearest edge of walkable ground (positive = inside).
double margin(const Obs& v, const Vec2& p) {
    double m_outer = v.arena_radius - length(p);
    double m_pit = 1e9;
    for (const auto& h : v.pits) m_pit = std::min(m_pit, -platform_signed_dist(h, p));
    if (!v.platforms.empty()) {
        double m_island = -1e9, m_bridge = -1e9;
        for (const auto& pf : v.platforms) {
            double sd = platform_signed_dist(pf, p);
            if (pf.role == "bridge")
                m_bridge = std::max(m_bridge, sd);
            else
                m_island = std::max(m_island, sd);
        }
        return std::min(m_outer, std::max(m_bridge, std::min(m_island, m_pit)));
    }
    return std::min(m_outer, m_pit);
}

bool blocked(const Obs& v, const Vec2& p, double pad) {
    for (const auto& pil : v.pillars)
        if (length(p - Vec2{pil.x, pil.y}) < pil.r + pad) return true;
    for (const auto& w : v.walls)
        if (length(p - closest_on_segment(p, {w.x1, w.y1}, {w.x2, w.y2})) < w.r + pad) return true;
    return false;
}

// Distance to the nearest obstacle surface (negative inside). Wall crush needs this > ~1.2.
double obstacle_clearance(const Obs& v, const Vec2& p) {
    double d = 1e9;
    for (const auto& pil : v.pillars) d = std::min(d, length(p - Vec2{pil.x, pil.y}) - pil.r);
    for (const auto& w : v.walls)
        d = std::min(d, length(p - closest_on_segment(p, {w.x1, w.y1}, {w.x2, w.y2})) - w.r);
    return d;
}

double clampd(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }

// Direction in which the ground margin drops fastest = direction of the void.
Vec2 void_dir(const Obs& v, const Vec2& p) {
    double best = 1e9;
    Vec2 bd{1.0, 0.0};
    for (int i = 0; i < 16; ++i) {
        double a = TAU * i / 16.0;
        Vec2 d{std::cos(a), std::sin(a)};
        double m = margin(v, p + d * 1.6);
        if (m < best) {
            best = m;
            bd = d;
        }
    }
    return bd;
}

struct MovePick {
    Vec2 dir{0.0, 0.0};
    double min_margin = -1e9;
    double min_clear = 1e9;
    Vec2 endp{0.0, 0.0};
    double score = -1e18;
};

// Forward-simulate my body for `horizon` ticks with a candidate move direction.
MovePick simulate_move(const Obs& v, const PlayerState& me, Vec2 dir, double stance_target,
                       Vec2 push, double push_power, int push_ticks, int horizon) {
    MovePick out;
    out.dir = dir;
    Vec2 p = me.pos, vv = me.vel;
    double st = me.stance;
    double worst = 1e9, wclear = 1e9;
    bool slip = me.slipping;
    for (int t = 0; t < horizon; ++t) {
        st = clampd(st + clampd(stance_target - st, -0.2, 0.2), 0.0, 1.0);
        double accel = lerp(30.0, 24.0, st);
        double drag = lerp(4.2, 10.5, st);
        if (slip && t < 8) {
            accel = 0.65 * 24.0;
            drag = 0.65;
        }
        Vec2 a = dir * accel;
        Vec2 bd = me.ball_pos - p;
        double bl = length(bd);
        if (bl > 5.9) {
            Vec2 n = normalize(bd, {0.0, 0.0});
            double outv = dot(me.ball_vel, n);
            if (outv > 0.0) vv += n * (0.47 * outv);
            if (me.ball_z < -0.05) a += n * clampd((-me.ball_z) * 12.0, 0.0, 20.0);
        }
        vv += a * DT;
        vv = vv * std::max(0.0, 1.0 - drag * DT);
        if (t < push_ticks) vv += push * (2.94 * push_power);
        p += vv * DT;
        double mm = margin(v, p);
        worst = std::min(worst, mm);
        if (t < 6) wclear = std::min(wclear, obstacle_clearance(v, p));
    }
    out.min_margin = worst;
    out.min_clear = wclear;
    out.endp = p;
    return out;
}

MovePick pick_dir(const Obs& v, const PlayerState& me, Vec2 desired, double stance_target, Vec2 push,
                  double push_power, int push_ticks) {
    MovePick pick;
    pick.score = -1e18;
    for (int i = 0; i < 24; ++i) {
        double ang = TAU * i / 24.0;
        Vec2 d{std::cos(ang), std::sin(ang)};
        MovePick m = simulate_move(v, me, d, stance_target, push, push_power, push_ticks, 18);
        double sc = 2.2 * dot(d, desired);
        sc += 1.2 * clampd(m.min_margin, -0.1, 1.2);
        if (m.min_margin < 0.35) sc += 14.0 * (m.min_margin - 0.35);
        if (m.min_margin < 0.0) sc -= 30.0;
        if (blocked(v, me.pos + d * 1.0, 0.72)) sc -= 2.5;
        if (m.min_clear < 1.15) sc -= 3.0 * (1.15 - m.min_clear);
        if (sc > pick.score) {
            pick = m;
            pick.score = sc;
        }
    }
    return pick;
}

struct BallSim {
    Vec2 p;
    Vec2 v;
    double z = 0.65;
    double vz = 0.0;
};

void ball_step(BallSim& b, const Vec2& anchor, Vec2 whip_dir, double power, bool do_whip) {
    const double m_b = 1.175;
    if (do_whip) {
        b.v += whip_dir * (72.0 * power * DT / m_b);
        double lift = (b.z <= 1.35 - 0.45) ? 1.0 : clampd((1.35 - b.z) / 0.45, 0.0, 1.0);
        b.vz += 36.0 * power * DT * lift;
    }
    b.vz -= 16.0 * DT;
    b.v = b.v * (1.0 - 0.25 * DT);
    b.p += b.v * DT;
    b.z += b.vz * DT;
    if (b.z > 1.35) {
        b.z = 1.35;
        if (b.vz > 0.0) b.vz = 0.0;
    }
    Vec2 d = b.p - anchor;
    double L = length(d);
    if (L > CHAIN - 0.05) {
        Vec2 n = d / L;
        b.p = anchor + n * (CHAIN - 0.05);
        double vr = dot(b.v, n);
        if (vr > 0.0) b.v -= n * vr;
    }
    if (b.z <= 0.04) {
        b.z = 0.04;
        b.vz = 0.0;
        b.v = b.v * (1.0 - 6.5 * DT);
    }
}

struct Shot {
    bool hit = false;
    bool lethal = false;
    double v_rel = 0.0;
    int ticks = 99;
    Vec2 dir{0.0, 0.0};
    double power = 0.0;
    double score = -1e18;
};

// Simulate a whip burst toward the predicted foe position and score the first body contact.
Shot try_shot(const Obs& /*v*/, const PlayerState& me, const PlayerState& foe, Vec2 aim, double power,
              int burst, Vec2 fvoid, double fmargin) {
    Shot s;
    s.dir = normalize(aim - me.ball_pos, normalize(aim - me.pos, {1.0, 0.0}));
    s.power = power;
    BallSim b{me.ball_pos, me.ball_vel, me.ball_z, me.ball_vz};
    double bestd = 1e9;
    for (int t = 0; t < 18; ++t) {
        ball_step(b, me.pos, s.dir, power, t < burst);
        Vec2 fp = foe.pos + foe.vel * (DT * (t + 1)) * 0.7;
        Vec2 d = fp - b.p;
        double dist = length(d);
        bestd = std::min(bestd, dist);
        if (dist < HIT_R && b.z > -0.55) {
            Vec2 nrm = normalize(-d, s.dir);  // ball -> foe
            double vr = dot(b.v - foe.vel, nrm);
            if (vr > 2.0) {
                s.hit = true;
                s.v_rel = vr;
                s.ticks = t + 1;
                double align = dot(nrm, fvoid);
                s.lethal = vr >= SLIP_VR;
                double sc = 0.0;
                sc += s.lethal ? 60.0 : 0.0;
                sc += 4.0 * vr;
                sc += 34.0 * clampd(align, 0.0, 1.0) * clampd((2.6 - fmargin) / 2.0, 0.0, 1.0);
                sc += 10.0 * clampd((40.0 - foe.hp) / 40.0, 0.0, 1.0);
                sc -= 1.5 * t;
                if (foe.slipping) sc -= 15.0;
                s.score = sc;
                return s;
            }
        }
    }
    s.score = -40.0 - bestd;  // miss: prefer passes that come close
    return s;
}

Vec2 pick_desired(const Obs& v, const PlayerState& me, int foe_i, Vec2 goal) {
    Vec2 want = normalize(goal - me.pos, {0.0, 0.0});
    // Stay well clear of every edge: being 1 m from a cliff is a death sentence after one hit.
    double mm = margin(v, me.pos);
    if (mm < 3.0) {
        Vec2 inward{0.0, 0.0};
        for (int i = 0; i < 16; ++i) {
            double a = TAU * i / 16.0;
            Vec2 d{std::cos(a), std::sin(a)};
            double m2 = margin(v, me.pos + d * 1.5);
            inward += d * clampd((m2 - mm) * 0.8, 0.0, 1.5);
        }
        want += normalize(inward, {0.0, 0.0}) * ((3.0 - mm) * 0.35);
    }
    (void)foe_i;
    // Dodge incoming enemy hammers.
    for (const auto& p : v.players) {
        if (!p.alive || p.seat == me.seat || p.team == me.team) continue;
        if (p.embed_state != "air") continue;
        Vec2 bp = p.ball_pos, bv = p.ball_vel;
        double best_d = 1e9;
        Vec2 best_rel{0.0, 0.0};
        for (int t = 0; t < 14; ++t) {
            bv = bv * (1.0 - 0.25 * DT);
            bp += bv * DT;
            Vec2 rel = me.pos - bp;
            double d = length(rel);
            if (d < best_d) {
                best_d = d;
                best_rel = rel;
            }
        }
        if (best_d < 3.2 && length(p.ball_vel) > 3.5) {
            Vec2 side = normalize(best_rel, {1.0, 0.0});
            want += side * (3.2 - best_d) * 1.8;
        }
    }
    return normalize(want, {0.0, 0.0});
}

Action decide(const Obs& v, const Rules& /*r*/) {
    Action a;
    if (v.me < 0) return a;
    const PlayerState& me = v.players[v.me];
    if (!me.alive) return a;
    const double bdist = length(me.ball_pos - me.pos);

    // ---- 0. Ball embedded: brace, crank it out, keep clear of walls.
    if (me.embed_state != "air") {
        Vec2 to_ball = me.ball_pos - me.pos;
        double bd0 = length(to_ball);
        double st = 0.95;
        if (bd0 > 4.6) {
            MovePick m = pick_dir(v, me, normalize(to_ball), st, {0, 0}, 0.0, 0);
            a.move_x = m.dir.x;
            a.move_y = m.dir.y;
            a.stance = st;
            a.reel_power = 0.55;
            return a;
        }
        Vec2 safe = normalize(me.pos - me.ball_pos, {0.0, 0.0});
        MovePick m = pick_dir(v, me, safe * 0.6, st, {0, 0}, 0.0, 0);
        a.move_x = m.dir.x * 0.5;
        a.move_y = m.dir.y * 0.5;
        a.stance = st;
        a.reel_power = 1.0;
        return a;
    }

    int foe_i = -1;
    double foe_d = 1e9;
    for (int i = 0; i < static_cast<int>(v.players.size()); ++i) {
        const PlayerState& p = v.players[i];
        if (!p.alive || p.seat == me.seat || p.team == me.team) continue;
        double d = length(p.pos - me.pos);
        if (d < foe_d) {
            foe_d = d;
            foe_i = i;
        }
    }

    // ---- 1. Ball hanging over the void: brace, step back, haul it up.
    if (me.ball_z < -0.06) {
        Vec2 away = normalize(me.pos - me.ball_pos, normalize(-me.pos, {1.0, 0.0}));
        MovePick m = pick_dir(v, me, away * 1.0, 1.0, {0, 0}, 0.0, 0);
        a.move_x = m.dir.x;
        a.move_y = m.dir.y;
        a.stance = 1.0;
        // 0.15 is just above the 0.1 lift threshold: it raises the hammer without hauling us
        // towards the void as hard as a 0.45 reel would.
        a.reel_power = (me.stamina > 8.0) ? 0.15 : 0.0;
        return a;
    }

    // ---- 2. Threats: how close an enemy hammer gets in the next 14 ticks.
    double worst_threat = 1e9;
    Vec2 threat_dir{0.0, 0.0};
    for (const auto& p : v.players) {
        if (!p.alive || p.seat == me.seat || p.team == me.team) continue;
        if (p.embed_state != "air") continue;
        Vec2 bp = p.ball_pos, bv = p.ball_vel;
        for (int t = 0; t < 14; ++t) {
            bv = bv * (1.0 - 0.25 * DT);
            bp += bv * DT;
            Vec2 rel = me.pos - bp;
            double d = length(rel);
            if (d < worst_threat) {
                worst_threat = d;
                threat_dir = normalize(rel, {1.0, 0.0});
            }
        }
    }
    bool danger = worst_threat < 3.0;

    // ---- 3. Shot selection: only lethal, well-aligned hammers.
    Shot best;
    if (foe_i >= 0 && me.stamina > 12.0 && bdist < 5.0 && !me.slipping) {
        for (int i = 0; i < static_cast<int>(v.players.size()); ++i) {
            const PlayerState& foe = v.players[i];
            if (!foe.alive || foe.seat == me.seat || foe.team == me.team) continue;
            double d = length(foe.pos - me.pos);
            if (d > 6.4) continue;
            double fm = margin(v, foe.pos);
            Vec2 fvoid = void_dir(v, foe.pos);
            for (double power : {1.0}) {
                for (int burst : {3, 4, 5, 6}) {
                    Vec2 lead = foe.pos + foe.vel * (0.05 * (burst + 3)) * 0.75;
                    Shot sh = try_shot(v, me, foe, lead, power, burst, fvoid, fm);
                    if (sh.score > best.score) {
                        best = sh;
                    }
                }
            }
        }
    }

    // ---- 4. Goal: stand on the safe side of the target so the push points at the void.
    Vec2 goal{0.0, 0.0};
    if (foe_i >= 0) {
        const PlayerState& foe = v.players[foe_i];
        Vec2 fvoid = void_dir(v, foe.pos);
        Vec2 ideal = foe.pos - fvoid * 3.4;
        goal = ideal;
    }
    double myr = length(me.pos);
    if (myr > v.arena_radius * 0.62) goal = goal * 0.5 + normalize(-me.pos, {1.0, 0.0}) * 3.0;
    if (length(goal) > v.arena_radius - 1.5) goal = normalize(goal, {1.0, 0.0}) * (v.arena_radius - 1.5);

    double stance_target;
    if (danger) stance_target = 1.0;
    else if (foe_d < 6.6) stance_target = 1.0;
    else if (foe_d < 9.5) stance_target = 0.72;
    else stance_target = 0.30;

    Vec2 desired = pick_desired(v, me, foe_i, goal);
    if (danger && obstacle_clearance(v, me.pos) < 1.8) {
        Vec2 away{0.0, 0.0};
        for (const auto& pil : v.pillars) {
            Vec2 q{me.pos.x - pil.x, me.pos.y - pil.y};
            double dd = length(q) - pil.r;
            if (dd < 1.8) away += normalize(q, {1.0, 0.0}) * (1.8 - dd);
        }
        for (const auto& w : v.walls) {
            Vec2 c = closest_on_segment(me.pos, {w.x1, w.y1}, {w.x2, w.y2});
            Vec2 q = me.pos - c;
            double dd = length(q) - w.r;
            if (dd < 1.8) away += normalize(q, {1.0, 0.0}) * (1.8 - dd);
        }
        desired = normalize(desired + normalize(away, {0.0, 0.0}) * 2.0, desired);
    }

    Vec2 push{0.0, 0.0};
    double push_power = 0.0;
    int push_ticks = 0;
    bool fire = false;
    bool reel = false;

    if (best.hit && best.lethal) {
        fire = true;
        push = best.dir * -1.0;
        push_power = best.power;
        push_ticks = std::min(best.ticks, 4);
        stance_target = 1.0;
    } else if (bdist > 2.9 && !me.slipping) {
        Vec2 to_ball = normalize(me.ball_pos - me.pos, {1.0, 0.0});
        double dm = margin(v, me.pos + to_ball * 2.0);
        if (dm > 0.2 && (bdist > 5.0 || dot(to_ball, desired) > -0.25)) {
            reel = true;
            stance_target = 1.0;
        }
    }

    MovePick pick = pick_dir(v, me, desired, stance_target, push, push_power, push_ticks);
    if (fire && pick.min_margin < 0.35) {
        fire = false;
        pick = pick_dir(v, me, desired, stance_target, {0, 0}, 0.0, 0);
    }
    a.move_x = pick.dir.x;
    a.move_y = pick.dir.y;
    a.stance = stance_target;
    if (fire) {
        a.whip_x = best.dir.x;
        a.whip_y = best.dir.y;
        a.whip_power = best.power;
    }
    if (reel) a.reel_power = 0.38;
    return a;
}

}  // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    Rules rules;
    std::string line;
    while (std::getline(std::cin, line)) {
        if (line.empty()) continue;
        chain_json::Value msg = chain_json::parse(line);
        std::string t = msg.get_string("t");
        if (t == "init") {
            if (const auto* rv = msg.find("rules"); rv && rv->is_object() && !rv->obj_val.empty())
                rules = Rules::from_json(*rv);
            chain_json::Value::Object r;
            r["t"] = chain_json::Value::make_string("ready");
            r["proto"] = chain_json::Value::make_string("aae-step-1");
            std::cout << chain_json::dump(chain_json::Value::make_object(std::move(r))) << '\n' << std::flush;
        } else if (t == "obs") {
            int64_t turn = msg.get_int("turn", 0);
            Action act;
            if (const auto* obs = msg.find("obs"); obs && obs->is_object()) {
                Obs v = parse_obs(*obs);
                act = decide(v, rules);
            }
            chain_json::Value::Object r;
            r["t"] = chain_json::Value::make_string("act");
            r["proto"] = chain_json::Value::make_string("aae-step-1");
            r["turn"] = chain_json::Value::make_int(turn);
            r["act"] = act.to_json();
            std::cout << chain_json::dump(chain_json::Value::make_object(std::move(r))) << '\n' << std::flush;
        } else if (t == "end") {
            break;
        }
    }
    return 0;
}
