#!/usr/bin/env python3
"""从 chen-006/meow-ai-arena 同步客串 AI 娘 MIT 透明底表情差分至 art/guest_expressions/。

支持：
- art/v2/expressions/{DeepSeek,Kimi,Opus,Grok,MiMo,Qwen,Gemini,GLM}/（自动去掉 01_..12_ 前缀）
- art/expressions/{GPT_大_Astra -> Astra, GPT_小_Sol -> Sol}/
- 自动生成 art/guest_expressions/ATTRIBUTIONS.md（含小叶子XIYZ、喵了个猫了个咪了个猫 MIT 与原仓链接）
- 若豆包未收录于原仓，写入说明允许用户自行放入 art/guest_expressions/豆包/
"""
from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_ROOT = ROOT / "art" / "guest_expressions"
REPO = "chen-006/meow-ai-arena"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/main"

V2_ROLES = ["DeepSeek", "Kimi", "Opus", "Grok", "MiMo", "Qwen", "Gemini", "GLM"]
V1_ROLE_MAP = {
    "Astra": "GPT_大_Astra",
    "Sol": "GPT_小_Sol",
}
OUTFIT_ROLE_MAP = {
    "豆包": ("art/outfits/elevator/豆包/格子衫", True),
}

ATTRIBUTIONS_TEXT = """# 客串 AI 娘立绘与表情差分署名说明（MIT License）

本目录下的客串角色透明底表情差分均自动同步自开源仓库 [`chen-006/meow-ai-arena`](https://github.com/chen-006/meow-ai-arena)（MIT License）：

- **角色形象设计参考**：小叶子XIYZ（B 站）
- **美术和制作**：喵了个猫了个咪了个猫
- **规范声明**（源自原仓 `art/README.md`）：新形象参考自小叶子XIYZ 的设计，由节目组制作。

## 说明

- `DeepSeek/`、`Kimi/`、`Opus/`、`Grok/`、`MiMo/`、`Qwen/`、`Gemini/`、`GLM/` 同步自原仓 `art/v2/expressions/`（已去掉文件名前的 `01_`–`12_` 序号前缀，方便按表情名直接索引）。
- `Astra/`、`Sol/` 同步自原仓 `art/expressions/GPT_大_Astra/` 与 `GPT_小_Sol/`。
- `豆包/` 同步自原仓 `art/outfits/elevator/豆包/格子衫/`（已去掉 `01_`–`12_` 前缀，齐套 12 表情透明底 PNG）。
- `混元/`（腾讯混元 Hy4）：设计基准与原图立绘作者为 **ZipZipPipe**（Pixiv [150718881](https://www.pixiv.net/artworks/150718881) P4，经开源归档 [`shuaizenge/ai-girls`](https://github.com/shuaizenge/ai-girls) 收录，依据作者公开分享与二创声明 `author_sharing_statement` 规范署名使用；本地已做白底抠图与头像裁切）。
"""


def gh_list_dir(repo_subpath: str) -> list[dict]:
    cmd = ["gh", "api", f"repos/{REPO}/contents/{repo_subpath}"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if r.returncode != 0:
        raise RuntimeError(f"gh api failed for {repo_subpath}: {r.stderr.strip()}")
    return json.loads(r.stdout)


def download_bytes(url: str) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    safe_path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/")
    safe_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, safe_path, parsed.query, parsed.fragment))
    req = urllib.request.Request(safe_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def sync_role(role: str, remote_dir: str, strip_prefix: bool) -> tuple[int, int]:
    dst_dir = OUT_ROOT / role
    dst_dir.mkdir(parents=True, exist_ok=True)
    items = gh_list_dir(remote_dir)
    tasks = []
    skipped = 0
    for item in items:
        if item.get("type") != "file" or not item["name"].lower().endswith(".png"):
            continue
        name = item["name"]
        clean_name = re.sub(r"^\d+_", "", name) if strip_prefix else name
        dst = dst_dir / clean_name
        if dst.is_file() and dst.stat().st_size > 512:
            skipped += 1
            continue
        url = item.get("download_url") or f"{RAW_BASE}/{remote_dir}/{name}"
        tasks.append((url, dst))

    downloaded = 0
    if tasks:
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(download_bytes, url): dst for url, dst in tasks}
            for fut in as_completed(futs):
                dst = futs[fut]
                dst.write_bytes(fut.result())
                downloaded += 1
    return downloaded, skipped


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "豆包").mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "ATTRIBUTIONS.md").write_text(ATTRIBUTIONS_TEXT, encoding="utf-8")

    total_dl = 0
    total_sk = 0
    for role in V2_ROLES:
        dl, sk = sync_role(role, f"art/v2/expressions/{role}", strip_prefix=True)
        total_dl += dl
        total_sk += sk
        print(f"[同步] {role}: 新增 {dl} 张，复用 {sk} 张")

    for role, folder in V1_ROLE_MAP.items():
        dl, sk = sync_role(role, f"art/expressions/{folder}", strip_prefix=False)
        total_dl += dl
        total_sk += sk
        print(f"[同步] {role}: 新增 {dl} 张，复用 {sk} 张")

    for role, (rdir, strip_pref) in OUTFIT_ROLE_MAP.items():
        dl, sk = sync_role(role, rdir, strip_prefix=strip_pref)
        total_dl += dl
        total_sk += sk
        print(f"[同步] {role}: 新增 {dl} 张，复用 {sk} 张")

    print(f"\n✅ 客串表情同步完成（新增 {total_dl}，复用 {total_sk}），署名文档见 {OUT_ROOT / 'ATTRIBUTIONS.md'}")


if __name__ == "__main__":
    main()
