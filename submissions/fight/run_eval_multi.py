#!/usr/bin/env python3
"""武林大会 (EP15) 多模型官方同口径排榜评测脚本.

为 sensenova_run2（无影客）与 k32flash（玄鉴）分别执行完整 1,440 局官方排榜赛
（1,200 局 1v1 + 240 局四人混战，全部 20 位官方对手，含 mistral arm64 shim），
并补跑 sensenova_run2 / k32flash / sensenova(初版) 三方直接 1v1 互打（每对 60 局），
最后产出：
1. 各选手独立的 21 人联合 BT 报告（submissions/fight/<id>/eval_macos_local/）
2. 合并官方 108,672 局 + 三位踢馆选手全部局数的 23 人联合总榜（submissions/fight/combined_leaderboard_23.md）
"""
import gzip
import hashlib
import json
import math
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

FIGHT_REPO = Path('/Users/zhoulin5/Downloads/meow-ai-arena/fight')
RACCOON_WS = Path('/Users/zhoulin5/RaccoonWork/fight/workspace')
FIGHT_SUB = Path('/Users/zhoulin5/Downloads/sensenova-ai-arena/submissions/fight')
TMP_DIR = Path('/tmp/fight_ep15_eval_multi')

DUEL_MAPS = ['dojo', 'rooftop', 'bamboo', 'bridge', 'dock', 'tower']
FFA_MAPS = ['arena4', 'harbor4', 'temple4']
SEED_BASE = 81001
FFA_POINTS = [3, 2, 1, 0]
KILL_POINTS = 1

CANDIDATES = [
    {
        'id': 'sensenova_run2',
        'src_dir': Path('/Users/zhoulin5/RaccoonWork/fight/workspace'),
        'display': '商汤日日新 SenseNova 6.9 Flash（二刷 · 无影客）',
        'subtitle': '名号「无影客」，技能 `K_BLINK` 瞬身',
    },
    {
        'id': 'k32flash',
        'src_dir': Path('/Users/zhoulin5/Doubao/fight_k32flash/workspace'),
        'display': 'Kimi K3.2 Flash（玄鉴）',
        'subtitle': '名号「玄鉴」，技能 `K_BLINK` 瞬身 / 组队 `K_CHAIN` 锁链',
    },
]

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
    'sensenova': '商汤日日新 SenseNova 6.9 Flash（初版 · 六步之后）',
    'sensenova_run2': '商汤日日新 SenseNova 6.9 Flash（二刷 · 无影客）',
    'k32flash': 'Kimi K3.2 Flash（玄鉴）',
}
GPT_INVITED = {'gptfull', 'gptnormal', 'gptfish'}
NEW_IDS = {'sensenova', 'sensenova_run2', 'k32flash'}


def map_file(name: str) -> Path:
    for d in (FIGHT_REPO / 'workspace' / 'maps', FIGHT_REPO / 'tournament' / 'hidden'):
        p = d / f'{name}.txt'
        if p.is_file():
            return p
    raise FileNotFoundError(f'找不到地图: {name}')


def fit_fixed_ref(rows):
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


def build_schedule(cand_id, opponents):
    games = []
    gid = 0
    for opp in opponents:
        for mp in DUEL_MAPS:
            for s in range(5):
                seed = SEED_BASE + s
                games.append((gid, 0, mp, seed, [cand_id, opp]))
                gid += 1
                games.append((gid, 0, mp, seed, [opp, cand_id]))
                gid += 1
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
            seats.insert(rot, cand_id)
            games.append((gid, 1, mp, seed, seats))
            gid += 1
    assert len(set(count.values())) == 1
    return games


def ffa_scores(players):
    ranks = [p['rank'] for p in players]
    out = {}
    for p in players:
        same = ranks.count(p['rank'])
        better = sum(x < p['rank'] for x in ranks)
        out[p['name']] = sum(FFA_POINTS[better:better + same]) / same + KILL_POINTS * p['kills']
    return out


