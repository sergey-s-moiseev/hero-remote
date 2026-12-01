"""Локальный синтез русской речи для игровых диалогов.

Русский порт Kokoro-82M (zaakirio/kokoro-ru, OpenRAIL): ONNX-инференс на CPU
без torch. Каждый NPC говорит одним из базовых голосов (sveta, masha — женские,
dima — мужской) с индивидуальным темпом; смешивание пакетов разных полов даёт
металлический тембр, поэтому женские профили — чистые sveta/masha без смесей, Готовая реплика
кодируется в Opus: клиент декодирует его браузерным AudioContext.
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


# Базовые голоса: sveta и masha — женские, dima — мужской (второго мужского
# пакета нет). Пол строго по пакетам: женские профили — чистые sveta/masha
# (смеси sveta+masha звучат неестественно), мужские — на dima с мягкими
# подмесями. Различия персонажей дают темп и доля подмеси: лёгкая подмесь
# молодит тембр, чистый пакет с медленным темпом — возраст и вес.
VOICES = {
    "hero_male": Voice(_mix(("dima", 1.0)), 0.99),
    "hero_female": Voice(_mix(("sveta", 1.0)), 0.98),
    "clerk": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 1.02),
    "innkeeper": Voice(_mix(("masha", 1.0)), 0.93),
    "caretaker": Voice(_mix(("dima", 1.0)), 0.85),
    "physician": Voice(_mix(("sveta", 1.0)), 0.92),
    "guard": Voice(_mix(("sveta", 1.0)), 1.07),
    "guild_registrar": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.97),
    "guild_instructor": Voice(_mix(("masha", 1.0)), 1.05),
    "guild_ranker": Voice(_mix(("dima", 1.0)), 0.9),
    "guild_pet_trainer": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 1.08),
    "blacksmith": Voice(_mix(("dima", 1.0)), 0.93),
    "tavern_server": Voice(_mix(("masha", 1.0)), 1.09),
    "guild_server": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 1.05),
    "ferryman": Voice(_mix(("dima", 1.0)), 0.87),
    "quarry_master": Voice(_mix(("dima", 1.0)), 0.98),
    "harbor_master": Voice(_mix(("masha", 1.0)), 0.95),
    "dockworker": Voice(_mix(("dima", 0.85), ("masha", 0.15)), 1.02),
    "west_ranger": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 1.03),
    "charcoal_burner": Voice(_mix(("masha", 1.0)), 0.96),
    "forest_keeper": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.92),
    "east_lookout": Voice(_mix(("sveta", 1.0)), 1.02),
    "auctioneer": Voice(_mix(("dima", 0.85), ("masha", 0.15)), 1.1),
    "arrow_merchant": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.99),
    "herbalist": Voice(_mix(("sveta", 1.0)), 0.94),
    "fishmonger": Voice(_mix(("masha", 1.0)), 1.07),
    "potter": Voice(_mix(("dima", 0.9), ("masha", 0.1)), 0.96),
    "party_taya": Voice(_mix(("sveta", 1.0)), 1.06),
    "party_klim": Voice(_mix(("dima", 0.85), ("masha", 0.15)), 0.95),
    "party_vara": Voice(_mix(("masha", 1.0)), 1.08),
    "party_miron": Voice(_mix(("dima", 1.0)), 0.82),
    "party_lada": Voice(_mix(("sveta", 1.0)), 1.05),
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


def _segments(g2p, line):
    # Целиком реплика звучит естественнее: делим её только когда фонемная
    # строка не влезает в пакет стиля (510 фонем).
    ipa, oov = g2p(line)
    if len(ipa) <= MAX_PHONEMES:
        return [(ipa, oov)]
    parts = [part.strip() for part in _SENTENCE.findall(line) if part.strip()] or [line]
    segments = []
    for part in parts:
        part_ipa, part_oov = g2p(part)
        if len(part_ipa) > MAX_PHONEMES:
            raise ValueError("Слишком длинное предложение для синтеза")
        segments.append((part_ipa, part_oov))
    return segments


class _TorchKokoro:
    """Референсный стек автора: kokoro.KModel + PyTorch-чекпоинты.

    ONNX-экспорты этой модели звучат заметно бледнее pth — держим torch
    основным путём, ONNX остаётся запасным вариантом без torch в окружении.
    """

    def __init__(self, model_dir, *, dima):
        import torch
        from kokoro import KModel

        self._torch = torch
        name = "kokoro-ru-v2-dima.pth" if dima else "kokoro-ru-v2-base.pth"
        path = model_dir / name
        if not path.is_file():
            from huggingface_hub import hf_hub_download
            path = hf_hub_download("zaakirio/kokoro-ru", name)
        self._model = KModel(repo_id="zaakirio/kokoro-ru", model=str(path)).eval()

    def render(self, ipa, style_row, tempo):
        style = self._torch.from_numpy(style_row.reshape(1, 256))
        with self._torch.no_grad():
            output = self._model(ipa, style, tempo, return_output=True)
        return output.audio.cpu().numpy().reshape(-1)


class _OnnxKokoro:
    def __init__(self, model_dir, *, dima):
        import numpy as np
        import onnxruntime as ort

        # int8-квантованные экспорты портят просодию; float32 предпочтительнее.
        names = ("model_dima.onnx", "model_dima_quantized.onnx") if dima \
            else ("model.onnx", "model_quantized.onnx")
        for name in names:
            path = model_dir / "onnx" / name
            if path.is_file():
                self._session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
                break
        else:
            raise FileNotFoundError(names[0])
        self._np = np
        self._dima = dima
        self._vocab_ids = None

    def prepare_vocab(self, vocab):
        self._vocab_ids = {symbol: index for symbol, index in vocab.items()}

    def render(self, ipa, style_row, tempo):
        ids = [self._vocab_ids[c] for c in ipa if c in self._vocab_ids]
        np = self._np
        outputs = self._session.run(["waveform"], {
            "input_ids": np.array([[0, *ids, 0]], np.int64),
            "style": style_row[np.newaxis].astype(np.float32),
            "speed": np.array([tempo], np.float32),
        })
        return np.asarray(outputs[0], dtype=np.float32).reshape(-1)


class KokoroSpeech:
    def __init__(self, model_dir):
        import json
        from pathlib import Path

        import numpy as np

        from .ru_g2p import RuG2P

        model_dir = Path(model_dir)
        self._np = np
        packs = {}
        for name in ("sveta", "masha", "dima"):
            packs[name] = np.fromfile(model_dir / "voices" / f"{name}.bin",
                                      dtype=np.float32).reshape(510, 256)
        self._packs = packs
        self._g2p = RuG2P(espeak_data=model_dir / "espeak-data",
                          vocab_path=model_dir / "kokoro-config.json")
        vocab = json.loads((model_dir / "config.json").read_text())["vocab"]
        try:
            self._base = _TorchKokoro(model_dir, dima=False)
            self._dima = _TorchKokoro(model_dir, dima=True)
        except ImportError:
            self._base = _OnnxKokoro(model_dir, dima=False)
            self._base.prepare_vocab(vocab)
            self._dima = _OnnxKokoro(model_dir, dima=True)
            self._dima.prepare_vocab(vocab)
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
            for ipa, oov in _segments(self._g2p, line):
                unknown = oov - {",", ".", "!", "?", ":", ";", "-", "—", "…", "(", ")", "«", "»", "\""}
                if unknown:
                    raise ValueError(f"Символы вне словаря модели: {sorted(unknown)}")
                if not ipa.strip():
                    continue
                engine = self._dima if npc in self._dima_voices else self._base
                style_row = self._styles[npc][min(len(ipa), MAX_PHONEMES) - 1]
                pieces.append(engine.render(ipa, style_row, tempo))
            if not pieces:
                raise ValueError("Пустая реплика")
            audio = np.concatenate(pieces)
            # Только пиковая нормализация: RMS-сжатие выравнивает динамику
            # и делает подачу «роботизированной».
            peak = float(np.max(np.abs(audio))) or 1.0
            audio = audio * min(2.0, 0.63 / peak)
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
        return self._opus(output.getvalue()) or output.getvalue()

    @staticmethod
    def _opus(wav_bytes):
        # Opus в ogg: в 10–15 раз меньше WAV на проводе, браузер декодирует сам.
        # Без кодировщика в образе отдаём WAV, клиенту всё равно.
        try:
            import subprocess
            from imageio_ffmpeg import get_ffmpeg_exe
            result = subprocess.run(
                [get_ffmpeg_exe(), "-v", "error", "-i", "pipe:0", "-f", "ogg",
                 "-c:a", "libopus", "-b:a", "96k", "pipe:1"],
                input=wav_bytes, capture_output=True, check=True)
            return result.stdout or None
        except Exception:
            return None
