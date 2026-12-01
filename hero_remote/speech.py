"""Локальный синтез русской речи для игровых диалогов.

Русский порт Kokoro-82M (zaakirio/kokoro-ru, OpenRAIL): ONNX-инференс на CPU
без torch. Голос собирается из базовых голосовых пакетов (sveta, masha, dima)
и их смесей; темп задаётся одним скаляром на всю реплику.
"""
from array import array
from functools import lru_cache
from io import BytesIO
import re
from sys import byteorder
from threading import Lock
from typing import NamedTuple
from wave import open as wav_open


SAMPLE_RATE = 24_000
# Стиль голоса выбирается по длине фонемной строки; пакет содержит 510 строк.
MAX_PHONEMES = 510
MODEL_DIR_ENV = "HERO_REMOTE_KOKORO_DIR"


class Voice(NamedTuple):
    # Смесь базовых пакетов: (голос, доля), tempo ~1.0 это нормальная скорость.
    blend: tuple
    speed: float


def _mix(*pairs):
    return tuple((name, weight) for name, weight in pairs if weight)


# Базовые голоса: sveta и masha — женские (общий чекпоинт), dima — мужской.
# Тёмные персонажи строим на dima, звонкие женские на sveta, мягкие на masha;
# промежуточные тембры — смеси пакетов, а не сдвиг высоты готового звука.
VOICES = {
    "hero_male": Voice(_mix(("dima", 1.0)), 0.99),
    "hero_female": Voice(_mix(("sveta", 1.0)), 0.98),
    "clerk": Voice(_mix(("dima", 0.75), ("masha", 0.25)), 1.02),
    "innkeeper": Voice(_mix(("masha", 0.6), ("sveta", 0.4)), 0.93),
    "caretaker": Voice(_mix(("dima", 0.8), ("sveta", 0.2)), 0.88),
    "physician": Voice(_mix(("masha", 0.8), ("sveta", 0.2)), 0.92),
    "guard": Voice(_mix(("sveta", 0.7), ("dima", 0.3)), 1.07),
    "guild_registrar": Voice(_mix(("dima", 0.85), ("masha", 0.15)), 0.97),
    "guild_instructor": Voice(_mix(("masha", 0.7), ("dima", 0.3)), 1.05),
    "guild_ranker": Voice(_mix(("dima", 0.9), ("sveta", 0.1)), 0.94),
    "guild_pet_trainer": Voice(_mix(("dima", 0.65), ("masha", 0.35)), 1.08),
    "blacksmith": Voice(_mix(("dima", 1.0)), 0.95),
    "tavern_server": Voice(_mix(("masha", 0.85), ("sveta", 0.15)), 1.09),
    "guild_server": Voice(_mix(("dima", 0.7), ("sveta", 0.3)), 1.05),
    "ferryman": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.9),
    "quarry_master": Voice(_mix(("dima", 0.75), ("sveta", 0.25)), 0.98),
    "harbor_master": Voice(_mix(("masha", 0.9), ("dima", 0.1)), 0.95),
    "dockworker": Voice(_mix(("dima", 0.95), ("masha", 0.05)), 1.02),
    "west_ranger": Voice(_mix(("dima", 0.7), ("masha", 0.3)), 1.03),
    "charcoal_burner": Voice(_mix(("masha", 0.75), ("sveta", 0.25)), 0.96),
    "forest_keeper": Voice(_mix(("dima", 0.85), ("masha", 0.15)), 0.92),
    "east_lookout": Voice(_mix(("sveta", 0.8), ("dima", 0.2)), 1.02),
    "auctioneer": Voice(_mix(("dima", 0.8), ("sveta", 0.2)), 1.1),
    "arrow_merchant": Voice(_mix(("dima", 0.6), ("masha", 0.4)), 0.99),
    "herbalist": Voice(_mix(("masha", 0.95), ("sveta", 0.05)), 0.94),
    "fishmonger": Voice(_mix(("sveta", 0.75), ("masha", 0.25)), 1.07),
    "potter": Voice(_mix(("dima", 0.7), ("sveta", 0.3)), 0.96),
    "party_taya": Voice(_mix(("sveta", 0.9), ("masha", 0.1)), 1.05),
    "party_klim": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.88),
    "party_vara": Voice(_mix(("masha", 0.8), ("sveta", 0.2)), 1.07),
    "party_miron": Voice(_mix(("dima", 0.95), ("sveta", 0.05)), 0.88),
    "party_lada": Voice(_mix(("sveta", 0.85), ("dima", 0.15)), 1.05),
}

# Темп реплики по типу события: множитель к голосовому tempo.
SCENE_TEMPO = {
    "defeat": 0.94, "adventurer_solo_defeat": 0.94,
    "hospital_treatment": 0.97, "prayer": 0.95,
    "guild_rank": 1.03, "party_formed": 1.02,
    "quest_reward": 0.99, "local_quest_reward": 0.99,
}

