#!/usr/bin/env python3
"""Small ffmpeg video editor for character Shorts.

  python3 editor.py plan.json            build <plan dir>/final.mp4
  Clips may set "speed" (0.75 = slow motion).
  python3 editor.py plan.json --stems    also write one video+voice pair per clip
                                         (stems/clipNN.mp4 + .wav) to send to a
                                         lip-sync service; put the synced file
                                         back in the plan as that clip's "synced".

The plan (JSON) lists clips, character lines, sound effects, music and
overlays. Every character in "cast" has its own voice filter, so a line only
needs to say who speaks it. See examples/plan.example.json and README.md.
"""
import json, os, subprocess, sys

def run(cmd):
    subprocess.run(cmd, check=True)

def ff(*args):
    run(['ffmpeg', '-v', 'error', '-y', *args])

def load(path):
    plan = json.load(open(path))
    os.chdir(os.path.dirname(os.path.abspath(path)))
    plan.setdefault('fps', 24)
    plan.setdefault('size', [768, 1366])
    plan.setdefault('tail', 0)
    plan.setdefault('cast', {})
    for key in ('lines', 'sfx', 'overlays'):
        plan.setdefault(key, [])
    return plan

def clip_len(c):
    return (c['out'] - c['in']) / c.get('speed', 1.0)

def total_len(plan):
    return sum(clip_len(c) for c in plan['clips']) + plan['tail']

