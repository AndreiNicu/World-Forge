# RPG Stats Contract — `[[RPG_STATS]]`

**Status:** Draft · **Version:** 0 · **Last updated:** 2026-12-24

> **Shared contract — canonical source of truth:**
> [`AndreiNicu/World-Forge`](https://github.com/AndreiNicu/World-Forge) → `contracts/RPG_STATS.md`.
> Copies in other repositories (including the SillyTavern fork) are mirrored
> **read-only**. Do not edit a copy — edit the canonical file, then run the
> contract sync (`scripts/sync-contracts.sh`). A CI drift check keeps every copy
> byte-identical to this canonical version.
>
> **Draft — neither side exists yet.** Nothing in the SillyTavern fork reads this
> carrier, no World-Forge agent spec references this document, and producers
> **must not** emit a `[[RPG_STATS]]` entry yet. This file is a design agreement,
> kept here so the producer pipeline and the fork's RPG layer are built against
> one shape rather than two. Payloads written against it carry `schema: 0`, and
> `0` is explicitly unstable: the first established version will be `1`, and a
> consumer must not treat a `0` payload as a compatibility promise.
>
> **Intended order** (the same one `BODY_CYCLES.md` followed): settle the shape
> here, build the consumer against a **hand-authored** carrier, and only then wire
> the producer pipeline (§6). The producer wiring touches seven pipeline files and
> should not start while the shape is still moving.

This document specifies the **RPG stats** channel between the World-Forge producer
pipeline and the SillyTavern fork's RPG layer (consumer): the world's stat system,
its item catalog (including weapons, magazines, and ammunition), the **starting
sheets** of `{{user}}` and the cast, the **bestiary** of things that can be
fought, and a small **economy** (currency, prices, vendors). It is the "character-state channel"
`DICE_ORACLE.md` §7.3 anticipated, specified on its own rather than accreted onto
the stateless oracle.

| Side | Component | Repo / path |
| --- | --- | --- |
| **Producer** | World-Forge agent pipeline (Interviewer, Refiner, Architect, Editor, Compiler) | [World-Forge](https://github.com/AndreiNicu/World-Forge) — **not wired** |
| **Consumer** | SillyTavern fork — RPG layer (component name TBD) | `AndreiNicu/SillyTavern` — **not built** |

---

## 1. Purpose and scope

### 1.1 The problem

An RPG world needs numbers that carry forward: `{{user}}` takes damage in one
fight and is still hurt in the next; a carbine looted in chapter two is still in
the pack in chapter five; a permanent serum raises max HP for the rest of the
campaign. A language model cannot hold that state. It will drift HP between
messages, forget items, and quietly heal a character who should be limping. The
failure is silent and compounds, which is the same argument `BODY_CYCLES.md` §1.2
makes for derived state.

So the numbers live **outside the model**, in the fork. The model narrates
*from* the state it is shown and reports what happened; the fork does the
arithmetic, rolls the dice, and remembers.

### 1.2 Who owns what — the world seeds, the fork tracks

The line this contract draws, and the one every section below follows:

**World Forge authors starting values, once, at build time.** The stat system,
the item catalog, each character's starting build, and the bestiary. These are a
snapshot of the world at its opening moment. `{{user}}` starts at 100 of 150 HP
because the World Seed says they just woke from a coma. That is an authored
decision with a stated reason, not a default.

**The fork owns every value that changes in play.** It copies the starting
sheets into a per-chat campaign state when a chat begins, keeps a temporary
working copy during combat, commits changes at defined points, logs rolls, and
resolves loot. **A new chat resets to the world's starting values.** The
producer's carrier is never written back to and never read as live state.

**The model tells the story, never the totals.** Its reply may say that `{{user}}`
fell or that Maya fired; the fork reads that and does the counting (§4.6). It is
never asked to maintain a running HP figure.

This split is what makes re-export safe. Revising a world (new item, rebalanced
enemy) changes the *starting* values for new chats. It never rewrites a running
campaign.

### 1.3 What this contract is not

- **Not the dice oracle.** `[[DICE_TABLES]]` stays stateless and ephemeral
  (`DICE_ORACLE.md` §1). Rolls that read a stat or whose result persists belong
  here, not there (`DICE_ORACLE.md` §7.2–7.3).
- **Not Scene Tracker supplementary state.** `BODY_CYCLES.md` §7.1 names a
  trigger — "the second supplementary state that wants a world-level seed" —
  for folding carriers into a generic `[[TRACKED_STATE]]`. This contract does
  **not** trip it. Cycles are *derived* state computed from a counter. RPG stats
  are *mutable* campaign state with commits, a working copy, and a roll log: a
  separate subsystem, as `DICE_ORACLE.md` §7.3 says.
- **Not lore.** The carrier is machine data. What a Shambler *is* — its origin,
  how people talk about it — stays in the Tier 1 species entry. A bestiary
  entry's `note` carries only what matters in a fight (§3.5), and does not
  restate the lore entry.
- **Not combat rules.** v0 defines what a character *has*, and the
  bookkeeping of what they carry: rounds loaded, magazines full or empty, a
  blade's wear, money in the pocket (§3.8–§3.11). It also carries the data the
  enemy side of a fight runs on: a bestiary entry's attacks, speed, and tactics
  (§3.5), the weapon and armor numbers the core roll reads (`combat`, §3.3),
  and a world's stress settings (§3.2). How that data resolves lives in
  `RESOLUTION.md` §3–§5.

### 1.4 Arc and sandbox

The carrier is mode-agnostic. Arc and sandbox worlds use the same payload. The
fork's lifecycle (§4) runs per chat and does not depend on arc state.
Arc-gated spawns are deferred (§7).

---

## 2. The carrier: one `[[RPG_STATS]]` world-info entry

One world-level World Info entry in the **World (Tier 1) lorebook** whose
`comment` contains the marker token `[[RPG_STATS]]`; its `content` is a single
JSON object (§3). At most one per world. If several are present, the first
returned by the consumer's sorted-entries read wins.

> **Carrier flags — the same convention as `[[WORLD_CALENDAR]]`
> (`WORLD_FORGE_SYNC.md` §5.2), `[[DICE_TABLES]]` (`DICE_ORACLE.md` §2) and
> `[[BODY_CYCLES]]` (`BODY_CYCLES.md` §2).** The existing world-forge readers
> filter `getSortedEntries()` with `!e.disable`, and this consumer is expected
> to follow the same pattern. The entry MUST therefore be **enabled**
> (`disable: false`) and kept **inert** so it never reaches the prompt: `key: []`
> and `constant: false`. Raw stat JSON in the prompt would cost tokens and invite
> the model to treat starting values as current ones.

**Seeding semantics.** Read when a chat's RPG state is **pristine** (no campaign
state yet), and never again for that chat (§4.1). Hand-editing the carrier and
starting a new chat is the supported authoring loop.

---

## 3. Payload

Annotated shape (JSONC for readability; the carrier itself is strict JSON — see
the worked example in §8):

```jsonc
{
  "schema": 0,                         // Draft. Unstable until 1.
  "system": {                          // the world's rules of the game (§3.2)
    "resources": [
      { "key": "hp", "label": "HP", "min": 0, "cap": 999,
        "atZero": { "default": "dead", "persona": "downed", "npc": "downed" } }
    ],
    "attributes":     [ { "key": "str", "label": "Strength", "min": 1, "cap": 99 } ],
    "proficiencies":  [ { "key": "rifles", "label": "Rifles", "maxRank": 5 } ],
    "equipmentSlots": [ { "key": "main", "label": "Main weapon" } ],
    "currency": { "item": "dollar", "symbol": "$" },          // money is an item (§3.10)
    "refill": { "outOfCombat": "free",                        // refilling magazines (§3.8.4)
                "inCombat": { "outcomes": { "success": "full", "partial": "half", "fail": "none" } } },
    "pricing": { "condition": { "floor": 0.2, "broken": 0.05 } },   // value follows wear (§3.10.1)
    "carry": { "unit": "kg",                                  // weight limit and encumbrance (§3.13)
               "tiers": [ { "atPct": 60, "state": "burdened", "note": "Slower on foot; tires faster." } ] },
    "stealth": { "check": "stealth" },                        // what stealth and evasion roll (RESOLUTION §3.3a)
    "exertion": { "resource": "stamina",                      // what running costs (RESOLUTION §3.7d)
                  "costs": { "dash": 10, "disengage": 5 }, "recoverPerExchange": 3 },
    "rest": { "minHours": 1, "hpPerHour": 2 },                // what a quiet wait gives back (RESOLUTION §3.7g)
    "travel": { "table": "roads", "perHour": 0.06, "defaultHours": 1 },  // what a journey meets (§3.15)
    "time": { "start": "14:00", "costs": { "message": 2 } },  // opening time, what play costs (RESOLUTION §5)
    "statuses": [                                             // the world's conditions (§3.14)
      { "key": "bleeding", "label": "Bleeding", "note": "Blood soaking through; leaves a trail.",
        "imposes": { "hpLoss": { "perExchange": 2, "perHour": 5 }, "trail": true },
        "treatment": [ { "tag": "bandage", "result": "clear" } ], "heals": { "hours": 1 } }
    ]
  },
  "items": [                           // the item catalog (§3.3)
    { "id": "c8_carbine", "name": "C8 Carbine", "type": "firearm.rifle", "slot": "main",
      "price": 900, "weight": 3.4, "requires": { "proficiency": "rifles", "rank": 2 },
      "ammo": { "feed": "magazine", "magazines": ["stanag_30"] },             // §3.8
      "fireModes": [ { "key": "single", "rounds": 1 }, { "key": "burst", "rounds": 3 } ] },
    { "id": "stanag_30", "name": "STANAG Magazine", "type": "ammo.magazine", "price": 25,
      "magazine": { "accepts": ["round_556"], "capacity": 30 } },
    { "id": "round_556", "name": "5.56mm Round", "type": "ammo.round", "price": 2 },
    { "id": "katana", "name": "Katana", "type": "melee.blade", "slot": "main", "price": 400,
      "durability": { "max": 100, "atZero": "broken" } },                     // §3.9
    { "id": "field_dressing", "name": "Field Dressing", "type": "consumable.medical",
      "consumable": true, "effects": [ { "resource": "hp", "delta": 20 } ], "tags": ["bandage"] },
    { "id": "medkit", "name": "Medkit", "type": "consumable.medical", "consumable": true,
      "effects": [ { "resource": "hp", "delta": 40 }, { "resource": "stamina", "delta": "full" } ],
      "use": { "inCombat": { "check": "first_aid",                             // §3.3
                             "outcomes": { "success": "full", "partial": "half", "fail": "none" } } } },
    { "id": "dollar", "name": "Dollar", "type": "currency.note" }
  ],
  "sheets": [                          // persistent individuals (§3.4)
    { "id": "user", "kind": "persona",
      "resources": { "hp": { "current": 100, "max": 150 } },
      "proficiencies": { "rifles": 4 },
      "abilities": [ { "id": "self_treat", "name": "Self-Treatment", "type": "skill" } ],
      "inventory": [ { "item": "field_dressing", "qty": 2 },
                     { "item": "stanag_30", "qty": 2, "loaded": 30 },        // copies with state (§3.11)
                     { "item": "dollar", "qty": 40 } ],
      "equipment": { "main": { "item": "c8_carbine", "mode": "single",
                               "magazine": { "item": "stanag_30", "loaded": 30 } } },
      "carry": { "max": 50, "lift": 90 }, "bodyWeight": 82,                  // §3.13
      "buildNote": "Ex-SAS, weeks in a coma. Training intact, body not." }
  ],
  "bestiary": [                        // things that are fought, instanced per encounter (§3.5)
    { "id": "shambler", "name": "Shambler", "tier": "common",
      "resources": { "hp": { "base": 40, "spread": 10 } },
      "attacks": [ { "key": "bite", "damage": 14, "reach": "melee",
                     "inflicts": [ { "status": "infected", "on": "hit", "chance": 0.2 } ] } ],   // RESOLUTION §3.4d
      "immune": ["bleeding"],
      "loot": [ { "item": "field_dressing", "chance": 0.15 } ] }
  ],
  "vendors": [                         // places and people that buy and sell (§3.10)
    { "id": "junction_trader", "kind": "fixed", "name": "Junction Trader",
      "location": "junction_market", "funds": { "base": 300, "spread": 150 },  // a place id (§3.16)
      "stock": [ { "item": "round_556", "qty": 200 } ], "buyRate": 0.5 },
    { "id": "squatter_trader", "kind": "wandering", "name": "Squatter Trader",
      "funds": { "base": 120, "spread": 80 },
      "stockTable": [ { "item": "field_dressing", "chance": 0.6, "qty": { "base": 2, "spread": 1 } } ] }
  ],
  "encounterTables": [                 // what can be met, shared by places and travel (§3.15)
    { "id": "urban_dead", "groups": [
      { "weight": 5, "spawn": [ { "entry": "shambler", "count": { "base": 2, "spread": 1 } } ] },
      { "weight": 1, "spawn": [ { "entry": "shambler", "count": 1 } ], "on": ["arrival"],
        "awareness": "unaware", "note": "Slumped in a corner, not moving yet." },
      { "weight": 1, "vendor": "squatter_trader", "on": ["arrival"] } ] }
  ],
  "scavenge": [                        // kinds of place: what they hold, their terrain, their danger (§3.12)
    { "id": "pharmacy", "name": "Pharmacy", "aliases": ["chemist", "drugstore"], "depletes": true,
      "loot": [ { "item": "field_dressing", "chance": 0.5, "qty": { "base": 2, "spread": 1 } } ],
      "encounters": { "table": "urban_dead", "arrival": 0.4, "perHour": 0.06, "noise": 0.35 } }
  ],
  "places": [                          // particular places the world names (§3.16)
    { "id": "junction_market", "name": "Junction Market", "aliases": ["Junction"],
      "encounters": { "table": "urban_dead", "noise": 0.1 } },
    { "id": "larkin_pharmacy", "name": "Larkin Pharmacy", "kind": "pharmacy" }
  ]
}
```

### 3.1 Top level

| Path | Type | Required | Meaning |
| --- | --- | --- | --- |
| `schema` | int | yes | Payload version. `0` while this contract is a draft. The consumer reads the fields it recognizes and ignores the rest. |
| `system` | object | yes | The world's stat vocabulary (§3.2). Every key used anywhere else must be declared here. |
| `items` | array | no | The item catalog (§3.3). Inventory, equipment, and loot reference items **only** by `id`. |
| `sheets` | array | yes | Starting sheets for persistent individuals (§3.4). Must contain exactly one `persona` sheet. |
| `bestiary` | array | no | Enemy types, instanced per encounter (§3.5). |
| `vendors` | array | no | Places and people that buy and sell: fixed settlement vendors and wandering vendor types (§3.10). Requires `system.currency`. |
| `scavenge` | array | no | Scavenge tables: kinds of place, with what they hold (rolled when searched), their terrain, and their encounter chances (§3.12, §3.15). |
| `encounterTables` | array | no | What can be met: groups of bestiary entries, or a wandering vendor, shared by places and travel (§3.15). |
| `places` | array | no | Particular places the world names in advance: a settlement, a landmark, the basement under a block (§3.16). |
| `jobs` | array | no | Work the world's people offer, with its pay (§3.17). |

### 3.2 `system` — the world's rules

The stat set is **world-defined**. A zombie world declares HP and firearm
proficiencies; a high-fantasy world declares HP, MP, and spell schools; a noir
world might declare Nerve and Heat. Every sheet, item, and bestiary entry uses
the same shape, and `system` decides what the keys are.

**`resources[]`** — pools on a character that go down and come back up (HP, MP,
stamina). Ammunition is **not** a resource: rounds, arrows, and magazines are
items, because they are looted, bought, sold, and loaded into a specific weapon
(§3.8).

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `key` | string | yes | snake_case, unique among resources. |
| `label` | string | no | Display label; falls back to `key`. |
| `min` | int | no | Floor for `current`. Default `0`. |
| `cap` | int | yes | World ceiling for `max`. A sheet's `max` may grow during play (§7) but never past `cap`. |
| `atZero` | string \| object | no | What reaching `min` means (§3.7). Default `"none"`. |

The consumer enforces `min ≤ current ≤ max ≤ cap` on every sheet and instance,
at seed time and after every change.

**`attributes[]`** — fixed-ish scores (Strength, Agility). Optional; many worlds
need none. Fields: `key`, `label`, `min` (default `0`), `cap`.

**`proficiencies[]`** — trained competencies with a rank (Rifles, Hand-to-hand,
First Aid, Fire Magic). Fields: `key`, `label`, `maxRank` (int ≥ 1). A sheet
holds a rank from `1` to `maxRank` per proficiency it has. An absent proficiency
means untrained.

**`equipmentSlots[]`** — where items are worn or wielded. Fields: `key`,
`label`. The slot set is world-defined like every other key. For weapons, the
**recommended default** (and the Interviewer's opening proposal, §6) is three
slots by role:

| Slot key | Role | Examples |
| --- | --- | --- |
| `main` | the main weapon | rifle, shotgun, katana, longsword |
| `secondary` | the small weapon carried alongside | pistol, revolver, dagger, machete |
| `ranged` | the non-firearm ranged weapon | bow, crossbow, throwing knives |

A slot is a **role**, not a type: a katana and a rifle are both `main`. What
kind of object a weapon is lives on the item's `type` (§3.3). Worlds that want
other roles declare them (`main_hand` / `off_hand`, `heavy`, `armor`). A longbow
archer's world may well put bows in `main`.

All four arrays use objects rather than bare strings on purpose: later versions
add fields to them (a proficiency's governing attribute, a resource's regen rule)
without a migration.

**`currency`** — optional. `{ "item": itemId, "symbol"?: string }`. Names the
catalog item that is money (§3.10). `symbol` is a display prefix for the HUD and
state block (`"$"`, `"€"`, `"₽"`); absent ⇒ the item's `name` is used. Required
when `vendors` or any `price` is present.

**`refill`** — optional. How magazines and internal-feed weapons are loaded
from loose rounds (§3.8.4):

| Field | Type | Meaning |
| --- | --- | --- |
| `outOfCombat` | `"free"` \| check object | Default `"free"`: a refill outside an encounter is a plain commit. |
| `inCombat` | `"free"` \| check object | Default: a check reading the `requires.proficiency` of the weapon being loaded (for a magazine: the equipped weapon that takes it), untrained if it has none, with outcomes `full` / `half` / `none`. |

A **check object** is `{ "check"?: key, "mod"?: int, "outcomes": { "success", "partial", "fail" } }`.
`check` names a proficiency or attribute key the roll reads (a world that wants
refilling to test Dexterity or Nerve rather than weapon training names it here);
absent ⇒ the loaded weapon's `requires.proficiency`, as above. Each outcome is
`"full"` (every magazine being refilled is filled), `"half"` (half the rounds that
would have gone in, rounded down), or `"none"` (no rounds loaded; the time is
still spent). `mod` is an authored difficulty added to the chance (default `0`).
How the roll turns a rank into success / partial / fail is the core roll
(`RESOLUTION.md` §4).

**`pricing`** — optional. `{ "condition": { "floor": 0–1, "broken": 0–1 } }`.
How wear changes what an item is worth (§3.10.1). Absent ⇒ condition doesn't
affect price.

**`carry`** — optional. Enables the weight limit (§3.13): `{ "unit": string,
"tiers": [ { "atPct": 1–99, "state": string, "note": string, "mod"?: int, "dash"?: bool } ] }`.
`unit` is a display label (`"kg"`, `"lb"`). A tier's `mod` (≤ 0, default `0`)
is added to every roll its bearer makes while it's in force
(`RESOLUTION.md` §4.2). A tier with `dash: false` forbids its bearer to dash,
which holds the whole party to a walk (`RESOLUTION.md` §3.7d). Absent ⇒ no weight tracking, and every `weight` and
`carry` field is ignored.

**`stress`** — optional. Enables stress, the body's response to danger
(`RESOLUTION.md` §4.4), on party sheets:

```jsonc
"stress": {
  "check": "nerve",                       // the proficiency nerve rolls read; absent ⇒ no one resists
  "levels": {                              // `steady` is implicit, with no modifier
    "shaken":      { "mod": -10, "note": "Hands unsteady, breathing fast." },
    "overwhelmed": { "mod": -25, "note": "Tunnel vision; fine control going." }
  },
  "outnumbered": [3, 6],                   // threat-weighted enemy:party ratios that raise to shaken / overwhelmed
  "triggers": ["outnumbered", "badlyHurt", "allyDown", "surprised"]   // default: all four
}
```

The two level keys are fixed; the world authors their `mod` (≤ 0) and `note`.
A `note` describes the body in observable register, never a feeling: it is what
the state block shows and the model renders. `check` names an ordinary
proficiency; a sheet's rank in it is its nerve, part of the authored build and
explained in `buildNote`. Absent ⇒ no stress anywhere.

**`stealth`** — optional. `{ "check": key }`: the proficiency that stealth and
evasion checks read (`RESOLUTION.md` §3.3a, §3.7b). The party rolls at the
lowest rank among its standing members, so the least quiet member decides
it. Absent ⇒ those checks read no proficiency (rank 0).

**`exertion`** — optional. Enables stamina, what movement costs in a fight
(`RESOLUTION.md` §3.7d):

```jsonc
"exertion": {
  "resource": "stamina",                  // a declared resource
  "costs": { "dash": 10, "disengage": 5 }, // spent by each party member who does it; a chase exchange is a dash
  "recoverPerExchange": 3                  // regained each exchange a character doesn't dash
}
```

At zero a character can't dash or disengage. Outside an encounter, a rest
brings stamina back to full (`rest`, below). Absent ⇒ dashing and disengaging
cost only the action.

**`rest`** — optional. What a quiet stretch gives back (`RESOLUTION.md` §3.7g):

```jsonc
"rest": {
  "minHours": 1,     // the shortest wait that counts as rest
  "hpPerHour": 2     // HP regained per whole hour rested
}
```

A `wait` that has run `minHours` is a rest. Every party
member's stamina (the `exertion` resource) goes back to full, and each regains
`hpPerHour` HP for every whole hour of it, up to `max`. One that something stops
keeps the hours it ran, or gives nothing back if it hadn't reached `minHours`. A
status with `noRestHealing` stops the HP half (§3.14). Absent ⇒ a wait of an hour
or more restores stamina and no HP, and only items heal. The rate is small on
purpose: rest is for stamina and for the slow mending between fights, and
medicine is what heals fast.

**`travel`** — optional. What a journey can meet (`RESOLUTION.md` §2.5):
`{ "table": encounterTableId, "perHour": 0–1, "defaultHours"?: number }`. The
journey roll reads `perHour` over the duration the player states, or over
`defaultHours` (default `1`) when they state none; distance isn't tracked in
v0. The same length is what the journey costs on the clock (`RESOLUTION.md`
§5.4). How the roll resolves is §3.15. Absent ⇒ journeys are quiet, and an hour
long unless the player states a length.

**`gifts`** — optional. What strangers can spare in a day, and the most a job made
up in play can pay: `{ "perDay"?: int, "maxPay"?: int }`, in currency units
(§3.17). Requires `currency`. Absent ⇒ neither happens.

**`time`** — optional. Where the clock starts and what play costs on it
(`RESOLUTION.md` §5). The clock itself is always on:

```jsonc
"time": {
  "start": "14:00",        // 24-hour time on Day 1; absent ⇒ read from the opening scene
  "costs": {               // minutes; every key optional, defaults shown
    "message": 2, "move": 5, "search": 15, "treat": 10,
    "refill": 10, "barricade": 10, "fight": 5
  }
}
```

`start` has to agree with the greeting: a scene that opens at dusk doesn't start
at 09:00. The day comes from the calendar's Day 1 (`WORLD_FORGE_SYNC.md` §5) and
isn't authored here. Most worlds need only `start`. Change a cost when the
world's scale differs: a megacity where the next place is never five minutes
away.

**`statuses`** — optional. The world's conditions: bleeding, a broken leg, an
infection. Each one is built from a fixed set of effects the consumer knows how
to apply, with its own treatment and timing. The catalog is §3.14. Absent ⇒ no
statuses except the engine's own (`downed`, `dead`, `hobbled`, and stress).

### 3.3 `items[]` — the catalog

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among items. The only way anything references an item. |
| `name` | string | yes | Display name. |
| `type` | string | see note | `class.type` from the shared classification vocabulary (`OUTCOME_AUTHORITY.md` §4.5): `firearm.rifle`, `melee.blade`, `ranged.bow`, `ammo.magazine`, `currency.note`, … Possession is matched by type (`OUTCOME_AUTHORITY.md` §3.1). **Required** on weapons, magazines, ammunition, and the currency item; recommended on everything else. |
| `nature` | string[] | no | From the same vocabulary: `mundane`, `magical`, `futuristic`, `legendary`. Default `["mundane"]`. |
| `description` | string | no | One line, observable register. |
| `slot` | string | no | An `equipmentSlots` key. Absent ⇒ the item cannot be equipped. |
| `requires` | object | no | `{ "proficiency": key, "rank": int }`. A character below the rank cannot equip it. `rank` defaults to `1`. |
| `consumable` | bool | no | Used up on use. Default `false`. |
| `effects` | array | no | Applied on use. Each is `{ "resource": key, "delta": int \| "full", "target": "current" \| "max" }`. `target` defaults to `"current"`. A `"max"` effect is **permanent** (the "permanent potion" case). `"full"` sets `current` to `max` (a medkit's stamina). |
| `use` | object | no | How using the item resolves: `{ "inCombat"?: "free" \| check object, "outOfCombat"?: "free" \| check object }`, check objects as in §3.2. Default `"free"` both ways. Outcomes: `full` (every effect and treatment applies), `half` (positive deltas halved, rounded down, and a `"full"` effect restores half of what's missing; treatment still applies), `none` (nothing applies, and a consumable isn't used up; the time or the action is still spent). A medkit under fire reads first aid (`RESOLUTION.md` §3.7g). |
| `price` | int | no | Base value in currency units, for a pristine copy (§3.10). Absent ⇒ not for sale and worth nothing to a vendor. Never set on the currency item itself. |
| `weight` | number | no | Per unit, in `system.carry.unit` (§3.13). Default `0`. A magazine's weight is the same full or empty; loaded rounds are not weighed separately. |
| `ammo` | object | no | Makes the item a ranged weapon and says how it is fed (§3.8). |
| `fireModes` | array | no | Firearm fire modes and the rounds each pull of the trigger spends (§3.8.2). |
| `pullsPerAction` | int | no | Trigger pulls one attack action covers in a fight (`RESOLUTION.md` §3.2a). Default `3`. A bolt-action rifle is `1`. A burst or automatic pull counts as one. |
| `magazine` | object | no | Makes the item a magazine: `{ "accepts": [itemId], "capacity": int }` (§3.8.1). |
| `durability` | object | no | Wear: `{ "max": int, "perUse"?: int, "atZero": "broken" \| "destroyed" }` (§3.9). |
| `recover` | number | no | `0–1`. Chance each spent unit is recovered after the encounter (arrows, bolts, throwing knives; §3.8.3). Default `0`. |
| `tags` | string[] | no | Free world vocabulary (`"medical"`, `"quest"`, `"rare"`). A consumable tagged `"revive"` gets a downed character up (§3.7); one tagged `"medical"` clears `hobbled` (`RESOLUTION.md` §3.4c). A status's `treatment` names the tags that treat it (§3.14): `"bandage"`, `"splint"`, `"antiviral"` in the §8 world. |
| `noise` | string | no | `"loud"` or `"quiet"`: whether an attack with it alerts everything nearby and makes a noise roll (`RESOLUTION.md` §3.3a). Default by type: `firearm.*` loud, everything else quiet. A suppressed pistol is a `firearm` authored `"quiet"`. |
| `combat` | object | no | The numbers the core roll reads (`RESOLUTION.md` §4.2–§4.3). On a weapon: `{ "accuracy"?: { "engaged"?, "near"?, "far"? }, "damage": number \| range, "pierce"?: int }`. `accuracy` is points added to the chance in each range band (a missing band is `0`); `damage` follows §3.6 and is rolled per hit; `pierce` (default `0`) is how much armor the hit ignores. On armor: `{ "armor": int }`, subtracted from each hit. A weapon may add `inflicts`, the statuses its hits can cause (`RESOLUTION.md` §3.4d): `[ { "status": key, "on": "hit" \| "heavy", "chance": 0–1 } ]`. Authoring targets: `RESOLUTION.md` §4.6. How many of a burst's rounds can hit is the core roll's (`RESOLUTION.md` §4.3); what automatic fire's extra rounds do is still reserved. Enemies with weapons attack with these numbers (`RESOLUTION.md` §3.4). |

The catalog exists because inventory, equipment, and loot all point at the same
things. Without one list, the same carbine is described three slightly different
ways and the fork cannot tell they are one item.

**Stateful items.** An item with `ammo` (internal feed), `magazine`, or
`durability` carries per-copy state: two katanas can be at different wear, two
magazines at different fill. Such items do not merge into a fungible stack; the
consumer tracks each copy separately (§3.11). Every other item stacks by `qty`.

### 3.4 `sheets[]` — persistent individuals

A sheet is an individual whose state carries across the whole campaign:
`{{user}}`, companions, and recurring named NPCs who may fight or be fought.

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Stable id. For `persona`: the reserved value `"user"`. For `npc`: the `MEMORY_CONTRACT.md` §4 slug of the character's canonical name (`Maya Okafor` → `maya_okafor`), never a UID. |
| `kind` | string | yes | `"persona"` (`{{user}}`, exactly one) or `"npc"`. |
| `party` | bool | no | Starts in `{{user}}`'s party. Default `false`. Party membership changes in play are fork state. |
| `resources` | object | yes | `resourceKey → { "current": int, "max": int }`. Every declared resource should appear; a missing one seeds as `current = max = min`. |
| `attributes` | object | no | `attributeKey → int`. |
| `proficiencies` | object | no | `proficiencyKey → rank`. |
| `abilities` | array | no | `{ "id", "name", "type", "description"?, "uses"?, "cost"?, "tags"? }`. `type` is free world vocabulary (`"skill"`, `"spell"`, `"passive"`). `uses` names the proficiency it draws on. `cost` is `resourceKey → int` (a spell's MP). `tags` as on items: `"revive"` makes it a way out of `downed` (§3.7). |
| `inventory` | array | no | `{ "item": itemId, "qty": int }`, plus optional per-copy state for stateful items (`loaded`, `durability`; §3.11). |
| `equipment` | object | no | `slotKey → itemId \| copy object \| null`. A plain id is a pristine copy; a copy object carries state (`mode`, `loaded`, `magazine`, `durability`; §3.11). An equipped item need not also appear in `inventory`. |
| `carry` | object | no | `{ "max": number, "lift"?: number }`: `max` is the most this character can carry, inventory and equipment together, in `system.carry.unit`; `lift` is the heaviest person they can pick up and carry (§3.13). Required on party sheets when `system.carry` is declared. Part of the authored build. |
| `bodyWeight` | number | no | What this character weighs, in `system.carry.unit`: what someone needs the `lift` for to carry them (§3.13). Expected on party sheets when `system.carry` is declared. |
| `refuses` | string[] | no | Orders this companion won't carry out, from a closed set: `attackParty` (attack a party member), `leaveBehind` (leave a party member behind), `attackUnaware` (strike an enemy who hasn't seen them). Authored from the character (`RESOLUTION.md` §3.5). Ignored on the `persona` sheet. |
| `buildNote` | string | yes | Why the build looks the way it does, in one or two sentences, observable register. See below. |
| `statuses` | string[] | no | Conditions the character starts with: keys from `system.statuses` (§3.14), such as a leg already in a splint. Explained in `buildNote`. Conditions that arise in play are fork state, not authored here. |

**The build is authored, not picked.** There is no class menu in the fork. The
build is worked out at build time from the character's description. The player
says their character is an ex-SAS operator who just woke from a coma. The
Interviewer proposes 100 of 150 HP with high rifle and hand-to-hand ranks and a
first-aid ability, explains why, and the player confirms or adjusts it (§6).
Companions and NPCs are derived the same way from their profiles.

**`buildNote` is the reason the numbers make sense.** The fork shows it to the
model next to the numbers (§4.5), so the model narrates a weakened operator rather
than a fit one. It is **reference data** under principle #14 of the producer's
`CLAUDE.md`. It states the character's condition ("weeks in a coma; training
intact, body not"). It never instructs the model on how to play `{{user}}`.

### 3.5 `bestiary[]` — things that are fought

A bestiary entry is a **type**, not an individual. "Three Shamblers" spawns three
temporary instances from one entry. Each rolls its own numbers, and all three are
discarded when the encounter ends (§4.3).

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among bestiary entries. |
| `name` | string | yes | Display name. Instances are numbered by the consumer (`Shambler 2`). |
| `tier` | string | yes | `"common"` \| `"elite"` \| `"boss"`. Display and pacing signal; no mechanical meaning in v0. |
| `resources` | object | yes | `resourceKey → value`, where value is a number or a range (§3.6). It sets `max`; an instance spawns at `current = max`. |
| `attributes`, `proficiencies` | object | no | As on sheets; values may be ranges. |
| `abilities` | array | no | As on sheets. |
| `equipment` | object | no | As on sheets. Instances **do not track** ammunition, magazines, or durability: an enemy's weapon never runs dry or breaks, and the instance is discarded at encounter end anyway. An equipped weapon is a source of attacks once its `combat` numbers exist (`RESOLUTION.md` §3.4). |
| `attacks` | array | no | Natural attacks, for creatures without weapons (below). |
| `speed` | int | no | Range bands the instance moves per `close` (`RESOLUTION.md` §3.3). Default `1`. |
| `tactics` | string[] | no | Ordered intents; the first that applies is taken each exchange (below). Default `["attack", "close"]`. |
| `fleeAtHpPct` | int | no | `1–99`. HP percentage at or below which `flee` applies, where `tactics` lists it. Absent ⇒ never flees. |
| `pursues` | bool | no | Keeps after a party that runs: it doesn't drop out past `far`, and a party that dashes away from it ends up in a chase (`RESOLUTION.md` §3.7a–§3.7b). Default `false`. Runners; armed people hunting someone. |
| `fearless` | bool | no | Can't be pinned by suppression (`RESOLUTION.md` §3.4b), and is what makes a non-fearless pursuer break off a chase when it turns up (§3.7b). Default `false`. The dead. |
| `feeds` | bool | no | Goes for downed and left-behind bodies first, kills where the victim's death path lists `fedOn`, and stays with the body (`RESOLUTION.md` §3.7e). Default `false`. |
| `loot` | array | no | `{ "item": itemId, "chance": 0–1, "qty"?: number \| range, "loaded"?: number \| range, "durability"?: number \| range }`. Each line rolls independently when an instance is defeated. `qty` defaults to `1`. `loaded` and `durability` set the state of a dropped stateful item (a magazine with `{ "base": 12, "spread": 10 }` rounds left, a carbine at half wear); absent ⇒ pristine. Currency drops are ordinary loot lines on the currency item. |
| `note` | string | no | One or two lines on how it fights, in observable register (slow but grabs; travels in packs). Not the lore. |
| `unique` | bool | no | At most one instance per encounter, and its defeat is committed to campaign state (§4.4). An instance that flees, or that the party gets away from, keeps its HP and statuses for the next time it appears (`RESOLUTION.md` §3.7). Default `false`; `true` is expected for bosses. |
| `immune` | string[] | no | Status keys this entry never takes (§3.14). The dead don't bleed out. |
| `morale` | int \| range | no | `0`–the world's `maxRank`: the rank its morale rolls read when the fight turns against its side (`RESOLUTION.md` §3.4e). Absent ⇒ it never breaks, and can't be talked down (§3.4f). Never on a `fearless` entry. |
| `leader` | bool | no | Its defeat or flight makes the rest of its side roll morale (`RESOLUTION.md` §3.4e). Default `false`. |
| `npc` | string | no | The `MEMORY_CONTRACT.md` slug of a named character this entry fights *as*. Links the fight to the character's lorebook voice and memory. See below. |
| `phases` | array | no | Boss phases: `{ "atHpPct": 1–99, "note": string, "tactics"?: string[] }`, fired once each as HP falls past the threshold. A phase's `tactics` replaces the entry's from then on. |

**Attacks and tactics.** These are the data the enemy side of a fight runs on;
how they resolve is `RESOLUTION.md` §3.

- **`attacks[]`** — each is `{ "key": string, "label"?: string, "damage":
  number | range, "reach": "melee" | "ranged", "weight"?: number, "rank"?:
  int, "pierce"?: int }`. `key` is unique per entry. `damage` follows §3.6 and
  is rolled per hit. `inflicts`, as on a weapon's `combat` (§3.3), lists the
  statuses its hits can cause (`RESOLUTION.md` §3.4d). `rank` is the skill the attack rolls with
  (`RESOLUTION.md` §4.2), defaulting by `tier`: common 1, elite 2, boss 3.
  `pierce` works as on a weapon. A `melee`
  attack reaches only the party member the instance is engaged with; a
  `ranged` attack reaches any band. When several reach, `weight` (default `1`)
  sets the odds of each. An entry that fights with weapons needs no `attacks`;
  one with neither has nothing to attack with.
- **`tactics`** — an ordered list from the closed intent set `attack`,
  `close`, `cover`, `withdraw`, `flee`, `suppress`, `flank`
  (`RESOLUTION.md` §3.4). Each intent applies under a fixed condition the
  consumer checks; the author sets only the priority. `suppress` and `flank`
  are the coordinated pair: each goes to one instance per target per exchange.
  `feed` is never listed: the consumer puts it first for any entry with
  `feeds`. Unknown intents are ignored.

**Named versus nameless.** Interchangeable enemies (a Shambler, a nameless rogue
operator) are bestiary entries and nothing else. A named villain with a
personality is a cast member. They have Tier 2 lorebook entries and an NPC
manifest id, and their fight entry carries `npc` so the model portrays them from
their own material rather than the stat block. A named character who is mostly an
ally and only sometimes fought is a **sheet**, not a bestiary entry, because their
state persists.

### 3.6 Numbers and ranges

Anywhere a bestiary value takes a number, it may instead take a range:

```json
{ "base": 40, "spread": 10 }
```

The consumer rolls a uniform integer in `[base − spread, base + spread]` when the
instance spawns, then clamps it to the system's `[min, cap]` (or `[1, maxRank]`
for ranks). `spread: 0` or a plain number means fixed. Sheets never take ranges:
a persistent individual has one authored starting value.

Two places outside the bestiary also take ranges: loot `loaded` / `durability`
(rolled when the drop resolves, clamped to the item's `capacity` / `max`), and a
fire mode's `rounds` (rolled **per trigger pull**, §3.8.2).

`base ± spread` was chosen over dice notation (`3d10+25`) because it is easier for
the producer's agents to author correctly, and the authored intent ("about 40,
give or take 10") reads directly. Dice notation is a candidate later addition
(§7).

### 3.7 `atZero` — what reaching the floor means

| Value | Meaning |
| --- | --- |
| `"none"` | Nothing happens beyond the floor (MP at 0 just means no spells). Default. |
| `"downed"` | Out of the fight, alive, recoverable. |
| `"dead"` | Dead. For a sheet, this is permanent campaign state, shown in the state block with its cause (§4.5). |

`atZero` is either one string for every kind, or an object keyed by `persona`,
`npc`, `common`, `elite`, `boss`, with a `default`. A key that isn't listed
falls back to `default`, and a missing `default` falls back to `"none"`.

**`downed` in full.** A key's value may be an object instead of the string
`"downed"`, saying what the status allows, what ends it, and what kills
(the rationale is `OUTCOME_AUTHORITY.md` §6; the death path is
`RESOLUTION.md` §3.7e):

```jsonc
"persona": {
  "state": "downed",
  "posture": "prone",                                     // pins the stance axis while it holds
  "allows": ["speech", "move", "position", "gear.consume"], // beat kinds still open: speaking, crawling, a consumable
  "recovery": [                                           // the ONLY ways out of downed
    { "by": "ability", "tag": "revive" },                 // an ability tagged revive
    { "by": "item", "tag": "revive" },                    // a consumable tagged revive
    { "by": "encounterEnd", "requires": "allyStanding", "restoreTo": 1 }
  ],
  "diesWhen": ["bleedOut", "harmWhileDowned", "fedOn"],   // the death path; empty or absent ⇒ downed never becomes dead
  "bleedOut": 3,                                          // exchanges, when bleedOut is listed
  "allDown": "dead"                                       // nobody left standing: "captured", "left for dead", …, or "dead"
}
```

| Field | Meaning |
| --- | --- |
| `allows` | Beat kinds (`RESOLUTION.md` §2.3), optionally narrowed to one operation (`"gear.consume"`), that stay open while downed. Every other kind is attempted and fails. Default: `speech`, `move`, `position`, `gear.consume`. |
| `recovery` | The closed list of ways out. A revive restores to `restoreTo` HP (default `1`). Default: the encounter-end line alone. Outside a fight that line means being treated or healed (`RESOLUTION.md` §3.7e). |
| `diesWhen` | Any of `bleedOut`, `harmWhileDowned`, `fedOn` (`RESOLUTION.md` §3.7e). Default empty. |
| `bleedOut` | Exchanges before a `bleedOut` death. Default `3`. |
| `allDown` | What happens when nobody in the party is standing at the end of the extra exchange (`RESOLUTION.md` §3.7e). Authored from the world's permitted lost-scene shapes. `"dead"` only where death is ruled in. Default `"captured"`. |

A plain string `"downed"` means the object with every default: it never kills,
and it recovers at encounter end if an ally is standing.

**This is where stats meet the posture contract** (producer `CLAUDE.md`
principle #13). The world's declared boundary decides `persona` and `npc` at-zero
values. A world that rules `{{user}}`'s death out makes `persona` `"downed"`. A
souls-like world that rules it **in** says `"dead"` explicitly, because the
model's trained floor will otherwise refuse to let the fight be lost. The value
is authored from Master Design Section 6, never defaulted (§6). So is the
death path: a world can make `{{user}}` go down first and die only by bleeding
out, a finishing hit, or being eaten, with `diesWhen` and `allDown: "dead"`.
A world that rules `{{user}}`'s death out leaves `diesWhen` empty and names a
lost scene in `allDown`. Companions (`npc`) are authored separately.

### 3.8 Weapons and ammunition

A weapon is a catalog item with a `slot` and a weapon `type`. A **ranged**
weapon also carries `ammo`, which says how it is fed. There are three feeds,
because "reloading" means three different things in play:

| `feed` | Weapons | Where the rounds are | Fields |
| --- | --- | --- | --- |
| `"magazine"` | rifles, pistols, SMGs | in a detachable magazine, which is its own item with its own fill | `magazines`: the magazine item ids it takes |
| `"internal"` | pump shotguns, revolvers, bolt-action rifles | in the weapon itself | `accepts`: round item ids; `capacity`: int |
| `"direct"` | bows, crossbows, thrown weapons | nowhere — each use draws one unit from the inventory stack | `accepts`: item ids drawn |

Melee weapons carry no `ammo`. They may carry `durability` (§3.9), as may any
weapon.

```jsonc
{ "id": "glock_17", "type": "firearm.handgun", "slot": "secondary",
  "ammo": { "feed": "magazine", "magazines": ["glock_mag_17"] } }
{ "id": "remington_870", "type": "firearm.shotgun", "slot": "main",
  "ammo": { "feed": "internal", "accepts": ["shell_12g"], "capacity": 6 } }
{ "id": "recurve_bow", "type": "ranged.bow", "slot": "ranged",
  "ammo": { "feed": "direct", "accepts": ["arrow"] } }
{ "id": "throwing_knife", "type": "ranged.thrown", "slot": "ranged", "recover": 0.7,
  "ammo": { "feed": "direct", "accepts": ["throwing_knife"] } }
```

A thrown weapon names **itself** as its ammunition: equipping throwing knives
equips the stack, and each throw spends one from inventory. No special case.

#### 3.8.1 Magazines

A magazine is an item with a `magazine` block: `{ "accepts": [roundItemId],
"capacity": int }`. Each copy has its own `loaded` count (§3.11). A magazine-fed
weapon holds **one inserted magazine** at a time; its other magazines sit in
inventory, full, partial, or empty.

Magazines exist as tracked items, rather than as a loose-round count on the
gun, because of what happens when the last one runs dry. Loose rounds in the
pack are useless until they are pressed into magazines, and that takes time a
fight may not give (§3.8.4). A gun with ammunition in the pack and no loaded
magazine is the tension this design is for.

#### 3.8.2 Fire modes

`fireModes` is an array of `{ "key": string, "label"?: string, "rounds": number
| range }`. `rounds` is what one trigger pull spends: `single` 1, `burst` 3,
`auto` a range rolled per pull (`{ "base": 8, "spread": 3 }`). The first entry is
the default mode. A firearm without `fireModes` spends one round per shot.

The current mode is per-copy state (`mode`, §3.11). Switching mode spends
nothing and is not a commit inside an encounter (it lives in the working copy);
outside one it commits with the next change. What a mode does to a hit is
combat resolution, reserved for `combat` (§7). Here it only counts rounds. How
many pulls fit in one attack action is `pullsPerAction` (§3.3).

#### 3.8.3 Recovery

`recover` (0–1) on a `direct`-feed ammunition item is the chance that each unit
spent during an encounter is found again afterwards: arrows pulled from bodies,
throwing knives picked up. The consumer rolls once per spent unit at encounter
end and returns the recovered units to inventory. Rounds and shells don't
recover (`recover` absent ⇒ `0`).

#### 3.8.4 Reload and refill

Two different actions, kept apart on purpose:

- **Reload** — swap the inserted magazine for a fuller one from inventory. The
  removed magazine goes back to inventory with whatever it still holds, **even
  when empty**. It is never destroyed. A reload with no magazine in inventory
  holding a single round fails (`OUTCOME_AUTHORITY.md` §4.1a).
- **Refill** — press loose rounds from an inventory stack into magazines, or load
  them into an `internal`-feed weapon. Governed by `system.refill` (§3.2): free
  outside combat by default, a check inside it. The roll is pinned to the player
  message that attempted it (`OUTCOME_AUTHORITY.md` §4.2), so a swipe replays the
  same result. A `"fail"` loads nothing **and still costs the time**. The model
  narrates fumbled rounds while the threat closes in, as the world's answer
  (`OUTCOME_AUTHORITY.md` §3.3). Refilling with no loose rounds that fit fails.

In a fight, a refill costs the exchange's action (`RESOLUTION.md` §3.2a): one
refill check per action, whatever it loads. "It took too long" is the enemies
acting while it happened.

### 3.9 Durability

`durability: { "max": int, "perUse"?: int, "atZero": "broken" | "destroyed" }`.
Each copy has its own current value (§3.11), starting at `max` unless authored.

- **`perUse`** (default `1`) is subtracted for each use the fork counts: a
  strike for a melee weapon, a trigger pull for a firearm. A reply in which an
  item breaks outright takes it to `0` (`RESOLUTION.md` §6.4); anything less (the
  blade chips on bone) is prose and costs nothing.
- **`"broken"`** — at `0` the copy stays in inventory and cannot be used until
  repaired. Repair is deferred (§7). **`"destroyed"`** — at `0` the copy is
  removed.
- Durability is optional on any item. Swords, axes, firearms (a jam-prone rifle),
  armor.

### 3.10 Currency, pricing, and vendors

**Money is an item.** `system.currency.item` names it — dollars, euros, bottle
caps, ration chits, whatever the world uses. Because it is an ordinary stackable
item, loot drops it with plain loot lines, possession checks find it ("I pay 50"
with 30 in the pocket fails, `OUTCOME_AUTHORITY.md` §4.1a), and trade is an
item swap. A world has one currency in v0.

**`price`** on a catalog item is its base value in currency units, for a
pristine copy.

#### 3.10.1 Condition pricing

With `system.pricing.condition` declared, a copy's **value** follows its wear:

```
value = price × max(floor, durability / max)     working copy
value = price × broken                           broken copy
```

Items without `durability` always use the full `price`. Rounds loaded in a
magazine or an `internal`-feed weapon are valued separately at their own round
price and added. Values round to the nearest whole unit.

Value applies in both directions. A vendor sells a worn copy for its value
(a stock line's `price` override replaces `price` in the formula). A vendor buys
from the party at `value × buyRate`.

**Rarity by condition falls out of this. It needs no rarity field.** Loot and
scavenge lines roll `durability` ranges, so weapons found in the world come out
worn and sell cheap. A pristine copy only exists where the world authors one: a
stock line with no `durability` (pristine), optionally with a `price` override
above base as a scarcity premium. "A perfect-condition M9 at the gunsmith,
priced like it" is one stock line. Scavenging enough worn guns to afford it is
the loop.

#### 3.10.2 Vendors: fixed and wandering

| `kind` | What it is | Lifecycle |
| --- | --- | --- |
| `"fixed"` (default) | A settlement trader. An authored individual, like a sheet. | Exists from the start. Its stock is campaign state; its funds re-roll on refresh. |
| `"wandering"` | A **type**, like a bestiary entry. A squatter barricaded in an apartment who'll deal, a convoy passing through. | Spawns as a temporary instance (§3.12, §4.3) with randomly rolled funds and stock. Discarded when the party leaves. |

| Field | Applies to | Type | Meaning |
| --- | --- | --- | --- |
| `id` | both | string | snake_case, unique among vendors. Required. |
| `kind` | both | string | `"fixed"` \| `"wandering"`. Default `"fixed"`. |
| `name` | both | string | Display name. Required. |
| `npc` | fixed | string | `MEMORY_CONTRACT.md` slug of the character who runs it. Links trade to that character's lorebook voice. A wandering vendor has none: if a trader should recur as a person, author them as `fixed`. |
| `location` | fixed | string | Where trade can happen (§3.10.3): a place `id` (§3.16), or a plain place name, which becomes a place record at bootstrap (§4.1). |
| `funds` | both | number \| range | Cash the vendor can pay out. Absent ⇒ unlimited. |
| `fundsRefresh` | fixed | string | When funds re-roll: `"visit"` (default), `"day"`, or `"never"`. |
| `stock` | both | array | `{ "item": itemId, "qty"?: int, "price"?: int, "loaded"?, "durability"? }`. Fixed: the starting stock (required). Wandering: guaranteed lines (optional). `qty` absent ⇒ unlimited. `price` overrides the item's base `price` here. |
| `stockTable` | wandering | array | Loot-style lines rolled at spawn: `{ "item", "chance": 0–1, "qty"?, "price"?, "loaded"?, "durability"? }`, values may be ranges (§3.6). On a `fixed` vendor the field is **reserved** for restocking (§7). |
| `buyRate` | both | number | Fraction of a copy's value the vendor pays when buying from the party (§3.10.1). Default `0.5`. `0` ⇒ buys nothing. |
| `buys` | both | string[] | Item `type`s or `class.*` patterns the vendor will buy (`["ammo.*", "firearm.*"]`). Absent ⇒ buys anything with a `price`. |
| `note` | both | string | One line on how the vendor deals, observable register (cash only; haggles hard; won't let you past the door chain). |

**Funds.** Money the party pays a vendor goes into its funds; money the vendor
pays out comes out of them. A sale the vendor can't cover fails
(`OUTCOME_AUTHORITY.md` §4.1a). The party can sell part of what it brought and
carry the rest to someone else.

**Refresh** re-rolls `funds` from its range and **replaces** the current value:
the trader's cash in hand has changed since the party last saw them.

- `"visit"` — a visit begins when the party arrives at the vendor's `location`
  and ends when it leaves. Stepping into a place inside it (the back room, a
  stall) isn't leaving (§3.16). Each new visit re-rolls. Walking out and straight back in also re-rolls, so a player can fish
  for a rich day; the world accepts that.
- `"day"` — at most once per in-world day (the clock's, `RESOLUTION.md` §5.2), on
  the first visit that day. The choice for worlds that want the fishing closed.
- `"never"` — rolled once at bootstrap; only trade moves it.

While the current place is unknown (§3.16), the consumer treats each opening of
an explicit trade action as a visit.

Fixed-vendor **stock doesn't refresh** in v0. What the party buys out stays
bought out; restocking is deferred (§7).

**Wandering spawns.** A wandering instance appears only from a fork roll: a
`vendor` line in a scavenge table (§3.12), or a `vendor` group picked by an
encounter roll (§3.15). Its
funds and `stockTable` roll once at spawn, and its `stock` lines are added as
they are. The model narrating a stranger with things to sell creates no vendor.
That is scenery, with no mechanics (`OUTCOME_AUTHORITY.md` §3.2). The instance is
discarded when the party leaves the place it spawned or the scene ends, and
whatever wasn't bought is gone with it.

#### 3.10.3 Where trade happens

Trade with a **fixed** vendor requires the party to be at its `location` or
somewhere inside it (§3.16), or the vendor's
`npc` to be present in the scene (the `present` list of the `npcmem` turn tag,
`MEMORY_CONTRACT.md`). With neither signal available, the consumer gates trade
through an explicit HUD trade action. A **wandering** instance is present by
construction for as long as it exists. A trade attempted away from the vendor
fails (`OUTCOME_AUTHORITY.md` §4.1a): Sal can't be sold to from across the map.

Whatever the signal, a trade **commits only through the trade action**. A trade
offered in prose ("I offer him my Glock and 200 bucks") brings that action up
with the offer filled in, and nothing changes hands until the player confirms
it there (`RESOLUTION.md` §2.8). Prices don't move in prose: an offer below the
price opens the trade action short of it, and the model is told the price
stands. Haggling is deferred (§7).

### 3.11 Item copies and their state

Stateful items (§3.3) are tracked **per copy**. The catalog `id` says *what* an
item is; the copy says *which one*.

- **The producer never authors copy ids.** The consumer assigns them at bootstrap
  (§4.1) and whenever a stateful item enters the campaign (loot, purchase).
- **Authoring state.** An inventory line may carry state for every copy it
  creates:

  ```jsonc
  { "item": "stanag_30", "qty": 3, "loaded": 30 }   // three full magazines
  { "item": "stanag_30", "qty": 1, "loaded": 0 }    // one empty
  { "item": "katana", "qty": 1, "durability": 62 }
  ```

  The consumer expands each line into `qty` separate copies. Omitted state means
  pristine: `loaded` = `capacity`, `durability` = `max`.
- **Equipped copies.** An equipment value is a plain id (a pristine copy) or a
  copy object:

  | Field | For | Meaning |
  | --- | --- | --- |
  | `item` | all | Catalog id. |
  | `durability` | items with `durability` | Current wear. |
  | `mode` | weapons with `fireModes` | Current fire mode `key`. Default: the first mode. |
  | `magazine` | `magazine` feed | The inserted magazine: `{ "item", "loaded" }`, or `null` for none inserted. Default: a full one of the first listed type. |
  | `loaded` | `internal` feed | Rounds in the weapon. Default: `capacity`. |

  A `direct`-feed weapon has no loaded state; its count is the inventory stack of
  what it `accepts`.
- **Non-default starting state needs a reason in `buildNote`.** An empty gun or a
  worn blade at the opening moment is an authored decision, like `current < max`
  on a resource.
- **The weapon in hand is fork state.** A sheet can have a weapon in each of
  several slots, and "I fire" has to spend rounds from one of them. The
  consumer keeps, per party sheet, the slot key of the weapon currently in
  hand, or none. It is set when the player readies a weapon
  (`RESOLUTION.md` §2.7) and cleared when that slot empties. It starts as
  none and is never authored: with nothing in hand, the consumer uses the only
  equipped weapon that fits the action, if there is exactly one. Like stance,
  it lives beside the campaign state and is not a commit.

### 3.12 `scavenge[]` — searching the world

A scavenge table is a loot table attached to a **kind of place** rather than to
an enemy: a pharmacy, a police cruiser, a gas station, a gutted apartment. It is
the authored answer to "what's in here," so neither the player nor the model has
to invent one. It is also where a kind of place keeps its terrain and how
dangerous it is (`encounters`, §3.15).

A table describes a **kind** of place. A **particular** place, the pharmacy the
party is standing in, is a place record with that table as its `kind` (§3.16).
Everything that happens to it, being searched included, is kept on the record.

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among scavenge tables. |
| `name` | string | yes | Display name of the kind of place. |
| `aliases` | string[] | no | Other names the consumer matches against (`"chemist"`, `"drugstore"`). |
| `loot` | array | no | Loot lines as in §3.5 (`item`, `chance`, `qty`, `loaded`, `durability`, ranges allowed), plus **vendor lines**: `{ "vendor": vendorId, "chance": 0–1 }`, naming a `wandering` vendor the search can turn up. Absent ⇒ nothing to search: a kind of place that carries only terrain or encounters (a road, a rooftop), for which no search action is offered. |
| `depletes` | bool | no | Default `true`: a place searched once stays searched (below). |
| `check` | check object | no | As in `system.refill` (§3.2): `full` rolls the table as authored, `half` halves every line's `chance`, `none` finds nothing and still spends the time. Absent ⇒ no check; the table rolls as authored. |
| `minutes` | int | no | How long searching it takes (`RESOLUTION.md` §5.4). Absent ⇒ `system.time.costs.search`. A cruiser is 5; a warehouse is 60. |
| `fallback` | bool | no | At most one table. Backs the "Other" entry of the search action's manual choice (below). |
| `note` | string | no | One line, observable register (already picked over; the back room is locked). |
| `terrain` | object | no | What the place is like to fight in or run from (below). |
| `encounters` | object | no | How dangerous the place is: its encounter table and the chances of the arrival, time, and noise rolls (§3.15). Absent ⇒ no encounters here, unless inherited (§3.15). |

**`terrain`** — `{ "exits"?: [ { "label": string, "door"?: bool, "climb"?: bool } ], "chokepoint"?: "narrow" | "tight", "cover"?: bool }`.
`exits` lists the ways out (default: two, unnamed); `door: true` marks one that
can be shut behind the party, and barricaded (`RESOLUTION.md` §3.7c); `climb:
true` marks one that has to be climbed (a fire escape, a wall), which a
character with a `noClimb` status can't use (§3.14). `chokepoint` caps how many enemies can be engaged
with each party member at once (`"narrow"` 1, `"tight"` 2; absent: no cap).
`cover: false` means there is nothing to get behind (default `true`). The
consumer takes a place's terrain from its record (its own, or its `kind`'s,
§3.16) and puts its exits in the state block; an exit
the record doesn't have isn't there. A place with one exit is a dead end once
enemies come through it. How the engine uses all of it is `RESOLUTION.md`
§3.7c. Terrain is data so that the model can't invent a locked door mid-chase.

**A search is a HUD action.** A scavenge table rolls only when the player
triggers it explicitly, through a search action in the consumer's HUD. Free prose
never rolls a table on its own. This keeps every find deterministic and tied to a
deliberate act, the same reasoning as the fire-mode toggle (§10): rolling a table
is bookkeeping, and bookkeeping belongs to an explicit control.

1. **Offer.** A place with a `kind` (§3.16) offers that table's search
   ("Search Pharmacy"), and no other. A place with none offers a manual choice
   instead ("Search as…", listing every table), because most searchable places
   are never authored: the apartment the party wandered into has no entry, and
   its name won't match. The choice becomes the place's `kind`, so a place is
   searched as one thing. The `fallback` table, if any, backs an "Other" entry,
   which searches the place and leaves its `kind` unset. While the current
   place is unknown, only the manual choice is offered.
2. **Roll.** Choosing an action is the attempt. The consumer resolves the
   table's `check`, if it has one, rolls the loot, and pins the roll to the user
   turn the action is sent with: the player's message, or a turn the consumer
   sends for the action alone. Swipes replay it (`OUTCOME_AUTHORITY.md` §4.2).
3. **Inject.** The result enters the prompt as authoritative fact, with the same
   standing as the state block (§4.5): what was searched, what was found (with
   quantities and state), and whether the place is now depleted. The wording is
   the consumer's. One possible form:
   `[Searched Pharmacy. Found: 1× Field Dressing, $14. Place depleted.]` The
   model narrates finding exactly that and no catalog item beyond it (§4.6).

**Prose suggests; it does not roll.** When `{{user}}` writes "I check the
cruiser," the consumer may surface the matching action ("Search Police
cruiser?"), by name and alias matching or through the beat pass, which labels
the clause a `search` (`RESOLUTION.md` §2.3, §2.9). The cruiser at the curb is
a place inside the street, searched without being entered (§3.16). It never
rolls without the player choosing the action. An unconfirmed prose search finds no catalog items:
whatever the scene supports is scenery and carries no stats.

**The search is still an act in the fiction.** The action is the attempt and
the injected result is its outcome; the player can write around it ("while Maya
keeps watch at the door"). Noise, the time it takes, and the table's `check`
all still apply.

**Depletion** is a mark on the place record (§3.16), set by the first search
with a table that `depletes`. Searching a depleted place finds nothing ("the
shelves were cleared already"), including on a later visit and under another
name. Each place has its own mark: clearing the back room doesn't clear the
store. The consumer shows a
depleted place's action as already searched ("Pharmacy — searched") rather than
hiding it, so empty shelves are never a surprise. While the current place is
unknown, depletion can't be tracked and is skipped. Places refilling over time
is deferred (§7).

**Vendor lines** are how the world produces a wandering trader: a search of an
apartment block turns up a barricaded unit with someone inside willing to deal.
The line rolls like any other; on a hit, the consumer spawns that vendor's
instance (§3.10.2).

### 3.13 Carry weight

Enabled by `system.carry`. Every item has a `weight` per unit (default `0`), and
every party sheet has a `carry.max`.

- **Load** is the sum of `weight × qty` over the sheet's inventory **and**
  equipment. The rifle on the sling and the magazine in it count the same as
  what's in the pack.
- **The limit is hard.** Load never exceeds `carry.max`. Gaining an item that
  would push it over fails. The loot stays on the floor, and a purchase is
  refused before any money changes hands (`OUTCOME_AUTHORITY.md` §4.1a). The
  player chooses what to drop or hand to a companion. The fork never drops
  anything on its own.
- **Encumbrance tiers.** `system.carry.tiers` are ordered by `atPct`. The
  highest tier whose `atPct` the load has reached applies, and its `state` and
  `note` go into the state block (§4.5). An operator at 44 of 50 kg is
  `burdened` and the model writes them slower and tiring faster. A tier's
  `mod` is added to their rolls (§3.2), and a tier with `dash: false` stops
  them dashing, which holds the whole party to a walk (`RESOLUTION.md`
  §3.7d). What else a tier does mechanically (stamina drain) is
  deferred (§7).
- **The limit is part of the build.** `carry.max` is authored with the rest of
  the sheet and explained in `buildNote` when it's unusual. A trained operator
  who carries 50 kg; a nurse who manages 30. A starting load above the limit is
  invalid.
- **Party members carry separately.** Handing an item to a companion moves it
  between sheets and is a commit. Bestiary instances and vendors don't track
  weight.
- **Carrying a person is lift, not load.** Picking up a downed party member
  (`RESOLUTION.md` §3.7e) needs a `carry.lift` at least their `bodyWeight`.
  Two standing members can carry one together, adding their lifts, and each
  spends their action every exchange. The carried person's gear stays on them
  and counts against nobody's `max`. `lift` is a separate number because a
  person is not loot: a strong build that can carry a grown man shouldn't
  also haul 90 kg of scavenged goods.
- **The build sets the lift.** A slight build lifts about what it carries, a
  backpack, and can't pick up an adult. An average build lifts a light adult;
  a big, trained one lifts most people. In the §8 world `{{user}}` can carry
  Maya and Maya can't carry `{{user}}`. Whether a slight build can drag
  someone instead is open (`RESOLUTION.md` §3.9). An unusual lift is
  explained in `buildNote`.

### 3.14 `system.statuses` — conditions

A status is a condition on a character that changes what they can do until
something ends it: bleeding, a broken leg, a fever. The world authors which
ones exist; every effect comes from a fixed list the consumer knows how to
apply, so nothing about a status is judged from prose. How statuses are
inflicted, treated, and timed is `RESOLUTION.md` §3.4d and §3.7g.

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `key` | string | yes | snake_case, unique among statuses. Must not be `downed`, `dead`, `hobbled`, or a stress level. |
| `label` | string | no | Display label; falls back to `key`. |
| `note` | string | yes | One line in observable register: what the body shows. The state block carries it every turn the status holds, and the model renders it. Never a feeling. |
| `imposes` | object | no | What the status does, from the effect list below. Absent ⇒ a mark with no mechanics (the first stage of an infection). |
| `treatment` | array | no | `[ { "tag": itemTag, "result": "clear" \| statusKey, "check"?: key } ]`, tried in order. Using an item with that tag on the character applies `result`: the status ends, or becomes another (a broken leg becomes a splinted one). With `check`, the treatment is a roll on that proficiency (`RESOLUTION.md` §3.7g). Absent ⇒ nothing treats it. |
| `heals` | object | no | `{ "hours": int }`: the status ends on its own after that much in-world time. Absent ⇒ it never heals by itself. |
| `worsens` | object | no | `{ "to": statusKey \| "dead", "hours": int, "cause"?: string, "rises"?: bestiaryId }`: untreated for that long, it becomes the next status, or the character dies with `cause`. `rises` makes the dead character come back as that bestiary entry (`RESOLUTION.md` §3.7g). |
| `stacksTo` | string | no | A status key. Inflicted again while held, this status becomes that one (bleeding twice is heavy bleeding). Absent ⇒ a second infliction does nothing. |

**`imposes`** — every field optional:

| Effect | Type | What it does |
| --- | --- | --- |
| `mods` | object | `{ "all"?: int, proficiencyKey?: int }`, each ≤ 0: added to the bearer's rolls (`RESOLUTION.md` §4.2). `all` applies to every roll; a proficiency key to rolls that read it. A broken arm is `{ "rifles": -30, "melee": -20 }`. |
| `dash` | bool | `false`: no dashing, which holds the party to a walk (`RESOLUTION.md` §3.7d). |
| `speed` | int | Added to an instance's `speed`, to a minimum of 1. Party members move with the party and ignore it. |
| `noClimb` | bool | Can't go through an exit with `climb: true` (§3.12). |
| `noCarry` | bool | Can't lift or carry anyone (§3.13). |
| `trail` | bool | Leaves a trail: −20 to the party's evasion while the bearer runs with it (`RESOLUTION.md` §3.7b). |
| `hpLoss` | object | `{ "perExchange"?: int, "perHour"?: int }`: HP lost each exchange of an encounter, and each in-world hour outside one. Reaching 0 is `atZero` as usual. |
| `staminaMax` | int | ≤ 0. Lowers the bearer's stamina `max` while it holds; `current` is clamped to it, and the `max` comes back when the status ends. |
| `noRestHealing` | bool | Rest restores no HP (§3.2 `rest`). Items still heal. |
| `allows` | string[] | Beat kinds still open, as on `downed` (§3.7). Every other kind is attempted and fails. For conditions that stop most action: restrained, unconscious. |

**Statuses are flat; the body part is in the key.** `broken_leg` and
`broken_arm` are two statuses, not one status with a location. Hit locations
with their own HP would be more bookkeeping than chat play can carry, and more
for the model to get wrong.

**Stages are statuses linked by `worsens`.** An infection is three statuses,
each worsening into the next, the last into death. Each stage has its own
`note` and `imposes`, and treatment can stop it at any stage that lists one.

**Enemies take statuses too.** The effects that matter for an instance are
`mods`, `speed`, `dash`, and `hpLoss`, and an instance's statuses end with the
encounter, except on a `unique` instance that gets away (`RESOLUTION.md` §3.7).
A bestiary entry lists in `immune` what it never takes.

**Timed fields count time passed on the clock** (`RESOLUTION.md` §5.2), from
when the character got the status: `heals`, `worsens`, and `hpLoss.perHour`,
which takes its HP at each full hour. Waits, journeys, and ordinary play all
count.

### 3.15 Encounters — what's there, and what comes

Encounter data is the authored answer to two questions the engine asks
(`RESOLUTION.md` §2.5): is anything here when the party arrives, and does
anything come while it stays, makes noise, or travels. Without it the model
decides what's behind every door, which makes it the encounter table
(`OUTCOME_AUTHORITY.md` §2.2). Decided 2026-12-12.

It comes in two halves. **What** comes is an encounter table, written once and
shared, because most places in a world draw from the same mix. **How often** is
set on each kind of place, because danger is what differs.

**`encounterTables[]`** — top-level:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among encounter tables. |
| `groups` | array | yes | What can come. A hit picks one group (below). |

**A group** is one encounter: what arrives together.

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `weight` | number | no | Relative odds of this group being picked. Default `1`. |
| `spawn` | array | one of `spawn` / `vendor` | `{ "entry": bestiaryId, "count"?: int \| range }`. `count` defaults to `1`, rolls per §3.6, and is at least 1. Several entries make a mixed group (an operator pair with their commander). |
| `vendor` | string | one of `spawn` / `vendor` | A `wandering` vendor: the group is a trader rather than a fight, spawned as in §3.10.2. `band`, `awareness`, and `ambush` don't apply to it. Mind `on`: left at its default, a trader can answer gunfire. |
| `band` | string | no | Starting range band: `engaged`, `near`, or `far` (`RESOLUTION.md` §3.3). Default `near`. |
| `awareness` | string | no | Applies to arrival rolls. `"stealth"` (default): `RESOLUTION.md` §3.3a's rule, unaware if the party arrived quiet and passed its stealth check, otherwise alerted. `"unaware"`: always (asleep, feeding, busy with something). `"alerted"`: always (sentries, a watched door). |
| `ambush` | bool | no | Default `false`. When the group starts alerted, it ambushes: an enemy step in the arriving exchange, and the `surprised` stress trigger (`RESOLUTION.md` §3.3a). A quiet party that slips past a `"stealth"` group's notice is never ambushed by it. |
| `on` | string[] | no | Which rolls may pick it: `arrival`, `time`, `noise`, `journey`. Default: all four. The Shambler asleep in a stairwell is `["arrival"]`; a roaming pack is `["time", "noise", "journey"]`. |
| `note` | string | no | One line, observable register, injected with the spawn (feeding on something in the corner; two of them, one watching the doorway). |

**A place's `encounters`** — on a scavenge table (§3.12):

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `table` | string | yes | The encounter table this kind of place draws from. |
| `arrival` | 0–1 | no | Chance something is here when the party enters. Default `0`. |
| `perHour` | 0–1 | no | Chance per hour that something finds the party while it stays, waiting or not (`RESOLUTION.md` §5.6). Default `0`. |
| `noise` | 0–1 | no | Chance a noise draws something: gunfire, a check's partial, or a presence the player perceives (`RESOLUTION.md` §2.4a, §3.3a, §4.3). Default `0`. |
| `rearmHours` | number | no | Hours after the party last left before re-entering rolls arrival again (below). Default `24`; `0` rolls on every entry. |

Journeys read `system.travel` (§3.2) the same way, with `perHour` over the
journey's hours.

**How a roll resolves.** Two steps, both made by the fork and pinned to the user
turn that triggered them, so swipes replay them (`OUTCOME_AUTHORITY.md` §4.2):

1. **Whether.** The chance for the roll: `arrival` on entering; `noise` for a
   noise; `perHour` for each full hour the party stays (`RESOLUTION.md` §5.6)
   and for each hour of a journey. Over `h` hours that comes to
   `1 − (1 − perHour)^h`; a journey's last part of an hour counts in proportion,
   by the same formula. On a miss nothing comes, and for an arrival the fork
   says so: the place is empty, and the model is told it is.
2. **What.** Among the table's groups whose `on` includes this roll, one is
   picked by `weight`. Its instances spawn (§4.3) at its `band` with its
   awareness, or its vendor's instance spawns (§3.10.2).

- **Interrupted spans.** The first hour that hits is where a wait or a journey
  stops. Only the time up to there has passed, and only those hours of a wait
  can count as rest (`RESOLUTION.md` §3.7g, §5.6). A journey's encounter happens on
  the road, partway.
- **What finds the party arrives alerted.** A group picked by a time, noise,
  or journey roll starts alerted whatever its `awareness`; `ambush` still
  applies. `awareness` matters only on arrival.
- **During a fight.** A noise roll that hits mid-encounter (the rest of the
  street heard the shots) adds its group to the running encounter at its
  `band` (`RESOLUTION.md` §3.3a). So does an arrival roll in a place the
  party runs into mid-chase (`RESOLUTION.md` §3.7c), with awareness by its
  group's rule: a party fleeing at a run isn't quiet. Vendor groups can't be
  picked mid-encounter; if they are all that's left, the hit is a miss.
- **Skipped groups.** A group naming a `unique` entry whose defeat is in
  campaign state (§4.4) can't be picked. If no group is left, the hit is a
  miss. A `unique` instance that fled is still alive and can be picked again,
  with its HP and statuses (§3.5).

**Which place's data.** The place record (§3.16) decides, in this order:

1. the place's own authored `encounters`;
2. otherwise, its `kind`'s;
3. otherwise, those of the nearest place it is **inside** that has any by 1 or
   2: "upstairs" in a house rolls with the house's chances and table, however
   the party got there. Climbing in from the street doesn't bring the
   street's danger. It keeps its own record for re-entry. Terrain isn't
   inherited: a place with none of its own keeps the default (§3.12);
4. otherwise, the `fallback` table's `encounters`, if it has any;
5. otherwise, nothing: the move commits with no roll
   (`RESOLUTION.md` §2.12).

`rearmHours` comes with whichever data was used. A safe place says so with an
`encounters` whose chances are left out (`{ "table": "urban_dead" }`): with no
`encounters` at all, it would fall through to the `fallback`'s.

While the current place is unknown there is no arrival roll
(`RESOLUTION.md` §2.12), and time and noise rolls use the `fallback` table's
data, if any.

**Re-entry.** Going back into a place the party has been in:

1. **What was left there is still there.** Enemies the party got away from or
   left alive at a place, including pursuers that lost the party
   (`RESOLUTION.md` §3.7b), are recorded in campaign state at that place,
   with their HP and statuses (§4.3). Entering it meets them instead of
   rolling, at `near`, with awareness by the `"stealth"` rule.
2. **Nothing rolls inside `rearmHours`.** Otherwise, within the place's
   `rearmHours` of when the party last left it, the place is as the party
   left it. The count starts at leaving, not at the arrival roll, so a long
   stay doesn't use it up; the time roll covered the stay. Going into a place
   inside it isn't leaving (§3.16).
3. **Then the world moves on.** Once `rearmHours` have passed since the party
   left, recorded enemies there are discarded and the next entry rolls fresh.
   A `unique` instance is never discarded this way.

An arrival roll made ahead of time, for a presence perceived in a place the
party isn't in (`RESOLUTION.md` §2.4a), is that place's arrival roll: entering
uses its result and rolls nothing more. The result is kept on the place's
record, created for it if need be (§3.16), and stands until the party enters.

The time roll still runs while the party stays, so a cleared place is never
permanently safe. `rearmHours` counts time passed on the clock, however it
passed (`RESOLUTION.md` §5.2).

### 3.16 Places — which place is which

Depletion, vendor visits, terrain, re-entry, enemies left behind, and arrival
rolls made ahead of time all belong to a **particular place**. If a place were
only its name, "Apt 202" and "apartment 202" would be two apartments: searched
twice, rolled twice, with the Shamblers left in one missing from the other. So
the fork keeps a record per place, and everything keys off the record's `id`.
Decided 2026-12-21.

**The place record** is campaign state, one set per chat:

| Field | Meaning |
| --- | --- |
| `id` | Stable. The slug of the name it was created with (`MEMORY_CONTRACT.md`'s slug rule), with a number added if that slug is taken (`pharmacy_2`). Never changes, even when the place is renamed. |
| `name` | What the HUD and the state block call it. A second place with a name already in use is shown with a number (`House (2)`) until the player renames it. |
| `aliases` | Other names it goes by: authored ones, and ones the player used or confirmed. |
| `seenAs` | Names the Scene Tracker has given it. Compared only with later Scene Tracker names, never with the player's words. |
| `kind` | The scavenge table that describes it (§3.12), or none. |
| `parent` | The place it is inside, or none. |
| what happened there | Whether it's depleted (§3.12), when the party last left it, where the party came in from, the enemies left there, and an arrival roll made ahead of time (§3.15). Also the items lying there: loot nobody could carry (§3.13), a body's gear, what someone dropped (`RESOLUTION.md` §6.4). They stay until taken, past `rearmHours` too. |

The party's **current place** is one record's `id`, or *en route* during a
journey (`RESOLUTION.md` §2.5), or unknown until the first one is set.

**Only a move sets the current place.** That is a `move` beat
(`RESOLUTION.md` §2.3) or a move the player makes in the HUD. The Scene
Tracker's location is a name read out of prose by a small model. It is a second
opinion (below), never the key.

**Which place a name means.** The beat pass can say outright that the words
name a new place ("a house", "the next house", "I cross the street and enter the
house"), and then step 4 applies (`RESOLUTION.md` §2.9): only the sentence can
tell a second house from the first. Otherwise, names are compared ignoring case,
articles, and punctuation, in this order:

1. **A nearby place with that name or alias.** Nearby is, closest first: the
   current place, the places inside it, the others inside the same parent, the
   places it is inside, and the places visited since the last journey that
   aren't inside another, latest first. Rooms are left out of that last group: "upstairs" in
   this house is never the upstairs of the house next door.
2. **An authored place that isn't inside another**, wherever it is. "Junction
   Market" means Junction Market from anywhere. "The basement" doesn't mean a
   basement across town, so an authored place inside another is matched only
   when nearby.
3. **The beat pass's answer.** The pass is given the nearby places, and every
   other known place whose name, alias, or `kind` (its name and aliases) shares
   a word with the message, each with when the party last left it. It says
   which one the words mean, or none (`RESOLUTION.md` §2.9). This is how "the
   chemist we hit yesterday" finds the pharmacy, and "the Larkin building" the
   Larkin Street block.
4. **A new place.** The fork creates a record with the name as written.

- **Leaving with nowhere named** ("I get out of there") goes to the place this
  one is inside; if it is inside none, back to the place the party came in
  from; and if that was the road, to a new place outside it ("Outside the
  pharmacy").
- **A vehicle the party travels in isn't a place.** Getting in or out of it is
  no move, and the journey begins when it sets off. A vehicle that isn't
  theirs, the cruiser at the curb, is a place like any other until they take
  it.
- **Moving to where the party already is** changes nothing and rolls nothing.
- **The `kind` is set once**, when the record is created, by the scavenge table
  whose `name` or an alias appears in the place's name as whole words; the
  longest match wins. A name doesn't give a place the kind of the place it is
  inside: the pharmacy's back room isn't a second pharmacy. With no match the
  `kind` is unset until the player picks one with "Search as…" (§3.12). From
  then on it stays: the apartment searched as an apartment block is one.

**Correcting a place.** The HUD shows the current place's name, `kind`, and
parent. The player can:

- **say it's another known place.** The name used becomes an alias of that
  place. Until the next message is sent, this corrects a misread `move`: the
  wrong place's roll is void and the right one's entry resolves
  (`RESOLUTION.md` §2.10). After that the story has moved on, and nothing is
  undone: the two records merge, and a fight under way goes on. The merged
  place is depleted if either was, and keeps the enemies left at both, the
  later leaving time, and the places inside either.
- **say it's a new place**, when a name matched one it shouldn't have. The
  same correction the other way: until the next message, the entry resolves
  again for a new record; after it, the new record starts from here, and what
  has already happened stands.
- **rename it.** The old name stays as an alias. Rolls stand.
- **change its `kind` or parent**, until it has been searched. Rolls already
  made stand.

**When the Scene Tracker disagrees.** Prose can move the party without a
`move`: they're dragged off, or the scene skips ahead. The fork doesn't commit
that by itself. When the Scene Tracker's location changes:

- a name that contains a name, alias, or `seenAs` of the current place, or of a
  place it is inside, agrees ("Kitchen, apartment 202" in Apartment 202),
  unless it is another known place's name;
- the first name after a move is added to the `seenAs` of the place moved to,
  unless it names another known place. It usually describes where the party
  just went. When it doesn't ("Back alley", because the reply had them chased
  out of the pharmacy), the mistake goes no further: `seenAs` is never read
  against the player's words, so "I run into the back alley" is still a move;
- anything else, outside a journey, is shown: *Scene says: Back alley.* with
  **Move there** and **Same place**. Move there is a move like any other, with
  its arrival roll. Same place adds the name to `seenAs`. Left alone, nothing
  changes, and the same name isn't asked about twice.

So every roll stays tied to something the player chose, and the model can't
move the party by narrating it.

**The first place.** A chat opens somewhere, and no `move` said so. The Scene
Tracker's first location is shown the same way, and accepting it sets the
current place with no arrival roll: the opening scene already says who is
there. The first `move` sets it too, and rolls as usual.

**Places inside places.** A place entered from within another (upstairs, a back
room, a basement, one apartment in a block) has that place as its `parent`.
The beat pass says so with the move (`RESOLUTION.md` §2.9); the HUD asks when a
move is made there.

- **Being inside counts as being there.** While the party is in the back room
  it hasn't left the store: the store's `rearmHours` don't start, a vendor's
  visit doesn't end, and a wandering vendor there isn't discarded.
- **Going back out into the parent isn't an arrival**, if the party has been in
  it since it came inside. Nothing rolls, but enemies left there are still
  there and are met (§3.15). A parent the party hasn't been in yet, because it
  climbed in upstairs, rolls its arrival the first time.
- **A move passes through the places between.** From the basement to the street
  goes through the building; from the street to the basement does too; from
  one apartment to the next goes through the block. Each is entered in turn by
  the rules above, and one where something waits or arrives stops the move
  there. The others pass without a word.
- **A listed route skips them.** A `move` that names an exit in the `terrain` of
  the place it leaves or of a place it passes ("up the fire escape") goes
  straight there. A place inside that has terrain of its own is reached only
  through its own exits: the fire escape doesn't lead to the basement. A place
  with none gets the way in added to its exits, so the party can leave as it
  came. A route the state doesn't list ("through a window") is an `opening`,
  and the model judges it (`RESOLUTION.md` §2.4a).
- **Encounter data is inherited** from the nearest parent that has any
  (§3.15), through as many levels as there are. Terrain and searches aren't:
  each place has its own.
- **A thing searched but not entered** is a place inside the current one: the
  cruiser at the curb. Searching it is not a move, so there is no arrival
  roll, and there is one of each `kind` per place: a second cruiser on the
  same street is the same record. Entering it is a `move` like any other.

**On the road** there is no place. Leaving on a journey starts `rearmHours` for
the places left. A new destination gets its record on arrival. Enemies left
behind on the road are gone, unless `unique`.

**`places[]`** — optional. A world can name places in advance. They are
starting records, copied into campaign state at bootstrap (§4.1):

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among places. The slug of `name`. |
| `name` | string | yes | Matching the place's lorebook naming. |
| `aliases` | string[] | no | Other names it goes by. For a place that isn't inside another, only names that mean this place anywhere. |
| `kind` | string | no | A scavenge table `id` (§3.12). Absent ⇒ none; the name isn't matched. |
| `parent` | string | no | The `id` of the place it is inside. |
| `note` | string | no | One line, observable register, used instead of the `kind`'s `note`. |
| `encounters` | object | no | As in §3.15, used instead of the `kind`'s. |
| `terrain` | object | no | As in §3.12, used instead of the `kind`'s. |

Author the places where being that place matters: a settlement with a trader, a
landmark, a basement that has to be a dead end. The rest of the world is
covered by kinds, and gets its records as the party walks into it.

### 3.17 Gifts, jobs, and who holds what

People hand things over: a trader throws in a dressing, a mayor pays for a job, a
stranger shares her last rounds. Decided 2026-12-24. A model that wants to please
would make every one of them generous, so whatever a person gives needs a source,
and there are four:

| Who gives | What they can give |
| --- | --- |
| **A character with a sheet** (§3.4), in the party or not | What is on the sheet: inventory, equipment, money. It leaves them. |
| **A vendor** (§3.10) | What is in stock, or money from their funds. It leaves them, and it counts toward the day's limit below: goods with a price aren't free because the talk went well (`RESOLUTION.md` §2.8). |
| **Anyone, for a job** | The job's pay (below). |
| **Everyone else** | Small things, up to the day's limit. |

How a reply is read for them, and how the player accepts, is `RESOLUTION.md` §6.5a.

**`system.gifts`** — optional. How generous the world is, in currency units:

```jsonc
"gifts": {
  "perDay": 50,     // what strangers and vendors give away in one in-world day, all of them together
  "maxPay": 300     // the most a job made up in play can pay
}
```

- **`perDay`** counts items at their catalog `price` and money at face value. It
  starts over each in-world day (`RESOLUTION.md` §5.2). An item without a `price`
  never comes this way.
- **`maxPay`** caps the whole pay of one job the same way.
- Either one absent is `0`: strangers give nothing, or only authored jobs pay. A
  world without `system.currency` has neither.

Size them against the world's searches. In the §8 world a pharmacy holds about $99
on average and an apartment block $21, so $50 a day is a dressing and a few
rounds: a kindness, not a supply line.

**`jobs[]`** — optional. Work the world offers, with its pay set in advance:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | snake_case, unique among jobs. |
| `from` | string | yes | Who offers it: the slug of a character (`MEMORY_CONTRACT.md` §4). |
| `task` | string | yes | One line: what they want done, as they would put it. |
| `pays` | array | yes | Inventory lines (§3.11): items, money, or both. No cap, and set aside for the job: it isn't in the giver's stock, funds, or sheet. |
| `needs` | array | no | What the fork checks before the pay is due. All must hold. Absent ⇒ the story decides. |

Each entry of `needs` is one of:

- `{ "bring": itemId, "qty"?: int }` — the giver gets the item: the party gave it to
  them earlier (the job notes it), or has it when the pay is due, and it goes over
  then.
- `{ "defeat": bestiaryId }` — a `unique` entry whose defeat is in campaign state.
- `{ "reach": placeId }` — the party has been there since taking the job.

**The job list** is campaign state. A job is *offered*, then *open* once the player
takes it, then *paid*, once and for good. The player can drop one from the HUD, and
an authored one is then on offer again.

- **Jobs made up in play** join the list when a reply offers one and the player takes
  it (`RESOLUTION.md` §6.5a). Who, what for, and the pay are fixed at that moment,
  the pay within `maxPay`. Each person can have one of these open at a time. They
  have no `needs`: the fork can't tell whether the pharmacy was really cleared, and
  the cap is what keeps that harmless.
- **Pay from someone who has things comes out of what they have.** When a vendor or a
  character with a sheet pays a job made up in play, it leaves their funds, stock,
  or sheet. What they can't cover isn't paid.
- **A giver the state lists as dead** pays nobody. Their open jobs close.

**Who holds what.** An item that leaves the party for a person isn't lost track of.
Given or taken, it goes to that person's sheet or stock if they have one. Otherwise
the fork keeps it on a **held list**, the same copy with its wear and its rounds,
under the name of whoever has it. If it comes back, it is that copy, and it counts
toward no limit.

---

## 4. Consumer lifecycle — designed, not implemented

Normative for the consumer once it is built. Recorded here so both sides share
the same picture of what the starting values are *for*.

### 4.1 Bootstrap

On the first RPG action in a chat with no campaign state (pristine), the consumer
reads the carrier and **snapshots the whole payload** into the chat's campaign
state: `system`, `items`, `bestiary`, `scavenge`, and `encounterTables` as the
campaign's rules, and `sheets`, fixed-vendor `stock`, and `places` as its
starting state. A fixed vendor's `location` that isn't a place `id` is matched
to a place by name, or becomes a new place record with that name (§3.16). Stateful inventory lines are
expanded into individual copies with consumer-assigned ids (§3.11). Fixed vendors'
`funds` roll on their first refresh (§3.10.2). The clock starts
(`RESOLUTION.md` §5.2). It records a content hash of the
carrier alongside the snapshot.

Snapshotting the rules, not just the sheets, means a world revised mid-campaign
changes nothing in that campaign. The hash lets a later consumer notice the
difference and *offer* an update (§7). It never applies one silently.

### 4.2 Campaign state is per chat

- **A new chat starts fresh** from the world's starting values.
- **A branched chat inherits** the campaign state at the branch point. If state
  lives in chat metadata, SillyTavern's branch copy gives this for free.
- Nothing is shared across chats. A campaign that spans several chat files is
  deferred (§7).
- **A dead companion stays dead in every surface the consumer controls.** In
  a group chat her card is muted, so she can't take a turn. Her lorebook keeps
  firing, because other characters remembering her needs it; the dead line in
  the state block (§4.5) outranks its present tense. The fork records the death
  in her npc-memory too; if `MEMORY_CONTRACT.md` needs a field for that, it is
  a change to both repositories.
- **A chat whose `{{user}}` died is ended** (`RESOLUTION.md` §3.7f). The reply
  that narrates the death is the last one: the consumer replaces the input with
  **Start a new chat**. Swipes of that reply stay possible and replay the same
  death. Editing, deleting, and branching are not policed
  (`OUTCOME_AUTHORITY.md` §8).

### 4.3 Encounters and the working copy

When combat starts, the consumer creates a **working copy**. It holds the
participating sheets, plus one instance per spawned enemy, each with its
range-rolled numbers, its distance and the party member it's engaged with,
whether it's in cover, unaware, pinned, flanking, hobbled, or feeding, and which
boss phases have fired (`RESOLUTION.md` §3.3–§3.4c). It also holds whether
the encounter is a chase, each downed character's bleed-out clock, who is being
carried, each party member's suppression, the current place's terrain record
with each door's hold, every status gained or ended in the fight, and which
morale triggers have fired (`RESOLUTION.md` §3.4d–§3.7g). All combat changes go to the working copy, and none of them touch
campaign state until the encounter ends.

**Swipes and regenerations replay the exchange.** Every roll in an exchange,
the party's and the enemies', is pinned to the user message that made it
(`OUTCOME_AUTHORITY.md` §4.2), so a swipe asks for new prose and gets the same
results. Rewinding or deleting messages inside the fight discards the
working-copy changes those messages made, and editing a user message makes it
a new attempt that rolls again (`OUTCOME_AUTHORITY.md` §1.2).

Rounds fired, magazines swapped, fire-mode switches, refills, and wear during
the fight all go to the working copy too. A live HUD shows the working copy.

When the encounter ends, the sheets' changes from the working copy are committed
(§4.4), recovery rolls for spent `direct`-feed ammunition resolve (§3.8.3), loot
rolls resolve into inventory, and the instances are discarded, except those
left at the place. Enemies still alive that the party escaped from, lost, or
walked away from are recorded at the place where they were left, with
their HP and statuses, and re-entry meets them there (§3.15). On the road there
is no place to record them, and they are gone (§3.16). Enemies that broke
and fled on their own are gone, unless `unique` (§3.5). Loot that would
push a sheet over its carry limit (§3.13) stays on the ground for the player to
pick through.

A **wandering vendor** instance (§3.10.2) is temporary in the same way, without
a working copy. Trades with it commit normally, and the instance itself (funds,
remaining stock) is discarded when the party leaves.

### 4.4 Commits and rewind

Campaign state changes only at **commits**:

- an encounter ends;
- an item is used, gained, or lost (loot, a consumable, a trade);
- outside an encounter: rounds are fired, a weapon is reloaded or refilled, or a
  copy wears (§3.8–§3.9);
- a purchase or sale with a vendor (the party's inventory, the vendor's stock,
  and the vendor's funds all change, §3.10);
- a fixed vendor's funds refresh, or a wandering vendor spawns (§3.10.2);
- a search resolves, including depleting the place (§3.12);
- the current place changes, or a place record is created, renamed, corrected,
  merged, or given a `kind`, parent, or alias (§3.16);
- an arrival roll resolves, made on entering or ahead of time, or the party
  leaves a place (starting its `rearmHours`); an encounter ends with enemies
  left at a place; recorded enemies are discarded when `rearmHours` run out
  (§3.15);
- an item moves between party sheets (§3.13), or between the party and someone
  outside it: a gift, pay, help, something given or stolen (§3.17);
- a job is taken, paid, or dropped (§3.17);
- equipment changes;
- a permanent effect applies (a `target: "max"` item effect);
- a sheet reaches an `atZero` of `"dead"` or dies by its death path, or a
  `unique` bestiary entry is defeated, or flees or is escaped from with its HP
  and statuses (`RESOLUTION.md` §3.7);
- a status is gained, treated, worsens, or heals outside an encounter
  (`RESOLUTION.md` §3.7g);
- time passes: the clock moves by what the player's message or HUD action cost,
  with everything that fell due on the way (`RESOLUTION.md` §5); or the player
  corrects it by hand;
- rest gives back HP or stamina (`RESOLUTION.md` §3.7g);
- party membership changes, a party member left behind included
  (`RESOLUTION.md` §3.7e);
- a companion's standing order changes (`RESOLUTION.md` §3.5);
- a reply is read: harm, a loss, or a companion's shots and reloads, or the
  player corrects that reading (`RESOLUTION.md` §6).

Each commit records **the message id it happened at** plus its diff. What was read
from a reply belongs to that one swipe of it (`RESOLUTION.md` §6.8). Deleting or
rewinding to before that message reverts the commit. That covers the one rewind
the working copy can't: going back past a fight that already ended. A diff log is
recommended over full snapshots because it is smaller and doubles as an audit
trail.

### 4.5 What the model sees

The model never sees the raw carrier (§2). The consumer injects a compact
**state block** each turn. It opens with the clock: the day, the time, the time of day,
and how much time has just passed (`Day 3, 14:20, Afternoon — 15 minutes since
the last message`), or, on a journey, when the party arrives. It covers the
party's current resources, equipment, and `buildNote`. For weapons: which one is in hand (§3.11), the equipped weapon's mode, rounds in the inserted
magazine (or loaded, for `internal` feed), how many loaded magazines remain, and
any copy that is `broken`. "Last magazine" and "no loaded magazines, 45 loose
rounds" are exactly the facts the model must not drift from. Money is shown with
the currency `symbol`. With `system.carry`: each party member's load against
their limit and the encumbrance tier in force, with its `note`. While the party
is trading: the vendor's funds and stock with current values. After a search:
what it turned up. After an arrival roll: what is here, with the group's
`note`, or that nothing is (§3.15). With `system.exertion`: each party member's stamina beside
HP. Each status a party member has, one line each with its `note` and what it
stops (`Maya — broken arm: hand strapped to her chest; can't carry anyone`). Each companion's standing order, one line each (`Maya — order: covering
the door`). The current place by its `name`, with the place it is inside
(`Basement, in the Larkin Street block`), its exits (§3.12), the items lying
there (§3.16), and the known places inside it. Outside a fight, the jobs: the open
ones with their pay, and any offered by someone who is here, judged as for a vendor
(§3.10.3); what strangers can still spare today; and what others hold of the
party's (§3.17). During combat it adds the
encounter: each instance's name, rough condition, range band (and who it's
engaged with), awareness, and `note`, plus any boss `phases` note that has
fired, each party member's stress level with its `note` (§3.2), whether the
party is in a chase, and each downed character's bleed-out clock. A dead
character is shown as dead with the cause (`Maya — dead (eaten, exchange 14)`)
every turn from then on, on a roster line that states the rule with it: the
dead don't speak, act, or react, and appear only as a body or in memory. Each exchange's resolved results arrive beside it as their
own block (`RESOLUTION.md` §3.6). Exact
numbers versus descriptive condition ("badly hurt") is a consumer presentation
choice. The block is authoritative fact, the same standing as the dice oracle's
injected facts (`DICE_ORACLE.md` §1). Where an earlier reply told something that
didn't happen, a one-line note follows that reply (`RESOLUTION.md` §6.6).

### 4.6 Rolls and what the reply changes

Every roll is made by the consumer and logged against its message id: spawn
ranges, loot, combat, and the HP a narrated fall costs. The model only tells the
story. A small-model call then reads the reply for a short, closed list, and the
fork does the counting (`RESOLUTION.md` §6):

- **Counted at once:** harm to a party member, an item lost or broken, a
  companion's shots and reloads. The player can correct a misreading.
- **Offered to the player:** a companion using something on someone, or handing it
  over; a gift, help, a job, or its pay from anyone else (§3.17).
- **Never counted:** finds, healing that came from nowhere, attacks by enemies the
  fork didn't place, the dead acting. The player can choose to fight those
  enemies.

**A fight isn't read.** The fork resolves what each side does and what it costs
before generation (`RESOLUTION.md` §3), and the model narrates the injected
result.

**The reply says how many shots; the fork counts the rounds.** "She fires twice" is
two trigger pulls; the consumer multiplies by the current fire mode's `rounds` and
decrements the inserted magazine. The model never gives a remaining-rounds
figure, the same way it never gives an HP total. **Nothing is counted
twice:** trigger pulls the player's message declared are resolved and deducted
before generation (`RESOLUTION.md` §2.9), and the model's narration of those
same shots is not counted again.

**Narration never mints catalog items.** A catalog item enters the campaign only
through a fork roll (bestiary loot, a scavenge table, a wandering vendor's
stock), a trade, the authored starting state, or a person who gives it, within
§3.17's limits and with the player's say. If the model narrates "a box of
9mm under the counter" that no roll produced, the consumer doesn't commit it.
Otherwise the model becomes the loot table, and a model that wants to please
hands out ammunition whenever things get tense (producer `CLAUDE.md`
principle #13). Ordinary uncatalogued objects the scene supports stay free to
pick up and carry no stats (`OUTCOME_AUTHORITY.md` §3.2).

**Table rolls are HUD actions.** A search rolls its scavenge table only when the
player chooses the search action (§3.12); the model's narration of searching
never triggers one.

---

## 5. Graceful degradation

Absence never errors, matching every other seam:

- No `[[RPG_STATS]]` entry, a disabled entry, or unparseable JSON ⇒ no RPG
  layer for that world. Every existing world is unaffected.
- No `persona` sheet ⇒ the payload counts as absent, logged once.
- A reference to an undeclared key (resource, proficiency, slot) or an unknown
  item id is dropped with a console warning. The rest of the sheet still seeds.
- A sheet value outside its bounds is clamped to `min ≤ current ≤ max ≤ cap`,
  with a warning.
- A malformed range (missing `base`, negative `spread`) falls back to `base`, or
  to the system `min` if `base` is missing.
- An `npc` link or an `npc` sheet `id` that matches no manifest id still seeds.
  The fight just has no lorebook voice to draw on. Not an error.
- A weapon whose `ammo` names no known item (an unknown magazine or round id)
  seeds, but can't be loaded; warning. A magazine with no `accepts` or no
  `capacity` is treated as a non-stateful item.
- An unknown `feed` value ⇒ the `ammo` block is ignored and the weapon is treated
  as melee; warning. An unknown `mode` falls back to the first fire mode.
- `loaded` above `capacity` or `durability` above `max` is clamped, with a
  warning.
- `price` or `vendors` present with no valid `system.currency` ⇒ prices are
  ignored and vendors don't load; logged once.
- A vendor line in a scavenge table that names no `wandering` vendor is dropped;
  warning. An unknown `kind` loads as `"fixed"`; an unknown `fundsRefresh` as
  `"visit"`.
- More than one `fallback` scavenge table ⇒ the first wins; warning.
- An `encounters.table` or `system.travel.table` that names no encounter table
  ⇒ no encounters there; warning. A `spawn` entry naming no bestiary entry, or
  a group `vendor` naming no `wandering` vendor, is dropped; a group left with
  nothing is dropped. A table with no groups turns every hit into a miss.
- An unknown `on` value is ignored, and a group with none left uses the
  default (all four). An unknown `band` is `near`; an unknown `awareness` is
  `"stealth"`. A chance outside `0–1` is clamped; a negative `rearmHours` is
  `0`.
- No `encounters` on a place and nothing to inherit ⇒ no arrival, time, or
  noise rolls there. No `system.travel` ⇒ journeys are quiet
  (`RESOLUTION.md` §2.12).
- `system.carry` declared but a party sheet has no `carry.max` ⇒ that sheet has no
  limit; warning. A starting load above the limit seeds anyway, with a warning;
  nothing more can be picked up until it's under.
- Current place unknown (no `move` or HUD move yet) ⇒ no arrival rolls,
  depletion is skipped, and trade with fixed vendors goes through an explicit
  trade action (§3.10.3, §3.12, §3.16). No Scene Tracker ⇒ nothing to disagree
  with: moves set the current place as usual.
- No `places` ⇒ every place record is created in play. A `places` entry with no
  `id` or `name`, or with an `id` already used, is dropped; warning. A `kind`
  naming no scavenge table is treated as none; a `parent` naming no place, or
  closing a loop, is dropped; warning.
- A weapon with no `combat` block has no accuracy modifier and does no damage
  (`RESOLUTION.md` §4.7). An unknown band key in `accuracy` is ignored.
- `system.stress` with a `check` that names no declared proficiency ⇒ no one
  resists triggers; warning. A level `mod` above `0` is clamped to `0`.
- `system.exertion` naming an undeclared resource ⇒ no stamina; warning.
  `system.stealth` naming an undeclared proficiency ⇒ rank 0; warning.
- An unknown `diesWhen` entry is ignored; warning. An `allDown` value the
  consumer doesn't recognise is treated as `"captured"`; warning.
- A `terrain` with an empty `exits` list is treated as no `exits` (two,
  unnamed); warning. An unknown `chokepoint` value is ignored.
- An unknown `noise` value falls back to the type default.
- A status key that `system.statuses` doesn't declare (on a sheet, in
  `inflicts`, in `immune`, a `treatment` or `worsens` result) is dropped;
  warning. An unknown effect in `imposes` is ignored. A `mods` value above `0`
  is clamped to `0`. A `worsens` or `stacksTo` loop is broken at the first
  repeat; warning.
- `system.carry` declared but a party sheet has no `carry.lift` ⇒ it lifts its
  `carry.max`; no `bodyWeight` ⇒ anyone who can lift can carry them; warning.
- No `system.rest` ⇒ a rest restores stamina only.
- No `system.time` ⇒ the default costs, and an opening time read from the first
  scene (`RESOLUTION.md` §5.2). A `start` that isn't a 24-hour time is ignored;
  warning. A cost or `minutes` below `0` is `0`; an unknown `costs` key is
  ignored.
- No `system.gifts`, or no valid `system.currency` ⇒ strangers and vendors give
  nothing and jobs made up in play don't pay. A negative value is `0`; warning.
- A job with no `id`, `from`, `task`, or `pays` is dropped, and so is a `pays` line
  naming no item; warning. A `needs` entry that isn't one of the three, or names
  nothing declared, makes the job one the story decides; warning.
- `morale` on a `fearless` entry is ignored; warning. An unknown `refuses`
  value is ignored.
- Unknown fields are ignored.

---

## 6. Producer conformance (World-Forge agents) — **not in force**

> **Not binding.** This contract is a draft and no agent spec references it.
> An agent that emitted a carrier today would be inventing content no seed asked
> for. The list below is the expected shape for when the wiring happens.

**Pipeline wiring, when it happens** — the same shape `[[WORLD_CALENDAR]]` and
`[[DICE_TABLES]]` used:

1. **World Seed** — a new §2j *RPG System* (resources, proficiencies, slots,
   item catalog with weapons, ammunition, and weights, bestiary, currency,
   settlement vendors and wandering vendor types, jobs and how generous strangers
   are, scavenge tables with their
   terrain and encounter chances, encounter tables, named places, travel, the
   opening time of day, carry tiers),
   plus a *Starting Build* field in §3 (protagonist) and in §4 (each statted NPC),
   including carry limit.
2. **Interviewer** — elicits the stat system for the world's genre (proposing
   the main / secondary / ranged slot default, §3.2, and asking what the world
   uses as money, which settlements trade, what kinds of place are worth
   searching, how dangerous each is, and which particular places matter by
   name, who offers work and what it pays, and how much a stranger would spare),
   then
   **derives** a proposed starting build from the protagonist description and
   presents it with its reasoning, for the player to confirm or adjust. The coma
   and ex-SAS case is the model example: a weakened `current` with the reason
   stated, ranks from the history, abilities from the training. The same for
   companions. Proposes the bestiary as enemy *types* with ranges.
3. **Refiner** — records the system and the builds in the Master Design.
4. **Architect** — authors the carrier payload in §6 (Tier 1 carrier block).
5. **Editor** — a validation step for the rules below.
6. **Compiler** — emits the carrier into the World lorebook.
7. **`tools/validate_export.py`** — a WARN-only `check_rpg_stats`, matching
   `check_world_calendar` / `check_dice_tables`.

**Expected rules** (the Editor step and validator would check these):

- [ ] (If the world is an RPG world) exactly one `[[RPG_STATS]]` entry in the
      **World (Tier 1) lorebook**, enabled (`disable: false`) and inert
      (`key: []`, `constant: false`).
- [ ] Exactly one `persona` sheet, `id: "user"`. No `npc` slug equals `"user"`.
- [ ] Every `npc` sheet `id` and every bestiary `npc` link is a manifest slug
      from the same canonical name (`MEMORY_CONTRACT.md` §4). A world emitting
      sheets for named NPCs also emits an `[[NPC_MANIFEST]]`.
- [ ] Every key used is declared in `system`. Every item reference resolves to a
      catalog `id`. Every `requires.proficiency` is declared.
- [ ] Every weapon, magazine, ammunition item, and the currency item has a
      `type` from the shared vocabulary (`OUTCOME_AUTHORITY.md` §4.5).
- [ ] Every `ammo` block has a valid `feed` and its references resolve: a
      `magazine` feed's `magazines` are items with a `magazine` block; an
      `internal` feed has `accepts` and `capacity`; every `accepts` id is a
      catalog item. Every magazine's `accepts` resolves to round items.
- [ ] `fireModes` keys are unique per weapon; every `rounds` is ≥ 1 (a range's
      floor included). Starting `mode` values name a declared mode.
      `pullsPerAction`, where set, is ≥ 1.
- [ ] Every weapon that can attack has a `combat` block with `damage`;
      `accuracy` keys are only `engaged`, `near`, `far`; `pierce` ≥ 0. Armor
      carries `combat.armor` ≥ 0. A natural attack's `rank` is within
      `[0, maxRank]`.
- [ ] With `system.stress`: `check` names a declared proficiency, both level
      `mod`s are ≤ 0 with `overwhelmed` at or below `shaken`, `outnumbered`
      is two ascending ratios, and each level `note` describes the body in
      observable register, never a feeling. Every party sheet's nerve rank is
      explained in its `buildNote` when it's unusual.
- [ ] Starting `loaded` ≤ capacity and `durability` ≤ `max`. Any non-pristine
      starting copy is explained in the sheet's `buildNote` (§3.11).
- [ ] If any `price` or `vendors` exists, `system.currency` names a catalog
      item, and that item has no `price`. Every vendor `npc` is a manifest slug.
      Every `buys` entry is a vocabulary type or `class.*` pattern.
- [ ] Every `fixed` vendor has `stock`; every `wandering` vendor has `stock` or
      `stockTable` and no `npc` or `location`. `funds` ranges stay ≥ 0.
- [ ] Every scavenge `vendor` line names a `wandering` vendor. At most one
      `fallback` table. Scavenge and stock-table lines resolve to catalog items.
- [ ] With `system.carry`: every party sheet has `carry.max`, its starting load
      (inventory + equipment) is within it, and tiers are in ascending `atPct`
      with unique `state` names. An unusual limit is explained in `buildNote`.
- [ ] Every sheet satisfies `min ≤ current ≤ max ≤ cap`; ranks are in
      `[1, maxRank]`; every bestiary range stays within `[min, cap]`.
- [ ] Every sheet has a `buildNote` that explains any non-obvious value
      (`current < max` at the start, an unusually high or low rank). Observable
      register; `{{user}}`'s note is reference data, never a behavioral mandate
      (principle #14).
- [ ] Enemy numbers meet the authoring targets in `RESOLUTION.md` §4.6: a
      common enemy dies in about 3 hits of the world's standard sidearm;
      human enemies have 60–90 HP and get their toughness from armor; an
      elite takes 4–6 exchanges for a trained, properly armed character and a
      boss 10–15; a common hit costs 5–10% of the protagonist's max HP and an
      armed elite's 15–25%. Danger scales with numbers as the curves there
      describe.
- [ ] `atZero` for `persona` and `npc` matches the boundary in Master Design
      Section 6 (principle #13). If `{{user}}`'s death is off the table, it is
      never `"dead"`, its `diesWhen` is empty, and its `allDown` is a lost
      scene the boundary permits, never `"dead"`. If death is ruled in, it says
      so explicitly: `"dead"`, or `downed` with a `diesWhen` and
      `allDown: "dead"`. Companions are checked against the boundary the same
      way, separately.
- [ ] With `system.statuses`: keys are unique and none is `downed`, `dead`,
      `hobbled`, or a stress level; every `note` is one line in observable
      register; every `mods` value is ≤ 0 and every `mods` key is `all` or a
      declared proficiency; every `treatment` tag appears on at least one
      catalog item; every `treatment`, `worsens`, and `stacksTo` target is a
      declared status (or `"dead"` for `worsens`), with no loops; a `worsens`
      to `"dead"` has a `cause`, and its `rises` names a bestiary entry; every
      `heals` and `worsens` has `hours` ≥ 1. Every `inflicts` and `immune`
      key, and every key in a sheet's `statuses`, is declared; every
      `chance` is in `0–1`. A starting status is explained in `buildNote`.
- [ ] A world whose bites or wounds can kill over time (an infection with a
      `worsens` to `"dead"`) is one whose boundary rules death in for whoever
      can catch it (Master Design Section 6, principle #13). A cure that
      exists in the world is a catalog item with the treating tag, findable
      through a scavenge table, a vendor, or loot.
- [ ] With `system.rest`: `minHours` ≥ 1 and `hpPerHour` ≥ 0.
- [ ] `system.time.start` is authored, a 24-hour time that agrees with the
      greeting. Every cost and every table's `minutes` is ≥ 0.
- [ ] With `system.carry`: every party sheet has a `carry.lift` and a
      `bodyWeight`, set from the character's build: a slight build lifts about
      its `max`, too little to carry an adult. A lift that lets someone carry a
      person much heavier than the build suggests is explained in
      `buildNote`.
- [ ] `refuses` uses only `attackParty`, `leaveBehind`, `attackUnaware`, and
      each one follows from the character's profile, never added for
      difficulty. `morale` is set only on entries that can break (people,
      animals), never on `fearless` ones, and agrees with the `note`; at most
      a few entries are `leader`.
- [ ] With `system.exertion`: `resource` names a declared resource, every cost
      is ≥ 0, `recoverPerExchange` ≥ 0. With `system.stealth`: `check` names a
      declared proficiency. Party sheets' stamina and stealth ranks are
      explained in `buildNote` when unusual.
- [ ] Every `terrain` exit has a `label`; `chokepoint` is `narrow` or `tight`.
      A place described as having one way out authors one exit.
- [ ] Every `encounters.table` and `system.travel.table` names an encounter
      table. Every group has exactly one of `spawn` or `vendor`; every `spawn`
      entry is a bestiary id with `count` ≥ 1, and every `vendor` a `wandering`
      vendor. `band`, `awareness`, and `on` use only their listed values; every
      chance is in `0–1` and `rearmHours` ≥ 0.
- [ ] Every place `id` is the slug of its `name` and unique; every `kind` names a
      scavenge table and every `parent` a place, with no loops. Names match the
      lorebook's. A place that isn't inside another has no name or alias that
      is only a kind of place ("the pharmacy", "the market"). Two places inside
      the same parent share no name or alias.
- [ ] Every fixed vendor's `location` is a place `id`, or the plain name of a
      place nothing else needs to refer to. A settlement authors its
      `encounters`, so the `fallback`'s never apply to it.
- [ ] Danger agrees with the place's `note` and the World Seed: a place
      described as overrun has a high `arrival`, a safe house's chances are
      near `0`. An `unaware` group's `note` says why it hasn't noticed. A
      `unique` boss appears only in a table drawn by the places the story puts
      them, never in a shared table every street uses.
- [ ] Every job's `from` is a named character, every `pays` line and `bring` names a
      catalog item, every `defeat` a `unique` bestiary entry, every `reach` a
      `places` id. A `task` with a condition the fork can check authors it in
      `needs`. `gifts.perDay` is below what a good search yields.
- [ ] `pursues`, `fearless`, and `feeds` agree with the `note`: an enemy that
      runs people down pursues, the mindless dead are fearless.
- [ ] Every bestiary entry that names a cast member carries `npc`. A bestiary
      `note` doesn't restate its Tier 1 lore entry.
- [ ] Every bestiary entry that fights has a source of attacks: `attacks`, or
      an equipped weapon (which attacks once its `combat` numbers exist,
      `RESOLUTION.md` §3.4). Attack `key`s are unique per
      entry, every `reach` is `melee` or `ranged`, and `damage` ranges stay
      ≥ 0. `speed` is ≥ 1. `tactics` (on the entry and on each phase) uses
      only `attack`, `close`, `cover`, `withdraw`, `flee`, `suppress`, `flank`,
      and `flee` appears only where `fleeAtHpPct` is set. `tactics` and `phases` agree with the
      `note`: an enemy described as fighting from cover lists `cover`.
- [ ] No starting values appear in prose lorebook entries or cards. The carrier
      is the single source, and a number in prose becomes a second, stale copy.

---

## 7. Deferred and reserved

Deliberately absent from v0. Each one is a later, additive version. The
mechanics among them (combat, refill time, encumbrance effects, repair checks,
restocking) are specified in [`RESOLUTION.md`](./RESOLUTION.md), written from
the fork side. Any new authored data they need is added here.

- **Combat resolution** — fights between enemy groups, and play-testing the
  calibration. The encounter data that sets awareness and ambush is §3.15.
  The structure is drafted in `RESOLUTION.md` §3 (exchange, budget, enemy
  side, escape, death) and §4 (the core roll), with its data in §3.2, §3.3,
  §3.5, §3.7, and §3.12 here.
  Per `DICE_ORACLE.md` §7.3, rolls are likely server-authoritative.
- **Statuses** — defined 2026-12-05 (§3.14, `RESOLUTION.md` §3.4d, §3.7g).
  Still reserved: statuses that spread between characters, and effects beyond
  the fixed list (blindness, a stance a status forces).
- **Levels, XP, and growth** — how `max` and ranks rise. v0 already allows `max`
  to change through `target: "max"` effects; systematic growth is later.
- **Regeneration beyond rest** — rest and medicine are defined (§3.2 `rest`,
  `RESOLUTION.md` §3.7g). Still reserved: `max` climbing back as a weakened
  body recovers (the post-coma operator getting stronger), which is growth.
- **Weapon combat numbers** — the `combat` shape is drafted (§3.3) and the
  §8 numbers are calibrated against `RESOLUTION.md` §4.6. Still reserved:
  reach (knife vs. katana). Suppression is defined (`RESOLUTION.md` §3.4b).
- **Repair** — restoring durability (a repair kit item, a vendor service, a
  proficiency). Until then a `broken` copy stays broken.
- **Ammunition realism** — a chambered round (+1), dropping magazines on a speed
  reload, mixed round types in one magazine, ammunition variants with different
  effects.
- **Encumbrance mechanics** — what a carry tier does to stamina. A tier's `mod` on rolls and `dash: false` are defined (§3.2).
- **Carry bonuses** — a bigger backpack or a cart raising `carry.max` (an item
  field plus a slot for it).
- **Two-handed and dual-wield rules.**
- **Economy depth** — fixed-vendor restocking (the reserved `stockTable`),
  haggling and reputation pricing, more than one currency, exchange rates.
- **Scavenge respawn** — depleted places refilling over time.
- **Hunger, thirst, and lost sleep** — needs that build up with the clock.
- **Job depth** — jobs that open other jobs, deadlines, several stages, and pay in
  something other than items (standing, a place to sleep).
- **Encounter depth** — danger that changes with the time of day (the clock
  that needs exists, `RESOLUTION.md` §5.3), kinds of
  route and modes of travel (a road versus open country, on foot versus by
  car), non-hostile encounters other than vendors (a survivor, fresh signs
  that something passed through), gunfire drawing more than a quiet noise,
  group sizes that scale with the party's size, and pursuers that go looking
  for the party (§3.15).
- **Dice-notation ranges** (`3d10+25`) alongside `base ± spread`, reusing the
  oracle's roll grammar.
- **Weighted or exclusive loot tables** beyond independent `chance` lines.
- **Arc-gated spawns** — a bestiary entry that only appears in some arcs.
- **World-update migration** — offering to apply a revised carrier to a running
  campaign, using the §4.1 hash.
- **Campaigns spanning several chats.**
- **Outcome authority** — what `{{user}}`'s message can and cannot change:
  swipes replaying pinned rolls, corrections limited to parse errors, `downed`
  recovery rules, and a legality check before generation. Explored ahead of
  time in [`OUTCOME_AUTHORITY.md`](./OUTCOME_AUTHORITY.md) (Draft), which
  lists the passages here it expects to change (its §9).

---

## 8. Worked example — zombie world (strict JSON)

An illustrative carrier `content` for a zombie-apocalypse world. `{{user}}` is an
ex-SAS operator who woke from a coma into the outbreak and took a pistol off a
dead officer on the way out of the hospital. Maya Okafor is a nurse companion. A
full world would declare all its zombie types; three are shown, plus a human
elite and a named boss. Dollars are the currency here only because this world
kept them; caps, euros, or ration chits work the same way.

The economy loop is visible end to end. Scavenge tables (a pharmacy, a police
cruiser, an apartment block) turn up worn guns, magazines with a few rounds in
them, and sometimes a squatter willing to trade. Two settlement vendors buy
what's found at a fraction of its condition-adjusted value. One of them, a
gunsmith in Northgate, has a single pristine Beretta M9 priced well above base:
the reward for a lot of scavenging. Carry limits make each trip back a choice
about what to leave.

The opening state is built for tension on purpose: `{{user}}` has a Glock with
9 rounds in the magazine, one empty spare, and 11 loose rounds in a pocket. Two
reloads' worth of ammunition, and the second one has to be refilled first.

The bestiary shows the fight data (`RESOLUTION.md` §3). The zombies have
natural `attacks` and the default tactics: hit what's in reach, otherwise come
closer. The Runner's `speed: 2` is its note made mechanical. The Rogue Operator
and Colonel Hale fight with their equipped weapons, so they have no `attacks`:
they roll with the C8's and the Glock's `combat` numbers and their own rifle
ranks, and their stab vests take 4 off each hit. The operator takes cover first and breaks off at a quarter of its HP,
and Hale stays back until his phase at 50% switches him to closing in.

The numbers are calibrated against `RESOLUTION.md` §4.6: one Shambler is
trivial and five mean run; one Rogue Operator is a costly fight with a rifle,
two are very bad odds, four in the open are game over. On the weapons: the
Glock is good at arm's reach and poor across a street, the carbine the
opposite; the carbine goes clean through a vest, and the Glock loses 3 points
of every hit to one. Stress is
on: `{{user}}`'s nerve 4 resists most triggers, and Maya's 2 resists few.

Getting away is built in too (`RESOLUTION.md` §3.3a–§3.7f). A dash costs 10
stamina, and the post-coma `{{user}}` has 60: six dashes, then trouble. The
zombies are `fearless` and `feed`; Runners and Rogue Operators `pursue`, and
the operators break off when the dead turn up. Operators pin and flank in
pairs. Running with Maya means rolling evasion at her stealth 1, not
`{{user}}`'s 3. A basement has one way out and narrow stairs: a dead end, and
the place for a last stand. `{{user}}` and Maya go down at 0 HP, and die if
they bleed out, are hit again, or are eaten, and nobody left standing means
death. Only Maya's Triage gets someone up mid-fight.

Wounds outlast the fight (`RESOLUTION.md` §3.4d, §3.7g). Guns and blades can
start bleeding, which leaves a trail the Runners follow and clots in an hour
if it's light; a Bloated's slam can break bones. A Shambler's bite infects
one time in five, and an infection runs two days of fever and delirium before
the bitten turn. The antiviral that stops it is a rare find in pharmacies.
The dead don't bleed. Rest gives back all stamina and 2 HP an hour; a medkit
gives 40 HP and full stamina, and under fire it takes a first-aid roll.
`{{user}}` can carry Maya; Maya, built slight, can't lift `{{user}}`. She
won't fire on a party member or walk away from one. Rogue Operators break
when half of them are down, and they can be talked down; the dead can't.

People can be kind, a little: strangers and traders together give away $50 a day at
most, about a dressing and a few rounds. Sal has one job on offer, a shotgun for an
antiviral, and by the time the party finds one it may need it more than he does.

Play opens at 14:00 on Day 1, with seven hours of daylight. The world keeps the
default time costs, and only the police cruiser, a quick search, sets its own.

```json
{
  "schema": 0,
  "system": {
    "resources": [
      { "key": "hp", "label": "HP", "min": 0, "cap": 999,
        "atZero": { "default": "dead",
          "persona": { "state": "downed", "posture": "prone",
                    "allows": ["speech", "move", "position", "gear.consume"],
                    "recovery": [ { "by": "ability", "tag": "revive" },
                                  { "by": "item", "tag": "revive" },
                                  { "by": "encounterEnd", "requires": "allyStanding", "restoreTo": 1 } ],
                    "diesWhen": ["bleedOut", "harmWhileDowned", "fedOn"], "bleedOut": 3,
                    "allDown": "dead" },
          "npc": { "state": "downed", "posture": "prone",
                    "allows": ["speech", "move", "position", "gear.consume"],
                    "recovery": [ { "by": "ability", "tag": "revive" },
                                  { "by": "item", "tag": "revive" },
                                  { "by": "encounterEnd", "requires": "allyStanding", "restoreTo": 1 } ],
                    "diesWhen": ["bleedOut", "harmWhileDowned", "fedOn"], "bleedOut": 3,
                    "allDown": "dead" } } },
      { "key": "stamina", "label": "Stamina", "min": 0, "cap": 200, "atZero": "none" }
    ],
    "proficiencies": [
      { "key": "rifles", "label": "Rifles", "maxRank": 5 },
      { "key": "handguns", "label": "Handguns", "maxRank": 5 },
      { "key": "shotguns", "label": "Shotguns", "maxRank": 5 },
      { "key": "archery", "label": "Archery", "maxRank": 5 },
      { "key": "melee", "label": "Melee weapons", "maxRank": 5 },
      { "key": "hand_to_hand", "label": "Hand-to-hand", "maxRank": 5 },
      { "key": "first_aid", "label": "First aid", "maxRank": 5 },
      { "key": "nerve", "label": "Nerve", "maxRank": 5 },
      { "key": "stealth", "label": "Stealth", "maxRank": 5 }
    ],
    "equipmentSlots": [
      { "key": "main", "label": "Main weapon" },
      { "key": "secondary", "label": "Secondary" },
      { "key": "ranged", "label": "Ranged" },
      { "key": "armor", "label": "Body armor" }
    ],
    "currency": { "item": "dollar", "symbol": "$" },
    "refill": {
      "outOfCombat": "free",
      "inCombat": { "outcomes": { "success": "full", "partial": "half", "fail": "none" } }
    },
    "pricing": { "condition": { "floor": 0.2, "broken": 0.05 } },
    "carry": {
      "unit": "kg",
      "tiers": [
        { "atPct": 60, "state": "burdened", "note": "Slower on foot; tires faster; climbing is hard work.", "mod": -5 },
        { "atPct": 90, "state": "overloaded", "note": "Can't run. Every stair and fence is a struggle.", "mod": -15, "dash": false }
      ]
    },
    "stress": {
      "check": "nerve",
      "levels": {
        "shaken": { "mod": -10, "note": "Hands unsteady, breathing fast and shallow." },
        "overwhelmed": { "mod": -25, "note": "Tunnel vision, hands shaking hard, fine control going." }
      },
      "outnumbered": [3, 6]
    },
    "stealth": { "check": "stealth" },
    "exertion": { "resource": "stamina", "costs": { "dash": 10, "disengage": 5 }, "recoverPerExchange": 3 },
    "rest": { "minHours": 1, "hpPerHour": 2 },
    "gifts": { "perDay": 50, "maxPay": 300 },
    "travel": { "table": "roads", "perHour": 0.06, "defaultHours": 1 },
    "time": { "start": "14:00" },
    "statuses": [
      { "key": "bleeding", "label": "Bleeding", "note": "Blood soaking through the clothes; drips where they walk.",
        "imposes": { "hpLoss": { "perExchange": 2, "perHour": 5 }, "trail": true },
        "treatment": [ { "tag": "bandage", "result": "clear" } ],
        "heals": { "hours": 1 }, "stacksTo": "bleeding_heavy" },
      { "key": "bleeding_heavy", "label": "Bleeding heavily", "note": "Bleeding fast; pale, hand clamped over the wound.",
        "imposes": { "hpLoss": { "perExchange": 5, "perHour": 15 }, "trail": true, "mods": { "all": -10 } },
        "treatment": [ { "tag": "bandage", "result": "clear", "check": "first_aid" } ] },
      { "key": "broken_arm", "label": "Broken arm", "note": "One arm hanging wrong, held tight against the ribs.",
        "imposes": { "mods": { "rifles": -30, "shotguns": -30, "archery": -30, "melee": -20, "hand_to_hand": -20 },
                     "noClimb": true, "noCarry": true },
        "treatment": [ { "tag": "splint", "result": "broken_arm_splinted", "check": "first_aid" } ] },
      { "key": "broken_arm_splinted", "label": "Arm in a splint", "note": "Forearm splinted and strapped across the chest.",
        "imposes": { "mods": { "rifles": -10, "shotguns": -10, "archery": -10, "melee": -10, "hand_to_hand": -10 },
                     "noClimb": true, "noCarry": true },
        "heals": { "hours": 720 } },
      { "key": "broken_leg", "label": "Broken leg", "note": "Can't put weight on one leg; every step is a lurch.",
        "imposes": { "dash": false, "noClimb": true, "noCarry": true, "mods": { "stealth": -20 } },
        "treatment": [ { "tag": "splint", "result": "broken_leg_splinted", "check": "first_aid" } ] },
      { "key": "broken_leg_splinted", "label": "Leg in a splint", "note": "Leg splinted straight; walks with a stiff, uneven gait.",
        "imposes": { "dash": false, "mods": { "stealth": -10 } },
        "heals": { "hours": 1008 } },
      { "key": "concussed", "label": "Concussed", "note": "Slow to focus; squints at light; unsteady when turning.",
        "imposes": { "mods": { "all": -15 } },
        "heals": { "hours": 24 } },
      { "key": "infected", "label": "Bitten", "note": "A bite wound, hot and angry at the edges.",
        "treatment": [ { "tag": "antiviral", "result": "clear" } ],
        "worsens": { "to": "infected_fever", "hours": 24 } },
      { "key": "infected_fever", "label": "Fever", "note": "Burning up and sweating through; shivers in warm rooms.",
        "imposes": { "mods": { "all": -10 }, "staminaMax": -30, "noRestHealing": true },
        "treatment": [ { "tag": "antiviral", "result": "clear" } ],
        "worsens": { "to": "infected_delirium", "hours": 24 } },
      { "key": "infected_delirium", "label": "Delirium", "note": "Grey skin, black veins at the wound; eyes don't track; speech slurs.",
        "imposes": { "mods": { "all": -25 }, "staminaMax": -60, "noRestHealing": true, "hpLoss": { "perHour": 2 } },
        "treatment": [ { "tag": "antiviral", "result": "clear" } ],
        "worsens": { "to": "dead", "hours": 12, "cause": "turned", "rises": "runner" } }
    ]
  },
  "items": [
    { "id": "c8_carbine", "name": "C8 Carbine", "type": "firearm.rifle", "weight": 3.4, "slot": "main",
      "requires": { "proficiency": "rifles", "rank": 2 }, "price": 900,
      "ammo": { "feed": "magazine", "magazines": ["stanag_30"] },
      "fireModes": [ { "key": "single", "label": "Semi", "rounds": 1 },
                     { "key": "burst", "label": "Burst", "rounds": 3 },
                     { "key": "auto", "label": "Auto", "rounds": { "base": 8, "spread": 3 } } ],
      "combat": { "accuracy": { "engaged": -10, "near": 10, "far": 10 },
                  "damage": { "base": 24, "spread": 5 }, "pierce": 6,
                  "inflicts": [ { "status": "bleeding", "on": "hit", "chance": 0.25 } ] },
      "durability": { "max": 300, "atZero": "broken" } },
    { "id": "stanag_30", "name": "STANAG Magazine", "type": "ammo.magazine", "weight": 0.5, "price": 30,
      "magazine": { "accepts": ["round_556"], "capacity": 30 } },
    { "id": "round_556", "name": "5.56mm Round", "type": "ammo.round", "weight": 0.012, "price": 2 },
    { "id": "glock_17", "name": "Glock 17", "type": "firearm.handgun", "weight": 0.7, "slot": "secondary",
      "requires": { "proficiency": "handguns", "rank": 1 }, "price": 350,
      "ammo": { "feed": "magazine", "magazines": ["glock_mag_17"] },
      "combat": { "accuracy": { "engaged": 10, "near": 0, "far": -20 },
                  "damage": { "base": 14, "spread": 3 }, "pierce": 1,
                  "inflicts": [ { "status": "bleeding", "on": "hit", "chance": 0.15 } ] } },
    { "id": "glock_mag_17", "name": "Glock Magazine", "type": "ammo.magazine", "weight": 0.1, "price": 20,
      "magazine": { "accepts": ["round_9mm"], "capacity": 17 } },
    { "id": "round_9mm", "name": "9mm Round", "type": "ammo.round", "weight": 0.008, "price": 1 },
    { "id": "beretta_m9", "name": "Beretta M9", "type": "firearm.handgun", "weight": 0.95, "slot": "secondary",
      "requires": { "proficiency": "handguns", "rank": 1 }, "price": 500,
      "description": "Military-issue 9mm. Clean ones haven't been seen since the first month.",
      "ammo": { "feed": "magazine", "magazines": ["beretta_mag_15"] },
      "combat": { "accuracy": { "engaged": 10, "near": 0, "far": -15 },
                  "damage": { "base": 14, "spread": 3 }, "pierce": 1 },
      "durability": { "max": 250, "atZero": "broken" } },
    { "id": "beretta_mag_15", "name": "Beretta Magazine", "type": "ammo.magazine", "weight": 0.1, "price": 20,
      "magazine": { "accepts": ["round_9mm"], "capacity": 15 } },
    { "id": "remington_870", "name": "Remington 870", "type": "firearm.shotgun", "weight": 3.6, "slot": "main",
      "requires": { "proficiency": "shotguns", "rank": 1 }, "price": 450,
      "ammo": { "feed": "internal", "accepts": ["shell_12g"], "capacity": 6 },
      "combat": { "accuracy": { "engaged": 10, "near": 10, "far": -25 },
                  "damage": { "base": 30, "spread": 8 },
                  "inflicts": [ { "status": "bleeding", "on": "hit", "chance": 0.3 },
                                { "status": "bleeding_heavy", "on": "heavy", "chance": 0.5 } ] } },
    { "id": "shell_12g", "name": "12-Gauge Shell", "type": "ammo.shell", "weight": 0.04, "price": 3 },
    { "id": "recurve_bow", "name": "Recurve Bow", "type": "ranged.bow", "weight": 1.2, "slot": "ranged",
      "requires": { "proficiency": "archery", "rank": 1 }, "price": 250,
      "description": "Quiet. The only thing that doesn't bring more of them.",
      "ammo": { "feed": "direct", "accepts": ["arrow"] },
      "combat": { "accuracy": { "engaged": -20, "near": 5, "far": 0 },
                  "damage": { "base": 18, "spread": 4 }, "pierce": 3 } },
    { "id": "arrow", "name": "Arrow", "type": "ammo.arrow", "weight": 0.03, "price": 4, "recover": 0.5 },
    { "id": "fire_axe", "name": "Fire Axe", "type": "melee.blade", "weight": 2.7, "slot": "main", "price": 60,
      "combat": { "damage": { "base": 20, "spread": 6 }, "pierce": 2,
                  "inflicts": [ { "status": "bleeding", "on": "hit", "chance": 0.3 },
                                { "status": "broken_arm", "on": "heavy", "chance": 0.3 } ] },
      "durability": { "max": 120, "atZero": "broken" } },
    { "id": "combat_knife", "name": "Combat Knife", "type": "melee.blade", "weight": 0.3, "slot": "secondary",
      "price": 40, "combat": { "accuracy": { "engaged": 10 }, "damage": { "base": 10, "spread": 3 }, "pierce": 1 },
      "durability": { "max": 150, "atZero": "broken" } },
    { "id": "stab_vest", "name": "Police Stab Vest", "type": "armor.light", "weight": 2.5, "slot": "armor",
      "price": 200, "combat": { "armor": 4 },
      "durability": { "max": 80, "atZero": "destroyed" } },
    { "id": "field_dressing", "name": "Field Dressing", "type": "consumable.medical", "weight": 0.1,
      "consumable": true, "price": 35,
      "description": "Gauze, tape, a sachet of clotting powder.",
      "effects": [ { "resource": "hp", "delta": 20 } ], "tags": ["medical", "bandage"] },
    { "id": "medkit", "name": "Medkit", "type": "consumable.medical", "weight": 1.2,
      "consumable": true, "price": 180,
      "description": "Hard case: dressings, a splint, sutures, painkillers, glucose gel.",
      "effects": [ { "resource": "hp", "delta": 40 }, { "resource": "stamina", "delta": "full" } ],
      "use": { "inCombat": { "check": "first_aid",
                             "outcomes": { "success": "full", "partial": "half", "fail": "none" } } },
      "tags": ["medical", "bandage", "splint"] },
    { "id": "antiviral", "name": "Antiviral Course", "type": "consumable.drug", "weight": 0.1,
      "consumable": true, "price": 600,
      "description": "Blister pack of an experimental antiviral. The only thing that stops a bite turning.",
      "tags": ["medical", "antiviral", "rare"] },
    { "id": "military_stim", "name": "Experimental Military Stim", "type": "consumable.drug", "weight": 0.05,
      "consumable": true,
      "description": "Unlabelled auto-injector from a quarantine lab.",
      "effects": [ { "resource": "hp", "target": "max", "delta": 10 } ],
      "tags": ["medical", "rare"] },
    { "id": "dollar", "name": "Dollar", "type": "currency.note" }
  ],
  "sheets": [
    {
      "id": "user", "kind": "persona", "party": true,
      "resources": { "hp": { "current": 100, "max": 150 },
                     "stamina": { "current": 60, "max": 120 } },
      "proficiencies": { "rifles": 4, "handguns": 4, "hand_to_hand": 4, "melee": 2, "first_aid": 3, "nerve": 4, "stealth": 3 },
      "abilities": [
        { "id": "self_treat", "name": "Self-Treatment", "type": "skill", "uses": "first_aid",
          "description": "Can dress their own wounds under pressure." }
      ],
      "inventory": [
        { "item": "field_dressing", "qty": 1 },
        { "item": "glock_mag_17", "qty": 1, "loaded": 0 },
        { "item": "round_9mm", "qty": 11 },
        { "item": "dollar", "qty": 35 }
      ],
      "carry": { "max": 50, "lift": 90 }, "bodyWeight": 82,
      "equipment": {
        "main": null,
        "secondary": { "item": "glock_17", "magazine": { "item": "glock_mag_17", "loaded": 9 } },
        "ranged": null,
        "armor": null
      },
      "buildNote": "Ex-SAS operator, home on leave when the coma took them; woke weeks later into the outbreak. Training and reflexes intact, body not: HP and stamina well below max until they recover. Took a Glock off a dead officer in the hospital stairwell: the magazine in it is half spent, the spare is empty, and the rest is a pocketful of loose rounds. Used to carrying a full combat load, about 50 kg, and feels every kilo of it now; can still get a grown adult over their shoulders. Years under fire left them hard to rattle; the body is what lets them down."
    },
    {
      "id": "maya_okafor", "kind": "npc", "party": true,
      "resources": { "hp": { "current": 80, "max": 80 },
                     "stamina": { "current": 90, "max": 90 } },
      "proficiencies": { "first_aid": 5, "melee": 1, "nerve": 2, "stealth": 1 },
      "abilities": [
        { "id": "triage", "name": "Triage", "type": "skill", "uses": "first_aid",
          "description": "Gets a downed ally back on their feet.", "tags": ["revive"] }
      ],
      "inventory": [ { "item": "field_dressing", "qty": 4 }, { "item": "dollar", "qty": 120 } ],
      "equipment": { "main": { "item": "fire_axe", "durability": 70 } },
      "carry": { "max": 30, "lift": 30 }, "bodyWeight": 58,
      "refuses": ["attackParty", "leaveBehind"],
      "buildNote": "ICU nurse who kept the ward running through the first week. Expert medic, untrained fighter: she swings the axe because she has to. It came off the corridor wall and has already been through a door and two of them; the edge is chipped. Steady over a crashing patient, never trained for being hunted. Slight build: a full pack is her limit, and she can't lift an adult. She won't turn a weapon on one of her own, and she doesn't leave a patient behind."
    }
  ],
  "bestiary": [
    { "id": "shambler", "name": "Shambler", "tier": "common",
      "resources": { "hp": { "base": 40, "spread": 10 } },
      "attacks": [ { "key": "claw", "label": "Grab and claw", "damage": { "base": 8, "spread": 3 }, "reach": "melee", "weight": 3 },
                   { "key": "bite", "label": "Bite", "damage": { "base": 14, "spread": 4 }, "reach": "melee",
                     "inflicts": [ { "status": "infected", "on": "hit", "chance": 0.2 } ] } ],
      "fearless": true, "feeds": true, "immune": ["bleeding", "bleeding_heavy", "concussed"],
      "note": "Slow, relentless, dangerous when it gets hands on you. Comes in numbers.",
      "loot": [ { "item": "field_dressing", "chance": 0.1 },
                { "item": "dollar", "chance": 0.3, "qty": { "base": 10, "spread": 8 } } ] },
    { "id": "runner", "name": "Runner", "tier": "common",
      "resources": { "hp": { "base": 30, "spread": 8 } },
      "attacks": [ { "key": "claw", "label": "Claw", "damage": { "base": 7, "spread": 3 }, "reach": "melee" } ],
      "speed": 2, "pursues": true, "fearless": true, "feeds": true, "immune": ["bleeding", "bleeding_heavy", "concussed"],
      "note": "Recently turned. Fast, closes distance before you can aim, and doesn't give up." },
    { "id": "bloated", "name": "Bloated", "tier": "elite",
      "resources": { "hp": { "base": 110, "spread": 20 } },
      "attacks": [ { "key": "slam", "label": "Slam", "damage": { "base": 16, "spread": 5 }, "reach": "melee",
                     "inflicts": [ { "status": "concussed", "on": "hit", "chance": 0.15 },
                                   { "status": "broken_arm", "on": "hit", "chance": 0.1 },
                                   { "status": "broken_leg", "on": "heavy", "chance": 0.5 } ] } ],
      "fearless": true, "feeds": true, "immune": ["bleeding", "bleeding_heavy", "concussed"],
      "note": "Swollen and slow. Bursts when it drops, and anyone close gets sprayed." },
    { "id": "rogue_operator", "name": "Rogue Operator", "tier": "elite",
      "resources": { "hp": { "base": 80, "spread": 10 } },
      "proficiencies": { "rifles": { "base": 2, "spread": 1 }, "hand_to_hand": 3 },
      "equipment": { "main": "c8_carbine", "secondary": "glock_17", "armor": "stab_vest" },
      "tactics": ["flee", "cover", "suppress", "flank", "attack", "close"], "fleeAtHpPct": 25,
      "pursues": true, "morale": 2,
      "note": "Trained, works in pairs: one pins you down while the other flanks. Hunts people who run, but not into the dead. Breaks off when badly hurt.",
      "loot": [ { "item": "c8_carbine", "chance": 0.4, "durability": { "base": 180, "spread": 80 } },
                { "item": "stanag_30", "chance": 0.7, "qty": { "base": 2, "spread": 1 },
                  "loaded": { "base": 15, "spread": 15 } },
                { "item": "round_556", "chance": 0.5, "qty": { "base": 20, "spread": 10 } },
                { "item": "field_dressing", "chance": 0.6, "qty": { "base": 2, "spread": 1 } },
                { "item": "dollar", "chance": 0.8, "qty": { "base": 60, "spread": 40 } } ] },
    { "id": "colonel_hale", "name": "Colonel Hale", "tier": "boss", "unique": true,
      "npc": "colonel_hale",
      "resources": { "hp": { "base": 300, "spread": 0 } },
      "proficiencies": { "rifles": 5, "hand_to_hand": 4 },
      "equipment": { "main": "c8_carbine", "secondary": "glock_17", "armor": "stab_vest" },
      "tactics": ["cover", "withdraw", "attack"], "morale": 4, "leader": true,
      "note": "Fights from behind his men until there are none left.",
      "phases": [ { "atHpPct": 50, "note": "His last guards are down; he stops giving orders and fights himself.",
                    "tactics": ["attack", "close"] } ],
      "loot": [ { "item": "military_stim", "chance": 1.0 },
                { "item": "stanag_30", "chance": 1.0, "qty": 3 } ] }
  ],
  "vendors": [
    { "id": "junction_trader", "kind": "fixed", "name": "The Junction Trader", "npc": "sal_moreno",
      "location": "junction_market",
      "funds": { "base": 300, "spread": 150 }, "fundsRefresh": "visit",
      "stock": [
        { "item": "round_9mm", "qty": 120 },
        { "item": "round_556", "qty": 200 },
        { "item": "shell_12g", "qty": 40 },
        { "item": "glock_mag_17", "qty": 4 },
        { "item": "stanag_30", "qty": 2, "price": 45 },
        { "item": "remington_870", "qty": 1 },
        { "item": "recurve_bow", "qty": 1 },
        { "item": "arrow", "qty": 30 },
        { "item": "field_dressing", "qty": 6, "price": 50 }
      ],
      "buyRate": 0.4,
      "buys": ["firearm.*", "ammo.*", "consumable.*"],
      "note": "Cash only. Won't touch anything that's been bitten." },
    { "id": "okoro_gunsmith", "kind": "fixed", "name": "Okoro Gunsmithing", "npc": "daniel_okoro",
      "location": "northgate_settlement",
      "funds": { "base": 600, "spread": 300 }, "fundsRefresh": "day",
      "stock": [
        { "item": "beretta_m9", "qty": 1, "price": 1400 },
        { "item": "beretta_mag_15", "qty": 3 },
        { "item": "c8_carbine", "qty": 1, "durability": 150 },
        { "item": "stanag_30", "qty": 4, "loaded": 0 }
      ],
      "buyRate": 0.5,
      "buys": ["firearm.*", "ammo.*", "armor.*"],
      "note": "Strips every gun you sell him on the bench before he names a price." },
    { "id": "squatter_trader", "kind": "wandering", "name": "Squatter Trader",
      "funds": { "base": 120, "spread": 80 },
      "stockTable": [
        { "item": "field_dressing", "chance": 0.6, "qty": { "base": 2, "spread": 1 } },
        { "item": "round_9mm", "chance": 0.5, "qty": { "base": 15, "spread": 10 } },
        { "item": "glock_mag_17", "chance": 0.3, "loaded": { "base": 8, "spread": 8 } },
        { "item": "combat_knife", "chance": 0.3, "durability": { "base": 90, "spread": 40 } },
        { "item": "shell_12g", "chance": 0.25, "qty": { "base": 6, "spread": 4 } },
        { "item": "military_stim", "chance": 0.03, "price": 900 }
      ],
      "buyRate": 0.3,
      "buys": ["consumable.*", "ammo.*"],
      "note": "Talks through a door chain. Wants medicine more than money." }
  ],
  "encounterTables": [
    { "id": "urban_dead", "groups": [
      { "weight": 6, "spawn": [ { "entry": "shambler", "count": { "base": 2, "spread": 1 } } ] },
      { "weight": 2, "spawn": [ { "entry": "shambler", "count": 1 } ], "on": ["arrival"],
        "awareness": "unaware", "note": "Slumped against the wall, not moving until it smells someone." },
      { "weight": 3, "spawn": [ { "entry": "runner", "count": { "base": 2, "spread": 1 } } ],
        "on": ["time", "noise"] },
      { "weight": 1, "spawn": [ { "entry": "bloated", "count": 1 } ] },
      { "weight": 1, "spawn": [ { "entry": "rogue_operator", "count": 2 } ], "band": "far",
        "awareness": "alerted", "ambush": true, "on": ["arrival"],
        "note": "Two of them, one already watching the doorway." } ] },
    { "id": "roads", "groups": [
      { "weight": 3, "spawn": [ { "entry": "shambler", "count": { "base": 4, "spread": 2 } } ], "band": "far",
        "note": "Drifting across the road in a loose line." },
      { "weight": 3, "spawn": [ { "entry": "runner", "count": { "base": 2, "spread": 1 } } ] },
      { "weight": 1, "spawn": [ { "entry": "rogue_operator", "count": 2 } ], "band": "far", "ambush": true,
        "note": "A car slewed across the road, two men behind it." } ] }
  ],
  "scavenge": [
    { "id": "pharmacy", "name": "Pharmacy", "aliases": ["chemist", "drugstore", "clinic"],
      "loot": [ { "item": "field_dressing", "chance": 0.6, "qty": { "base": 2, "spread": 2 } },
                { "item": "military_stim", "chance": 0.02 },
                { "item": "medkit", "chance": 0.15 },
                { "item": "antiviral", "chance": 0.03 },
                { "item": "dollar", "chance": 0.4, "qty": { "base": 30, "spread": 25 } } ],
      "terrain": { "exits": [ { "label": "shopfront", "door": true }, { "label": "back door to the alley", "door": true } ] },
      "note": "Usually hit early. Look behind the counter and in the back room.",
      "encounters": { "table": "urban_dead", "arrival": 0.4, "perHour": 0.06, "noise": 0.35 } },
    { "id": "police_cruiser", "name": "Police cruiser", "aliases": ["cop car", "patrol car"], "minutes": 5,
      "loot": [ { "item": "glock_17", "chance": 0.3 },
                { "item": "glock_mag_17", "chance": 0.5, "qty": { "base": 1, "spread": 1 },
                  "loaded": { "base": 8, "spread": 8 } },
                { "item": "round_9mm", "chance": 0.4, "qty": { "base": 12, "spread": 8 } },
                { "item": "stab_vest", "chance": 0.1, "durability": { "base": 40, "spread": 25 } } ],
      "encounters": { "table": "urban_dead", "arrival": 0.2, "perHour": 0.06, "noise": 0.4, "rearmHours": 6 } },
    { "id": "apartment_block", "name": "Apartment block", "aliases": ["flats", "apartments", "tenement"],
      "loot": [ { "item": "dollar", "chance": 0.5, "qty": { "base": 20, "spread": 15 } },
                { "item": "field_dressing", "chance": 0.2 },
                { "item": "round_9mm", "chance": 0.15, "qty": { "base": 8, "spread": 6 } },
                { "item": "fire_axe", "chance": 0.05, "durability": { "base": 80, "spread": 30 } },
                { "vendor": "squatter_trader", "chance": 0.08 } ],
      "terrain": { "exits": [ { "label": "main stairwell" }, { "label": "fire escape", "climb": true } ], "chokepoint": "tight" },
      "note": "Most doors are open. The ones that aren't, someone is behind.",
      "encounters": { "table": "urban_dead", "arrival": 0.35, "perHour": 0.05, "noise": 0.4 } },
    { "id": "basement", "name": "Basement", "aliases": ["cellar", "boiler room"],
      "loot": [ { "item": "round_9mm", "chance": 0.1, "qty": { "base": 6, "spread": 4 } },
                { "item": "fire_axe", "chance": 0.05, "durability": { "base": 70, "spread": 30 } } ],
      "terrain": { "exits": [ { "label": "stairs up", "door": true } ], "chokepoint": "narrow" },
      "note": "One way in, one way out. Dark.",
      "encounters": { "table": "urban_dead", "arrival": 0.3, "perHour": 0.02, "noise": 0.2, "rearmHours": 72 } },
    { "id": "anywhere_else", "name": "Anywhere else", "fallback": true, "depletes": false,
      "loot": [ { "item": "dollar", "chance": 0.15, "qty": { "base": 5, "spread": 4 } } ],
      "encounters": { "table": "urban_dead", "arrival": 0.25, "perHour": 0.05, "noise": 0.35 } }
  ],
  "places": [
    { "id": "junction_market", "name": "Junction Market", "aliases": ["Junction"],
      "note": "Stalls under the overpass, a guard on each ramp.",
      "encounters": { "table": "urban_dead", "noise": 0.1 },
      "terrain": { "exits": [ { "label": "north ramp" }, { "label": "south ramp" } ] } },
    { "id": "northgate_settlement", "name": "Northgate Settlement", "aliases": ["Northgate"],
      "note": "Shipping containers welded into a wall. The gate shuts at dusk.",
      "encounters": { "table": "urban_dead", "noise": 0.05 },
      "terrain": { "exits": [ { "label": "main gate", "door": true }, { "label": "drainage culvert" } ] } },
    { "id": "larkin_street_block", "name": "Larkin Street block", "aliases": ["Larkin block"],
      "kind": "apartment_block" },
    { "id": "larkin_street_basement", "name": "Larkin Street basement", "aliases": ["basement", "boiler room"],
      "kind": "basement", "parent": "larkin_street_block",
      "note": "Ankle-deep water, and something moving in it.",
      "encounters": { "table": "urban_dead", "arrival": 0.7, "perHour": 0.02, "noise": 0.3, "rearmHours": 72 } }
  ],
  "jobs": [
    { "id": "sal_antiviral", "from": "sal_moreno",
      "task": "Bring him an antiviral, sealed. He won't say who it's for.",
      "needs": [ { "bring": "antiviral" } ],
      "pays": [ { "item": "remington_870", "qty": 1 }, { "item": "shell_12g", "qty": 20 } ] }
  ]
}
```

---

## 9. Relationship to the other contracts

| Concern | Governed by |
| --- | --- |
| NPC manifest, facets, stable ids, turn tag, scenes registry | `MEMORY_CONTRACT.md` |
| Director-card tag, alias coverage, `</style_contract>`, `[[WORLD_CALENDAR]]` | `WORLD_FORGE_SYNC.md` |
| `[[DICE_TABLES]]` carrier, roll-table payload, dice-oracle injection | `DICE_ORACLE.md` |
| `[[BODY_CYCLES]]` carrier, cycle seed payload | `BODY_CYCLES.md` |
| `[[RPG_STATS]]` carrier, stat system, item catalog (weapons, magazines, ammunition, medicine), statuses, starting sheets, bestiary, currency and vendors, scavenge tables, terrain, encounters, places, and jobs | this document |
| Item `type` / `nature` vocabulary, possession and legality checks on weapons and money | `OUTCOME_AUTHORITY.md` (Draft) |
| Dice, math, modifiers, time, combat, attempt parsing, what a reply changes — how the engine uses this payload | `RESOLUTION.md` (§2–§6 Draft, rest Placeholder; fork-owned) |
| Who decides outcomes; what `{{user}}`'s message can change | `OUTCOME_AUTHORITY.md` (Draft) |

All are independently versioned. `[[RPG_STATS]]` reuses existing conventions on
purpose: the enabled-but-inert carrier flags and pristine-record seeding of
`[[WORLD_CALENDAR]]`, and the stable slug id space of `MEMORY_CONTRACT.md`. It is
the home `DICE_ORACLE.md` §7.3 reserved for stateful RPG, and it deliberately does
not trip `BODY_CYCLES.md` §7.1's generic-carrier trigger (§1.3).

---

## 10. Open questions before version 1

- ~~**How the model reports changes.**~~ Resolved 2026-12-24 (§4.6,
  `RESOLUTION.md` §6): it doesn't. A small-model call reads the reply for a closed
  list; losses count at once, gains are offered.
- **Exact numbers or descriptive condition** in the state block (§4.5), and
  whether that is a world choice (a carrier field) or a user setting. The
  combat exchange block gives both: the number and a severity band
  (`RESOLUTION.md` §3.6). The bands themselves are not yet fixed.
- **Whether `attributes` earn their place in v1.** The core roll doesn't read
  them (`RESOLUTION.md` §4.2), so nothing in combat needs them yet.
- **Carrier size.** A large bestiary plus catalog in one entry is fine for the
  consumer but heavy to hand-edit, and weapons, magazines, rounds, and vendors
  make the catalog grow fastest. Splitting into several carriers is possible
  but costs the single-read simplicity.
- **How mode switches and reloads are made** — in prose, by a HUD
  control, or both. A HUD control is the cleaner fit for out-of-fiction
  bookkeeping like a fire-mode toggle; a reload under fire is an in-fiction
  attempt and probably belongs to narration. *Partly settled 2026-11-12:* one
  the **player** writes is a `gear` beat with `op: reload`, `refill`, or `mode`,
  resolved before generation (`RESOLUTION.md` §2.3). *2026-12-24:* reloads the
  model narrates for a companion are read from the reply (`RESOLUTION.md` §6.4).
  Still open: the HUD control.
- ~~**Location identity.**~~ Resolved 2026-12-21 (§3.16): the fork keeps a
  record per place with a stable `id`, a `kind`, and a `parent`; only a move
  sets the current place; places inside places inherit encounter data from
  their parent; worlds may author `places[]`.
- **Room by room.** Every place inside a place rolls its own arrival and has
  its own search, so a player who works through a house one room at a time
  meets more and finds more than one who searches the house. Whether that is
  fair play or needs a limit (a cap per parent, chances that shrink with
  depth) is for play-testing.
- **Sharing place ids with npc-memory.** The `npcmem` turn tag's `location` is
  a free-form label (`MEMORY_CONTRACT.md`). Recording the place `id` there
  would let a character remember where something happened under every name the
  place goes by. A change to that contract, and its own round.
- ~~**Matching a search to a table.**~~ Resolved 2026-11-11: a search is an
  explicit HUD action (§3.12). Free prose only suggests the matching action and
  never rolls a table; the manual "Search as…" choice covers places whose names
  match nothing.
- ~~**Encounter data for arrival, time, and journey rolls.**~~ Resolved
  2026-12-12 (§3.15): shared `encounterTables` of weighted groups, with each
  group's band, awareness, ambush, and which rolls may pick it; `encounters`
  chances on each scavenge table; `system.travel` for journeys. What's still
  missing is listed under encounter depth (§7).
- ~~**Re-entry.**~~ Resolved 2026-12-12 (§3.15): enemies left at a place wait
  there; otherwise arrival rolls again only after the place's `rearmHours`.
- **World-authored stances.** `RESOLUTION.md` §2.7 defines five v0 stance axes
  (`weapon`, `noise`, `cover`, `posture`, `carrying`). Whether `system` may add a world's
  own axes or values (`warded`, `in formation`), and how a stance's modifier
  would be declared.
- **Split parties.** Party location is one value in fork state, so "We split up"
  (`RESOLUTION.md` §2.11 example H) has nowhere to go: where Maya's search
  happens, which place an arrival roll belongs to, and whose location the
  Scene Tracker follows all need a shape.
