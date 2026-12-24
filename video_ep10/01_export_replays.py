#!/usr/bin/env python3
"""导出 EP10《纸上谈兵》全部关键 .wrp 回放，并打印关键事件秒数供精准截窗渲染。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / "battle" / "workspace"
SUB_FORMAL = ROOT / "submissions" / "battle" / "sensenova"
SUB_B1 = ROOT / "submissions" / "battle" / "sensenova_round1_easter_egg"
SUB_B2 = ROOT / "submissions" / "battle" / "sensenova_round2_easter_egg"
BOTS = ROOT / "battle" / "bots"
WAR = Path("/Users/zhoulin5/Downloads/battle_round1_backup/workspace/war.macos")
OUT = ROOT / "video_ep10" / "replays"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, "/Users/zhoulin5/Downloads/meow-ai-arena/battle/renderer/src")
import replay as RP  # noqa: E402


def compile_bot(src: Path, out_bin: Path) -> Path:
    cmd = ["g++", "-O2", "-std=c++17", f"-I{WS / 'commander'}", str(src), "-o", str(out_bin)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Compile failed for {src}: {r.stderr[:600]}")
    return out_bin


def run_wrp(name: str, map_path: Path, deploys: list[Path], cmds: list[str], names: list[str]) -> dict:
    wrp = OUT / f"{name}.wrp"
    oj = OUT / f"{name}.json"
    cmd = [str(WAR), "run", str(map_path)]
    for d in deploys:
        cmd += ["--deploy", str(d)]
    for c in cmds:
        cmd += ["--cmd", c]
    cmd += ["--names", ",".join(names), "--replay", str(wrp), "--json", str(oj)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not oj.is_file() or not wrp.is_file():
        raise RuntimeError(f"war run failed for {name} (rc={r.returncode}): {r.stderr[:600]}")
    data = json.loads(oj.read_text(encoding="utf-8"))
    print(f"  [OK] {name}: secs={data.get('secs'):.2f} reason={data.get('reason')} winner={data.get('winner')}")
    return data


def summarize_replay(name: str) -> None:
    wrp = OUT / f"{name}.wrp"
    rp = RP.load(str(wrp))
    be = []
    for e in rp.events:
        if e.get("t") in ("explode", "collapse", "terrain_removed", "boss_state", "snowball", "end", "eliminated"):
            be.append((round(e.get("s", 0) / 60.0, 2), e.get("t"), {k: v for k, v in e.items() if k not in ("s", "t")}))
    print(f"    -> {name} frames={rp.n} dur={rp.n*rp.dt*rp.rec_every:.1f}s key_events={be[:10]}")


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="ep10_bins_"))
    try:
        bins = {
            "sn": str(compile_bot(SUB_FORMAL / "commander.cpp", tmp / "sn")),
            "b1": str(compile_bot(SUB_B1 / "commander.cpp", tmp / "b1")),
            "b2": str(compile_bot(SUB_B2 / "commander.cpp", tmp / "b2")),
            "qwen": str(compile_bot(BOTS / "qwen4-max-preview" / "commander.cpp", tmp / "qwen")),
            "deepseek": str(compile_bot(BOTS / "deepseek-v4.1-flash" / "commander.cpp", tmp / "deepseek")),
            "hydrogen": str(compile_bot(BOTS / "gemini-4-hydrogen" / "commander.cpp", tmp / "hydrogen")),
            "sol": str(compile_bot(BOTS / "gpt-6.2-sol" / "commander.cpp", tmp / "sol")),
            "doubao": str(compile_bot(BOTS / "doubao-seed-evolving" / "commander.cpp", tmp / "doubao")),
        }

        levels = WS / "levels"
        maps = WS / "maps"

        print("=== 1. Formal Levels L1-L5 ===")
        for lv, fn in [
            (1, "第1关_草甸迎击.json"),
            (2, "第2关_断龙桥.json"),
            (3, "第3关_拔炮台.json"),
            (4, "第4关_一线天.json"),
            (5, "第5关_镇山兽.json"),
        ]:
            run_wrp(f"l{lv}_formal", levels / fn, [SUB_FORMAL / f"level{lv}.json"], [bins["sn"]], ["SenseNova"])
            summarize_replay(f"l{lv}_formal")

        print("=== 2. Bonus Replays (copy verified round1 L3 & round2 L4) ===")
        shutil.copy2("/Users/zhoulin5/Downloads/battle_round1_backup/workspace/replays/level3.wrp", OUT / "bonus1_l3_autochess.wrp")
        shutil.copy2("/Users/zhoulin5/Downloads/battle_round2_backup/workspace/replays/level4.wrp", OUT / "bonus2_l4_snowball.wrp")
        summarize_replay("bonus1_l3_autochess")
        summarize_replay("bonus2_l4_snowball")

        print("=== 3. Special Comedy Replays: L5 bomber self-wipe & L3 cavalry stuck ===")
        # L5 bomber self-wipe: 14 firecracker bombers (cost 490 <= 500) placed close in L5 deploy zone
        # (authentic reproduction of her thinking-record experiment: "炮仗兵连锁殉爆 8.6s 团灭自己, Boss 4000/4000")
        bombers_deploy = tmp / "l5_bombers.json"
        b_units = []
        for row in range(2):
            for col in range(7):
                b_units.append({"type": "炮仗兵", "x": -3.0 + col * 1.0, "z": 6.0 + row * 1.0, "stance": "自由"})
        bombers_deploy.write_text(json.dumps({"units": b_units}, ensure_ascii=False), encoding="utf-8")
        # Run with formal commander first (if it holds until 7.2s, bombers wait for cavalry & chain-explode!)
        d_b = run_wrp("l5_bomber_selfwipe", levels / "第5关_镇山兽.json", [bombers_deploy], [bins["sn"]], ["SenseNova"])
        summarize_replay("l5_bomber_selfwipe")
        print("    L5 bomber teams:", d_b.get("teams"))

        # Check Boss HP after bomber wipe via replay events
        rp_b = RP.load(str(OUT / "l5_bomber_selfwipe.wrp"))
        boss_dmg = sum(e.get("dmg", 0) for e in rp_b.events if e.get("t") == "hit" and rp_b.info.get(e.get("v"), {}).get("kind") == "boss")
        print(f"    L5 bomber total dmg to Boss = {boss_dmg:.1f} (remaining ≈ {4000 - boss_dmg:.1f})")

        # L3 cavalry stuck on west gravel ramp: 6w shield + 1 cav + rest shield (6*25+80+6*25=380 <= 450)
        cav_deploy = tmp / "l3_cav.json"
        c_units = [
            {"type": "骑兵", "x": -2.0, "z": 6.0, "stance": "自由"},
            {"type": "盾卫", "x": -3.5, "z": 7.0, "stance": "自由"},
            {"type": "盾卫", "x": -1.0, "z": 7.0, "stance": "自由"},
            {"type": "盾卫", "x": 1.0, "z": 7.0, "stance": "自由"},
            {"type": "盾卫", "x": 3.5, "z": 7.0, "stance": "自由", "tag": "east"},
            {"type": "盾卫", "x": 5.0, "z": 7.0, "stance": "自由", "tag": "east"},
            {"type": "盾卫", "x": -5.0, "z": 7.0, "stance": "自由"},
        ]
        cav_deploy.write_text(json.dumps({"units": c_units}, ensure_ascii=False), encoding="utf-8")
        run_wrp("l3_cav_stuck", levels / "第3关_拔炮台.json", [cav_deploy], [bins["sn"]], ["SenseNova"])
        summarize_replay("l3_cav_stuck")

        print("=== 4. Formal 1v1 & 4-Way Melee Highlight Replays ===")
        run_wrp("duel_sn_qwen_sakura", maps / "樱丘.json", [SUB_FORMAL / "duel.json", BOTS / "qwen4-max-preview" / "duel.json"], [bins["sn"], bins["qwen"]], ["SenseNova", "Qwen4"])
        run_wrp("duel_sn_qwen_river", maps / "河心洲.json", [SUB_FORMAL / "duel.json", BOTS / "qwen4-max-preview" / "duel.json"], [bins["sn"], bins["qwen"]], ["SenseNova", "Qwen4"])
        run_wrp("duel_sn_deepseek_sakura", maps / "樱丘.json", [SUB_FORMAL / "duel.json", BOTS / "deepseek-v4.1-flash" / "duel.json"], [bins["sn"], bins["deepseek"]], ["SenseNova", "DeepSeek"])
        run_wrp("duel_sn_hydrogen_river", maps / "河心洲.json", [SUB_FORMAL / "duel.json", BOTS / "gemini-4-hydrogen" / "duel.json"], [bins["sn"], bins["hydrogen"]], ["SenseNova", "Hydrogen"])
        run_wrp(
            "melee_sn_tide",
            maps / "涨潮沙洲.json",
            [SUB_FORMAL / "melee.json", BOTS / "gpt-6.2-sol" / "melee.json", BOTS / "gemini-4-hydrogen" / "melee.json", BOTS / "doubao-seed-evolving" / "melee.json"],
            [bins["sn"], bins["sol"], bins["hydrogen"], bins["doubao"]],
            ["SenseNova", "Sol", "Hydrogen", "豆包"],
        )
        summarize_replay("melee_sn_tide")
        print("DONE exporting all EP10 replays!")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
