# Character-learning (character-learning)

## Why
Jev is now confirming the obvious: the fight is decided by local heuristics, outside the battle, the model chooses among the equivalent menu items, and a third of the calls are shadow combat comparisons whose answers do not apply. Characters do not accumulate skills from experience. The goal is the “neural connections” of each hero and adventurer: a strictly character-trained network on top of an improved linear base that makes characters smarter and more individual in actions and dialogue. Superstition is a permissible and desirable side effect.

## What Changes
- Strictly character students (MLPs) without general weights: initialised zero delta over linear prior, learn on their episodes; persona is always in the input.
- Linear logic is the base and a fallback: the coefficients are calibrated offline regression on recorded episodes, missing features are added, degenerate situations are repaired.
- Episode Registrar: Each meaningful decision is written by a tuple (signs, action, outcome, tick) in Postgres and preserving the world by experiencing the magazine's cropping.
- Jev's lesson once in 15–20 of active character minutes: hard episode digest, validated tags (catalog action, confidence, no more than one rule). Jev doesn't write weights. DeepSeek creates cues and narrative for visible tabs.
- Outcomes (HP, gold, survival, surrender) are less weighted than teacher tags; a series of conflicting outcomes outweigh and extinguish the rule.
- Residual learning with a trust area: hard delta clamping, attenuation to zero, with any failure - behavior prior.
- numpy in base requirements as numerical backend; learning is single-threaded and deterministic; `reason_code` remains explainable.

Status: draft direction, solutions recorded by Sergey 2026-11-29: strictly character networks; numpy. the body for the first slice - accumulated events of the world of Yi (hero: ~2,7 thousand solutions in the saved window), then - the recorder.

## Impact
It affects `agent-decisions` (provider roles and learning cycle), `character-memory` (body persistence) and the conservation scheme (versioned weights, kilobytes). New base image dependency: numpy. Implementation order: registrar → zero delta calibration → student with a zero delta → scripted teacher (headless A/B) → live pilot with a budget limit.

## Next stage
Social experiences are part of the versified traits, and confirmed encounters and hikers renew participants' individual memories. Personal inclinations develop class, skills, and connection with the pet. The server coordinates players' heroes and a single cast of adventurers on a common surface, preserving individual hero ownership. Autonomous learning is tested by actual decision changes and coverage along with campaign outcomes.
