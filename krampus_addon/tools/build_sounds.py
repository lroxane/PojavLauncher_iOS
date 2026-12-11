"""Synthesises every Krampus sound from scratch (no samples) and encodes OGG Vorbis via ffmpeg.
usage: python3 tools/build_sounds.py <outdir>"""
import math, os, subprocess, sys, wave
import numpy as np

SR = 22050
OUT = sys.argv[1] if len(sys.argv) > 1 else "out/sounds"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1225)

def t_(dur): return np.arange(int(dur * SR)) / SR

def biquad(x, kind, f, q=0.7):
    w = 2 * math.pi * f / SR; a = math.sin(w) / (2 * q); c = math.cos(w)
    if kind == "lp": b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif kind == "hp": b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else: b = [a, 0, -a]                                   # band-pass
    a0, a1, a2 = 1 + a, -2 * c, 1 - a
    b0, b1, b2 = b[0] / a0, b[1] / a0, b[2] / a0; a1 /= a0; a2 /= a0
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for i, xi in enumerate(x):
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, xi, y1, yi; y[i] = yi
    return y

def env(n, a, d, r, sustain=1.0):
    """attack / hold / release envelope over n samples (a, r in seconds; d = hold fraction ignored if 0)"""
    e = np.ones(n) * sustain
    na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, sustain, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def saw(freq):
    ph = np.cumsum(freq / SR); return 2 * (ph % 1) - 1

def voice(f0, dur, formants=((420, 6), (900, 7), (2300, 9)), rough=0.5, breath=0.25):
    """monstrous vocal: jittery saw + sub + noise through formant filters, then saturated"""
    n = int(dur * SR)
    jitter = np.interp(np.arange(n), np.linspace(0, n, 40), rng.normal(0, 0.04, 40))
    f = f0 * (1 + jitter) * (1 + 0.02 * np.sin(t_(dur)[:n] * 2 * math.pi * 6))
    src = saw(f) + 0.6 * saw(f * 0.5) + rough * np.sign(np.sin(np.cumsum(f * 0.25 / SR) * 2 * math.pi)) * 0.4
    src += breath * rng.normal(0, 1, n)
    out = sum(biquad(src, "bp", fc, q) * g for (fc, q), g in zip(formants, (1.0, 0.7, 0.35)))
    return np.tanh(out * 3) * 0.8

def bell_hit(freq, dur=0.6, amp=1.0):
    t = t_(dur); s = np.zeros_like(t)
    for ratio, a, dec in ((1, 1, 6), (2.01, .6, 9), (2.76, .5, 11), (5.4, .3, 16), (8.93, .2, 22)):
        s += a * np.sin(2 * math.pi * freq * ratio * t + rng.uniform(0, 6)) * np.exp(-t * dec)
    return s * amp / 2.6

def jingle(dur, density=28, base=2600):
    """sleigh bells shaken: dense cluster of tiny bell strikes with a shaking rhythm"""
    n = int(dur * SR); out = np.zeros(n + SR)
    shake = 0.5 + 0.5 * np.sign(np.sin(t_(dur) * 2 * math.pi * 5.5))
    for _ in range(int(density * dur)):
        i = rng.integers(0, n); amp = rng.uniform(.3, 1) * (0.4 + 0.6 * shake[i])
        h = bell_hit(base * rng.uniform(.85, 1.3), 0.35, amp)
        out[i:i + len(h)] += h
    return out[:n]

def thump(dur=0.7, f_hi=95, f_lo=36):
    t = t_(dur); f = f_lo + (f_hi - f_lo) * np.exp(-t * 18)
    return np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 7)

def crunch(dur=0.35):
    n = int(dur * SR); grains = np.zeros(n)
    for _ in range(90):
        i = rng.integers(0, int(n * 0.6)); L = rng.integers(40, 260)
        grains[i:i + L] += rng.normal(0, 1, min(L, n - i)) * rng.uniform(.2, 1) * np.exp(-i / (n * 0.3))
    return biquad(biquad(grains, "hp", 1800), "lp", 7000) * 0.5

def crack():
    n = int(0.08 * SR); return biquad(rng.normal(0, 1, n) * np.exp(-np.arange(n) / 120), "bp", 1400, 1.5) * 3

def mix(*parts, length=None):
    L = length or max(len(p[1]) + int(p[0] * SR) for p in parts)
    out = np.zeros(L)
    for start, sig, *g in parts:
        i = int(start * SR); sig = sig[:L - i]; out[i:i + len(sig)] += sig * (g[0] if g else 1)
    return out

def reverb(x, amt=0.25):
    out = x.copy()
    for dl, g in ((0.029, .5), (0.047, .4), (0.071, .33), (0.113, .25), (0.163, .18), (0.241, .12)):
        d = int(dl * SR); out[d:] += x[:-d] * g * amt * 2
    return out

def save(name, x, gain=0.9):
    x = reverb(x, 0.22); x = x / (np.max(np.abs(x)) + 1e-9) * gain
    fade = int(0.01 * SR); x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    wav = os.path.join(OUT, name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4",
                    os.path.join(OUT, name + ".ogg")], check=True)
    os.remove(wav)

# ---------- idle breathing: slow wet inhale / growling exhale ----------
for v in range(2):
    d = 3.2
    inh = biquad(rng.normal(0, 1, int(1.3 * SR)), "bp", 700 + v * 150, 1.2) * env(int(1.3 * SR), .8, 0, .4) * .6
    exh = (biquad(rng.normal(0, 1, int(1.7 * SR)), "bp", 380, 1.0) * .8 + voice(48 + v * 6, 1.7, ((300, 5), (700, 6), (1800, 8)), .7, .6) * .35)
    exh *= env(len(exh), .15, 0, 1.0)
    save(f"breath{v + 1}", mix((0, inh), (1.35 + v * .1, exh), length=int(d * SR)), 0.6)

