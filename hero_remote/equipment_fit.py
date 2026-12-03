"""Saved placement corrections for worn equipment: the fitting room's output, kept in the repository."""
import hashlib
import json
import math
import os
import re
import tempfile
import threading
from pathlib import Path

from .actor_appearance import STREET_LOOKS, TOWN_LOOKS
from .equipment import (CATALOG, FAMILIES, FAMILIES_BY_SLOT, RECIPE_BASES, RECIPE_CATALOG,
                        RECIPE_PAIRS, RECIPE_TIERS, item_id, recipe_id)
from .inventory import GEAR, ITEM_NAMES

FIT_VERSION = 1
OFFSET_LIMIT = 1.0
ANGLE_LIMIT = 180.0
SCALE_LIMITS = (0.2, 5.0)
BODY_LIMITS = (0.5, 2.0)
LIMBS = ("upper_arm", "forearm", "thigh", "shin")
LEVELS = 5
PROP_NAMES = {"basket": "Корзина", "herbs": "Пучок трав"}
ITEM_KEY = re.compile(r"(male|female)/(main_hand|off_hand|accessory|head|back)/([a-z_]+)(?:/([a-z_]+))?(/stowed)?")
GARMENT_KEY = re.compile(r"(male|female)/[0-2]/outfit/[a-z_]+")
GRIP_KEY = re.compile(r"(male|female)/hand\.[RL]")
BODY_KEY = re.compile(r"(male|female)/body")
PRECISION = {"offset": 4, "rotate": 2, "scale": 3}
_LOCK = threading.Lock()


class FitReadOnly(Exception):
    """This stand cannot write the fit file."""


class FitStale(Exception):
    """The file changed since the page loaded it."""


def fit_path():
    return Path(os.environ.get("HERO_REMOTE_FIT_FILE") or Path(__file__).with_name("equipment_fit.json"))


def writable(path=None):
    # The file is replaced through a temporary sibling, so the directory is what gets written.
    path = Path(path) if path else fit_path()
    return os.access(path.parent, os.W_OK)


def revision(path=None):
    """Identify the file's current content so a stale tab cannot overwrite a newer one."""
    path = Path(path) if path else fit_path()
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.is_file() else ""


def empty():
    return {"version": FIT_VERSION, "entries": {}}


def load(path=None):
    """Return the saved corrections; a missing file means there are none."""
    path = Path(path) if path else fit_path()
    if not path.is_file():
        return empty()
    return normalize(json.loads(path.read_text(encoding="utf-8")))