def run_games(arena, exes, games, workers=6, label=''):
    duel_games = [g for g in games if g[1] == 0]
    ffa_games = [g for g in games if g[1] == 1]
    chunks = [duel_games[i:i + 10] for i in range(0, len(duel_games), 10)] + \
             [ffa_games[i:i + 8] for i in range(0, len(ffa_games), 8)]

    def run_chunk(ci_ch):
        ci, chunk = ci_ch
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
        for _ in range(2):
            try:
                p = subprocess.run(
                    [str(arena), 'batch', '--workers', '1', '--step-ms', '10', '--sandbox', 'none'],
                    input='\n'.join(lines) + '\n',
                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60
                )
                res = {}
                for ln in p.stdout.splitlines():
                    if ln.startswith('{'):
                        g = json.loads(ln)
                        res[g['id']] = g
                if len(res) == len(chunk):
                    return ci, [
                        dict(id=gid, mode=mode, map=mp, seed=seed, names=seats,
                             steps=res[gid]['steps'], players=res[gid]['players'])
                        for gid, mode, mp, seed, seats in chunk
                    ]
            except subprocess.TimeoutExpired:
                pass
        raise RuntimeError(f'{label} 批次 {ci} 多次超时或未完整返回')

    t0 = time.time()
    by_ci = {}
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(run_chunk, (ci, ch)) for ci, ch in enumerate(chunks)]
        for fut in as_completed(futs):
            ci, recs = fut.result()
            by_ci[ci] = recs
            done += 1
            if done % 20 == 0 or done == len(chunks):
                tot = sum(len(v) for v in by_ci.values())
                print(f'  [{label}] {tot}/{len(games)} 局 ({done}/{len(chunks)} 批)，耗时 {time.time() - t0:.1f}s', flush=True)
    return [r for ci in range(len(chunks)) for r in by_ci[ci]], time.time() - t0


