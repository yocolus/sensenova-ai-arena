// commander.cpp —— 《纸上谈兵》指挥程序
// 只使用标准 C++17 与 commander/commander.hpp
#include "commander.hpp"
#include <map>
#include <string>
#include <vector>
#include <cmath>

static float D2(float ax, float az, float bx, float bz) { float dx = ax - bx, dz = az - bz; return dx * dx + dz * dz; }

// 友军挡箭：线段 (x,z)->(tx,tz) 上是否有自己人挡着
static bool blocked(Game& g, float x, float z, float tx, float tz, float pad) {
    float dx = tx - x, dz = tz - z, L = std::sqrt(dx * dx + dz * dz);
    if (L < 1e-3f) return false;
    dx /= L; dz /= L;
    for (auto& f : g.units) {
        if (!f.alive || !f.mine) continue;
        if (f.kind == 弓手 || f.kind == 投石车) continue;
        float rx = f.x - x, rz = f.z - z, t = rx * dx + rz * dz;
        if (t <= 0.5f || t >= L - 0.3f) continue;
        float px = rx - dx * t, pz = rz - dz * t;
        if (px * px + pz * pz < pad * pad) return true;
    }
    // 别往自己军旗上射
    for (auto& p : g.props) {
        if (p.type != "flag" || !p.alive || p.team != g.team) continue;
        float rx = p.x - x, rz = p.z - z, t = rx * dx + rz * dz;
        if (t <= 0.5f || t >= L + 1.0f) continue;
        float px = rx - dx * t, pz = rz - dz * t;
        if (px * px + pz * pz < 2.0f * 2.0f) return true;
    }
    return false;
}

// 弓手/投石车选靶：优先能补刀的（血少），其次近
static Unit* pick_weak(Game& g, float x, float z, float range) {
    Unit* b = nullptr; float bs = 1e18f;
    for (auto& u : g.units) {
        if (!u.alive || u.mine) continue;
        float d = std::sqrt(D2(x, z, u.x, u.z));
        if (d > range) continue;
        if (blocked(g, x, z, u.x, u.z, 0.30f)) continue;
        bool near_keg = false;
        for (auto& p : g.props) if (p.type == "keg" && p.alive && D2(p.x, p.z, u.x, u.z) < 16.0f) { near_keg = true; break; }
        if (near_keg) continue;
        float s = u.hp * 2.0f + d * 1.0f;
        if (s < bs) { bs = s; b = &u; }
    }
    return b;
}

static Unit* nearest_enemy_to(Game& g, float x, float z, float maxd) {
    return g.nearest_enemy(x, z, maxd);
}

static int g_enemy_n = 0;

// 近战：离得近就打，否则守；enemy 很少时全场追击
static void melee_ai(Game& g, Unit* u, float engage_r, bool chase_all) {
    float r = chase_all ? 1e9f : engage_r;
    Unit* e = g.nearest_enemy(u->x, u->z, r);
    if (e) { g.attack(u->id, e->id); }
    else { if (u->order != 原地守) g.hold(u->id); }
}

static void archer_ai(Game& g, Unit* u, float range) {
    Unit* t = pick_weak(g, u->x, u->z, range);
    if (!t) t = g.nearest_enemy(u->x, u->z, range + 6.0f);
    if (t) { if (u->order != 打 || u->target != t->id) g.attack(u->id, t->id); }
    else if (u->order != 原地守) g.hold(u->id);
}

// ---------------- 各关
static void lvl1(Game& g) {
    bool chase = g_enemy_n <= 5;
    for (auto* u : g.mine()) {
        if (u->kind == 弓手) {
            if (chase) archer_ai(g, u, 27.0f);
            else if (u->order != 原地守) g.hold(u->id);
        } else if (u->kind == 投石车) { Unit* e = pick_weak(g, u->x, u->z, 45.0f); if (e) g.attack(u->id, e->id); }
        else {
            if (chase) melee_ai(g, u, 1e9f, true);
            else if (u->order != 原地守) g.hold(u->id);
        }
    }
}

