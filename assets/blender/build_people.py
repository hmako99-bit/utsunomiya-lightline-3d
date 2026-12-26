"""乗客・歩行者 passenger.glb: [norender] [noexport] [who=A,B] [quick]

4つの人物像を距離場で彫り、しわ・顔・陰影を画像に焼き付けた軽いモデルにする。人の正面は +x、足裏が y=0
  A 会社員（ロングコート・革かばん） B 学生（パーカー・リュック） C 傘と手さげの女性（トレンチ） D ニットの女性（肩かけ）
Person_0..7 … 立ち姿（A0 A1 B0 B1 C0 C1 D0 D1）   Walk_A..D … 骨入りの歩く人（動きはゲーム側）
Sit_0..3・Strap_0..1 … 車内の乗客（床が y=0）
画像: 色 2048px、法線 1024px。法線の青成分は「上着」の範囲で、ゲーム側が1人ずつ上着の色を変えるのに使う
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lrt_common import *
import hashlib, tempfile, time
from sculpt import *

QUICK = 'quick' in args()
VX = 0.0055 if QUICK else 0.004
c3 = lambda h: np.array(lin(h), F32)


def flat(h, cloth=0.0, mask=0.0, var=0.05, f=900):
    """布や革の色。cloth=織り目の濃淡、mask=上着（色替えの対象）"""
    c = c3(h)
    def fn(P):
        g = 1 + (noise(P, 9, 3) - 0.5) * var * 2
        if cloth: g = g * (1 + (noise(P, (f, f * 0.5, f), 5) - 0.5) * cloth * 2)
        return c[None] * g[:, None], mask
    return fn


def seg(P, a, b):
    """線分 a→b に沿った位置 t(m)、軸からの向き"""
    a, b = np.array(a, F32), np.array(b, F32)
    d = b - a; L = np.linalg.norm(d); d = d / L
    q = P - a; t = q @ d
    return t, q - t[:, None] * d, L


def creases(P, a, b, spots, amp, lam, seed, face=(1, 0, 0)):
    """袖やズボンの横じわ。spots=[(軸上の位置, 広がり, 強さ)]、face 側に寄る"""
    t, r, L = seg(P, a, b)
    n = np.linalg.norm(r, axis=1) + 1e-6
    fc = (r @ np.array(face, F32)) / n
    ph = t / lam + 0.55 * fc + 1.5 * noise(P, 9, seed)
    w = np.abs(np.sin(np.pi * ph)); w = 1 - w ** 0.6
    e = sum(k * np.exp(-((t - s) / g) ** 2) for s, g, k in spots)
    return amp * e * (w - 0.35) * (0.55 + 0.45 * fc) * (n < 0.13)


# --- 顔と髪 -------------------------------------------------------------------------
def head(sp):
    fem = sp['f']
    lo = -0.36 if sp['hair'] == 'long' else -0.12
    G = Grid((-0.16, lo, -0.125), (0.135, 0.262, 0.125), 0.003 if QUICK else 0.0019)
    s = G.part('skin', None)
    k = 0.94 if fem else 1.0
    G.add(s, G.ell((-0.014, 0.143, 0), (0.094, 0.086, 0.0735)))
    G.add(s, G.ell((0.018, 0.092, 0), (0.066, 0.074, 0.0575)), 0.035)
    G.add(s, G.ell((0.050, 0.020, 0), (0.026, 0.020, 0.022 * k)), 0.040)
    for z in (1, -1):
        G.add(s, G.cap((0.002, 0.050, z * 0.044 * k), (0.045, 0.018, z * 0.012), 0.019, 0.015), 0.030)
        G.add(s, G.ell((0.056, 0.072, z * 0.034), (0.022, 0.020, 0.018)), 0.026)
    G.add(s, G.cap((0.081, 0.108, 0), (0.0965, 0.0745, 0), 0.0065, 0.0092), 0.013)                 # 鼻
    for z in (1, -1):
        G.add(s, G.ell((0.0855, 0.0700, z * 0.0105), (0.0095, 0.0068, 0.0062)), 0.007)
        G.add(s, G.cap((0.077, 0.1215, z * 0.013), (0.063, 0.1245, z * 0.043), 0.0085, 0.007), 0.014)     # 眉の骨
        G.cut(s, G.ell((0.0930, 0.1035, z * 0.0300), (0.0165, 0.0105, 0.0170)), 0.016)                    # 目のくぼみ
        G.add(s, G.ell((0.0640, 0.1035, z * 0.0305), (0.0150, 0.0130, 0.0165)), 0.003)
    G.add(s, G.ell((0.0815, 0.0475, 0), (0.0085, 0.0042, 0.0185)), 0.006)
    G.add(s, G.ell((0.0800, 0.0395, 0), (0.0085, 0.0050, 0.0155)), 0.006)
    G.cut(s, G.cap((0.0915, 0.0436, -0.0140), (0.0915, 0.0436, 0.0140), 0.0022), 0.003)
    for z in (1, -1):
        R = Matrix.Rotation(z * 0.30, 3, 'Y') @ Matrix.Rotation(0.18, 3, 'Z')
        G.add(s, G.ell((-0.008, 0.092, z * 0.0735), (0.0165, 0.0300, 0.0065), R), 0.006)
        G.cut(s, G.ell((-0.004, 0.094, z * 0.0815), (0.0090, 0.0190, 0.0045), R), 0.004)
    nr = 0.045 if fem else 0.052
    G.add(s, G.cap((-0.022, -0.110, 0), (-0.018, 0.060, 0), nr * 1.08, nr), 0.030)

    base, hairc = c3(sp['skin']), c3(sp['hairc'])
    lipc = c3('#a85a50' if fem else '#a8685a')
    def face(P):
        x, y, z = P[:, 0], P[:, 1], np.abs(P[:, 2])
        c = base[None] * (1 + (noise(P, 34, 2)[:, None] - 0.5) * 0.10)
        red = np.exp(-(((y - 0.072) / 0.018) ** 2 + ((z - 0.034) / 0.016) ** 2)) * (x > 0.03) + 0.8 * np.exp(-(((x - 0.100) / 0.012) ** 2 + ((y - 0.072) / 0.012) ** 2)) + 0.7 * step(0.066, 0.076, z)
        c = c * (1 - red[:, None] * np.array([0.02, 0.17, 0.15], F32))
        if not fem:
            st = step(0.075, 0.035, y) * step(-0.01, 0.02, y) * step(0.0, 0.04, x) * 0.07
            c = c * (1 - st[:, None] * np.array([1.0, 0.85, 0.7], F32))
        fr = x > 0.045
        def put(m, col):
            nonlocal c
            m = (m * fr)[:, None]; c = c * (1 - m) + np.asarray(col, F32)[None] * m
        lx = ((z - 0) / 0.0205) ** 2
        put(step(1.15, 0.75, np.abs(y - 0.0437) / (0.0082 * np.sqrt(np.maximum(1 - lx, 1e-4)))) * (lx < 1) * 0.72, lipc)
        put(step(0.0016, 0.0004, np.abs(y - 0.0437 - 8 * z * z)) * (z < 0.0195), lipc * 0.28)
        ez, ey = z - 0.0305, y - 0.1035 - 0.05 * (z - 0.0305)
        up, dn = 0.0056 if fem else 0.0048, 0.0036
        q = (ez / 0.0128) ** 2 + (ey / np.where(ey > 0, up, dn)) ** 2
        put(step(2.6, 0.9, q) * 0.22, base * np.array([0.55, 0.42, 0.40], F32))
        put(step(1.05, 0.85, q), np.array([0.50, 0.46, 0.43], F32))
        ir = np.sqrt((ez + 0.0005) ** 2 + (y - 0.1040) ** 2)
        put(step(1.05, 0.9, q) * step(0.0056, 0.0050, ir), np.array([0.020, 0.012, 0.008], F32))
        put(step(0.0013, 0.0008, np.sqrt((ez - 0.0014) ** 2 + (y - 0.1062) ** 2)), np.array([0.8, 0.8, 0.8], F32))
        put(step(0.75, 0.95, q) * step(1.75 if fem else 1.5, 1.2, q) * step(-0.0010, 0.0010, ey) * 0.92, np.array([0.012, 0.009, 0.008], F32))
        put(step(0.0011, 0.0004, np.abs(ey - up * np.sqrt(np.maximum(1 - (ez / 0.0150) ** 2, 0)) - 0.0030)) * (np.abs(ez) < 0.013) * 0.40, base * 0.35)
        by = 0.1225 + 0.0030 * np.cos((z - 0.034) * 95) - 0.04 * np.maximum(z - 0.036, 0)
        bw = (0.0021 if fem else 0.0033) * step(0.054, 0.040, z) + 0.0005
        put(step(bw * 1.5, bw * 0.7, np.abs(y - by)) * step(0.0115, 0.0160, z) * step(0.0535, 0.0490, z) * (0.70 if fem else 0.85) * (0.75 + 0.5 * noise(P, (900, 260, 500), 4)), hairc * 0.9)
        nz = np.exp(-(((z - 0.0072) / 0.0032) ** 2 + ((y - 0.0655) / 0.0026) ** 2)) * (x > 0.078)
        put(np.clip(nz * 0.75, 0, 1), base * 0.16)
        return c, 0.0
    G.P[0][2] = face

    # 髪：頭より少し大きい殻を生え際で切り、毛束を足す
    h = G.part('hair', None)
    st = sp['hair']
    G.add(h, G.ell((-0.016, 0.146, 0), (0.106, 0.098, 0.0845) if st != 'mess' else (0.107, 0.101, 0.0860)))
    if st in ('bob', 'long'):
        G.add(h, G.ell((-0.026, 0.088, 0), (0.088, 0.108, 0.0900)), 0.030)
        if st == 'long': G.add(h, G.ell((-0.062, -0.060, 0), (0.046, 0.210, 0.0830)), 0.040)
    sl, X, Y, Z = G.box((-0.16, lo, -0.125), (0.135, 0.262, 0.125))
    A = np.degrees(np.abs(np.arctan2(Z, X + 0.006)))
    if st in ('bob', 'long'): line = np.interp(A, (0, 30, 47, 58, 72, 180), (0.172, 0.170, 0.140, 0.040, -0.004, -0.010) if st == 'bob' else (0.176, 0.172, 0.140, 0.030, -0.080, -0.260))
    else: line = np.interp(A, (0, 38, 58, 72, 86, 98, 112, 180), (0.176, 0.172, 0.150, 0.112, 0.082, 0.112, 0.060, 0.032))
    line = np.broadcast_to(line, h.shape).astype(F32)
    dl = Y - line
    h[...] = smax(h + 0.0085 * (1 - step(0.0, 0.055, dl)).astype(F32) * (st not in ('bob', 'long')), -dl * 0.75, 0.006)
    rn = np.random.default_rng(sp['seed'])
    def lock(p0, p1, p2, r):
        """毛束：根元→中ほど→毛先"""
        q = [np.array(p, F32) for p in (p0, p1, p2)]
        G.add(h, G.cap(q[0], q[1], r, r * 0.9, (1, 1, 1)), 0.012); G.add(h, G.cap(q[1], q[2], r * 0.9, r * 0.25), 0.008)
    def on(a, y, o=0.0):
        """額まわりの点。a=正面からの角度"""
        a = math.radians(a); t = max(0.05, 1 - ((y - 0.143) / 0.098) ** 2) ** 0.5
        return (-0.014 + (0.096 + o) * t * math.cos(a), y, (0.076 + o) * t * math.sin(a))
    if st == 'short':
        for i, a in enumerate(np.linspace(-46, 40, 9)): lock(on(a * 0.55 + 10, 0.232), on(a * 0.9 - 2, 0.203, 0.007), on(a * 1.0 - 14, 0.168 + 0.010 * rn.random(), 0.005), 0.0125)
    elif st == 'mess':
        for i, a in enumerate(np.linspace(-58, 58, 11)): lock(on(a * 0.5, 0.232), on(a * 0.9 + 4, 0.196, 0.011), on(a + 13 * (rn.random() - 0.3), 0.143 + 0.014 * rn.random(), 0.007), 0.0125)
        for i in range(24):
            a = rn.uniform(-180, 180); y = rn.uniform(0.175, 0.225); lock(on(a, y, 0.004), on(a + rn.uniform(-9, 9), y - 0.012, 0.012), on(a + rn.uniform(-24, 24), y - 0.040, 0.014), 0.0115)
    elif st == 'bob':
        for a in np.linspace(-44, 44, 9): lock(on(a * 0.5, 0.234), on(a * 0.92, 0.190, 0.008), on(a, 0.137 + 0.004 * rn.random(), 0.007), 0.0120)
        for z in (1, -1): lock((0.034, 0.170, z * 0.074), (0.030, 0.090, z * 0.084), (0.034, 0.004, z * 0.070), 0.0170)
    else:
        for z in (1, -1):
            lock((0.050, 0.222, z * 0.016), (0.062, 0.165, z * 0.058), (0.042, 0.070, z * 0.079), 0.0125)
            lock((0.030, 0.170, z * 0.076), (0.020, 0.050, z * 0.086), (0.046, -0.120, z * 0.076), 0.0190)
            lock((0.000, 0.100, z * 0.088), (-0.010, -0.040, z * 0.092), (0.020, -0.210, z * 0.080), 0.0200)
    def strands(P):
        a = np.arctan2(P[:, 2], P[:, 0] + 0.02)
        g = np.sin(a * 46 + 5 * noise(P, 30, 1)) * 0.0011 + np.sin(a * 17 + 4 * noise(P, 18, 6)) * 0.0022
        return g * step(0.250, 0.205, P[:, 1])
    G.disp(h, strands, 0.02)
    def hcol(P):
        a = np.arctan2(P[:, 2], P[:, 0] + 0.02)
        g = 0.80 + 0.35 * noise(np.stack([a * 60, P[:, 1] * 22, P[:, 0] * 8], 1), 1.0, 8) + 0.20 * np.sin(a * 17 + 4 * noise(P, 18, 6))
        return hairc[None] * g[:, None], 0.0
    G.P[1][2] = hcol
    return G


# --- 手（右手。左は鏡写し） ------------------------------------------------------------
def hand(sp, curl):
    G = Grid((-0.075, -0.205, -0.075), (0.090, 0.035, 0.055), 0.003 if QUICK else 0.0021)
    s = G.part('skin', None)
    G.add(s, G.cap((0, 0.03, 0), (0.002, -0.02, 0), 0.024, 0.023, (1, 1, 1.25)))
    G.add(s, G.rbox((0.004, -0.055, -0.002), (0.038, 0.044, 0.0145), 0.013), 0.020)
    for i, (x, L) in enumerate(((0.032, 0.070), (0.012, 0.078), (-0.009, 0.073), (-0.028, 0.058))):
        a, k = np.array((x, -0.092, -0.002)), curl * (1 + 0.12 * i)
        b = a + np.array((x * 0.05, -math.cos(k * 0.7), -math.sin(k * 0.7))) * L * 0.55
        c = b + np.array((0, -math.cos(k * 1.9), -math.sin(k * 1.9))) * L * 0.55
        G.add(s, G.cap(a, b, 0.0092, 0.0084), 0.007); G.add(s, G.cap(b, c, 0.0084, 0.0066), 0.004)
    G.add(s, G.cap((0.022, -0.028, -0.004), (0.050, -0.062, -0.014), 0.0135, 0.0105), 0.014)
    G.add(s, G.cap((0.050, -0.062, -0.014), (0.053, -0.092, -0.022 - 0.012 * curl), 0.0102, 0.0078), 0.004)
    b = c3(sp['skin'])
    def col(P):
        r = step(-0.10, -0.16, P[:, 1]) * 0.10
        c = b[None] * (0.97 + (noise(P, 60, 2)[:, None] - 0.5) * 0.12) * (1 - r[:, None] * np.array([0.1, 1.0, 0.9], F32))
        return c, 0.0
    G.P[0][2] = col
    return G


# --- 体と服 -------------------------------------------------------------------------
def dims(f):
    """関節の位置（基準身長 1.72m）。腕は体から20°開いておく（袖と身ごろが付かないように）"""
    zs, zh = (0.147, 0.080) if f else (0.167, 0.086)
    R = [(0, 0.955, 0), (0, 1.10, 0), (-0.012, 1.485, 0), (-0.006, 1.388, zs), (-0.012, 1.120, zs + 0.098), None, None, (0, 0.905, zh), (0.012, 0.490, zh + 0.008), (-0.012, 0.082, zh + 0.012), None, None, None]
    R[5], R[6] = ((x, y, -z) for x, y, z in R[3:5])
    for i in (0, 1, 2): R[10 + i] = (R[7 + i][0], R[7 + i][1], -R[7 + i][2])
    return np.array(R, F32), np.array((0.012, 0.876, zs + 0.180), F32)


def legs(G, f, J, col, r, hem=0.095, amp=1.0):
    F = G.part('legs', col)
    for s in (1, -1):
        h, k, a = J[7] * (1, 1, s), J[8] * (1, 1, s), J[9] * (1, 1, s)
        G.add(F, G.cap(h + (0.004, 0.02, 0), k + (0.0, 0, 0), r[0], r[1]), 0.02 if s < 0 else 0)
        G.add(F, G.cap(k, (a[0] + 0.004, hem - 0.02, a[2]), r[1], r[2], (0.92, 1, 1)), 0.03)
        G.add(F, G.cap(k + (-0.012, -0.05, 0), k + (-0.022, -0.17, 0), r[1] * 0.86, r[1] * 0.72), 0.04)
    G.add(F, G.ell((-0.004, 0.935, 0), (0.108, 0.120, 0.152 if f else 0.155)), 0.05)
    sl, X, Y, Z = G.box((-0.2, 0, -0.25), (0.2, hem, 0.25), 0.02)
    F[sl] = np.maximum(F[sl], hem + 0.012 * np.clip(-X / 0.08, -1, 1) * -1 - Y)
    if amp:
        for s in (1, -1):
            h, k, a = J[7] * (1, 1, s), J[8] * (1, 1, s), J[9] * (1, 1, s)
            side = lambda P: step(-0.012, 0.012, P[:, 2] * s)
            G.disp(F, lambda P: side(P) * (creases(P, h, k, ((0.03, 0.05, 0.9), (0.40, 0.06, 0.8)), 0.0065 * amp, 0.050, 3 + s, (1, 0, 0.3 * s)) + creases(P, k, a, ((0.02, 0.05, 0.9), (0.33, 0.085, 1.35)), 0.0075 * amp, 0.043, 7 + s, (-0.4, 0, 0.2 * s))))
    return F


def shoes(G, J, kind):
    up, sole = dict(leather=('#17130f', '#0c0b0a'), sneaker=('#c9c7c0', '#d8d5cc'), flat=('#2a201b', '#15110f'), runner=('#3c4148', '#cfccc4'))[kind]
    F, S = G.part('shoe', flat(up, 0.03)), G.part('sole', flat(sole, 0.02))
    w = 0.038 if kind in ('leather', 'flat') else 0.043
    for s in (1, -1):
        x, z = J[9][0], J[9][2] * s
        G.add(F, G.cap((x - 0.020, 0.052, z), (x + 0.075, 0.036, z), w * 0.92, w * 0.86))
        G.add(F, G.ell((x + 0.115, 0.024, z + 0.003 * s), (0.060, 0.034 if w > 0.040 else 0.028, w * 0.98)), 0.030)
        G.add(F, G.cap((x - 0.012, 0.055, z), (x - 0.006, 0.120, z), 0.040, 0.037), 0.02)
        G.add(S, G.rbox((x + 0.047, 0.011, z), (0.124, 0.0125 if w < 0.040 else 0.015, w * 1.03), 0.011))
        sl, X, Y, Z = G.box((x + 0.09, 0, z - 0.06), (x + 0.20, 0.03, z + 0.06), 0.02)
        S[sl] = smax(S[sl], np.sqrt(((X - x - 0.085) / 0.103) ** 2 + ((Z - z) / (w * 1.05)) ** 2) * 0.045 - 0.045 - np.maximum(0, x + 0.085 - X) * 9, 0.004)
    for q in (F, S):
        q[...] = np.maximum(q, -(G.ax[1][None, :, None] - 0.0005))


def sleeves(G, F, J, wr, r, amp, seed, cuff=0.0):
    """腕を胴の服へなめらかにつなぐ。胴だけ・袖だけの場も残し、骨の割り振りに使う"""
    G.trunk = F.copy(); G.arm = np.full(G.n, 9.0, F32)
    for s in (1, -1):
        a, e, w = J[3] * (1, 1, s), J[4] * (1, 1, s), wr * (1, 1, s)
        G.add(F, G.cap((-0.014, 1.440, 0.045 * s), a + (0, -0.004, -0.014 * s), r[0] * 0.86, r[0] * 0.90), 0.05)
        G.add(F, G.cap(a + (0, 0.004, 0), e, r[0], r[1]), 0.045)
        G.add(F, G.cap(e, w + (0, 0.012, 0), r[1], r[2]), 0.02)
        G.add(G.arm, G.cap(a, e, r[0], r[1])); G.add(G.arm, G.cap(e, w, r[1], r[2]))
        if cuff: G.add(F, G.cap(w + (-0.002, 0.050, -0.004 * s), w + (0, 0.012, 0), r[2] + cuff, r[2] + cuff), 0.004)
        G.disp(F, lambda P: step(0.10, 0.15, P[:, 2] * s) * (creases(P, a, e, ((0.05, 0.05, 0.6), (0.26, 0.055, 1.2)), amp, 0.040, seed + s, (0.8, 0, -0.5 * s)) + creases(P, e, w, ((0.02, 0.06, 1.2), (0.20, 0.06, 0.9)), amp, 0.034, seed + 3 + s, (0.8, 0, -0.4 * s))))


def band(G, F, base, cond, th=0.007):
    """服の表面に沿う帯（ひも・ベルト・ポケットのふた）。cond は帯の内側で負になる式"""
    np.minimum(F, smax(np.abs(base) - th, cond.astype(F32), 0.003), out=F)


def body(sp):
    """服を着た体。返り値 (Grid, 関節, 手首)"""
    f, k = sp['f'], sp['kind']
    J, wr = dims(f)
    G = Grid((-0.335, -0.008, -0.49), (0.255, 1.565, 0.49), VX)
    X, Y, Z = G.ax[0][:, None, None], G.ax[1][None, :, None], G.ax[2][None, None, :]
    az = np.abs(Z)
    if k == 'A':       # ロングコート・ワイシャツ・ネクタイ
        legs(G, f, J, flat('#23252a', 0.10), (0.088, 0.066, 0.058))
        shoes(G, J, 'leather')
        sh = G.part('shirt', None)
        G.add(sh, G.col([(1.10, 0.0, 0.112, 0.150), (1.30, 0.002, 0.117, 0.155), (1.42, -0.004, 0.090, 0.110), (1.475, -0.010, 0.066, 0.066), (1.508, -0.014, 0.062, 0.062)]))
        tie, wht = c3('#4a1f2a'), c3('#c9ccd0')
        def shc(P):
            y, z = P[:, 1], np.abs(P[:, 2]); t = np.interp(y, (1.16, 1.24, 1.44, 1.462, 1.485), (0.030, 0.036, 0.016, 0.024, 0.020))
            m = step(0.0015, -0.0015, z - t) * (y < 1.488) * (P[:, 0] > 0)
            st = 0.75 + 0.35 * (np.sin((P[:, 1] + P[:, 2]) * 330) > 0.55)
            return wht[None] * (1 - m[:, None]) + (tie[None] * st[:, None]) * m[:, None], 0.0
        G.P[-1][2] = shc
        C = G.part('coat', None)
        G.add(C, G.col([(0.545, -0.004, 0.142, 0.196), (0.75, -0.002, 0.139, 0.190), (0.92, 0.0, 0.134, 0.186), (1.08, 0.0, 0.124, 0.170), (1.26, 0.002, 0.130, 0.178), (1.37, -0.002, 0.110, 0.150), (1.435, -0.010, 0.085, 0.105), (1.475, -0.014, 0.074, 0.076)], 2.35))
        sleeves(G, C, J, wr, (0.062, 0.053, 0.044), 0.0062, 11, 0.003)
        base = C.copy()
        vw = np.interp(G.ax[1], (1.165, 1.44, 1.50), (0.0, 0.060, 0.070)).astype(F32)[None, :, None]
        C[...] = smax(C, -np.maximum(np.maximum(az - vw, 1.165 - Y), 0.02 - X), 0.004)            # 胸元の開き
        lw = np.interp(G.ax[1], (1.165, 1.33, 1.345, 1.352, 1.44), (0.004, 0.066, 0.070, 0.040, 0.036)).astype(F32)[None, :, None]
        band(G, C, base - 0.004, np.maximum(np.maximum(np.maximum(vw - az + 0.001, az - vw - lw), np.maximum(1.17 - Y, Y - 1.47)), 0.0 - X), 0.0065)
        G.add(C, G.cap((-0.052, 1.462, 0.040), (-0.052, 1.462, -0.040), 0.030, sc=(1, 0.75, 1)), 0.020)
        for s in (1, -1): G.add(C, G.cap((-0.050, 1.462, 0.045 * s), (0.016, 1.448, 0.068 * s), 0.026, 0.017), 0.016)
        slit = np.maximum(np.abs(Z - 0.022 + 0.10 * np.minimum(0, Y - 0.80) * 0.25) - 0.0022, 0.03 - X)
        C[...] = smax(C, -np.maximum(np.maximum(slit, Y - 1.165), -(base + 0.007)), 0.003)
        for s in (1, -1): band(G, C, base - 0.002, np.maximum(np.maximum(np.abs(Y - 0.935 - 0.25 * (az - 0.13)) - 0.017, np.abs(Z - 0.128 * s) - 0.062), 0.02 - X), 0.006)
        for y in (1.135, 1.02, 0.905): G.add(C, G.ell((0.140 - 0.006 * (y < 1.1), y, -0.004), (0.006, 0.011, 0.011)), 0.001)
        def drape(P):
            a = np.arctan2(P[:, 2], P[:, 0]); lowr = step(1.02, 0.62, P[:, 1]) * (np.abs(P[:, 2]) < 0.215)
            g = np.sin(a * 6.5 + 2.8 * noise(P, (5, 2.2, 5), 9)) * 0.010 * lowr
            w = np.exp(-((P[:, 1] - 1.06) / 0.07) ** 2) * (np.abs(P[:, 2]) < 0.19)
            return g + (0.5 - np.abs(np.sin(P[:, 1] * 62 + 3 * noise(P, 11, 4) + a))) * 0.0055 * w
        G.disp(C, drape)
        cc = flat('#c4c4c4', 0.10, 1.0)
        def coatc(P):
            c, m = cc(P); b = sum(np.exp(-(((P[:, 1] - y) / 0.0095) ** 4 + ((P[:, 2] + 0.004) / 0.0095) ** 4)) for y in (1.135, 1.02, 0.905)) * (P[:, 0] > 0.1)
            return c * (1 - b[:, None] * 0.75), 1.0
        G.P[-1][2] = coatc
    elif k == 'B':     # パーカー・ジャケット・ジーンズ・リュック
        jd = c3('#232c3d')
        def jean(P):
            z, y = np.abs(P[:, 2]), P[:, 1]; w = np.exp(-(((y - 0.70) / 0.16) ** 2)) * step(0.02, 0.09, P[:, 0]) * 0.55 + np.exp(-(((y - 0.47) / 0.05) ** 2)) * step(0.02, 0.07, P[:, 0]) * 0.45
            c = jd[None] * (0.9 + 0.35 * noise(P, 700, 3)[:, None]) * (1 + w[:, None] * np.array([1.3, 1.2, 0.9], F32))
            return c, 0.0
        legs(G, f, J, jean, (0.090, 0.068, 0.061), 0.085, 1.25)
        shoes(G, J, 'sneaker')
        T = G.part('tee', flat('#b9b7b0', 0.05))
        G.add(T, G.col([(1.20, 0.0, 0.112, 0.150), (1.42, -0.004, 0.088, 0.108), (1.470, -0.010, 0.067, 0.067)]))
        C = G.part('jacket', None)
        G.add(C, G.col([(0.862, 0.002, 0.126, 0.176), (0.90, 0.002, 0.134, 0.186), (1.02, 0.004, 0.137, 0.186), (1.25, 0.004, 0.138, 0.186), (1.37, -0.002, 0.114, 0.155), (1.435, -0.010, 0.088, 0.108), (1.480, -0.014, 0.076, 0.080)], 2.3))
        sleeves(G, C, J, wr, (0.067, 0.060, 0.048), 0.0085, 21, 0.0)
        base = C.copy()
        vw = np.interp(G.ax[1], (1.335, 1.45, 1.50), (0.0, 0.042, 0.050)).astype(F32)[None, :, None]
        C[...] = smax(C, -np.maximum(np.maximum(az - vw, 1.335 - Y), 0.0 - X), 0.006)
        rib = np.maximum(Y - 0.905, 0.0)
        C[...] += (0.007 * step(0.912, 0.900, Y)).astype(F32)
        G.add(C, G.ell((-0.092, 1.440, 0), (0.062, 0.055, 0.098)), 0.024)                         # 背中に落ちるフード
        for s in (1, -1): G.add(C, G.cap((-0.085, 1.470, 0.066 * s), (0.044, 1.424, 0.064 * s), 0.031, 0.020), 0.018)
        G.cut(C, G.ell((-0.060, 1.500, 0), (0.060, 0.040, 0.062)), 0.012)
        C[...] = smax(C, -np.maximum(np.maximum(np.maximum(az - 0.0035, 0.03 - X), Y - 1.335), -(base + 0.005)), 0.003)
        for s in (1, -1): C[...] = smax(C, -np.maximum(np.maximum(np.abs(np.abs(Z) - 0.118 + (Y - 1.0) * 0.28) - 0.0022, np.abs(Y - 1.0) - 0.075), np.maximum(0.02 - X, -(base + 0.005))), 0.003)
        def pf(P):
            a = np.arctan2(P[:, 2], P[:, 0]); w = np.exp(-((P[:, 1] - 0.955) / 0.050) ** 2) * (np.abs(P[:, 2]) < 0.20)
            return (0.55 - np.abs(np.sin(P[:, 1] * 74 + 3.5 * noise(P, 9, 4) + 1.4 * np.cos(a * 2)))) * 0.0095 * w + (noise(P, 13, 8) - 0.5) * 0.010 * (np.abs(P[:, 2]) < 0.2)
        G.disp(C, pf)
        G.P[-1][2] = flat('#c2c2c2', 0.07, 1.0)
        zp = G.part('zip', flat('#77797c', 0.0))
        band(G, zp, base + 0.0035, np.maximum(np.maximum(az - 0.0030, 0.03 - X), np.abs(Y - 1.115) - 0.215), 0.0022)
        B = G.part('pack', None)                                                                  # リュック
        G.add(B, G.rbox((-0.198, 1.175, 0), (0.078, 0.225, 0.142), 0.050))
        G.add(B, G.rbox((-0.272, 1.085, 0), (0.028, 0.105, 0.112), 0.024), 0.008)
        G.disp(B, lambda P: (noise(P, 11, 5) - 0.5) * 0.016)
        B[...] = smax(B, -np.maximum(np.abs(Y - 1.268 + 0.35 * np.maximum(0, az - 0.09)) - 0.0022, X + 0.225), 0.003)
        B[...] = smax(B, -np.maximum(np.maximum(np.abs(Y - 1.155) - 0.0022, X + 0.285), az - 0.095), 0.003)
        lc = 0.098 + 0.030 * step(1.30, 1.05, Y)
        band(G, B, base - 0.006, np.maximum(np.maximum(np.abs(az - lc) - 0.021, 1.03 - Y), np.where(X > -0.03, -1.0, 1.36 - Y)), 0.0075)
        pk = c3('#1c1e22')
        def pkc(P):
            g = 0.85 + 0.3 * noise(P, (600, 600, 600), 4); m = (np.abs(P[:, 1] - 1.12) < 0.012) & (np.abs(P[:, 2]) < 0.030) & (P[:, 0] < -0.28)
            return pk[None] * g[:, None] * (1 + 4 * m[:, None]), 0.0
        G.P[-1][2] = pkc
    elif k == 'C':     # トレンチコート・細身のパンツ
        legs(G, f, J, flat('#1d1e23', 0.08), (0.082, 0.054, 0.043), 0.105, 0.8)
        shoes(G, J, 'flat')
        sk = G.part('neck', flat('#d8d4cb', 0.06))                                                # ニットのえり
        G.add(sk, G.col([(1.16, 0.004, 0.100, 0.130), (1.32, 0.002, 0.103, 0.130), (1.43, -0.006, 0.075, 0.090), (1.485, -0.012, 0.061, 0.061), (1.505, -0.014, 0.060, 0.060)]))
        C = G.part('coat', None)
        G.add(C, G.col([(0.520, -0.004, 0.182, 0.232), (0.72, -0.002, 0.158, 0.205), (0.92, 0.0, 0.132, 0.180), (1.045, 0.002, 0.108, 0.146), (1.10, 0.004, 0.107, 0.146), (1.25, 0.010, 0.128, 0.164), (1.36, 0.0, 0.106, 0.146), (1.43, -0.010, 0.078, 0.092), (1.470, -0.014, 0.068, 0.070)], 2.2))
        sleeves(G, C, J, wr, (0.056, 0.048, 0.040), 0.0060, 31, 0.004)
        base = C.copy()
        vw = np.interp(G.ax[1], (1.25, 1.43, 1.50), (0.0, 0.050, 0.060)).astype(F32)[None, :, None]
        C[...] = smax(C, -np.maximum(np.maximum(az - vw, 1.25 - Y), 0.0 - X), 0.005)
        lw = np.interp(G.ax[1], (1.25, 1.345, 1.355, 1.362, 1.44), (0.010, 0.074, 0.078, 0.042, 0.036)).astype(F32)[None, :, None]
        band(G, C, base - 0.004, np.maximum(np.maximum(np.maximum(vw - az, az - vw - lw), np.maximum(1.25 - Y, Y - 1.46)), 0.0 - X), 0.0065)
        G.add(C, G.cap((-0.050, 1.450, 0.036), (-0.050, 1.450, -0.036), 0.030, sc=(1, 0.72, 1)), 0.020)
        for s in (1, -1): G.add(C, G.cap((-0.048, 1.452, 0.040 * s), (0.022, 1.432, 0.064 * s), 0.025, 0.016), 0.015)
        C[...] = smax(C, -np.maximum(np.maximum(np.maximum(np.abs(Z - 0.050 - 0.02 * (1.0 - Y)) - 0.0022, 0.02 - X), Y - 1.27), -(base + 0.007)), 0.003)
        def drape(P):
            a = np.arctan2(P[:, 2], P[:, 0]); lowr = step(1.03, 0.60, P[:, 1]) * (P[:, 1] < 1.04)
            g = np.sin(a * 8.0 + 2.6 * noise(P, (5, 2.0, 5), 19)) * 0.016 * lowr * (np.abs(P[:, 2]) < 0.26)
            w = (np.exp(-((P[:, 1] - 1.125) / 0.040) ** 2) + np.exp(-((P[:, 1] - 1.00) / 0.045) ** 2)) * (np.abs(P[:, 2]) < 0.165)
            return g + (0.5 - np.abs(np.sin(a * 11 + 3 * noise(P, 9, 4)))) * 0.0070 * w
        G.disp(C, drape)
        band(G, C, base - 0.006, np.abs(Y - 1.066 - 0.012 * np.sin(Z * 9)) - 0.021 + 0.05 * step(0.150, 0.170, az), 0.0085)   # ベルト
        G.add(C, G.cap((0.118, 1.060, -0.020), (0.128, 0.900, -0.050), 0.016, 0.015, (1.6, 1, 1)), 0.004)
        G.add(C, G.ell((0.122, 1.066, -0.018), (0.014, 0.022, 0.024)), 0.004)
        cc = flat('#c8c8c8', 0.05, 1.0)
        def trench(P):
            c, m = cc(P); b = 0
            for y in (1.20, 1.135, 0.985, 0.905):
                for z in (0.030, -0.052): b = b + np.exp(-(((P[:, 1] - y) / 0.0092) ** 4 + ((P[:, 2] - z) / 0.0092) ** 4))
            return c * (1 - np.clip(b * (P[:, 0] > 0.07), 0, 1)[:, None] * 0.72), 1.0
        G.P[-1][2] = trench
    else:              # 厚手のカーディガン・ひだのあるロングスカート・肩かけ
        legs(G, f, J, flat('#1b1c20', 0.05), (0.070, 0.048, 0.036), 0.090, 0)
        shoes(G, J, 'runner')
        S = G.part('skirt', None)
        G.add(S, G.col([(0.300, 0.0, 0.215, 0.250), (0.55, 0.0, 0.175, 0.212), (0.80, 0.0, 0.138, 0.178), (0.95, 0.0, 0.118, 0.158), (1.06, 0.0, 0.102, 0.136)], 2.15))
        def pleat(P):
            a = np.arctan2(P[:, 2], P[:, 0]); u = a * 5.4 + 1.3 * noise(P, (3.5, 1.4, 3.5), 12)
            return (np.abs(np.sin(u)) ** 0.7 - 0.55) * 0.030 * step(0.98, 0.42, P[:, 1])
        G.disp(S, pleat, 0.045)
        sl, xx, yy, zz = G.box((-0.12, 0.28, -0.14), (0.12, 0.30, 0.14), 0.0)
        G.P[-1][2] = flat('#2b3348', 0.09)
        T = G.part('tee', flat('#cfcabf', 0.05))
        G.add(T, G.col([(1.02, 0.002, 0.108, 0.142), (1.25, 0.010, 0.124, 0.150), (1.41, -0.004, 0.082, 0.100), (1.462, -0.010, 0.060, 0.062)]))
        C = G.part('knit', None)
        G.add(C, G.col([(0.835, -0.004, 0.140, 0.188), (0.93, -0.002, 0.140, 0.186), (1.08, 0.0, 0.124, 0.165), (1.25, 0.008, 0.136, 0.174), (1.36, 0.0, 0.112, 0.154), (1.430, -0.010, 0.082, 0.098), (1.462, -0.014, 0.070, 0.074)], 2.25))
        sleeves(G, C, J, wr, (0.059, 0.055, 0.045), 0.0085, 41, 0.004)
        base = C.copy()
        vw = np.interp(G.ax[1], (0.82, 1.10, 1.40, 1.50), (0.052, 0.034, 0.046, 0.056)).astype(F32)[None, :, None]
        C[...] = smax(C, -np.maximum(az - vw, 0.0 - X), 0.006)                                    # 前は開けて着る
        band(G, C, base - 0.003, np.maximum(np.maximum(vw - az, az - vw - 0.028), np.maximum(0.0 - X, Y - 1.46)), 0.0070)
        G.add(C, G.cap((-0.054, 1.452, 0.036), (-0.054, 1.452, -0.036), 0.027, sc=(1, 0.8, 1)), 0.018)
        for s in (1, -1): G.add(C, G.cap((-0.050, 1.452, 0.040 * s), (0.026, 1.428, 0.060 * s), 0.022, 0.015), 0.014)
        def kn(P):
            a = np.arctan2(P[:, 2], P[:, 0]); lowr = step(1.05, 0.84, P[:, 1]) * (np.abs(P[:, 2]) < 0.21)
            return np.sin(a * 7 + 2.5 * noise(P, 5, 3)) * 0.007 * lowr + (noise(P, 12, 8) - 0.5) * 0.009
        G.disp(C, kn)
        ck = c3('#c6c6c6')
        def knit(P):
            a = np.arctan2(P[:, 2], P[:, 0]); g = 0.90 + 0.12 * np.sin(np.where(np.abs(P[:, 2]) > 0.18, P[:, 0] * 500, a * 75)) + 0.10 * (noise(P, 420, 5) - 0.5)
            return ck[None] * g[:, None], 1.0
        G.P[-1][2] = knit
        B = G.part('bag', flat('#4a2f22', 0.04, 0, 0.12))                                         # 肩かけかばん
        G.add(B, G.rbox((-0.105, 0.915, -0.206), (0.104, 0.078, 0.034), 0.026))
        G.add(B, G.rbox((-0.105, 0.940, -0.234), (0.105, 0.050, 0.010), 0.008), 0.003)
        w = np.abs(0.807 * Z - 0.590 * (Y - 1.445) - 0.100)                                       # 右肩から左の腰へ
        band(G, B, base - 0.005, np.maximum(np.maximum(w - 0.011, 0.95 - Y), az - 0.20), 0.0065)
    return G, J, wr


# --- 持ち物。手首を原点にした座標で作り、前腕の骨に付ける ----------------------------------
def prop(kind):
    if kind == 'case':
        G = Grid((-0.24, -0.50, -0.09), (0.25, -0.06, 0.06), 0.004)
        F = G.part('case', flat('#2a1b13', 0.05, 0, 0.16))
        G.add(F, G.rbox((0.005, -0.335, -0.015), (0.205, 0.138, 0.044), 0.024))
        G.add(F, G.rbox((0.005, -0.290, -0.055), (0.206, 0.092, 0.010), 0.008), 0.004)
        for a, b in (((-0.075, -0.205, -0.015), (-0.060, -0.118, -0.018)), ((-0.060, -0.118, -0.018), (0.070, -0.118, -0.018)), ((0.070, -0.118, -0.018), (0.085, -0.205, -0.015))): G.add(F, G.cap(a, b, 0.0085), 0.004)
        G.disp(F, lambda P: (noise(P, 14, 2) - 0.5) * 0.007)
        m = G.part('metal', flat('#8f8672', 0)); G.add(m, G.rbox((0.005, -0.375, -0.066), (0.016, 0.010, 0.004), 0.003))
        return G, 88
    if kind == 'tote':
        G = Grid((-0.22, -0.56, -0.10), (0.23, -0.06, 0.07), 0.004)
        F = G.part('tote', None)
        G.add(F, G.rbox((0.005, -0.385, -0.018), (0.165, 0.150, 0.046), 0.034))
        for z in (-0.045, 0.010):
            for a, b in (((-0.075, -0.24, z), (-0.045, -0.120, -0.014)), ((-0.045, -0.120, -0.014), (0.055, -0.120, -0.014)), ((0.055, -0.120, -0.014), (0.085, -0.24, z))): G.add(F, G.cap(a, b, 0.0072), 0.004)
        G.disp(F, lambda P: ((noise(P, 11, 2) - 0.5) * 0.020 + (0.5 - np.abs(np.sin(P[:, 0] * 45 + 4 * noise(P, 8, 3)))) * 0.006) * step(-0.22, -0.27, P[:, 1]))
        c, d = c3('#b8ad98'), c3('#5a4636')
        def tc(P):
            m = (P[:, 1] > -0.235).astype(F32)[:, None]; g = 0.92 + 0.16 * noise(P, 500, 4)[:, None]
            return (c * (1 - m) + d * m) * g, 0.0
        G.P[-1][2] = tc
        return G, 90
    if kind == 'umbrella':
        G = Grid((-0.075, -0.80, -0.055), (0.075, 0.075, 0.055), 0.0034)
        F = G.part('cloth', None)
        G.add(F, G.cap((0.004, -0.225, -0.018), (0.004, -0.655, -0.018), 0.031, 0.014))
        def tw(P):
            a = np.arctan2(P[:, 2] + 0.018, P[:, 0] - 0.004); return (np.abs(np.sin(a * 4 + P[:, 1] * 9)) - 0.5) * 0.009
        G.disp(F, tw, 0.02)
        F2 = c3('#25324a'); G.P[-1][2] = lambda P: (F2[None] * (0.85 + 0.3 * np.abs(np.sin((np.arctan2(P[:, 2] + 0.018, P[:, 0] - 0.004)) * 4 + P[:, 1] * 9)))[:, None], 0.0)
        H = G.part('stick', flat('#5f452c', 0.06, 0, 0.12))
        G.add(H, G.cap((0.004, -0.010, -0.018), (0.004, -0.240, -0.018), 0.0098))
        for i in range(5):
            a, b = math.pi * i / 5, math.pi * (i + 1) / 5
            G.add(H, G.cap((0.004 - 0.028 + 0.028 * math.cos(a), -0.010 + 0.030 * math.sin(a), -0.018), (0.004 - 0.028 + 0.028 * math.cos(b), -0.010 + 0.030 * math.sin(b), -0.018), 0.0098), 0.002)
        T = G.part('tip', flat('#9a9da0', 0)); G.add(T, G.cap((0.004, -0.650, -0.018), (0.004, -0.725, -0.018), 0.0055, 0.0042))
        return G, 100
    G = Grid((-0.06, -0.21, -0.075), (0.075, 0.0, 0.03), 0.0022)
    F = G.part('phone', None); G.add(F, G.rbox((0.012, -0.105, -0.034), (0.0355, 0.074, 0.0050), 0.0045))
    a, b = c3('#101114'), c3('#b7cbe0')
    def pc(P):
        m = ((P[:, 2] < -0.0365) & (np.abs(P[:, 0] - 0.012) < 0.0325) & (np.abs(P[:, 1] + 0.105) < 0.070)).astype(F32)[:, None]
        r = 0.55 + 0.45 * (np.sin(P[:, 1] * 330) > -0.2)[:, None]
        return a * (1 - m) + b * r * m, 0.0
    G.P[-1][2] = pc
    return G, 28


SPEC = {
    'A': dict(kind='A', f=False, hs=1.000, hair='short', hairc='#17120e', skin='#e2ba9b', seed=2, props=[('case', 'R'), ('phone', 'R')], curl=(1.05, 0.45)),
    'B': dict(kind='B', f=False, hs=1.005, hair='mess', hairc='#241812', skin='#e4bd9f', seed=5, props=[('phone', 'R')], curl=(0.62, 0.45)),
    'C': dict(kind='C', f=True, hs=0.945, hair='bob', hairc='#1b1310', skin='#ebc8ae', seed=8, props=[('tote', 'R'), ('umbrella', 'L'), ('phone', 'L')], curl=(1.05, 1.05)),
    'D': dict(kind='D', f=True, hs=0.930, hair='long', hairc='#2f1f17', skin='#ecc9b0', seed=3, props=[('phone', 'R')], curl=(0.55, 0.42)),
}
TRI = dict(A=(800, 420, 68), B=(860, 430, 68), C=(760, 400, 60), D=(840, 440, 68))


def weights(G, J, wr, P, f):
    """服の頂点を骨に割り振る"""
    W = np.zeros((len(P), 13), F32)
    y, z = P[:, 1], P[:, 2]
    names = [p[0] for p in G.P]; L = G.label(P); lab = np.array(names)[L]
    ch = step(1.00, 1.19, y)
    W[:, 0], W[:, 1] = 1 - ch, ch
    da = G.sample(G.trunk, P) - G.sample(G.arm, P)
    for s, u in ((1, 3), (-1, 5)):
        a, e, w = J[3] * (1, 1, s), J[4] * (1, 1, s), wr * (1, 1, s)
        q1, _, L1 = seg(P, a, e)
        arm = step(-0.070, 0.055, q1) * step(-0.022, 0.018, da) * (z * s > 0.08) * np.isin(lab, ('coat', 'jacket', 'knit'))
        fo = step(-0.045, 0.045, q1 - L1)
        W *= (1 - arm)[:, None]; W[:, u] += arm * (1 - fo); W[:, u + 1] += arm * fo
    legl = np.isin(lab, ('legs', 'shoe', 'sole'))
    sideR = step(-0.030, 0.030, z)
    th = step(0.985, 0.80, y) * legl
    if 'skirt' in names: th = np.where(lab == 'skirt', step(0.96, 0.62, y) * 0.80, th)
    th = np.where(np.isin(lab, ('coat',)) & (W[:, 3:7].sum(1) < 0.5), step(0.95, 0.62, y) * 0.72, th)
    th = np.where(lab == 'knit', np.where(W[:, 3:7].sum(1) < 0.5, step(0.93, 0.80, y) * 0.30, 0), th)
    sR = np.where(legl, sideR, step(-0.13, 0.13, z))
    kn = np.where(legl, step(0.555, 0.425, y), np.where(lab == 'skirt', step(0.55, 0.32, y) * 0.55, 0))
    ft = np.where(np.isin(lab, ('shoe', 'sole')), step(0.125, 0.075, y), 0)
    W *= (1 - th)[:, None]
    for s, i in ((sR, 7), (1 - sR, 10)):
        W[:, i] += th * s * (1 - kn); W[:, i + 1] += th * s * kn * (1 - ft); W[:, i + 2] += th * s * kn * ft
    return W / W.sum(1, keepdims=True)


# --- 焼き付け -------------------------------------------------------------------------
def bake(low, his, G_of, size):
    """高精細な形から、位置・法線・陰影を焼き、位置から色を計算する。返り値 (色(線形), 法線xy, マスク)"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; use_gpu(sc)
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = 0.22
    m = bpy.data.materials.new('bake'); m.use_nodes = True; nt = m.node_tree
    low.data.materials.clear(); low.data.materials.append(m)
    tx = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = tx
    bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = 0.020; bk.max_ray_distance = 0.050; bk.margin = 5; bk.margin_type = 'EXTEND'
    bpy.ops.object.select_all(action='DESELECT')
    for o in his: o.select_set(True)
    low.select_set(True); bpy.context.view_layer.objects.active = low
    out = {}
    for t, spp, sz in (('POSITION', 1, size * 2), ('NORMAL', 4 if QUICK else 12, size), ('AO', 24 if QUICK else 96, size)):
        im = bpy.data.images.new(t, sz, sz, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
        im.generated_color = (0, 0, 0, 0)
        tx.image = im; sc.cycles.samples = spp; sc.cycles.use_denoising = False
        bpy.ops.object.bake(type=t)
        a = np.empty(sz * sz * 4, F32); im.pixels.foreach_get(a); out[t] = a.reshape(-1, 4); bpy.data.images.remove(im)
    p = out['POSITION'][:, :3]; hit = np.abs(p).sum(1) > 1e-5
    P = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)[hit]
    best, C, M = np.full(len(P), 9.0, F32), np.zeros((len(P), 3), F32), np.zeros(len(P), F32)
    for G, inv in G_of:                                              # 一番近い部品の色を使う
        Q = inv(P); lo, hi = G.lo + G.vx * 2, G.lo + (np.array(G.n) - 3) * G.vx
        ok = ((Q > lo) & (Q < hi)).all(1); d = np.full(len(P), 9.0, F32)
        d[ok] = np.abs(G.sample(G.U, Q[ok])); q = d < best - 1e-4
        if q.any(): c, mk = G.paint(Q[q]); C[q] = c; M[q] = mk; best[q] = d[q]
    S2 = size * 2
    f = np.zeros((S2 * S2, 5), F32); f[hit, :3] = C; f[hit, 3] = M; f[hit, 4] = 1
    f = f.reshape(S2, S2, 5); four = [f[a::2, b::2] for a in (0, 1) for b in (0, 1)]
    q = sum(four); col = q[..., :3] / np.maximum(q[..., 4:], 1)
    mask = np.maximum.reduce([x[..., 3] for x in four])
    m = mask.copy()                                                  # 境目が白く抜けないよう上着の範囲を1画素広げる
    for ax in (0, 1):
        for k in (1, -1): m = np.maximum(m, np.roll(mask, k, ax))
    ok = q[..., 4] > 0
    ao = np.where(ok, out['AO'][:, 0].reshape(size, size), 1)
    for _ in range(6):                                               # 光線が外れて抜けた画素を隣の色で埋める
        n = np.zeros_like(col); w = np.zeros(ok.shape, F32)
        for ax in (0, 1):
            for k in (1, -1): r = np.roll(ok, k, ax); n += np.roll(col, k, ax) * r[..., None]; w += r
        g = ~ok & (w > 0); col[g] = n[g] / w[g][:, None]; ok = ok | g
    ao = np.where(q[..., 4] > 0, ao, 0.8)
    col = col * (0.36 + 0.64 * np.clip(ao * 1.12, 0, 1) ** 1.1)[..., None]
    nrm = out['NORMAL'][:, :3].reshape(size, size, 3); nrm[q[..., 4] == 0] = (0.5, 0.5, 1)
    return col, nrm[..., :2], m, float(ok.mean())


