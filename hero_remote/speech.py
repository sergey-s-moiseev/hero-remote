"""Локальный синтез русской речи для игровых диалогов."""
from array import array
from functools import lru_cache
from io import BytesIO
from sys import byteorder
from threading import Lock
from wave import open as wav_open
from xml.sax.saxutils import escape


SAMPLE_RATE = 24_000
# Голос Silero, темп и высота в разметке SSML.
VOICES = {
    "hero_male": ("aidar", "medium", "medium"),
    "hero_female": ("xenia", "medium", "medium"),
    "clerk": ("aidar", "medium", "high"),
    "innkeeper": ("baya", "medium", "low"),
    "caretaker": ("eugene", "slow", "low"),
    "physician": ("baya", "slow", "medium"),
    "guard": ("kseniya", "fast", "low"),
    "guild_registrar": ("aidar", "medium", "medium"),
    "guild_instructor": ("kseniya", "medium", "low"),
    "guild_ranker": ("eugene", "medium", "low"),
    "guild_pet_trainer": ("aidar", "fast", "medium"),
    "blacksmith": ("aidar", "slow", "low"),
    "tavern_server": ("xenia", "medium", "medium"),
    "guild_server": ("aidar", "medium", "low"),
    "ferryman": ("baya", "medium", "low"),
    "quarry_master": ("eugene", "slow", "low"),
    "west_ranger": ("eugene", "medium", "low"),
    "charcoal_burner": ("baya", "medium", "medium"),
    "forest_keeper": ("eugene", "slow", "medium"),
    "east_lookout": ("baya", "fast", "medium"),
    "party_taya": ("xenia", "fast", "high"),
    "party_klim": ("eugene", "slow", "medium"),
    "party_vara": ("baya", "fast", "medium"),
    "party_miron": ("eugene", "medium", "medium"),
    "party_lada": ("kseniya", "fast", "medium"),
}


class SileroSpeech:
    def __init__(self, path):
        import torch
        from torch.package import PackageImporter

        torch.set_num_threads(2)
        self._torch = torch
        self._model = PackageImporter(str(path)).load_pickle("tts_models", "model")
        self._model.to(torch.device("cpu"))
        self._lock = Lock()
        self._cached = lru_cache(maxsize=64)(self._render)

    def synthesize(self, npc, line):
        if not self._lock.acquire(timeout=1):
            raise TimeoutError("Синтезатор занят")
        try:
            return self._cached(VOICES[npc], line)
        finally:
            self._lock.release()

    def _render(self, profile, line):
        speaker, rate, pitch = profile
        markup = f'<speak><prosody rate="{rate}" pitch="{pitch}">{escape(line)}</prosody></speak>'
        with self._torch.inference_mode():
            audio = self._model.apply_tts(ssml_text=markup, speaker=speaker, sample_rate=SAMPLE_RATE)
            samples = audio.mul(32767).round().clamp(-32768, 32767).to(self._torch.int16)
        pcm = array("h", samples.tolist())
        if byteorder != "little":
            pcm.byteswap()
        output = BytesIO()
        with wav_open(output, "wb") as wav:
            wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        return output.getvalue()
