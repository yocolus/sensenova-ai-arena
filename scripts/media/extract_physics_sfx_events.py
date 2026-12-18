#!/usr/bin/env python3
"""从 3D 回放与官方 theater3d.js 时间重映射引擎提取逐帧精确的断杆/坍塌/落水 SFX 事件表。

输出 `video_ep09/renders/physics_sfx_events.json`，供 `build_mix_and_roughcut.py` 在
3D 画面发生断裂、崩塌或车体/桥板入水的精确帧时刻叠加对应 Mixkit 物理音效。
"""
from __future__ import annotations

import json
import mimetypes
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent.parent
EP09_DIR = ROOT / "video_ep09"
REPLAY_DIR = EP09_DIR / "replays"
RENDER_DIR = EP09_DIR / "renders"

# Locate official theater3d renderer
def _find_theater3d_dir() -> Path:
    candidates = [
        Path(os.environ.get("MEOW_ARENA_DIR", "")) / "bridge/renderer/src",
        ROOT.parent / "meow-ai-arena/bridge/renderer/src",
        Path.home() / "Downloads/meow-ai-arena/bridge/renderer/src",
        ROOT / "bridge/renderer/src",
    ]
    for c in candidates:
        if (c / "theater3d.html").is_file() and (c / "theater3d.js").is_file():
            return c
    raise FileNotFoundError("未找到 theater3d.html / theater3d.js，请设置 MEOW_ARENA_DIR")


