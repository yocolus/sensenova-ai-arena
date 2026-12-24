// AI Chain Arena submission bot (C++17, protocol aae-step-1).
//
// Plan: the arena centre is the only place that never becomes a cliff, and a hammer hit
// throws the victim outward at ~1.1 * closing speed (a slipped victim slides >10 m), so
// every fight is won by standing inside your opponent and swinging outward.
//   * hold a point near the centre, on the far side of the nearest foe;
//   * keep the hammer loaded behind us (short reel), then whip it through the target;
//   * brace + walk inland whenever a rim, pit or incoming hammer threatens us.
// All geometry comes from the live observation; nothing is map-specific.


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

constexpr double kPi = 3.14159265358979323846;

struct Obs {
    int seat = 0;
    int tick = 0;
    double arena_radius = 14.0;
    std::vector<Platform> platforms;
    std::vector<Platform> pits;
    std::vector<Pillar> pillars;
    std::vector<Wall> walls;
    std::vector<PlayerState> players;
};

Obs parse_obs(const chain_json::Value& o) {
    Obs v;
    v.seat = static_cast<int>(o.get_int("seat", 0));
    v.tick = static_cast<int>(o.get_int("tick", 0));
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
            if (p.is_object()) v.pillars.push_back({p.get_number("x"), p.get_number("y"), p.get_number("r", 1.0)});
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
                            wp.arr_val[1].is_number()) {
                            pl.chain_wrap.push_back({wp.arr_val[0].num_val, wp.arr_val[1].num_val});
                        }
                    }
                }
                break;
            }
        }
    }
    return v;
}

bool in_pit(const Obs& v, const Vec2& p) {
    for (const auto& h : v.pits)
        if (platform_signed_dist(h, p) >= 0.0) return true;
    return false;
}

bool on_ground(const Obs& v, const Vec2& p) {
    if (len2(p) > v.arena_radius * v.arena_radius) return false;
    if (!v.platforms.empty()) {
        bool on_island = false;
        for (const auto& pf : v.platforms) {
            if (!point_on_platform(p, pf)) continue;
            if (pf.role == "bridge") return true;
            if (pf.role == "island") on_island = true;
        }
        return on_island && !in_pit(v, p);
    }
    return !in_pit(v, p);
}

