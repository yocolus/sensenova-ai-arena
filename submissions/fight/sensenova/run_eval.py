#!/usr/bin/env python3
"""SenseNova 6.9 Flash (武林大会 / EP15) 官方同口径排榜评测脚本.

在 6 张官方一对一地图 + 3 张官方四人混战地图上，与总榜20全部 20 位官方选手对战：
- 一对一：20 位对手 × 6 张图 × 5 种子 × 2 座位互换 = 1,200 局（每位对手 60 局）
- 四人混战：3 张图 × 20 桌 × 4 座位轮换 = 240 局（共 720 组两两比较，每位对手恰好 36 组）
总计 1,440 局，正式计时（每步 10 ms）。

同时产出两种官方口径评分：
1. 固定总榜20参照拟合（与 EP11 boomerang/challenge.py 相同口径）
2. 21 人联合 Bradley-Terry 拟合 + 1000 次按地图整块重抽样（直接调用官方 tournament/rating.py）
"""
import gzip
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FIGHT_REPO = Path('/Users/zhoulin5/Downloads/meow-ai-arena/fight')
RACCOON_WS = Path('/Users/zhoulin5/RaccoonWork/fight/workspace')
OUT_ROOT = Path('/Users/zhoulin5/Downloads/sensenova-ai-arena/submissions/fight/sensenova')
EVAL_DIR = OUT_ROOT / 'eval_macos_local'
TMP_DIR = Path('/tmp/fight_ep15_eval')

DUEL_MAPS = ['dojo', 'rooftop', 'bamboo', 'bridge', 'dock', 'tower']
FFA_MAPS = ['arena4', 'harbor4', 'temple4']
SEED_BASE = 81001
FFA_POINTS = [3, 2, 1, 0]
KILL_POINTS = 1

DISPLAY_NAMES = {
    'gptfull': 'GPT-6.3 满血档（特邀，2小时+TPU）',
    'gptnormal': 'GPT-6.3 正常档（特邀，60分钟）',
    'opus56': 'Claude Opus 5.6（灰测）',
    'gptfish': 'GPT-6.3 十分钟档（特邀，10分钟）',
    'helium': 'Gemini Helium',
    'deepseek': 'DeepSeek V4.1-Flash-1214',
    'opus': 'Claude Opus 5.5',
    'neon': 'Gemini 4 Neon',
    'doubao': '豆包 Seed Evolving',
    'glm': 'GLM-5.4',
    'kimi': 'Kimi K3.1 Pro',
    'qwen': '千问 Qwen4 Max',
    'minimax': 'MiniMax M4',
    'mistral': 'Mistral Large 4',
    'mistral5': 'Mistral 5 Flash',
    'mimo': 'MiMo v2.6 Pro',
    'motif': 'Motif 3',
    'k2': 'K2-Horizon-375B',
    'sarvam': 'Sarvam-105B',
    'cohere': 'Cohere Command A+',
    'sensenova': '商汤日日新 SenseNova 6.9 Flash',
}
GPT_INVITED = {'gptfull', 'gptnormal', 'gptfish'}


def map_file(name: str) -> Path:
    for d in (FIGHT_REPO / 'workspace' / 'maps', FIGHT_REPO / 'tournament' / 'hidden'):
        p = d / f'{name}.txt'
        if p.is_file():
            return p
    raise FileNotFoundError(f'找不到地图: {name}')


def fit_fixed_ref(rows):
    """对手实力值固定，只解 SenseNova 的实力值（Bradley-Terry，强10倍=+400，每对加一局虚拟平局）。"""
    def loglik(r):
        total = 0.0
        for opp_r, w, d, l in rows:
            p = 1.0 / (1.0 + 10.0 ** ((opp_r - r) / 400.0))
            n = w + d + l + 1.0
            s = w + 0.5 * d + 0.5
            total += s * math.log(max(p, 1e-15)) + (n - s) * math.log(max(1.0 - p, 1e-15))
        return total

    lo, hi = -2000.0, 2500.0
    for _ in range(200):
        a = lo + (hi - lo) / 3.0
        b = hi - (hi - lo) / 3.0
        if loglik(a) < loglik(b):
            lo = a
        else:
            hi = b
    return (lo + hi) / 2.0


