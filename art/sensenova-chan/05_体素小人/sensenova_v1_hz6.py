# -*- coding: utf-8 -*-
"""Nova 娘 / SenseNova（正式形象）：深紫棕渐绯红发尾长直发 + 头顶小呆毛，圆绒棕白浣熊耳，左额前（画面右侧）绯红 ∞ 发卡；
红袖口纯白敞开式实验大褂（背后开衩）、白衬衫绯红领带、深紫蓝背带短裤（左侧垂青紫像素吊坠）；
不对称腿饰（左腿透黑过膝袜配红袜圈、右腿白底红杠中筒袜）+ 绯红系带短靴；身后一条蓬松棕米环纹浣熊大尾。"""
from voxkit import Model, head, face, legs, arms, hair_back, team_scarf, FRONT, PX, NX

KEY = "sensenova"
LABEL = "SenseNova"
COLOR = "#C82D42"
NOTES = ("绯红", ["深紫棕渐绯红长发 · ∞ 发卡", "圆绒浣熊耳 · 环纹大尾", "红袖白大褂 · 吊带短裤 · 鸳鸯袜"])
PAL = dict(
    hair="#442D3D",
    hair_mid="#7B2C44",
    hair_tip="#C63854",
    hair_hi="#6E4A60",
    ear_dark="#463835",
    ear_rim="#EDE6DF",
    ear_in="#C4A6A2",
    tail_dark="#3E312E",
    tail_light="#E2D8CB",
    coat="#F4F3F7",
    coat_s="#E2E1EB",
    white="#FFFFFF",
    red="#C82D42",
    red_d="#981E30",
    shorts="#362B45",
    strap="#261D33",
    stocking="#4A3A3D",
    sock="#F4F4F7",
    boot="#8F2233",
    sole="#3A1E24",
    cyan="#5CE1E6",
    violet="#9B6BFF",
)


