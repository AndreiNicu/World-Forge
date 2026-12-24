# Shared contracts (canonical)

This directory is the **canonical source of truth** for the design contracts
shared between the World-Forge pipeline and the `world-forge` + `npc-memory`
SillyTavern extensions in the fork.

| File | Covers |
| --- | --- |
| [`MEMORY_CONTRACT.md`](./MEMORY_CONTRACT.md) | The npc-memory data channel: `[[NPC_MANIFEST]]`, facets, stable ids, the `npcmem` turn tag, scenes registry, prose fallback. |
| [`WORLD_FORGE_SYNC.md`](./WORLD_FORGE_SYNC.md) | The runtime seams: Director-card tag, narration-surface alias coverage, the `</style_contract>` marker, `style_override` runtime, the `[[WORLD_CALENDAR]]` Scene Tracker date seed, plus a producer conformance checklist. |
| [`DICE_ORACLE.md`](./DICE_ORACLE.md) | The dice oracle channel: the `[[DICE_TABLES]]` carrier entry, roll-table payload (pools, procedures, conditional steps, `framing`), and the Scene Tracker's authoritative-facts injection. |
| [`BODY_CYCLES.md`](./BODY_CYCLES.md) | Recurring body states: the `[[BODY_CYCLES]]` carrier, per-character cycle seed payload, and phase derivation from the Scene Tracker day counter. **Schema 1: Established** — the consumer reads it and the pipeline emits it (World Seed §2i, opt-in per character, through Architect §6 / Editor Step 4.8b / Compiler Step 7.10 / `check_body_cycles`). **Schema 2: Draft on both sides** — world clocks (a moon) and cycles that follow them, enforceable phase tags, lead-ins, time-of-day windows, injection scope, concealed cycles, shapes, `{{user}}` cycles; producers must keep emitting schema 1 until the consumer implements it. |
| [`RPG_STATS.md`](./RPG_STATS.md) | RPG stats: the `[[RPG_STATS]]` carrier with the world's stat system, item catalog (weapons with magazine / internal / direct feeds, fire modes, durability), authored starting sheets for `{{user}}` and the cast, the bestiary of enemy types with stat ranges and loot, a small economy (currency item, condition-based prices, fixed and wandering vendors with randomized funds), scavenge tables, encounter tables, places with stable ids, carry weight and lift, a world status catalog, rest, the opening time and time costs, and jobs with a limit on what strangers give. The fork owns all live state per chat. **Draft** — neither side built. |
| [`OUTCOME_AUTHORITY.md`](./OUTCOME_AUTHORITY.md) | Outcome authority: `{{user}}`'s message is an attempt, never a state write. Order of authority, the closed list of state writers, pinned rolls, the legality check, downed, recovery, and death, and a sketched `outcome_authority` preset block. No carrier. **Draft** — exploration, neither side built. |
| [`RESOLUTION.md`](./RESOLUTION.md) | Resolution: the engine half of the RPG layer — dice, math, modifiers, time, combat, and how attempts are parsed. Authored from the fork side, which owns the runtime; World Forge produces only the data it consumes. No carrier. **Placeholder**, except §2 attempt interpretation (the beat vocabulary: which clauses of `{{user}}`'s message roll, change state, or bring up HUD actions) and §3 combat (the exchange and its action/move budget, range bands and the `position` beat, overwatch, enemy intent and targeting, and the "no more harm, no less" narration rule; awareness and ambush, suppression, standing orders, breaking contact, chases, terrain, stamina, and death, including `{{user}}`'s; wounds and statuses, morale and talking enemies down, companion refusal, barricades, rest, and medicine), and §4 the core roll (d100 with additive named modifiers, one roll per action, armor and pierce, stress as the body's response to danger), and §5 time (the fork's clock, what play costs on it, waits, and what falls due while time passes), and §6 reading the reply (what the model's reply changes: harm and losses count at once, gains, gifts, and jobs are offered, the rest isn't counted), which are **Draft**. |

These files live here, next to `tools/validate_export.py` — the producer that
must conform to them. The SillyTavern fork carries a read-only mirror and keeps
it byte-identical via its `scripts/sync-contracts.sh` plus a CI drift check.
Edit the contracts here; the fork re-syncs from this directory.

**Status matters, and each contract states its own.** Four states occur, because
the two sides of a seam land independently:

- **Established** — both sides live. The extensions read it and the producer
  pipeline conforms to it. `MEMORY_CONTRACT.md`, `WORLD_FORGE_SYNC.md`,
  `DICE_ORACLE.md`, `BODY_CYCLES.md` (schema 1; its schema 2 is a Draft
  revision in the same file).
- **Established (consumer only)** — the extension reads it, but no agent spec
  emits its carrier yet, so it fires only on hand-authored entries. The payload
  shape is settled and versioned; the producer-conformance section is the expected
  shape rather than an in-force requirement. No contract is in this state at
  present (`BODY_CYCLES.md` schema 1 was, until its producer was wired).
- **Draft** — a design agreement for a seam that does not exist on either side.
  Nothing reads it, no agent spec references it, producers must not emit its
  carrier. Drafts live here so both sides can be designed against one shape
  rather than two. `RPG_STATS.md`, `OUTCOME_AUTHORITY.md`, and §2–§6 of
  `RESOLUTION.md`.
- **Placeholder** — a reserved file whose content will be written later, from
  the side that owns it. Edits still land in this canonical copy. `RESOLUTION.md`
  (all but §2–§6).

Read a contract's header before assuming either side works — "the contract
exists" and "the pipeline emits it" are different claims, and the header is where
that distinction is recorded.