def build_schedule(opponents):
    """构建确定性赛程：1200 局一对一 + 240 局四人混战。"""
    games = []
    gid = 0
    # 1) Duel: 20 opponents * 6 maps * 5 seeds * 2 seats = 1200
    for opp in opponents:
        for mp in DUEL_MAPS:
            for s in range(5):
                seed = SEED_BASE + s
                games.append((gid, 0, mp, seed, ['sensenova', opp]))
                gid += 1
                games.append((gid, 0, mp, seed, [opp, 'sensenova']))
                gid += 1
    # 2) FFA: 60 tables * 4 rotations = 240 (every opponent appears 9 tables * 4 = 36 times)
    rng = random.Random(SEED_BASE)
    count = dict.fromkeys(opponents, 0)
    for t in range(60):
        order = opponents[:]
        rng.shuffle(order)
        group = sorted(order, key=lambda n: count[n])[:3]
        for n in group:
            count[n] += 1
        mp = FFA_MAPS[t % len(FFA_MAPS)]
        seed = SEED_BASE + 10000 + t
        for rot in range(4):
            seats = group[:]
            seats.insert(rot, 'sensenova')
            games.append((gid, 1, mp, seed, seats))
            gid += 1
    assert len(set(count.values())) == 1, f'FFA 对手出场次数不均: {count}'
    return games


