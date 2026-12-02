#!/usr/bin/env python3
"""Структурная и редакторская проверка текстов конструктора вещей."""

import argparse
from collections import Counter
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT / "openspec/changes/gear-constructor"
sys.path.insert(0, str(ROOT))

from hero_remote.enemy_tags import TAG_NAMES
from hero_remote.gear_rules import RULE_VALUES


CASES = ("nom", "gen", "dat", "acc", "ins", "pre")
IDS = re.compile(r"[a-z_]+")
WORDS = re.compile(r"[^\W\d_]+")
FORBIDDEN = re.compile(r"\bманчкин[а-яё]*\b", re.IGNORECASE)
APPROVED = {
    "Запасной выход", "Последняя печать", "Посох, который прописали",
    "Парадный доспех для задних рядов", "Фонарь для тайных операций",
}
STARTERS = {
    "rolling_pin": "Скалка семейного убеждения",
    "pot_lid": "Крышка от котла полевой обороны",
    "starter_outfit": "Выходная одежда на каждый день",
}
EDIT_FIELDS = {"title", "caption", *(f"noun.{case}" for case in CASES)}
EDIT_REASONS = {"tone", "institution", "clarity", "duplicate", "foreign"}


def _read_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Повтор ключа JSON {key!r}")
            result[key] = value
        return result

    result = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(result, dict):
        raise ValueError("В корне JSON ожидается объект")
    return result


def _digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def _pair(row):
    return f"{row.get('base')}.{row.get('conversion')}"


def _mixed(text):
    for word in WORDS.findall(text):
        names = {unicodedata.name(letter, "").split(" ", 1)[0] for letter in word}
        if {"LATIN", "CYRILLIC"} <= names:
            return True
    return False


