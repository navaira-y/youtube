# Point Roberts · the late-slip cut

**Watch / upload:** `final_short.mp4` · **English captions:** `captions.srt` · **Cover:** `poster.jpg`.

- [Script, timecodes and fact pass](script_and_storyboard.md) · [upload copy](upload_pack.md)
- [20 frames from the encoded master](verification_frames.jpg) · [delivery checks and checksum](verification.md)
- [Approved 12.21-second dry voice test](review/michigan_voice_test.mp3) · [data, font, picture and sound credits](assets/CREDITS.md)
- The old 54.3 s headline-led cut is preserved in Git at `b130e14`. The current cut is 46.5 s; no duplicate master is needed in the directory.

## Screen or reproduce

From the repository root, `PORT=3000 node studio/player_server.mjs` starts a film-first player. The default is Point Roberts; `/?ep=01` is the Michigan reference. The seek beats, download and optional Shorts overlay live under **Download & review**, never in the export.

To render, install the locked studio dependencies once. The maps, fonts, approved takes, illustrations and master are local. Use Node 22+, FFmpeg with libx264/AAC, and ffprobe:

```sh
npm ci --prefix studio
CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
RAYON_NUM_THREADS=1 UV_THREADPOOL_SIZE=1 OMP_NUM_THREADS=1 MALLOC_ARENA_MAX=2 \
  taskset -c "$CPU" nice -n 8 node studio/render_point_roberts_fast.mjs
```

Set `FFMPEG` / `FFPROBE` to executable paths if necessary. A worker pipes one frame at a time to a single-thread encoder. Every four seconds it exits; the segment is checked and renamed atomically. Re-running reuses verified chunks in `$TMPDIR/oddstateout-pr/<input-hash>` (or `PR_CACHE`). The key includes the illustrations, prop artwork code, fonts and aligned edit. The master is replaced only after mux and verification. Neither the cache nor full-resolution proof PNGs belong in Git.

Single still: `node studio/render_point_roberts_fast.mjs --still 16.9 /tmp/duck.png`.

## Voice, mix and audit

The eight **lossless performance stems** in `vo/*.flac` include the approved opening. No model download or voice service is needed to edit or render this cut. `edit.json` names the takes, subtitle groups and intentional gaps *between* takes. The mix resamples but does not speed up, pitch-shift or remove the breaths within a take. The opening two stems concatenate to the exact audition performance before mastering. Foley and a sparse plucked accompaniment are synthesized against the aligned cues.

Optional rebuild tools (Python 3.11+ in a virtual environment with `numpy`, `pocketsphinx` and `pillow`):

```sh
python studio/point_roberts/mix.py    # takes + edit -> audio_final.mp3, timeline.json, captions.srt
# Run the video renderer after any change to the edit.
python studio/point_roberts/audit.py  # decode the MP4; measure A/V, motion and level; export proof frames
```

### Optional: reproduce the fixed voice performances

The chosen opening is a **new performance conditioned on the Michigan dry recording**, not a provider preset found by name. `studio/point_roberts/voice_read.py` records the exact source hash, 16.20 s reference range, tokenizer, seeds, temperature (.58), end-of-sentence rule, joins and edge trims. `prepare` explicitly downloads immutable upstream blobs via `gh api` and verifies the Git hashes and decompressed ONNX hashes. `read` runs offline and writes only to a separate output folder; it never replaces approved takes or saves a speaker embedding. Requires FFmpeg, Node, `numpy==2.4.6`, `onnxruntime==1.32.0`, `brotli==1.2.1` (tested), the reference already in this repo, and the source terms in [CREDITS](assets/CREDITS.md).

```sh
python studio/point_roberts/voice_read.py prepare /tmp/oso-models
# Run serially after other media jobs. --take 01_excuse is optional; otherwise all eight.
taskset -c "$CPU" python studio/point_roberts/voice_read.py read /tmp/oso-models /tmp/oso-takes
```

In the delivery environment, all eight takes were independently regenerated with this recipe and their decoded PCM matched the locked stems byte for byte. Use the delivered FLACs as the reference of record: results from another ONNX Runtime, CPU backend or FFmpeg resampler may differ. For a like-for-like check, compare decoded 24 kHz mono PCM, not encoder tags.

The existing map need not be re-extracted. To change its geography, use `studio/point_roberts/prepare_map.py DIRECTORY` with `roads.shp`, `roads.shx`, `basemap-data-hires==2.0.0`, `pyshp`, `shapely` and `numpy`. Sources and license texts are in `assets/`.
