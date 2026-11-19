# Delivery check · Point Roberts

Measured on `final_short.mp4` after the final mux, not inferred from the project settings.

| Check | Result |
|---|---|
| Picture | H.264 High, 1080 × 1920, yuv420p, BT.709 |
| Frame count / cadence | 1,395 decoded frames at 30 fps; frames 0–1394 |
| Video / audio duration | 46.500 s / 46.500 s; both start at zero |
| Sound | AAC stereo, 48 kHz · -15.60 LUFS integrated · -1.80 dBTP |
| Size | 27,552,363 bytes |
| Decode | Entire picture and sound streams decoded with FFmpeg `-xerror` |
| Motion check | No 2.2 s freeze reported in the acting/map region, without counting the captions |
| Performance identity / sync | Approved review vs. first two dry takes: 0.997 normalized waveform similarity at zero lag; lowest of eight dry-take vs. muxed-mix comparisons: 0.972 |
| Loop seam | First/last desk crop: 0.59 mean absolute luma levels apart (8-bit); last→first audio sample step: 0.00000 of full scale |
| SHA-256 | `a309443df36241b351df840a005cc63afa48c0f553168aa370656deebd2f94b8` |

`verification_frames.jpg` samples 20 decoded frames, including both sides of the loop. `poster.jpg` is decoded frame 29, not a separate generated thumbnail. The silent render chunks are disposable; the delivery audio comes from `audio_final.mp3`.