def structural_checks(catalog):
    errors = []
    counts = {}

    def fail(item, detail):
        errors.append(f"{item}: {detail}")

    def rows(section, key="id"):
        group = catalog.get(section)
        if not isinstance(group, list):
            fail(section, "ожидается список")
            group = []
        result = {}
        for index, row in enumerate(group):
            label = f"{section}[{index}]"
            if not isinstance(row, dict):
                fail(label, "ожидается объект")
                continue
            fields = (row.get("base"), row.get("conversion")) if key == "pair" else (row.get(key),)
            if not all(isinstance(value, str) and IDS.fullmatch(value) for value in fields):
                fail(label, "идентификатор должен содержать только a–z и _")
                continue
            identifier = ".".join(fields)
            if identifier in result:
                fail(identifier, f"повтор в разделе {section}")
                continue
            result[identifier] = row
        counts[section] = len(result)
        return result

    def clean(item, field, value, *, item_name=False):
        if not isinstance(value, str) or not value.strip():
            fail(item, f"{field}: пустой текст")
            return False
        if value != " ".join(value.split()):
            fail(item, f"{field}: проверьте пробелы")
        if _mixed(value):
            fail(item, f"{field}: смешаны кириллица и латиница внутри слова")
        if FORBIDDEN.search(value):
            fail(item, f"{field}: запрещённое слово")
        if item_name and (any(char.isdigit() for char in value) or ";" in value):
            fail(item, f"{field}: цифры или точка с запятой")
        return True

    bases = rows("bases")
    conversions = rows("conversions")
    origins = rows("origins")
    recipes = rows("recipes", "pair")
    starters = rows("legacy")
    scars = rows("scars")
    for section in ("materials", "domains", "props"):
        for item, row in rows(section).items():
            clean(item, "name", row.get("name"))
    for section, values, minimum in (("bases", bases, 24), ("recipes", recipes, 60), ("scars", scars, 16)):
        if len(values) < minimum:
            fail(section, f"требуется минимум {minimum}, есть {len(values)}")
    if len(origins) != 9:
        fail("origins", f"требуется ровно 9, есть {len(origins)}")
    projectiles = 0
    for item, row in bases.items():
        clean(item, "name", row.get("name"))
        projectile = row.get("projectile", False)
        if type(projectile) is not bool:
            fail(item, "projectile: ожидается логическое значение")
        projectiles += projectile is True
    counts["projectiles"] = projectiles
    if projectiles < 10:
        fail("projectiles", f"требуется минимум 10, есть {projectiles}")

    for identifier, row in recipes.items():
        if row["base"] not in bases:
            fail(identifier, f"неизвестная основа {row['base']}")
        if row["conversion"] not in conversions:
            fail(identifier, f"неизвестная переделка {row['conversion']}")
    for item, row in conversions.items():
        clean(item, "name", row.get("name"))
    pools = catalog.get("pools")
    if not isinstance(pools, dict):
        fail("pools", "ожидается объект")
        pools = {}
    used = set()
    for origin, entries in pools.items():
        if origin not in origins:
            fail(origin, "пул ссылается на неизвестное происхождение")
        if not isinstance(entries, list):
            fail(origin, "пул должен быть списком")
            continue
        for entry in entries:
            if not isinstance(entry, str) or entry not in recipes:
                fail(origin, f"пул ссылается на неизвестную пару {entry!r}")
            else:
                used.add(entry)
    set_members = set()
    set_rows = rows("sets")
    for set_id, kit in set_rows.items():
        clean(set_id, "name", kit.get("name"))
        pairs = kit.get("pairs", [])
        if not isinstance(pairs, list) or not all(isinstance(pair, str) for pair in pairs):
            fail(set_id, "у комплекта нужен список пар")
            continue
        for identifier in pairs:
            if recipes.get(identifier, {}).get("set") != set_id:
                fail(set_id, f"пара «{identifier}» не ссылается на комплект")
            if identifier in set_members:
                fail(set_id, f"повтор пары «{identifier}» в комплектах")
            if identifier in used:
                fail(set_id, f"пара «{identifier}» входит в обычный пул")
            set_members.add(identifier)
        slots = {conversions.get(recipes.get(pair, {}).get("conversion"), {}).get("slot") for pair in pairs}
        if slots != {"main_hand", "off_hand", "outfit", "accessory", "head", "back"} or len(pairs) != 6:
            fail(set_id, "в комплекте должен быть предмет для каждого из шести слотов")
    if catalog.get("version", 1) >= 2 and len(set_rows) != 5:
        fail("sets", "требуется пять классовых комплектов")
    for identifier in sorted(recipes.keys() - used - set_members):
        fail(identifier, "нет ни в одном пуле")

    rule_types = set()
    for item, row in origins.items():
        rule = row.get("rule")
        tags = row.get("tags")
        text, phrase = row.get("text"), row.get("phrase")
        for field in ("name", "who", "text", "phrase"):
            clean(item, field, row.get(field))
        if isinstance(phrase, str) and phrase and not phrase[0].islower():
            fail(item, "phrase: нужна строчная буква в начале")
        if not isinstance(rule, str) or rule not in RULE_VALUES:
            fail(item, "неизвестный тип правила")
            continue
        rule_types.add(rule)
        if rule != "vs_tag":
            continue
        if not isinstance(tags, list) or not tags:
            fail(item, "vs_tag: нужен непустой список тегов")
            continue
        for tag in tags:
            if not isinstance(tag, str) or tag not in TAG_NAMES:
                fail(item, f"vs_tag: неизвестный тег {tag!r}")
            elif isinstance(text, str) and not re.search(rf"\b{re.escape(TAG_NAMES[tag]['gen'])}\b", text.casefold()):
                fail(item, f"vs_tag: в тексте пропущено «{TAG_NAMES[tag]['gen']}»")
    counts["rule_types"] = len(rule_types)
    if len(rule_types) != 7:
        fail("origins", f"требуется 7 типов правил, есть {len(rule_types)}")

    for item, row in scars.items():
        for field in ("name", "phrase", "note"):
            clean(item, field, row.get(field))
        phrase, note = row.get("phrase"), row.get("note")
        if isinstance(phrase, str) and not phrase.startswith(("с ", "со ")):
            fail(item, "phrase: нужен предлог «с» или «со»")
        if isinstance(note, str) and len(note) > 80:
            fail(item, "note: больше 80 знаков")

    titles = Counter()
    captions = Counter()
    for item, row in {**recipes, **starters}.items():
        title, caption = row.get("title"), row.get("caption")
        if item in recipes or title is not None:
            if clean(item, "title", title, item_name=True):
                titles[title.casefold()] += 1
                if len(title) > 40 or any(mark in title for mark in '«»"'):
                    fail(item, "title: максимум 40 знаков без внешних кавычек")
        if clean(item, "caption", caption):
            captions[caption.casefold()] += 1
            if not 12 <= len(caption) <= 90 or not caption.endswith("."):
                fail(item, "caption: требуется 12–90 знаков и точка в конце")
            if any(char.isdigit() for char in caption):
                fail(item, "caption: есть цифры")
        noun = row.get("noun")
        if not isinstance(noun, dict):
            fail(item, "noun: нужны шесть падежных форм")
            continue
        forms = [noun.get(case) for case in CASES]
        for case, form in zip(CASES, forms):
            clean(item, f"noun.{case}", form, item_name=True)
        if isinstance(forms[0], str) and forms[0]:
            # Runtime item_name() uppercases only the first letter of the nominative.
            initial = forms[0][0].upper()
            if not initial.isupper():
                fail(item, "noun.nom: отображаемое имя должно начинаться с заглавной буквы")
        if all(isinstance(form, str) and form for form in forms) and len({form.casefold() for form in forms}) == 1:
            fail(item, "все падежные формы совпадают")
        # Проверки пробелов и непустых частей выше гарантируют сборку с одним пробелом
        # по границам формы, заголовка в кавычках, происхождения и следа.
    for field, repeated in (("title", titles), ("caption", captions)):
        for value, occurrences in repeated.items():
            if occurrences > 1:
                fail(field, f"повторяется «{value}»")
    for approved in sorted(APPROVED - {row.get("title") for row in recipes.values() if isinstance(row.get("title"), str)}):
        fail("recipes", f"нет утверждённого заголовка «{approved}»")
    for identifier, name in STARTERS.items():
        row = starters.get(identifier, {})
        if not isinstance(row.get("noun"), dict) or row["noun"].get("nom") != name or row.get("title") is not None:
            fail(identifier, f"ожидается стартовое имя «{name}»")
    return counts, errors


