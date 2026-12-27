#!/usr/bin/env python3
"""Make a talking, gently bobbing character overlay (video with transparency).

  python3 talker.py closed.png open_small.png open_big.png voice.wav out.mov \
          [--width 260] [--fps 24] [--bob 14] [--seconds N]

The mouth picture follows how loud voice.wav is on each frame, so the
character's mouth moves with its own lines and stays shut in the gaps.
Use a voice track that holds only that character's lines.
"""
import argparse, subprocess, wave
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('closed'); ap.add_argument('small'); ap.add_argument('big')
ap.add_argument('voice'); ap.add_argument('out')
ap.add_argument('--width', type=int, default=260)
ap.add_argument('--fps', type=int, default=24)
ap.add_argument('--bob', type=float, default=14)
ap.add_argument('--seconds', type=float)
a = ap.parse_args()

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.voice, '-ac', '1', '-ar', '16000', '/tmp/_talk.wav'], check=True)
with wave.open('/tmp/_talk.wav') as w:
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
secs = a.seconds or len(x) / 16000
n = int(secs * a.fps)
# 100 Hz loudness envelope -> per-frame mouth level, syllable-aware
env = np.array([np.sqrt(np.mean(x[i*160:(i+1)*160]**2)) for i in range(len(x)//160)])
env = np.convolve(env, np.ones(3)/3, mode='same')
pk = np.array([env[max(0,i-50):i+50].max() for i in range(len(env))])   # local (1 s) peak: quiet lines still move
lv = np.where(pk > 0.008, env/np.maximum(pk,1e-6), 0)
# syllable dips: local minima well below both neighbouring peaks close the mouth briefly
dip = np.zeros(len(lv), bool)
for i in range(4, len(lv)-4):
    w = lv[i-4:i+5]
    if lv[i] == w.min() and lv[i] < 0.55*min(lv[i-4:i].max(), lv[i+1:i+5].max()): dip[i] = True
LEAD = 4   # 40 ms: mouth shape leads the sound slightly
def frame_level(i):
    t0 = int(i*100/a.fps) + LEAD; t1 = t0 + max(1, int(100/a.fps))
    seg = lv[t0:t1] if t0 < len(lv) else np.zeros(1)
    if seg.size == 0: seg = np.zeros(1)
    if dip[t0:t1].any() and seg.max() < 0.6: return 0.1
    return float(seg.mean())
lev = np.array([frame_level(i) for i in range(n)])

imgs = []
for f in (a.closed, a.small, a.big):
    im = Image.open(f).convert('RGBA')
    h = int(im.height * a.width / im.width)
    imgs.append(im.resize((a.width, h), Image.LANCZOS))
W, H = a.width, imgs[0].height + int(2 * a.bob) + 2

open(a.out + ".mouth.txt", "w").write(" ".join(str(2 if l > 0.45 else 1 if l > 0.14 else 0) for l in lev))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}',
                      '-r', str(a.fps), '-i', '-', '-c:v', 'qtrle', a.out], stdin=subprocess.PIPE)
for i in range(n):
    l = lev[i]
    m = 2 if l > 0.45 else 1 if l > 0.14 else 0
    frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    y = int(a.bob + a.bob * np.sin(2 * np.pi * i / (a.fps * 2.2)))
    frame.alpha_composite(imgs[m], (0, y))
    p.stdin.write(frame.tobytes())
p.stdin.close(); p.wait()
print('wrote', a.out, f'{n} frames')
