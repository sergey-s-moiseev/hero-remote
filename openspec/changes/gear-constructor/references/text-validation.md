# Checking the text of things

Texts of things -- case names, signatures, origin phrases, rule texts, footprints -- go through two checks: structural (code, no model) and editorial (DeepSeek). The report is stored in a repository. The tool is `tools/validate_gear_texts.py`, reads `hero_remote/gear_content.json`.

## 1. Structural audit

`python tools/validate_gear_texts.py --structure` – comes with the code 1 and prints a list of violations `id: issue`.

| Group | What's being tested |
|---|---|
| Identifiers | unique; only `[a-z_]`; each pair refers to existing foundations and reworkings; each pool refers to existing pairs and origins |
| Completeness | ≥ 24 basics, ≥ 60 pair, ≥ 16 tracks, exactly 9 origins and 7 rule types; each pair in at least one pool; each base with `projectile` is included in a set of ≥ 10 projectiles |
| Padets. | each thing has six non-empty forms; in the nominative game displays the name with the capital, in JSON the register is saved; the forms do not coincide completely; in all forms one grammatical basis (checks the editor) |
| Names. | header in quotation marks is unique; header length ≤ 40 characters; no numbers, Latin alphabet inside Cyrillic words, semicolon |
| Signatures | 12–90 characters, ending with a point, are unique; no numbers and no writing mix |
| Approved | Five names from the plan are literally: "Space exit", "Last seal", "Standard that was prescribed", "Front Armor for the Back Rows", "Lightlight for covert operations"; three starting things - under the former names from `ITEM_NAMES` (`hero_remote/inventory.py:20-22`) |
| Origins | `rule` is one of seven types; `vs_tag` lists dictionary tags, the rule text contains their names in the genitive case; `phrase` is non-empty, with lowercase |
| Traces. | `phrase` begins with "c" or "c"; `name` and `note` are non-empty, `note` ≤ 80 characters |
| Prohibited | the word "Munchkin" (in any form, for the interface) - in the texts for the player it is not |
| Assembly | For each thing, origin and trace, full names are collected in all six cases: `name(case) + " " + origin.phrase + " " + scar.phrase` - without double spaces and glues |

The mixing of writings is checked as in the narrator: in one word, the letters of the Cyrillic alphabet and the Latin alphabet do not occur simultaneously.

## 2. DeepSeek's Editorial Review

`python tools/validate_gear_texts.py --editor` reads the key in the same way as the server (`load_credential("deepseek")`, `hero_remote/credentials.py`), sends the table with one request (~ 2 thousand signage, 4 limit of thousands of tokens, one attempt) and writes `reports/text-validation.json`. The model and address are the same as the narrator (`DeepSeekNarrator.url`, `hero_remote/narrative.py:698`).

Prompt (starting from the "Editorial Prompt for catalog preparation", `openspec/changes/hero-remote-mvp/design.md:103-122`):

~~~text
You edit equipment for The Wayward, a satirical fantasy RPG about independent
adventurers. The hero and craftspeople take their possessions seriously. The humor comes
from bureaucratic heroics, household objects pressed into service, and the town’s institutions.
The port loves inventories, the guild loves seals, and the hospital wants heroes to walk out.

You receive an item table with ID, nominative name, title, caption, issuing institution,
and item rule. Check every row against five criteria.
1. Tone. Treat the world seriously. Leave the joke implicit and skip gratuitous puns.
2. Institution. Check that this place could plausibly issue the item and that the caption
   agrees with the rule.
3. Readability. The name identifies the item and the title shows its role. Keep the caption
   under 90 characters and give it a separate idea.
4. Repetition. Keep motifs such as seals, inventories, schedules, and “turned in”
   out of adjacent rows in the same pool.
5. Similarity. Flag names or captions that resemble a card from Munchkin or a name
   from another established game.

Keep the existing items. Propose the smallest correction only if the row fails a check.
For the five approved items (Emergency Exit, Last Seal, Prescription Staff,
Ceremonial Armor for the Back Rows, and Lantern for Covert Operations),
edit only the caption and only to fix a clear flaw.

Return JSON: {"items":[{"id":"door.guard","verdict":"ok|edit|reject",
"field":"caption","proposed":"…","reason":"tone|institution|clarity|duplicate|foreign"}],
"motifs":["seal: seal.trinket, seal.blunt"]}
~~~

The `motifs` list is a replay of the motives that the editor saw; the report gets as is.

## 3. Report.

`python tools/validate_gear_texts.py --report` collects two files in `openspec/changes/gear-constructor/reports/`:

- `text-validation.json` – machine: `content_sha256`, date, counters, structural violations, editorial verdicts, decisions on each edit;
- `text-validation.md` - person: a content print cap, the result of a structural check, the table "id | verdict | field | sentence | solution", a list of repetitions of motives.

The solution to edit is `applied` (text in content corrected) or `declined` with a single sentence reason. After editing the content, the report is reassembled: the print in the header must match the current `gear_content.json`.

## 4. Issue rule

The task of issuing a change is not noted as completed while simultaneously:

1. `--structure` comes with the code 0;
2. `reports/text-validation.md` exists, its `content_sha256` matches the current content (checks `--report --check`);
3. No `reject` or `edit` verdicts are issued without a decision: each edit is either applied or rejected with a reason.
4. Each deviation of the editor's edit is confirmed by Sergey in the problem (his answer is under the report).

The check is not disabled during development: without the DeepSeek key, `--editor` prints the cause and comes out with the code 2, and the release rule is considered unfulfilled.