def build_voice(plan, total):
    """Mix every character line onto one mono track, each with its cast filter."""
    inputs, flt = [], []
    for n, ln in enumerate(plan['lines']):
        inputs += ['-i', ln['file']]
        chain = []
        if 'trim' in ln:
            a, b = ln['trim']
            chain.append(f'atrim={a}:{b}')
        chain += ['asetpts=PTS-STARTPTS', 'aresample=48000', 'aformat=channel_layouts=mono']
        if 'trim' in ln:  # short fades so cut lines never click or chop
            d = max(ln['trim'][1] - ln['trim'][0], 0.1)
            chain += ['afade=t=in:d=0.03', f'afade=t=out:st={max(d - 0.06, 0):.3f}:d=0.06']
        fx = plan['cast'].get(ln.get('who', ''), {}).get('filter', '')
        if fx:
            chain.append(fx)
        if 'db' in ln:
            chain.append(f"volume={ln['db']}dB")
        ms = int(ln['at'] * 1000)
        chain.append(f'adelay={ms}|{ms}')
        flt.append(f'[{n}:a]' + ','.join(chain) + f'[a{n}]')
    if not inputs:
        ff('-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', str(total), 'voice.wav')
        return
    n = len(plan['lines'])
    flt.append(''.join(f'[a{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0,apad,atrim=0:{total}[v]')
    ff(*inputs, '-filter_complex', ';'.join(flt), '-map', '[v]', '-ar', '48000', '-ac', '1', 'voice.wav')

def build_clips(plan, stems):
    w, h = plan['size']
    fps = plan['fps']
    os.makedirs('seg', exist_ok=True)
    if stems:
        os.makedirs('stems', exist_ok=True)
    outs, t = [], 0.0
    for i, c in enumerate(plan['clips']):
        d = clip_len(c)
        out = f'seg/c{i:02d}.mp4'
        if 'synced' in c:            # lip-synced version of this clip, already cut
            src, start = c['synced'], 0
        else:
            src, start = c['src'], c['in']
        vf = (c['vf'] + ',') if c.get('vf') else ''
        if c.get('speed', 1.0) != 1.0 and 'synced' not in c:
            vf += f"setpts=PTS/{c['speed']},"
        vf += f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p'
        src_len = c['out'] - c['in'] if 'synced' not in c else d
        ff('-ss', f'{start:.3f}', '-t', f'{src_len:.3f}', '-i', src, '-t', f'{d:.3f}', '-an', '-vf', vf,
           '-c:v', 'libx264', '-crf', '14', out)
        if stems:
            ff('-i', out, '-c', 'copy', f'stems/clip{i:02d}.mp4')
            ff('-ss', f'{t:.3f}', '-t', f'{d:.3f}', '-i', 'voice.wav', f'stems/clip{i:02d}.wav')
        outs.append(out)
        t += d
    with open('seg/list.txt', 'w') as f:
        f.writelines(f"file '{os.path.basename(o)}'\n" for o in outs)
    ff('-f', 'concat', '-safe', '0', '-i', 'seg/list.txt', '-vf',
       f"tpad=stop_mode=clone:stop_duration={plan['tail']},fps={fps},format=yuv420p",
       '-c:v', 'libx264', '-crf', '16', 'vid.mp4')

def overlay_filters(plan, first_input):
    """Return (extra inputs, filter steps) that draw text and image overlays on [0:v]."""
    inputs, steps, cur, k = [], [], '0:v', first_input
    for j, ov in enumerate(plan['overlays']):
        on = f"between(t,{ov['from']},{ov['to']})"
        nxt = f'ov{j}'
        if ov['type'] == 'text':
            txt = ov['text'].replace(':', r'\:').replace("'", r"\'")
            steps.append(
                f"[{cur}]drawtext=fontfile={ov.get('font', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')}"
                f":text='{txt}':x={ov['x']}:y={ov['y']}:fontsize={ov.get('size', 200)}"
                f":fontcolor={ov.get('color', '0xFFD54A')}@{ov.get('alpha', 1)}"
                f":borderw={ov.get('border', 10)}:bordercolor={ov.get('border_color', '0x5B2A86')}"
                f":enable='{on}'[{nxt}]")
        elif ov['type'] == 'video':  # a video with transparency (e.g. from talker.py), placed at x,y
            inputs += ['-i', ov['file']]
            steps.append(f"[{k}:v]setpts=PTS-STARTPTS+{ov.get('from', 0)}/TB,format=rgba[img{j}]")
            steps.append(f"[{cur}][img{j}]overlay=x={ov['x']}:y={ov['y']}:enable='{on}':eof_action=pass[{nxt}]")
            k += 1
        else:  # image: a PNG with transparency, optional gentle bobbing
            inputs += ['-loop', '1', '-i', ov['file']]
            bob = ov.get('bob', 0)
            y = f"{ov['y']}+{bob}*sin(2*PI*t/{ov.get('bob_period', 2.0)})" if bob else str(ov['y'])
            steps.append(f"[{k}:v]scale={ov.get('w', 200)}:-1,format=rgba[img{j}]")
            steps.append(f"[{cur}][img{j}]overlay=x={ov['x']}:y='{y}':enable='{on}':shortest=1[{nxt}]")
            k += 1
        cur = nxt
    return inputs, steps, cur

def mix_and_render(plan, total):
    inputs = ['-i', 'vid.mp4', '-i', 'voice.wav']
    flt, mix, k = [], '[1:a]', 2
    music = plan.get('music')
    duck = music and music.get('duck')
    if duck:  # music fills pauses and dips under every line (seamless bed)
        flt.append('[1:a]asplit=2[vo][sc]')
        mix = '[vo]'
    if music:
        inputs += ['-stream_loop', '-1', '-i', music['file']]
        mute = ''.join(f",volume=0:enable='between(t,{a},{b})'" for a, b in music.get('mute', []))
        flt.append(f"[{k}:a]aresample=48000,atrim=0:{total},volume={music.get('db', -20)}dB,"
                   f"afade=t=in:d=1,afade=t=out:st={max(total - 2, 0)}:d=2{mute}" + ('[m0]' if duck else '[m]'))
        if duck:
            flt.append('[sc]aformat=channel_layouts=stereo[sc2];[m0]aformat=channel_layouts=stereo[m1];'
                       f"[m1][sc2]sidechaincompress=threshold={duck.get('threshold', 0.015)}:ratio={duck.get('ratio', 8)}"
                       f":attack={duck.get('attack', 40)}:release={duck.get('release', 600)}[m]")
        mix += '[m]'
        k += 1
    for s in plan['sfx']:
        inputs += ['-i', s['file']]
        ms = int(s['at'] * 1000)
        flt.append(f"[{k}:a]aresample=48000,volume={s.get('db', -18)}dB,adelay={ms}|{ms}[s{k}]")
        mix += f'[s{k}]'
        k += 1
    n_audio = mix.count('[')
    flt.append(f'{mix}amix=inputs={n_audio}:normalize=0,atrim=0:{total},alimiter=limit=0.9[a]')
    ov_inputs, ov_steps, vout = overlay_filters(plan, k)
    inputs += ov_inputs
    flt += ov_steps
    vmap = f'[{vout}]' if ov_steps else '0:v'
    venc = ['-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p'] if ov_steps else ['-c:v', 'copy']
    ff(*inputs, '-filter_complex', ';'.join(flt), '-map', vmap, '-map', '[a]', *venc,
       '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', 'final.mp4')

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    plan = load(sys.argv[1])
    stems = '--stems' in sys.argv
    total = total_len(plan)
    build_voice(plan, total)
    build_clips(plan, stems)
    mix_and_render(plan, total)
    print(f'final.mp4  {total:.2f}s')

if __name__ == '__main__':
    main()
