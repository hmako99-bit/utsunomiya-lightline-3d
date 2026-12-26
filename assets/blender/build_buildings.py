"""沿道の建物キット buildings_hero.glb: [norender] [noexport] [only=名前]

4種類（A=1階店舗つきマンション B=オフィス C=ビジネスホテル D=雑居ビル）を、
それぞれ Base（1階 4.0m）/ Floor（基準階 3.25m）/ Roof（屋上）の3部品で作る。ゲーム側で Floor を階数ぶん積む。
原点は正面の壁の中央・地面。正面が +z、奥が -z、幅が x。
外壁 LRT_HWall の uv.x×8 は仕上げ：0=タイル(着色) 1=塗り壁(着色) 2=無着色 3=金属 4=タイル濃色(着色)
店先のガラスと看板はゲーム側の絵を使うので、ここでは枠と奥まりだけを作る（位置は BAYS と同じ値を game.js に持つ）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

FH, BH = 3.25, 4.0
SIZE = dict(A=(15.0, 13.0), B=(18.0, 15.0), C=(16.0, 14.0), D=(12.0, 13.0))
# 店先の開口 [左端, 右端]。奥まりは 0.55m、高さは 0.12〜2.98m
BAYS = dict(A=[(-7.1, -0.7), (2.95, 7.1)], B=[(-8.5, -2.2), (2.2, 8.5)], C=[(-7.5, 1.9)], D=[(-5.5, 2.3)])
def frames(k):
    """建物 k の正面・右・左・裏の面"""
    w, d = SIZE[k]
    return (Face((0, 0, 0), (1, 0, 0), (0, 0, 1)), Face((w / 2, 0, 0), (0, 0, -1), (1, 0, 0)), Face((-w / 2, 0, -d), (0, 0, 1), (-1, 0, 0)), Face((0, 0, -d), (-1, 0, 0), (0, 0, -1)))


def flank(b, k, col, t, H, z0=0.0, small=True):
    """側面と裏。隣と接する側は小窓だけ"""
    w, d = SIZE[k]
    _, R, L, B = frames(k)
    for f, a, c in ((R, z0, d), (L, 0, d - z0)):
        x = a + (c - a) * 0.36, a + (c - a) * 0.72
        hs = [(p - 0.40, p + 0.40, 1.05, 2.15) for p in x] if small else []
        wall(b, f, t, a, c, 0, H, hs, col, cy=(0.35, H - 0.3))
        for h in hs: window(b, f, h, 0.14, W1, mull=(0.5,), t=t, fw=0.045)
    hs = [(x - 0.75, x + 0.75, 0.95, 2.15) for x in (-w * 0.32, 0, w * 0.32)] if small else []
    wall(b, B, t, -w / 2, w / 2, 0, H, hs, col, cy=(0.35, H - 0.3))
    for h in hs: window(b, B, h, 0.14, W1, mull=(0.5,), t=t, fw=0.045)


# --- A：1階店舗つきマンション。バルコニーが幅いっぱいに付く -----------------------------
def floorA():
    b = HB(); w, d = SIZE['A']; F = frames('A')[0]; q = 1.25
    flank(b, 'A', W0, TILE, FH)
    hs = [(-6.95, -4.55, 0.18, 2.32), (-3.55, -1.15, 0.18, 2.32), (1.15, 3.55, 0.18, 2.32), (4.55, 6.95, 0.18, 2.32)]
    wall(b, F, PAINT, -w / 2 + 0.2, w / 2 - 0.2, 0.18, FH, hs, '#efece4', -q, cy=(2.7,))
    for h in hs: window(b, F, h, 0.10, '#dedad0', '#8d9193', mull=(0.5,), o=-q, t=PAINT)
    for s in (-1, 1):                                                       # 両端の袖壁
        x0, x1 = (-w / 2, -w / 2 + 0.2) if s < 0 else (w / 2 - 0.2, w / 2)
        rect(b, F, TILE, x0, x1, 0, FH, 0, W0)
        X = x1 if s < 0 else x0
        P = [F(X, 0, 0), F(X, 0, -q), F(X, FH, -q), F(X, FH, 0)]
        b.q(TILE, P if s < 0 else P[::-1], W0)
    I0, I1 = -w / 2 + 0.2, w / 2 - 0.2
    b.q(FREE, [F(I0, 0.18, 0), F(I1, 0.18, 0), F(I1, 0.18, -q), F(I0, 0.18, -q)], '#a8a59c')      # 床
    b.q(PAINT, [F(I0, 0, -q), F(I1, 0, -q), F(I1, 0, 0), F(I0, 0, 0)], '#e9e6de')               # 上げ裏
    # 手すり壁：コンクリートの帯＋すりガラスの板＋アルミの笠木
    fbox(b, F, DARK, I0, I1, 0, 0.42, -0.14, 0.03, W1, 'lrb')
    b.q(TILE, [F(I1, 0.18, -0.14), F(I0, 0.18, -0.14), F(I0, 0.42, -0.14), F(I1, 0.42, -0.14)], W1)
    n = 8
    for i in range(n):
        x0, x1 = I0 + (I1 - I0) * i / n + 0.03, I0 + (I1 - I0) * (i + 1) / n - 0.03
        rect(b, F, FREE, x0, x1, 0.46, 1.20, -0.03, '#b9c7c8'); b.q(FREE, [F(x1, 0.46, -0.05), F(x0, 0.46, -0.05), F(x0, 1.20, -0.05), F(x1, 1.20, -0.05)], '#a3b0b1')
    for i in range(n + 1): x = I0 + (I1 - I0) * i / n; fbox(b, F, METAL, max(I0, x - 0.025), min(I1, x + 0.025), 0.42, 1.24, -0.07, 0.0, '#c4c7c8', 'tb')
    fbox(b, F, METAL, I0, I1, 1.24, 1.30, -0.12, 0.04, '#d3d5d5', 'lr')
    b.bx(FREE, (-0.03, 0.18, -q), (0.03, 2.75, -0.16), '#e4e3dc', '-y-z')                    # 隣との隔て板
    for x in (-2.35 - 1.85, 4.05): aircon(b, x, 0.18, -0.95)
    for x in (-w / 2 + 0.36, 0.22): pipe(b, x, -0.30, FH, '#cfcabd')
    return b.obj('A_Floor', angle=30)


# --- B：オフィス。柱型と腰壁、奥まった横連窓 ----------------------------------------------
def floorB():
    b = HB(); w, d = SIZE['B']; F = frames('B')[0]
    flank(b, 'B', W0, PAINT, FH)
    n, cw = 4, 0.62
    bay = w / n
    for i in range(n + 1):                                                 # 柱型
        c = -w / 2 + bay * i; a, e = max(-w / 2, c - cw / 2), min(w / 2, c + cw / 2)
        fbox(b, F, TILE, a, e, 0, FH, -0.42, 0.0 if i not in (0, n) else 0.0, W0, 'tb' + ('l' if i == 0 else 'r' if i == n else ''))
    for i in range(n):
        a, e = -w / 2 + bay * i + cw / 2, -w / 2 + bay * (i + 1) - cw / 2
        if i == 0: a = -w / 2 + cw / 2
        rect(b, F, PAINT, a, e, 0, 0.35, -0.12, W1); rect(b, F, PAINT, a, e, 0.35, 0.92, -0.12, W1)
        fbox(b, F, FREE, a, e, 0.92, 1.00, -0.42, -0.04, '#c9c7bf', 'lr')                        # 水切り
        rect(b, F, PAINT, a, e, 2.82, FH, -0.12, W0)
        b.q(PAINT, [F(a, 2.82, -0.42), F(e, 2.82, -0.42), F(e, 2.82, -0.12), F(a, 2.82, -0.12)], W0)
        window(b, F, (a, e, 1.00, 2.82), 0.02, W1, '#4a4e50', mull=(0.25, 0.5, 0.75), trans=(0.70,), o=-0.42, t=PAINT)
        if i % 2: rect(b, F, FREE, a + 0.12, a + (e - a) * 0.25 - 0.08, 1.02, 2.2, -0.405, '#cfd3d0') if False else None
    fbox(b, F, FREE, -w / 2, w / 2, -0.05, 0.05, -0.12, 0.05, '#bdbab1', 'lr')                    # 階の見切り
    return b.obj('B_Floor', angle=30)


# --- C：ビジネスホテル。深い抱きの縦長窓と、窓下の空調ガラリ --------------------------------
def floorC():
    b = HB(); w, d = SIZE['C']; F = frames('C')[0]
    flank(b, 'C', W0, TILE, FH)
    xs = [-6.55, -4.35, -2.15, 0.05, 2.25, 4.45]
    hs = [(x - 0.60, x + 0.60, 0.42, 2.55) for x in xs] + [(6.05, 7.35, 0.0, FH)]
    tone = lambda m, n: W1 if any(x - 0.6 < m < x + 0.6 for x in xs) else W0
    wall(b, F, TILE, -w / 2, w / 2, 0, FH, hs, W0, cy=(0.12,), base=tone)
    for h in hs[:6]:
        u0, u1, y0, y1 = h; g = -0.30
        window(b, F, (u0, u1, 0.95, y1), 0.30, '#cfcabf', '#35322f', mull=(0.62,), t=PAINT)
        b.q(PAINT, [F(u0, y0, g), F(u0, y0, 0), F(u0, 0.95, 0), F(u0, 0.95, g)][::-1], '#8f8a80'); b.q(PAINT, [F(u1, y0, 0), F(u1, y0, g), F(u1, 0.95, g), F(u1, 0.95, 0)][::-1], '#8f8a80')
        b.q(PAINT, [F(u0, y0, g), F(u1, y0, g), F(u1, y0, 0), F(u0, y0, 0)][::-1], '#8f8a80')
        for j in range(4): y = y0 + 0.03 + j * 0.125; b.q(METAL, [F(u0, y, g + 0.10), F(u1, y, g + 0.10), F(u1, y + 0.115, g + 0.03), F(u0, y + 0.115, g + 0.03)], '#5b5954')
        fbox(b, F, METAL, u0 - 0.02, u1 + 0.02, 0.90, 0.96, g, 0.05, '#45423e')
    window(b, F, hs[6], 0.16, W1, '#4a4744', mull=(0.5,), trans=(0.03, 0.36, 0.68), t=PAINT)      # 廊下の縦長ガラス
    for x in (-5.45, -1.05, 3.35): fbox(b, F, DARK, x - 0.17, x + 0.17, 0, FH, 0, 0.16, W1, 'tb')  # 縦の付け柱
    fbox(b, F, FREE, -w / 2, 5.9, -0.04, 0.05, 0, 0.05, '#bcb6aa', 'lr')
    return b.obj('C_Floor', angle=30)


# --- D：雑居ビル。両脇の壁とカーテンウォール --------------------------------------------
def floorD():
    b = HB(); w, d = SIZE['D']; F = frames('D')[0]
    flank(b, 'D', W0, PAINT, FH)
    a, e, g = -w / 2 + 0.9, w / 2 - 0.55, -0.28
    for x0, x1, s in ((-w / 2, a, 1), (e, w / 2, -1)):
        wall(b, F, PAINT, x0, x1, 0, FH, [], W0, cy=(0.3, 2.95))
        X = a if s > 0 else e
        P = [F(X, 0, 0), F(X, 0, g), F(X, FH, g), F(X, FH, 0)]
        b.q(PAINT, P if s > 0 else P[::-1], W1)
    rect(b, F, METAL, a, e, 0, 0.62, g + 0.05, '#59646a')                                       # 層間のパネル
    b.quad('LRT_HGlass', [F(a, 0.62, g), F(e, 0.62, g), F(e, FH, g), F(a, FH, g)], '#ffffff')
    n = 7
    for i in range(n + 1): x = a + (e - a) * i / n; fbox(b, F, METAL, x - 0.035, x + 0.035, 0, FH, g, g + 0.17, '#b9bfc2', 'tb')
    for y in (0.02, 0.62, 2.55): fbox(b, F, METAL, a, e, y - 0.035, y + 0.035, g, g + 0.12, '#b9bfc2', 'lr')
    fbox(b, F, METAL, a - 0.02, e + 0.02, -0.03, 0.10, g, 0.10, '#8d9497')                          # 階ごとの水平の庇
    for y in (0.95, 1.02): b.tubeh(METAL, [(a + 0.05, y, -0.02), (e - 0.05, y, -0.02)], 0.018, 4, '#cfd3d4', '') if y < 1 else None
    return b.obj('D_Floor', angle=30)


# --- 1階 ----------------------------------------------------------------------------
def ground(k):
    """店先の開口・玄関・庇・腰石。開口の奥のガラスはゲーム側で張る"""
    b = HB(); w, d = SIZE[k]; F = frames(k)[0]
    R = -0.55
    flank(b, k, W1, TILE if k in 'AC' else PAINT, BH, small=False)
    pil = dict(A='#b7a791', B='#a9a8a2', C='#6f675d', D='#8e9294')[k]        # 1階の柱
    door = dict(A=(-0.35, 2.6), B=(-1.85, 1.85), C=(2.35, 5.6), D=(2.75, 5.35))[k]
    T0, T1 = 2.98, 3.02
    holes = [(a, c, 0, T0) for a, c in BAYS[k]] + [(door[0], door[1], 0, 2.72)]
    wall(b, F, FREE, -w / 2, w / 2, 0, BH, holes, pil, cy=(0.32, 3.02))
    for a, c in BAYS[k]:                                                     # 店先：両脇・天井・敷居
        b.q(FREE, [F(a, 0, 0), F(a, 0, R), F(a, T0, R), F(a, T0, 0)], pil); b.q(FREE, [F(c, 0, R), F(c, 0, 0), F(c, T0, 0), F(c, T0, R)], pil)
        b.q(FREE, [F(a, T0, R), F(c, T0, R), F(c, T0, 0), F(a, T0, 0)], '#d8d4ca')
        b.q(FREE, [F(a, 0.03, 0.02), F(c, 0.03, 0.02), F(c, 0.03, R), F(a, 0.03, R)], '#8f8b83')
        fbox(b, F, FREE, a, c, 0.0, 0.12, R - 0.02, R + 0.08, '#6b6761', 'lrb')
        m = max(1, round((c - a) / 3.1))
        for i in range(m + 1): x = a + (c - a) * i / m; fbox(b, F, METAL, max(a, x - 0.04), min(c, x + 0.04), 0.12, T0, R, R + 0.09, '#55585a', 'tb')
        for i in range(max(1, int((c - a) / 1.6))):                          # 庇裏のダウンライト
            x = a + 0.8 + i * 1.6
            if x < c - 0.3: b.quad('LRT_Lamp', [F(x - 0.07, T0 - 0.004, -0.24), F(x + 0.07, T0 - 0.004, -0.24), F(x + 0.07, T0 - 0.004, -0.10), F(x - 0.07, T0 - 0.004, -0.10)], '#fff0d2')
    # 玄関：1.5m 奥まったガラス戸、床タイル、郵便受けか案内板
    a, c = door; q = -1.5; m = (a + c) / 2
    b.q(FREE, [F(a, 0, 0), F(a, 0, q), F(a, 2.72, q), F(a, 2.72, 0)], '#c9c2b4'); b.q(FREE, [F(c, 0, q), F(c, 0, 0), F(c, 2.72, 0), F(c, 2.72, q)], '#c9c2b4')
    b.q(FREE, [F(a, 2.72, q), F(c, 2.72, q), F(c, 2.72, 0), F(a, 2.72, 0)], '#e6e2d8'); b.q(FREE, [F(a, 0.06, 0.0), F(c, 0.06, 0.0), F(c, 0.06, q), F(a, 0.06, q)], '#7d7a73')
    rect(b, F, FREE, a, c, 0, 0.06, 0.0, '#8d8a83')
    dw = min(1.7, (c - a) - 0.7)
    wall(b, F, FREE, a, c, 0.06, 2.72, [(m - dw / 2, m + dw / 2, 0.06, 2.35)], '#8b857a', q)
    window(b, F, (m - dw / 2, m + dw / 2, 0.06, 2.35), 0.06, '#55524d', '#2f3132', mull=(0.5,), fw=0.06, o=q, t=FREE)
    for i in range(3):
        for j in range(4): z = -0.35 - i * 0.30; y = 0.95 + j * 0.24; b.q(METAL, [F(a + 0.02, y, z), F(a + 0.02, y, z - 0.27), F(a + 0.02, y + 0.21, z - 0.27), F(a + 0.02, y + 0.21, z)], '#b9bcbc')
    b.quad('LRT_Lamp', [F(m - 0.30, 2.715, -0.9), F(m + 0.30, 2.715, -0.9), F(m + 0.30, 2.715, -0.6), F(m - 0.30, 2.715, -0.6)], '#ffedcc')
    # 腰石と柱型
    holesx = sorted(holes); u = -w / 2
    for h in holesx + [(w / 2, w / 2, 0, 0)]:
        if h[0] - u > 0.05: fbox(b, F, FREE, u, h[0], 0, 0.32, 0, 0.05, '#77736c', 'b')
        u = h[1]
    # 看板の下地になる幕板と笠木
    fc = dict(A='#e2ddd1', B='#d5d6d3', C='#4c463f', D='#e6e8e8')[k]
    fbox(b, F, METAL if k in 'BD' else FREE, -w / 2, w / 2, 3.08, 3.86, 0, 0.10, fc, 'lr')
    fbox(b, F, METAL, -w / 2, w / 2, 3.86, BH, 0, 0.16, '#8c8f90', 'lr')
    if k == 'A':                                                              # 布のオーニング（縞）と骨
        a, c = BAYS[k][1]; n = 9
        for i in range(n):
            x0, x1 = a + (c - a) * i / n, a + (c - a) * (i + 1) / n; col = '#a5402f' if i % 2 else '#efe8d8'
            b.quad('LRT_Plain', [F(x0, 2.62, 0.95), F(x1, 2.62, 0.95), F(x1, 3.06, 0.10), F(x0, 3.06, 0.10)], col, two=True)
            b.quad('LRT_Plain', [F(x0, 2.42, 0.96), F(x1, 2.42, 0.96), F(x1, 2.62, 0.95), F(x0, 2.62, 0.95)], col, two=True)
        for x in (a + 0.03, c - 0.03): b.tubeh(METAL, [F(x, 2.45, 0.10), F(x, 2.60, 0.92)], 0.018, 5, '#d6d8d8')
        a, c = BAYS[k][0]; fbox(b, F, METAL, a - 0.1, c + 0.1, 3.0, 3.08, 0, 0.85, '#d9dad8')
    if k == 'B':                                                              # 玄関の深い庇と細い柱
        fbox(b, F, METAL, -2.3, 2.3, 2.86, 3.04, 0, 1.15, '#5a5f61')
        for x in (-1.2, 0, 1.2): b.quad('LRT_Lamp', [F(x - 0.09, 2.855, 0.48), F(x + 0.09, 2.855, 0.48), F(x + 0.09, 2.855, 0.66), F(x - 0.09, 2.855, 0.66)], '#fff0d2')
        for a, c in BAYS[k]: fbox(b, F, METAL, a - 0.05, c + 0.05, 2.99, 3.07, 0, 0.60, '#83888a')
    if k == 'C':                                                              # ホテル：木目の幕板と大きな庇
        fbox(b, F, FREE, -w / 2 + 0.3, 5.8, 2.98, 3.14, 0, 1.15, '#3d3833')
        for i in range(8): x = -7.2 + i * 1.75; b.quad('LRT_Lamp', [F(x - 0.08, 2.975, 0.5), F(x + 0.08, 2.975, 0.5), F(x + 0.08, 2.975, 0.66), F(x - 0.08, 2.975, 0.66)], '#ffe6bd')
        for i in range(11): x = 5.95 + i * 0.17; fbox(b, F, FREE, x, x + 0.09, 0.32, 2.98, 0, 0.08, '#8d6a47', 'tb')
        b.bx(FREE, (6.0, 0, 0.12), (7.6, 0.45, 0.46), '#8b867c', '-y', 0.02); b.bx(FREE, (6.05, 0.45, 0.17), (7.55, 0.80, 0.41), '#3f5a2c', '-y')
    if k == 'D':
        fbox(b, F, METAL, BAYS[k][0][0] - 0.1, BAYS[k][0][1] + 0.1, 2.99, 3.07, 0, 0.9, '#33373a')
        b.bx(FREE, (2.40, 0.32, 0.05), (2.68, 2.4, 0.09), '#2f3437', '-z')
        for i in range(5): b.quad('LRT_Lamp', [F(2.43, 0.62 + i * 0.34, 0.094), F(2.65, 0.62 + i * 0.34, 0.094), F(2.65, 0.90 + i * 0.34, 0.094), F(2.43, 0.90 + i * 0.34, 0.094)], ('#f3efe2', '#dfe9f2', '#f6e3c0', '#efe9e4', '#e3efdf')[i])
    pipe(b, w / 2 - 0.09 if k != 'C' else -w / 2 + 0.09, 0.09, BH)
    return b.obj(k + '_Base', angle=30)


# --- 屋上 ---------------------------------------------------------------------------
def roof(k):
    b = HB(); w, d = SIZE[k]; t = TILE if k in 'AC' else PAINT; H, T = 1.05, 0.18
    Fs = frames(k)
    b.q(FREE, [(-w / 2, 0.16, 0), (w / 2, 0.16, 0), (w / 2, 0.16, -d), (-w / 2, 0.16, -d)], '#8b8d88')
    if k == 'A': b.q(PAINT, [(-w / 2, 0, -1.25), (w / 2, 0, -1.25), (w / 2, 0, 0), (-w / 2, 0, 0)], '#e9e6de')
    for f, a, c in ((Fs[0], -w / 2, w / 2), (Fs[1], 0, d), (Fs[2], 0, d), (Fs[3], -w / 2, w / 2)):       # パラペット
        wall(b, f, t, a, c, 0, H, [], W0, cy=(0.18,))
        rect(b, f, METAL, a - 0.05, c + 0.05, H, H + 0.09, 0.05, '#a9adad')                                # 笠木（鼻）
        b.q(METAL, [f(a - 0.05, H + 0.09, 0.05), f(c + 0.05, H + 0.09, 0.05), f(c - T, H + 0.09, -T), f(a + T, H + 0.09, -T)], '#b9bdbc')
        b.q(METAL, [f(a - 0.05, H, -0.0), f(c + 0.05, H, -0.0), f(c + 0.05, H, 0.05), f(a - 0.05, H, 0.05)], '#8f9392')
        b.q(PAINT, [f(c - T, 0.16, -T), f(a + T, 0.16, -T), f(a + T, H + 0.09, -T), f(c - T, H + 0.09, -T)], '#c4c0b6')
    y = 0.16
    # 塔屋：階段室とエレベーター機械室
    px = dict(A=3.2, B=-4.6, C=4.0, D=-2.4)[k]; pw, pd, ph = dict(A=(4.2, 3.6, 2.9), B=(5.2, 4.2, 3.3), C=(4.6, 4.0, 3.2), D=(3.6, 3.4, 2.7))[k]; pz = -d + pd / 2 + 1.6
    f = Face((px - pw / 2, y, pz + pd / 2), (1, 0, 0), (0, 0, 1))
    wall(b, f, PAINT, 0, pw, 0, ph, [(0.45, 1.35, 0.1, 2.1), (2.1, 3.1, 1.5, 2.2)], W0, cy=(0.3,))
    window(b, f, (0.45, 1.35, 0.1, 2.1), 0.08, W1, '#6d7377', t=PAINT, glass=False); rect(b, f, METAL, 0.45, 1.35, 0.1, 2.1, -0.08, '#8f979b')
    window(b, f, (2.1, 3.1, 1.5, 2.2), 0.08, W1, '#6d7377', trans=(0.25, 0.5, 0.75), t=PAINT, glass=False); rect(b, f, METAL, 2.1, 3.1, 1.5, 2.2, -0.08, '#4d5254')
    for p, u, n, L in (((px + pw / 2, y, pz + pd / 2), (0, 0, -1), (1, 0, 0), pd), ((px + pw / 2, y, pz - pd / 2), (-1, 0, 0), (0, 0, -1), pw), ((px - pw / 2, y, pz - pd / 2), (0, 0, 1), (-1, 0, 0), pd)):
        wall(b, Face(p, u, n), PAINT, 0, L, 0, ph, [], W0, cy=(0.3,))
    b.bx(FREE, (px - pw / 2 - 0.12, y + ph, pz - pd / 2 - 0.12), (px + pw / 2 + 0.12, y + ph + 0.16, pz + pd / 2 + 0.12), '#a7a9a5')
    rail(b, [(px - pw / 2, pz + pd / 2), (px + pw / 2, pz + pd / 2), (px + pw / 2, pz - pd / 2)], y + ph + 0.16, 0.9)
    b.tubeh(METAL, [(px + pw * 0.3, y + ph, pz), (px + pw * 0.3, y + ph + 3.0, pz)], [0.05, 0.025], 5, '#c9cdce')
    for j in range(4): b.tubeh(METAL, [(px + pw * 0.3 - 0.7 + j * 0.1, y + ph + 1.8 + j * 0.33, pz), (px + pw * 0.3 + 0.7 - j * 0.1, y + ph + 1.8 + j * 0.33, pz)], 0.012, 3, '#c9cdce', '')
    # 設備
    if k == 'A':
        b.bx(FREE, (-5.4, y + 0.5, -9.2), (-3.0, y + 2.4, -7.2), '#d3d9d8', '', 0.05)                       # 受水槽
        for i in range(1, 3): b.bx(FREE, (-5.42 + i * 0.8, y + 0.5, -9.22), (-5.38 + i * 0.8, y + 2.42, -7.18), '#b3bab9', '-y')
        for x in (-5.2, -3.2): b.bx(METAL, (x - 0.08, y, -9.1), (x + 0.08, y + 0.5, -7.3), '#8f9393', '-y+y')
        hvac(b, -1.4, -5.0)
    if k == 'B':
        for i in range(4): hvac(b, 0.6 + i * 1.75, -8.8, 1.45, fans=2)
        b.bx(FREE, (2.2, y, -5.4), (5.4, y + 2.1, -3.9), '#c3c7bd', '-y', 0.03)                             # キュービクル
        for i in range(4): X = 2.3 + i * 0.78; b.q(FREE, [(X, y + 0.15, -3.895), (X + 0.70, y + 0.15, -3.895), (X + 0.70, y + 1.95, -3.895), (X, y + 1.95, -3.895)], '#aeb3a8')
        b.tubeh(METAL, [(0.2, y + 0.3, -7.9), (7.4, y + 0.3, -7.9)], 0.10, 6, '#c9cccb')
    if k == 'C':
        for i in range(3): hvac(b, -5.6 + i * 1.8, -9.6, 1.4, fans=2)
        n = 11                                                                                       # 目隠しのルーバー塀
        for i in range(n): X = -6.8 + i * 0.62; b.bx(METAL, (X, y, -7.3), (X + 0.42, y + 1.9, -7.25), '#a6a49d', '-y')
        b.bx(METAL, (-6.9, y + 1.9, -7.36), (0.1, y + 2.0, -7.2), '#8d8b85')
    if k == 'D':
        for i in range(2): hvac(b, 1.5 + i * 1.7, -8.6, 1.3, fans=1)
        hvac(b, 3.9, -4.4, 0.9)
        b.bx(FREE, (-0.4, y, -5.2), (1.0, y + 1.5, -4.3), '#c9ccc6', '-y', 0.03)
    return b.obj(k + '_Roof', angle=30)


reset()
FL = dict(A=floorA, B=floorB, C=floorC, D=floorD)
O = {}
for k in SIZE:
    O[k] = [ground(k), FL[k](), roof(k)]
    # 積んだ状態で影を焼く：1階の上に基準階、基準階の上下に同じ階、屋上の下に基準階
    base, fl, rf = O[k]
    def dup(o, y):
        c = o.copy(); c.data = o.data.copy(); c.location.z += y; bpy.context.scene.collection.objects.link(c); return c
    S = ('LRT_Lamp', 'LRT_HGlass')
    tmp = [dup(fl, BH)]; bpy.context.view_layer.update(); bake_ao([base] + tmp, 0.74, 1.5, 40, 0.0, skip=S)
    for t in tmp: bpy.data.objects.remove(t)
    up, dn = dup(fl, FH), dup(fl, -FH); bpy.context.view_layer.update(); bake_ao([fl, up, dn], 0.72, 1.2, 40, None, skip=S)
    for t in (up, dn): bpy.data.objects.remove(t)
    dn = dup(fl, -FH); bpy.context.view_layer.update(); bake_ao([rf, dn], 0.68, 1.4, 40, None, skip=S); bpy.data.objects.remove(dn)
ALL = [o for v in O.values() for o in v]
for k in O: print('@@', k, [tri_count([o]) for o in O[k]], '6階建て', sum(tri_count([o]) * n for o, n in zip(O[k], (1, 5, 1))))
export('buildings_hero.glb', ALL)
if 'norender' not in args():
    # 確認用：着色と、店先・部屋の代わりの暗い面
    TINT = dict(A='#d9b99a', B='#e6e4de', C='#b98f72', D='#dfe3e4')
    X = dict(A=-25, B=-7.6, C=10.6, D=25.6); N = dict(A=5, B=4, C=6, D=3)
    for k in O:
        base, fl, rf = O[k]
        for o in O[k]:
            ca = o.data.color_attributes['Color'].data; uv = o.data.uv_layers[0].data; c = lin(TINT[k])
            for p in o.data.polygons:
                if o.data.materials[p.material_index].name != 'LRT_HWall': continue
                for li in p.loop_indices:
                    t = round(uv[li].uv[0] * 8); m = c if t in (0, 1) else tuple(v * 0.62 for v in c) if t == 4 else (1, 1, 1); q = ca[li].color; ca[li].color = (q[0] * m[0], q[1] * m[1], q[2] * m[2], 1)
        g = HB()
        for a, c in BAYS[k]: g.quad('LRT_Gloss', [(a, 0.1, -0.56), (c, 0.1, -0.56), (c, 2.98, -0.56), (a, 2.98, -0.56)], '#4a3a2a')
        go = g.obj('_pane' + k)
        for o in (base, go): o.location.x = X[k]
        for i in range(N[k]):
            c = fl if i == 0 else fl.copy()
            if i: bpy.context.scene.collection.objects.link(c)
            c.location = (X[k], 0, BH + FH * i)
        rf.location = (X[k], 0, BH + FH * N[k])
    stage(sun=(0.45, 0.62, 0.75))
    shot('hero_row', (-6, 9, 52), (0.5, 9.5, 0), 26)
    shot('hero_street', (-34, 1.7, 13), (-8, 6.0, 0), 24)
    shot('hero_shopfront', (-29.0, 1.75, 8.2), (-24.5, 2.4, 0), 26)
    shot('hero_window', (6.0, 11.5, 8.0), (10.0, 12.2, 0), 32)
    shot('hero_roof', (6, 36, 26), (0, 17, -6), 30)
