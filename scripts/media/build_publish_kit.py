#!/usr/bin/env python3
"""B 站独立投稿封面（1920×1080）与发布文案包生成器（EP09 + EP11 独立正片）。

产出：
- video_ep09/output/EP09_cover_16x9.png 与 video_ep09/PUBLISH_GUIDE.md
- video_ep11/output/EP11_cover_16x9.png 与 video_ep11/PUBLISH_GUIDE.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "media"))
from render_data_cards import (  # noqa: E402
    BG,
    BORDER,
    CRIMSON,
    CYAN,
    GOLD,
    GREEN,
    MUTED,
    PANEL,
    PANEL_ALT,
    S,
    TEXT,
    VIOLET,
    W,
    H,
    font,
    save_card,
)


def make_cover(
    badge: str,
    title_top: str,
    title_bottom: str,
    big_tag: str,
    sub_bullets: list[str],
    sprite_path: Path,
    accent: str,
    out_png: Path,
):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    # Atmospheric framing & diagonal accent panels
    d.rounded_rectangle([32 * S, 32 * S, (W - 32) * S, (H - 32) * S], radius=28 * S, fill=PANEL, outline=accent, width=4 * S)
    d.rounded_rectangle([54 * S, 54 * S, 1180 * S, (H - 54) * S], radius=22 * S, fill="#161224", outline=BORDER, width=2 * S)

    # Top pill badge
    bf = font(30, True)
    bw = int(d.textlength(badge, font=bf) / S) + 56
    d.rounded_rectangle([84 * S, 86 * S, (84 + bw) * S, 146 * S], radius=28 * S, fill=accent)
    d.text(((84 + bw // 2) * S, 116 * S), badge, fill=TEXT, font=bf, anchor="mm")

    # Right highlight pill next to badge
    tf = font(30, True)
    tw = int(d.textlength(big_tag, font=tf) / S) + 48
    d.rounded_rectangle([(84 + bw + 20) * S, 86 * S, (84 + bw + 20 + tw) * S, 146 * S], radius=28 * S, fill=PANEL_ALT, outline=GOLD, width=3 * S)
    d.text(((84 + bw + 20 + tw // 2) * S, 116 * S), big_tag, fill=GOLD, font=tf, anchor="mm")

    # Massive two-line hook headline (mobile-readable)
    d.text((84 * S, 265 * S), title_top, fill=GOLD, font=font(76, True), anchor="lm")
    d.text((84 * S, 388 * S), title_bottom, fill=TEXT, font=font(64, True), anchor="lm")

    # Accent divider
    d.rounded_rectangle([84 * S, 466 * S, 420 * S, 476 * S], radius=5 * S, fill=accent)

    # Three bold metric cards on bottom-left
    y = 525
    for idx, line in enumerate(sub_bullets[:3]):
        col = GOLD if idx == 0 else (CYAN if idx == 1 else GREEN)
        d.rounded_rectangle([84 * S, y * S, 1140 * S, (y + 130) * S], radius=18 * S, fill=PANEL_ALT, outline=col if idx == 0 else BORDER, width=3 * S if idx == 0 else 2 * S)
        d.text((120 * S, (y + 65) * S), line, fill=TEXT, font=font(36, True), anchor="lm")
        y += 155

    # Right portrait backdrop + Nova-chan large transparent expression
    d.rounded_rectangle([1205 * S, 54 * S, (W - 54) * S, (H - 54) * S], radius=22 * S, fill="#241326", outline=accent, width=3 * S)
    d.text((((1205 + W - 54) // 2) * S, 118 * S), "AI 算法对抗大赛 · 踢馆实测", fill=MUTED, font=font(28, True), anchor="mm")
    if sprite_path.is_file():
        spr = Image.open(sprite_path).convert("RGBA")
        panel_w = (W - 54 - 1205) * S
        box_h = (H - 54 - 150) * S
        scale = min(panel_w / max(1, spr.width), box_h / max(1, spr.height)) * 1.12
        nw, nh = int(spr.width * scale), int(spr.height * scale)
        rs = spr.resize((nw, nh), Image.Resampling.LANCZOS)
        # Crop softly to inner portrait box so hair tips don't bleed past panel border
        px = 1205 * S + (panel_w - nw) // 2
        py = (H - 54) * S - nh
        layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        layer.alpha_composite(rs, (px, py))
        mask = Image.new("L", (W * S, H * S), 0)
        ImageDraw.Draw(mask).rounded_rectangle([1208 * S, 57 * S, (W - 57) * S, (H - 57) * S], radius=20 * S, fill=255)
        img_rgba = img.convert("RGBA")
        img = Image.composite(Image.alpha_composite(img_rgba, layer), img_rgba, mask).convert("RGB")
        d = ImageDraw.Draw(img)

    # Bottom-right label tag on portrait
    d.rounded_rectangle([1235 * S, 920 * S, (W - 84) * S, 996 * S], radius=18 * S, fill="#12101B", outline=CRIMSON, width=3 * S)
    d.text((((1235 + W - 84) // 2) * S, 958 * S), "商汤日日新 SenseNova 6.9 Flash", fill=TEXT, font=font(30, True), anchor="mm")

    save_card(img, out_png)
    print(f"✅ 已生成封面: {out_png}")


EP09_GUIDE = """# EP09《造桥大赛》B 站独立视频发布指南（第 1 期）