def save(document, expected_revision, path=None):
    """Validate the corrections, drop unchanged targets and write the file atomically."""
    document = normalize(document)
    path = Path(path) if path else fit_path()
    with _LOCK:
        if not writable(path):
            raise FitReadOnly("Файл посадки на этом стенде доступен только для чтения. "
                              "Скачайте JSON и добавьте его в репозиторий.")
        if revision(path) != expected_revision:
            raise FitStale("Файл посадки изменился с момента загрузки. Обновите страницу.")
        descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(document, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.write("\n")
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
    return document


def normalize(document):
    """Return the document without identity entries; raise ValueError on anything malformed."""
    if not isinstance(document, dict) or type(document.get("version")) is not int \
            or document["version"] != FIT_VERSION or not isinstance(document.get("entries"), dict):
        raise ValueError(f"Документ посадки — объект с version = {FIT_VERSION} и словарём entries")
    entries = {}
    for key, entry in document["entries"].items():
        if not isinstance(key, str):
            raise ValueError("Ключ посадки — строка")
        if ITEM_KEY.fullmatch(key) or GARMENT_KEY.fullmatch(key):
            if key.endswith("/stowed") and "/off_hand/" not in key:
                raise ValueError(f"«{key}»: за спиной может лежать только предмет второй руки")
            corrected = _correction(key, entry)
        elif GRIP_KEY.fullmatch(key):
            corrected = _correction(key, entry, scaled=False)
        elif BODY_KEY.fullmatch(key):
            corrected = _proportions(key, entry)
        else:
            raise ValueError(f"«{key}»: неизвестный ключ посадки")
        if corrected:
            entries[key] = corrected
    return {"version": FIT_VERSION, "entries": entries}


def catalog():
    """Recipe pairs by base, plus the items and props with existing fitting keys."""
    slots = {slot: [] for slot in (*FAMILIES_BY_SLOT, "head", "back")}
    bases = {slot: {} for slot in slots}
    for pair in RECIPE_PAIRS.values():
        base, conversion = pair["base"], pair["conversion"]
        items = []
        for level in ([5] if pair.get("set") else sorted(RECIPE_TIERS)):
            key = recipe_id(base, conversion, "guild" if pair.get("set") else "smith", level)
            recipe = RECIPE_CATALOG[key]
            items.append({"id": key, "name": recipe.name, "level": level, "visual": recipe.visual()})
        label = RECIPE_BASES[base]["name"]
        group = bases[recipe.slot].setdefault(base, {
            "id": f"recipe_{base}", "name": label[:1].upper() + label[1:],
            "shape": base, "recipes": True, "items": [],
        })
        group["items"].extend(items)
    for slot, groups in bases.items():
        slots[slot].extend(sorted(groups.values(), key=lambda group: (group["name"], group["id"])))
    for slot, families in FAMILIES_BY_SLOT.items():
        for family_id in families:
            family = FAMILIES[family_id]
            slots[slot].append({"id": family_id, "name": family.name, "shape": family.shape, "legacy": True,
                                "items": [{"id": item_id(family_id, level, 0), "level": level,
                                           "visual": CATALOG[item_id(family_id, level, 0)].visual()}
                                          for level in range(1, LEVELS + 1)]})
    for gear_id, slot in GEAR.items():
        # Starter gear carries no visual: the client knows its look.
        if gear_id not in CATALOG and gear_id not in RECIPE_CATALOG:
            slots[slot].append({"id": gear_id, "name": ITEM_NAMES[gear_id],
                                "items": [{"id": gear_id, "level": 1, "visual": None}]})
    props = {}
    for look in (*TOWN_LOOKS.values(), *STREET_LOOKS.values()):
        if look.hand:
            slot, shape, color, accent, scale = look.hand
            props.setdefault((slot, shape), {"shape": shape, "color": color, "accent": accent,
                                             "level": 1, "scale": scale})
    for (slot, shape), visual in sorted(props.items()):
        name = PROP_NAMES.get(shape) or next((family.name for family in FAMILIES.values()
                                              if family.slot == slot and family.shape == shape), shape)
        slots[slot].append({"id": f"npc_{shape}", "name": name, "shape": shape,
                            "items": [{"id": f"npc_{shape}", "level": 1, "visual": visual}]})
    return slots


def _correction(key, entry, scaled=True):
    allowed = {"offset", "rotate"} | ({"scale"} if scaled else set())
    if not isinstance(entry, dict) or set(entry) - allowed:
        raise ValueError(f"«{key}»: запись — словарь с полями {', '.join(sorted(allowed))}")
    corrected = {name: _numbers(key, entry, name, -limit, limit)
                 for name, limit in (("offset", OFFSET_LIMIT), ("rotate", ANGLE_LIMIT))}
    if scaled:
        corrected["scale"] = _numbers(key, entry, "scale", *SCALE_LIMITS, default=1.0)
    return corrected if any(value not in ([0.0] * 3, [1.0] * 3) for value in corrected.values()) else None


def _proportions(key, entry):
    if not isinstance(entry, dict) or set(entry) - {"size", "torso", *LIMBS}:
        raise ValueError(f"«{key}»: запись — словарь с полями size, torso, {', '.join(LIMBS)}")
    size = entry.get("size", 1.0)
    if type(size) not in (int, float) or not math.isfinite(size) or not BODY_LIMITS[0] <= size <= BODY_LIMITS[1]:
        raise ValueError(f"«{key}»: size — число от {BODY_LIMITS[0]} до {BODY_LIMITS[1]}")
    corrected = {"size": round(float(size), 3)}
    for name in ("torso", *LIMBS):
        corrected[name] = _numbers(key, entry, name, *BODY_LIMITS, default=1.0, count=2)
    pairs = ("torso", *LIMBS)
    unchanged = corrected["size"] == 1.0 and all(corrected[name] == [1.0, 1.0] for name in pairs)
    return None if unchanged else corrected


def _numbers(key, entry, name, low, high, default=0.0, count=3):
    value = entry.get(name, [default] * count)
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"«{key}»: {name} — {count} числа")
    numbers = []
    for item in value:
        if type(item) not in (int, float) or not math.isfinite(item) or not low <= item <= high:
            raise ValueError(f"«{key}»: {name} — числа от {low} до {high}")
        numbers.append(round(float(item), PRECISION.get(name, 3)))
    return numbers
