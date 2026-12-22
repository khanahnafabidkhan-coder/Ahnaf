"""Synthesize an original ambient/cinematic music bed with impacts.  usage: music.py OUT.wav DURATION PRICE_TIME"""
import sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
out, dur, price = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
N = int(SR * dur)
t = np.arange(N) / SR
rng = np.random.default_rng(3)
BPM = 84
beat = 60 / BPM
bar = 4 * beat

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def saw(f, tt, harm=10): return sum(np.sin(2 * np.pi * f * k * tt) / k for k in range(1, harm + 1))

# Am  F  C  G (midi, low voicing)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [55, 60, 64, 67], [55, 59, 62, 67]]
roots = [45, 41, 48, 43]

L, R = np.zeros(N), np.zeros(N)
nb = int(np.ceil(dur / bar)) + 1
for b in range(nb):
    s0 = int(b * bar * SR)
    if s0 >= N: break
    ln = int((bar + 1.2) * SR)
    seg = np.arange(ln) / SR
    env = np.minimum(1, seg / 0.9) * np.clip((bar + 1.2 - seg) / 1.2, 0, 1)
    c = chords[b % 4]
    for i, m in enumerate(c):
        for det, pan in ((-0.07, 0.8), (0.0, 0.5), (0.07, 0.2)):
            v = saw(hz(m) * 2 ** (det / 12), seg, 8) * env * 0.022
            e = min(N, s0 + ln)
            L[s0:e] += v[: e - s0] * (1 - pan) * 2
            R[s0:e] += v[: e - s0] * pan * 2
    # sub bass
    v = np.sin(2 * np.pi * hz(roots[b % 4] - 12) * seg) * env * 0.16
    e = min(N, s0 + ln); L[s0:e] += v[: e - s0]; R[s0:e] += v[: e - s0]
L, R = lp(L, 1400), lp(R, 1400)

# plucked arpeggio, eighth notes, enters after the intro
arp = np.zeros(N)
step = beat / 2
for k in range(int(dur / step)):
    st = k * step
    if st < 1.0: continue
    c = chords[int(st // bar) % 4]
    m = c[[0, 2, 3, 1, 2, 3, 1, 2][k % 8]] + 12
    s0 = int(st * SR); ln = min(int(0.6 * SR), N - s0)
    seg = np.arange(ln) / SR
    arp[s0:s0 + ln] += (np.sin(2 * np.pi * hz(m) * seg) + 0.3 * np.sin(4 * np.pi * hz(m) * seg)) * np.exp(-seg * 9) * 0.05
arp *= np.clip((t - 1.0) / 6, 0, 1)
dl = int(beat * 0.75 * SR)
L += arp + np.concatenate([np.zeros(dl), arp[:-dl]]) * 0.35
R += arp + np.concatenate([np.zeros(dl // 2), arp[:-(dl // 2)]]) * 0.45

# soft kick on 1 and 3 through the feature section and the price
def kick(at, gain):
    s0 = int(at * SR); ln = min(int(0.45 * SR), N - s0)
    if ln <= 0: return
    seg = np.arange(ln) / SR
    f = 45 + 90 * np.exp(-seg * 30)
    v = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-seg * 7) * gain
    L[s0:s0 + ln] += v; R[s0:s0 + ln] += v
k = 0
while (at := k * 2 * beat) < dur - 2:
    if 14.5 <= at < 52: kick(at, 0.22)
    k += 1

# impacts: open and price reveal; riser before the price
def impact(at, gain):
    s0 = int(at * SR); ln = min(int(3 * SR), N - s0)
    seg = np.arange(ln) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-seg * 12)) / SR) * np.exp(-seg * 1.6)
    noise = lp(rng.standard_normal(ln), 900) * np.exp(-seg * 4) * 0.5
    v = (boom + noise) * gain
    L[s0:s0 + ln] += v; R[s0:s0 + ln] += v
impact(0.05, 0.55)
impact(price, 0.5)
rl = int(2.2 * SR); s0 = int(price * SR) - rl
seg = np.arange(rl) / SR
riser = hp(rng.standard_normal(rl), 600) * (seg / 2.2) ** 2.5 * 0.14
L[s0:s0 + rl] += riser; R[s0:s0 + rl] += riser[::-1] * 0 + riser

# reverb: decaying stereo noise IR
ir_t = np.arange(int(2.6 * SR)) / SR
irL = rng.standard_normal(ir_t.size) * np.exp(-ir_t * 2.6); irR = rng.standard_normal(ir_t.size) * np.exp(-ir_t * 2.6)
irL, irR = lp(irL, 5000) / np.sqrt((irL ** 2).sum()), lp(irR, 5000) / np.sqrt((irR ** 2).sum())
L = L + fftconvolve(L, irL)[:N] * 0.45
R = R + fftconvolve(R, irR)[:N] * 0.45

fade = np.clip((dur - t) / 3.0, 0, 1) * np.clip(t / 0.02, 0, 1)
mix = np.stack([L, R], 1) * fade[:, None]
mix /= np.abs(mix).max() / 0.8
wavfile.write(out, SR, (mix * 32767).astype(np.int16))
