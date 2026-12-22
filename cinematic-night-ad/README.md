# Cinematic night ad

Turns a phone-shot talking-head clip (white wall) into a 9:16 cinematic ad over a moody
sunset/night city plate. `build.sh SOURCE.mp4 PLATE.jpg OUT.mp4` runs the whole pipeline.

| Step | File | What it does |
|---|---|---|
| Matte | `matte.py` | RobustVideoMatting (ResNet-50) → per-frame 8-bit alpha |
| Composite + grade | `comp.py` | Blurred plate with slow push-in and bokeh; subject scaled to crop the desk; night exposure, cool/sodium key, edge light-wrap from the plate; teal/orange split-tone, halation, S-curve, vignette, film grain |
| Titles | `titles.py` | ASS track (Hind Siliguri / Montserrat) timed to the voice-over: hook, six features, price reveal, CTA |
| Music | `music.py` | Original synthesized bed (Am–F–C–G pad, arp, soft kick, impacts, price riser) |
| Mix/encode | `build.sh` | Voice clean-up, sidechain ducking, −14 LUFS, 1080×1920 H.264 |

Title timings in `titles.py` and the trim/price constants in `build.sh` are source-video
seconds; adjust them when reusing the pipeline for another clip.
