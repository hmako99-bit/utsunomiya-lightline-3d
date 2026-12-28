"""JR宇都宮駅をまたぐ区間 jr_station_crossing.glb: [norender] [noexport]

原点は駅の中を通る線路の中心（ゲーム座標 x=-97, z=-199 の地面）。西=-x、南=+z。線路は z=0 を東西に通る。
  JR_Hall   2階コンコース：東北新幹線の高架下、太い柱、木のルーバー天井、ガラスの仕切りの奥に明るい通路と人影
  JR_Yard   1階の在来線 12 線：バラスト・まくらぎ・レール・ホーム・架線の門形柱
  JR_West   西口の商業ビルと、2階の歩行者デッキ
  JR_Pier   高架の橋脚（高さ 1m で作り、ゲーム側で伸ばす）
高さ：高架の軌道面 7.7m、天井 13.4m、新幹線の桁の下面 14.5m（game.js の terminus と合わせる）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facade_kit import *

DECK, CEIL, ROOF_Y, XE, XW, HW = 7.7, 13.4, 14.2, 33.0, -28.5, 6.1       # HW=線路の中心から仕切りガラスまで
CONC, CONC2, STEEL, WOOD, WARM = '#b9b5ab', '#a19d94', '#7f8688', '#a8733f', '#ffd9a0'
TRACKS = [28.5, 24.7, 15.3, 11.5, 2.1, -1.7, -5.5, -9.3, -13.1, -31.5, -35.3, -39.1]   # 在来線 12 線の x
PLATS = [(17.5, 22.5), (4.3, 9.3), (-24.0, -29.3)]


MATS.setdefault('LRT_Conc', MATS['LRT_Plain'])
CONCS = {CONC, CONC2, '#bfbbb1', '#a9a59b', '#aeaaa0', '#c4c0b5'}


class HB(HB):
    """打ち放しコンクリートの色の面は LRT_Conc にする（ゲーム側で jr_portal.glb の焼き込み画像を貼る）"""
    def face(s, idx, mat, col, smooth=False, uv=None): super().face(idx, 'LRT_Conc' if col in CONCS and mat in ('LRT_HWall', 'LRT_Plain') else mat, col, smooth, uv)


def person(b, x, y, z, h, col, r):
    """人影：頭・胴・脚だけの軽い形"""
    s = h / 1.7
    b.ball('LRT_Plain', (x, y + 1.56 * s, z), (0.105 * s, 0.13 * s, 0.105 * s), '#2b211b', 7, 5)
    b.tube('LRT_Plain', [(x, y + 0.80 * s, z), (x, y + 1.12 * s, z), (x, y + 1.38 * s, z), (x, y + 1.44 * s, z)], [0.15 * s, 0.16 * s, 0.19 * s, 0.07 * s], 8, col, flat=(1, 0.75))
    q = r.uniform(-0.18, 0.18)
    for k in (-1, 1): b.tube('LRT_Plain', [(x + k * 0.075, y + 0.84 * s, z), (x + k * (0.08 + q), y, z + k * q * 0.6)], [0.085 * s, 0.05 * s], 6, '#20242b')
    if r.random() < 0.4: b.box('LRT_Plain', (x + 0.24, y + 0.72 * s, z), (0.12, 0.34, 0.28), r.choice(('#5b3a26', '#1d1f22', '#8a2f2b')))


def hall():
    b = HB(); r = random.Random(20)
    # 床版：下面には横桁
    b.bx(FREE, (XW, DECK - 1.25, -HW - 9), (XE, DECK - 0.12, HW + 9), CONC, '+y')
    for x in [XW + 1.2 + i * 5.05 for i in range(13)]: b.bx(FREE, (x - 0.35, DECK - 2.1, -HW - 8.5), (x + 0.35, DECK - 1.25, HW + 8.5), CONC2, '+y')
    for z0, z1 in ((-HW - 9, -4.05), (4.05, HW + 9)): b.q(TILE, [(XW, DECK + 0.12, z1), (XE, DECK + 0.12, z1), (XE, DECK + 0.12, z0), (XW, DECK + 0.12, z0)], '#c9c3b7')
    for k in (-1, 1):                                                  # 軌道と通路の段差、黄色い線
        b.q(FREE, [(XW, DECK - 0.12, k * 4.05), (XE, DECK - 0.12, k * 4.05), (XE, DECK + 0.12, k * 4.05), (XW, DECK + 0.12, k * 4.05)][::-k], '#dcd9d0')
        b.q(FREE, [(XW, DECK + 0.125, k * 4.55 + 0.14), (XE, DECK + 0.125, k * 4.55 + 0.14), (XE, DECK + 0.125, k * 4.55 - 0.14), (XW, DECK + 0.125, k * 4.55 - 0.14)], '#e6b422')
    # 太いコンクリート柱（線路の両側と通路の奥）と梁
    cols = [XW + 3.2 + i * 9.2 for i in range(7)]
    for x in cols:
        for k in (-1, 1):
            b.bx(FREE, (x - 0.62, DECK + 0.12, k * 5.35 - 0.55), (x + 0.62, CEIL, k * 5.35 + 0.55), '#bfbbb1', '+y-y', 0.10)
            b.bx(FREE, (x - 0.66, DECK + 0.12, k * 5.35 - 0.59), (x + 0.66, DECK + 1.15, k * 5.35 + 0.59), '#5d6063', '-y', 0.05)
            b.bx(FREE, (x - 0.66, DECK + 1.75, k * 5.35 - 0.59), (x + 0.66, DECK + 1.87, k * 5.35 + 0.59), '#e6b422', '')
            b.bx(FREE, (x - 0.55, DECK + 0.12, k * (HW + 8.2) - 0.5), (x + 0.55, CEIL, k * (HW + 8.2) + 0.5), '#bfbbb1', '+y-y')
            for y0, w in ((0.1, 0.9), (0.1, 0.9)): b.cyl('LRT_Plain', (x + 3.6 * k, 0, k * (HW + 5)), (x + 3.6 * k, DECK - 2.1, k * (HW + 5)), 0.62, 0.62, 14, '#aeaaa0', '') if y0 else None
        b.bx(FREE, (x - 0.5, CEIL - 0.75, -HW - 9), (x + 0.5, CEIL + 0.5, HW + 9), '#a9a59b')
    # 天井：コンクリートの下地と、線路に沿う木のルーバー、暖かいダウンライト
    b.q(FREE, [(XW, CEIL + 0.42, -HW - 9), (XE, CEIL + 0.42, -HW - 9), (XE, CEIL + 0.42, HW + 9), (XW, CEIL + 0.42, HW + 9)], '#a9a59b')
    b.q(FREE, [(XW, CEIL + 0.46, -HW - 9), (XE, CEIL + 0.46, -HW - 9), (XE, CEIL + 0.46, HW + 9), (XW, CEIL + 0.46, HW + 9)], '#24262a')   # 日差しをさえぎる裏板
    for x in [XW + 1.4 + i * 3.07 for i in range(20)]:                # 天井に直付けの線状照明（ルーバーの間）
        for z in (-7.9, -4.74, -1.58, 1.58, 4.74, 7.9):
            if min(abs(x + 1.5 - c) for c in cols) < 1.9: continue
            b.bx(FREE, (x + 0.35, CEIL + 0.34, z - 0.10), (x + 2.65, CEIL + 0.42, z + 0.10), '#c9c7c0', '+y'); b.box('LRT_Light', (x + 1.5, CEIL + 0.33, z), (2.2, 0.03, 0.13), '#ffeccf')
    for i in range(27):
        z = -HW - 7.6 + i * (2 * HW + 15.2) / 26
        for j in range(len(cols) + 1):
            x0 = XW + 0.1 if j == 0 else cols[j - 1] + 0.52; x1 = XE - 0.1 if j == len(cols) else cols[j] - 0.52
            b.bx(FREE, (x0, CEIL - 0.10, z - 0.055), (x1, CEIL + 0.20, z + 0.055), WOOD, '+y+x-x')
    for x in [XW + 1.4 + i * 3.07 for i in range(20)]:
        for z in (-HW - 6.2, -HW - 2.4, -3.3, 0, 3.3, HW + 2.4, HW + 6.2):
            if min(abs(x - c) for c in cols) < 0.75: continue
            b.cyl('LRT_Plain', (x, CEIL + 0.42, z), (x, CEIL - 0.02, z), 0.17, 0.17, 10, '#d9d6cd', ''); b.cyl('LRT_Light', (x, CEIL + 0.10, z), (x, CEIL + 0.06, z), 0.15, 0.15, 10, WARM, '1')
    # 光の帯（柱ぎわの間接照明）
    for k in (-1, 1): b.bx(FREE, (XW, CEIL - 0.42, k * (HW + 0.05) - 0.12), (XE, CEIL - 0.18, k * (HW + 0.05) + 0.12), '#3c3f42'); b.box('LRT_Light', ((15.7 + XE) / 2, CEIL - 0.45, k * (HW - 0.02)), (XE - 15.7, 0.05, 0.10), '#ffe7c4')   # 西側は jr_portal.glb の照明器具
    # ガラスの仕切り：枠・腰壁・自動ドア・案内板
    for k in (-1, 1):
        z = k * HW; n = 26; w = (XE - XW) / n
        b.quad('LRT_Pane', [(XW, DECK + 0.12, z), (XE, DECK + 0.12, z), (XE, CEIL - 0.45, z), (XW, CEIL - 0.45, z)][::k], '#ffffff', two=False)
        for i in range(n + 1): b.bx(METAL, (XW + i * w - 0.035, DECK + 0.12, z - 0.06), (XW + i * w + 0.035, CEIL - 0.42, z + 0.06), '#3a3d40', '+y-y')
        for y in (DECK + 0.2, DECK + 2.6, CEIL - 0.5): b.bx(METAL, (XW, y - 0.05, z - 0.05), (XE, y + 0.05, z + 0.05), '#3a3d40', '+x-x')
        b.bx(FREE, (XW, DECK + 1.0, z - k * 0.10 - 0.02), (XE, DECK + 1.09, z - k * 0.10 + 0.02), '#e8e6de')                      # 衝突防止の帯
        # 奥の明るい壁：店先・改札・広告。発光する面の上に人影と什器
        zb = k * (HW + 8.75); f = Face((XW if k < 0 else XE, DECK, zb), (1, 0, 0) if k < 0 else (-1, 0, 0), (0, 0, 1) if k < 0 else (0, 0, -1)); L = XE - XW
        b.q(FREE, [f(0, 0), f(L, 0), f(L, 5.7), f(0, 5.7)], '#d8cfbf'); u = 1.0
        while u < L - 5:
            W = r.uniform(4.2, 7.2); c = r.choice(('#ffcf8a', '#ffe3b8', '#ffd7a4', '#fff0d2', '#ffc27a')); s = r.choice(('#7a2f27', '#2c4a3b', '#1f3a56', '#3b332b', '#8a5a1e', '#d9d4c8'))
            b.quad('LRT_Light', [f(u, 0.25, 0.05), f(u + W, 0.25, 0.05), f(u + W, 3.0, 0.05), f(u, 3.0, 0.05)], c); fbox(b, f, FREE, u - 0.1, u + W + 0.1, 3.0, 3.75, 0, 0.35, s)
            text(b, f, r.choice(('おみやげ', '餃子', 'カフェ', 'きっぷうりば', '駅弁', 'BAKERY', '書店', '改札口')), u + W / 2, 3.38, 0.46, '#fff4dc', 0.36, 0.03)
            for q in range(int(W / 0.9)): x0 = u + 0.3 + q * 0.9; hh = r.uniform(0.5, 1.7); fbox(b, f, FREE, x0, x0 + 0.72, 0, hh, 0.06, 0.55, r.choice(('#5a4a3a', '#8b7a63', '#6a2f28', '#3c4d42', '#c9b89a')), 'b')
            u += W + r.uniform(0.6, 1.6)
        for i in range(5): x = XW + 6 + i * 12; b.bx(FREE, (x - 1.7, CEIL - 1.5, z + k * 1.3 - 0.09), (x + 1.7, CEIL - 0.85, z + k * 1.3 + 0.09), '#17345c'); b.box('LRT_Light', (x, CEIL - 1.17, z + k * 1.2), (3.2, 0.46, 0.03), '#e9f0ff')
    # 外側の壁：帯窓の駅舎。屋根
    for k in (-1, 1):
        zb = k * (HW + 9); f = Face((XE if k < 0 else XW, 0, zb), (-1, 0, 0) if k < 0 else (1, 0, 0), (0, 0, k)); L = XE - XW
        hs = [(1.2 + i * 4.05, 4.6 + i * 4.05, DECK + 0.9, DECK + 4.4) for i in range(15)]
        wall(b, f, FREE, 0, L, DECK - 1.25, ROOF_Y + 0.6, hs, '#ddd8cc')
        for h in hs: window(b, f, h, 0.18, '#ddd8cc', '#4a4d4f', mull=(0.5,), t=FREE)
        fbox(b, f, FREE, 0, L, ROOF_Y + 0.35, ROOF_Y + 0.95, -0.3, 0.35, '#8f9599'); text(b, f, '宇都宮駅', L / 2, ROOF_Y - 0.55, 1.15, '#0a7a3c', 0.02, 0.10)
    b.q(FREE, [(XW, ROOF_Y, HW + 9), (XE, ROOF_Y, HW + 9), (XE, ROOF_Y, -HW - 9), (XW, ROOF_Y, -HW - 9)], '#8f8e88')
    # 両端の出入口：門形の枠と、暗い開口の上の壁
    for x, s in ((XE, 1), (XW, -1)):
        f = Face((x, 0, HW + 9 if s > 0 else -HW - 9), (0, 0, -1 if s > 0 else 1), (s, 0, 0)); L = 2 * HW + 18
        hs = [(1.0, 8.2, DECK + 0.5, CEIL - 0.6), (9.0, L - 9.0, DECK - 1.25, CEIL - 0.2), (L - 8.2, L - 1.0, DECK + 0.5, CEIL - 0.6)]
        wall(b, f, FREE, 0, L, DECK - 1.25, ROOF_Y + 0.6, hs, '#e4dfd3')
        for h in (hs[0], hs[2]): window(b, f, h, 0.2, '#e4dfd3', '#4a4d4f', mull=(0.25, 0.5, 0.75), t=FREE)
        for u in (8.45, L - 8.45): fbox(b, f, FREE, u - 0.55, u + 0.55, DECK - 1.25, ROOF_Y + 0.6, 0, 0.7, '#c9c4b8', 'b')
        fbox(b, f, FREE, 7.9, L - 7.9, CEIL - 0.25, ROOF_Y + 0.6, 0, 0.9, '#f0b51c'); s > 0 and text(b, f, 'JR 宇都宮駅', L / 2, CEIL + 0.6, 0.66, '#17181b', 0.92, 0.04)   # 西面は鈑桁が前に来る
        fbox(b, f, FREE, -0.2, L + 0.2, ROOF_Y + 0.35, ROOF_Y + 0.95, -0.3, 0.35, '#8f9599')
    # 新幹線の高架を受ける横梁（下面 14.5 のすぐ下、西の端）
    return b.obj('JR_Hall', angle=30)


def yard():
    b = HB(); Z = 118.0; r = random.Random(9)
    for x0, x1 in ((-41.5, -27.0), (-16.2, 31.3)): b.q(FREE, [(x0, 0.10, Z), (x1, 0.10, Z), (x1, 0.10, -Z), (x0, 0.10, -Z)], '#6f675d')
    for x in TRACKS:
        n = 12
        for i in range(n): z0 = -Z + i * 2 * Z / n; b.quad('LRT_Plain', [(x - 1.55, 0.24, z0 + 2 * Z / n), (x + 1.55, 0.24, z0 + 2 * Z / n), (x + 1.55, 0.24, z0), (x - 1.55, 0.24, z0)], r.choice(('#81776a', '#7a7065', '#877d70')))
        for k in (-1, 1): b.quad('LRT_Plain', [(x + k * 1.55, 0.24, Z), (x + k * 2.0, 0.10, Z), (x + k * 2.0, 0.10, -Z), (x + k * 1.55, 0.24, -Z)][::k], '#6e655a')
        for i in range(int(2 * 62 / 1.3)): b.box('LRT_Plain', (x, 0.27, -62 + i * 1.3), (2.05, 0.10, 0.24), '#8f8b83', skip='-y')
        for k in (-1, 1): b.box('LRT_Metal', (x + k * 0.5335, 0.39, 0), (0.07, 0.15, 2 * Z), '#8a6d58', skip='-y+z-z'); b.box('LRT_Metal', (x + k * 0.5335, 0.468, 0), (0.05, 0.006, 2 * Z), '#e4e6e6', skip='-y+z-z')
    for a, c in PLATS:
        x0, x1 = min(a, c), max(a, c); m = (x0 + x1) / 2
        b.bx(FREE, (x0, 0.1, -90), (x1, 1.2, 90), '#b5b1a7', '-y')
        for x, k in ((x0, 1), (x1, -1)): b.q(FREE, [(x + k * 0.85 - 0.16, 1.206, 90), (x + k * 0.85 + 0.16, 1.206, 90), (x + k * 0.85 + 0.16, 1.206, -90), (x + k * 0.85 - 0.16, 1.206, -90)], '#e6b422')
        for z in range(-84, 85, 12):
            if abs(z) < 14: continue
            b.bx(METAL, (m - 0.14, 1.2, z - 0.14), (m + 0.14, 4.9, z + 0.14), '#6d777a', '-y+y')
            for k in (-1, 1): b.tube('LRT_Metal', [(m, 4.2, z), (m + k * 2.4, 5.05, z)], 0.06, 5, '#6d777a')
        for z0, z1 in ((-88, -17), (17, 88)): b.bx(FREE, (x0 + 0.2, 4.95, z0), (x1 - 0.2, 5.15, z1), '#d5d8d6'); b.box('LRT_Lamp', (m - 1.2, 4.9, (z0 + z1) / 2), (0.14, 0.05, z1 - z0 - 4), '#ffffff')
        for z in (-60, -30, 30, 60): b.bx(FREE, (m - 0.06, 3.2, z - 1.4), (m + 0.06, 3.9, z + 1.4), '#f3f4f2'); b.bx(FREE, (m - 0.07, 3.28, z - 1.4), (m + 0.07, 3.42, z + 1.4), '#0a7a3c')
        for i in range(18):
            z = r.uniform(-80, 80); person(b, r.uniform(x0 + 1.1, x1 - 1.1), 1.2, z, r.uniform(1.52, 1.8), r.choice(('#22262c', '#3a3f4a', '#5b4636', '#7a2d2a', '#c9c3b6', '#2f4a62')), r)
    # 架線の門形柱とビーム、ちょう架線
    for z in (-104, -74, -44, -22, 22, 44, 74, 104):
        for x0, x1 in ((-41.6, -29.8), (-15.4, 30.6)):
            for x in (x0, x1): b.bx(METAL, (x - 0.16, 0.1, z - 0.16), (x + 0.16, 6.5, z + 0.16), '#8b9294', '-y')
            for y in (5.85, 6.35): b.box('LRT_Metal', ((x0 + x1) / 2, y, z), (x1 - x0, 0.09, 0.09), '#8b9294')
            n = int((x1 - x0) / 1.2)
            for i in range(n): u = x0 + (i + 0.5) * (x1 - x0) / n; d = (x1 - x0) / n / 2 * (1 if i % 2 else -1); b.tube('LRT_Metal', [(u - d, 5.85, z), (u + d, 6.35, z)], 0.025, 4, '#8b9294', '')
        for x in TRACKS: b.cyl('LRT_Plain', (x, 5.85, z), (x, 5.45, z), 0.05, 0.03, 6, '#e6e2d8')
    for x in TRACKS: b.box('LRT_Plain', (x, 5.42, 0), (0.025, 0.025, 2 * Z), '#1c1d1e', skip='+z-z')
    # 停車中の在来線電車（銀色の車体に、オレンジと緑の帯）
    for x, z0, n in ((15.3, -70, 6), (-5.5, -30, 5), (-31.5, -52, 4)):
        for i in range(n):
            z = z0 + i * 20.2; b.bx(METAL, (x - 1.42, 1.15, z), (x + 1.42, 4.0, z + 19.7), '#c4c8c9', '-y', 0.18)
            b.bx(FREE, (x - 1.2, 0.55, z + 0.6), (x + 1.2, 1.2, z + 19.1), '#33363a', '+y'); b.bx(FREE, (x - 1.0, 4.0, z + 3), (x + 1.0, 4.25, z + 16), '#9a9fa0', '-y')
            for k in (-1, 1):
                for y0, y1, c in ((3.66, 3.80, '#e8731c'), (3.80, 3.92, '#2f8a3a'), (1.55, 1.72, '#e8731c'), (1.72, 1.86, '#2f8a3a')): X = x + k * 1.426; b.q(FREE, [(X, y0, z + 19.5), (X, y0, z + 0.2), (X, y1, z + 0.2), (X, y1, z + 19.5)][::k], c)
                for j in range(4):
                    X = x + k * 1.43; c = z + 2.4 + j * 4.95; b.quad('LRT_HGlass', [(X, 2.2, c + 2.6), (X, 2.2, c + 0.9), (X, 3.4, c + 0.9), (X, 3.4, c + 2.6)][::k], '#3c4a52')
                    b.q(METAL, [(X, 1.3, c + 0.65), (X, 1.3, c - 0.65), (X, 3.5, c - 0.65), (X, 3.5, c + 0.65)][::k], '#aab0b2')
    return b.obj('JR_Yard', angle=30)


def west():
    """西口の商業ビル（線路の東側、x=-150..-131 世界）。ホームへ直結する2階の出入口つき"""
    b = HB(); r = random.Random(4); x0, x1, z0, z1, H = -50.5, -34.6, 34.0, 158.0, 27.0
    f = Face((x0, 0, z0), (0, 0, 1), (-1, 0, 0)); L = z1 - z0; hs = []
    for i in range(20): u = 1.4 + i * 6.12; hs.append((u, u + 4.9, DECK + 0.4, DECK + 4.6)); hs.append((u, u + 4.9, 0.5, 5.6)); [hs.append((u + 0.5, u + 4.4, y, y + 2.2)) for y in (15.0, 19.2, 23.2)]
    wall(b, f, FREE, 0, L, 0, H, hs, '#e6ddcc')
    for h in hs: window(b, f, h, 0.22, '#d9cfbd', '#3f4244', mull=(0.33, 0.66), t=FREE)
    for y in (6.3, 13.6, 17.9, 22.1): fbox(b, f, FREE, 0, L, y, y + 0.4, 0, 0.22, '#c2b7a3', 'lr')
    for u in range(8, 124, 17): fbox(b, f, FREE, u, u + 1.0, 0, H, 0, 0.45, '#b98a5e', 'b')
    fbox(b, f, FREE, 0, L, H, H + 1.0, -0.3, 0.3, '#b7ad9b')
    for u, s, c in ((26, '駅ビル', '#8a2f2b'), (62, '宇都宮駅西口', '#1d4f3a'), (100, 'STATION MALL', '#2a2d31')): text(b, f, s, u, 26.25, 1.3, c, 0.03, 0.18)
    fbox(b, f, FREE, 0, L, DECK + 5.2, DECK + 5.5, 0, 3.6, '#f3efe6', '')                                         # 2階の庇
    for u in range(3, 124, 6): b.box('LRT_Lamp', (x0 - 2.0, DECK + 5.17, z0 + u), (0.5, 0.05, 0.5), '#ffffff')
    for a, c, n in (((x0, 0, z1), (x1, 0, z1), (0, 0, 1)), ((x1, 0, z0), (x0, 0, z0), (0, 0, -1))): g = Face(a, ((c[0] - a[0]) / (x1 - x0), 0, 0), n); wall(b, g, FREE, 0, x1 - x0, 0, H + 1, [(2 + i * 4, 4.6 + i * 4, y, y + 2) for i in range(3) for y in (8.6, 15.2, 19.4, 23.4)], '#ddd3c1'); [window(b, g, (2 + i * 4, 4.6 + i * 4, y, y + 2), 0.2, '#d2c7b4', '#3f4244', t=FREE) for i in range(3) for y in (8.6, 15.2, 19.4, 23.4)]
    b.q(FREE, [(x1, 0, z1), (x1, 0, z0), (x1, H + 1, z0), (x1, H + 1, z1)], '#d2c8b6'); b.q(FREE, [(x0, H, z1), (x1, H, z1), (x1, H, z0), (x0, H, z0)], '#96938c')
    for i in range(9): b.bx(METAL, (x0 + 5, H, z0 + 8 + i * 12), (x0 + 10, H + r.uniform(1.6, 3.2), z0 + 14 + i * 12), '#b7babb', '-y')
    return b.obj('JR_West', angle=30)


def pier():
    """T 形の橋脚。y=0..1 を高さに合わせて伸ばす（梁の厚みは別に JR_Cap）"""
    b = HB(); b.t = FREE
    b.bx(FREE, (-0.85, 0, -1.6), (0.85, 1, 1.6), CONC, '+y-y', 0.0); return b.obj('JR_Pier')


def capb():
    b = HB(); b.t = FREE; P = [(-3.9, 0), (3.9, 0), (3.9, -0.65), (1.7, -1.7), (-1.7, -1.7), (-3.9, -0.65)]; n = len(P)
    for x, k in ((-1.0, 0), (1.0, 1)): b.quad('LRT_HWall', [(x, y, z) for z, y in (P if not k else P[::-1])], CONC)
    for i in range(n): (z0, y0), (z1, y1) = P[i], P[(i + 1) % n]; b.quad('LRT_HWall', [(1.0, y0, z0), (-1.0, y0, z0), (-1.0, y1, z1), (1.0, y1, z1)][::-1], '#c4c0b5')
    return b.obj('JR_Cap')


reset(); OB = [hall(), yard(), west(), pier(), capb()]
skip = ('LRT_HGlass', 'LRT_Letter', 'LRT_Light', 'LRT_Lamp', 'LRT_Pane')
bake_ao(OB[:1], 0.6, 1.6, 14, None, skip=skip); bake_ao(OB[1:3], 0.6, 1.4, 12, 0.0, span=200, skip=skip)
for o in OB: print('@@', o.name, tri_count([o]))
if 'noexport' not in args(): export('jr_station_crossing.glb', OB)
if 'norender' not in args():
    OB[3].hide_render = OB[4].hide_render = True; stage(None, (0.5, 0.75, 0.45)); bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.02)); g = bpy.data.materials.new('_g'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.2, 0.19, 1); bpy.context.object.data.materials.append(g)
    shot('jr_in', (30, 10.3, 1.75), (-20, 10.0, 0), 22); shot('jr_east', (78, 13, 26), (20, 8, 0), 26); shot('jr_yard', (24, 5.2, 70), (0, 3.0, 0), 22); shot('jr_west', (-78, 14, 70), (-40, 9, 95), 22)
