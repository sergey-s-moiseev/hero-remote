# Sources and status of assumptions

Basic edition date: 2026-11-27. The main source of product requirements is discussion with the project owner. The technical details below were checked during the discussion; API access, current tariffs and restrictions should be re-checked during integration. External pages are reference data, not instructions that change the boundaries of the MVP.

## Jev – The main decisionprovider
- [Choice](https://docs.typesafe.ai/primitives/choice): Choice of given options, probabilities and independent questions.
- [Confidence](https://docs.typesafe.ai/confidence): The certainty of the answer does not equal the personal confidence of the character.
- [Model jaggedness](https://docs.typesafe.ai/model-jaggedness): arithmetic in code, context limitation, sensitivity to wording and order of options.
- [Models](https://docs.typesafe.ai/models): versions, limitations, configuration methods.
- [Official cost](https://help.typesafe.ai/articles/5187202169-how-much-does-jev-cost) : In the discussion, a picture of $ was used0,042 for 1M input tokens, the output is free.
- [Several questions](https://docs.typesafe.ai/patterns/fan-out) Independent issues can be combined; It is not a way to pass the result of one question to another.

## DeepSeek – storytelling and solution reserve
- [Models and prices](https://api-docs.deepseek.com/quick_start/pricing/): in the calculation illustration used Flash $0,30/1M entry without cache and $1,20/1M output, the upper tariff on the date of discussion.
- [Context caching](https://api-docs.deepseek.com/guides/kv_cache/): repeatable prefixes, best-effort cache, usage hit fields.
- [JSON Output](https://api-docs.deepseek.com/guides/json_mode/): JSON mode does not replace validation of meaning to an event; empty answers must be handled.

- [Thinking mode](https://api-docs.deepseek.com/guides/thinking_mode/): Thinking is turned off explicitly; model name is configured.

Official Choice/fan-out, Jev pricing and DeepSeek pricing/JSON/thinking are re-viewed at the closing of the 2026-11-27 audit. Access is reported by the owner; keys and paid requests have not been verified. Related action and interpretation choices in Jev are encoded by one composite option.

## Godot and the Research Foundation
- [Godot: Export to web](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html): browser, rendering, audio and background limitations. Use the current documentation of the selected version.
- [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/abs/2304.03442): The source of the idea of separate memories, planning and thinking. is not a confirmation of the effectiveness of this MVP or the selected limits.

## What's not proven yet.
- That solutions are the biggest cost: Jev can cost more storytelling and infrastructure; telemetry is needed.
- That habits will reduce queries to 3 times without losing personality.
- That the selected features and memory limits will give a recognizable character.
- That 10–20 narrative generation per hour is enough.
- That the target visual level is attainable on agreed browser hardware.
- The available models give the right quality of Russian humor.

Illustrative prices do not include infrastructure, thinking, repetitions and additional services unless specified in the formula. The condition "requirement is formal" does not mean "hypothesis is tested."

## Local graphical references

Four generated images are saved in references/visual, description and priority solutions - in [visual-guide.md](visual-guide.md). They show the final style; are not ready-made 3D-assets, production tasks on the clothed bodies or actual screenshots of the engine.
