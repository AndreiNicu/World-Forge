# Body Cycles Contract — `[[BODY_CYCLES]]`

**Status:** v1 **Established** (both sides) · v2 **Draft** (neither side built) · **Version:** 2 (draft) · **Last updated:** 2026-12-23

> **Shared contract — canonical source of truth:**
> [`AndreiNicu/World-Forge`](https://github.com/AndreiNicu/World-Forge) → `contracts/BODY_CYCLES.md`.
> Copies in other repositories (including the SillyTavern fork) are mirrored
> **read-only**. Do not edit a copy — edit the canonical file, then run the
> contract sync (`scripts/sync-contracts.sh`). A CI drift check keeps every copy
> byte-identical to this canonical version.
>
> **Two versions are described here, and they are at different stages. Read this
> before assuming either side works.**
>
> - **Schema 1 is live on both sides.** The **consumer is implemented**: the
>   `world-forge` extension reads the carrier, seeds a pristine chat, derives the
>   phase from the day counter, injects a line into `<scene_state>`, and exposes
>   the anchor and a suspend toggle in the Scene Tracker
>   (`AndreiNicu/SillyTavern` → `public/scripts/extensions/world-forge/index.js`).
>   The **producer is wired** (2026-12-05): World Seed §2i → Interviewer →
>   Refiner → Architect §6 → Editor Step 4.8b → Compiler Step 7.10 →
>   `tools/validate_export.py` `check_body_cycles`, emitting schema-1 payloads
>   only, for the characters the user opts in (§6).
> - **Schema 2 is a draft, built on neither side.** It is a strict superset of
>   schema 1 (every schema-1 payload is a valid schema-2 payload with the same
>   meaning) and adds what schema 1 could not express: **world clocks** shared by
>   many characters (a moon), cycles that **follow** a clock (a lycanthrope's
>   turn), machine-readable phase **tags** the fork can enforce, **lead-ins**,
>   **time-of-day windows**, **injection scope**, **concealed** cycles, reusable
>   **shapes**, and a rule for **`{{user}}`** cycles. Markers in the text: **(v2)**
>   flags anything new in schema 2; unmarked text is schema 1 and in force for
>   the consumer.
>
> **Emission rule while v2 is a draft:** producers (and hand-authors) emit
> `schema: 1` payloads using only schema-1 fields. A schema-1 consumer reading a
> schema-2 payload degrades safely in every case but one — a concealed cycle
> would be injected without its concealment framing (§5.2). That case alone is
> the reason v2 fields stay unemitted until the consumer implements them.

**What version 1 settled** (the v0 draft differed): the phase is *derived* from
the day counter rather than stored and advanced (§3.7); the anchor is `startDay`
— a cycle day, resolved by the producer at build time — rather than a
phase-name-or-integer union; phases carry **durations** rather than day ranges,
making gaps and overlaps unrepresentable; per-phase behavioral notes live in the
carrier rather than relying on keyword-fired lorebook entries (§1.4); and the
cycle must **never** be added to the scan prompt (§4).

**What version 2 adds (draft)** — each item closes a gap found by checking the
two motivating cases (a menstrual cycle the fork can act on; a pack of
lycanthropes bound to one moon) against schema 1:

| Gap in schema 1 | Schema 2 answer |
| --- | --- |
| A moon is one clock, but every lycan carried its own copy of the phase list and its own `startDay`, which had to agree by hand | **World clocks** (`clocks[]`, §3.3) and **followers** (`follows`, §3.4) |
| Phases were free text the consumer "never interprets" — nothing the fork could enforce | **Tags** with a small reserved vocabulary (§3.6) |
| A fertile window spans the end of one phase and the start of the next; durations cannot overlap | Tags express attributes that cross phase boundaries (§3.6) |
| No anticipation — "day 21 of 28" says nothing about what is coming | **Next-change countdown** in every line, plus optional per-phase **lead-ins** (§3.5, §3.7.4) |
| A lycan turns at moonrise, not all day | **Time-of-day windows** (§3.5, §3.7.5) |
| Every cycle was injected every turn, present or not | **Injection scope** — `present` / `always` (§4.2) |
| A secret lycanthropy was injected as plain narrator knowledge | **Concealed** cycles with a pinned framing line (§4.3) |
| Every human NPC repeated the same 28-day list | Reusable **shapes** (§3.2) |
| A real lunation is ~29.53 days; whole-day phases drift ~5–7 days a year | **`period`** on world clocks (§3.3, §3.7.2) |
| Two cycles on one character had no uniqueness rule | Identity is `(subject, label)` (§3.8) |
| "The player is the werewolf" had no id | **`subject: "user"`** with the principle #14 bright line (§3.4, §3.9) |

This document specifies the **body cycles** channel between the World-Forge
producer pipeline and the `world-forge` extension's Scene Tracker (consumer):
recurring body states — a menstrual cycle, a species' estrus, a lycanthrope's
lunar turn — and the world clocks some of them follow, **owned by the Scene
Tracker as supplementary per-chat state**, seeded once from the world.

| Side | Component | Repo / path |
| --- | --- | --- |
| **Producer** | World-Forge agent pipeline (Architect, Compiler) | [World-Forge](https://github.com/AndreiNicu/World-Forge) — **schema 1 wired; schema 2 not** |
| **Consumer** | `world-forge` extension — Scene Tracker, supplementary state | `public/scripts/extensions/world-forge/` — **schema 1 implemented; schema 2 not** |

---

## 1. Purpose and scope

### 1.1 The problem

A cycle is **state that advances with in-world time**. World Forge has nowhere to
put that: its three tiers are permanent world truth (Tier 1), permanent character
truth (Tier 2), and arc-or-sandbox narrative state (Tier 3). A cycle is none of
them — it is not permanent, and it advances with the *calendar* rather than with
the *story*.

### 1.2 Who owns what — the model observes, the tracker accumulates

The Scene Tracker already draws exactly the line this contract needs, and a cycle
should sit on the same side of it as the weekday.

**The model supplies observations, one small value at a time.** The scan prompt
asks for a `dayAdvance` — "the number of WHOLE days that pass within these recent
messages" — and the tracker accumulates it (`scene.day += Math.round(dayAdvance)`,
index.js §scan-apply). One bounded integer per scan, from text the model just
read.

**The tracker owns every accumulation and derivation.** The day counter, the
weekday (`weekdayStart` anchor + counter), and the calendar month (`startMonth` /
`startYear` + counter, rolling over by real month lengths, leap years included)
are all derived rather than asked for. The comment on `WEEKDAYS` states the reason
outright: the weekday "stays consistent as the story spans days **without the
model having to track it**."

That is the whole argument, already made by the existing code. Asking the model
for a per-turn delta is fine; asking it to maintain a running modular computation
is not — the failure would be silent and self-compounding, a character
menstruating on day 47 and again on day 51 with nothing to notice. **A world that
tracks nothing is coherent; one that tracks wrongly is not.**

**The producer cannot own it either.** A world file is authored once and played
for months across many chats. Anything that advances per-chat — a current cycle
day, a suppression that began when a character became pregnant in *this*
playthrough — is chat state (`chat_metadata[SCENE_META_KEY]`), not world data,
and there is no coherent value for the producer to write.

So a cycle is **derived like the weekday, from the day counter and an anchor**,
and the world's only job is to supply that anchor plus some behavioral indices.
That is what this carrier is, and it is why it is a *seed* — read once onto a
pristine scene record, exactly like `[[WORLD_CALENDAR]]`
(`maybeSeedCalendarFromWorld`, `WORLD_FORGE_SYNC.md` §5.1).

### 1.3 Not just menstruation

The carrier is deliberately specified as **generic recurring body state** with
author-defined phases, not as a menstrual-cycle feature with a fixed
follicular/ovulatory/luteal vocabulary. Two reasons:

- **Fantasy and non-human worlds.** A species' estrus, a lycanthrope's lunar
  turn, a magically-imposed rhythm, and a fictional biology that does not match
  human physiology all fit the same mechanism.
- **The consumer stays simple.** Author-defined phases mean the tracker walks a
  list and indexes into it. It needs no domain knowledge, and no contract
  revision when a world wants a phase vocabulary nobody anticipated.

**(v2) World clocks.** Some rhythms are not a property of any one body. A moon
is a single clock that every lycanthrope in the world answers to; giving each of
them a private copy of it invites the copies to disagree, silently. Schema 2
therefore separates the **clock** (world-level, one per rhythm, §3.3) from the
**body that follows it** (per-character, mapping clock phases onto its own
states, §3.4). A clock is derived exactly like a cycle — anchor plus day counter
— so it is still derived state under §7.1, and still belongs in this carrier;
the carrier keeps its `[[BODY_CYCLES]]` name for marker stability even though a
clock is not itself a body.

**(v2) Tags are the one place the consumer interprets anything.** Names stay
free text. Tags (§3.6) are a small reserved vocabulary so the fork can *enforce*
a phase (a forced transformation, a fertility window feeding a roll) instead of
only describing it to the model. The consumer still needs no domain knowledge of
any particular biology — only of what each tag licenses.

### 1.4 What the producer supplies

All of it authored at world-build time and stable across every chat in that
world:

1. **The shape and the anchor** — the phase list with durations, and which cycle
   day the character is on at story day 1. **(v2)** Shapes may be defined once
   and referenced (§3.2); a follower takes its anchor from its clock (§3.4).
2. **Terse per-phase behavioral indices** — one line per phase.
3. **(v2) Per-phase tags, lead-ins, and windows** — machine-readable facts about
   each phase.
4. **(v2) Exposure** — who the line is injected for, and whether the cycle is
   concealed.

Everything else is runtime: the day counter, the time of day, derivation,
suppression, corrections, and whatever mechanics the fork attaches to a tag. The
producer never models any of it.

> **Why the indices live in the carrier rather than only in a phase-keyed
> lorebook entry — settled, and this is why v1 does not revisit it.** The tidier split would put *state* in the
> carrier and *behavior* in a Tier 2 entry keyed on the phase name, letting the
> injected state line fire the authored substrate as a keyword. **As the consumer
> is currently written, that does not work.**
>
> The Scene Tracker injects through `setExtensionPrompt`, whose fifth parameter
> is the world-info scan flag (`setExtensionPrompt(key, value, position, depth,
> scan = false, role, filter)`, `script.js`). Core only feeds an extension prompt
> into the scan buffer when that flag is set — `if
> (context.extensionPrompts[key]?.scan) buffer.addInject(prompt)`
> (`world-info.js`). The Scene Tracker passes **`false`**
> (`updateSceneExtensionPrompt`), so its block is never scanned and a phase-keyed
> entry would silently never fire: substrate authored but never reached, the
> exact failure the pipeline works hardest to avoid.
>
> It is a one-flag change — the native Author's Note exposes the same thing as a
> user setting (`extension_settings.note.allowWIScan`) — so keyword composition
> could be enabled later. **This contract must not depend on it.** The terse index
> in the carrier is the **floor**: it always reaches the model, costs one line,
> and depends on no scan behavior. Richer per-phase substrate can still be
> authored in Tier 2, and if the flag is ever flipped it composes on top. Floor in
> the carrier, depth in the lorebook.

---

## 2. The carrier: a `[[BODY_CYCLES]]` world-info entry

A World Info entry whose `comment` contains the marker token
`[[BODY_CYCLES]]` (mirroring `[[WORLD_CALENDAR]]` and `[[DICE_TABLES]]`); its
`content` is a single JSON object (§3). At most one per lorebook.

**Several active lorebooks: the carriers merge.** A session can have more than one
lorebook active (two worlds, or a world plus a character lorebook), each with its
own carrier. The consumer reads every enabled carrier and seeds the union of their
cycles, as npc-memory does with the manifests of several books. Under schema 1 a
character has one cycle, so when an `id` repeats, within one payload or across
carriers, the first in the consumer's sorted-entries order wins and the later one is
dropped with a console warning. A carrier with an unparseable payload is skipped
with a console warning; the others still seed. *(Before 2026-12-22 the consumer read
only the first carrier. The payload did not change, so `schema` did not either.)*
**(v2)** Cycles merge by `(subject, label)` (§3.8) and clocks by `id`; shapes resolve
within their own payload, before the merge.

The World-Forge pipeline still emits exactly one, in the World (Tier 1) lorebook
(§6). The merge is for sessions that combine separately built books.

> **Carrier flags — same load-bearing rule as `[[WORLD_CALENDAR]]`
> (`WORLD_FORGE_SYNC.md` §5.2) and `[[DICE_TABLES]]` (`DICE_ORACLE.md` §2).** Both
> existing readers skip `disable: true` entries in
> `getSortedEntries()`, so the entry MUST be **enabled** (`disable: false`) and
> kept **inert** so it never reaches the prompt: `key: []` and `constant: false`.
> An entry emitted `disable: true` is silently skipped and the world seeds
> nothing.

**Seeding semantics — identical to `[[WORLD_CALENDAR]]`.** Read when a chat's
scene record is **pristine**, and never again, so hand-set values are never
clobbered. `maybeSeedCalendarFromWorld` establishes the pattern, including its
re-check of pristineness after the async world-info load and its
`CHAT_CHANGED` binding. **(v2)** Shapes are resolved at seed time: the scene
record stores each clock and cycle with its phase list expanded, never a
reference to a shape, so a later edit to the world's shapes changes no running
chat (the same trade-off as every other seed field, §5.1).

---

## 3. Payload

Schema 1 (in force for the consumer):

```jsonc
{
  "schema": 1,
  "cycles": [
    {
      "id": "anna_larsson",       // stable slug — same id space as MEMORY_CONTRACT §4
      "label": "cycle",           // optional; how the tracker names it in the UI
      "startDay": 17,             // cycle day on story day 1 (anchor; cf. weekdayStart)
      "phases": [
        { "name": "menstrual",  "days": 5,
          "note": "Cramping the first two days; short-tempered and does not explain why." },
        { "name": "follicular", "days": 8,
          "note": "Energy returns; the most sociable stretch of her month." },
        { "name": "ovulation",  "days": 3,
          "note": "Appetite up and she knows it; more direct about what she wants." },
        { "name": "luteal",     "days": 12,
          "note": "Sore, tired, wants contact without performance." }
      ]
    }
  ]
}
```

**(v2)** Schema 2 — a moon, a human cycle shared as a shape, and a lycanthrope
who has both:

```jsonc
{
  "schema": 2,

  "shapes": {                                   // reusable phase lists (§3.2)
    "human_menstrual": {
      "label": "cycle",
      "phases": [
        { "name": "menstrual",      "days": 5,
          "note": "Cramping the first two days; short-tempered and does not explain why.",
          "lead": { "days": 2, "note": "Bloated and irritable; knows what is coming." } },
        { "name": "follicular",     "days": 5,
          "note": "Energy returns; the most sociable stretch of the month." },
        { "name": "late follicular", "days": 3, "tags": ["fertile"],
          "note": "Restless, warm, quicker to flirt." },
        { "name": "ovulation",      "days": 3, "tags": ["fertile"],
          "note": "Appetite up and knows it; more direct about what she wants." },
        { "name": "luteal",         "days": 12,
          "note": "Sore, tired, wants contact without performance." }
      ]
    }
  },

  "clocks": [                                   // world-level rhythms (§3.3)
    {
      "id": "moon",
      "label": "moon",
      "startDay": 9,                            // the moon's cycle day on story day 1
      "period": 29.53,                          // real lunation; phases scale to fit (§3.7.2)
      "phases": [
        { "name": "new",             "days": 1 },
        { "name": "waxing crescent", "days": 6 },
        { "name": "first quarter",   "days": 1 },
        { "name": "waxing gibbous",  "days": 6 },
        { "name": "full",            "days": 3,
          "note": "Bright enough to read by; dogs will not settle." },
        { "name": "waning gibbous",  "days": 5 },
        { "name": "last quarter",    "days": 1 },
        { "name": "waning crescent", "days": 6 }
      ]
      // inject defaults to "always" for clocks
    }
  ],

  "cycles": [                                   // per-character (§3.4)
    { "id": "anna_larsson", "shape": "human_menstrual", "startDay": 17 },

    { "id": "mira_voss", "shape": "human_menstrual", "startDay": 4 },

    {
      "id": "mira_voss",
      "label": "the turn",                      // second cycle on one character: label disambiguates (§3.8)
      "follows": "moon",                        // phases map onto the clock's; no startDay
      "concealed": true,                        // §4.3
      "phases": [
        { "name": "restless", "during": ["waxing gibbous"],
          "note": "Short-fused, eats too much, sleeps badly." },
        { "name": "turned",   "during": ["full"], "tags": ["transformed"],
          "window": { "times": ["Night", "Midnight"],
                      "outside": "Counts the hours to moonrise; flinches when touched." },
          "lead": { "days": 2, "note": "Senses sharpen; checks the sky more than she means to." },
          "note": "Wolf from moonrise to dawn; knows faces, not names." },
        { "name": "spent",    "during": ["waning gibbous"], "tags": ["impaired"],
          "note": "Bone-tired and ravenous; raw at the edges for days." }
      ]
      // moon phases no follower phase covers (new, crescents, quarters) ⇒ dormant: no line
    }
  ]
}
```

### 3.1 Top level

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `schema` | int | yes | Contract version of this payload: `1` or `2`. A consumer treats any schema-1 payload as the equivalent schema-2 payload. |
| `shapes` | object | no | **(v2)** Map of shape name → shape (§3.2). Names are free text, unique by construction (object keys). |
| `clocks` | array | no | **(v2)** Zero or more world clocks (§3.3). |
| `cycles` | array | yes | Zero or more per-character cycle definitions (§3.4). An empty array with no clocks is valid and identical in effect to no carrier. |

### 3.2 (v2) A shape

A named, reusable phase list. Purely an authoring convenience — the consumer
expands it at seed time (§2) and nothing about derivation depends on it.

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `label` | string | no | Default `label` for a clock or cycle that uses this shape and declares none. |
| `phases` | array | yes | As §3.5. A shape's phases carry `days`, never `during` — a shape cannot itself follow a clock. |
| `period` | number | no | As §3.3. Honored only when the shape is used by a clock; ignored (with a console warning) when used by a character cycle. |

A clock or cycle that declares both `shape` and its own `phases` uses its own
`phases`; the shape contributes only a default `label`. There is no
field-by-field merge of phase lists — a partial override of a list is exactly
the kind of ambiguity the duration model exists to rule out.

### 3.3 (v2) A world clock

A world-level rhythm. Derived from the day counter and its own anchor exactly as
a cycle is; belongs to no character.

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Slug (same derivation rule as `MEMORY_CONTRACT.md` §4) in the **clock namespace**, which is separate from the npc id space — a clock `moon` and an npc `moon` do not collide. Unique among clocks. |
| `label` | string | no | Display name. Defaults to the shape's `label`, else to `id`. |
| `shape` / `phases` | string / array | one of | A shape name (§3.2) or an inline phase list (§3.5, `days` only). |
| `startDay` | int ≥ 1 | no | The clock's cycle day on story day 1. Omitted ⇒ 1. |
| `period` | number > 0 | no | The clock's true length in story days, when that is not a whole number (a lunation, 29.53). The phases keep their proportions and are scaled to fit (§3.7.2), so there is no long-run drift. Omitted ⇒ the sum of `days`. |
| `inject` | `"always"` \| `"present"` \| `"never"` | no | §4.2. Default `"always"` — a clock is world state. `"present"` has no meaning for a clock and is treated as `"always"`. `"never"` is a clock that exists only to drive followers. |
| `concealed` | bool | no | §4.3. Default `false`. Rarely meaningful for a clock; allowed for symmetry (a hidden celestial rhythm only the initiated track). |

`period` is allowed on clocks and not on character cycles on purpose: a moon's
true length is a fact about the world, and drift against it compounds over a
long chat; a body's irregularity is a separate question deliberately deferred to
the tracker (§7).

### 3.4 A cycle

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | one of `id` / `subject` | Stable slug identifying whose cycle this is. **Same id space and derivation rule as `MEMORY_CONTRACT.md` §4** — lowercase, non-alphanumerics → `_`, collapsed, trimmed. The tracker's roster is keyed by display **name** (`ScenePerson.name`), so the consumer resolves slug → name through the same manifest reconciliation the memory channel already performs. |
| `subject` | `"user"` | one of `id` / `subject` | **(v2)** The cycle belongs to `{{user}}` — the roster person with `role: 'user'` (the manifest's `personas.user`). Mutually exclusive with `id`. Authoring constraints in §3.9. |
| `label` | string | no | Human-readable name for this cycle in the tracker UI and the injected line. Defaults to the shape's `label`, else `"cycle"`. **(v2)** Part of the cycle's identity (§3.8). |
| `startDay` | int ≥ 1 | no | **The cycle day this character is on at story day 1** — an anchor, deliberately the same shape as the Scene Tracker's `weekdayStart` ("the weekday Day 1 falls on"). Omitted ⇒ 1. Authoring note: a world that wants "she is mid-luteal when play opens" sets the day that falls there; the producer computes it from the phase list at build time so the consumer never has to resolve names. **(v2)** Ignored on a follower. |
| `phases` | array | yes in schema 1 | Ordered list of phases, each with a duration. See §3.5. **(v2)** Required unless `shape` supplies them. |
| `shape` | string | no | **(v2)** A shape name (§3.2). |
| `follows` | string | no | **(v2)** A clock `id` (§3.3). The cycle takes its timing from that clock: its phases carry `during` instead of `days` (§3.5), and it has no anchor of its own. Mutually exclusive with `shape` (a shape's phases carry `days`). |
| `inject` | `"present"` \| `"always"` \| `"never"` | no | **(v2)** §4.2. Default `"present"`. |
| `concealed` | bool | no | **(v2)** §4.3. Default `false`. |

### 3.5 Phases

Each phase is `{ "name": string, "days": int ≥ 1, "note": string? }` in schema 1.

- **Order in the array is the order of the cycle.** The last phase wraps to the
  first.
- **Total cycle length is the sum of `days`** — not declared separately.
  Durations rather than day ranges make gaps and overlaps structurally
  impossible, so there is no tiling to validate and no day that can fall outside
  a phase.
- `name` is free text; the consumer never interprets it, only displays and
  injects it. **(v2)** Names are **unique within one phase list** (followers map
  onto clock phases by name, and lead-ins refer to "the next phase").
- `note` is the optional per-phase behavioral index (§1.4). **Keep it to one
  line.** It is injected on every turn the phase is active, so it pays rent
  continuously. Write what colors behavior, not a paragraph of physiology — the
  register rule that governs the Intimacy Architect's embodied baseline applies
  here for the same reason: this text reaches the model's context and the model
  echoes the register it is given.

**(v2) Additional phase fields:**

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `during` | string[] | followers only | The clock phase names this follower phase covers. Replaces `days` on a follower; a phase with both `days` and `during` is malformed. Across one follower's phases, each clock phase name appears **at most once**; clock phases no follower phase covers leave the follower **dormant** (§3.7.3). Covering every clock phase is allowed but not required. |
| `tags` | string[] | no | Machine-readable facts about the phase (§3.6). |
| `lead` | `{ "days": int ≥ 1, "note": string }` | no | A **lead-in**: for the last `days` story days before this phase begins, `note` is appended to the line of whatever phase (or dormant state) precedes it (§3.7.4). For anticipation — premenstrual signs, a lycan feeling the moon fill. Tags never apply during a lead-in; the phase has not started. |
| `window` | `{ "times": string[], "outside": string? }` | no | A **time-of-day window**: the phase is fully in force only while the Scene Tracker's time of day is one of `times` (§3.7.5). Outside the window, the phase's tags are inactive and `outside` replaces `note` in the line (omitted ⇒ the phase name and countdown only). For a turn that happens at moonrise, not all day. |

> **The time-of-day vocabulary** (settled 2026-12-23). `window.times` uses the
> Scene Tracker's seven names: `Dawn`, `Morning`, `Noon`, `Afternoon`,
> `Evening`, `Night`, `Midnight`, compared ignoring case. The hours each one
> covers are `RESOLUTION.md` §5.3. `Midnight` is not part of `Night`, so a phase
> that holds all night names both. The tracker's time field is free text: a time
> given as a number ("4PM") counts as the name whose hours it falls in, and any
> other text is an unknown time (§3.7.5).

### 3.6 (v2) Tags

Tags are the only phase content the consumer interprets. They exist so the fork
can **enforce** a phase rather than only describe it. A tag is a declaration of
fact about the body during the phase; **what the fork does with it is
fork-owned** and specified in the contract for that mechanic (dice, stats,
resolution), not here. This contract specifies only what each tag *means*.

**Reserved vocabulary:**

| Tag | Means | Example consumers (not specified here) |
| --- | --- | --- |
| `fertile` | Conception is possible in this phase. A phase without it is not fertile. A cycle with no `fertile` tag anywhere makes no fertility claim at all. | A conception roll after intimacy (`DICE_ORACLE.md`, `RESOLUTION.md`) |
| `heat` | Estrus: compulsive sexual appetite as a bodily state, not a mood. Distinct from `fertile` — a species may be in heat without being fertile, or fertile without heat. | Rendering pressure; resisting it as a check |
| `transformed` | The character's body is not its ordinary form. What the form is lives in `note`. | Swapping a stat block or capability set (`RPG_STATS.md`); refusing attempts the form cannot make (`OUTCOME_AUTHORITY.md`) |
| `impaired` | The character functions below their baseline — pain, exhaustion, sickness. Severity lives in `note`. | A modifier on rolls (`RESOLUTION.md` §4) |

- **Unknown tags are carried and ignored.** A world may add its own; the
  consumer stores them on the derived state so a later mechanic can read them,
  and acts on none of them. A world-specific tag should be prefixed `x-`
  (`x-silvered`) so it can never collide with a future reserved tag.
- **Tags cross phase boundaries by repetition.** A fertile window that spans the
  end of the follicular phase and ovulation is two phases both tagged `fertile`
  (the example in §3 splits `late follicular` out for exactly this). Durations
  stay non-overlapping; attributes do not have to be.
- **A tag is in force only while its phase is fully in force** — not during a
  lead-in, not outside a window, not while the cycle is suspended (§4.1).
- **A tag never reaches the prompt as a token.** The model sees the note; the
  fork reads the tag. Writing `transformed` into a note to "make sure" the model
  knows is unnecessary and leaks mechanics vocabulary into prose.

### 3.7 Phase derivation

#### 3.7.1 Schema 1 — a cycle with whole-day phases

Given the tracker's day counter `day` (1-indexed; `0` means day tracking is off):

```
length   = sum(phases[].days)
cycleDay = ((day - 1 + startDay - 1) mod length) + 1
```

then walk `phases` accumulating durations until the running total reaches
`cycleDay`; that phase is the current one.

This is **stateless derivation, not stored advancement** — the same shape as the
weekday and the anchored month. Nothing to persist, nothing to drift, and a user
who corrects the day counter gets a corrected cycle for free. `day === 0` ⇒ no
cycle is derived or injected, matching how the tracker already suppresses the
weekday and calendar month when day tracking is off.

#### 3.7.2 (v2) A clock with a `period`

When a clock declares `period` (P), its phases keep their proportions and are
scaled onto P; `startDay` stays a cycle day in the unscaled list:

```
L        = sum(phases[].days)
P        = period            // omitted ⇒ L, which reduces exactly to §3.7.1
t        = ((day - 1) + (startDay - 1) * P / L) mod P      // real-valued position, 0 ≤ t < P
cycleDay = floor(t * L / P) + 1                             // 1..L
```

and the phase walk is as §3.7.1. Over a long chat a 29.53-day moon stays within
a day of its true phase instead of drifting ~5–7 days a year. The consumer must
compute `t` so that integral cases produce exact results (e.g. evaluate
`((day - 1) * L + (startDay - 1) * P) mod (P * L)` in a form that does not
accumulate floating-point error); derivation remains stateless.

#### 3.7.3 (v2) A follower

A follower has no anchor of its own. Derive its clock's current phase name (per
§3.7.1 / §3.7.2); the follower's current phase is the one whose `during`
contains that name. If none does, the follower is **dormant**: no phase, no tags,
no note — and no line unless a lead-in applies (§3.7.4). A suspended or missing
clock leaves every follower dormant.

The follower's "day of" position in the injected line is the clock's
(`moon full, day 15 of 29`), because the follower has no length of its own.

#### 3.7.4 (v2) Countdown and lead-ins

For any derived state S (a cycle phase, a follower phase, or dormant):

```
k = the smallest integer k ≥ 1 such that state(day + k) ≠ state(day)
```

computed by stepping the derivation forward (bounded by the cycle or clock
length + 1; a state that never changes — a follower covering every clock phase
with one phase — has no `k` and shows no countdown). `k` is the **countdown** to
the next state, and the next state's name is the one at `day + k`.

If the next state is a phase with a `lead`, and `k ≤ lead.days`, the lead-in is
active: `lead.note` is appended to the current line, and a dormant follower gets
a line it would otherwise not have. A lead-in adds no tags.

Defining the countdown by stepping rather than by arithmetic on cumulative
durations is deliberate: one definition covers whole-day cycles, scaled clocks,
and followers alike.

#### 3.7.5 (v2) Windows

A phase with a `window` is fully in force only when the Scene Tracker's current
time of day is in `window.times`. Outside the window: the phase is still the
current phase (the countdown, display, and UI are unchanged), its tags are
inactive, and `window.outside` replaces `note`.

In a world with the RPG layer, the fork's clock writes the tracker's day and
time (`RESOLUTION.md` §5.2), and windows follow it.

When time-of-day tracking is off or unknown, the window is **ignored** — the
phase is treated as in force all day, which is exactly schema-1 behavior. A
window narrows a phase; it never makes a world that does not track time of day
lose the phase entirely.

### 3.8 (v2) Identity and uniqueness

A cycle's identity is **`(subject, label)`**, where `subject` is the resolved
`id` or `"user"` and `label` is the resolved label after defaults. Two cycles on
one character must differ in label (`"cycle"` and `"the turn"`). A duplicate
identity is dropped with a console warning; the first one in array order wins.
This is the key under which the tracker stores, displays, suspends, and edits a
cycle, and the key a later contract (e.g. a pregnancy suppression) would name.

Clocks are identified by `id` alone, in their own namespace.

### 3.9 (v2) `{{user}}` cycles

`subject: "user"` gives `{{user}}` a cycle — the common case being a player who
is the lycanthrope. The state is tracked and derived exactly as for an NPC, and
tags apply to `{{user}}`'s body (the fork owns that state, not the model, so
this is the same kind of thing as tracking their health).

**The bright line (CLAUDE.md principle #14) binds every `note`, `lead.note`, and
`window.outside` on a `{{user}}` cycle:** written as what *others* can perceive —
*"Their eyes catch the light amber; dogs will not settle near them"* — never as
what `{{user}}` does, feels, or wants — never *"You feel the hunger rise and
can barely hold it back."* The human authors `{{user}}`'s response; the line
supplies the fact the world reacts to. A producer validates this with the same
mood-and-subject discriminator the Editor applies to the protagonist lorebook
(Step 5.7).

---

## 4. Consumer behavior (normative for the consumer)

Schema-1 behavior is **implemented**; items marked **(v2)** are not. Function
names are given so a reader can check the behavior against the code rather than
trusting the prose.

### 4.1 Seeding, derivation, storage

- **On a pristine scene record**, read the carrier and store the cycle
  definitions — the anchor and phase list, **not** a current position. Never
  touch a non-pristine record. (`maybeSeedBodyCyclesFromWorld`, bound to
  `CHAT_CHANGED` beside the calendar seed, with the same post-`await` re-check.)
  **(v2)** Clocks are seeded in the same pass into their own `SceneData.clocks`;
  shapes are expanded at seed time and not stored.
- **Derive** the current phase per §3.7 whenever the block is built. No
  advancement code and no counter of its own. (`cycleDayForDay`, `cyclePhaseFor`.)
  **(v2)** Derive clocks before followers.
- **Never scan for it.** `ScenePerson`'s existing fields (`health`, `condition`,
  `clothing`, `mood`, `lastLocation`) are populated by asking the model in the
  scan prompt. A cycle is the opposite kind of value: derived, not observed. It
  **must not** be added to the scan JSON, or the model's guess will overwrite the
  arithmetic — the failure §1.2 exists to prevent. This is a requirement on the
  consumer, not a suggestion. **(v2)** The same holds for clocks, tags, and
  windows: the scan supplies time of day; it never supplies a phase.
- **Store definitions outside the presence roster.** The scene roster (`present`)
  is spliced on removal, rebuilt from scan results, and pruned by missed scans, so
  a cycle attached to it would vanish when the character left the scene. Cycle
  definitions outlive presence and live in their own `SceneData.cycles`.
- **Suspension** — a per-cycle `suspended` flag the user toggles (§7). A
  suspended cycle is not derived, not injected, and contributes no tags.
  **(v2)** Clocks can be suspended too; a suspended clock leaves its followers
  dormant.
- **(v2) Expose active tags** on the tracker's derived state, per `(subject,
  label)`, so a fork mechanic can ask "is this character `transformed` right
  now?" without re-deriving. Only tags in force (§3.6) are exposed.
- **Expose it in the UI** next to the per-person fields: the derived phase
  (read-only, because it is derived), the editable anchor, and the suspend
  toggle. Because the phase derives from the day counter, a date edit repaints it.
  **(v2)** Clocks get their own row beside the weekday; followers show their
  clock's name in place of an anchor (they have none to edit); concealed cycles
  are visible in the UI like any other — the user is the author, not a character.

### 4.2 (v2) Injection scope

Schema 1 injects every active cycle every turn. Schema 2 adds `inject`:

| Value | Meaning |
| --- | --- |
| `"present"` | Default for cycles. Inject only while the cycle's subject is in the scene roster (`present`). |
| `"always"` | Default for clocks. Inject whenever active, present or not — for state that matters off-screen (the moon; a pack whose full-moon absence is itself the plot). |
| `"never"` | Track and expose tags, but never inject a line. For a clock that only drives followers, or a cycle a mechanic reads but the prose does not need. |

Presence-scoping is what keeps a large sandbox cast affordable and keeps absent
characters out of the scene; the line costs tokens every turn it is injected.
Tags are exposed regardless of `inject` — scope governs the prompt, not the
state.

### 4.3 (v2) Concealed cycles

The scene-state block is narrator knowledge, and the model tends to surface what
it is told. A `concealed: true` cycle's line ends with this framing, verbatim:

```
Concealed: no one present knows this unless the story has shown them learning it.
```

That is the floor. The authoring rule carries the rest: a concealed cycle's
notes are written as **what an observer could perceive without knowing the
cause** — *"Short-fused, eats too much, sleeps badly"*, not *"Her wolf is close
to the surface."* The world's hidden-information rules (Tier 3) govern when the
secret may come out; this framing only stops the line itself from being the leak.

### 4.4 Injected line

Inject a compact line while active. Schema 1 (implemented):

```
[Anna Larsson — cycle: luteal (day 21 of 28). Sore, tired, wants contact without performance.]
```

**(v2)** The exact formatting is consumer-owned; the **content elements** are
normative, in this order: subject display name (cycles) or clock label (clocks);
cycle label; current phase name or `dormant`; position (`day d of L`, or for a
follower the clock's phase and position); the countdown to the next state when
there is one (§3.7.4); the note — or `window.outside` outside a window; any
active lead-in note; the concealment framing when concealed. Illustrative:

```
[Moon: full (day 16 of 29; waning gibbous in 2 days). Bright enough to read by; dogs will not settle.]
[Anna Larsson — cycle: luteal (day 21 of 28; menstrual in 8 days). Sore, tired, wants contact without performance.]
[Anna Larsson — cycle: luteal (day 27 of 28; menstrual in 2 days). Sore, tired, wants contact without performance. Bloated and irritable; knows what is coming.]
[Mira Voss — the turn: restless (moon waxing gibbous, day 13 of 29; turned in 2 days). Short-fused, eats too much, sleeps badly. Senses sharpen; checks the sky more than she means to. Concealed: no one present knows this unless the story has shown them learning it.]
[Mira Voss — the turn: turned (moon full, day 15 of 29; spent in 3 days). Counts the hours to moonrise; flinches when touched. Concealed: no one present knows this unless the story has shown them learning it.]
```

On the moon's crescent and quarter days Mira's turn is dormant and gets no line
at all (§3.7.3). The last line is the afternoon of a full-moon day: the phase is current but its
night window is not, so the outside note shows and `transformed` is not in
force. At nightfall the same line carries the phase note and the tag applies.

Injection placement is already solved for the block as a whole: the Scene Tracker
injects one assembled block under its own `setExtensionPrompt` key with
user-configurable position, depth, role, and interval. A cycle line is a
contribution to that block, not a new injection point — so this contract
specifies no depth, position, or cadence of its own.

---

## 5. Graceful degradation

### 5.1 General

Absence never errors, matching every other seam in `WORLD_FORGE_SYNC.md`:

- No `[[BODY_CYCLES]]` entry, a disabled entry, unparseable JSON, or empty
  `cycles` and `clocks` ⇒ nothing is seeded. Every existing world is unaffected.
- **`day === 0`** (day tracking off) ⇒ no cycle or clock is derived or injected,
  even with a valid carrier. Cycles are opt-in behind the day counter the user
  already controls.
- A malformed cycle (missing `id` or `phases`, empty `phases`, a phase with
  `days < 1`) is dropped with a console warning; the remaining cycles still seed.
- A `startDay` beyond the total length wraps rather than erroring (the modulo in
  §3.7 handles it); a non-integer or `< 1` value falls back to 1.
- A missing `note` simply means nothing extra is injected for that phase.
- An `id` that resolves to nobody in the world seeds a definition the tracker can
  show and the user can delete. Not an error.
- Unknown fields are ignored. The consumer is forward-compatible on `schema`.
- Because the carrier is seed-only, a world that adds, removes, or edits cycles
  after a chat has started changes nothing in that chat — the same trade-off
  `[[WORLD_CALENDAR]]` already makes, with the same remedy: edit it in the UI.

**(v2) additional cases**, each dropping only the offending item with a console
warning:

- A `shape` that names no shape; a `follows` that names no clock; both `id` and
  `subject`, or neither; both `follows` and `shape` ⇒ the cycle is dropped.
- A clock with a malformed phase list, or an `id` duplicating another clock ⇒
  the clock is dropped; its followers are then dropped by the rule above.
- A follower phase with `days`, or a non-follower phase with `during`; a clock
  phase name appearing in two follower phases; a `during` entry naming no clock
  phase ⇒ the cycle is dropped (a half-mapped follower would derive wrongly,
  which is worse than not deriving).
- Duplicate phase names within one list ⇒ the list (and so its owner) is dropped.
- A `period ≤ 0` or non-numeric ⇒ ignored (the clock uses the sum of `days`).
- A duplicate `(subject, label)` ⇒ the later cycle is dropped (§3.8).
- `lead.days < 1`, a `lead` with no `note`, or a `window` with empty `times` ⇒
  that field is ignored; the phase still seeds.
- A tag that is neither reserved nor `x-`-prefixed is kept (it is still a fact
  the world asserted) but logged once, since it is likely a typo of a reserved
  tag.

### 5.2 (v2) A schema-1 consumer reading a schema-2 payload

This is the case that decides the emission rule in the status note, so it is
stated precisely. Under schema 1's "unknown fields are ignored" and "malformed
cycle is dropped":

| Schema-2 content | What a schema-1 consumer does | Safe? |
| --- | --- | --- |
| `shapes`, `clocks` | Ignored | Yes — clock lines are simply absent |
| A cycle using `shape` (no `phases`) | Dropped as missing `phases` | Yes |
| A follower (`during`, no `days`) | Dropped as `days < 1` | Yes |
| A `subject: "user"` cycle (no `id`) | Dropped as missing `id` | Yes |
| `tags`, `lead`, `window` | Ignored — note injected all day, no countdown | Yes — schema-1 behavior |
| `inject: "present"` / `"never"` | Ignored — injected every turn | Costly, not wrong |
| **`concealed: true`** | **Ignored — injected with no concealment framing** | **No — this is the leak §4.3 exists to stop** |
| Second cycle on one character | Dropped, whatever its `label`: the first with that `id` wins (§2) | Yes — less than asked for |

Hence: no `concealed` cycle may be emitted until the consumer implements schema 2,
and a second cycle per character should not be, since it would never be seen.
Everything else degrades to "less than asked for" rather than "wrong."

---

## 6. Producer conformance (World-Forge agents) — **schema 1 in force**

> **Schema 1 is in force for the producer; the schema-2 items below are not.**
> The pipeline elicits, records, emits, and validates schema-1 cycles: World Seed
> §2i, the Interviewer's Section 2 question, the Refiner's
> `**Body Cycles (Scene Tracker seed):**` record line in Master Design Section 1,
> the Architect's §6 carrier block, Editor Step 4.8b, Compiler Step 7.10, and
> `check_body_cycles` in `tools/validate_export.py`. It emits **schema-1 payloads
> using only schema-1 fields**, as the status note requires. That settles the
> wording this section used to carry ("target schema 2, emitted under the §5.2
> restriction"): the specs describe and emit schema 1 only, so nothing in them
> names a field a producer may not yet emit. Each item below marked **(v2)**
> becomes binding when schema 2 is ratified and the consumer implements it;
> wiring it then is a revision of the same seven sites.
>
> **The policy question, answered: opt-in, the user names the characters.** The
> Interviewer asks once whether anyone's body runs on a rhythm the story should
> track, and records only the characters the user names. Nothing is proposed by
> default (not for every intimate character, and not a moon for every
> lycanthrope world), and no downstream agent may add a cycle the seed did not
> name. The same answer will govern world clocks under schema 2.
>
> **Schema-1 limits the pipeline holds** (each closes a §5.2 hazard or a missing
> rule): at most one cycle per character; no `{{user}}` cycle (the protagonist's
> rhythm goes into the protagonist section as world-facing fact); no concealed
> condition (left in the character's lorebook, since the line is plain narrator
> context); a shared rhythm is authored as identical phases and opening points on
> each character. The adults-only rule applies to any note that touches sexual
> appetite.

The producer checklist (unmarked items are in force for schema 1; **(v2)** items wait for schema 2):

- [x] (If the world wants cycle support) exactly one `[[BODY_CYCLES]]` entry in
      the **World (Tier 1) lorebook**, **enabled** (`disable: false`) and inert
      (`key: []`, `constant: false`).
- [x] `schema: 1`, carrying schema-1 fields only (§5.2).
- [x] `id` derived by the `MEMORY_CONTRACT.md` §4 slug rule from the same
      canonical name the NPC manifest uses — never a UID, never a display name.
      A world emitting cycles also emits an `[[NPC_MANIFEST]]` carrying that id,
      or the consumer has no reliable slug → roster-name join (the Compiler halts
      on a cycle id no manifest npc carries; the validator re-checks it across
      the export set).
- [x] At most one cycle per character, and none for `{{user}}`.
- [x] `phases` ordered, each with `days ≥ 1`.
- [x] Each `note` is one line, written in observable register rather than
      clinical vocabulary.
- [x] `startDay` reflects where the character actually is at the world's opening
      moment — an authored dramatic choice, not a default. The producer (the
      Refiner) resolves any "starts mid-luteal" intent into the integer at build
      time.
- [x] Cycles only for the characters the user opted in (policy above).
- [x] `tools/validate_export.py` has a `check_body_cycles` (WARN-only, matching
      `check_world_calendar` / `check_dice_tables`): carrier flags, JSON parse,
      `schema: 1` with no schema-2 fields, slug validity and uniqueness, non-empty
      ordered phases, `days ≥ 1`, one-line notes, `startDay` in range, plus the
      export-set cycle-id → manifest-npc join.
- [ ] **(v2)** `{{user}}` uses `subject: "user"`, never a slug of the
      protagonist's name.
- [ ] **(v2)** Phase names unique per list; on a follower, `during` names
      existing clock phases with no clock phase claimed twice.
- [ ] **(v2)** `window.times` uses only the seven time-of-day names (§3.5).
- [ ] **(v2)** `lead.note` and `window.outside` follow the note rules; on a
      concealed cycle every line is observable **without the cause**; on a
      `{{user}}` cycle, what others perceive and never what `{{user}}` does or
      feels (§3.9).
- [ ] **(v2)** A moon clock's `startDay` (where it is at the opening moment);
      for a world on a real calendar (`[[WORLD_CALENDAR]]`) it may be computed
      from the calendar's start date against a known new moon.
- [ ] **(v2)** Shared rhythms are clocks with followers — never several
      characters each carrying a copy of the same moon. (Under schema 1 the
      pipeline authors identical copies, which is the gap clocks close.)
- [ ] **(v2)** Tags are drawn from the reserved vocabulary (§3.6) or
      `x-`-prefixed, and a tag is never written into a note.
- [ ] **(v2)** `inject` set deliberately: `"always"` only where off-screen state
      matters.
- [ ] **(v2)** `check_body_cycles` extends to shape and clock references,
      follower `during` validity, `(subject, label)` uniqueness, and tag
      vocabulary.

---

## 7. Deferred by design

The following are **runtime state owned by the Scene Tracker**, deliberately
absent from schema 2. The strategy is to let the seed stabilize in play and add
producer-side declarations only where experience shows the world genuinely knows
something the tracker cannot.

- **Suppression — pregnancy, contraception, illness, magic, age.** A cycle that
  keeps ticking through a pregnancy is precisely the "tracks wrongly" failure
  §1.2 argues against, so this must be handled — but as **tracker state**, not
  producer data. Suppression begins from something that happened in *this* chat,
  which a world file cannot know. Since §3.7 is stateless derivation, suppression
  is the one piece of genuinely *mutable* per-chat cycle state: a suspend flag
  (and later, perhaps, an override phase) stored in the scene record and honored
  ahead of the derivation.
  **Implemented in v1 as exactly that and no more:** a per-cycle `suspended` flag
  the user toggles in the Scene Tracker, which stops the cycle being derived or
  injected. It does **not** assert why. A world that wants the model to *know* a
  character is pregnant uses the roster's existing `condition` field, which is
  already scanned and already injected — so v1 needs no new state for the common
  case.
- **Pregnancy as a tracked progression — direction recorded, not built.**
  Pregnancy is not a cycle: it is a phase list that does **not** wrap
  (trimesters, then a birth) and whose anchor is set **during the chat**, not by
  the world. It is the most likely candidate for the **second supplementary
  state** that §7.1 names as the trigger for a generic carrier, and should be
  decided there rather than bolted on here. The expected shape, for when it is:
  a producer-declared, non-repeating track (`repeat: false`) in the same
  phase/duration/tag vocabulary as this contract, started by a runtime event
  that sets its anchor to the current day, and which suspends a named cycle by
  its `(subject, label)` identity (§3.8) for its duration. Until then: the
  suspend flag plus `condition`.
- **Irregularity and variance.** Deterministic regularity is the honest
  simplification for a fiction tool. If play shows it matters, variance belongs
  in the tracker's derivation, not in the seed. (A clock's `period` is not
  variance — it is a fixed, true length.)
- **Model-reported phase transitions.** Never. A transformation the model
  narrates early does not move the clock; the fork owns the state (§4.1). How
  the fork reconciles narration that contradicts a tag is `OUTCOME_AUTHORITY.md`
  territory.

### 7.1 Cycle-specific carrier vs. a generic supplementary-state seed — decided, with a trigger

**Decision: keep `[[BODY_CYCLES]]` cycle-specific.** Generalizing now would
mean deriving a generic shape from one real case and one imagined one, which is how
a carrier ends up fitting neither. The Scene Tracker's per-person record is
extensible (`health`, `condition`, `clothing`, `mood`, `lastLocation` today) and
cycles are its first *world-seeded* addition. Schema 2's clocks do not trip the
trigger: they are the same kind of thing — anchor-plus-counter derived state —
seeded by the same carrier.

**The trigger for revisiting is explicit: the second supplementary state that
wants a world-level seed** — pregnancy being the likeliest (§7). At that point
prefer folding both into one `[[TRACKED_STATE]]` carrier with a typed payload
over adding a third marker token — three carriers reading the same scene record
is the point at which the per-carrier boilerplate outweighs the clarity of
separate markers.

The axis that would govern such a carrier, and that cycles clarified: **scanned**
state (what the model observes each turn — mood, clothing) and **derived** state
(what the tracker computes from the counter — weekday, month, cycle, clock) are
different kinds of thing. Only derived state needs a world-level seed at all;
scanned state needs nothing from the producer. A generic carrier should seed
derived state only.

---

## 8. Relationship to the other contracts

| Concern | Governed by |
| --- | --- |
| NPC manifest, facets, stable ids, turn tag, scenes registry | `MEMORY_CONTRACT.md` |
| Director-card tag, alias coverage, `</style_contract>`, `[[WORLD_CALENDAR]]` | `WORLD_FORGE_SYNC.md` |
| `[[DICE_TABLES]]` carrier, roll-table payload, dice-oracle injection | `DICE_ORACLE.md` |
| What a stat sheet, a form swap, or a modifier does with a tag | `RPG_STATS.md`, `RESOLUTION.md` (both drafts) |
| Narration that contradicts tracked state (a turn the model writes early) | `OUTCOME_AUTHORITY.md` (draft) |
| `[[BODY_CYCLES]]` carrier, cycle and clock seed payload, phase tags | this document |

All are independently versioned. `[[BODY_CYCLES]]` reuses four existing
conventions on purpose — `[[WORLD_CALENDAR]]`'s enabled-but-inert carrier flags,
its pristine-record seeding, its anchor-plus-counter derivation shape, and
`MEMORY_CONTRACT.md`'s stable slug id space — so producers have one rule to
remember and consumers one code path to maintain.

It depends on `[[WORLD_CALENDAR]]` only indirectly: the calendar seeds the day
counter a cycle derives from, but the two are independent seeds and a user who
sets the day by hand gets cycles with no calendar carrier present. **(v2)**
Windows depend on the Scene Tracker's time of day, and degrade to schema-1
behavior without it (§3.7.5).