def build(team=None):
    c = PAL
    M = Model(KEY, hz=6)
    hz = M.hz
    B = M.part("body")

    # 深紫蓝高腰背带短裤（内层）
    B.box(-2, 2, -1, 2, 3, 4, c["shorts"])
    # 白衬衫 + 绯红领带 + 两条背带
    B.box(-2, 2, -1, 2, 4, 6, c["white"])
    B.face(-2, -1, 4, FRONT, c["strap"]).face(-2, -1, 5, FRONT, c["strap"])
    B.face(1, -1, 4, FRONT, c["strap"]).face(1, -1, 5, FRONT, c["strap"])
    B.slab(-0.35, 0.35, -1.10, -0.92, 4.15, 5.75, c["red"])              # 绯红领带
    B.slab(-0.48, 0.48, -1.12, -0.92, 5.45, 5.90, c["red_d"])            # 领带结

    # 敞开式纯白实验大褂（左右前襟 + 背后长摆，背后下摆开衩给大尾巴让位）
    B.box(-3, -2, -1, 3, 2, 6, c["coat"])                                # 右侧大褂（-X）
    B.box(2, 3, -1, 3, 2, 6, c["coat"])                                  # 左侧大褂（+X）
    B.box(-2, 2, 2, 3, 2, 6, c["coat_s"])                                # 背后大褂
    B.cut(-1, 1, 2, 3, 2, 3)                                             # 背后燕尾开衩
    # 大褂翻领红边与下摆口袋红边
    B.face(-2, -1, 5, FRONT, c["red"]).face(2, -1, 5, FRONT, c["red"])
    B.slab(-3.06, -2.02, -1.06, 0.1, 2.55, 2.82, c["red"])               # 右口袋红边
    B.slab(2.02, 3.06, -1.06, 0.1, 2.55, 2.82, c["red"])                 # 左口袋红边
    # 左腰青紫像素吊坠（+X 侧）
    B.slab(1.6, 2.15, -1.22, -0.95, 3.05, 3.55, c["cyan"])
    B.slab(1.85, 2.35, -1.24, -0.96, 2.85, 3.30, c["violet"])

    # 不对称双腿：footA(+X 左腿) 透黑过膝袜 + 红袜圈；footB(-X 右腿) 白红杠中筒袜
    legs(M, c["boot"], M.skin, h=3, shoe_h=1, sole=c["sole"])
    A = M.parts["footA"]
    A.box(1, 2, 0, 1, 1, 3, c["stocking"])                               # 左腿深棕黑过膝袜
    A.slab(0.94, 2.06, -0.06, 1.06, 2.58, 2.86, c["red"])                # 过膝袜绯红袜圈
    F = M.parts["footB"]
    F.put(-2, 0, 1, c["sock"])                                           # 右腿白中筒袜
    F.slab(-2.06, -0.94, -0.06, 1.06, 1.72, 1.94, c["red"])              # 袜口红杠

    # 纯白实验大褂宽袖 + 绯红袖口
    arms(M, c["coat"], x=3, cuff=c["red"])
    M.parts["armA"].face(3, 0, 4, PX, c["red"])
    M.parts["armB"].face(-4, 0, 4, NX, c["red"])

    # 头部：深紫棕长发、留出额前层次刘海与脸侧长鬓（h=6 清爽发冠比例 + 绯红发尾）
    H = head(M, c["hair"], c["hair_hi"], bangs=(-3, -2, 1, 2), bangs2=(-3, 2), h=6)
    H.boxm(3, 4, -3, -1, hz - 2, hz + 2, c["hair"])                      # 脸侧垂发
    H.tint(-4, 4, -3, -1, hz - 2, hz - 1, c["hair_tip"], only=c["hair"]) # 侧发绯红发尾
    H.tint(-4, 4, -3, -1, hz - 1, hz, c["hair_mid"], only=c["hair"])     # 过渡暗红
    # 头顶小呆毛
    H.put(0, 0, hz + 6, c["hair"]).put(-1, 0, hz + 7, c["hair"])

    # 圆绒浣熊耳（圆润紧实，深棕外廓 + 米白内圈 + 柔灰粉耳心）
    for sg in (1, -1):
        def X(x):
            return x if sg > 0 else -x - 1
        x_lo, x_hi = min(X(2), X(3)), max(X(2), X(3))
        H.box(x_lo, x_hi + 1, -1, 1, hz + 5, hz + 8, c["ear_dark"])
        H.put(X(4), 0, hz + 5, c["ear_dark"]).put(X(4), 0, hz + 6, c["ear_dark"])
        H.face(X(2), -1, hz + 6, FRONT, c["ear_in"])
        H.face(X(3), -1, hz + 6, FRONT, c["ear_rim"])
        H.face(X(2), -1, hz + 7, FRONT, c["ear_rim"])
        H.face(X(3), -1, hz + 7, FRONT, c["ear_rim"])

    # 左额前（画面右侧 +X）绯红 ∞ 发卡，与 2D 基准立绘同侧
    H.slab(1.65, 3.15, -3.22, -2.95, hz + 3.35, hz + 4.15, c["red"])
    H.slab(1.90, 2.25, -3.26, -3.18, hz + 3.58, hz + 3.92, c["hair"])
    H.slab(2.50, 2.85, -3.26, -3.18, hz + 3.58, hz + 3.92, c["hair"])

    # 脑后长发：深紫棕 → 暗红过渡 → 绯红发尾
    hair_back(M, c["hair"], -5, 5, z0=2, wavy=True, tip=c["hair_tip"], tip_rows=2, shade=c["hair_mid"], shade_rows=2)

    # 蓬松棕米环纹浣熊大尾（方案 A：从背后开衩向后方偏 +X 画面右侧微垂扫出，与 2D 立绘同侧且不横突）
    T = M.part("tail", (0, 3, 2.5))
    segs = [
        ((-1, 1), (3, 5), (2, 4), c["tail_dark"]),
        ((0, 2), (5, 7), (1, 3), c["tail_light"]),
        ((1, 3), (6, 8), (1, 4), c["tail_dark"]),
        ((2, 5), (6, 9), (1, 4), c["tail_light"]),
        ((3, 6), (5, 8), (1, 4), c["tail_dark"]),
        ((4, 6), (4, 7), (1, 3), c["tail_light"]),
        ((5, 6), (4, 6), (2, 4), c["tail_dark"]),
    ]
    for (x0, x1), (y0, y1), (z0, z1), col in segs:
        T.box(x0, x1, y0, y1, z0, z1, col)
    M.tail_rest = 0.05
    M.tail_swing = 1.15

    face(M, eye="#A8243C")
    team_scarf(M, team)
    M.pal = c
    return M
