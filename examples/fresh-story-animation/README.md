# Fresh story animation experiment

A complete 120-second, 1280 by 720, 60 fps local cartoon authored from a supplied
story by OpenCode `deepseek-v4.1-flash`. All character art, backgrounds, rig code
and initial staging were created in this run. No prior production visual assets,
rigs, source modules or movement data were read or imported.

The tracked example contains only reproducible drawing code and its render
harness. The approved narration/music mix, subtitles, prompts, raw provider
responses, frames, movie and detailed run ledger stay in the ignored project.
Provide your own authorized audio and subtitle files to reproduce the movie.

```sh
python -m pip install numpy pillow skia-python
python examples/fresh-story-animation/render.py \
  --output-dir projects/my-fresh-story/renders \
  --audio /absolute/path/to/approved.m4a \
  --subtitles /absolute/path/to/script.en.srt
```

FFmpeg and ffprobe must be on PATH. The default is four workers, eight 15-second
segments, H.264 CRF 18 and AAC stream-copy muxing. The subtitle input is optional
and becomes a selectable English subtitle track. Use `--validate-only` without
audio to produce the scene contact sheets and motion measurements. The default
source is the sibling `film.py`; `--source` accepts another reviewed module with
the same `render_frame` and `SHOTS` interfaces.

The source import allowlist is an audit guard, not a sandbox for untrusted code.
Review any externally authored module before running it. The drawing module has
no file, subprocess, network or credential access. The harness writes only to
the specified output directory and reads the supplied sources/media.

## What the experiment found

Flash produced the initial visual design, all drawing assets, rig functions,
backgrounds and all scene staging. It also produced a repair pass. Its output
was not ready to run or deliver without intervention: three responses exhausted
the output limit; generated code included invalid arguments, incomplete output,
wrong time-to-scene routing, extra overlays, mismatched coordinate spaces,
duplicated characters and broken hand/prop contacts.

Controller integration corrected API usage and channel order, consolidated the
scene map, removed unsolicited overlays, bounded elbow geometry, unified
stage-space hand targets and preserved character identity. Contact-heavy
staging for the coin, push door and sleeve repair, plus several continuity
fixes, required substantial controller intervention. The controller replaced or
reworked 16 of the 29 final stage functions to address those failures. This is a Flash-led
experiment with technical salvage, not an autonomous Flash-only success.

The resulting look is a simple vector cartoon. Background depth comes from
painted perspective and scale, not a true 3D scene graph. Character acting,
walk cycles, camera variation and crowd animation remain basic. Mouth changes
are timed to dialogue windows, not phoneme alignment. A higher-end animation
quality target needs additional art direction and animation work.

## Measured provider usage

| Measurement | Value |
| --- | ---: |
| Provider/model | OpenCode / deepseek-v4.1-flash |
| API requests | 6 |
| Input tokens | 99,786 |
| Output tokens | 73,175 |
| Total tokens | 172,961 |
| Sum of `usage.cost` | $0.00 |
| Sum of `usage.opencode.list_cost` | $0.0588729 |
| Sum of raw `usage.opencode.allowance` | 0.03532374 |
| API elapsed time, summed | 400.299 seconds |
| First full local render | 23.72 seconds |
| Final render after review fixes | 19.43 seconds |
| Both full renders combined | 43.15 seconds |

All requests reported `billing_source: go`, the requested model and zero
reasoning tokens. The allowance value is recorded as returned; it is not
presented as a separately verified invoice. The zero reported cost does not
mean the subscription or controller is free. Controller/Astra billing and
local electricity are not exposed or included. Truncated requests and their
continuations are included in the totals. A logger path error occurred before
any provider request and incurred no measured provider charge.

## Validation

The render harness checks continuous 0-to-120 coverage, frame shape/type,
nonblank output, scene midpoint motion, and frames just inside both boundaries
of every shot. The source cleanup preserved all 87 compared frames exactly.
The full render itself evaluates all 7,200 frames. Final media probe, full
decode, original audio equivalence and visual review are recorded in the local
project QA report. These checks establish technical integrity; they do not
establish broadcast animation quality.
