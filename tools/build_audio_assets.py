"""Создаёт короткие оригинальные WAV-заготовки из нот и осцилляторов."""
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random
import sys
import wave


RATE = 16000
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "godot" / "assets"
EFFECTS = ROOT / "hero_remote" / "static" / "effects"
TAU = 2 * pi


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


def write(name, seconds, sample, directory=OUTPUT):
    frames = array("h", (int(max(-1, min(1, sample(index / RATE))) * 32767)
                         for index in range(int(seconds * RATE))))
    if sys.byteorder != "little":
        frames.byteswap()
    with wave.open(str(directory / f"{name}.wav"), "wb") as output:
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


def envelope(t, decay, attack=.004):
    return min(1, t / attack) * exp(-t / decay) if t >= 0 else 0


def resonator(t, frequency, decay, partial=2.01, attack=.004):
    phase = TAU * frequency * t
    return envelope(t, decay, attack) * (sin(phase) + .24 * sin(partial * phase))


def motif(t, notes, spacing, decay=.1, partial=2.01):
    return sum(.22 * resonator(t - index * spacing, pitch(note), decay, partial)
               for index, note in enumerate(notes))


def grain(seed, smoothing):
    rng = Random(seed)
    low = 0.

    def sample():
        nonlocal low
        dry = rng.uniform(-1, 1)
        low += (dry - low) * smoothing
        return .25 * dry + .75 * low

    return sample


def effects():
    dirt = grain(481, .11)
    paper = grain(482, .36)
    splinter = grain(483, .43)
    hinge = grain(484, .21)
    liquid = grain(485, .12)
    portal_wind = grain(486, .037)
    forge = grain(487, .25)
    wind = grain(488, .037)
    EFFECTS.mkdir(parents=True, exist_ok=True)
    clips = {
        "steps": (.29, lambda t: dirt() * (.33 * envelope(t, .028) + .24 * envelope(t - .14, .038))
                  + .17 * resonator(t, 86, .028) + .11 * resonator(t - .14, 109, .035)),
        "scroll": (.36, lambda t: .36 * paper() * envelope(t, .074, .035)
                   + .27 * resonator(t - .17, 146, .045, 1.57)),
        "quest": (.52, lambda t: motif(t, (62, 69, 74), .105, .082)),
        "reward": (.79, lambda t: motif(t, (62, 66, 69, 74), .092, .118)
                   + .12 * resonator(t - .36, 1900, .065, 1.63)),
        "coins": (.43, lambda t: sum(.25 * resonator(t - offset, frequency, .043, 1.43)
                                    for offset, frequency in ((0, 1260), (.061, 1685), (.147, 1145)))),
        "loot": (.28, lambda t: .35 * resonator(t, 135, .052, 1.75)
                 + .20 * resonator(t - .055, 396, .045, 1.51)),
        "rare_loot": (.65, lambda t: motif(t, (72, 76, 81), .083, .115, 2.72)
                      + .08 * resonator(t - .19, 1710, .104, 1.61)),
        "equip": (.32, lambda t: .27 * resonator(t, 447, .058, 2.64)
                  + .17 * resonator(t - .073, 1020, .036, 1.48)),
        "break": (.30, lambda t: .67 * splinter() * (envelope(t, .038) + .48 * envelope(t - .078, .039))
                  + .16 * resonator(t, 130, .052, 1.51)),
        "chest": (.56, lambda t: .24 * resonator(t, 167, .054, 1.61)
                  + .16 * hinge() * envelope(t - .075, .114, .065)
                  + .25 * resonator(t - .25, 104, .10, 2.45)
                  + .10 * resonator(t - .30, 823, .035, 1.74)),
        "potion": (.55, lambda t: .23 * resonator(t, 251, .023, 3.17)
                   + .17 * liquid() * envelope(t - .09, .105, .045)
                   + .13 * sum(resonator(t - offset, frequency, .035)
                               for offset, frequency in ((.11, 350), (.18, 278), (.25, 385)))),
        "encounter": (.43, lambda t: .38 * resonator(t, 87, .11, 1.54)
                      + .23 * resonator(t - .09, 119, .092, 1.49)),
        "victory": (.74, lambda t: motif(t, (55, 62, 67, 71), .095, .11)
                    + .11 * resonator(t - .285, pitch(59), .126)),
        "defeat": (.74, lambda t: motif(t, (55, 52, 47), .152, .125, 1.50)),
        "portal": (.78, lambda t: .34 * portal_wind() * envelope(t, .25, .16)
                    + .29 * sin(TAU * (137 * t - 35 * t * t)) * envelope(t, .27, .14)
                    + .16 * resonator(t - .23, 268, .19, 1.49)),
        "bless": (.66, lambda t: motif(t, (67, 74, 79), .071, .123, 2.35)
                   + .11 * resonator(t, 392, .21, 2.99, .041)),
        "curse": (.55, lambda t: .20 * resonator(t, 142, .14, 2.28, .041)
                   + .21 * resonator(t - .12, 112, .14, 1.88, .03)),
        "wind": (.51, lambda t: .66 * wind() * envelope(t, .146, .075)
                  + .075 * resonator(t, 440, .13, 2.12, .07)),
        "forge": (.42, lambda t: .29 * forge() * (envelope(t, .023) + envelope(t - .15, .024))
                   + .30 * resonator(t, 670, .073, 1.61) + .24 * resonator(t - .15, 795, .063, 1.78)),
        "prayer": (.67, lambda t: .22 * resonator(t, 293, .15, 2.72, .017)
                    + .11 * resonator(t - .13, 439, .20, 2.39, .016)),
    }
    for name, (duration, sample) in clips.items():
        write(name, duration, lambda t: sample(t) * min(1, (duration - t) / .016), EFFECTS)


def main():
    random = Random(5223)
    write("tavern_loop", len(TUNE) * STEP, tavern)
    write("hit", .20, lambda t: .34 * (sin(TAU * (144 * t - 150 * t * t))
                                      + .37 * random.uniform(-1, 1)) * exp(-29 * t) * min(1, t * 250))
    write("heal", .38, lambda t: .12 * (sin(TAU * 440 * t) + sin(TAU * 659 * t))
          * sin(pi * t / .38) ** 2)
    write("lightning", .30, lambda t: .31 * (random.uniform(-1, 1) + .50 * sin(TAU * 78 * t))
          * exp(-16 * t) * min(1, 290 * t))
    effects()


if __name__ == "__main__":
    main()
