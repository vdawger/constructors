# Opening film music

The score for the opening film (`../blender/`) is a Walzer song,
`constructors-opening.music.js`. Walzer renders it on the music VM.

## Rebuild

```bash
python3 video/music/build.py
```

The script copies the song to the VM (`ssh music-vm`, Walzer at `~/code/walzer` on its local
`gb-local-samples` branch), renders it, and trims it to the film's exact length with a 0.5 s fade.
It sets the true peak to -1 dBTP and writes `out/constructors_opening_music.wav` (gitignored, 24-bit
48 kHz). Before rendering, it stops if the film's remote presses (`PRESSES` in `../blender/scene.py`)
differ from the song's, or if the film runs longer than the song.

## Decisions

- **Brief (Will, 2026-12-10):** a home-improvement-ad drum beat with toy clicks, bops and pops,
  matched to the film. Will approved the first draft as is ("perfect vibe").
- **120 bpm, 2 s a bar.** At this tempo the combo, forklift, grabber and final shots start exactly
  on a bar line (bars 24, 28, 33 and 37, counted from 0). If the shot times in `scene.py` change, move
  the section bars in the song to match.
- **One sound per film event.** Every remote press gets a click, a snap and a pop pitched to the
  channel. Each of the eight bars of the climb raises the pop ladder by one step, one per ramp. When
  the truck tips the blocks, a run of falling pops plays.
- **Bundled Walzer sounds only** (marimba, kalimba, glass, brass, the drum kit and synth pops), so
  the render needs no GarageBand samples. To finish it in GarageBand, carry the same notes and parts
  into a `.band` project.
- The song's iteration log and measurements are in the created-music repo,
  `songs/constructors-opening/NOTES.md`.
