"""Локальный синтез русской речи для игровых диалогов.

Silero v5_6_ru (torch-пакет, CC BY-NC-SA 4.0) — пять дикторов, SSML-разметка,
48 кГц. Профиль каждого NPC задаёт диктора, темп, высоту и паузы; пол строго
по диктору. Ударения — знаком «+» перед ударной гласной, эмфаза —
«**слово**». Готовая реплика кодируется в Opus (96 кбит/с): клиент
декодирует его браузерным AudioContext.
"""
from array import array
from functools import lru_cache
from io import BytesIO
import re
from sys import byteorder
from threading import Lock
from typing import NamedTuple
from wave import open as wav_open
from xml.sax.saxutils import escape


SAMPLE_RATE = 48_000


class Voice(NamedTuple):
    speaker: str
    rate: int
    pitch: int
    pause_ms: int


# Режиссура по роли и выражению портрета. Темп и паузы различают персонажей
# с одним и тем же диктором, а высота остаётся близка к естественной.
VOICES = {
    "hero_male": Voice("aidar", 98, 0, 220),
    "hero_female": Voice("xenia", 97, 0, 220),
    "clerk": Voice("aidar", 95, 7, 315),
    "innkeeper": Voice("baya", 98, -4, 245),
    "caretaker": Voice("eugene", 89, -6, 350),
    "physician": Voice("xenia", 93, -3, 275),
    "guard": Voice("kseniya", 105, -7, 175),
    "guild_registrar": Voice("eugene", 96, 2, 310),
    "guild_instructor": Voice("kseniya", 101, 3, 215),
    "guild_ranker": Voice("eugene", 94, -10, 335),
    "guild_pet_trainer": Voice("aidar", 106, 6, 200),
    "blacksmith": Voice("eugene", 96, -9, 210),
    "tavern_server": Voice("xenia", 105, 5, 195),
    "guild_server": Voice("aidar", 99, -4, 260),
    "ferryman": Voice("baya", 95, -8, 265),
    "quarry_master": Voice("aidar", 96, -6, 200),
    "harbor_master": Voice("kseniya", 94, 1, 305),
    "dockworker": Voice("aidar", 103, -9, 175),
    "west_ranger": Voice("eugene", 103, 1, 160),
    "charcoal_burner": Voice("baya", 95, 1, 275),
    "forest_keeper": Voice("eugene", 90, 4, 330),
    "east_lookout": Voice("kseniya", 107, 6, 165),
    "auctioneer": Voice("aidar", 110, 4, 180),
    "arrow_merchant": Voice("aidar", 98, 0, 175),
    "herbalist": Voice("xenia", 91, 2, 300),
    "fishmonger": Voice("baya", 106, 5, 185),
    "potter": Voice("eugene", 93, -2, 255),
    "party_taya": Voice("xenia", 106, 8, 185),
    "party_klim": Voice("eugene", 92, 0, 305),
    "party_vara": Voice("baya", 103, 1, 175),
    "party_miron": Voice("aidar", 90, -7, 285),
    "party_lada": Voice("kseniya", 101, 0, 205),
    "party_neveya": Voice("xenia", 92, 0, 285),
    "party_velmir": Voice("aidar", 106, 5, 190),
    "party_zlata": Voice("baya", 96, -4, 250),
}

# Имена с прописной буквы отделены от обычных слов: Лука и лука, Мира и мира.
NAME_STRESSES = re.compile(
    r"\b(Савв|Агат|Лук(?=[ауеио])|Домн|Ульян|Ярин|Ермола|Пахом|Тимон|Ефим|Ратмир|Мирон|Мир|Нел|Вал|Та|Вар|Лад|Марф|Степан)"
    r"(?:а|у|е|и|я|ю|ой|ою|ы|й|ем|ом|ям|ями|ях)?\b"
)
NAME_VOWELS = {
    "Савв": 1, "Агат": 2, "Лук": 3, "Домн": 1, "Ульян": 3, "Ярин": 2, "Ермола": 5,
    "Пахом": 3, "Тимон": 3, "Ефим": 2, "Ратмир": 4, "Мирон": 3, "Мир": 1,
    "Нел": 1, "Вал": 1, "Та": 1, "Вар": 1, "Лад": 1, "Марф": 1, "Степан": 4,
}
PRONUNCIATION = tuple((re.compile(pattern, re.IGNORECASE), replacement) for pattern, replacement in (
    (r"\b(Г)(орн\w+ Затв)(ор\w*)\b", r"\1+\2+\3"),
    (r"\b(пр)(ан(?:а|ы|у|е|ой))\b", r"\1+\2"),
    (r"\b(т)(абел(?:ь|я|ю|ем|е|и|ей|ям|ями|ях))\b", r"\1+\2"),
    (r"\b(в)(едомост\w*)\b", r"\1+\2"),
    (r"\b(заперт[аоы]? на зам)(ок)\b", r"\1+\2"),
    (r"\b(з)(амок на холме)\b", r"\1+\2"),
))
YO_WORDS = re.compile(r"\b(отч)(е)(?=т(?:а|у|е|ом|ы|ов|ам|ами|ах|ный|ная|ное|ные)?\b)"
                      r"|\b(Сем)(е)(?=н(?:у|ом|е)?\b)")