def make(key):
    sp = SPEC[key]; f = sp['f']; print('@@ sculpt', key, flush=True)
    G, J, wr = body(sp)
    hi, lo, W, inv, tag = [], [], [], [], []
    def add(G, tris, fwd, back, wt, name, smooth=0):
        h = G.mesh('hi_' + name); l = lowpoly(h, 'lo_' + name, tris, smooth)
        w = wt(coords(l))
        for o in (h, l): set_coords(o, fwd(coords(o)))
        if name.startswith('handL') or name.endswith('_L'):
            for o in (h, l): o.data.flip_normals()
        hi.append(h); lo.append(l); W.append(w); inv.append((G, back)); tag.append(name)
    one = lambda b: (lambda P: np.eye(13, dtype=F32)[[BONES.index(b)] * len(P)])
    tb, th, tn = TRI[key]
    add(G, tb, lambda P: P, lambda P: P, lambda P: weights(G, J, wr, P, f), 'body', 2)
    O = np.array((0.004, 1.512, 0), F32)
    Gh = head(sp)
    wh = lambda P: (lambda t: np.eye(13, dtype=F32)[[2] * len(P)] * t[:, None] + np.eye(13, dtype=F32)[[1] * len(P)] * (1 - t)[:, None])(step(-0.20, -0.02, P[:, 1]) if sp['hair'] == 'long' else step(-0.05, 0.0, P[:, 1]))
    add(Gh, th, lambda P: P + O, lambda P: P - O, wh, 'head', 2)
    tilt = {}
    for s, n, cu in ((1, 'R', sp['curl'][0]), (-1, 'L', sp['curl'][1])):
        Hg = hand(sp, cu); R = align((0, -1, 0), (wr - J[4]) * (1, 1, 1)); S = np.array((1, 1, s), F32)
        fw = lambda P, R=R, S=S: (P @ R.T + wr) * S
        bw = lambda P, R=R, S=S: (P * S - wr) @ R
        add(Hg, tn, fw, bw, one('FArm' + n), 'hand' + n)
        for kd, sd in sp['props']:
            if sd == n:
                gp, tp = prop(kd); add(gp, tp, fw, bw, one('FArm' + n), kd + '_' + n)
    # 1つにまとめて展開
    nv = [len(o.data.vertices) for o in lo]
    for i, o in enumerate(lo):
        at = o.data.attributes.new('part', 'INT', 'FACE'); at.data.foreach_set('value', [i] * len(o.data.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    for o in lo: o.select_set(True)
    bpy.context.view_layer.objects.active = lo[0]; bpy.ops.object.join(); L = lo[0]; L.name = 'low_' + key
    W = np.concatenate(W); P0 = coords(L)
    me = L.data; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    only(L); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002, area_weight=0.6, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    part = np.empty(len(me.polygons), np.int32); me.attributes['part'].data.foreach_get('value', part)
    uv = np.empty(len(me.loops) * 2, F32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    ls = np.array([part[p.index] for p in me.polygons for _ in p.loop_indices])
    k = np.array([dict(head=2.5, hand=1.35, phone=1.0).get(t.rstrip('RL_'), 1.0 if t == 'body' else 0.8) for t in tag])[ls]
    cen = np.array([me.vertices[l.vertex_index].co for l in me.loops]); fr = (np.array(tag)[ls] == 'head') & (cen[:, 0] < 0.02)
    uv *= k[:, None]
    me.uv_layers.active.data.foreach_set('uv', uv.ravel().astype(F32))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=0.0035, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    size = 512 if QUICK else 1024
    C, N, M, cov = bake(L, hi, inv, size)
    print('@@', key, 'tris', len(me.polygons), {t: int((part == i).sum()) for i, t in enumerate(tag)}, 'uv %.2f' % cov, flush=True)
    for o in hi: bpy.data.objects.remove(o)
    F = np.array([list(p.vertices) for p in me.polygons], np.int32)
    uv = np.empty(len(me.loops) * 2, F32); me.uv_layers.active.data.foreach_get('uv', uv)
    bpy.data.objects.remove(L)
    return dict(F=F, uv=uv, W=W, P=P0, J=J, part=part, tag=np.array(tag), C=C, N=N, M=M)


def cook(key):
    """作った1人分を一時フォルダに置き、作り方が変わらない限り使い回す（who=A cook で1人だけ先に作れる）"""
    src = open(os.path.abspath(__file__), encoding='utf-8').read().split('# --- ' + '立ち姿')[0].split('VX' + ' = ')[1] + open(os.path.join(HERE, 'sculpt.py'), encoding='utf-8').read()
    d = os.path.join(tempfile.gettempdir(), 'lrt_people'); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, f'{key}_{"q" if QUICK else "f"}_{hashlib.md5(src.encode()).hexdigest()[:10]}.npz')
    if not os.path.exists(f):
        t = time.time(); np.savez(f, **make(key)); print('@@ cooked', key, '%.0fs' % (time.time() - t), flush=True)
    z = np.load(f); D = {k: z[k] for k in z.files}; D['tag'] = [str(s) for s in D['tag']]; D['sp'] = SPEC[key]
    L = D['L'] = obj_from('low_' + key, D['P'], D['F'], False)
    L.data.uv_layers.new(name='UVMap').data.foreach_set('uv', D['uv'])
    L.data.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', D['part'])
    return D


# --- 立ち姿 -------------------------------------------------------------------------
def stand(D, Q):
    """Q: shift=腰のずれ(x,z), feet=[(x,z,向き°)右,左], hips/chest/head=(x,y,z回転°), armR/armL=(前へ,外へ,ひねり,ひじ,前腕ひねり)"""
    J = D['J']; dx, dz = Q.get('shift', (0, 0))
    E = lambda v: R3('Y', v[1]) @ R3('X', v[0]) @ R3('Z', v[2])
    hp = E(Q.get('hips', (0, 0, 0)))
    rot = {'Hips': hp, 'Chest': E(Q.get('chest', (0, 0, 0))), 'Head': E(Q.get('head', (0, 0, 0)))}
    for n, s in (('R', 1), ('L', -1)):
        a = Q.get('arm' + n, (2, -9, 0, 14, 0))
        rot['UArm' + n] = R3('Z', a[0]) @ R3('X', (9 - a[1]) * s) @ R3('Y', a[2] * s)
        rot['FArm' + n] = R3('Y', -Q.get('in' + n, 0) * s) @ R3('Z', a[3]) @ R3('X', -4 * s) @ R3('Y', a[4] * s)
    dy = 0.0
    l1, l2 = np.linalg.norm(J[8] - J[7]), np.linalg.norm(J[9] - J[8])
    def solve(dy):
        ok = True
        for n, i, s, (fx, fz, yw) in (('R', 7, 1, Q['feet'][0]), ('L', 10, -1, Q['feet'][1])):
            h = hp @ (J[i] - J[0]) + J[0] + (dx, dy, dz); an = np.array((fx + J[i + 2][0], J[i + 2][1], fz * s), F32); yaw = math.radians(-yw * s)
            if np.linalg.norm(an - h) > (l1 + l2) * 0.999: ok = False
            u, v = leg_ik(h, an, l1, l2, yaw); Y = R3('Y', math.degrees(yaw))
            T = align(Y @ (J[i + 1] - J[i]), u) @ Y; S = align(Y @ (J[i + 2] - J[i + 1]), v) @ Y
            rot['Thigh' + n] = hp.T @ T; rot['Shin' + n] = T.T @ S; rot['Foot' + n] = S.T @ Y
        return ok
    if 'dy' in Q: dy = Q['dy']; solve(dy)                              # 座り姿は座面の高さで決まる
    else:
        while not solve(dy) and dy > -0.12: dy -= 0.002               # 届く高さまで腰を落とす
    return lbs(D['P'], D['W'], pose_mats(J, rot, (dx, dy, dz)))


POSES = [
    ('A', ('case_R',), dict(shift=(0.0, 0.034), hips=(-4.0, -6, 0), chest=(5.5, 10, 1), head=(-2, 26, -4), feet=[(-0.01, 0.092, 9), (0.050, 0.112, 14)], armR=(1, -7, 0, 5, 0), armL=(-4, -8, 0, 20, 10))),
    ('A', ('phone_R',), dict(shift=(0.0, -0.030), hips=(3.6, 5, 0), chest=(-4.5, -4, -3), head=(2, -8, -22), feet=[(0.045, 0.110, 13), (-0.01, 0.088, 10)], armR=(24, -12, 14, 96, -66), inR=-24, armL=(-6, -8, 0, 24, 8))),
    ('B', ('phone_R',), dict(shift=(0.0, 0.028), hips=(-3.6, 4, 0), chest=(4.5, -2, -5), head=(2, 2, -27), feet=[(0.0, 0.094, 10), (0.055, 0.120, 16)], armR=(20, -11, 12, 100, -66), inR=-26, armL=(16, -9, 10, 84, -40), inL=-34)),
    ('B', (), dict(shift=(0.0, -0.034), hips=(4.2, 8, 0), chest=(-5.0, -10, 0), head=(1, -30, 3), feet=[(0.065, 0.128, 18), (-0.01, 0.092, 8)], armR=(-3, -7, 0, 18, 10), armL=(3, -8, 0, 12, 10))),
    ('C', ('tote_R', 'umbrella_L'), dict(shift=(0.0, 0.026), hips=(-3.8, -5, 0), chest=(4.8, 8, 0), head=(-3, 20, -3), feet=[(0.0, 0.078, 8), (0.050, 0.096, 18)], armR=(3, -9, 0, 5, 0), armL=(4, -7, 0, 8, 0))),
    ('C', ('tote_R', 'phone_L'), dict(shift=(0.0, -0.026), hips=(3.6, 4, 0), chest=(-4.5, 0, -4), head=(0, -4, -25), feet=[(0.045, 0.094, 16), (0.0, 0.078, 8)], armR=(4, -8, 0, 5, 0), armL=(18, -10, 8, 96, -60), inL=-26)),
    ('D', (), dict(shift=(0.0, -0.028), hips=(4.0, 6, 0), chest=(-5.0, -8, 0), head=(3, -24, -2), feet=[(0.055, 0.100, 18), (0.0, 0.080, 8)], armR=(12, -10, 10, 52, -20), inR=-46, armL=(12, -10, 10, 56, -20), inL=-46)),
    ('D', ('phone_R',), dict(shift=(0.0, 0.026), hips=(-3.8, -4, 0), chest=(4.4, 2, -4), head=(-1, 4, -26), feet=[(0.0, 0.080, 8), (0.050, 0.098, 16)], armR=(20, -10, 12, 100, -66), inR=-24, armL=(2, -8, 0, 16, 10))),
]


_sit = dict(dy=-0.300, shift=(-0.10, 0.0), hips=(0, 0, 6), chest=(0, 0, -3), feet=[(0.27, 0.095, 6), (0.24, 0.090, 5)])
_lap = dict(armR=(20, -6, 8, 62, -20), inR=-30, armL=(20, -6, 8, 62, -20), inL=-30)
_look = dict(armR=(22, -6, 10, 96, -66), inR=-26, armL=(20, -6, 8, 62, -20), inL=-30)
# 車内：座席に座る4人とつり革を持つ2人（足もとが床）
RIDE = [
    ('Sit_0', 'A', (), dict(_sit, **_lap, head=(0, 10, -8))),
    ('Sit_1', 'C', (), dict(_sit, **_lap, head=(-2, -22, -3))),
    ('Sit_2', 'D', ('phone_R',), dict(_sit, **_look, head=(0, 2, -26))),
    ('Sit_3', 'A', ('phone_R',), dict(_sit, **_look, head=(0, 0, -24))),
    ('Strap_0', 'A', ('case_R',), dict(shift=(0.0, 0.026), hips=(-3.4, 0, 0), chest=(4.0, 6, 0), head=(0, 12, -10), feet=[(-0.01, 0.110, 10), (0.035, 0.120, 14)], armR=(1, -7, 0, 6, 0), armL=(142, -4, 0, 26, 0))),
    ('Strap_1', 'C', ('tote_R',), dict(shift=(0.0, -0.022), hips=(3.0, 0, 0), chest=(-3.6, -8, 0), head=(2, -18, -6), feet=[(0.03, 0.095, 12), (-0.01, 0.090, 8)], armR=(2, -8, 0, 5, 0), armL=(146, -4, 0, 24, 0))),
]


def finish(name, D, P, drop, mat, cell, rig=False):
    """不要な持ち物を外し、画像の区画へ UV を移して部品にする"""
    o = D['L'].copy(); o.data = D['L'].data.copy(); o.name = o.data.name = name
    bpy.context.scene.collection.objects.link(o)
    me = o.data; set_coords(o, P * D['sp']['hs'])
    uv = np.empty(len(me.loops) * 2, F32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * 0.5 + np.array(cell) * 0.5
    me.uv_layers.active.data.foreach_set('uv', uv.ravel().astype(F32))
    if rig:
        for i, b in enumerate(BONES):
            g = o.vertex_groups.new(name=b); w = D['W'][:, i]
            for v in np.nonzero(w > 0.004)[0]: g.add([int(v)], float(w[v]), 'REPLACE')
    bad = [i for i, t in enumerate(D['tag']) if t.split('_')[0] in ('case', 'phone', 'tote', 'umbrella') and t not in drop]
    import bmesh
    b = bmesh.new(); b.from_mesh(me); l = b.faces.layers.int.get('part')
    bmesh.ops.delete(b, geom=[q for q in b.faces if q[l] in bad], context='FACES'); b.to_mesh(me); b.free()
    me.attributes.remove(me.attributes['part'])
    me.materials.clear(); me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    if rig:
        am = bpy.data.armatures.new('Rig_' + name); a = bpy.data.objects.new('Rig_' + name, am); bpy.context.scene.collection.objects.link(a); only(a)
        bpy.ops.object.mode_set(mode='EDIT'); E = []
        for i, n in enumerate(BONES):
            e = am.edit_bones.new(n); q = D['J'][i] * D['sp']['hs']; e.head = (q[0], -q[2], q[1]); e.tail = (q[0], -q[2], q[1] + 0.05); E.append(e)
            if PAR[i] >= 0: e.parent = E[PAR[i]]
        bpy.ops.object.mode_set(mode='OBJECT')
        o.parent = a; m = o.modifiers.new('arm', 'ARMATURE'); m.object = a
        return [a, o]
    return [o]


def material_folk(C, N):
    m = bpy.data.materials.new('LRT_Folk'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.86; b.inputs['Metallic'].default_value = 0
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = C; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = N; q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], q.inputs['Color']); nt.links.new(q.outputs['Normal'], b.inputs['Normal'])
    return m


def image(name, a, srgb, path):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    if srgb: a = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - 0.055)
    q = np.ones((h, w, 4), F32); q[..., :3] = np.clip(a, 0, 1); im.pixels.foreach_set(q.ravel()); im.update()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); im.pack()
    return im


