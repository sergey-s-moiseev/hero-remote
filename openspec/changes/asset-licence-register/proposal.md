# Register of Asset Licenses

## Why
Before the first sales, the project needs a registry: what assets can be used commercially, what can not be used and what else to check. Now the conditions are scattered across README, memos and session memory. At least one “no” is known: Silero v5.6 voiceover is distributed for non-commercial use (`README.md:176`). Mixamo clips and ImageGen portraits have added new sources with unclear status.

Status: Speck. Approved by Sergey as a 2026-11-29 direction; implementation has not started.

## What Changes
- `LICENCES.md` file at the root of the repository: by line per family of assets - paths, source, conditions, commercial use (`yes` / `no` / `verify`), attribution, action before sales.
- Section in `README.md` before sales with reference to the registry.
- Rule: A new family of Assets gets a registry string in the same task as the files themselves.
- The list of used Mixamo clips is maintained by the `openspec/changes/animation-library/references/clip-manifest.tsv` manifesto; FBX itself is not included in the repository.

## Impact
New `asset-licences` Capability: New `LICENCES.md` file; `README.md` edit (re-read before editing: file edits in parallel session) and no accessory code.