# ---------- heavy hoof footsteps on snow ----------
for v in range(3):
    s = mix((0, thump(0.7, 90 + v * 8, 34)), (0.0, crunch(0.4), 0.8), (0.03, biquad(rng.normal(0, 1, 2000), "lp", 600) * np.exp(-np.arange(2000) / 300), .5))
    if v == 2: s = mix((0, s), (0.04, jingle(0.25, 30, 2900), 0.12))
    save(f"step{v + 1}", s, 0.95)

# ---------- detection: bells shake hard, then a rising inhuman shriek ----------
d = 2.0
shriek_f = np.linspace(180, 420, int(1.3 * SR))
shriek = np.tanh(biquad(saw(shriek_f) + saw(shriek_f * 1.03) + rng.normal(0, .4, len(shriek_f)), "bp", 1500, 1.2) * 4)
shriek *= env(len(shriek), .25, 0, .4)
save("detect", mix((0, jingle(1.0, 60, 2700), .9), (0.0, bell_hit(880, 1.8, 1.2) + bell_hit(933, 1.8, .8)),
                   (0.55, shriek, .75), (0.5, voice(70, 1.3, ((350, 5), (800, 6), (2200, 8))), .5)), 0.95)

# ---------- hunting: rhythmic snarling chuffs with bells ----------
for v in range(2):
    parts = []
    for k in range(4):
        g = voice(62 + 8 * v + rng.uniform(-6, 6), 0.42, ((320, 4), (760, 5), (2000, 7)), .9, .5) * env(int(.42 * SR), .03, 0, .25)
        parts.append((k * 0.5 + rng.uniform(0, .06), g))
    parts.append((0, jingle(2.1, 22, 2800), .25))
    save(f"hunt{v + 1}", mix(*parts, length=int(2.2 * SR)), 0.85)

# ---------- roar ----------
def roar(dur, f0, fall=0.25, bells=0.4):
    n = int(dur * SR)
    f_curve = f0 * (1 + 0.35 * np.sin(np.linspace(0, math.pi, n)) - fall * np.linspace(0, 1, n))
    base = np.zeros(n); src = saw(f_curve) + .7 * saw(f_curve * .5) + .5 * saw(f_curve * 1.51)
    src += .5 * rng.normal(0, 1, n)
    for (fc, q), g in (((330, 3), 1.0), ((780, 4), .8), ((1650, 5), .5), ((2900, 6), .3)):
        base += biquad(src, "bp", fc, q) * g
    base = np.tanh(base * 4) * env(n, .18, 0, dur * .45)
    sub = np.sin(np.cumsum(2 * math.pi * f_curve * .5 / SR)) * env(n, .1, 0, dur * .5) * .6
    return mix((0, base), (0, sub), (0, jingle(dur * .7, 40, 2600), bells))
save("roar", roar(2.4, 85), 1.0)

# ---------- half-health transformation: bone cracks, convulsions, descending roar, bell toll ----------
parts = [(0.05 + k * 0.17 + rng.uniform(0, .05), crack(), rng.uniform(.5, 1)) for k in range(9)]
parts += [(0.0, voice(55, 1.4, ((280, 4), (650, 5), (1700, 7)), 1.0, .7) * env(int(1.4 * SR), .1, 0, .3), .5),
          (1.25, roar(2.0, 110, fall=0.6, bells=0.6)), (1.2, bell_hit(220, 2.0, 1.4) + bell_hit(330, 2.0, .8), .8),
          (0.0, thump(1.0, 70, 28), .8)]
save("transform", mix(*parts, length=int(3.3 * SR)), 1.0)

# ---------- head separation: eerie ghostly swell, reversed bell, whisper-like noise (non-graphic) ----------
n = int(3.0 * SR)
rev_bell = (bell_hit(440, 1.6, 1) + bell_hit(466, 1.6, .7))[::-1]
whoosh = biquad(rng.normal(0, 1, n), "bp", 900, 0.8) * np.sin(np.linspace(0, math.pi, n)) ** 2
choir = sum(np.sin(2 * math.pi * f * t_(3.0)[:n]) for f in (110, 164.8, 233.1, 311)) * np.sin(np.linspace(0, math.pi, n)) * .15
save("head_drop", mix((0, rev_bell, .9), (0, whoosh, .6), (0, choir), (1.55, bell_hit(147, 1.4, 1.2)), (1.55, thump(0.6, 70, 30), .6), length=n), 0.9)

# ---------- injured: pained groan + bell rattle ----------
for v in range(2):
    d = 0.9
    g = voice(95 + 20 * v, d, ((480, 5), (1100, 6), (2500, 8)), .6, .3)
    g *= env(len(g), .03, 0, .6) * np.linspace(1.2, .8, len(g))
    save(f"injured{v + 1}", mix((0, g), (0, jingle(.3, 50, 3000), .3)), 0.9)

# ---------- death: long falling roar, bells scatter ----------
save("death", mix((0, roar(2.8, 80, fall=0.7, bells=0.2)), (1.6, jingle(1.2, 30, 2500), .5), (2.3, thump(0.8, 60, 25), .9)), 1.0)

# ---------- sack: muffled thrashing from inside ----------
for v in range(2):
    n = int(1.0 * SR)
    th = np.zeros(n)
    for k in range(5):
        i = rng.integers(0, n - 4000); th[i:i + 4000] += biquad(rng.normal(0, 1, 4000), "lp", 300) * np.exp(-np.arange(4000) / 900)
    save(f"sack{v + 1}", th + biquad(rng.normal(0, 1, n), "bp", 400, .7) * .05, 0.55)
print(sorted(os.listdir(OUT)))