reset()
want = [a[4:].split(',') for a in args() if a.startswith('who=')]
want = want[0] if want else list(SPEC)
TAG = '' if len(want) == 4 else '_' + ''.join(want)
DD = {k: cook(k) for k in want}
if 'cook' in args(): sys.exit(0)
S = next(iter(DD.values()))['C'].shape[0]
CELL = dict(A=(0, 0), B=(1, 0), C=(0, 1), D=(1, 1))
aC, aN = np.zeros((S * 2, S * 2, 3), F32), np.zeros((S, S, 3), F32)
aN[..., :2] = 0.5
for k, D in DD.items():
    x, y = CELL[k]; aC[y * S:(y + 1) * S, x * S:(x + 1) * S] = D['C']
    hN = lambda a: (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
    q = S // 2; aN[y * q:(y + 1) * q, x * q:(x + 1) * q, :2] = hN(D['N']); aN[y * q:(y + 1) * q, x * q:(x + 1) * q, 2] = hN(D['M'])
tmp = tempfile.mkdtemp()
iC, iN = image('folk_color', aC, True, os.path.join(tmp, 'folk_color.png')), image('folk_normal', aN, False, os.path.join(tmp, 'folk_normal.png'))
mat = material_folk(iC, iN)
O, W, N, WALK_PROP = [], [], [], dict(A=('case_R',), B=(), C=('tote_R', 'umbrella_L'), D=())
for i, (k, keep, Q) in enumerate(POSES):
    if k in DD: O += finish(f'Person_{i}', DD[k], stand(DD[k], Q), keep, mat, CELL[k])
for n, k, keep, Q in RIDE:
    if k in DD: N += finish(n, DD[k], stand(DD[k], Q), keep, mat, CELL[k])
for k, D in DD.items(): W += finish('Walk_' + k, D, D['P'], WALK_PROP[k], mat, CELL[k], True)
for D in DD.values(): bpy.data.objects.remove(D['L'])
for o in O:
    P = coords(o); print('@@ foot', o.name, 'min %.4f' % P[:, 1].min(), 'height %.3f' % P[:, 1].max())
if len(DD) == 4 and not QUICK:
    # 画像は WebP。色は 1536px に縮め、法線（折り目と上着の範囲）は 1024px のまま
    bpy.data.images['folk_color'].scale(1536, 1536)
    export('passenger.glb', O + N + W, images='WEBP', quality=64, quant=(12, 10, 8, 12))
if 'norender' not in args():
    # 確認用：法線の青はマスクなので、レンダーでは z を作り直し、上着に色を付ける
    nt = mat.node_tree; nd = nt.nodes; q = next(n for n in nd if n.type == 'NORMAL_MAP'); ni = next(n for n in nd if n.type == 'TEX_IMAGE' and n.image == iN); ci = next(n for n in nd if n.type == 'TEX_IMAGE' and n.image == iC); b = nd['Principled BSDF']
    sp, cb = nd.new('ShaderNodeSeparateColor'), nd.new('ShaderNodeCombineColor'); nt.links.new(ni.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[1], cb.inputs[1]); cb.inputs[2].default_value = 0.97; nt.links.new(cb.outputs[0], q.inputs['Color'])
    oi = nd.new('ShaderNodeObjectInfo'); mx = nd.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; rg = [s for s in mx.inputs if s.type == 'RGBA']
    nt.links.new(sp.outputs[2], mx.inputs[0]); nt.links.new(ci.outputs[0], rg[0]); nt.links.new(oi.outputs['Color'], rg[1]); nt.links.new([s for s in mx.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
    for o in W: o.hide_render = True
    for i, o in enumerate(N): o.location = (30, -(i - 2.5) * 0.95, 0.0); o.color = (*lin(['#3a4152', '#b39a78', '#cfc6b4', '#4a4a4c'][i % 4]), 1)
    TINT = ['#3a4152', '#4a4a4c', '#5d6148', '#3b4250', '#b39a78', '#a8987f', '#cfc6b4', '#8d8478']
    for i, o in enumerate(O): o.location = (0, -(i - (len(O) - 1) / 2) * 0.86, 0); o.color = (*lin(TINT[int(o.name[-1])]), 1)
    stage()
    if len(N) == 6: shot('people_ride', (34.6, 1.7, 2.6), (30, 0.85, 0), 38)
    n = len(O); LN = 42 if n > 4 else 74 if n > 2 else 50
    shot('people_front' + TAG, (7.2 if n > 2 else 3.6, 1.45, 0.5), (0, 0.88, 0), LN)
    shot('people_34' + TAG, (5.4 if n > 2 else 2.6, 1.6, 4.6 if n > 2 else 2.6), (0, 0.88, 0.0), LN)
    shot('people_side' + TAG, (0.4, 1.4, 8.0) if n < 3 else (5.6, 1.5, -5.0), (0, 0.88, 0), LN)
    shot('people_back' + TAG, (-7.0 if n > 2 else -3.4, 1.7, 1.8), (0, 0.88, 0), LN)
    for i, o in enumerate(O):
        z = (i - (n - 1) / 2) * 0.86
        if i % 2 == 0: shot('people_face%d' % (i // 2) + TAG, (1.35, 1.62, z + 0.42), (0.02, 1.46, z), 62)