> 本期作为**独立视频第 1 期**直接投稿（不采用 P1+P2 分 P）。封面图位于 `video_ep09/output/EP09_cover_16x9.png`。

## 1. 推荐标题（3 选 1）
1. **看腻了眩晕瘫坐？拉商汤日日新踢馆造桥大赛：自己吓交卷六次后，删 75 杆居然扛住 Opus 5.5？！**
2. **少用 50 分钟、进攻交白卷，却靠番外杀进国产第 1？SenseNova 6.9 Flash 踢馆第 9 集造桥大赛！**
3. **【AI 算法对抗大赛二创】把商汤日日新丢进造桥大赛：全程不看表提前交卷，然后把 Opus 砸懵了**

## 2. 分区与标签
- **推荐分区**：科技 → 计算机技术 / 人工智能（或 知识 → 科学科普）
- **推荐标签**：`AI无限竞技场`、`AI算法对抗大赛`、`人工智能`、`造桥`、`商汤日日新`、`SenseNova`、`大模型评测`、`AI娘`、`编程`

## 3. 视频简介（直接复制粘贴）
```text
借 @喵了个猫了个咪了个猫 开源的《AI 算法对抗大赛》第 9 集《造桥大赛》官方引擎，我们用 2026 年 12 月 14 日发布的「商汤日日新 SenseNova 6.9 Flash」（小浣熊客户端限时免费）跑了一次全流程同口径踢馆挑战——不改裁判、不看对手源码、不作弊，跑成什么样就放什么样！

⏱ 本期看点：
- 全新原创视觉造型（Nova 娘）华丽亮相
- 正赛 39 分 42 秒、全程没敲 date 看表，先后三次脑补倒计时快烧干吓得提前交卷（实际只过 19 分钟 / 31 分钟 / 总用时 39 分 42 秒）
- L4 液压桥 3 秒翻进水里后在 notes 里认真怀疑“文档写错了”
- 真实番外加时提醒“还剩 50 分钟”后：16 分 42 秒狂刷 4,295 次仿真，砍掉 1 层（少用 75 根杆）反而以 97.9% 极限受压 0 断杆硬扛住 Opus 5.5，冲上参照第 6（国产第 1）！

📦 本踢馆全部存档、代码、3D 回放与深度分析开源地址：
https://github.com/yocolus/sensenova-ai-arena

🙏 原比赛开源基线与致谢：
原比赛规则、物理引擎、3D 渲染器与客串角色立绘均来自：
https://github.com/chen-006/meow-ai-arena （MIT License）
角色形象设计参考：小叶子XIYZ（B站）；美术和制作：喵了个猫了个咪了个猫
（新形象参考自小叶子XIYZ的设计，由节目组制作）
腾讯混元 Hy4 形象与立绘作者：ZipZipPipe（Pixiv 150718881，经 shuaizenge/ai-girls 收录，按作者公开分享声明署名使用）

🎵 背景音乐与音效（Mixkit Free License, mixkit.co/license）：
- Funkee Monkeee (1140) — Michael Ramir C., Mixkit
- Funky Martian (1029) — Michael Ramir C., Mixkit
- Gummies (1142) — Michael Ramir C., Mixkit
- Bold and Brash (62) — Ahjay Stelino, Mixkit
- Rising Forest (471) — Diego Nava, Mixkit
```