def _item_rows(catalog):
    return {_pair(row): row for row in catalog["recipes"]} | {row["id"]: row for row in catalog["legacy"]}


def _item_text(row, field):
    return row["noun"][field[5:]] if field.startswith("noun.") else row[field]


def _set_item_text(row, field, value):
    if field.startswith("noun."):
        row["noun"][field[5:]] = value
    else:
        row[field] = value


def request_editor(catalog, api_key, transport):
    from hero_remote.narrative import DeepSeekNarrator

    spec = (CHANGE / "references/text-validation.md").read_text(encoding="utf-8")
    instructions = spec.split("~~~text\n", 1)[1].split("\n~~~", 1)[0]
    instructions += ("\nДля каждой строки укажи id и verdict. Для ok они исчерпывающие. "
                     "Для edit или reject укажи поле title, caption или noun.<падеж>, "
                     "точный новый текст в proposed и причину из списка.")
    items = _item_rows(catalog)
    submission = {
        "items": [{key: row[key] for key in ("noun", "title", "caption")} | {"id": identifier}
                  for identifier, row in items.items()],
        "origins": {row["id"]: {key: row[key] for key in ("who", "text")} for row in catalog["origins"]},
        "pools": catalog["pools"],
    }
    payload = {
        "model": DeepSeekNarrator.model, "max_tokens": 4000,
        "thinking": {"type": "disabled"}, "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": instructions},
                     {"role": "user", "content": json.dumps(submission, ensure_ascii=False, separators=(",", ":"))}],
    }
    reply = transport(DeepSeekNarrator.url, api_key, payload, 90)
    choice = reply["choices"][0]
    if choice.get("finish_reason") != "stop":
        raise ValueError("Редактор не закончил ответ в пределах лимита")
    saved = _read_json(choice["message"]["content"])
    if not isinstance(saved.get("items"), list) or not isinstance(saved.get("motifs"), list):
        raise ValueError("В ответе редактора отсутствуют списки items и motifs")
    if not all(isinstance(motif, str) for motif in saved["motifs"]):
        raise ValueError("Ожидаются строки в motifs")
    known = set()
    verdicts = []
    for row in saved["items"]:
        identifier, verdict = row["id"], row["verdict"]
        if identifier in known or identifier not in items or verdict not in ("ok", "edit", "reject"):
            raise ValueError("Неизвестная или повторная строка редактора")
        known.add(identifier)
        entry = {"id": identifier, "verdict": verdict}
        if verdict != "ok":
            field, proposed, reason = row["field"], row["proposed"], row["reason"]
            protected = items[identifier].get("title") in APPROVED or identifier in STARTERS
            if (field not in EDIT_FIELDS or protected and field != "caption"
                    or not isinstance(proposed, str) or not proposed.strip() or reason not in EDIT_REASONS):
                raise ValueError(f"{identifier}: редактор предложил некорректную правку")
            entry.update(field=field, proposed=proposed, reason=reason,
                         original=_item_text(items[identifier], field))
        verdicts.append(entry)
    if known != items.keys():
        raise ValueError(f"Редактор не проверил {len(items.keys() - known)} строк")
    return {"source_sha256": _digest(catalog), "items": verdicts, "motifs": saved["motifs"]}


