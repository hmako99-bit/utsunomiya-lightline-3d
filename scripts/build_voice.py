"""西側の駅名放送とドアの実録音を 1 本の mp3（assets/audio/west_voice.mp3）と頭出し表（js/voice-data.js）にまとめる。
blender -b --factory-startup --python scripts/build_voice.py     （Blender 付属の aud で読み書きする）
元の録音は assets/audio/west_stations/ と assets/audio/door/ に置く。"""
import aud, glob, json, os
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); A = os.path.join(ROOT, 'assets', 'audio'); R = 32000
# 元の番号（大谷資料館=01 … JR宇都宮駅西口=17）→ 停留場番号 18 … 02。2 = 「○○です」の始まり（秒）
HERE = {1: 2.83, 2: 2.28, 3: 2.76, 4: 3.63, 5: 2.88, 6: 2.96, 7: 2.57, 8: 2.40, 9: 3.22, 10: 1.72, 11: 2.26, 12: 3.48, 13: 2.21, 14: 2.00, 15: 3.01, 16: 2.28, 17: 4.02}
S_LV, N_LV = -21.7, -22.8     # 東側の放送（次は／到着）の実効音量にそろえる

def load(f, r=R): return np.asarray(aud.Sound(f).resample(r, 3).data()).mean(1).astype(np.float64)
def level(x):
    n = int(R * .02); e = np.add.reduceat(x * x, np.arange(0, len(x) - n, n)) / n; return 10 * np.log10(e[e > e.max() * 1e-3].mean())
def fade(x, a=.012, b=.05):
    x = x.copy(); i, j = int(a * R), int(b * R); x[:i] *= .5 - .5 * np.cos(np.pi * np.arange(i) / i); x[-j:] *= .5 + .5 * np.cos(np.pi * np.arange(j) / j); return x
def trim(x, th=-46):
    n = int(R * .005); e = 10 * np.log10(np.add.reduceat(x * x, np.arange(0, len(x) - n, n)) / n + 1e-12); on = np.where(e > th)[0]; return x[max(0, (on[0] - 4) * n):min(len(x), (on[-1] + 16) * n)]
def fit(x, lv, pk=.6):
    x = x * 10 ** ((lv - level(x)) / 20); return x * min(1, pk / np.abs(x).max())
def cut(x, a, b): return x[int(a * R):int(b * R)]

clip = {}; src = {int(os.path.basename(f)[:2]): f for f in glob.glob(os.path.join(A, 'west_stations', '*.mp3'))}
assert sorted(src) == list(range(1, 18)), sorted(src)
for i, f in src.items():
    x = load(f); code = f'{19 - i:02d}'; here = cut(x, HERE[i] - .03, 6.95 if i == 17 else 99)
    # 17 番は「終点、…ご乗車ありがとうございました」。ゲームでは途中の停留場なので「次は、」＋「JR宇都宮駅西口です」に組み直す
    s = np.concatenate([fade(trim(cut(load(src[13]), 0, .80)), b=.04), np.zeros(int(.30 * R)), fade(trim(here))]) if i == 17 else fade(trim(x))
    clip['s' + code] = fit(s, S_LV); clip['n' + code] = fit(fade(trim(here)), N_LV)

# ドア：開 0.3〜2.0 秒、閉 13.2〜15.0 秒。無音に近い所から雑音の形を取り、控えめに引く
d = load(glob.glob(os.path.join(A, 'door', '*.m4a'))[0]); N, H = 1024, 256; w = np.sqrt(np.hanning(N + 1)[:N]); fr = np.fft.rfftfreq(N, 1 / R)
def stft(x): return np.array([np.fft.rfft(x[i:i + N] * w) for i in range(0, len(x) - N, H)])
noise = np.sqrt((np.abs(stft(cut(d, 11.1, 12.1))) ** 2).mean(0)); hp = 1 / (1 + (180 / np.maximum(fr, 1)) ** 6)
def clean(a, b):
    x = cut(d, a - .1, b + .1); X = stft(x); G = np.clip(1 - 1.6 * noise / np.maximum(np.abs(X), 1e-9), .12, 1)
    G = np.array([G[max(0, i - 2):i + 3].mean(0) for i in range(len(G))]) * hp; y = np.zeros(len(x))
    for i, Y in enumerate(X * G): y[i * H:i * H + N] += np.fft.irfft(Y) * w
    y = cut(y / 2, .1, .1 + b - a); q = np.fft.rfft(y); k = np.fft.rfftfreq(len(y), 1 / R); print('@@ door', a, b, 'centroid', round(float((np.abs(q) * k).sum() / np.abs(q).sum()))); return y
def span(a, b):                                     # 駆動音（3〜4 kHz）が鳴っている区間を 10ms 刻みで探す
    x = cut(d, a, b); n = int(.01 * R); f = np.fft.rfftfreq(n, 1 / R); e = np.array([np.sqrt((np.abs(np.fft.rfft(x[i:i + n])) ** 2)[(f > 2900) & (f < 4300)].sum()) for i in range(0, len(x) - n, n)])
    e = np.convolve(e, np.ones(5) / 5, 'same'); on = np.where(e > e.max() * .30)[0]; return a + on[0] * .01, a + on[-1] * .01
for k, (a, b) in {'dopen': (.1, 2.6), 'dclose': (13.30, 15.2)}.items():
    p, q = span(a, b); print('@@', k, round(p, 2), round(q, 2)); clip[k] = fit(fade(clean(p - .03, q + .10), .015, .09), -24.5, .5)

out, pos, t = [np.zeros(int(.3 * R))], {}, .3
for k in sorted(clip): x = clip[k]; pos[k] = [round(t, 4), round(len(x) / R, 4)]; out += [x, np.zeros(int(.3 * R))]; t += len(x) / R + int(.3 * R) / R
y = np.concatenate(out).astype(np.float32); f = os.path.join(A, 'west_voice.mp3')
aud.Sound.buffer(y.reshape(-1, 1), R).write(f, R, aud.CHANNELS_MONO, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, 64000)
z = load(f); m = min(len(z), len(y)); c = np.fft.irfft(np.fft.rfft(z[:m], 2 * m) * np.conj(np.fft.rfft(y[:m], 2 * m))); lag = int(c.argmax()); lag -= 2 * m if lag > m else 0
print('@@ total', round(t, 1), 's', os.path.getsize(f), 'bytes  lag ms', round(lag / R * 1000, 1), 'peak', round(float(np.abs(z).max()), 3))
open(os.path.join(ROOT, 'js', 'voice-data.js'), 'w', encoding='utf-8', newline='\n').write('// scripts/build_voice.py が書き出す頭出し表 [開始秒, 長さ秒]。s=次は○○ n=○○です dopen/dclose=ドアの実録音\nwindow.LRT_VOICE = ' + json.dumps({'src': 'assets/audio/west_voice.mp3', 'pos': pos}, ensure_ascii=False) + ';\n')
for k in ('s02', 'n02', 's05', 'n05', 's10', 'n10', 's14', 'dopen', 'dclose'): x = clip[k]; print('@@', k, pos[k], 'act', round(float(level(x)), 1), 'pk', round(float(np.abs(x).max()), 2))
