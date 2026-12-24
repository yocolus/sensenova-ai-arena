# -*- coding: utf-8 -*-
"""Nova 娘 / SenseNova（正式形象 v2 · 对齐喵喵第 13 集 voxfight 格斗/足球精修身材，hz=9 + long_legs(1)）：
深紫棕 → 绯红渐变大波浪长发（V 形收尖 + 纵向深色发丝 + 垂过下巴渐变长鬓 + 头顶弧形呆毛），
圆绒棕白浣熊耳（深棕外廓 + 米白内缘 + 灰粉耳心），左额前（+X）绯红 ∞ 发卡；
白衬衫绯红领带与领带结、深紫蓝高腰背带短裤（chamfer 柔边 + 左腰青紫像素吊坠），
敞开式纯白实验大褂（背后燕尾开衩给蓬松环纹浣熊大尾让位，绯红翻领/红袖口/红边口袋）；
不对称腿饰（左腿 footA 透黑过膝袜 + 绯红袜圈；右腿 footB 露肤大腿 + 白色中筒袜 + 红杠），绯红系带短靴；
4 套动态大眼表情（VF.face：open/tight/happy/fierce）+ 队伍围巾。"""
from voxkit import Model, head, team_scarf, FRONT, BACK, PX, NX
import voxfight as VF

KEY = "sensenova"
LABEL = "SenseNova"
COLOR = "#C82D42"
NOTES = ("绯红", ["深紫棕渐绯红长发 · ∞ 发卡", "圆绒浣熊耳 · 环纹大尾", "红袖白大褂 · 吊带短裤 · 鸳鸯袜"])
PAL = dict(
    hair="#442D3D",
    hair_d="#2B1B27",
    hair_mid="#7E2B46",
    hair_tip="#D03A5A",
    hair_hi="#78526A",
    ear_dark="#463835",
    ear_rim="#F0E9E2",
    ear_in="#CFAEA9",
    tail_dark="#3E312E",
    tail_light="#E6DDD1",
    coat="#F6F5F9",
    coat_s="#E3E2EC",
    white="#FFFFFF",
    red="#C82D42",
    red_l="#E84B62",
    red_d="#961D2E",
    shorts="#322742",
    shorts_l="#46385B",
    strap="#221A2E",
    stocking="#3C2F34",
    sock="#F7F7FA",
    boot="#8E2032",
    sole="#351A20",
    cyan="#5CE1E6",
    violet="#9B6BFF",
)


