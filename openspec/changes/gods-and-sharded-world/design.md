## Delivery Order

1. Instrument the current world and preserve the measured comparison. Finish the service-area overflow acceptance alongside this work.
2. Ship the first playable onboarding slice in the current world. A player signs in, names a God, creates a hero, hears the first prayer, and sees the hero take an informed first quest.
3. Prove that personal memory changes a decision after consolidation, a restart, and unrelated training. Then add longer plans and reactions to public reputation.
4. Move market and story state out of the current host campaign before introducing multiple shards. Test retries, rollback, and transfers with production-shaped data.
5. Pilot capacity and balance on staging. Add object storage only after measuring archival size and access.

## Decisions and Gaps

| Area | Decision and remaining validation |
| --- | --- |
| Identity | Use a stable God ID and a unique public display name across the deployment, including accounts in Limbo. Start with one active hero per account. Define and test the Unicode name policy for English and Russian, including confusables. A database constraint arbitrates races. Public renames and name reuse are deferred. |
| Stage reset | Take a verified backup and reset hero saves and world-owned adventurer state before the first rollout. Guest save linking is out of scope during development. |
| Operational ownership | Decide how account deletion and name retirement affect public chronicles, private memory, and archived evidence. Set retention and deletion rules for free text, and keep email and credentials out of decision and narrative inputs. |
| Inactivity and age | Use authenticated game entry as the presence signal. Proposed calendar convention uses UTC and clamps month-end dates to the destination month's last day. Persist the effective deadline and actual Limbo intervals. Age is elapsed real time since God registration minus those intervals. Resolve interrupted activities without awarding progress after the deadline. |
| Public behavior | Keep personal trust, long-term devotion, public reputation, and age distinct. Replicate public facts with provenance. Replaying a sign request or hearing the same rumor twice cannot manufacture additional independent evidence. Investigate name and backstory abuse, including public speech and input sent to providers. Define how far loss of devotion can go, including refusal to pray, resistance to signs, and whether a hero can renounce a God. |
| Memory | Store decision-ready facts, evidence, plans, and exemplar metadata by stable character ID in PostgreSQL. Use indexed lookup by actor, deity, place, quest, and situation. Consolidate routine episodes after 90 real days. Keep exact details for durable milestones and examples that still affect decisions. Keep unfinished examples until their outcomes settle or explicitly expire. |
| Archive | S3 is optional for compressed source records and offline replay. Batch archival writes and verify data before eligible source rows are pruned. Keep the archive out of the simulation tick and preserve decision-ready facts during an outage. Measure payload, indexes, write volume, backup overhead, and retrieval before setting storage policy. The working target is 100 GB of incremental logical memory per 100,000 characters per year. |
| Visual lesson experiment | [Jev 1.14 image support](https://typesafe.ai/blog/jev-1-14) accepts images as experimental input. Compare text-only and text-plus-image analysis for rare spatial events in a controlled replay. Measure lesson accuracy, latency, and cost. Accept a suggested lesson only if simulation facts support it. Keep the model off the live decision path. |
| Learning | Keep personal models and the local decision fallback. Train with recent outcomes, durable exemplars, and counterexamples selected across decision types. Track delayed outcomes through quest completion or abandonment. Compare decisions against a rules-only baseline using paired seeds. Measure recall, plan success, repeated failures, autonomy, and provider usage. |
| Shard balance | Start trials with an upper bound of 25 resident heroes and adventurers combined and a working band near 18–20. Count residents who keep simulating after their player leaves. Validate the NPC allocation, per-site capacity, empty travel time, and level-band mix before adopting thresholds. Use a lower threshold and a sustained window for consolidation. |
| Overflow | Existing visitor slots cover the regular case. Define safe waiting and explicit service order when a room fills, retain access through doors and stairs, and provide a reachable fallback when a queue blocks a required action. Verify with floor-aware navigation and client runs. |
| Ownership and recovery | Use a durable actor-to-shard assignment and one writer per active simulation. Fence old writes during transfers. Check restart during assignment, draining, settlement, and Limbo entry. Preserve actor IDs and original event IDs across retries. |
| Simulation boundaries | Decide which NPCs are shard residents and which services represent a world-wide actor. Define whether direct trade, arena pairing, invitations, and cross-shard rumors remain available across shard boundaries. Recover unfinished local quests if their original shard closes. |
| Economy | Keep auction, balances, world clock, and story milestones at world scope. Distinguish shared milestones, shard-local repeatables, and private quest state. Test supply gained by creating additional shards, global stock, stale listings, and settlement after transfer or Limbo. |

## Staging Evidence and Release Gates

Two sampled heroes on PostgreSQL each retained 384 learning examples covering about 1.1 hours of simulation. Each recent event log occupied about 7.6 MB as JSON, and the learning payload about 0.77–0.79 MB. Of XP recorded for their wins and quest rewards, about 75% came from wins, 19% from local quests, and 6% from guild quests. The sampled auction logs contained 92 sales and 207 returns. These observations describe the sampled windows. Capacity and tuning require paired runs across seeds, progression bands, and comparable resident counts.

Gate rollout on a clean onboarding and stage reset scenario, an old social memory plus an old combat lesson that change decisions after consolidation, successful recovery from an interrupted shard move, and comparable per-character gold and XP on one shard versus multiple shards. Record measured thresholds before making them production defaults.

## First Implementation Slice

The account flow, editable backstory, patron display, named prayer, starter briefing, and three-month Limbo run on the existing single outdoor simulation. The save codec persists selected memories and a bounded exemplar set. The full PostgreSQL memory index, 90-day consolidation, room overflow, and shard transfers remain implementation work.

Add `compose.accounts.yaml` to enable account sign-in. Configure the account secret and an SMTP host and sender for email delivery. A local staging operator can set `HERO_REMOTE_OTP_SPOOL=/app/.bench/otp` to inspect test messages inside the application container. The outbox is local to that container. Keep the SMTP transport configured for real email delivery.
