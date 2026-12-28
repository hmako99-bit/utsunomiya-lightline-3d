"""JR宇都宮駅西口〜大通りの街並みの部品 west_center.glb: [norender] [noexport]   正面は +z、原点は壁面の下の中央

  TK_*  外壁 1 スパン（幅6m×高さ3.6m）：Glass=カーテンウォール Office=連窓 Hotel=縦長の窓 Flat=バルコニーつき住戸
  TB_*  1〜2階（幅6m×高さ4.8m）：Shop=店先 Lobby=石張りの玄関まわり     TK_Cap 屋上の手すり壁（高さ1.1m）
  TK_Pier 建物の角の柱（1m角×高さ1m、伸ばして使う）   TK_Roof 屋上の設備一式（12×8m）
  SW_Deck 西口の歩行者デッキ（原点＝ゲーム座標 x=-176, z=24 の地面。床の高さ 7.7m） SW_Bus バス乗り場の上屋  SW_Light 広場の照明柱  SW_Gyoza 餃子の石像
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

W, H, B = 6.0, 3.6, 4.8
F0 = Face((-W / 2, 0, 0), (1, 0, 0), (0, 0, 1))
glass = lambda b, f, u0, u1, y0, y1, o: b.quad('LRT_HGlass', [f(u0, y0, o), f(u1, y0, o), f(u1, y1, o), f(u0, y1, o)], '#ffffff')


def k_glass():
    b = HB(); f = F0; rect(b, f, METAL, 0, W, 0, 0.92, -0.05, '#5c676d'); rect(b, f, METAL, 0, W, 0.92, 1.0, -0.02, '#a7afb2')
    glass(b, f, 0, W, 1.0, H, -0.07); fbox(b, f, METAL, 0, W, H - 0.10, H, -0.07, 0.03, '#a7afb2', 'lrt'); fbox(b, f, METAL, 0, W, 0.0, 0.08, -0.05, 0.10, '#b4bbbd', 'lr')
    for i in range(4): u = 0.75 + i * 1.5; fbox(b, f, METAL, u - 0.035, u + 0.035, 0.08, H - 0.1, -0.07, 0.13 if i % 2 else 0.04, '#c0c6c8' if i % 2 else '#7f898d', 'tb')
    return b.obj('TK_Glass')


def k_office():
    b = HB(); f = F0; h = (0.45, W - 0.45, 1.05, 2.95); wall(b, f, TILE, 0, W, 0, H, [h], W0)
    window(b, f, h, 0.26, W1, '#3b3f42', mull=(0.25, 0.5, 0.75), trans=(0.74,), sill=W1)
    for u in (0, W): fbox(b, f, TILE, max(0, u - 0.28), min(W, u + 0.28), 0, H, 0, 0.24, W0, 'tb')
    fbox(b, f, PAINT, 0.28, W - 0.28, H - 0.32, H - 0.12, 0, 0.10, W1, 'lr'); return b.obj('TK_Office')


def k_hotel():
    b = HB(); f = F0; hs = [(0.65, 2.25, 0.75, 2.75), (3.75, 5.35, 0.75, 2.75)]; wall(b, f, TILE, 0, W, 0, H, hs, W0)
    for h in hs: window(b, f, h, 0.24, W1, '#46494b', mull=(0.5,), sill=W1); fbox(b, f, METAL, h[0], h[1], 0.42, 0.66, 0, 0.035, '#8e9293')
    fbox(b, f, PAINT, 0, W, H - 0.14, H, 0, 0.09, W1, 'lr'); fbox(b, f, PAINT, 2.86, 3.14, 0, H - 0.14, 0, 0.13, W1, 'tb'); return b.obj('TK_Hotel')


def k_flat():
    b = HB(); f = F0; hs = [(0.5, 2.8, 0.12, 2.35), (3.3, 5.5, 0.12, 2.35)]; wall(b, f, PAINT, 0, W, 0, H, hs, W0)
    for h in hs: window(b, f, h, 0.10, W1, '#8d9294', mull=(0.5,), t=PAINT)
    d = 1.45; fbox(b, f, PAINT, 0, W, -0.16, 0.04, 0, d, W1, 'lr'); fbox(b, f, TILE, 0, W, 0.04, 0.42, d - 0.12, d, W0, 'lr'); rect(b, f, PAINT, 0, W, 0.04, 0.42, d - 0.13, W1)
    b.q(METAL, [f(0, 0.42, d - 0.06), f(W, 0.42, d - 0.06), f(W, 1.10, d - 0.06), f(0, 1.10, d - 0.06)], '#8fa3a6'); b.q(METAL, [f(W, 0.42, d - 0.07), f(0, 0.42, d - 0.07), f(0, 1.10, d - 0.07), f(W, 1.10, d - 0.07)], '#7f9194'); fbox(b, f, METAL, 0, W, 1.10, 1.16, d - 0.10, d - 0.02, '#c7cccd', 'lr')
    fbox(b, f, PAINT, -0.06, 0.06, 0.04, H - 0.16, 0, d - 0.12, W0, 'tb'); aircon(b, W / 2 - 1.9 + 2.0, 0.04, 0.45); return b.obj('TK_Flat')


def k_shop():
    b = HB(); f = F0; h = (0.35, W - 0.35, 0.12, 3.15); wall(b, f, FREE, 0, W, 0, B, [h], '#b9b2a6'); window(b, f, h, 0.55, '#8d877c', '#2d3032', mull=(0.25, 0.5, 0.75), trans=(0.80,), t=FREE, glass=False)
    rect(b, f, FREE, 0.35, W - 0.35, 0.12, 3.15, -1.5, '#cdbfa4'); b.quad('LRT_Light', [f(0.5, 2.92, -1.45), f(W - 0.5, 2.92, -1.45), f(W - 0.5, 3.05, -0.7), f(0.5, 3.05, -0.7)], '#ffe9c4'); r = random.Random(5)
    b.q(FREE, [f(0.35, 0.12, -0.55), f(W - 0.35, 0.12, -0.55), f(W - 0.35, 0.12, -1.5), f(0.35, 0.12, -1.5)], '#8f8577')
    for i in range(6): u = 0.6 + i * 0.83; q = r.uniform(0.8, 2.3); fbox(b, f, FREE, u, u + 0.66, 0.12, q, -1.5, -1.15, ('#8a5a3c', '#e3dccb', '#3f5d52', '#b5453a', '#31475e', '#d3a94c')[i], 'b')
    b.quad('LRT_Pane', [f(0.35, 0.12, -0.5), f(W - 0.35, 0.12, -0.5), f(W - 0.35, 3.15, -0.5), f(0.35, 3.15, -0.5)], '#ffffff')
    fbox(b, f, METAL, 0, W, 3.32, 3.48, 0, 1.15, '#5b6266', 'lr'); b.quad('LRT_Lamp', [f(0.4, 3.315, 1.0), f(0.4, 3.315, 0.75), f(W - 0.4, 3.315, 0.75), f(W - 0.4, 3.315, 1.0)][::-1], '#fff2d8'); fbox(b, f, PAINT, 0, W, 3.62, 4.62, 0, 0.12, W0, 'lr'); return b.obj('TB_Shop')


def k_lobby():
    b = HB(); f = F0; h = (0.8, W - 0.8, 0.15, 4.0); wall(b, f, TILE, 0, W, 0, B, [h], W1); window(b, f, h, 0.6, W1, '#33373a', mull=(0.33, 0.66), trans=(0.62,))
    for u in (0, W): fbox(b, f, TILE, max(0, u - 0.5), min(W, u + 0.5), 0, B, 0, 0.32, W0, 'tb')
    fbox(b, f, METAL, 0.5, W - 0.5, 4.15, 4.32, 0, 0.9, '#666e72', ''); b.quad('LRT_Lamp', [f(0.8, 4.145, 0.7), f(0.8, 4.145, 0.5), f(W - 0.8, 4.145, 0.5), f(W - 0.8, 4.145, 0.7)][::-1], '#fff2d8'); return b.obj('TB_Lobby')


def k_cap():
    b = HB(); f = F0; rect(b, f, PAINT, 0, W, 0, 1.1, 0.02, W0); b.q(METAL, [f(0, 1.1, 0.06), f(W, 1.1, 0.06), f(W, 1.1, -0.3), f(0, 1.1, -0.3)], '#b5baba'); rect(b, f, METAL, 0, W, 1.0, 1.1, 0.06, '#9fa5a6'); b.q(PAINT, [f(W, 0, -0.3), f(0, 0, -0.3), f(0, 1.1, -0.3), f(W, 1.1, -0.3)], W1); return b.obj('TK_Cap')


def k_pier(): b = HB(); b.bx(TILE, (-0.5, 0, -0.5), (0.5, 1, 0.5), W1, '-y'); return b.obj('TK_Pier')


def k_roof():
    b = HB(); b.bx(PAINT, (-5.6, 0, -3.6), (-0.6, 3.4, 0.6), W0, '-y'); b.bx(FREE, (-5.8, 3.4, -3.8), (-0.4, 3.6, 0.8), '#a7a9a5', '-y'); b.bx(METAL, (-4.9, 0.1, 0.6), (-4.0, 2.2, 0.66), '#7d868a', '-y-z')
    for i in range(4): hvac(b, 1.2 + i * 1.5, -2.8, 1.3, 0.1, 2)
    for i in range(3): hvac(b, 1.4 + i * 1.7, 1.6, 1.4, 0.1, 2)
    b.cyl('LRT_Metal', (-3.4, 0.4, 2.6), (-3.4, 2.7, 2.6), 1.15, 1.15, 16, '#d5dadb'); b.tubeh(METAL, [(-1.6, 3.6, -2.6), (-1.6, 8.2, -2.6)], [0.06, 0.03], 5, '#c9cdce'); [b.tubeh(METAL, [(-2.3 + j * 0.1, 6.0 + j * 0.45, -2.6), (-0.9 - j * 0.1, 6.0 + j * 0.45, -2.6)], 0.015, 3, '#c9cdce', '') for j in range(4)]
    b.tubeh(METAL, [(0.4, 0.5, -0.8), (6.2, 0.5, -0.8)], 0.13, 6, '#c9cccb'); n = 13
    for i in range(n): b.bx(METAL, (0.4 + i * 0.46, 0, 2.9), (0.4 + i * 0.46 + 0.32, 2.0, 2.95), '#a6a49d', '-y')
    return b.obj('TK_Roof')


def deck():
    """床 7.7m のデッキ。駅ビル沿い → 広場の北側を西へ → 大通りの南の歩道へ。屋根・階段・昇降機つき。桁の下にも照明を並べる"""
    b = HB(); Y = 7.7; WH, ST, FL = '#e7e6e0', '#8b9498', '#cfc7b8'
    legs = [(18.0, -80.0, 26.0, 2.6), (26.0, -78.0, 28.6, -68.0), (-27.0, -4.6, 18.0, 2.6), (-27.0, 2.6, -20.4, 40.0)]                         # x0 z0 x1 z1
    for x0, z0, x1, z1 in legs:
        b.bx(FREE, (x0, Y - 0.25, z0), (x1, Y, z1), FL, ''); b.bx(METAL, (x0 + 0.5, Y - 1.15, z0 + 0.5), (x1 - 0.5, Y - 0.25, z1 - 0.5), WH, '+y'); L = x1 - x0 > z1 - z0; n = int(max(x1 - x0, z1 - z0) / 3)
        for i in range(n + 1):                                             # 腕木
            t = i / n
            if L: x = x0 + 0.1 + (x1 - x0 - 0.2) * t; b.bx(METAL, (x - 0.06, Y - 0.6, z0 + 0.02), (x + 0.06, Y - 0.25, z1 - 0.02), ST, '+y')
            else: z = z0 + 0.1 + (z1 - z0 - 0.2) * t; b.bx(METAL, (x0 + 0.02, Y - 0.6, z - 0.06), (x1 - 0.02, Y - 0.25, z + 0.06), ST, '+y')
        for i in range(n):
            t = (i + 0.5) / n; x, z = (x0 + (x1 - x0) * t, (z0 + z1) / 2) if L else ((x0 + x1) / 2, z0 + (z1 - z0) * t); b.box('LRT_Lamp', (x, Y - 1.17, z), (1.2, 0.05, 0.16) if L else (0.16, 0.05, 1.2), '#ffffff')
        m = max(2, round(max(x1 - x0, z1 - z0) / 13))
        for i in range(m):
            t = (i + 0.5) / m; x, z = (x0 + (x1 - x0) * t, (z0 + z1) / 2) if L else ((x0 + x1) / 2, z0 + (z1 - z0) * t); b.cyl('LRT_Plain', (x, 0, z), (x, Y - 1.9, z), 0.42, 0.42, 20, '#d9d8d2', ''); b.cyl('LRT_Plain', (x, 0, z), (x, 0.35, z), 0.62, 0.62, 20, '#8f8c84', '1')
            q = 2.6; b.bx(METAL, (x - (0.35 if L else q), Y - 1.9, z - (q if L else 0.35)), (x + (0.35 if L else q), Y - 1.15, z + (q if L else 0.35)), WH, '+y')
    # 手すり（強化ガラス）と笠木、屋根
    def bal(x0, z0, x1, z1):
        L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L / 1.5)); b.quad('LRT_Pane', [(x0, Y + 0.12, z0), (x1, Y + 0.12, z1), (x1, Y + 1.12, z1), (x0, Y + 1.12, z0)], '#ffffff'); b.tube('LRT_Metal', [(x0, Y + 1.18, z0), (x1, Y + 1.18, z1)], 0.04, 6, '#c9cdce', '')
        for i in range(n + 1): x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n; b.bx(METAL, (x - 0.03, Y, z - 0.03), (x + 0.03, Y + 1.16, z + 0.03), '#a5acae', '-y')
    for s in ((18.1, -80, 18.1, -4.6), (25.9, -68, 25.9, 2.5), (18.1, -79.9, 25.9, -79.9), (18.1, -4.5, -20.4, -4.5), (18.0, 2.5, -13, 2.5), (-26.9, -4.5, -26.9, 40), (-20.5, 9, -20.5, 36), (18.1, 2.5, 25.9, 2.5), (-20.4, -4.5, -26.9, -4.5)): bal(*s)
    def roof(x0, z0, x1, z1):
        L = x1 - x0 > z1 - z0; R = Y + 3.5; b.bx(METAL, (x0, R, z0), (x1, R + 0.16, z1), '#dfe3e3', ''); m = round(max(x1 - x0, z1 - z0) / 5.5); b.bx(METAL, (x0 - 0.06, R - 0.12, z0 - 0.06), (x1 + 0.06, R + 0.02, z0 + 0.1), ST); b.bx(METAL, (x0 - 0.06, R - 0.12, z1 - 0.1), (x1 + 0.06, R + 0.02, z1 + 0.06), ST)
        for i in range(m + 1):
            t = i / m
            for e in (0.08, 0.92):
                x, z = (x0 + 0.3 + (x1 - x0 - 0.6) * t, z0 + (z1 - z0) * e) if L else (x0 + (x1 - x0) * e, z0 + 0.3 + (z1 - z0 - 0.6) * t); b.cyl('LRT_Metal', (x, Y, z), (x, R, z), 0.075, 0.075, 10, WH, '')
            if i < m: x, z = (x0 + (x1 - x0) * (t + 0.5 / m), (z0 + z1) / 2) if L else ((x0 + x1) / 2, z0 + (z1 - z0) * (t + 0.5 / m)); b.box('LRT_Lamp', (x, R - 0.03, z), (1.8, 0.06, 0.14) if L else (0.14, 0.06, 1.8), '#ffffff')
    roof(19.0, -78, 25.4, 1.8); roof(-19.8, -3.9, 17.6, 1.4)
    # 階段（下りる向き dx,dz）
    def stair(x, z, dx, dz, w):
        n = 44; rise = Y / n; run = 0.30; k = 0.0; U = Vector((dx, 0, dz)); V = Vector((-dz, 0, dx)); O = Vector((x, 0, z)); P = lambda a, c, y: O + U * a + V * c + Vector((0, y, 0))
        for i in range(n):
            y = Y - i * rise; b.q(FREE, [P(k, -w / 2, y), P(k, w / 2, y), P(k, w / 2, y - rise), P(k, -w / 2, y - rise)], '#b7b2a7'); b.q(FREE, [P(k, w / 2, y - rise), P(k, -w / 2, y - rise), P(k + run, -w / 2, y - rise), P(k + run, w / 2, y - rise)][::-1], '#d0cabd'); k += run
            if i == 21: b.q(FREE, [P(k, w / 2, y - rise), P(k, -w / 2, y - rise), P(k + 1.5, -w / 2, y - rise), P(k + 1.5, w / 2, y - rise)][::-1], '#d0cabd'); k += 1.5
        A = [(0, Y), (6.6, Y / 2), (8.1, Y / 2), (k, 0)]
        for s in (-1, 1):
            c = s * w / 2
            for (a0, y0), (a1, y1) in zip(A, A[1:]):
                Q = [P(a0, c, y0 - 0.55), P(a1, c, y1 - 0.55), P(a1, c, y1 + 0.15), P(a0, c, y0 + 0.15)]; b.q(METAL, Q, WH); b.q(METAL, Q[::-1], WH); b.quad('LRT_Pane', [P(a0, c, y0 + 0.2), P(a1, c, y1 + 0.2), P(a1, c, y1 + 1.05), P(a0, c, y0 + 1.05)], '#ffffff'); b.tube('LRT_Metal', [P(a0, c, y0 + 1.1), P(a1, c, y1 + 1.1)], 0.04, 6, '#c9cdce', '')
            b.q(METAL, [P(0, -w / 2, Y - 0.6), P(6.6, -w / 2, Y / 2 - 0.6), P(6.6, w / 2, Y / 2 - 0.6), P(0, w / 2, Y - 0.6)][::s], '#c9c8c2'); b.q(METAL, [P(8.1, -w / 2, Y / 2 - 0.6), P(k, -w / 2, -0.4), P(k, w / 2, -0.4), P(8.1, w / 2, Y / 2 - 0.6)][::s], '#c9c8c2')
        b.cyl('LRT_Plain', P(7.3, 0, 0), P(7.3, 0, Y / 2 - 0.6), 0.32, 0.32, 14, '#d9d8d2', '')
    stair(-16.7, 2.6, 0, 1, 4.6); stair(-23.7, 40.0, 0, 1, 5.6)
    # 昇降機（ガラスの塔）
    for x, z in ((14.5, 4.6), (-18.6, 37.5)):
        for a, c in ((-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3)): b.bx(METAL, (x + a - 0.09, 0, z + c - 0.09), (x + a + 0.09, Y + 4.0, z + c + 0.09), ST, '-y')
        for y in (0.1, 3.8, Y, Y + 3.9): b.bx(METAL, (x - 1.4, y - 0.09, z - 1.4), (x + 1.4, y + 0.09, z + 1.4), ST)
        for s in (1, -1): b.quad('LRT_Pane', [(x - 1.3, 0.2, z + s * 1.3), (x + 1.3, 0.2, z + s * 1.3), (x + 1.3, Y + 3.8, z + s * 1.3), (x - 1.3, Y + 3.8, z + s * 1.3)], '#ffffff'); b.quad('LRT_Pane', [(x + s * 1.3, 0.2, z - 1.3), (x + s * 1.3, 0.2, z + 1.3), (x + s * 1.3, Y + 3.8, z + 1.3), (x + s * 1.3, Y + 3.8, z - 1.3)], '#ffffff')
        b.bx(FREE, (x - 0.9, 4.2, z - 0.9), (x + 0.9, 6.5, z + 0.9), '#c9cccb')
    # 案内板
    f = Face((-14, 0, -4.62), (-1, 0, 0), (0, 0, -1)); fbox(b, f, METAL, -26, -8, Y - 1.05, Y - 0.2, 0, 0.1, '#17345c'); text(b, f, '宇都宮駅西口', -20.5, Y - 0.62, 0.55, '#ffffff', 0.12); text(b, f, 'Utsunomiya Sta. West', -12.6, Y - 0.62, 0.36, '#ffffff', 0.12)
    f = Face((-27.02, 0, 0), (0, 0, 1), (-1, 0, 0)); fbox(b, f, METAL, 8, 22, Y - 1.05, Y - 0.2, 0, 0.1, '#17345c'); text(b, f, '← JR線・新幹線   バスのりば ↓', 15, Y - 0.62, 0.46, '#ffffff', 0.12)
    return b.obj('SW_Deck', angle=30)


def bus():
    b = HB(); b.bx(FREE, (-6, 0, -1.4), (6, 0.16, 1.3), '#cfc9bc', '-y')
    for x in (-4.8, 0, 4.8): b.bx(METAL, (x - 0.07, 0.16, -0.95), (x + 0.07, 2.75, -0.81), '#6d7579', '-y'); b.tube('LRT_Metal', [(x, 2.45, -0.88), (x, 2.82, 1.0)], 0.05, 6, '#6d7579')
    b.bx(METAL, (-6, 2.78, -1.3), (6, 2.92, 1.25), '#d9dddd'); b.quad('LRT_Pane', [(-4.8, 0.4, -0.88), (4.8, 0.4, -0.88), (4.8, 2.3, -0.88), (-4.8, 2.3, -0.88)], '#ffffff'); [b.box('LRT_Lamp', (x, 2.76, 0.1), (2.0, 0.04, 0.12), '#ffffff') for x in (-2.6, 2.6)]
    for x in (-2.4, 2.4): b.bx(FREE, (x - 1.2, 0.56, -0.6), (x + 1.2, 0.63, -0.2), '#a2774c'); [b.bx(METAL, (x + k - 0.04, 0.16, -0.55), (x + k + 0.04, 0.56, -0.25), '#55595c', '-y+y') for k in (-0.9, 0.9)]
    b.bx(METAL, (5.3, 0.16, 0.7), (5.42, 2.6, 0.82), '#4b5053', '-y'); b.bx(FREE, (4.95, 1.0, 0.73), (5.77, 2.5, 0.79), '#f4f3ee'); b.bx(FREE, (4.95, 2.1, 0.72), (5.77, 2.5, 0.80), '#1f7a4a'); return b.obj('SW_Bus')


def light():
    b = HB(); b.cyl('LRT_Metal', (0, 0, 0), (0, 8.4, 0), 0.10, 0.07, 12, '#4a5053'); b.cyl('LRT_Metal', (0, 0, 0), (0, 0.5, 0), 0.17, 0.17, 12, '#3f4447')
    for k in (-1, 1): b.tube('LRT_Metal', [(0, 7.9, 0), (k * 0.5, 8.35, 0), (k * 1.5, 8.5, 0)], 0.045, 7, '#4a5053'); b.bx(METAL, (min(k * 1.0, k * 1.9), 8.46, -0.16), (max(k * 1.0, k * 1.9), 8.56, 0.16), '#4a5053'); b.box('LRT_Lamp', (k * 1.45, 8.45, 0), (0.8, 0.03, 0.26), '#ffffff')
    b.bx(FREE, (-0.02, 4.6, 0.12), (0.02, 6.4, 0.72), '#e6b422'); b.tube('LRT_Metal', [(0, 6.42, 0), (0, 6.42, 0.74)], 0.02, 5, '#4a5053'); return b.obj('SW_Light')


def gyoza():
    b = MB(); s = '#b3a993'; b.box('LRT_Plain', (0, 0.35, 0), (1.5, 0.7, 1.2), '#8d8779', 0.03); b.lathe('LRT_Plain', [(0.34, 0.7), (0.38, 1.0), (0.42, 1.5), (0.36, 1.9), (0.22, 2.15), (0.14, 2.3)], 18, s, None, (1, 1, 0.75), True); b.ball('LRT_Plain', (0, 2.42, 0.05), (0.17, 0.20, 0.17), s, 12, 9)
    for i in range(9): a = math.radians(-20 + i * 27.5); b.tube('LRT_Plain', [(math.cos(a) * 0.52, 1.55 + math.sin(a) * 0.62, -0.12), (math.cos(a) * 0.66, 1.55 + math.sin(a) * 0.80, 0.02)], 0.09, 7, s)
    b.lathe('LRT_Plain', [(0.0, -0.10), (0.60, -0.10), (0.68, 0.0), (0.60, 0.06), (0, 0.06)], 20, s, Matrix.Translation((0, 1.55, -0.12)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((1, 1, 1.2, 1)), (1, 1, 1), True); return b.obj('SW_Gyoza', angle=50)


reset(); OB = [k_glass(), k_office(), k_hotel(), k_flat(), k_shop(), k_lobby(), k_cap(), k_pier(), k_roof(), deck(), bus(), light(), gyoza()]
bake_ao([o for o in OB if o.name not in ('SW_Deck', 'TK_Pier')][:0] or [OB[8]], 0.6, 0.9, 12, 0.0, skip=('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Lamp', 'LRT_Pane'))
for o in OB[:7] + [OB[9], OB[10]]: bake_ao([o], 0.6, 0.9, 10, None, skip=('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Lamp', 'LRT_Pane'))
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('west_center.glb', OB)
if 'norender' not in args():
    P = {'TK_Glass': 0, 'TK_Office': 6, 'TK_Hotel': 12, 'TK_Flat': 18}; C = bpy.context.scene.collection.objects
    for o in OB[4:8]: o.hide_render = True
    for o in OB[:4]:
        for j in range(4):
            q = o.copy(); C.link(q); q.matrix_world = Matrix.Translation((P[o.name], 0, 4.8 + 3.6 * j))
        o.hide_render = True
        q = OB[4 if P[o.name] != 12 else 5].copy(); C.link(q); q.hide_render = False; q.matrix_world = Matrix.Translation((P[o.name], 0, 0)); q = OB[6].copy(); C.link(q); q.hide_render = False; q.matrix_world = Matrix.Translation((P[o.name], 0, 4.8 + 14.4))
    OB[8].matrix_world = Matrix.Translation((9, 6, 19.2)); OB[9].matrix_world = Matrix.Translation((100, 0, 0)); OB[10].matrix_world = Matrix.Translation((90, -22, 0)); OB[11].matrix_world = Matrix.Translation((82, -14, 0)); OB[12].matrix_world = Matrix.Translation((86, -30, 0))
    stage(None, (0.35, 0.7, 0.6)); bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.02)); m = bpy.data.materials.new('_g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.2, 0.19, 1); bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c; c.data.clip_end = 3000
    shot('wc_kit', (2, 6, 24), (10, 10, 0), 22); shot('wc_deck', (60, 9, 62), (98, 4, 4), 24); shot('wc_gyoza', (89, 1.8, 36), (87, 2.0, 28), 28)