double ground_margin(const Obs& v, const Vec2& p) {
    double m_outer = v.arena_radius - length(p);
    double m_pit = 1e9;
    for (const auto& h : v.pits) m_pit = std::min(m_pit, -platform_signed_dist(h, p));
    if (!v.platforms.empty()) {
        double m_island = -1e9;
        double m_bridge = -1e9;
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

double obstacle_clear(const Obs& v, const Vec2& p) {
    double best = 1e9;
    for (const auto& pil : v.pillars) best = std::min(best, length(p - Vec2{pil.x, pil.y}) - pil.r);
    for (const auto& w : v.walls) {
        Vec2 q = closest_on_segment(p, {w.x1, w.y1}, {w.x2, w.y2});
        best = std::min(best, length(p - q) - w.r);
    }
    return best;
}

bool seg_blocked(const Obs& v, const Vec2& a, const Vec2& b, double pad) {
    for (const auto& pil : v.pillars) {
        Vec2 c{pil.x, pil.y};
        double d = length(c - closest_on_segment(c, a, b));
        if (d < pil.r + pad) return true;
    }
    for (const auto& w : v.walls) {
        double d = segment_segment_dist(a, b, {w.x1, w.y1}, {w.x2, w.y2});
        if (d < w.r + pad) return true;
    }
    return false;
}

Vec2 g_last_dir{0.0, 0.0};

const PlayerState* find_seat(const Obs& v, int seat) {
    for (const auto& p : v.players)
        if (p.seat == seat) return &p;
    return nullptr;
}

// Greedy local planner: roll a candidate heading forward and score where it lands.
Vec2 safe_move(const Obs& v, const Rules& R, const PlayerState& me, const Vec2& goal, double stance, int ticks) {
    Vec2 d0 = normalize(goal - me.pos, {0.0, 0.0});
    if (len2(d0) < 1e-9) return {0.0, 0.0};
    const double dt = 1.0 / std::max(1, R.tick_hz);
    double accel = lerp(R.move_accel_light, R.move_accel_braced, stance);
    double drag = lerp(R.ground_drag_light, R.ground_drag_braced, stance);
    Vec2 best = d0;
    double best_sc = -1e18;
    for (int i = 0; i < 32; ++i) {
        double ang = kPi * (static_cast<double>(i) / 16.0);
        Vec2 c{std::cos(ang), std::sin(ang)};
        Vec2 p = me.pos;
        Vec2 vel = me.vel;
        double worst = 1e9;
        for (int k = 0; k < ticks; ++k) {
            vel += c * (accel * dt);
            vel = vel * std::max(0.0, 1.0 - drag * dt);
            p += vel * dt;
            double m = ground_margin(v, p);
            if (obstacle_clear(v, p) < R.player_radius * 0.55) m -= 1.5;
            worst = std::min(worst, m);
        }
        double sc = -length(p - goal) + 3.0 * std::min(worst, 1.0) + 0.30 * dot(c, d0) + 0.20 * dot(c, g_last_dir);
        if (sc > best_sc) {
            best_sc = sc;
            best = c;
        }
    }
    return best;
}

// Steer the hammer onto `aim` at a target closing speed (pure pursuit + lead).
void guide(const Rules& R, const PlayerState& me, const Vec2& aim, double speed, double min_power, Vec2& out_dir,
           double& out_power) {
    Vec2 rel = aim - me.ball_pos;
    double dist = length(rel);
    Vec2 vdes = normalize(rel, {1.0, 0.0}) * speed;
    Vec2 dv = vdes - me.ball_vel;
    Vec2 dir = normalize(dv, normalize(rel, {1.0, 0.0}));
    double dt = 1.0 / std::max(1, R.tick_hz);
    double dv_per_power = R.whip_max_impulse * dt / std::max(0.1, R.ball_mass + 0.5 * R.chain_mass);
    double p = clamp_val(length(dv) / (1.6 * dv_per_power), 0.0, 1.0);
    if (dist < 0.9) min_power = 0.0;  // settled on the aim point: stop burning stamina
    // A hammer already hanging at the chain limit cannot be pushed any further out.
    double bd = length(me.ball_pos - me.pos);
    if (bd > R.chain_length - 0.35 && dot(dir, normalize(me.ball_pos - me.pos, {1.0, 0.0})) > 0.55) {
        out_dir = {0.0, 0.0};
        out_power = 0.0;
        return;
    }
    out_dir = dir;
    out_power = clamp_val(std::max(p, min_power), 0.0, 1.0);
}

Action decide(const Obs& v, const Rules& R) {
    Action a;
    const PlayerState* me = find_seat(v, v.seat);
    if (!me || !me->alive) return a;

    // ---- 1. Hammer stuck: brace and pull it out. ----------------------------------------
    if (me->embed_state != "air") {
        a.stance = 1.0;
        a.reel_power = me->slipping ? 0.0 : 1.0;
        return a;
    }

    // ---- 2. Hammer hanging under the deck: brace, walk inland, haul it back up. ---------
    if ((me->ball_z < -0.15 && !on_ground(v, me->ball_pos)) || me->ball_z < -0.30) {
        Vec2 away = normalize(me->pos - me->ball_pos, normalize(-me->pos));
        Vec2 mv = safe_move(v, R, *me, me->pos + away * 2.5, 1.0, 8);
        a.move_x = mv.x;
        a.move_y = mv.y;
        a.stance = 1.0;
        a.reel_power = me->slipping ? 0.0 : 0.34;
        return a;
    }

    // ---- 3. Threat / target picture ------------------------------------------------------
    const PlayerState* nearest = nullptr;
    double nearest_d = 1e9;
    const PlayerState* target = nullptr;
    double target_pri = 1e9;
    double target_d = 1e9;
    for (const auto& p : v.players) {
        if (p.seat == me->seat || !p.alive || p.team == me->team) continue;
        double d = length(p.pos - me->pos);
        if (d < nearest_d) {
            nearest_d = d;
            nearest = &p;
        }
        if (d > 9.5) continue;
        double fm = ground_margin(v, p.pos);
        // Prefer foes that stand near a rim (one solid hit finishes them) and close ones.
        double pri = d - 2.6 * clamp_val(1.4 - fm, 0.0, 1.4);
        if (pri < target_pri) {
            target_pri = pri;
            target = &p;
            target_d = d;
        }
    }

    double shrink = 0.0;
    if (R.sudden_death_tick > 0 && v.tick >= R.sudden_death_tick)
        shrink = R.sudden_death_rate_per_sec;
    else if (v.tick >= R.shrink_start_tick)
        shrink = R.shrink_rate_per_sec;
    double need_margin = shrink * 0.5 + 0.45;

    Vec2 p_pred = me->pos + me->vel * 0.30;
    double m_now = ground_margin(v, me->pos);
    bool edge_danger = (m_now < need_margin) || (ground_margin(v, p_pred) < need_margin * 0.75);

    // ---- 4. Dodge incoming hammers -------------------------------------------------------
    Vec2 dodge{0.0, 0.0};
    double dodge_urg = 0.0;
    Vec2 threat_bpos{0.0, 0.0};
    Vec2 threat_bvel{0.0, 0.0};
    double threat_tti = 1e9;
    for (const auto& p : v.players) {
        if (!p.alive || p.seat == me->seat || p.team == me->team) continue;
        if (p.embed_state != "air" || p.ball_z < -0.6) continue;
        Vec2 rel = me->pos - p.ball_pos;
        double d = length(rel);
        if (d > 6.0 || d < 1e-6) continue;
        double closing = dot(p.ball_vel - me->vel, rel / d);
        if (closing < 6.0) continue;
        double tti = d / closing;
        if (tti > 0.38) continue;
        Vec2 n = rel / d;
        Vec2 perp{-n.y, n.x};
        if (ground_margin(v, me->pos + perp * 1.5) < ground_margin(v, me->pos - perp * 1.5)) perp = -perp;
        if (dodge_urg < 1.0 - tti / 0.50) {
            dodge = perp;
            dodge_urg = 1.0 - tti / 0.50;
        }
        if (tti < threat_tti) {
            threat_tti = tti;
            threat_bpos = p.ball_pos;
            threat_bvel = p.ball_vel;
        }
    }

    // ---- 5. Standing point: hug the centre, offset away from the nearest foe -------------
    Vec2 want{0.0, 0.0};
    double stance_target = 0.40;
    Vec2 whip_dir{0.0, 0.0};
    double whip_pow = 0.0;

    Vec2 home{0.0, 0.0};
    double home_r = std::min(1.4, v.arena_radius * 0.22);
    if (nearest && nearest_d < 2.8) home = -normalize(nearest->pos, {1.0, 0.0}) * home_r;
    if (edge_danger) {
        want = normalize(-me->pos, {1.0, 0.0});
        stance_target = 1.0;
    } else {
        Vec2 err = home - me->pos;
        if (length(err) > 0.6) {
            want = normalize(err);
            stance_target = 0.35;
        } else {
            Vec2 u = normalize(me->pos, {1.0, 0.0});
            Vec2 tang{-u.y, u.x};
            if (ground_margin(v, me->pos + tang * 2.0) < ground_margin(v, me->pos - tang * 2.0)) tang = -tang;
            want = tang * 0.8;
            stance_target = 0.45;
        }
    }

    // ---- 6. Hammer: keep it short, swing it through the target, reel it back ------------
    Vec2 fwd = target ? normalize(target->pos - me->pos, {1.0, 0.0})
                      : (nearest ? normalize(nearest->pos - me->pos, {1.0, 0.0}) : normalize(-me->pos, {1.0, 0.0}));
    double ball_d = length(me->ball_pos - me->pos);
    double ball_fwd = dot(me->ball_pos - me->pos, fwd);
    bool ball_low = me->ball_z <= 0.08 && on_ground(v, me->ball_pos);
    bool can_attack = me->stamina > 24.0 || (me->stamina > 6.0 && target_d < 4.5);
    bool in_reach = target && target_d < 7.4 && !edge_danger && can_attack;
    bool strike = in_reach && ball_fwd < target_d - 0.3;

    Vec2 aim{0.0, 0.0};
    double speed = 0.0;
    double floor_p = 0.0;
    bool have_aim = false;

    if (strike) {
        double t = clamp_val(target_d / 22.0, 0.05, 0.28);
        aim = target->pos + target->vel * t;
        if (seg_blocked(v, me->ball_pos, aim, R.ball_radius * 0.85)) {
            bool found = false;
            for (int k = 1; k <= 6 && !found; ++k) {
                double sgn = (k % 2) ? 1.0 : -1.0;
                double ang = sgn * 0.20 * static_cast<double>((k + 1) / 2);
                Vec2 c{std::cos(ang), std::sin(ang)};
                Vec2 rot{aim.x * c.x - aim.y * c.y, aim.x * c.y + aim.y * c.x};
                Vec2 alt = target->pos + rot * 0.75;
                if (!seg_blocked(v, me->ball_pos, alt, R.ball_radius * 0.85)) {
                    aim = alt;
                    found = true;
                }
            }
        }
        double remain = length(aim - me->ball_pos);
        speed = clamp_val(12.0 + 3.0 * remain, 16.0, 27.0);
        floor_p = (remain > 1.4) ? 0.85 : 0.15;
        stance_target = 0.80;
        have_aim = true;
    } else if (in_reach) {
        // Hammer already flew past them: reel it back for the next swing.
        if (me->stamina > 16.0 && !me->slipping) {
            a.reel_power = (ball_d > 1.5) ? 0.65 : 0.0;
            stance_target = 0.85;
        }
    } else if (ball_d > 1.9 || (ball_low && ball_d > 1.5)) {
        // Idle: tuck the hammer back in so the next swing has a full runway.
        if (!me->slipping && me->stamina > 10.0) {
            a.reel_power = (ball_d > 1.5) ? 0.55 : 0.0;
            stance_target = std::max(stance_target, 0.65);
        }
        if (ball_low && ball_d > 1.9) {
            guide(R, *me, me->pos + fwd * 1.4, 8.0, 0.35, whip_dir, whip_pow);
            have_aim = false;
        }
    }
    // Last-ditch block: throw our own hammer into the incoming one (an elastic clash cancels it).
    if (threat_tti < 0.34 && me->stamina > 5.0) {
        aim = threat_bpos + threat_bvel * (threat_tti * 0.55);
        speed = 20.0;
        floor_p = 0.70;
        stance_target = 0.85;
        have_aim = true;
    }
    if (have_aim) guide(R, *me, aim, speed, floor_p, whip_dir, whip_pow);

    // ---- 7. Movement ---------------------------------------------------------------------
    if (dodge_urg > 0.0 && !edge_danger) {
        want = normalize(dodge * 1.0 + want * 0.10);
        stance_target = 0.12;
    }
    Vec2 mv = safe_move(v, R, *me, me->pos + normalize(want, {0.0, 0.0}) * 2.5, stance_target, 10);
    g_last_dir = mv;
    a.move_x = mv.x;
    a.move_y = mv.y;
    a.stance = clamp_val(stance_target, 0.0, 1.0);

    if (whip_pow > 0.01 && len2(whip_dir) > 1e-6) {
        // The recoil pushes us opposite the swing: never let it shove us off the deck.
        Vec2 recoil = -normalize(whip_dir, {1.0, 0.0}) * 0.60;
        if (ground_margin(v, me->pos + recoil) < 0.40) whip_pow = std::min(whip_pow, 0.30);
        a.whip_x = whip_dir.x;
        a.whip_y = whip_dir.y;
        a.whip_power = whip_pow;
    }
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
                Obs po = parse_obs(*obs);
#ifdef BOT_DEBUG
                std::cerr << "turn=" << turn << " seat=" << po.seat << " n=" << po.players.size();
                for (const auto& q : po.players) std::cerr << " [s" << q.seat << (q.alive ? "A" : "D") << "]";
                std::cerr << "\n";
#endif
                act = decide(po, rules);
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
