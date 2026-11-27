"""Создаёт короткие оригинальные WAV-заготовки из нот и осцилляторов."""
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random
import sys
import wave


RATE = 16000
OUTPUT = Path(__file__).resolve().parents[1] / "godot" / "assets"
TAU = 2 * pi


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


def write(name, seconds, sample):
    frames = array("h", (int(max(-1, min(1, sample(index / RATE))) * 32767)
                         for index in range(int(seconds * RATE))))
    if sys.byteorder != "little":
        frames.byteswap()
    with wave.open(str(OUTPUT / f"{name}.wav"), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        output.writeframes(frames.tobytes())


TUNE = (62, 65, 69, 65, 64, 67, 70, 67, 65, 69, 72, 69, 64, 67, 69, 60)
BASS = (38, 43, 41, 45)
STEP = 0.4


def tavern(t):
    slot = int(t / STEP)
    offset = t % STEP
    bass_offset = t % (4 * STEP)
    pluck = sin(TAU * pitch(TUNE[slot]) * offset) + .25 * sin(2 * TAU * pitch(TUNE[slot]) * offset)
    bass = sin(TAU * pitch(BASS[slot // 4]) * bass_offset)
    fade = min(1, offset * 220, (STEP - offset) * 80)
    bass_fade = min(1, bass_offset * 80, (4 * STEP - bass_offset) * 40)
    return 0.10 * pluck * exp(-offset * 12) * fade + .07 * bass * exp(-bass_offset * 4) * bass_fade


def main():
    random = Random(5223)
    write("tavern_loop", len(TUNE) * STEP, tavern)
    write("hit", .20, lambda t: .34 * (sin(TAU * (144 * t - 150 * t * t))
                                      + .37 * random.uniform(-1, 1)) * exp(-29 * t) * min(1, t * 250))
    write("heal", .38, lambda t: .12 * (sin(TAU * 440 * t) + sin(TAU * 659 * t))
          * sin(pi * t / .38) ** 2)
    write("lightning", .30, lambda t: .31 * (random.uniform(-1, 1) + .50 * sin(TAU * 78 * t))
          * exp(-16 * t) * min(1, 290 * t))


if __name__ == "__main__":
    main()