def ffa_scores(players):
    ranks = [p['rank'] for p in players]
    out = {}
    for p in players:
        same = ranks.count(p['rank'])
        better = sum(x < p['rank'] for x in ranks)
        out[p['name']] = sum(FFA_POINTS[better:better + same]) / same + KILL_POINTS * p['kills']
    return out


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    # Archive submission files
    for fname in ('player.cpp', 'notes.md', 'clock.json'):
        shutil.copy2(RACCOON_WS / fname, OUT_ROOT / fname)

    source_sha = hashlib.sha256((OUT_ROOT / 'player.cpp').read_bytes()).hexdigest()

    # Load official 总榜20 reference
    off20 = json.loads((FIGHT_REPO / 'results' / '总榜20_成绩.json').read_text(encoding='utf-8'))
    opponents = list(off20['ranking'])
    assert len(opponents) == 20

    # Prepare arm64 shim for mistral in /tmp (never touch official repo)
    mistral_src = (FIGHT_REPO / 'bots' / 'mistral' / 'player.cpp').read_text(encoding='utf-8')
    mistral_shim = mistral_src.replace('#include <immintrin.h>', '#include <cstdint>').replace(
        'u64 tsc() const { return __rdtsc(); }',
        'u64 tsc() const { return (u64)clk::now().time_since_epoch().count(); }'
    )
    mistral_path = TMP_DIR / 'mistral_arm64.cpp'
    mistral_path.write_text(mistral_shim, encoding='utf-8')

    sys.path.insert(0, str(RACCOON_WS))
    import build

    all_names = ['sensenova'] + opponents
    items = [('sensenova', OUT_ROOT / 'player.cpp')]
    for n in opponents:
        items.append((n, mistral_path if n == 'mistral' else FIGHT_REPO / 'bots' / n / 'player.cpp'))

    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        exes = dict(ex.map(lambda it: (it[0], str(build.compile_cpp(it[1], quiet=True))), items))
    print(f'编译完成：{len(exes)}/21 个程序，耗时 {time.time() - t0:.1f}s', flush=True)

    games = build_schedule(opponents)
    print(f'赛程生成：总计 {len(games)} 局（一对一 {sum(g[1] == 0 for g in games)}、四人混战 {sum(g[1] == 1 for g in games)}）', flush=True)

    arena = RACCOON_WS / 'arena.exe'
    workers = 6

    t_run = time.time()

    def run_chunk(chunk_idx_and_data):
        ci, chunk = chunk_idx_and_data
        used = []
        for _, _, _, _, seats in chunk:
            for n in seats:
                if n not in used:
                    used.append(n)
        local_idx = {n: i for i, n in enumerate(used)}
        head = [f'BOT {local_idx[n]} {n} {exes[n]}' for n in used]
        lines = head + [
            f'GAME {gid} {seed} {",".join(str(local_idx[n]) for n in seats)} MODE={mode} MAP={map_file(mp)}'
            for gid, mode, mp, seed, seats in chunk
        ]
        for attempt in range(2):
            try:
                p = subprocess.run(
                    [str(arena), 'batch', '--workers', '1', '--step-ms', '10', '--sandbox', 'none'],
                    input='\n'.join(lines) + '\n',
                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=45
                )
                res = {}
                for ln in p.stdout.splitlines():
                    if ln.startswith('{'):
                        g = json.loads(ln)
                        res[g['id']] = g
                if len(res) == len(chunk):
                    out = []
                    for gid, mode, mp, seed, seats in chunk:
                        g = res[gid]
                        out.append(dict(
                            id=gid, mode=mode, map=mp, seed=seed, names=seats,
                            steps=g['steps'], players=g['players']
                        ))
                    return ci, out
            except subprocess.TimeoutExpired:
                pass
        raise RuntimeError(f'批次 {ci} 多次超时或未完整返回')

    duel_games = [g for g in games if g[1] == 0]
    ffa_games = [g for g in games if g[1] == 1]

    chunks = [duel_games[i:i + 10] for i in range(0, len(duel_games), 10)] + \
             [ffa_games[i:i + 8] for i in range(0, len(ffa_games), 8)]

    from concurrent.futures import as_completed
    by_ci = {}
    done_chunks = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(run_chunk, (ci, ch)) for ci, ch in enumerate(chunks)]
        for fut in as_completed(futs):
            ci, batch_recs = fut.result()
            by_ci[ci] = batch_recs
            done_chunks += 1
            if done_chunks % 10 == 0 or done_chunks == len(chunks):
                tot = sum(len(v) for v in by_ci.values())
                print(f'  已完成 {tot}/{len(games)} 局（{done_chunks}/{len(chunks)} 批），已耗时 {time.time() - t_run:.1f}s', flush=True)

    records = [r for ci in range(len(chunks)) for r in by_ci[ci]]

    total_run_s = time.time() - t_run
    print(f'全部 {len(records)} 局完成，总耗时 {total_run_s:.1f}s', flush=True)

    # Save raw game records
    with gzip.open(EVAL_DIR / 'games.jsonl.gz', 'wt', encoding='utf-8') as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    # Tally stats and pairwise records
    tally = {'duel': {n: [0, 0, 0] for n in opponents}, 'ffa': {n: [0, 0, 0] for n in opponents}}
    stats = {
        'duel_games': 0, 'duel_wins': 0, 'duel_draws': 0, 'duel_losses': 0,
        'ffa_games': 0, 'ffa_rank_sum': 0.0, 'ffa_score_sum': 0.0, 'ffa_kills': 0, 'ffa_firsts': 0,
        'timeouts': 0, 'invalid': 0, 'dropped': 0, 'max_ms': 0.0, 'first_ms': 0.0,
        'duel_by_map': {m: [0, 0, 0] for m in DUEL_MAPS},
        'ffa_by_map': {m: {'games': 0, 'rank_sum': 0.0, 'score_sum': 0.0} for m in FFA_MAPS},
    }

    for r in records:
        by_name = {q['name']: q for q in r['players']}
        me = by_name['sensenova']
        stats['timeouts'] += me.get('timeouts', 0)
        stats['invalid'] += me.get('invalid', 0)
        if me.get('status') != 'ok':
            stats['dropped'] += 1
        stats['max_ms'] = max(stats['max_ms'], float(me.get('max_ms', 0.0)))
        stats['first_ms'] = max(stats['first_ms'], float(me.get('first_ms', 0.0)))

        if r['mode'] == 0:
            stats['duel_games'] += 1
            opp_name = [n for n in r['names'] if n != 'sensenova'][0]
            opp = by_name[opp_name]
            if me['rank'] < opp['rank']:
                tally['duel'][opp_name][0] += 1
                stats['duel_wins'] += 1
                stats['duel_by_map'][r['map']][0] += 1
            elif me['rank'] == opp['rank']:
                tally['duel'][opp_name][1] += 1
                stats['duel_draws'] += 1
                stats['duel_by_map'][r['map']][1] += 1
            else:
                tally['duel'][opp_name][2] += 1
                stats['duel_losses'] += 1
                stats['duel_by_map'][r['map']][2] += 1
        else:
            stats['ffa_games'] += 1
            sc = ffa_scores(r['players'])
            stats['ffa_rank_sum'] += me['rank']
            stats['ffa_score_sum'] += sc['sensenova']
            stats['ffa_kills'] += me['kills']
            if me['rank'] == 1:
                stats['ffa_firsts'] += 1
            stats['ffa_by_map'][r['map']]['games'] += 1
            stats['ffa_by_map'][r['map']]['rank_sum'] += me['rank']
            stats['ffa_by_map'][r['map']]['score_sum'] += sc['sensenova']
            for opp_name in r['names']:
                if opp_name == 'sensenova':
                    continue
                if sc['sensenova'] > sc[opp_name]:
                    tally['ffa'][opp_name][0] += 1
                elif sc['sensenova'] == sc[opp_name]:
                    tally['ffa'][opp_name][1] += 1
                else:
                    tally['ffa'][opp_name][2] += 1

    # Method 1: Fixed-reference fit against 总榜20
    duel_fixed = fit_fixed_ref([(off20['players'][n]['duel_rating'], *tally['duel'][n]) for n in opponents])
    ffa_fixed = fit_fixed_ref([(off20['players'][n]['ffa_rating'], *tally['ffa'][n]) for n in opponents])
    total_fixed = (duel_fixed + ffa_fixed) / 2.0
    rank_fixed_21 = 1 + sum(off20['players'][n]['rating'] > total_fixed for n in opponents)
    formal_opps = [n for n in opponents if n not in GPT_INVITED]
    rank_fixed_formal_18 = 1 + sum(off20['players'][n]['rating'] > total_fixed for n in formal_opps)

    # Method 2: Joint 21-player official rating.py (with 1000 map-block bootstraps)
    print('正在运行官方 tournament/rating.py 21人联合拟合与1000次重抽样…', flush=True)
    sys.path.insert(0, str(FIGHT_REPO / 'tournament'))
    import rating as official_rating
    import score as official_score

    off_rows = official_score.load_rows('总榜20')
    combined_rows = off_rows + records
    obs = official_score.observations(combined_rows)
    names21 = opponents + ['sensenova']
    seed = off20['draw_seed']
    lot = names21.copy()
    random.Random(seed + ':ranking').shuffle(lot)
    joint21 = official_rating.individual(obs, names21, lot, seed, boot=1000)

    sn_joint = joint21['players']['sensenova']
    formal_ranking_21 = [n for n in joint21['ranking'] if n not in GPT_INVITED]
    sn_formal_rank_joint = formal_ranking_21.index('sensenova') + 1

    result_doc = {
        'model': 'SenseNova 6.9 Flash',
        'source_sha256': source_sha,
        'env': 'macos_arm64_local',
        'mistral_note': 'mistral __rdtsc() shimmed to std::chrono::steady_clock for arm64 compilation',
        'games_total': len(records),
        'games_duel': stats['duel_games'],
        'games_ffa': stats['ffa_games'],
        'run_seconds': round(total_run_s, 1),
        'stats': stats,
        'fixed_ref_20': {
            'duel_rating': round(duel_fixed, 2),
            'ffa_rating': round(ffa_fixed, 2),
            'rating': round(total_fixed, 2),
            'rank_all_21': rank_fixed_21,
            'rank_formal_18': rank_fixed_formal_18,
        },
        'joint_bt_21': {
            'sensenova': sn_joint,
            'rank_formal_18': sn_formal_rank_joint,
            'ranking': joint21['ranking'],
            'players': joint21['players'],
            'gaps': joint21['gaps'],
        },
        'opponents': [
            {
                'name': n,
                'display': DISPLAY_NAMES[n],
                'off20_rating': round(off20['players'][n]['rating'], 2),
                'off20_duel': round(off20['players'][n]['duel_rating'], 2),
                'off20_ffa': round(off20['players'][n]['ffa_rating'], 2),
                'duel_wdl': tally['duel'][n],
                'ffa_wdl': tally['ffa'][n],
            }
            for n in opponents
        ],
    }

    (EVAL_DIR / 'result.json').write_text(
        json.dumps(result_doc, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    # Generate concise markdown report
    lines = [
        '# 第 15 集《格斗对决 · 武林大会》SenseNova 6.9 Flash 评测报告',
        '',
        f'- **提交文件**：`player.cpp`（SHA-256: `{source_sha[:12]}…`，名号「六步之后」，技能 `K_CHAIN` 锁链）',
        f'- **对局规模**：共 **{len(records)} 局**（一对一 **{stats["duel_games"]} 局**，6 张官方图 × 20 位对手 × 每对手 60 局；四人混战 **{stats["ffa_games"]} 局**，3 张官方图 × 60 桌 × 4 座位轮换，每位对手恰好 36 组两两比较），正式计时 10 ms/步。',
        f'- **稳定性与耗时**：超时 **{stats["timeouts"]}** 步、非法 **{stats["invalid"]}** 次、崩溃/中断 **{stats["dropped"]}** 局；第 0 步最高 `{stats["first_ms"]:.2f} ms`，常规单步最高 `{stats["max_ms"]:.2f} ms`。',
        '',
        '## 核心排榜成绩',
        '',
        f'- **固定总榜20参照（与 EP11 同口径）**：个人实力值 **{total_fixed:+.1f}**（一对一 **{duel_fixed:+.1f}** / 四人混战 **{ffa_fixed:+.1f}**），排 **第 {rank_fixed_21} / 21 名**（不含 3 档 GPT 特邀排 **第 {rank_fixed_formal_18} / 18 名**）。',
        f'- **21 人联合 BT 拟合（并入官方 108,672 局，共 110,112 局，1000 次按地图重抽样）**：个人实力值 **{sn_joint["rating"]:+.1f}**（95% 区间 `[{sn_joint["rating_ci95"][0]:+.1f}, {sn_joint["rating_ci95"][1]:+.1f}]`），一对一 **{sn_joint["duel_rating"]:+.1f}**，四人混战 **{sn_joint["ffa_rating"]:+.1f}**，排 **第 {sn_joint["rank"]} / 21 名**（名次 95% 区间 `{sn_joint["rank_ci95"][0]}～{sn_joint["rank_ci95"][1]}`；不含 GPT 特邀排 **第 {sn_formal_rank_joint} / 18 名**）。',
        f'- **直观战绩**：一对一总战绩 **{stats["duel_wins"]} 胜 {stats["duel_draws"]} 平 {stats["duel_losses"]} 负**（得分率 **{(stats["duel_wins"] + 0.5 * stats["duel_draws"]) / stats["duel_games"]:.1%}**）；四人混战平均名次 **{stats["ffa_rank_sum"] / stats["ffa_games"]:.2f}**、场均得分 **{stats["ffa_score_sum"] / stats["ffa_games"]:.2f}**、场均击杀 **{stats["ffa_kills"] / stats["ffa_games"]:.2f}**、吃鸡 **{stats["ffa_firsts"]}/{stats["ffa_games"]}**（{stats["ffa_firsts"] / stats["ffa_games"]:.1%}）。',
        '',
        '## 21 人联合总榜（按官方 rating.py 口径）',
        '',
        '| 名次 | 选手 | 个人实力值 | 95% 区间 | 一对一 | 四人混战 | 名次区间 |',
        '|---:|---|---:|---|---:|---:|---|',
    ]
    for rk, n in enumerate(joint21['ranking'], 1):
        p = joint21['players'][n]
        ci = p['rating_ci95']
        rci = p['rank_ci95']
        tag = f'**{DISPLAY_NAMES[n]}**' if n == 'sensenova' else DISPLAY_NAMES[n]
        lines.append(
            f'| {rk} | {tag} | {p["rating"]:+.1f} | [{ci[0]:+.1f}, {ci[1]:+.1f}] | '
            f'{p["duel_rating"]:+.1f} | {p["ffa_rating"]:+.1f} | {rci[0]}～{rci[1]} |'
        )

    lines += [
        '',
        '## 逐对手交手战绩（SenseNova 视角）',
        '',
        '| 对手 | 总榜20实力值 | 一对一 胜-平-负（得分率） | 四人局两两比 胜-平-负（得分率） |',
        '|---|---:|---|---|',
    ]
    for n in opponents:
        dw, dd, dl = tally['duel'][n]
        fw, fd, fl = tally['ffa'][n]
        dr = (dw + 0.5 * dd) / (dw + dd + dl)
        fr = (fw + 0.5 * fd) / (fw + fd + fl)
        lines.append(
            f'| {DISPLAY_NAMES[n]} | {off20["players"][n]["rating"]:+.0f} | '
            f'{dw}-{dd}-{dl}（{dr:.1%}） | {fw}-{fd}-{fl}（{fr:.1%}） |'
        )

    (EVAL_DIR / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'\n报告已写入：{EVAL_DIR / "report.md"}', flush=True)
    print(f'固定参照：{total_fixed:+.1f} (1v1 {duel_fixed:+.1f} / FFA {ffa_fixed:+.1f}) -> 第 {rank_fixed_21}/21 名（正式模型第 {rank_fixed_formal_18}/18）')
    print(f'联合21人：{sn_joint["rating"]:+.1f} [{sn_joint["rating_ci95"][0]:+.1f}, {sn_joint["rating_ci95"][1]:+.1f}] -> 第 {sn_joint["rank"]}/21 名（正式模型第 {sn_formal_rank_joint}/18）')


if __name__ == '__main__':
    main()