static void lvl2(Game& g) {
    bool chase = g_enemy_n <= 6;
    for (auto* u : g.mine()) {
        if (u->tag == "keg") {
            int oncnt = 0;
            for (auto& e : g.units) if (e.alive && !e.mine && e.z >= 22.0f && e.z <= 37.0f) oncnt++;
            if (oncnt < 22 && g.time < 14.0f) continue;
            Prop* best = nullptr; float bd = 1e9f;
            for (auto& p : g.props) if (p.type == "keg" && p.alive && !p.triggered) {
                float d = D2(u->x, u->z, p.x, p.z);
                if (d < bd) { bd = d; best = &p; }
            }
            if (best) g.attack(u->id, best->id);
            continue;
        }
        if (u->kind == 弓手) archer_ai(g, u, 27.0f);
        else melee_ai(g, u, 9.0f, chase);
    }
}

static void lvl3(Game& g) {
    // 盾卫顶箭、走西侧碎石坡上高台
    for (auto* u : g.mine()) {
        if (u->kind == 弓手) { archer_ai(g, u, 27.0f); continue; }
        Unit* e = g.nearest_enemy(u->x, u->z, 9.0f);
        if (e) { g.attack(u->id, e->id); continue; }
        if (u->tag == "east") {
            if (u->z < 32.0f) g.move(u->id, 28.0f, 33.0f);
            else {
                Unit* cat = nullptr; float cd = 1e9f;
                for (auto& e : g.units) if (e.alive && !e.mine && e.kind == 投石车) {
                    float d = D2(u->x, u->z, e.x, e.z); if (d < cd) { cd = d; cat = &e; }
                }
                if (cat) { g.attack(u->id, cat->id); continue; }
                Unit* t = g.nearest_enemy(u->x, u->z, 1e9f); if (t) g.attack(u->id, t->id);
            }
            continue;
        }
        if (u->kind == 大锤) {
            int arch = 0;
            for (auto& e : g.units) if (e.alive && !e.mine && e.kind == 弓手) arch++;
            if (arch > 0) { if (u->order != 原地守) g.hold(u->id); continue; }
        }
        if (u->kind == 骑兵) {
            if (u->z < 36.0f) { g.move(u->id, 0.0f, 36.0f); continue; }
            Unit* t2 = g.nearest_enemy(u->x, u->z, 1e9f); if (t2) g.attack(u->id, t2->id);
            continue;
        }
        if (u->z < 32.0f) g.move(u->id, -27.0f, 33.0f);
        else {
            Unit* cat = nullptr; float cd = 1e9f;
            for (auto& e : g.units) if (e.alive && !e.mine && e.kind == 投石车) {
                float d = D2(u->x, u->z, e.x, e.z); if (d < cd) { cd = d; cat = &e; }
            }
            if (cat) { g.attack(u->id, cat->id); continue; }
            Unit* t = g.nearest_enemy(u->x, u->z, 1e9f); if (t) g.attack(u->id, t->id);
        }
    }
}

