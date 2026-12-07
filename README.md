# Astral Age Sprint: One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/artop77/astral-age-sprint/rank.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/artop77/astral-age-sprint/reward.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Pilot for an 80s New Age space magic fantasy series, entered at
[make.fun](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

## The story in one minute

A hooded traveller with a chrome mask and a glowing sigil staff summons a
star gate, crosses a chrome bridge through the nebula, steps through the
portal, drifts across a floating-island sea, joins a choir of singing
star-orbs, transforms in a burst of gold light, and walks home at dawn —
changed, crowned in light, staff burning brighter than before.

## The 8 shots

| # | Shot | Traveller |
|---|------|-----------|
| 1 | Summon — magenta sigil ring | Large, staff raised |
| 2 | Journey — chrome bridge, teal sky | Small, walking away |
| 3 | Portal — giant chrome ring gate | Approaching the gate |
| 4 | Nebula sea — floating islands | Standing, staff beam up |
| 5 | Star choir — singing orbs | Among the orbs |
| 6 | Transformation — gold light burst | Mid-air, crowned in light |
| 7 | Return path — dawn sun disc | Walking home |
| 8 | Homecoming — gold sigil halo | Large again, transformed |

## What is in this repo

- `video.mp4` — 48 s vertical video (1080x1920, H.264 + AAC), 8 shots of 6 s.
- `keyframes.jpg` — the sheet of 8 stills the judge sees, made from
  `video.mp4` with the exact ffmpeg commands in the kit's RULES.txt.
- `generate_video.py` — the original procedural generator (PIL + numpy +
  ffmpeg): airbrushed magenta/teal nebula, chrome geometry, glowing sigils,
  and the traveller drawn from primitives. No stock footage, clip art,
  existing music, or borrowed characters; the soundtrack is synthesised
  sine pads + filtered pink noise.
- `main.py` — the make.fun entrypoint (stdlib only): copies `keyframes.jpg`
  to `/output/entry.png` and prints the path.

## Rebuild

```sh
python3 generate_video.py   # writes video.mp4 (needs ffmpeg + PIL + numpy)
```

Then regenerate the sheet with the kit's exact commands (see RULES.txt).