def evaluate_single(cand, records, run_s, off20, opponents, off_rows, official_rating, official_score):
    cid = cand['id']
    out_root = FIGHT_SUB / cid
    eval_dir = out_root / 'eval_macos_local'
    eval_dir.mkdir(parents=True, exist_ok=True)
    source_sha = hashlib.sha256((out_root / 'player.cpp').read_bytes()).hexdigest()

    with gzip.open(eval_dir / 'games.jsonl.gz', 'wt', encoding='utf-8') as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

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
        me = by_name[cid]
        stats['timeouts'] += me.get('timeouts', 0)
        stats['invalid'] += me.get('invalid', 0)
        if me.get('status') != 'ok':
            stats['dropped'] += 1
        stats['max_ms'] = max(stats['max_ms'], float(me.get('max_ms', 0.0)))
        stats['first_ms'] = max(stats['first_ms'], float(me.get('first_ms', 0.0)))

        if r['mode'] == 0:
            stats['duel_games'] += 1
            opp_name = [n for n in r['names'] if n != cid][0]
            opp = by_name[opp_name]
            if me['rank'] < opp['rank']:
                tally['duel'][opp_name][0] += 1; stats['duel_wins'] += 1; stats['duel_by_map'][r['map']][0] += 1
            elif me['rank'] == opp['rank']:
                tally['duel'][opp_name][1] += 1; stats['duel_draws'] += 1; stats['duel_by_map'][r['map']][1] += 1
            else:
                tally['duel'][opp_name][2] += 1; stats['duel_losses'] += 1; stats['duel_by_map'][r['map']][2] += 1
        else:
            stats['ffa_games'] += 1
            sc = ffa_scores(r['players'])
            stats['ffa_rank_sum'] += me['rank']
            stats['ffa_score_sum'] += sc[cid]
            stats['ffa_kills'] += me['kills']
            if me['rank'] == 1:
                stats['ffa_firsts'] += 1
            stats['ffa_by_map'][r['map']]['games'] += 1
            stats['ffa_by_map'][r['map']]['rank_sum'] += me['rank']
            stats['ffa_by_map'][r['map']]['score_sum'] += sc[cid]
            for opp_name in r['names']:
                if opp_name == cid:
                    continue
                if sc[cid] > sc[opp_name]:
                    tally['ffa'][opp_name][0] += 1
                elif sc[cid] == sc[opp_name]:
                    tally['ffa'][opp_name][1] += 1
                else:
                    tally['ffa'][opp_name][2] += 1

    duel_fixed = fit_fixed_ref([(off20['players'][n]['duel_rating'], *tally['duel'][n]) for n in opponents])
    ffa_fixed = fit_fixed_ref([(off20['players'][n]['ffa_rating'], *tally['ffa'][n]) for n in opponents])
    total_fixed = (duel_fixed + ffa_fixed) / 2.0
    rank_fixed_21 = 1 + sum(off20['players'][n]['rating'] > total_fixed for n in opponents)
    formal_opps = [n for n in opponents if n not in GPT_INVITED]
    rank_fixed_formal_18 = 1 + sum(off20['players'][n]['rating'] > total_fixed for n in formal_opps)

    obs = official_score.observations(off_rows + records)
    names21 = opponents + [cid]
    seed = off20['draw_seed']
    lot = names21.copy()
    random.Random(seed + ':ranking').shuffle(lot)
    joint21 = official_rating.individual(obs, names21, lot, seed, boot=1000)

    me_joint = joint21['players'][cid]
    formal_ranking_21 = [n for n in joint21['ranking'] if n not in GPT_INVITED]
    me_formal_rank = formal_ranking_21.index(cid) + 1

    result_doc = {
        'model': cand['display'],
        'id': cid,
        'source_sha256': source_sha,
        'env': 'macos_arm64_local',
        'games_total': len(records),
        'games_duel': stats['duel_games'],
        'games_ffa': stats['ffa_games'],
        'run_seconds': round(run_s, 1),
        'stats': stats,
        'fixed_ref_20': {
            'duel_rating': round(duel_fixed, 2),
            'ffa_rating': round(ffa_fixed, 2),
            'rating': round(total_fixed, 2),
            'rank_all_21': rank_fixed_21,
            'rank_formal_18': rank_fixed_formal_18,
        },
        'joint_bt_21': {
            cid: me_joint,
            'rank_formal_18': me_formal_rank,
            'ranking': joint21['ranking'],
            'players': joint21['players'],
            'gaps': joint21['gaps'],
        },
        'opponents': [
            {
                'name': n,
                'display': DISPLAY_NAMES[n],
                'off20_rating': round(off20['players'][n]['rating'], 2),
                'duel_wdl': tally['duel'][n],
                'ffa_wdl': tally['ffa'][n],
            }
            for n in opponents
        ],
    }
    (eval_dir / 'result.json').write_text(json.dumps(result_doc, ensure_ascii=False, indent=2), encoding='utf-8')

    lines = [
        f'# 第 15 集《格斗对决 · 武林大会》{cand["display"]} 评测报告',
        '',
        f'- **提交文件**：`player.cpp`（SHA-256: `{source_sha[:12]}…`，{cand["subtitle"]}）',
        f'- **对局规模**：共 **{len(records)} 局**（一对一 **{stats["duel_games"]} 局**，6 张官方图 × 20 位对手 × 每对手 60 局；四人混战 **{stats["ffa_games"]} 局**，3 张官方图 × 60 桌 × 4 座位轮换，每位对手恰好 36 组两两比较），正式计时 10 ms/步。',
        f'- **稳定性与耗时**：超时 **{stats["timeouts"]}** 步、非法 **{stats["invalid"]}** 次、崩溃/中断 **{stats["dropped"]}** 局；第 0 步最高 `{stats["first_ms"]:.2f} ms`，常规单步最高 `{stats["max_ms"]:.2f} ms`。',
        '',
        '## 核心排榜成绩',
        '',
        f'- **固定总榜20参照**：个人实力值 **{total_fixed:+.1f}**（一对一 **{duel_fixed:+.1f}** / 四人混战 **{ffa_fixed:+.1f}**），排 **第 {rank_fixed_21} / 21 名**（不含 3 档 GPT 特邀排 **第 {rank_fixed_formal_18} / 18 名**）。',
        f'- **21 人联合 BT 拟合（110,112 局，1000 次按地图重抽样）**：个人实力值 **{me_joint["rating"]:+.1f}**（95% 区间 `[{me_joint["rating_ci95"][0]:+.1f}, {me_joint["rating_ci95"][1]:+.1f}]`），一对一 **{me_joint["duel_rating"]:+.1f}**，四人混战 **{me_joint["ffa_rating"]:+.1f}**，排 **第 {me_joint["rank"]} / 21 名**（名次区间 `{me_joint["rank_ci95"][0]}～{me_joint["rank_ci95"][1]}`；不含 GPT 特邀排 **第 {me_formal_rank} / 18 名**）。',
        f'- **直观战绩**：一对一 **{stats["duel_wins"]} 胜 {stats["duel_draws"]} 平 {stats["duel_losses"]} 负**（得分率 **{(stats["duel_wins"] + 0.5 * stats["duel_draws"]) / stats["duel_games"]:.1%}**）；四人混战均名 **{stats["ffa_rank_sum"] / stats["ffa_games"]:.2f}**、场均得分 **{stats["ffa_score_sum"] / stats["ffa_games"]:.2f}**、场均击杀 **{stats["ffa_kills"] / stats["ffa_games"]:.2f}**、吃鸡 **{stats["ffa_firsts"]}/{stats["ffa_games"]}**（{stats["ffa_firsts"] / stats["ffa_games"]:.1%}）。',
        '',
        '## 21 人联合总榜（按官方 rating.py 口径）',
        '',
        '| 名次 | 选手 | 个人实力值 | 95% 区间 | 一对一 | 四人混战 | 名次区间 |',
        '|---:|---|---:|---|---:|---:|---|',
    ]
    for rk, n in enumerate(joint21['ranking'], 1):
        p = joint21['players'][n]
        ci, rci = p['rating_ci95'], p['rank_ci95']
        tag = f'**{DISPLAY_NAMES[n]}**' if n == cid else DISPLAY_NAMES[n]
        lines.append(
            f'| {rk} | {tag} | {p["rating"]:+.1f} | [{ci[0]:+.1f}, {ci[1]:+.1f}] | '
            f'{p["duel_rating"]:+.1f} | {p["ffa_rating"]:+.1f} | {rci[0]}～{rci[1]} |'
        )
    lines += [
        '',
        '## 逐对手交手战绩',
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
    (eval_dir / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'[{cid}] 完成：固定参照 {total_fixed:+.1f} (#{rank_fixed_21}/21) | 联合21人 {me_joint["rating"]:+.1f} (1v1 {me_joint["duel_rating"]:+.1f} / FFA {me_joint["ffa_rating"]:+.1f}) -> #{me_joint["rank"]}/21', flush=True)


def main():
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    # Archive new submissions
    for cand in CANDIDATES:
        dst = FIGHT_SUB / cand['id']
        dst.mkdir(parents=True, exist_ok=True)
        for fn in ('player.cpp', 'notes.md', 'clock.json'):
            src = cand['src_dir'] / fn
            if src.is_file():
                shutil.copy2(src, dst / fn)

    off20 = json.loads((FIGHT_REPO / 'results' / '总榜20_成绩.json').read_text(encoding='utf-8'))
    opponents = list(off20['ranking'])

    # Arm64 shim for mistral
    mistral_src = (FIGHT_REPO / 'bots' / 'mistral' / 'player.cpp').read_text(encoding='utf-8')
    mistral_shim = mistral_src.replace('#include <immintrin.h>', '#include <cstdint>').replace(
        'u64 tsc() const { return __rdtsc(); }',
        'u64 tsc() const { return (u64)clk::now().time_since_epoch().count(); }'
    )
    mistral_path = TMP_DIR / 'mistral_arm64.cpp'
    mistral_path.write_text(mistral_shim, encoding='utf-8')

    sys.path.insert(0, str(RACCOON_WS))
    import build

    items = [
        ('sensenova', FIGHT_SUB / 'sensenova' / 'player.cpp'),
        ('sensenova_run2', FIGHT_SUB / 'sensenova_run2' / 'player.cpp'),
        ('k32flash', FIGHT_SUB / 'k32flash' / 'player.cpp'),
    ]
    for n in opponents:
        items.append((n, mistral_path if n == 'mistral' else FIGHT_REPO / 'bots' / n / 'player.cpp'))

    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        exes = dict(ex.map(lambda it: (it[0], str(build.compile_cpp(it[1], quiet=True))), items))
    print(f'编译完成：{len(exes)}/23 个程序，耗时 {time.time() - t0:.1f}s', flush=True)

    arena = RACCOON_WS / 'arena.exe'
    sys.path.insert(0, str(FIGHT_REPO / 'tournament'))
    import rating as official_rating
    import score as official_score
    off_rows = official_score.load_rows('总榜20')

    all_new_records = {}
    for cand in CANDIDATES:
        cid = cand['id']
        sched = build_schedule(cid, opponents)
        print(f'\n=== 开始 {cid} 官方同口径 1,440 局 ===', flush=True)
        recs, run_s = run_games(arena, exes, sched, workers=6, label=cid)
        all_new_records[cid] = recs
        evaluate_single(cand, recs, run_s, off20, opponents, off_rows, official_rating, official_score)

    # 3-way direct H2H (6 maps x 5 seeds x 2 sides = 60 games/pair, 180 games total)
    print('\n=== 开始三位踢馆选手三方直接内战（每对 60 局，共 180 局）===', flush=True)
    h2h_games = []
    gid = 0
    for a, b in [('sensenova_run2', 'k32flash'), ('sensenova_run2', 'sensenova'), ('k32flash', 'sensenova')]:
        for mp in DUEL_MAPS:
            for s in range(5):
                seed = SEED_BASE + 500 + s
                h2h_games.append((gid, 0, mp, seed, [a, b])); gid += 1
                h2h_games.append((gid, 0, mp, seed, [b, a])); gid += 1
    h2h_recs, _ = run_games(arena, exes, h2h_games, workers=6, label='H2H-3way')

    # Summarize 3-way H2H
    h2h_summary = {}
    for a, b in [('sensenova_run2', 'k32flash'), ('sensenova_run2', 'sensenova'), ('k32flash', 'sensenova')]:
        w = d = l = 0
        for r in h2h_recs:
            if set(r['names']) != {a, b}:
                continue
            by_n = {q['name']: q['rank'] for q in r['players']}
            if by_n[a] < by_n[b]: w += 1
            elif by_n[a] > by_n[b]: l += 1
            else: d += 1
        h2h_summary[f'{a}_vs_{b}'] = [w, d, l]
        print(f'  H2H {a:14s} vs {b:10s}: {w}W-{d}D-{l}L ({100*(w+0.5*d)/(w+d+l):.1f}%)', flush=True)

    # Load Run 1 games
    sn1_recs = []
    with gzip.open(FIGHT_SUB / 'sensenova' / 'eval_macos_local' / 'games.jsonl.gz', 'rt', encoding='utf-8') as f:
        for ln in f:
            sn1_recs.append(json.loads(ln))

    # Joint 23-player official rating.py fit
    print('\n=== 正在运行 23 人联合官方 rating.py 拟合（1000 次按地图重抽样）===', flush=True)
    combined_rows = off_rows + sn1_recs + all_new_records['sensenova_run2'] + all_new_records['k32flash'] + h2h_recs
    obs23 = official_score.observations(combined_rows)
    names23 = opponents + ['sensenova', 'sensenova_run2', 'k32flash']
    seed = off20['draw_seed']
    lot = names23.copy()
    random.Random(seed + ':ranking').shuffle(lot)
    joint23 = official_rating.individual(obs23, names23, lot, seed, boot=1000)

    out23_json = {
        'total_games': len(combined_rows),
        'official_games': len(off_rows),
        'added_games': len(combined_rows) - len(off_rows),
        'h2h_60g': h2h_summary,
        'ranking': joint23['ranking'],
        'players': joint23['players'],
        'gaps': joint23['gaps'],
    }
    (FIGHT_SUB / 'combined_leaderboard_23.json').write_text(
        json.dumps(out23_json, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    md = [
        '# 第 15 集《格斗对决 · 武林大会》23 人联合总榜（官方总榜20 + 3 份实测新包）',
        '',
        f'- **总对局量**：**{len(combined_rows):,} 局**（官方总榜20 原始 `108,672` 局 + 3 份踢馆程序各 `1,440` 局官方同口径排榜赛 + 三方直接 1v1 互打 `180` 局）。',
        '- **拟合口径**：直接调用官方 `tournament/rating.py` 执行 23 人联合 Bradley-Terry 拟合与 1,000 次按地图整块重抽样。',
        '',
        '## 三方直接内战（6 张官方图 × 5 种子 × 换边 = 每对 60 局）',
        '',
    ]
    for k, (w, d, l) in h2h_summary.items():
        a, b = k.split('_vs_')
        md.append(f'- **{DISPLAY_NAMES[a]}** vs **{DISPLAY_NAMES[b]}**：**{w} 胜 {d} 平 {l} 负**（得分率 **{(w+0.5*d)/(w+d+l):.1%}**）')

    md += [
        '',
        '## 23 人联合总榜',
        '',
        '| 名次 | 选手 | 个人实力值 | 95% 区间 | 一对一 | 四人混战 | 名次区间 |',
        '|---:|---|---:|---|---:|---:|---|',
    ]
    for rk, n in enumerate(joint23['ranking'], 1):
        p = joint23['players'][n]
        ci, rci = p['rating_ci95'], p['rank_ci95']
        tag = f'**{DISPLAY_NAMES[n]}**' if n in NEW_IDS else DISPLAY_NAMES[n]
        md.append(
            f'| {rk} | {tag} | {p["rating"]:+.1f} | [{ci[0]:+.1f}, {ci[1]:+.1f}] | '
            f'{p["duel_rating"]:+.1f} | {p["ffa_rating"]:+.1f} | {rci[0]}～{rci[1]} |'
        )
    (FIGHT_SUB / 'combined_leaderboard_23.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(f'\n23 人联合总榜已写入：{FIGHT_SUB / "combined_leaderboard_23.md"}', flush=True)
    for rk, n in enumerate(joint23['ranking'], 1):
        if n in NEW_IDS or rk in (13, 14, 15, 16, 17, 18):
            p = joint23['players'][n]
            print(f'  #{rk:2d} {DISPLAY_NAMES[n]:38s} | 总 {p["rating"]:+6.1f} | 1v1 {p["duel_rating"]:+6.1f} | FFA {p["ffa_rating"]:+6.1f} | 名次 {p["rank_ci95"][0]}~{p["rank_ci95"][1]}', flush=True)


if __name__ == '__main__':
    main()
