# Delivery check · Point Roberts

Measured on `final_short.mp4` after the final mux, not inferred from the project settings.

| Check | Result |
|---|---|
| Picture | H.264 High, 1080 × 1920, yuv420p, BT.709 |
| Frame count / cadence | 1,629 decoded frames at 30 fps; frames 0–1628 |
| Video / audio duration | 54.300 s / 54.300 s; both start at zero |
| Sound | AAC stereo, 48 kHz · -15.03 LUFS integrated · -1.78 dBTP |
| Size | 14,848,451 bytes |
| Decode | Entire picture and sound streams decoded with FFmpeg `-xerror` |
| Motion check | No 2.2 s freeze reported in the central picture area (excluding changing subtitles and progress bar) |
| SHA-256 | `3d443c346e56f6d1e620fcf44d74131d44e71feaf155b8fc8539aa39e2c93eb0` |

`verification_frames.jpg` samples 16 decoded frames, including both sides of the loop. `poster.jpg` is decoded frame 95, not a separate generated thumbnail. The silent render chunks are disposable; the delivery audio comes from `audio_final.mp3`.