static void lvl4(Game& g) {
    for (auto* u : g.mine()) {
        if (u->kind == 主帅) {
            Unit* e = g.nearest_enemy(u->x, u->z, 9.0f);
            if (e) {
                float bx = 0, bz = 0, bs = -1;
                for (int k = 0; k < 6; k++) {
                    float cx = (k % 2) ? 3.5f : -3.5f;
                    float cz = (k < 2) ? 0.5f : ((k < 4) ? 5.0f : 9.5f);
                    float d = std::sqrt(D2(cx, cz, e->x, e->z));
                    if (d > bs) { bs = d; bx = cx; bz = cz; }
                }
                g.move(u->id, bx, bz);
            } else g.move(u->id, 3.5f, 0.5f);
            continue;
        }
        if (u->kind == 大锤 || u->tag == "hm") {
            Prop* best = nullptr; float bd = 1e9f;
            for (auto& p : g.props) {
                if (p.type != "snowball" || !p.alive || p.triggered) continue;
                float d = D2(u->x, u->z, p.x, p.z);
                if (d < bd) { bd = d; best = &p; }
            }
            if (best && bd < 250.0f) { g.push(u->id, best->id); continue; }
            // 雪球都放完了：等谷里清干净再去崖顶清弓手
            int valley = 0;
            for (auto& e : g.units) if (e.alive && !e.mine && e.z < 48.0f) valley++;
            if (valley == 0) {
                Unit* ce = nullptr; float cd = 1e9f;
                for (auto& e : g.units) if (e.alive && !e.mine) {
                    float d = D2(u->x, u->z, e.x, e.z); if (d < cd) { cd = d; ce = &e; }
                }
                if (ce) { g.attack(u->id, ce->id); continue; }
            } else {
                g.move(u->id, u->x > 0 ? 8.0f : -8.0f, 18.0f);
                continue;
            }
        }
        if (u->tag == "cl") {
            int valley = 0;
            for (auto& e : g.units) if (e.alive && !e.mine && e.z < 48.0f) valley++;
            if (valley == 0) {
                Unit* ce = nullptr; float cd = 1e9f;
                for (auto& e : g.units) if (e.alive && !e.mine) {
                    float d = D2(u->x, u->z, e.x, e.z); if (d < cd) { cd = d; ce = &e; }
                }
                if (ce) { g.attack(u->id, ce->id); continue; }
            }
            if (u->order != 原地守) g.hold(u->id);
            continue;
        }
        if (u->kind == 弓手) { archer_ai(g, u, 27.0f); continue; }
        Unit* e = g.nearest_enemy(u->x, u->z, 10.0f);
        if (e) { g.attack(u->id, e->id); continue; }
        Prop* bar = nullptr; float bd = 1e9f;
        for (auto& p : g.props) {
            if (p.type != "barrier" || !p.alive) continue;
            float d = D2(u->x, u->z, p.x, p.z);
            if (d < bd) { bd = d; bar = &p; }
        }
        if (bar && bd < 30.0f) { g.attack(u->id, bar->id); continue; }
        g.move(u->id, u->x, u->z + 8.0f);
    }
}

static void lvl5(Game& g) {
    Unit* boss = nullptr;
    for (auto& u : g.units) if (u.alive && !u.mine && u.kind == 镇山兽) boss = &u;
    BossInfo* bi = g.bosses.empty() ? nullptr : &g.bosses[0];
    bool go = g.time >= 7.2f || (bi && bi->state == 晕);
    for (auto* u : g.mine()) {
        if (!go) { if (u->order != 原地守) g.hold(u->id); continue; }
        Unit* e = g.nearest_enemy(u->x, u->z, 4.5f);
        if (e && e->kind != 镇山兽) { g.attack(u->id, e->id); continue; }
        if (boss) { if (u->order != 打 || u->target != boss->id) g.attack(u->id, boss->id); }
        else archer_ai(g, u, 27.0f);
    }
}

void on_start(Game& g) {}

void on_tick(Game& g) {
    g_enemy_n = (int)g.enemies().size();
    if (g.mode == "level") {
        if (g.map.find("第1关") != std::string::npos) lvl1(g);
        else if (g.map.find("第2关") != std::string::npos) lvl2(g);
        else if (g.map.find("第3关") != std::string::npos) lvl3(g);
        else if (g.map.find("第4关") != std::string::npos) lvl4(g);
        else if (g.map.find("第5关") != std::string::npos) lvl5(g);
    } else if (g.mode == "duel") {
        bool rush = g.time > 55.0f;
        for (auto* u : g.mine()) {
            if (rush && !g.in_score_zone(u->x, u->z)) {
                g.move(u->id, 0.0f + (u->x > 0 ? -3.0f : 3.0f), 27.0f);
                continue;
            }
            if (u->kind == 弓手) archer_ai(g, u, 27.0f);
            else melee_ai(g, u, 30.0f, true);
        }
    } else if (g.mode == "melee") {
        // 涨潮沙洲：抢中间高地
        for (auto* u : g.mine()) {
            float r = std::sqrt(D2(u->x, u->z, 0.0f, 26.0f));
            if (u->kind == 弓手) {
                if (r < 9.0f) archer_ai(g, u, 27.0f);
                else g.move(u->id, u->x * 0.3f, 24.0f);
            } else {
                Unit* e = g.nearest_enemy(u->x, u->z, 4.0f);
                if (e) g.attack(u->id, e->id);
                else if (r > 8.0f) g.move(u->id, u->x * 0.3f, 24.0f);
                else if (u->order != 原地守) g.hold(u->id);
            }
        }
    }
}
