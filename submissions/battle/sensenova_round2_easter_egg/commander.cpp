// commander.cpp —— 《纸上谈兵》指挥程序（全部场次共用）
// 只用标准 C++17 与 commander.hpp，不含任何平台专有头文件。
#include "commander.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <string>
#include <vector>

namespace {

struct Mem {
    int retreat_until = 0;   // 骑兵撤退到第几回合
    int next_move = 0;       // 允许下次改走位的回合
};
std::map<int, Mem> mem;

bool bridge_shot = false;
int keg_id = -1;
int boss_charge_seen = 0;

inline float d2(float ax, float az, float bx, float bz) {
    const float dx = ax - bx, dz = az - bz;
    return dx * dx + dz * dz;
}
inline float dist(float ax, float az, float bx, float bz) { return std::sqrt(d2(ax, az, bx, bz)); }
inline float len(float x, float z) { return std::sqrt(x * x + z * z); }

bool has_tag(Unit* u, const char* t) { return u->tag == t; }
bool tag_is(Unit* u, const char* p) { return u->tag.rfind(p, 0) == 0; }

// 敌人价值：越小越优先
float value(Unit* e, float d) {
    float s = d;
    switch (e->kind) {
        case 炮仗兵: s -= 14; break;
        case 投石车: s -= 12; break;
        case 弓手:   s -= 8;  break;
        case 骑兵:   s -= 4;  break;
        case 镇山兽: s += 60; break;
        default: break;
    }
    if (e->hp <= 20) s -= 6;
    return s;
}

Unit* best_enemy(Game& g, Unit* u, float maxd, bool soft_first) {
    Unit* best = nullptr;
    float bs = 1e9f;
    for (Unit* e : g.enemies()) {
        if (e->kind == 主帅) continue;
        const float d = dist(u->x, u->z, e->x, e->z);
        if (d > maxd) continue;
        float s = soft_first ? value(e, d) : d;
        if (s < bs) { bs = s; best = e; }
    }
    return best;
}

Unit* my_boss(Game& g) {
    for (auto& b : g.bosses) {
        Unit* u = g.unit(b.id);
        if (u && u->alive) return u;
    }
    return nullptr;
}

// ---------------------------------------------------------------- 各兵种
void archers_tick(Game& g, float range) {
    for (Unit* a : g.mine_of(弓手)) {
        Mem& m = mem[a->id];
        Unit* close = g.nearest_enemy(a->x, a->z, 3.4f);
        if (close && g.tick >= m.next_move) {
            const float dx = a->x - close->x, dz = a->z - close->z;
            const float l = len(dx, dz) + 1e-3f;
            float tx = a->x + dx / l * 4.5f, tz = a->z + dz / l * 4.5f;
            if (g.walkable(tx, tz)) {
                g.move(a->id, tx, tz);
                m.next_move = g.tick + 8;
                continue;
            }
        }
        Unit* best = best_enemy(g, a, range, true);
        if (best) {
            if (a->target != best->id || a->order != 打) g.attack(a->id, best->id);
        } else {
            Unit* far = best_enemy(g, a, 1e9f, false);
            if (far) {
                if (a->target != far->id || a->order != 打) g.attack(a->id, far->id);
            }
        }
    }
}

void spears_tick(Game& g, bool advance) {
    for (Unit* s : g.mine_of(长枪兵)) {
        Unit* near = best_enemy(g, s, 13.0f, false);
        bool threat = false;
        for (Unit* e : g.enemies()) {
            if (e->kind != 骑兵) continue;
            if (dist(s->x, s->z, e->x, e->z) < 15.0f) { threat = true; break; }
        }
        if ((near && near->kind != 弓手 && near->kind != 投石车) || threat) {
            if (!s->holding) g.hold(s->id);
        } else {
            Unit* e = best_enemy(g, s, 1e9f, false);
            if (e && (s->target != e->id || s->order != 打)) g.attack(s->id, e->id);
            else if (!e && s->order != 原地守) g.hold(s->id);
        }
    }
}

void cavalry_tick(Game& g) {
    for (Unit* c : g.mine_of(骑兵)) {
        Mem& m = mem[c->id];
        if (g.tick < m.retreat_until) continue;
        const float spd = std::sqrt(c->vx * c->vx + c->vz * c->vz);
        Unit* near = g.nearest_enemy(c->x, c->z, 3.2f);
        if (near && spd < 2.6f && c->state == 站着) {
            const float dx = c->x - near->x, dz = c->z - near->z;
            const float l = len(dx, dz) + 1e-3f;
            float tx = c->x + dx / l * 9.0f, tz = c->z + dz / l * 9.0f;
            if (!g.walkable(tx, tz)) { tx = c->x; tz = c->z - 9.0f; }
            if (g.walkable(tx, tz)) {
                g.move(c->id, tx, tz);
                m.retreat_until = g.tick + 16;
                continue;
            }
        }
        Unit* best = nullptr;
        float bs = 1e9f;
        for (Unit* e : g.enemies()) {
            if (e->kind == 镇山兽 || e->kind == 大块头 || e->kind == 主帅) continue;
            float d = dist(c->x, c->z, e->x, e->z);
            if (e->kind == 弓手) d -= 13;
            else if (e->kind == 投石车) d -= 12;
            else if (e->kind == 炮仗兵) d -= 6;
            if (d < bs) { bs = d; best = e; }
        }
        if (best && (c->target != best->id || c->order != 打)) g.attack(c->id, best->id);
    }
}

void bombers_tick(Game& g) {
    for (Unit* b : g.mine_of(炮仗兵)) {
        if (b->fuse) continue;
        int n = 0;
        for (Unit* e : g.enemies()) if (dist(b->x, b->z, e->x, e->z) < 3.2f) ++n;
        if (n >= 2) g.detonate(b->id);
    }
}

void melee_tick(Game& g, bool soft_first) {
    for (Unit* u : g.mine()) {
        if (u->kind == 弓手 || u->kind == 长枪兵 || u->kind == 骑兵 || u->kind == 炮仗兵 ||
            u->kind == 投石车 || u->kind == 主帅)
            continue;
        Unit* e = best_enemy(g, u, 1e9f, soft_first);
        if (e) {
            if (u->target != e->id || u->order != 打) g.attack(u->id, e->id);
        } else if (u->order == 打) {
            g.hold(u->id);
        }
    }
}

// ---------------------------------------------------------------- 闯关专用
void push_snowballs(Game& g) {
    for (Unit* u : g.mine()) {
        if (!tag_is(u, "推")) continue;
        // 标签形如 推北近 / 推南远
        const std::string want = u->tag.substr(3);
        Prop* target = nullptr;
        for (auto& p : g.props) {
            if (p.type != "snowball" || !p.alive) continue;
            if (p.tag == want) { target = &p; break; }
        }
        if (!target) continue;
        if (target->triggered) {
            // 球已经滚了：崖顶的人去打崖顶弓手
            Unit* best = nullptr;
            float bd = 1e9f;
            for (Unit* e : g.enemies()) {
                if (e->z < 44.0f) continue;
                const float d = dist(u->x, u->z, e->x, e->z);
                if (d < bd) { bd = d; best = e; }
            }
            if (best && (u->target != best->id || u->order != 打)) g.attack(u->id, best->id);
            else if (!best && u->order != 原地守) g.hold(u->id);
            continue;
        }
        if (u->order != 推 || u->target != target->id) g.push(u->id, target->id);
    }
}

void level2_keg(Game& g) {
    if (bridge_shot) return;
    int on_mid = 0;
    for (Unit* e : g.enemies())
        if (std::fabs(e->x) < 3.2f && e->z > 23.0f && e->z < 35.0f) ++on_mid;
    if (on_mid < 6) return;
    Prop* keg = nullptr;
    for (auto& p : g.props) {
        if (p.type == "keg" && p.alive && !p.triggered) { keg = &p; break; }
    }
    if (!keg) return;
    keg_id = keg->id;
    bridge_shot = true;
}

void boss_tick(Game& g) {
    Unit* boss = my_boss(g);
    if (!boss) return;
    // 镇山兽刨地时，让开它的冲撞路线
    for (auto& b : g.bosses) {
        if (b.state != 刨地 && b.state != 游走) continue;
        Unit* bs = g.unit(b.id);
        if (!bs) continue;
        for (Unit* u : g.mine()) {
            const float rx = u->x - bs->x, rz = u->z - bs->z;
            const float along = rx * b.dir_x + rz * b.dir_z;
            const float side = rx * b.dir_z - rz * b.dir_x;
            if (b.state == 刨地 && along > 0 && std::fabs(side) < 4.0f && along < 45.0f) {
                const float sgn = side >= 0 ? 1.0f : -1.0f;
                const float tx = u->x + sgn * b.dir_z * 6.0f, tz = u->z - sgn * b.dir_x * 6.0f;
                if (g.walkable(tx, tz) && u->order != 走到) g.move(u->id, tx, tz);
            }
        }
    }
    // 长枪兵先架枪迎击游骑
    for (Unit* sp : g.mine_of(长枪兵)) {
        bool cav = false;
        for (Unit* e : g.enemies())
            if (e->kind == 骑兵 && dist(sp->x, sp->z, e->x, e->z) < 18.0f) { cav = true; break; }
        if (cav) { if (!sp->holding) g.hold(sp->id); }
    }
    // 有护卫近身就先清护卫
    for (Unit* u : g.mine()) {
        if (u->kind == 投石车 || u->kind == 长枪兵) continue;
        Unit* e = best_enemy(g, u, 7.0f, false);
        if (e) {
            if (u->target != e->id || u->order != 打) g.attack(u->id, e->id);
        } else if (u->target != boss->id || u->order != 打) {
            g.attack(u->id, boss->id);
        }
    }
}

void level3_tick(Game& g) {
    static bool go = false;
    for (auto& e : g.events)
        if (e.rfind("sortie", 0) == 0) go = true;
    // 诱饵：推进到坡顶守军的射程里打一下，把整队引下来
    for (Unit* u : g.mine()) {
        if (u->tag != "诱") continue;
        if (go || g.time > 11.0f) {
            if (u->order != 走到) g.move(u->id, -22, 1);
        } else {
            Unit* e = best_enemy(g, u, 32.0f, false);
            if (e && (u->target != e->id || u->order != 打)) g.attack(u->id, e->id);
        }
    }
    if (!go) {
        for (Unit* u : g.mine()) {
            if (u->tag == "诱") continue;
            if (u->order != 原地守) g.hold(u->id);
        }
        return;
    }
    // 东侧小队：专打东边小路守军
    for (Unit* u : g.mine()) {
        if (u->tag != "东") continue;
        Unit* best = nullptr;
        float bd = 1e9f;
        for (Unit* e : g.enemies()) {
            if (e->x < 18.0f) continue;
            const float d = dist(u->x, u->z, e->x, e->z);
            if (d < bd) { bd = d; best = e; }
        }
        Unit* near = nullptr;
        for (Unit* e : g.enemies())
            if (dist(u->x, u->z, e->x, e->z) < 9.0f) { near = e; break; }
        if (near) {
            if (u->order != 走到) g.move(u->id, 12.0f, 4.0f);
            continue;
        }
        if (best && (u->target != best->id || u->order != 打)) g.attack(u->id, best->id);
        else if (!best && u->order != 原地守) g.hold(u->id);
    }
    archers_tick(g, 27.0f);
    spears_tick(g, true);
    cavalry_tick(g);
    bombers_tick(g);
    melee_tick(g, false);
    // 收尾：远处的敌人可能走不到，主动压上去
    if (g.time < 95.0f && g.enemies().size() > 4) return;
    for (Unit* u : g.mine()) {
        if (u->kind == 投石车 || u->kind == 主帅) continue;
        Unit* e = best_enemy(g, u, 1e9f, false);
        if (!e) continue;
        const float d = dist(u->x, u->z, e->x, e->z);
        Mem& m = mem[u->id];
        const float lim = (u->kind == 弓手) ? 26.0f : 24.0f;
        if (d > lim && g.tick >= m.next_move) {
            if (u->kind == 弓手) {
                const float l = std::max(d, 1e-3f);
                g.move(u->id, e->x + (u->x - e->x) / l * 18.0f, e->z + (u->z - e->z) / l * 18.0f);
            } else {
                g.move(u->id, e->x, e->z);
            }
            m.next_move = g.tick + 10;
        }
    }
}

void level_tick(Game& g) {
    const bool l4 = (g.map == "第4关_一线天");
    const bool l5 = (g.map == "第5关_镇山兽");
    const bool l2 = (g.map == "第2关_断龙桥");

    if (g.map == "第3关_拔炮台") { level3_tick(g); return; }
    if (l2) level2_keg(g);

    // 弓手
    for (Unit* a : g.mine_of(弓手)) {
        Mem& m = mem[a->id];
        if (l2 && keg_id >= 0 && a->tag == "射桶") {
            Prop* k = g.prop(keg_id);
            if (k && k->alive && !k->triggered) {
                if (a->target != k->id || a->order != 打) g.attack(a->id, k->id);
                continue;
            }
        }
        Unit* close = g.nearest_enemy(a->x, a->z, 3.4f);
        if (close && g.tick >= m.next_move) {
            const float dx = a->x - close->x, dz = a->z - close->z;
            const float l = len(dx, dz) + 1e-3f;
            float tx = a->x + dx / l * 4.5f, tz = a->z + dz / l * 4.5f;
            if (g.walkable(tx, tz)) {
                g.move(a->id, tx, tz);
                m.next_move = g.tick + 8;
                continue;
            }
        }
        Unit* best = best_enemy(g, a, 27.0f, true);
        if (!best) best = best_enemy(g, a, 1e9f, false);
        if (best && (a->target != best->id || a->order != 打)) g.attack(a->id, best->id);
    }

    if (l4) push_snowballs(g);

    if (l5) { boss_tick(g); return; }

    spears_tick(g, true);
    cavalry_tick(g);
    bombers_tick(g);
    melee_tick(g, false);

    // 主帅：挪到谷口角落躲着
    if (Unit* lord = g.lord()) {
        if (g.time < 4.0f && lord->order != 走到 && lord->order != 原地守) {
            if (g.walkable(3.0f, 1.0f)) g.move(lord->id, 3.0f, 1.0f);
            else g.hold(lord->id);
        }
    }
}

// ---------------------------------------------------------------- 对抗
void duel_tick(Game& g) {
    archers_tick(g, 26.0f);
    spears_tick(g, true);
    cavalry_tick(g);
    bombers_tick(g);
    melee_tick(g, true);

    const float left = g.time_limit - g.time;
    if (left < 34.0f && !g.score_zone.empty()) {
        for (Unit* u : g.mine()) {
            if (u->kind == 投石车) continue;
            if (g.in_score_zone(u->x, u->z)) continue;
            if (u->order == 走到) continue;
            g.move(u->id, 0, 28);
        }
    }
}

void melee_tick_all(Game& g) {
    archers_tick(g, 25.0f);
    spears_tick(g, true);
    cavalry_tick(g);
    bombers_tick(g);
    melee_tick(g, true);

    // 涨潮：往里圈撤
    if (g.time > 40.0f) {
        const float cx = 0, cz = 31;
        for (Unit* u : g.mine()) {
            if (u->kind == 投石车) continue;
            const float r = dist(u->x, u->z, cx, cz);
            if (r < 6.0f) continue;
            const float k = 6.0f / std::max(r, 1e-3f);
            const float tx = cx + (u->x - cx) * k, tz = cz + (u->z - cz) * k;
            if (u->order == 走到) continue;
            g.move(u->id, tx, tz);
        }
    }
}

}  // namespace

void on_start(Game& g) {
    bridge_shot = false;
    keg_id = -1;
    mem.clear();
}

void on_tick(Game& g) {
    if (g.mode == "level") level_tick(g);
    else if (g.mode == "duel") duel_tick(g);
    else melee_tick_all(g);
}
