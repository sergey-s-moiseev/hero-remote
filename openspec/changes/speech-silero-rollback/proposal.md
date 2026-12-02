# speech-silero-rollback

## Why?

Experiment with the replacement of Silero server synthesis with the Russian port of Kokoro
(`zaakirio/kokoro-ru`, 2026-12-01) gave a noticeably flatter and "robotic"
After a series of corrections (clean voice packets without intersex mixtures)
whole phonemization of the replica, float32-ONNX instead of int8, refusal of RMS compression)
Solution: Reverse to Silero `v5_6_ru` and save the lessons.
experiment.

## What's changing?

The current voice contract is conducted in [narrative-humor](../hero-remote-mvp/specs/narrative-humor/spec.md).

- Synthesis is returned to Silero `v5_6_ru` (local torch packet, 5 announcers).
- Keep the developments not tied to the engine: Opus on the wire (96 kbit / s),
  peak normalization without compression of dynamics, background magnifying glass environment,
  CC0-effect library.
- Replica sampling frequency rises from 24 to 48 kHz (support v5).