def build(team=None):
    c = PAL
    M = Model(KEY, hz=9)
    VF.fighter(M)
    hz = M.hz
    B = M.part("body")

    # ---- 深紫蓝高腰背带短裤（z=3..6，柔化倒角）
    B.box(-3, 3, -2, 3, 3, 5, c["shorts"]).chamfer(-3, 3, -2, 3, 3, 5)
    B.box(-2, 2, -1, 2, 5, 6, c["shorts"])
    B.slab(-2.1, 2.1, -2.06, -1.94, 4.75, 5.02, c["shorts_l"])          # 短裤腰边细高光

    # ---- 白衬衫 + 绯红领带 + 两条背带（z=6..9）
    B.box(-2, 2, -1, 2, 6, 9, c["white"])
    B.faces(-2, -1, -1, 0, 6, 9, FRONT, c["strap"]).faces(1, 2, -1, 0, 6, 9, FRONT, c["strap"])
    B.faces(-2, -1, 1, 2, 6, 9, BACK, c["strap"]).faces(1, 2, 1, 2, 6, 9, BACK, c["strap"])
    B.slab(-1.68, -1.18, -1.12, -0.96, 5.55, 6.08, c["white"])          # 左/右金属背带扣
    B.slab(1.18, 1.68, -1.12, -0.96, 5.55, 6.08, c["white"])
    B.slab(-0.34, 0.34, -1.16, -0.96, 6.15, 8.35, c["red"])             # 绯红领带
    B.slab(-0.48, 0.48, -1.20, -0.96, 8.15, 8.75, c["red_d"])           # 领带结
    B.slab(-0.22, 0.22, -1.20, -1.04, 6.00, 6.30, c["red_l"])           # 领带尖

    # ---- 敞开式纯白实验大褂（左右前襟 + 背后下摆燕尾开衩给环纹大尾让位）
    B.box(-3, -2, -1, 3, 3, 9, c["coat"])                               # 右前襟（-X）
    B.box(2, 3, -1, 3, 3, 9, c["coat"])                                 # 左前襟（+X）
    B.box(-2, 2, 2, 3, 3, 9, c["coat_s"])                               # 后背大褂
    B.cut(-1, 1, 2, 3, 3, 5)                                            # 背后燕尾开衩
    # 大褂红翻领、红边口袋与底摆装饰
    B.slab(-2.45, -1.85, -1.14, -0.96, 7.2, 8.85, c["red"])
    B.slab(1.85, 2.45, -1.14, -0.96, 7.2, 8.85, c["red"])
    B.slab(-3.08, -2.02, -1.08, 0.25, 3.85, 4.18, c["red"])             # 右口袋红边
    B.slab(2.02, 3.08, -1.08, 0.25, 3.85, 4.18, c["red"])               # 左口袋红边
    B.slab(-3.06, -2.02, -1.04, 2.98, 3.02, 3.24, c["coat_s"])          # 下摆压线
    B.slab(2.02, 3.06, -1.04, 2.98, 3.02, 3.24, c["coat_s"])

    # ---- 左腰青紫像素吊坠（+X 侧）
    B.slab(1.55, 2.15, -1.26, -0.98, 4.45, 5.05, c["cyan"])
    B.slab(1.85, 2.42, -1.28, -0.98, 4.15, 4.68, c["violet"])

    # ---- 不对称双腿（voxfight 2×2 粗腿）：左腿 footA(+X) 透黑过膝袜+红袜圈；右腿 footB(-X) 白中筒袜+双红杠
    VF.legs(M, M.skin, c["boot"], h=4, shoe_h=1, sole=c["sole"])
    A = M.parts["footA"]
    A.box(0, 2, -1, 1, 1, 3, c["stocking"])                             # 左腿深棕黑过膝袜
    A.slab(-0.08, 2.08, -1.08, 1.08, 2.68, 3.02, c["red"])              # 过膝袜绯红袜圈
    A.slab(0.45, 1.55, -2.12, -1.96, 0.48, 0.72, c["red_l"])            # 左靴红扣/鞋带
    F = M.parts["footB"]
    F.box(-2, 0, -1, 1, 1, 2, c["sock"])                                # 右腿白中筒袜
    F.slab(-2.08, 0.08, -1.08, 1.08, 1.78, 2.00, c["red"])              # 袜口红杠 1
    F.slab(-2.08, 0.08, -1.08, 1.08, 1.46, 1.62, c["red"])              # 袜口红杠 2
    F.slab(-1.55, -0.45, -2.12, -1.96, 0.48, 0.72, c["red_l"])          # 右靴红扣/鞋带

    # ---- 双臂：纯白实验大褂宽袖 + 绯红袖口（从肩挂在 x=2/-4 外侧，腕口红边）
    VF.arms(M, c["coat"], hand=M.skin, n=5, cuff=c["red"], x=2)
    M.parts["armA"].slab(2.0, 4.08, -1.06, 1.06, hz - 3.12, hz - 2.72, c["red"])
    M.parts["armB"].slab(-4.08, -2.0, -1.06, 1.06, hz - 3.12, hz - 2.72, c["red"])
    M.parts["armA"].slab(3.96, 4.10, -0.5, 0.5, hz - 1.5, hz - 0.5, c["red_l"])  # 袖徽小点缀
    M.parts["armB"].slab(-4.10, -3.96, -0.5, 0.5, hz - 1.5, hz - 0.5, c["red_l"])

    # ---- 头部：深紫棕 → 绯红渐变长发 + 垂过下巴渐变长鬓 + 头顶弧形呆毛（h=6 清爽发冠比例）
    H = head(M, c["hair"], c["hair_hi"], bangs=(-3, -2, 1, 2), bangs2=(-3, 2), h=6)
    VF.sidelocks(M, c["hair"], z0=hz - 3, z1=hz + 4)
    H.tint(-4, 4, -3, -1, hz - 2, hz, c["hair_mid"], only=c["hair"])
    H.tint(-4, 4, -3, -1, hz - 3, hz - 2, c["hair_tip"], only=c["hair"])
    # 弧形小呆毛
    H.put(0, 0, hz + 6, c["hair"]).put(-1, 0, hz + 7, c["hair"]).put(-1, 1, hz + 8, c["hair_mid"])

    # ---- 圆绒浣熊耳（紧实圆润，深棕外廓包住米白内缘与灰粉耳心，无多余侧翼突出）
    for sg in (1, -1):
        def X(x):
            return x if sg > 0 else -x - 1
        x_lo, x_hi = min(X(2), X(3)), max(X(2), X(3))
        H.box(x_lo, x_hi + 1, -1, 1, hz + 5, hz + 8, c["ear_dark"])
        H.slab(x_lo - 0.08, x_hi + 1.08, -1.06, 0.92, hz + 7.55, hz + 8.05, c["ear_rim"])  # 耳尖一抹米白绒边
        H.face(X(2), -1, hz + 6, FRONT, c["ear_in"])
        H.face(X(3), -1, hz + 6, FRONT, c["ear_rim"])
        H.face(X(2), -1, hz + 7, FRONT, c["ear_in"])
        H.face(X(3), -1, hz + 7, FRONT, c["ear_dark"])

    # ---- 左额前（画面右侧 +X）绯红 ∞ 发卡（双环镂空，与立绘同侧）
    H.slab(1.55, 3.25, -3.24, -2.95, hz + 3.30, hz + 4.20, c["red"])
    H.slab(1.82, 2.22, -3.28, -3.18, hz + 3.55, hz + 3.95, c["hair"])
    H.slab(2.58, 2.98, -3.28, -3.18, hz + 3.55, hz + 3.95, c["hair"])

    # ---- 脑后长发（voxfight 精修版：收窄侧廓 + V 形收尖 + 纵向深色发丝 + 紫棕→暗红→绯红渐变）
    VF.hair_long(
        M, c["hair"], -4, 4, z0=3, z1=hz + 2, wavy=True,
        tip=c["hair_tip"], tip_rows=2, shade=c["hair_mid"], shade_rows=2,
        strands=c["hair_d"], taper=True,
    )

    # ---- 蓬松棕米环纹浣熊大尾（方案 A：从背后燕尾开衩向后方偏 +X 画面右侧微垂扫出，与 2D 立绘同侧且不横突）
    T = M.part("tail", (0, 3, 4.5))
    segs = [
        ((-1, 1), (3, 5), (4, 6), c["tail_dark"]),
        ((0, 2), (5, 7), (3, 5), c["tail_light"]),
        ((1, 3), (6, 8), (2, 5), c["tail_dark"]),
        ((2, 5), (6, 9), (2, 5), c["tail_light"]),
        ((3, 6), (5, 8), (2, 5), c["tail_dark"]),
        ((4, 6), (4, 7), (2, 4), c["tail_light"]),
        ((5, 6), (4, 6), (3, 5), c["tail_dark"]),
    ]
    for (x0, x1), (y0, y1), (z0, z1), col in segs:
        T.box(x0, x1, y0, y1, z0, z1, col)
    M.tail_rest = 0.05
    M.tail_swing = 1.10

    # ---- 4 套动态大眼表情 + 身材拉长 1 格对齐喵喵第 13 集全员身高
    VF.face(M, eye="#C82D42", lash="#341D28", brow=c["hair"])
    VF.long_legs(M, 1)
    team_scarf(M, team)
    M.pal = c
    return M