## 4. 置顶评论建议
> 第 1 期《造桥大赛》全部正赛/番外提交与 L4 翻水原档都已经开源放在 `github.com/yocolus/sensenova-ai-arena` 了，欢迎大家去复测！被时间表吓过六次之后，**下一期第 11 集《回旋镖大作战》（OA 争霸·上）** 她开局第一分钟就手搓了 `clock.json`……记得关注追更，下期想看哪个模型或赛题也欢迎评论区点菜！
"""

EP11_GUIDE = """# EP11《回旋镖大作战》B 站独立视频发布指南（第 2 期）

> 本期作为**独立视频第 2 期**直接投稿（不采用 P1+P2 分 P）。封面图位于 `video_ep11/output/EP11_cover_16x9.png`。

## 1. 推荐标题（3 选 1）
1. **【AI 回旋镖踢馆】仅 298 行全榜最短代码！Windows 实测 1,664 局零超时，多人混战冲进前十！**
2. **被上集吓出看表后遗症，这把开局先搓 clock.json！SenseNova 6.9 Flash 踢馆第 11 集回旋镖**
3. **单步仅 1.02 毫秒、免费写完 298 行 C++：砍自己飞镖开局，混战反杀 DeepSeek 与 Kimi！**

## 2. 分区与标签
- **推荐分区**：科技 → 计算机技术 / 人工智能
- **推荐标签**：`AI无限竞技场`、`AI算法对抗大赛`、`人工智能`、`回旋镖大作战`、`商汤日日新`、`SenseNova`、`C++`、`Blender`、`AI娘`

## 3. 视频简介（直接复制粘贴）
```text
系列第 2 期！承接上期《造桥》被时间表吓交卷六次的阴影，我们带「商汤日日新 SenseNova 6.9 Flash」（小浣熊客户端限时免费）正式挑战 @喵了个猫了个咪了个猫 开源的第 11 集《回旋镖大作战》，并给她装上了专属 607 积木 Blender 体素小人真身！

⏱ 本期核验数据（GitHub Actions windows-2025 官方 arena.exe `--full` 1,664 局终验）：
- 最终 bot.cpp 仅 298 行（14 位选手全榜最短，仅 Carbon 七分之一），第 0 步 51.42 ms、常规单步最高 1.02 ms，1,664 局 0 超时 / 0 崩溃
- 综合个人实力值 -105.9（第 12 / 14 名），其中单挑 -152.8、四人混战飙升至 -59.0（反超千问与 Kimi 冲进全榜第 10！）
- 四人混战正赢第 6 名 Hydrogen（46-6-44）、第 9 名 DeepSeek（46-5-45）、第 10 名 Kimi（50-4-42），双杀 MiMo 与豆包，单挑还从榜首 Astra 破零啃下 1 胜（1-0-95）！
- 真实坦诚复盘：从早期 v7 拔刀砍自己飞镖、v6 内战窝里横踩坑，到把 416 局小样本加测 4 倍到 1,664 局的纠偏对照

📦 298 行源码、1,664 局官方 Windows CI 报告与深度剖析开源地址：
https://github.com/yocolus/sensenova-ai-arena

🙏 原比赛开源基线与致谢：
原比赛规则、Windows 裁判 arena.exe、3D Blender 渲染器与客串角色立绘均来自：
https://github.com/chen-006/meow-ai-arena （MIT License）
角色形象设计参考：小叶子XIYZ（B站）；美术和制作：喵了个猫了个咪了个猫
（新形象参考自小叶子XIYZ的设计，由节目组制作）

🎵 背景音乐与音效（Mixkit Free License, mixkit.co/license）：
- Funkee Monkeee (1140) — Michael Ramir C., Mixkit
- Funky Martian (1029) — Michael Ramir C., Mixkit
- Gummies (1142) — Michael Ramir C., Mixkit
- Bold and Brash (62) — Ahjay Stelino, Mixkit
- Rising Forest (471) — Diego Nava, Mixkit
```

