#!/usr/bin/env python3
"""Make soft cartoon sound effects as WAV files (no downloads, no licences).

  python3 sfx.py out_dir            writes twinkle, ding, boing, pop, squee,
                                    whoosh, bwoomp, scratch, airhorn, rattle
"""
import os, sys, wave
import numpy as np

SR = 48000

def t(sec):
    return np.arange(int(SR * sec)) / SR

def env(x, attack=0.005, decay=8.0):
    tt = np.arange(len(x)) / SR
    return x * np.minimum(tt / attack, 1) * np.exp(-decay * tt)

def twinkle():
    out = np.zeros(int(SR * 0.9))
    for i, f in enumerate([1568, 2093, 2637, 3136]):
        s = int(i * 0.09 * SR)
        x = t(0.5)
        tone = env(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x), decay=9)
        out[s:s + len(tone)] += tone
    return out

def ding():
    x = t(1.0)
    return env(np.sin(2 * np.pi * 1760 * x) + 0.4 * np.sin(2 * np.pi * 3520 * x), decay=5)

def boing():
    x = t(0.6)
    f = 180 + 220 * np.exp(-6 * x) * (1 + 0.3 * np.sin(2 * np.pi * 14 * x))
    return env(np.sin(2 * np.pi * np.cumsum(f) / SR), decay=5)

def pop():
    x = t(0.12)
    f = 900 * np.exp(-25 * x) + 200
    return env(np.sin(2 * np.pi * np.cumsum(f) / SR), attack=0.001, decay=35)

def squee():
    x = t(0.35)
    f = 1200 + 900 * np.sin(np.pi * x / 0.35)
    return env(np.sin(2 * np.pi * np.cumsum(f) / SR), decay=4)

def whoosh():
    x = t(0.6)
    n = np.random.default_rng(2).standard_normal(len(x))
    n = np.convolve(n, np.ones(30) / 30, 'same')
    return n * np.sin(np.pi * x / 0.6) ** 2

def bwoomp():
    x = t(0.8)
    f = 110 * np.exp(-3 * x) + 40
    return env(np.sin(2 * np.pi * np.cumsum(f) / SR), attack=0.01, decay=4)

def scratch():
    x = t(0.5)
    f = 300 + 250 * np.sin(2 * np.pi * 6 * x)
    n = np.random.default_rng(3).standard_normal(len(x)) * 0.3
    return env(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + n, decay=3)

def airhorn():
    out = np.zeros(int(SR * 0.7))
    for s in (0, 0.3):
        x = t(0.25)
        tone = sum(np.sign(np.sin(2 * np.pi * f * x)) for f in (466, 587, 698)) / 3
        tone *= np.minimum(x / 0.01, 1) * np.minimum((0.25 - x) / 0.03, 1)
        i = int(s * SR)
        out[i:i + len(tone)] += tone
    return out

def rattle():
    out = np.zeros(int(SR * 0.5))
    rng = np.random.default_rng(1)
    for k in range(5):
        x = t(0.05)
        b = np.convolve(rng.standard_normal(len(x)) * np.exp(-60 * x), np.ones(6) / 6, 'same')
        i = int(k * 0.09 * SR)
        out[i:i + len(b)] += b
    return out

def save(path, x):
    x = x / (np.max(np.abs(x)) or 1) * 0.7
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'sfx'
    os.makedirs(out, exist_ok=True)
    for fn in (twinkle, ding, boing, pop, squee, whoosh, bwoomp, scratch, airhorn, rattle):
        save(os.path.join(out, fn.__name__ + '.wav'), fn())
    print('sound effects written to', out)
