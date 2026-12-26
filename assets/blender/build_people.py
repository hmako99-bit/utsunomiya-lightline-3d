"""乗客・歩行者 passenger.glb: [norender] [noexport] [only=...]

Person_0..9 … 立っている人（1体1メッシュ）。人の正面は +x、足もとが原点
W0..W3_Body/Thigh/Shin/UArm/FArm … 歩く人の部品（関節が原点。動きはゲーム側）
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *

HEAD = [  # あごからの高さ, 半幅, 前, 後, 中心x
    (0.000, 0.020, 0.030, 0.012, 0.040), (0.012, 0.036, 0.044, 0.030, 0.030), (0.040, 0.052, 0.058, 0.055, 0.016), (0.075, 0.062, 0.066, 0.076, 0.007),
    (0.110, 0.068, 0.068, 0.088, 0.001), (0.140, 0.071, 0.068, 0.096, -0.002), (0.170, 0.071, 0.070, 0.098, -0.004), (0.198, 0.064, 0.062, 0.088, -0.006), (0.220, 0.044, 0.042, 0.062, -0.008), (0.232, 0.004, 0.004, 0.006, -0.010)]


def hring(y):
    if y <= HEAD[0][0]: return (0.060, 0.030, 0.078, 0.0)
    for a, b in zip(HEAD, HEAD[1:]):
        if y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in range(1, 5))
    return HEAD[-1][1:]


def hpt(y, a, off=0.0, back=False):
    """頭の表面の点。a=0 が正面"""
    w, df, db, xc = hring(y)
    if back and y < 0.075: w, df, db, xc = max(w, 0.060 + 0.012 * min(1, -y / 0.1 if y < 0 else 0)), 0.02, 0.084, 0.0
    c, s = math.cos(a), math.sin(a)
    return Vector((xc + (df if c > 0 else db) * c + off * c, y, w * s + off * s))


def head(b, O, sp):
    """O=あごの下の位置"""
    skin, hair = sp.get('skin', '#d9ab8c'), sp['hair']
    n = 14
    tilt = rotZ(-0.34 * sp.get('nod', 0))
    P = lambda v: O + tilt @ v
    b.loft([[P(hpt(y, -2 * math.pi * k / n)) for k in range(n)] for y, *_ in HEAD], lambda i, j: ('LRT_Plain', skin), closed=True)
    b.loft([[P(v) for v in q] for q in ([Vector((0.082, 0.052, 0)), Vector((0.072, 0.054, 0.016)), Vector((0.072, 0.054, -0.016))], [Vector((0.096, 0.066, 0)), Vector((0.070, 0.070, 0.018)), Vector((0.070, 0.070, -0.018))], [Vector((0.072, 0.120, 0)), Vector((0.064, 0.120, 0.009)), Vector((0.064, 0.120, -0.009))])], lambda i, j: ('LRT_Plain', skin), closed=True, flip=False)
    for s in (1, -1):
        b.ball('LRT_Plain', P(Vector((-0.006, 0.092, s * 0.071))), (0.017, 0.030, 0.010), skin, 6, 4)
        q = [hpt(0.110 + dy, a, 0.0035) for dy, a in ((-0.005, s * 0.22), (-0.006, s * 0.58), (0.005, s * 0.55), (0.006, s * 0.25))]
        b.quad('LRT_Plain', [P(v) for v in (q if s < 0 else q[::-1])], '#241a15')
        q = [hpt(0.131 + dy, a, 0.004) for dy, a in ((-0.003, s * 0.18), (-0.003, s * 0.66), (0.003, s * 0.62), (0.005, s * 0.20))]
        b.quad('LRT_Plain', [P(v) for v in (q if s < 0 else q[::-1])], hair)
    q = [hpt(0.040 + dy, a, 0.0035) for dy, a in ((-0.004, -0.30), (-0.004, 0.30), (0.003, 0.30), (0.003, -0.30))]
    b.quad('LRT_Plain', [P(v) for v in q[::-1]], '#a8685a')
    if sp.get('mask'):
        b.loft([[P(hpt(y, a, 0.007)) for a in (1.25, 0.8, 0.4, 0, -0.4, -0.8, -1.25)] for y in (0.004, 0.035, 0.080)], lambda i, j: ('LRT_Plain', '#eef0f0'), closed=False, flip=False)
    # 髪：生え際の高さを角度ごとに決め、頭から浮かせた殻として作る
    m = 20
    st = sp.get('style', 'short')
    nape = dict(short=0.030, bob=-0.020, long=-0.190, pony=0.020, bald=0.05)[st]
    rows = 7
    R = []
    for k in range(m):
        a = -2 * math.pi * k / m
        c = math.cos(a)
        d = abs(math.atan2(math.sin(a), c))
        fr = sp.get('bang', 0.168)
        if d < 0.95: lim = fr + 0.012 * math.sin(a * 5 + sp['h'] * 9)
        elif d < 1.35: lim = fr + (0.088 - fr) * (d - 0.95) / 0.40
        elif d < 1.75: lim = 0.088 if st in ('short', 'pony') else nape
        else: lim = nape + (0.070 - nape) * max(0, (2.2 - d) / 0.45) if st in ('short', 'pony') else nape
        col = []
        for i in range(rows + 1):
            t = i / rows
            y = 0.232 + (lim - 0.232) * t ** 1.5
            th = 0.004 + 0.021 * math.sin(math.pi * min(1, 0.30 + t * 0.72)) + (0.010 * t if st in ('bob', 'long') and d > 1.2 else 0) + 0.0035 * math.sin(a * 4 + i)
            q = hpt(y, a, th, True)
            q.y += 0.018 * (1 - t) ** 2
            col.append(q)
        q = hpt(lim + 0.004, a, -0.004, True); col.append(q)
        R.append(col)
    def hc(i, j):
        g = 1.0 + 0.16 * math.sin(j * 2.3) - 0.22 * (i / rows)
        c = lin(hair)
        return ('LRT_Plain', tuple(x * g for x in c))
    b.loft([[P(R[k][i]) for k in range(m)] for i in range(rows + 2)], hc, closed=True, flip=True)
    b.face([b.add(P(R[k][0])) for k in range(m)][::-1], 'LRT_Plain', hair, True)
    if st == 'pony':
        b.tube('LRT_Plain', [P(Vector(v)) for v in ((-0.095, 0.165, 0), (-0.150, 0.150, 0), (-0.165, 0.060, 0), (-0.140, -0.030, 0))], [0.020, 0.032, 0.030, 0.008], 7, hair)
    if sp.get('cap'):
        b.loft([[P(hpt(y, -2 * math.pi * k / n, o)) for k in range(n)] for y, o in ((0.150, 0.026), (0.196, 0.027), (0.222, 0.026), (0.232, 0.030))], lambda i, j: ('LRT_Plain', sp['cap']), closed=True)
        b.loft([[P(hpt(0.152, a, 0.024)) for a in (0.9, 0.45, 0, -0.45, -0.9)], [P(hpt(0.150, a, 0.024) + Vector((0.075 * math.cos(a * 1.5), -0.018, 0))) for a in (0.9, 0.45, 0, -0.45, -0.9)]], lambda i, j: ('LRT_Plain', sp['cap']), closed=False)
    if sp.get('glasses'):
        for s in (1, -1):
            b.tube('LRT_Plain', [P(hpt(0.112 + 0.017 * math.sin(t), s * (0.42 + 0.24 * math.cos(t)), 0.008)) for t in (2 * math.pi * i / 8 for i in range(9))], 0.0022, 3, '#15161a', caps='')


def torso(b, sp):
    h, fem = sp['h'], sp.get('f', False)
    kid = h < 0.85
    top, low = sp['top'], sp['low']
    n = 14
    kw, kd = (0.86, 0.92) if fem else (1.0, 1.0)
    if kid: kw, kd = 0.80, 0.90
    kw *= sp.get('bw', 1.0); kd *= sp.get('bd', 1.0)                                 # 体格の違い
    K = [(1.010, 0.152, 0.104), (1.120, 0.158, 0.110), (1.240, 0.170, 0.121), (1.310, 0.171, 0.112), (1.360, 0.150, 0.094), (1.398, 0.104, 0.074), (1.428, 0.078, 0.062), (1.440, 0.058, 0.054)]
    if fem: K[0] = (1.010, 0.146, 0.100); K[2] = (1.240, 0.170, 0.130)
    ln = sp.get('len', 0.84)
    hem = [(ln, 0.176 if not sp.get('coat') else 0.205, 0.122 if not sp.get('coat') else 0.150), (min(0.97, ln + 0.10), 0.168, 0.117)]
    K = hem + [k for k in K if k[0] > hem[-1][0] + 0.02]
    lean = sp.get('lean', 0)
    def ring(y, w, d, o=0.0):
        P = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            e = 0.80
            P.append(Vector((math.copysign(abs(c) ** e, c) * (d * kd + o) + lean * (y - 0.9) + (0.010 if y < 1.1 else -0.004), y * h, -math.copysign(abs(s) ** e, s) * (w * kw + o))))
        return P
    R = [ring(*k) for k in K]
    b.loft(R, lambda i, j: ('LRT_Plain', top))
    b.loft([ring(K[0][0], K[0][1], K[0][2]), ring(K[0][0] + 0.02, K[0][1] - 0.02, K[0][2] - 0.02)], lambda i, j: ('LRT_Plain', top), flip=True)
    # 首
    O = Vector((lean * 0.62 + 0.004, 1.468 * h + (0.02 if kid else 0), 0))
    b.tube('LRT_Plain', [(lean * 0.5 - 0.012, 1.405 * h, 0), O + Vector((-0.012, 0.035, 0))], [0.054 * (0.86 if fem or kid else 1), 0.050 * (0.86 if fem or kid else 1)], 10, sp.get('skin', '#d9ab8c'), caps='')
    # 前合わせ・シャツ・ネクタイ
    def fx(y):
        k, m = next(((k, m) for k, m in zip(K, K[1:]) if y <= m[0]), (K[-2], K[-1]))
        t = clamp((y - k[0]) / (m[0] - k[0]), 0, 1)
        return max(p.x for p in ring(y, k[1] + (m[1] - k[1]) * t, k[2] + (m[2] - k[2]) * t))
    if sp.get('shirt'):
        Y = (1.16, 1.24, 1.32, 1.385)
        W = (0.004, 0.028, 0.050, 0.056)
        b.loft([[Vector((fx(y) + 0.004 - 0.012 * (w / 0.05) ** 2, y * h, w)), Vector((fx(y) + 0.008, y * h, 0)), Vector((fx(y) + 0.004 - 0.012 * (w / 0.05) ** 2, y * h, -w))] for y, w in zip(Y, W)], lambda i, j: ('LRT_Plain', sp['shirt']), closed=False)
        if sp.get('tie'):
            b.loft([[Vector((fx(y) + 0.013, y * h, w)), Vector((fx(y) + 0.013, y * h, -w))] for y, w in ((1.17, 0.006), (1.22, 0.020), (1.36, 0.011), (1.385, 0.017))], lambda i, j: ('LRT_Plain', sp['tie']), closed=False)
    if sp.get('zip'):
        b.loft([[Vector((fx(y) + 0.009, y * h, 0.006)), Vector((fx(y) + 0.009, y * h, -0.006))] for y in (max(ln + 0.01, 0.86), 0.95, 1.03, 1.11, 1.18, 1.25, 1.32, 1.37)], lambda i, j: ('LRT_Plain', sp['zip']), closed=False)
    b.tube('LRT_Plain', [Vector((math.cos(a) * 0.060 + lean * 0.5 - 0.010 + 0.012 * math.cos(a), (1.424 - 0.022 * math.cos(a)) * h, math.sin(a) * 0.060)) for a in (2 * math.pi * i / 10 for i in range(11))], 0.012, 5, sp.get('collar', sp.get('shirt', top)), caps='')
    head(b, O, sp)
    if sp.get('skirt'):
        S = [(0.985, 0.150, 0.102), (0.86, 0.182, 0.132), (0.70, 0.205, 0.160), (sp['skirt'], 0.222, 0.178)]
        b.loft([[Vector((p.x * (1 + 0.05 * (k % 2) * (i > 0)), p.y, p.z * (1 + 0.05 * (k % 2) * (i > 0)))) for k, p in enumerate(ring(*s))] for i, s in enumerate(S)], lambda i, j: ('LRT_Plain', low), flip=True)
    bg = sp.get('bag')
    sw = 0.194 * kw
    if bg == 'pack':
        b.box('LRT_Plain', (-0.190 + lean * 0.3, 1.17 * h, 0), (0.145, 0.42 * h, 0.27), sp['bagc'], bevel=0.050)
        b.box('LRT_Plain', (-0.275 + lean * 0.3, 1.09 * h, 0), (0.05, 0.19 * h, 0.21), sp['bagc'], bevel=0.022)
        for k in (1, -1):
            b.tube('LRT_Plain', [(-0.115, 1.36 * h, k * 0.085), (-0.02, 1.425 * h, k * 0.095), (0.085, 1.36 * h, k * 0.105), (0.122, 1.24 * h, k * 0.112), (0.05, 1.08 * h, k * 0.165), (-0.10, 1.02 * h, k * 0.13)], 0.012, 5, sp['bagc'], caps='', flat=(0.6, 1.9))
    elif bg == 'case':
        b.box('LRT_Plain', (0.03, 0.80 * h - 0.21, sw + 0.075), (0.40, 0.29, 0.085), sp['bagc'], bevel=0.020)
        b.tube('LRT_Plain', [(-0.05, 0.80 * h - 0.07, sw + 0.075), (-0.04, 0.80 * h - 0.015, sw + 0.075), (0.09, 0.80 * h - 0.015, sw + 0.075), (0.10, 0.80 * h - 0.07, sw + 0.075)], 0.009, 5, sp['bagc'], caps='')
    elif bg == 'tote':
        z = -(sw + 0.085)
        b.box('LRT_Plain', (0.0, 0.95 * h, z), (0.34, 0.29, 0.10), sp['bagc'], bevel=0.030)
        b.tube('LRT_Plain', [(-0.09, 0.95 * h + 0.13, z), (-0.03, 1.36 * h, -sw * 0.86), (0.03, 1.36 * h, -sw * 0.86), (0.10, 0.95 * h + 0.13, z)], 0.008, 4, sp['bagc'], caps='')
    return kw


def shoe(b, p, sp, k):
    c = sp.get('shoe', '#1b1c1f')
    x, y, z = p
    sec = [(-0.085, 0.030, 0.085), (-0.055, 0.040, 0.098), (0.02, 0.042, 0.085), (0.09, 0.047, 0.055), (0.145, 0.040, 0.045), (0.168, 0.018, 0.034)]
    b.loft([[Vector((x + sx, y + 0.012, z + w)), Vector((x + sx, y + t * 0.7, z + w)), Vector((x + sx, y + t, z + w * 0.55)), Vector((x + sx, y + t, z - w * 0.55)), Vector((x + sx, y + t * 0.7, z - w)), Vector((x + sx, y + 0.012, z - w))] for sx, w, t in sec], lambda i, j: ('LRT_Plain', c), closed=True, flip=False)
    b.box('LRT_Plain', (x + 0.040, y + 0.009, z), (0.250, 0.018, 0.088), '#e6e4de' if c not in ('#1b1c1f', '#2a1a14') else '#0e0f10', bevel=0.007)


def hand(b, p, d, sp, curl=0.4):
    d = d.normalized()
    s = Vector((0, 0, 1)); u = d.cross(s).normalized()
    sk = sp.get('skin', '#d9ab8c')
    b.tube('LRT_Plain', [p - d * 0.012, p + d * 0.045, p + d * 0.090 + u * 0.012 * curl, p + d * 0.150 + u * 0.05 * curl], [0.020, 0.034, 0.034, 0.012], 7, sk, flat=(1.15, 0.52))
    b.tube('LRT_Plain', [p + d * 0.020 + u * 0.018, p + d * 0.070 + u * 0.044], [0.013, 0.008], 5, sk)


LEG_R = [0.092, 0.080, 0.064, 0.060, 0.056]


def static(name, sp):
    b = MB()
    h = sp['h']
    kw = torso(b, sp)
    skin = sp.get('skin', '#d9ab8c')
    bare = bool(sp.get('skirt'))
    legc = sp['low'] if not bare else sp.get('tights', skin)
    fem = sp.get('f') or h < 0.85
    st = sp.get('step', 0.04)
    for k in (1, -1):
        z, f = k * (0.080 if fem else 0.092), k * st
        kf = 0.84 if fem else 1.0
        r = [q * kf for q in LEG_R] if not bare else [0.070, 0.058, 0.046, 0.044, 0.030]
        b.tube('LRT_Plain', [(0.004, 0.93 * h, z * 0.95), (f * 0.35 + 0.006, 0.70 * h, z), (f * 0.75 + 0.014, 0.48 * h, z * 1.02), (f * 0.9 - 0.010, 0.28 * h, z * 1.05), (f - 0.004, 0.065, z * 1.08)], r, 9, legc, caps='1')
        if bare and not sp.get('tights'): b.tube('LRT_Plain', [(f * 0.92 - 0.008, 0.20 * h, z * 1.05), (f - 0.004, 0.065, z * 1.08)], [0.040, 0.034], 8, '#23252b', caps='')
        shoe(b, (f - 0.004, 0, z * 1.10), sp, k)
    sw = 0.150 * kw
    pose = sp.get('pose', 'rest')
    lean = sp.get('lean', 0)
    al = sp.get('sleeve', sp['top'])
    for k in (1, -1):
        S = Vector((lean * 0.44 - 0.004, 1.345 * h, k * sw))
        E = Vector((-0.035 + lean * 0.2, 1.08 * h, k * (sw + 0.046)))
        P = Vector((0.050, 0.845 * h, k * (sw + 0.044)))
        if (pose == 'phone' and k > 0) or pose == 'both': E, P = Vector((0.015, 1.075 * h, k * (sw + 0.045))), Vector((0.215, 1.195 * h, k * (0.055 if pose == 'both' else 0.085)))
        elif pose == 'bag' and k < 0: E, P = Vector((-0.045, 1.10 * h, k * (sw + 0.065))), Vector((0.100, 1.215 * h, k * (sw - 0.03)))
        elif pose == 'pocket': E, P = Vector((-0.090, 1.09 * h, k * (sw + 0.062))), Vector((0.030, 0.900 * h, k * (sw + 0.018)))
        elif pose == 'cross': E, P = Vector((0.030, 1.09 * h, k * (sw + 0.050))), Vector((0.165, 1.135 * h + k * 0.02, -k * 0.045))
        r = [0.044, 0.047, 0.041, 0.037, 0.030]
        if fem: r = [q * 0.85 for q in r]
        b.tube('LRT_Plain', [S + Vector((0, 0.012, -k * 0.020)), S * 0.72 + E * 0.28 + Vector((0, 0, k * 0.012)), E * 0.9 + S * 0.1, E * 0.86 + P * 0.14, P], r, 9, al)
        if pose != 'pocket': hand(b, P, P - E, sp, 1.0 if pose in ('phone', 'both') else 0.4)
    if pose in ('phone', 'both'):
        c = Vector((0.315, 1.262 * h, 0.0 if pose == 'both' else 0.075)); R = rotZ(-0.62)
        b.box('LRT_Plain', c, (0.010, 0.148, 0.072), '#0e1013', rot=R)
        b.quad('LRT_Lamp', [c + R @ Vector(p) for p in ((-0.006, -0.066, -0.032), (-0.006, -0.066, 0.032), (-0.006, 0.066, 0.032), (-0.006, 0.066, -0.032))], '#cfe6ff')
    return b.obj(name, angle=55)


def walker(k, sp):
    h = sp['h']
    b = MB(); torso(b, sp); O = [b.obj(f'W{k}_Body', angle=55)]
    bare = bool(sp.get('skirt')); skin = sp.get('skin', '#d9ab8c')
    c = sp['low'] if not bare else sp.get('tights', skin)
    kf = 0.86 if sp.get('f') else 1.0
    r = [q * kf for q in LEG_R] if not bare else [0.070, 0.058, 0.046, 0.044, 0.030]
    t = MB(); t.tube('LRT_Plain', [(0, 0.05 * h, 0), (0, -0.17 * h, 0), (0, -0.40 * h, 0), (0, -0.45 * h, 0)], [r[0] * 0.92, r[1], r[2] * 1.02, r[2] * 0.80], 9, c); O.append(t.obj(f'W{k}_Thigh', angle=55))
    t = MB(); t.tube('LRT_Plain', [(0, 0.035 * h, 0), (0.002, -0.02 * h, 0), (-0.008, -0.17 * h, 0), (0, -0.44 * h + 0.065, 0)], [r[2] * 0.80, r[2], r[3], r[4]], 9, c); shoe(t, (0, -0.44 * h, 0), sp, 1); O.append(t.obj(f'W{k}_Shin', angle=55))
    al = sp.get('sleeve', sp['top']); f = 0.86 if sp.get('f') else 1.0
    t = MB(); t.tube('LRT_Plain', [(0, 0.030, 0), (0, -0.05, 0), (0, -0.26 * h, 0), (0, -0.30 * h, 0)], [0.050 * f, 0.057 * f, 0.046 * f, 0.036 * f], 9, al); O.append(t.obj(f'W{k}_UArm', angle=55))
    t = MB(); t.tube('LRT_Plain', [(0, 0.02, 0), (0, -0.03, 0), (0, -0.235 * h, 0)], [0.036 * f, 0.044 * f, 0.034 * f], 9, al); hand(t, Vector((0, -0.235 * h, 0)), Vector((0.0, -1, 0)), sp); O.append(t.obj(f'W{k}_FArm', angle=55))
    return O


K1, K2, K3, K4 = '#1a1613', '#2a1f18', '#3d2a1e', '#17130f'
FOLK = [
    dict(h=1.02, top='#2b3442', low='#2b3442', hair=K1, shirt='#eef0f0', tie='#7a2230', bag='case', bagc='#33241a', pose='phone', nod=0.8, len=0.82),
    dict(h=0.94, f=True, top='#b9a48b', low='#3a4152', hair=K2, style='long', bang=0.150, skirt=0.52, tights='#26262c', bag='tote', bagc='#6b3f2c', coat=True, len=0.62, pose='bag', collar='#a8937a', zip='#8d7a64'),
    dict(h=1.00, top='#45606f', low='#2f3b50', hair=K1, bang=0.146, bag='pack', bagc='#23262c', pose='both', nod=0.9, shoe='#e4e4e0', zip='#d8dadb', step=0.03),
    dict(h=0.93, f=True, top='#232c44', low='#39445f', hair=K4, style='bob', bang=0.142, skirt=0.55, bag='pack', bagc='#4a2a30', pose='rest', shoe='#2a1a14', shirt='#f2f3f3', tie='#9b2d36', len=0.90),
    dict(h=0.93, top='#7c6b52', low='#4d4a44', hair='#b9b6b0', bw=1.06, bd=1.22, cap='#5d5a4c', lean=0.12, pose='pocket', step=0.05, glasses=True, zip='#5c4f3c'),
    dict(h=1.03, top='#8d3a2c', low='#23272f', hair=K2, bw=0.94, bd=0.94, bang=0.158, pose='pocket', shoe='#d8d8d4', step=0.08, zip='#5f2519'),
    dict(h=0.96, f=True, top='#d9d2c4', low='#5a6b7d', hair=K3, style='pony', pose='phone', bag='tote', bagc='#c9a23c', nod=0.7, shoe='#e4e4e0', len=0.88),
    dict(h=0.72, top='#d9a02c', low='#2f4a6b', hair=K4, bang=0.150, bag='pack', bagc='#a3242b', pose='rest', shoe='#e4e4e0', skin='#e2b799'),
    dict(h=1.01, top='#6d7378', low='#2c2f35', hair=K1, bw=1.08, bd=1.14, shirt='#cfdcea', pose='cross', glasses=True, step=0.05, len=0.83),
    dict(h=0.95, f=True, top='#3f5b52', low='#22252c', hair=K1, style='bob', bang=0.152, pose='bag', bag='tote', bagc='#1d1f23', mask=True, len=0.80, shoe='#1b1c1f'),
]
WALK = [
    dict(h=1.02, top='#39434f', low='#23272f', hair=K1, shirt='#eef0f0', len=0.82, bag='pack', bagc='#1d2024'),
    dict(h=0.95, f=True, top='#c8b9a6', low='#38465c', hair=K2, style='long', bang=0.150, len=0.80, shoe='#e4e4e0'),
    dict(h=0.94, f=True, top='#7b8f9b', low='#2b2f3a', hair=K3, style='bob', bang=0.150, skirt=0.56, tights='#24252b', len=0.90),
    dict(h=1.00, top='#5b6b4c', low='#4c4a45', hair=K1, bang=0.158, zip='#3b4632', len=0.84, shoe='#d8d8d4'),
]


reset()
O = [static(f'Person_{i}', s) for i, s in enumerate(FOLK)]
for o in O: bake_ao([o], 0.62, 0.22, rays=20, ground=0.0)
W = []
for i, s in enumerate(WALK):
    q = walker(i, s); W += q
    for o in q: bake_ao([o], 0.5, 0.18, rays=20)
export('passenger.glb', O + W)
if 'norender' not in args():
    for o in W: o.hide_render = True
    for i, o in enumerate(O): o.location = (0, -(i - 4.5) * 0.80, 0)
    stage()
    shot('people_front', (8.6, 1.5, 0.6), (0, 0.9, 0), 40)
    shot('people_face', (2.6, 1.62, -2.9), (0, 1.40, -2.3), 60)
    shot('people_back', (-6.4, 1.7, 3.4), (0, 0.9, 0.2), 40)
