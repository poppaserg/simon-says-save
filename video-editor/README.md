# Short video editor

Builds vertical Shorts from AI video clips with ffmpeg. You describe the video
in a JSON plan; `editor.py` cuts the clips, gives every character their own
voice, adds sound effects, a music bed, numbers on screen and floating
picture overlays, and writes `final.mp4`.

## Needs

- ffmpeg built with `rubberband` (for character voice pitch)
- Python 3 with numpy (only for `sfx.py`)

## Use

```
python3 sfx.py sfx                       # make the sound-effect WAVs
python3 editor.py my_short/plan.json     # build my_short/final.mp4
```

Paths in the plan are relative to the plan file.

## The plan

| Key | What it does |
|---|---|
| `size`, `fps`, `tail` | Frame size (default 768x1366), frame rate (24), seconds to hold the last frame |
| `cast` | One entry per character with an ffmpeg audio `filter` (for example `rubberband=pitch=1.26`), so one recorded voice can be turned into several characters |
| `clips` | Pieces of source video in order: `src`, `in`, `out`, optional `vf` (crop, freeze, etc.) and optional `synced` (a lip-synced copy of that piece) |
| `lines` | Dialogue: `who` (a cast name), `file`, `at` (seconds on the timeline), optional `trim` [start, end] and `db` |
| `sfx` | Sound effects: `file`, `at`, `db` |
| `music` | `file`, `db`, and `mute` windows ([start, end]) where the music stops |
| `overlays` | `text` (numbers or words at `x`,`y` between `from` and `to`) or `image` (a transparent PNG with optional gentle `bob`) |

See `examples/plan.example.json`.

## Lip-sync

Run with `--stems` to get `stems/clipNN.mp4` plus the matching
`stems/clipNN.wav` for every clip. Send a pair to a lip-sync service, save
the result, and add it to that clip as `"synced": "path/to/file.mp4"`. The
next build uses the synced copy.