_SENTENCE = re.compile(r"[^.!?…]+[.!?…]*\s*")


def clean_line(line):
    # Реплика может быть сгенерирована. Убираем разметку, не меняя слова.
    return " ".join(line.replace("*", "").replace("[", "").replace("]", "").replace("+", " ").split())


def _chunks(text):
    # Длинные реплики делим на предложения: пакет стиля ограничен 510 фонемами.
    parts = [part.strip() for part in _SENTENCE.findall(text) if part.strip()]
    return parts or [text]


class KokoroSpeech:
    def __init__(self, model_dir):
        import json
        from pathlib import Path

        import numpy as np
        import onnxruntime as ort

        from .ru_g2p import RuG2P

        model_dir = Path(model_dir)
        self._np = np
        self._base = ort.InferenceSession(str(model_dir / "onnx" / "model_quantized.onnx"),
                                          providers=["CPUExecutionProvider"])
        self._dima = ort.InferenceSession(str(model_dir / "onnx" / "model_dima_quantized.onnx"),
                                          providers=["CPUExecutionProvider"])
        packs = {}
        for name in ("sveta", "masha", "dima"):
            packs[name] = np.fromfile(model_dir / "voices" / f"{name}.bin",
                                      dtype=np.float32).reshape(510, 256)
        self._packs = packs
        self._g2p = RuG2P(espeak_data=model_dir / "espeak-data",
                          vocab_path=model_dir / "kokoro-config.json")
        vocab = json.loads((model_dir / "config.json").read_text())["vocab"]
        self._vocab_ids = {symbol: index for symbol, index in vocab.items()}
        self._styles = {npc: self._style(voice) for npc, voice in VOICES.items()}
        # dima обучен отдельным чекпоинтом: смеси с его участием идут в его сессию.
        self._dima_voices = {npc for npc, voice in VOICES.items()
                             if any(name == "dima" for name, _ in voice.blend)}
        self._lock = Lock()
        self._cached = lru_cache(maxsize=128)(self._render)

    def _style(self, voice):
        # Средневзвешенная смесь базовых пакетов: один стиль на каждый голос.
        style = sum(self._packs[name] * weight for name, weight in voice.blend)
        return style / sum(weight for _, weight in voice.blend)

    def synthesize(self, npc, line, *, event_kind=None):
        voice = VOICES[npc]
        tempo = voice.speed * SCENE_TEMPO.get(event_kind, 1.0)
        return self._cached(npc, clean_line(line), tempo)

    def _render(self, npc, line, tempo):
        if not self._lock.acquire(timeout=1):
            raise TimeoutError("Синтезатор занят")
        try:
            np = self._np
            pieces = []
            for chunk in _chunks(line):
                ipa, oov = self._g2p(chunk)
                unknown = oov - {",", ".", "!", "?", ":", ";", "-", "—", "…", "(", ")", "«", "»", "\""}
                if unknown:
                    raise ValueError(f"Символы вне словаря модели: {sorted(unknown)}")
                if not ipa.strip():
                    continue
                ids = [self._vocab_ids[c] for c in ipa if c in self._vocab_ids]
                session = self._dima if npc in self._dima_voices else self._base
                style_row = self._styles[npc][min(len(ipa), MAX_PHONEMES) - 1]
                outputs = session.run(["waveform"], {
                    "input_ids": np.array([[0, *ids, 0]], np.int64),
                    "style": style_row[np.newaxis].astype(np.float32),
                    "speed": np.array([tempo], np.float32),
                })
                audio = outputs[0]
                pieces.append(np.asarray(audio, dtype=np.float32).reshape(-1))
            if not pieces:
                raise ValueError("Пустая реплика")
            audio = np.concatenate(pieces)
            # Оставляем исходные окончания слов и выравниваем громкость активной речи.
            active = np.abs(audio[np.abs(audio) >= 0.01])
            if active.size:
                rms = np.sqrt(np.mean(np.square(active)))
                peak = np.max(np.abs(audio)) or 1.0
                gain = min(1.6, max(0.63, 0.12 / rms), 0.82 / peak)
                audio = audio * gain
            samples = np.clip(np.rint(audio * 32767), -32768, 32767).astype("<i2")
        finally:
            self._lock.release()
        pcm = array("h", samples.tolist())
        if byteorder != "little":
            pcm.byteswap()
        output = BytesIO()
        with wav_open(output, "wb") as wav:
            wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
            wav.writeframes(b"\0" * (SAMPLE_RATE * 2 * 60 // 1000) + pcm.tobytes()
                            + b"\0" * (SAMPLE_RATE * 2 * 160 // 1000))
        return output.getvalue()
