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
hop = 16000 // a.fps
rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(x) else 0 for i in range(n)])
peak = np.percentile(rms[rms > 0.01], 90) if (rms > 0.01).any() else 1

imgs = []
for f in (a.closed, a.small, a.big):
    im = Image.open(f).convert('RGBA')
    h = int(im.height * a.width / im.width)
    imgs.append(im.resize((a.width, h), Image.LANCZOS))
W, H = a.width, imgs[0].height + int(2 * a.bob) + 2

p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}',
                      '-r', str(a.fps), '-i', '-', '-c:v', 'qtrle', a.out], stdin=subprocess.PIPE)
prev = 0
for i in range(n):
    lvl = rms[i] / peak
    m = 2 if lvl > 0.55 else 1 if lvl > 0.18 else 0
    if m and m == prev and i % 3 == 0:   # small flap so long vowels don't freeze open
        m = 1 if m == 2 else 2
    prev = m
    frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    y = int(a.bob + a.bob * np.sin(2 * np.pi * i / (a.fps * 2.2)))
    frame.alpha_composite(imgs[m], (0, y))
    p.stdin.write(frame.tobytes())
p.stdin.close(); p.wait()
print('wrote', a.out, f'{n} frames')