def editorial_checks(catalog, editor):
    if editor is None:
        return ["Редакторская проверка ещё не выполнялась"]
    original = deepcopy(catalog)
    rows = _item_rows(original)
    errors = []
    for item in editor["items"]:
        if item["verdict"] == "ok":
            continue
        decision = item.get("decision") or {}
        identifier, field = item["id"], item["field"]
        if decision.get("status") == "applied":
            if identifier not in rows or _item_text(rows[identifier], field) != item["proposed"]:
                errors.append(f"{identifier}: принятая правка отсутствует в контенте")
            else:
                _set_item_text(rows[identifier], field, item["original"])
        elif decision.get("status") == "declined":
            if not decision.get("reason") or not decision.get("confirmation"):
                errors.append(f"{identifier}: нужны причина и ссылка на подтверждение отказа")
        else:
            errors.append(f"{identifier}: нет решения по правке редактора")
    if _digest(original) != editor["source_sha256"]:
        errors.append("После редакторской проверки изменился контент за пределами принятых правок")
    return errors


def report_markdown(report):
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")

    lines = ["# Проверка текстов вещей", "", f"Дата {report['date']}",
             "", f"`content_sha256` `{report['content_sha256']}`", "",
             "## Структура", "", f"Нарушений: {len(report['structural_issues'])}", ""]
    lines.extend(f"- {error}" for error in report["structural_issues"])
    lines.extend(["", "## Редактор", ""])
    editor = report.get("editor")
    lines.extend(f"- {error}" for error in report["editorial_issues"])
    if editor is not None:
        lines.extend(["", "| id | Вердикт | Поле | Предложение | Решение |",
                      "|---|---|---|---|---|"])
        for row in editor["items"]:
            decision = row.get("decision") or {}
            outcome = " ".join(str(decision.get(key, "")) for key in ("status", "reason", "confirmation")).strip()
            values = (row["id"], row["verdict"], row.get("field", ""), row.get("proposed", ""), outcome)
            lines.append("| " + " | ".join(map(cell, values)) + " |")
        lines.extend(["", "## Повторы мотивов", ""])
        lines.extend(f"- {motif}" for motif in editor["motifs"])
    return "\n".join(lines) + "\n"


def _write(path, content):
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--structure", action="store_true", help="проверка без обращения к модели")
    mode.add_argument("--editor", action="store_true", help="один платный запрос редактору DeepSeek")
    mode.add_argument("--report", action="store_true", help="собрать или проверить отчёт")
    parser.add_argument("--check", action="store_true", help="проверка готовности отчёта к выпуску")
    parser.add_argument("--content", type=Path, default=ROOT / "hero_remote/gear_content.json")
    parser.add_argument("--report-dir", type=Path, default=CHANGE / "reports")
    args = parser.parse_args(argv)
    if args.check and not args.report:
        parser.error("--check используется вместе с --report")

    try:
        raw = args.content.read_bytes()
        catalog = _read_json(raw)
        counts, structure = structural_checks(catalog)
        if args.structure or args.editor and structure:
            if structure:
                print(*structure, sep="\n", file=sys.stderr)
            else:
                print(f"Структура проверена. Пар: {counts['recipes']}, основ: {counts['bases']}, следов: {counts['scars']}")
            return int(bool(structure))
        json_path = args.report_dir / "text-validation.json"
        md_path = args.report_dir / "text-validation.md"
        previous = _read_json(json_path.read_bytes()) if json_path.is_file() else {}
        editor = previous.get("editor")
        if args.editor:
            from hero_remote.credentials import load_credential
            from hero_remote.providers import ProviderError, _post

            key = load_credential("deepseek")
            if not key:
                raise ValueError("Отсутствует ключ DeepSeek")
            try:
                editor = request_editor(catalog, key, _post)
            except ProviderError as error:
                raise ValueError(f"Ошибка запроса редактора DeepSeek: {error.code}") from None
        editorial = editorial_checks(catalog, editor) if not structure else ["Сначала исправьте структуру каталога"]
        report = {
            "date": previous.get("date") if args.check else date.today().isoformat(),
            "content_sha256": sha256(raw).hexdigest(), "counts": counts,
            "structural_issues": structure, "editor": editor, "editorial_issues": editorial,
        }
        if args.check:
            if report != previous or not md_path.is_file() or md_path.read_text(encoding="utf-8") != report_markdown(report):
                print("Отчёт отсутствует, изменён или относится к другому содержимому", file=sys.stderr)
                return 1
            if structure or editorial:
                print(*(structure + editorial), sep="\n", file=sys.stderr)
                return 1
            print("Отчёт готов")
            return 0
        args.report_dir.mkdir(parents=True, exist_ok=True)
        _write(json_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if args.report:
            _write(md_path, report_markdown(report))
        print(f"Отчёт записан в {args.report_dir}")
        return int(bool(structure))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
        print(f"Ошибка проверки: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
