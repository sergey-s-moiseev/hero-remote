import sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hero_remote.speech import VOICES, KokoroSpeech

LINE = "Заявки принимаются у меня. Торопитесь, герой!"
out_dir = Path(__file__).resolve().parents[1] / ".bench/voices/preview"
out_dir.mkdir(parents=True, exist_ok=True)
for old in out_dir.glob("*.wav"):
    old.unlink()

t0 = time.time()
print("init...", flush=True)
speech = KokoroSpeech(Path(__file__).resolve().parents[1] / ".bench/voices/kokoro-ru")
print(f"init done in {time.time()-t0:.1f}s", flush=True)

seen = {}
for npc, voice in VOICES.items():
    key = (voice.blend, voice.speed)
    if key in seen:
        continue
    seen[key] = npc
    name = "+".join(f"{n}{w}" for n, w in voice.blend) + f"_x{voice.speed}__{npc}.wav"
    path = out_dir / name
    t = time.time()
    wav = speech._render(npc, LINE, voice.speed)
    path.write_bytes(wav)
    print(f"[{len(seen)}/{len(set((v.blend, v.speed) for v in VOICES.values()))}] {name} "
          f"{len(wav)//1024}KB {time.time()-t:.1f}s", flush=True)
print("done", flush=True)