## 4. 置顶评论建议
> 为保证严谨，我们最初跑 416 局单挑赢过 Kimi 后又在 GitHub Actions 开了 `--full` 跑满 **1,664 局**（每位对手 96 局单挑 + 96 局混战），结果既看到了单挑回归 42-54 的真实均值，也意外发现 298 行在**四人混战里飙到了 -59.0 冲进全榜前十**！完整源码和报告都在 `github.com/yocolus/sensenova-ai-arena`，下一期直接上纯 Python 的第 14 集《电梯埋雷》第二阶段找雷！
"""


def build_for_ep(ep: str):
    expr_dir = ROOT / "art/sensenova-chan/06_视频立绘与表情/expressions/SenseNova"
    if ep == "ep09":
        out_dir = ROOT / "video_ep09/output"
        out_dir.mkdir(parents=True, exist_ok=True)
        make_cover(
            badge="第 1 期 · 造桥踢馆",
            title_top="少用50分钟 · 吓交卷6次",
            title_bottom="番外砍75杆反杀 Opus！",
            big_tag="小浣熊限时免费实测",
            sub_bullets=[
                "正赛 39m42s：三次没看表提前打包",
                "番外 16 分钟狂刷 4,295 次冲上国产第 1",
                "97.9% 极限受压 0 断杆硬扛 Claude Opus",
            ],
            sprite_path=expr_dir / "震惊.png",
            accent=CRIMSON,
            out_png=out_dir / "EP09_cover_16x9.png",
        )
        (ROOT / "video_ep09/PUBLISH_GUIDE.md").write_text(EP09_GUIDE, encoding="utf-8")
        print(f"✅ 已写入发布指南: {ROOT / 'video_ep09/PUBLISH_GUIDE.md'}")
    else:
        out_dir = ROOT / "video_ep11/output"
        out_dir.mkdir(parents=True, exist_ok=True)
        make_cover(
            badge="第 2 期 · 回旋镖踢馆",
            title_top="298行最短 · 单步1.02ms",
            title_bottom="1,664局混战冲进前十！",
            big_tag="607 体素真身出战",
            sub_bullets=[
                "开局手搓 clock.json：未满 60 分钟不交卷",
                "混战 -59.0 正赢 Hydrogen / DeepSeek / Kimi",
                "单挑破零啃下榜首 Astra · 全程 0 超时",
            ],
            sprite_path=expr_dir / "得意.png",
            accent=CYAN,
            out_png=out_dir / "EP11_cover_16x9.png",
        )
        (ROOT / "video_ep11/PUBLISH_GUIDE.md").write_text(EP11_GUIDE, encoding="utf-8")
        print(f"✅ 已写入发布指南: {ROOT / 'video_ep11/PUBLISH_GUIDE.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ep", choices=["ep09", "ep11", "all"], default="all")
    args = ap.parse_args()
    if args.ep in ("ep09", "all"):
        build_for_ep("ep09")
    if args.ep in ("ep11", "all"):
        build_for_ep("ep11")


if __name__ == "__main__":
    main()
