# Point Roberts · production handoff

- **Watch / upload:** `final_short.mp4`. The screening room defaults to this episode; `/?ep=01` keeps the Michigan reference accessible.
- **Editorial:** [spoken script, storyboard and fact pass](script_and_storyboard.md), [upload copy](upload_pack.md), [English SRT](captions.srt).
- **Proof:** [decoded verification sheet](verification_frames.jpg), [master checks and checksum](verification.md), [frame 95 cover](poster.jpg).
- **Sources:** [asset credits and licenses](assets/CREDITS.md). This cut does not reuse the scrapped Oklahoma project or depend on missing frames from a previous sandbox.

## Play or reproduce

From the repository root:

```sh
PORT=3000 node studio/player_server.mjs
```

To regenerate the video, use Node 22+, FFmpeg with libx264/AAC, and ffprobe. The master audio, maps, fonts, stills and timed edit are all local. Install JS dependencies once. On Linux, the command below pins both renderer and encoder to **one allowed CPU** on a shared machine:

```sh
npm ci --prefix studio
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
RAYON_NUM_THREADS=1 UV_THREADPOOL_SIZE=1 OMP_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \
  taskset -c "$CPU" nice -n 8 node studio/render_point_roberts_fast.mjs
```

Set `FFMPEG` / `FFPROBE` to executable paths if not on `PATH`. One native-resolution frame at a time is piped to one encoder; there is no frame-worker pool or full-resolution PNG directory. Every four seconds the worker exits, the segment’s frame count/format is checked, then its partial file is renamed atomically. Re-run the **same command** after interruption: it reuses verified segments in `$TMPDIR/oddstateout-pr/<input-hash>` (override the cache root with `PR_CACHE`). A new edit, map, font, still, renderer or dependency lock starts a new cache. The master is only replaced after mux and stream validation. The cache is disposable and is not tracked in Git.

Proof a single timestamp without rendering a whole video:

```sh
node studio/render_point_roberts_fast.mjs --still 24.8 /tmp/bus.png
```

## Optional: change the voice edit or re-run delivery QA

The renderer does **not** require Python or these packages if using the supplied master/timeline. For audio and QA, use Python 3.11+ in a virtual environment with `numpy`, `pocketsphinx` (includes the English alignment model), and `pillow`:

```sh
python studio/point_roberts/mix.py    # vo/*.mp3 + edit.json -> audio_final.mp3, timeline.json, captions.srt
# Run the video renderer above after changing the edit.
python studio/point_roberts/audit.py  # reads the encoded master -> proof sheet, poster, measurements
```

The c. 54 s pacing is set by trimming quiet gaps before pitch-preserving retiming. PocketSphinx aligns the final read to each caption. The mixer generates the stereo pulse and cue-indexed effects, then normalizes in two passes. The video editor consumes **those measured phrase times**, not eight clips of assumed equal duration.

The map extract only needs rebuilding if the geography changes. `studio/point_roberts/prepare_map.py DIRECTORY` takes `roads.shp` / `roads.shx` in that directory, plus `basemap-data-hires==2.0.0`, `pyshp`, `shapely` and `numpy`. Source blob IDs and licenses are in `assets/CREDITS.md`.
