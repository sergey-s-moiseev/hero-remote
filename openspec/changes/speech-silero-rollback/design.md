# Postmortem: migration Silero → Kokoro-ru and rollback

## Summary

| | |
|---|---|
| Period | 2026-12-01, one day |
| Outcome | Silero `v5_6_ru` (CC BY-NC) → `zaakirio/kokoro-ru` (OpenRAIL) → → → back to Silero |
| Reason for the rollback | Kokoro-ru's pitch is subjectively "flat, without robot intonation" on all iterations; Silero sounds more natural |
| Loss. | Engineering time and tokens day; Kokoro code remains in git history and `hero_remote/speech.py` as a backup engine |

## What We Did in the Experiment (and What We Leave Behind)

1. **Opus on the** wire (WAV → ogg/opus via imageio-ffmpeg).
   raised 48 → 96 kbit / s: 48 kbit / s on 24 kHz gives an audible “blank”.
2. **Refusal of RMS Volume Compression.** And Silero, and the First Iterations of Kokoro
   aligned active speech on RMS to 0.12 with clamp – this presses the dynamics
   And it makes the pitch even. We're just leaving peak normalization.
   (Peak target ~0.63, gain ≤ 2.0).
3. **Pure voice packets without intersex mixtures.** Kokoro has a mix
   The different checkpoint styles were metallic timbre.
   No, every NPC has its own speaker, pace, height and pauses; the floor is strictly on the speaker.
4. **Target phonemization of replica** instead of cutting sentences.
   It is not directly applicable (it disassembles SSML itself), but the analogue is to save it.
   A single SSML document for the entire replica with `<break>` at pause points.
5. **Frone magnifiers and CC0 effects** - unchanged, the engine does not interfere.

## Why Kokoro-ru lost

- The model submission (additional training on 29.3 h) is objectively poorer: in the repository itself
  The author says, “Timbre is darker than the source recordings.”
  It is deterministic and stress is known weakness (WER on stress set ~22 %).
- ONNX Exports Are Paler Than PyTorch Checkpoints; Int8 Quantization Is Going Out
  Even further (int8 and float32 are not correlated on one text).
- Settings (mixtures, tempo, normalization, filters) did not close the gap
  Silero, and the HPV filter added "pillow sound."

## Rules to avoid repeating

1. **Change TTS engine to start with blind A/B to production line**, not with
   Full Pipeline Rewriting: First, screw a new engine next to and
   I'm going to run the same lines through both.
2. **Do not trust the demo samples of the model without checking your piplin**: samples
   The Kokoro authors were made on pth, and we chased ONNX — the result was dispersed.
3. ** Any signal processing (filters, normalization) should be entered only after
   compare before/after on the same text **, otherwise it is easy to get "blank".
4. **Objective metrics first** RMS/peak levels, spectral profile
   against the author's samples - before giving to the human wiretaps.
5. Sperches and license registry update on the same day as the engine: edits to
   narrative-humor and asset-licences were introduced only with a rollback.

## Technical implications of rollback

- `hero_remote/speech.py`: the main engine is `SileroSpeech` (v5_6_ru, 48 kHz,
  SSML markup with prosody/break, accents "+", accents "*word*"; `KokoroSpeech`
  It remains as an unused backup.
- Silero model - the same file `.bench/voices/v5_6_ru.pt` (bind-mount), torch in the
  The image speech layer is already there (CPU index).
- Image requirements: torch (CPU), imageio-ffmpeg (Opus). RUAccent, misaki,
  Phonemizer, onnxruntime, kokoro – no longer needed in the image.