def main() -> None:
    here = _find_theater3d_dir()
    renderer_root = here.parent
    three_dir = Path(os.environ.get("A12_THREE_DIR") or (renderer_root / "node_modules" / "three"))
    origin = "http://bridge3d.local"
    font_path = os.environ.get("A12_FONT")
    if not font_path:
        for cand in (
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ):
            if Path(cand).is_file():
                font_path = cand
                break

    cfg_path = EP09_DIR / "render_clips.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    clips = cfg["clips"]

    def serve(route):
        path = unquote(urlparse(route.request.url).path)
        if path == "/font/main":
            fp = Path(font_path) if font_path and Path(font_path).is_file() else None
        elif path.startswith("/three/"):
            fp = (three_dir / path[len("/three/"):]).resolve()
            if not str(fp).startswith(str(three_dir.resolve())):
                fp = None
        else:
            fp = (here / (path.lstrip("/") or "theater3d.html")).resolve()
            if not str(fp).startswith(str(here.resolve())):
                fp = None
        if not fp or not fp.is_file():
            route.fulfill(status=404, body="not found " + path)
            return
        ct = "text/javascript" if str(fp).endswith(".js") else (mimetypes.guess_type(str(fp))[0] or "application/octet-stream")
        route.fulfill(status=200, body=fp.read_bytes(), headers={"Content-Type": ct})

    from playwright.sync_api import sync_playwright

    events_by_clip: dict[str, list[dict]] = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pg.route(origin + "/**", serve)
        pg.goto(f"{origin}/theater3d.html?ss=1&fps=30&ao=0")
        pg.wait_for_function("window.THEATER3D && window.THEATER3D.ready", timeout=60000)

        for idx, clip in enumerate(clips):
            clip_name = clip["name"]
            replay_path = REPLAY_DIR / Path(clip["file"]).name
            replay = json.loads(replay_path.read_text(encoding="utf-8"))
            clip_cfg = {k: v for k, v in clip.items() if k not in ("name", "analysis", "file")}
            clip_cfg["replay"] = replay
            prog = {"fade": 0, "clips": [clip_cfg]}
            info = pg.evaluate("p => THEATER3D.setProgram(p)", prog)
            cmeta = info["clips"][0]
            t0 = float(cmeta["t0"])
            t1 = float(cmeta["t1"])
            vdur = float(cmeta["vdur"])

            raw_evs: list[dict] = []
            # 1) Parse BREAK events
            MAT_ORDER = ("road", "wood", "steel", "cable", "spring", "hydraulic")
            members = replay.get("members", [])
            break_times: list[tuple[float, str]] = []
            twig_alt = 0
            for ev_str in replay.get("events", []):
                parts = str(ev_str).split()
                if len(parts) >= 3 and parts[1] == "BREAK":
                    sim_t = float(parts[0])
                    if not (t0 - 0.05 <= sim_t <= t1 + 0.05):
                        continue
                    mid = int(parts[2])
                    mat = "wood"
                    if 0 <= mid < len(members):
                        m_entry = members[mid]
                        if isinstance(m_entry, dict):
                            mat = m_entry.get("mat", "wood")
                        elif isinstance(m_entry, (list, tuple)) and len(m_entry) >= 3:
                            m_val = m_entry[2]
                            mat = MAT_ORDER[m_val] if isinstance(m_val, int) and 0 <= m_val < len(MAT_ORDER) else str(m_val)
                    frame = int(pg.evaluate(f"THEATER3D.frameOf(0, {sim_t})"))
                    vid_s = round(max(0.0, min(vdur - 0.05, frame / 30.0)), 3)
                    if mat in ("steel", "hydraulic"):
                        sfx_id = 2980
                        cat = "metal"
                    else:
                        sfx_id = 2945 if (twig_alt % 2 == 0) else 2943
                        twig_alt += 1
                        cat = "wood"
                    raw_evs.append({"t_s": vid_s, "sim_t": round(sim_t, 3), "sfx": sfx_id, "kind": f"break_{mat}", "cat": cat, "vol_db": -9})
                    break_times.append((vid_s, mat))

            # Add structural collapse boom (2958) when >=4 breaks happen in a 0.8s burst
            break_times.sort()
            last_boom = -10.0
            for i in range(len(break_times)):
                bt0 = break_times[i][0]
                cluster = [b for b in break_times[i:] if b[0] - bt0 <= 0.8]
                if len(cluster) >= 4 and bt0 - last_boom >= 1.8:
                    raw_evs.append({"t_s": bt0, "sim_t": None, "sfx": 2958, "kind": "collapse_cluster", "cat": "collapse", "vol_db": -7})
                    last_boom = bt0

            # 2) Parse vehicle failure / water splash events
            vehs = (replay.get("result") or {}).get("vehicles") or replay.get("vehicles") or []
            for v in vehs:
                if not isinstance(v, dict):
                    continue
                if int(v.get("status", 0)) == 3 and "t" in v:
                    sim_t = float(v["t"])
                    if t0 - 0.05 <= sim_t <= t1 + 0.05:
                        frame = int(pg.evaluate(f"THEATER3D.frameOf(0, {sim_t})"))
                        vid_s = round(max(0.0, min(vdur - 0.05, frame / 30.0)), 3)
                        is_comedy = ("L4" in clip_name or "fail" in clip_name)
                        sfx_id = 2884 if ("L4" in clip_name) else 1311
                        raw_evs.append({"t_s": vid_s, "sim_t": round(sim_t, 3), "sfx": sfx_id, "kind": "vehicle_fail", "cat": "splash", "vol_db": -7 if is_comedy else -8})

            # L4 hydraulic leaf flip hits water around sim_t=3.0s
            if clip_name == "clip04_L4_hydraulic_flip" and not any(e["cat"] == "splash" and e["t_s"] < 8.0 for e in raw_evs):
                frame = int(pg.evaluate("THEATER3D.frameOf(0, 3.05)"))
                vid_s = round(max(0.0, min(vdur - 0.05, frame / 30.0)), 3)
                raw_evs.append({"t_s": vid_s, "sim_t": 3.05, "sfx": 2884, "kind": "leaf_flip_splash", "cat": "splash", "vol_db": -7})

            # Deduplicate with 150ms minimum gap per sound category
            raw_evs.sort(key=lambda x: (x["t_s"], x["cat"]))
            last_cat_t: dict[str, float] = {}
            deduped: list[dict] = []
            for e in raw_evs:
                cat = e["cat"]
                if e["t_s"] - last_cat_t.get(cat, -10.0) >= 0.15:
                    deduped.append({k: v for k, v in e.items() if k != "cat"})
                    last_cat_t[cat] = e["t_s"]

            events_by_clip[clip_name] = deduped
            print(f"  {clip_name:36s} vdur={vdur:5.1f}s -> {len(deduped):2d} physics SFX events")

        br.close()

    # Derive split-screen clip events
    if "clip06_L7_main_analysis" in events_by_clip:
        events_by_clip["clip_split_opus_analysis"] = list(events_by_clip["clip06_L7_main_analysis"])
    if "clip06b_L7_main_vs_opus_sync" in events_by_clip:
        events_by_clip["clip_split_opus_slowmo"] = [
            {**e, "t_s": round(e["t_s"], 3)}
            for e in events_by_clip["clip06b_L7_main_vs_opus_sync"]
        ]

    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    out_json = RENDER_DIR / "physics_sfx_events.json"
    out_json.write_text(json.dumps(events_by_clip, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✅ 已保存逐帧物理音效事件表 -> {out_json}")


if __name__ == "__main__":
    main()