# Точка входа для разметки авторских реплик. Значения задают паузу перед фрагментом
# и одно слово, на которое падает логическое ударение в этом фрагменте.
DELIVERY = {
    "опасность окончательная": "окончательная",
    "Заявки принимаются у меня": "меня",
    "Трудную часть делайте сами": "сами",
    "Подвиг можете оставить себе": "себе",
    "Это у нас считается объятием": "объятием",
    "Мне останется сделать удивлённое лицо": "удивлённое",
    "Теперь те же ошибки можно делать официально": "официально",
    "Противники уведомлены не будут": "уведомлены",
    "Героический вид можно добавить потом": "потом",
    "Третья ступенька и без вас всё расскажет": "расскажет",
    "В дальнем углу опять подслушивают": "подслушивают",
    "Это почти доверие": "почти",
    "и никто не выдаст талон": "талон",
    "Больше у нас на кухне никто характер не показывает": "характер",
    "По сапогам и так видно": "сапогам",
    "Письма с жалобами прошу взвешивать по ней же": "жалобами",
    "У меня сегодня мелочь слипается": "слипается",
}

SCENE_PROSODY = {
    "defeat": (-13, -10), "adventurer_solo_defeat": (-13, -10),
    "hospital_treatment": (-7, 3), "prayer": (-10, -7),
    "guild_rank": (9, 13), "party_formed": (10, 8),
    "quest_reward": (5, 8), "local_quest_reward": (5, 8),
    "tavern_chat": (7, 10), "tavern_drink": (4, 9), "guild_chat": (7, 7),
    "room_ready": (-5, 6), "tavern_full": (-9, -6),
    "victory": (13, 10), "adventurer_solo_accepted": (5, 4),
    "hire_declined": (-8, -6), "storm_warning": (12, -6),
    "question": (-3, 7), "exclamation": (10, 9),
}
SCENE_PAUSES = {
    "defeat": 130, "adventurer_solo_defeat": 130, "prayer": 110, "tavern_full": 85, "hospital_treatment": 65,
    "room_ready": 50, "hire_declined": 75, "guild_rank": 45, "party_formed": -35,
    "guild_chat": -40, "tavern_chat": -55, "storm_warning": -65, "victory": -60,
}


def _mark_stress(line):
    # Сохраняем регистр и формы слов, добавляя только подсказки синтезатору.
    def name(match):
        word = match[0]
        index = NAME_VOWELS[match[1]]
        return f"{word[:index]}+{word[index:]}"

    line = NAME_STRESSES.sub(name, line)
    for pattern, replacement in PRONUNCIATION:
        line = pattern.sub(replacement, line)
    return YO_WORDS.sub(lambda match: f"{match[1] or match[3]}ё", line)


def speech_markup(voice, line, event_kind=None):
    # Реплика может быть сгенерирована. Управляющая разметка добавляется только здесь.
    line = " ".join(line.replace("*", "").replace("[", "").replace("]", "").replace("+", " плюс ").split())
    lead, suffix, focus = "", line, None
    for fragment, word in DELIVERY.items():
        start = line.casefold().find(fragment.casefold())
        if start == 0 or (start > 0 and line[start - 1] in " ,.!?;:—–"):
            lead, suffix, focus = line[:start].rstrip(), line[start:], word
            break
    if focus:
        # Эмфаза в v5 — двойные звёздочки: Silero замедляет слово и делает
        # паузу перед ним (громкость почти не влияет на выделение).
        suffix = re.sub(rf"\b{re.escape(focus)}\b", lambda m: f"**{m[0]}**", suffix,
                        count=1, flags=re.IGNORECASE)
    # <s> между частями навязывает минимум 300 мс. Явные паузы дают
    # диктору свой ритм, а пробелы между частями нужны анализатору интонации.
    parts = [part for chunk in (lead, suffix) if chunk
             for part in re.split(r"(?:(?<=[.!?…;:])|(?<= [—–])) (?=\S)", chunk)]
    tone = event_kind if event_kind in SCENE_PROSODY else (
        "question" if line.endswith("?") else "exclamation" if line.endswith("!") else None)
    pause = f'<break time="{max(95, voice.pause_ms + SCENE_PAUSES.get(tone, 0))}ms"/> '
    text = pause.join(escape(_mark_stress(part)) for part in parts)
    rate_offset, pitch_offset = SCENE_PROSODY.get(tone, (0, 0))
    return (f'<speak><prosody rate="{voice.rate + rate_offset}%" pitch="{voice.pitch + pitch_offset:+d}%">'
            f'<s>{text}</s></prosody></speak>')


class SileroSpeech:
    def __init__(self, path):
        import torch
        from torch.package import PackageImporter

        torch.set_num_threads(2)
        self._torch = torch
        self._model = PackageImporter(str(path)).load_pickle("tts_models", "model")
        self._model.to(torch.device("cpu"))
        self._lock = Lock()
        self._cached = lru_cache(maxsize=128)(self._render)

    def synthesize(self, npc, line, *, event_kind=None):
        voice = VOICES[npc]
        return self._cached(voice.speaker, speech_markup(voice, line, event_kind))

    def _render(self, speaker, markup):
        if not self._lock.acquire(timeout=1):
            raise TimeoutError("Синтезатор занят")
        try:
            with self._torch.inference_mode():
                audio = self._model.apply_tts(ssml_text=markup, speaker=speaker,
                                              sample_rate=SAMPLE_RATE, intensity=2)
                # Только пиковая нормализация: RMS-сжатие выравнивает динамику
                # подачи и делает речь «ровной», как у робота.
                peak = audio.abs().max().item() or 1.0
                audio = audio * min(2.0, 0.63 / peak)
                samples = audio.mul(32767).round().clamp(-32768, 32767).to(self._torch.int16)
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
        return _opus(output.getvalue()) or output.getvalue()


def _opus(wav_bytes):
    # Opus в ogg: примерно в 10 раз меньше WAV на проводе, браузер декодирует сам.
    # Без кодировщика в окружении отдаём WAV, клиенту всё равно.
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
