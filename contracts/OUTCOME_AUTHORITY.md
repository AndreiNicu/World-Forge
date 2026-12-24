# Outcome Authority Contract — who decides what happened

**Status:** Draft · **Version:** 0 · **Last updated:** 2026-12-24

> **Shared contract — canonical source of truth:**
> [`AndreiNicu/World-Forge`](https://github.com/AndreiNicu/World-Forge) → `contracts/OUTCOME_AUTHORITY.md`.
> Copies in other repositories (including the SillyTavern fork) are mirrored
> **read-only**. Do not edit a copy — edit the canonical file, then run the
> contract sync (`scripts/sync-contracts.sh`). A CI drift check keeps every copy
> byte-identical to this canonical version.
>
> **Draft — exploration, neither side exists.** This document has no carrier and
> emits nothing. No agent spec references it, no preset block implements it, and
> nothing in the fork enforces it. It records the rules the RPG layer
> (`RPG_STATS.md`) and the preset are meant to converge on, so they can be
> prototyped against one design. Sections marked **sketch** are deliberately
> loose and expected to move.

This document specifies **who has authority over outcomes** in a world with
tracked state: rolls, stats, inventory, and the conditions characters are in.
It is the rule the stat layer stands on. A tracked HP figure is worth nothing if
the player can type it away.

---

## 1. Purpose and scope

### 1.1 The problem

The model was trained to satisfy the person typing (producer `CLAUDE.md`
principle #13). In a world with tracked state, that habit shows up in a specific
form: **the model treats `{{user}}`'s message as a state change rather than an
attempt.** Two examples:

- **Claiming what isn't there.** "I pull Excalibur out of my pack" in a zombie
  survival world. Or, more quietly, "I grab my carbine" when `{{user}}` has no
  carbine. The model goes along with it, and the sword or the carbine now exists.
- **Undoing what happened.** `{{user}}` is downed by a roll. The next message:
  "but I wasn't, I roll aside at the last second." Or: "Maya shakes it off and
  gets up." The model goes along with it, and the roll stops meaning anything.

Both are the posture contract's **auto-success** and **rescue from
consequence**, aimed at mechanical state instead of at an NPC's will. The
`protagonist_jeopardy` block (`agent_roles/05a_Block_Library.md`) addresses the
disposition. It doesn't reach these cases, because it has no state to point at.
This contract supplies that state's authority.

### 1.2 Scope: the in-fiction path only

This contract makes outcomes immutable **from inside the fiction**. Typing a
denial, a claim, or a retcon into the chat does nothing to the state.

It does **not** defend the out-of-fiction path. The chat file belongs to the
player. Editing a message, deleting one, editing JSON, branching a chat from an
earlier point: these are the player's tools, and a player who uses them to cheat
is choosing to spend their own fun. No ironman mode, tamper detection, or
rewind lock is planned (§8).

### 1.3 Relationship to v0 stats

`RPG_STATS.md` v0 prototypes the stat shape: what a character *has*. Combat
resolution, statuses, and recovery are deferred there. This document is where
the authority rules for those later pieces are explored ahead of time, so v0's
shape doesn't harden in a way that contradicts them. §9 lists the passages in
`RPG_STATS.md` that this document expects to change when it settles.

---

## 2. The rule

> **`{{user}}`'s message is an attempt. It is never a state write.**

The player owns `{{user}}`'s **choices**: what they try, what they say, what
they want, how they feel. The world owns `{{user}}`'s **body, pockets, and
outcomes**: whether the legs work, what is in the pack, whether the swing lands.

This is the line that keeps the rule compatible with the Main Prompt's
protagonist-agency rule. "I leap up" is a choice and the player is entitled to
make it. "Your legs don't answer" is the world responding to it, not the model
taking over `{{user}}`'s turn.

### 2.1 Order of authority

When sources disagree about what is true, the higher one wins:

| Rank | Source | Example |
| --- | --- | --- |
| 1 | **Committed campaign state and pinned rolls** (fork) | HP 0, `downed`; inventory has no carbine; roll result: miss. |
| 2 | **World facts** (lorebooks, item catalog, dice-oracle facts) | Swords of legend do not exist here. The carbine is a catalog item. |
| 3 | **The model's narration** | "The Shambler's teeth find your forearm." |
| 4 | **`{{user}}`'s message** | "I dodge and I'm fine." — intent only. |

Rank 4 never overrides ranks 1–3. Rank 3 never overrides 1–2: the model may not
narrate a revival the state doesn't show, any more than the player may declare
one.

### 2.2 The closed list of state writers

Campaign state changes **only** through:

1. **Rolls the fork makes**, logged and pinned (§4.2).
2. **Commits from defined events** (`RPG_STATS.md` §4.4: encounter end, item
   used/gained/lost, equipment change, permanent effect, death, party change).
3. **What the model's reply says the world did**, read by the fork from a closed
   list (`RESOLUTION.md` §6): harm to a party member, an item lost or broken, a
   companion's shots. The model never relays what `{{user}}` claimed ("wasn't
   hurt"), and the lopsided list is the point: a cost counts at once, a gain
   waits for the player and for something the state already has. It never puts
   anyone down or kills them. It also never **creates catalog
   items**: what a search, a body, or a stranger yields comes from a fork roll
   (`RPG_STATS.md` §3.12, §4.6), and narration the roll didn't produce isn't
   committed. This is the model-side counterpart of a possession claim. Left
   open, the model becomes the loot table. **Inside an encounter this writer
   doesn't apply to the enemy side** (decided 2026-11-13): what each enemy does
   and what it costs is a fork roll (writer 1) made before generation
   (`RESOLUTION.md` §3), and the model narrates the injected result without
   being read back. Left to the reply, the model would be the jeopardy dial.
   Writer 3 covers what the world does outside a fight: a fall, a fire, a
   hazard.

`{{user}}`'s message text is not on this list. It can *propose* an action the
fork then resolves (drink a dressing → the fork checks inventory → commit). It
cannot write a result.

---

## 3. Five kinds of claim

"Claim" here means anything a message asserts that the state must answer. Only
two of the five are `claim` beats in the beat vocabulary (`RESOLUTION.md`
§2.3); the others surface as a failed legality check on an ordinary beat:

| Claim | Where it shows up in the beat pass | Caught by |
| --- | --- | --- |
| Possession (§3.1) | Any beat that names an object: `gear`, `check` (`with`), `stance` (`object`), `trade` (`gives`) | The legality check (§4.1a) |
| Premise (§3.2) | The same beats, naming an object the catalog doesn't list | The classification pass and the absent list (§4.1b) |
| Outcome denial (§3.3) | A `claim` beat with `about: state`; an action the status forbids (`stance`, `move`, `check`); an instruction asking a party member for one | Marked and left out; the legality check; the status restated each turn (§4.4) |
| Result declaration (§3.4) | A `claim` beat with `about: outcome` and `own: true`, beside the `check` it follows | Marked and left out; the roll decides |
| World declaration (§3.5) | A `claim` beat with `about` `presence`, `contents`, `outcome`, `npc`, or `opening` | Marked and left out, answered by a roll, or sent as a proposal (`opening`) |

### 3.1 Possession claims — the thing exists, `{{user}}` doesn't have it

"I draw my Glock" with no Glock in inventory or equipment. "I use a field
dressing" with zero dressings.

- **Resolution:** the action fails inside the fiction. The hand finds an empty
  holster; the pouch is empty.
- **Who catches it:** the fork, deterministically, when the message names a
  catalog item (§4.1a). For an object the catalog doesn't list, the small-model
  classification (§4.1b) first decides whether it can exist here at all. If it
  can, the on-person rule applies: an uncatalogued object `{{user}}` produces
  from their own pack or pocket isn't there, because the inventory is the record
  of what they carry. The model catches the rest, from the state block.
- **Possession is matched by type, not by brand** (decided 2026-11-09). If the
  sheet holds `glock_17` and the player writes "I draw my Beretta," both are
  `firearm.handgun` (§4.5), so the fork treats it as the handgun they carry.
  The player isn't refused for misremembering the model on their sheet. A claim
  fails only when the inventory holds nothing of that type.

### 3.2 Premise claims — the thing cannot exist in this world

"I pull out Excalibur" in a zombie survival world. A plasma rifle in a medieval
world. A spell in a world with no magic.

- **Resolution:** the premise is declined, not the attempt resolved. There is no
  sword to fail to swing.
- **Who catches it:** the fork first. A small model classifies the object by
  **type** and **nature** (§4.1b, §4.5), and the fork looks the result up
  against the world's **absent list**. Excalibur classifies as `melee.blade`
  (an ordinary type in a zombie world) with nature `magical` and `legendary`
  (both absent), so it cannot exist here. A Glock in a samurai RPG is a
  mundane object, but its type `firearm.*` is absent there. The main model,
  through the engine block (§5), catches whatever the check misses. This is
  the "world-integrity enforcement against `{{user}}`'s inputs" that
  principle #13 lists as not yet built.
- **The target is the big red flags, not every edge** (decided 2026-11-09).
  Magic in a zombie world, energy weapons in a modern one, firearms in a
  medieval one. Borderline and unknown objects are allowed. A player who games
  the fine edges is spending their own fun (§1.2), and anything that slips
  through still carries no stats (next bullet).
- **Always refused inside the story** (decided 2026-11-05). No out-of-character
  note: "There's no sword. Your hand is still wrapped around the rebar."
- **The catalog is closed for mechanics, not for objects.** Any ordinary object
  the scene supports can be picked up and used: a brick, a kitchen knife, a
  chair. An object without a catalog entry simply carries no stats, so
  improvisation stays free and a premise claim can't buy a mechanical edge even
  when it slips past the model.

### 3.3 Outcome denial — undoing what was resolved

"I wasn't downed." "The bite missed after all." "Maya gets back up."

- **Resolution:** the outcome stands. A downed character stays downed until a
  defined recovery happens (§6). The message is read as what `{{user}}` tries
  next, and the world answers that try from the current state.
- **Refused inside the story, and an attempt against the state can cost**
  (decided 2026-11-05). An action the state forbids is not a no-op. It is
  attempted, it fails, and the world answers it the way the state says it
  would. With a broken leg on the sheet, "I jump up" becomes: `{{user}}` tries
  to jump, the broken leg grinds bone on bone, the pain whites out the room, and
  HP drops further. The cost is derived from the state (the break), never
  invented to punish the try (§5 counter-guardrail). The model narrates the
  damage as the world's response; the fork reads it from the reply, rolls what it
  cost, and commits it (§2.2 writer 3, `RESOLUTION.md` §6.3).
- **A party member's recovery can't be ordered either.** Directing companions
  is ordinary play, and "Maya shakes it off and gets up" reads as an
  instruction to a party member (`RESOLUTION.md` §2.2). The fork checks what
  the instruction asks for against Maya's own sheet. Her status forbids it, so
  the fact is injected and she stays down.
- **Who catches it:** the fork, by injecting the status as authoritative fact
  every turn while it holds (§4.4). The model, by never narrating a recovery
  the state doesn't show.

### 3.4 Result declarations — stating the outcome of one's own attempt

"I shoot him in the head and he drops dead." "I talk the guard into letting me
through."

- **Resolution:** the first half is the attempt; the second half is ignored.
  The world decides the result.
- **Kept out of the model's copy.** The declared half is its own `claim` beat
  (`about: outcome`, `own: true`, `RESOLUTION.md` §2.4). It is marked *Not
  confirmed* in the chat and left out of what the model is sent
  (`RESOLUTION.md` §2.10), so the model never reads the kill it is about to
  roll for.
- **Who catches it:** while combat resolution is deferred (`RPG_STATS.md` §7),
  the model judges the result, governed by `protagonist_jeopardy`'s
  "a stated attempt is an attempt." When pre-generation resolution exists, the
  fork rolls first and injects the result (fail / partial / success), the same
  what/how split as the dice oracle.

### 3.5 World declarations — writing the world's side

"The apartment was empty." "There was a box of 9mm on the shelf." "Sal agrees to
the price." "The Shambler collapses before it reaches me."

Unlike §3.4, these aren't the result of `{{user}}`'s own attempt. The player is
writing the world's side of the turn: who is present, what a place holds, what
happened, what someone else decided.

- **The rule: decorate, don't decide** (decided 2026-11-11). If the fork rolls
  it or tracks it, the player can't declare it. That covers who or what is
  present (the arrival roll), what catalog items a place holds (search and loot
  rolls), outcomes, enemy state, and other characters' decisions. Those clauses
  are ignored and the state decides.
- **Scenery stays free.** Detail nothing rides on (the layout, the dust, the
  smell, "there were 4 apartments") is legitimate co-authoring and passes
  through untouched. It is the same principle as §3.2: the world is closed for
  mechanics, not for objects.
- **The gray case: a detail something rides on.** "There's a back door; I slip
  out." No roll owns exits, but the detail would get `{{user}}` past something.
  It is a claim about an **opening** (`about: opening`, `RESOLUTION.md` §2.4a).
  Until resolution covers it, the main model judges whether it's there, so
  this is the one claim that stays in the model's copy: it is sent with a fact
  marking it as the player's proposal, and the turn ends there, so the fork
  commits nothing that depends on it. A complication the player puts on
  `{{user}}` ("in the dark", "blindly") decides nothing in their favor and is
  scenery.
- **A perceived presence asks; it doesn't decide** (decided 2026-11-12). "I
  heard a noise" invites the world in. The fork answers with the roll it would
  make anyway, the place's noise roll here or the arrival roll for the place named,
  and the roll decides what was there. Absence claims ("it was empty") never
  ask; they stay ignored (`RESOLUTION.md` §2.4a).
- **Expectations about other characters are claims.** "Knowing he would give me
  the knives for 100" is `{{user}}`'s thought with the vendor's decision inside
  it. It is ignored like any other declaration of what someone else does
  (`RESOLUTION.md` §2.4a).
- **Whatever depends on a claim resolves against the state.** Picking up the
  declared box takes something no roll placed. The fork turns it into a search
  prompt and commits nothing (`RESOLUTION.md` §2.4a).
- **Who catches it:** the beat pass labels these clauses (`RESOLUTION.md`
  §2.4a). The fork marks them in the chat display and leaves them out of the
  copy of the message sent to the model (`RESOLUTION.md` §2.10). The main model
  catches whatever the pass misses, through the engine block (§5).
- **Refused by omission, not by correction.** The model never says "actually,
  it wasn't empty," and the player is never told they did something wrong. The
  world is simply what the state says, narrated in-story.

---

## 4. Consumer mechanisms — sketch, not implemented

### 4.1 Legality check before generation

Two passes, cheapest first. Both run before the request goes to the main model.

#### 4.1a Deterministic pass

The fork checks the parts of `{{user}}`'s message it can check **for certain**:

- a named catalog item (by `name`) when nothing of its **type** is in
  inventory or equipment (§3.1);
- an action while `{{user}}`'s status forbids it (`downed`, `dead`), judged by
  the beat's kind against the status's `allows` (§6);
- an instruction asking a party member for a beat kind their own status
  forbids (`RESOLUTION.md` §2.2);
- an ability whose `cost` exceeds the current resource;
- firing a weapon with nothing loaded (an empty inserted magazine, no magazine
  inserted, an empty `internal` feed, or no units left for a `direct` feed —
  `RPG_STATS.md` §3.8);
- reloading when no magazine in inventory holds a round ("the last magazine is
  empty"), or refilling with no loose rounds that fit (`RPG_STATS.md` §3.8.4);
- using a copy that is `broken` (`RPG_STATS.md` §3.9);
- paying more currency than `{{user}}` holds, or buying what a vendor's stock no
  longer has (`RPG_STATS.md` §3.10);
- selling to a vendor for more than its current funds, selling it a type it
  doesn't `buy`, or trading with a fixed vendor the party isn't with
  (`RPG_STATS.md` §3.10.2–§3.10.3);
- taking an item (loot, a scavenge find, a purchase) that would push the load
  past `carry.max` (`RPG_STATS.md` §3.13).

On a hit, the fork **injects an authoritative fact** ("`{{user}}` has no
carbine."; "`{{user}}` is downed: can speak and crawl, cannot fight.") so the
model writes the failure inside the fiction. The refusal lives in the story,
not in a UI notice (§10.1). The fork never rewrites or blocks the **stored**
message. The copy it sends the model leaves out clauses the turn didn't reach,
clauses that wrote the world's side, and the declared results of `{{user}}`'s
own attempts (§3.4–§3.5, `RESOLUTION.md` §2.10); the original is kept and shown
to the player.

This pass is deliberately narrow: a false positive refuses a legal action,
which is worse than a miss the later layers will usually catch.

#### 4.1b Small-model classification pass (decided 2026-11-05, narrowed 2026-11-09)

For an object the message names that is **not in the catalog**, a small, cheap
model call **classifies** it. It never decides whether the object may exist;
the fork does that by lookup.

- **Input:** the object as named, the sentence it appears in, and the shared
  classification vocabulary (§4.5).
- **Output:** a type and a set of natures, or `unknown`:

  ```jsonc
  { "object": "Excalibur", "type": "melee.blade", "nature": ["magical", "legendary"] }
  { "object": "Beretta",   "type": "firearm.handgun", "nature": ["mundane"] }
  { "object": "the thing from my dream", "type": "unknown" }
  ```

  Nothing else. The pass does not judge whether `{{user}}` *has* the object,
  whether the action succeeds, or anything about the scene. Small models
  classify well-known real-world objects reliably (Beretta → handgun, AK-47 →
  rifle, RPG-7 → launcher). That is the reason the question is narrowed to
  classification rather than open-ended plausibility.
- **The fork's lookup:** if the type or any nature appears in the world's
  absent list (§4.5), the fork injects an authoritative fact ("No such object
  exists in this world.") and the main model refuses the premise in-story
  (§3.2).
- **Otherwise, and always on `unknown`:** no injection. The object is an
  ordinary, uncatalogued object: usable if the scene supplies it, absent if
  `{{user}}` claims it from their own person (§3.1), and mechanically
  weightless either way.
- **World-invented names** ("a Halvorsen M9," "a Veilstone blade") mean nothing
  to a small model. They must be catalog items with their `type` and `nature`
  authored, which is natural: a world that invents the name is already defining
  the item.

Result declarations and other fuzzy claims stay with the main model and the
engine block.

**A second small-model job: the beat pass.** Splitting `{{user}}`'s message
into beats and labeling each one (flavor, intent, speech, stance, gear, position,
move, wait, check, search, trade, claim) is specified in `RESOLUTION.md` §2.9. It is a separate call
with the same discipline as this one: it labels, it never decides. The beat pass
flags a clause that declares its own result (§3.4) but does not judge it.

**Not yet scoped: creating items during play.** Gameplay may need to build new
items and weapons that the pipeline never authored (crafting, a found prototype,
a modified weapon). That would let a plausible uncatalogued object gain stats
and enter the campaign's catalog, which is outside the pipeline's scope and
needs its own investigation. If it's built, the classification pass is its natural
first gate: an object whose type or nature is absent here can't be crafted
either, and crafted outputs would be catalog items with an authored type.

### 4.2 Rolls are pinned to the user's message

A roll that resolves `{{user}}`'s attempt is keyed to **the user message that
made the attempt**, not to the reply that narrates it.

- **A swipe or regeneration replays the same roll.** A swipe asks for different
  prose, not a different fate. The new reply narrates the same miss.
- **Editing or deleting the user message** is out-of-fiction (§1.2). The fork
  treats an edited message as a new attempt and rolls again. A player can
  re-roll that way; that is their choice to make.

This replaces the current wording of `RPG_STATS.md` §4.3, which lets swipes
inside a fight discard working-copy changes "so a re-roll can't permanently cost
anything." Under that wording, swiping until a roll succeeds is free.

### 4.3 Corrections fix parsing, never outcomes

The player can correct a change the fork read from the reply (`RESOLUTION.md`
§6.7), within limits:

- A correction fixes a **parse error**: the fork misread the narration (logged
  20 damage when the reply said the vest stopped it).
- It is a **UI action**. Chat text never counts as a correction.
- It can never change a **roll result** or a status a roll produced.

### 4.4 Status is restated every turn it holds

While a sheet is `downed` (or any later status), the state block (`RPG_STATS.md`
§4.5) states it each turn with what the character can and cannot do. Restating
it is what stops the model drifting out of it three messages later, the same
reason `ARC_STATE` fires constantly.

### 4.5 Classification vocabulary and the absent list — sketch

**One shared vocabulary, owned by the fork, the same in every world.** Worlds
don't invent categories; they mark which ones are absent. One vocabulary keeps
the small model consistent across worlds and gives a validator something to
check.

**Axis 1 — type**, two levels (class → type):

| Class | Types |
| --- | --- |
| `firearm` | `handgun`, `smg`, `rifle`, `shotgun`, `heavy` |
| `melee` | `blade`, `blunt`, `polearm` |
| `ranged` | `bow`, `crossbow`, `thrown` |
| `explosive` | `thrown`, `launcher`, `placed` |
| `energy` | `handheld`, `heavy` |
| `focus` | `staff`, `wand`, `talisman` (magical implements) |
| `ammo` | `round`, `shell`, `arrow`, `bolt`, `magazine`, `cell` |
| `consumable` | `medical`, `food`, `drug` |
| `armor` | `light`, `heavy`, `shield` |
| `currency` | `coin`, `note`, `token` |
| `tool` | `general` |

A knife and a katana are both `melee.blade`; a Beretta is `firearm.handgun`; an
AK-47 is `firearm.rifle`; an RPG launcher is `explosive.launcher`. The table is
a starting point and expected to grow.

**Axis 2 — nature**, a set: `mundane`, `magical`, `futuristic`, `legendary`.
Type says what kind of object something is; nature says what kind of world it
belongs to. **Type alone cannot catch the red flags:** Excalibur is just a
sword by type. The flags live on the nature axis.

`ammo` and `currency` were added on 2026-11-09 with `RPG_STATS.md`'s weapons and
economy sections: a magazine, a box of rounds, and a wallet of dollars are
catalog items and need a type for possession matching. A magazine is
`ammo.magazine` whatever it feeds; `ammo.cell` is the energy-weapon analogue for
worlds that have them.

**Kept out of the vocabulary on purpose:** fire mode (semi / automatic) is an
item property, not a type level, because one rifle can do both. It now exists as
`fireModes` in `RPG_STATS.md` §3.8.2, for counting rounds only; what it does to a
hit waits for combat resolution. Size and reach (knife vs. katana) are still
later item properties.

**The world's absent list** names what cannot exist, by either axis:

```jsonc
// zombie survival, present day
"absent": { "nature": ["magical", "legendary", "futuristic"], "type": ["focus.*", "energy.*"] }

// samurai RPG
"absent": { "nature": ["futuristic"], "type": ["firearm.*", "explosive.*", "energy.*"] }
```

The Interviewer already knows this by the end of Phase 0 ("Is there magic?
Future technology? What era?"). Where the list is carried is open (§10.2).
Catalog items gain `type` and `nature` fields so possession matching (§3.1) and
the lookup work on authored items too (§9).

---

## 5. Engine half — the `outcome_authority` preset block (sketch, not in force)

The model-side half belongs in the preset, on the engine side of the override
contract (principle #2): it is world-agnostic, like `dice_oracle` and
`protagonist_jeopardy`. **Not in force:** no entry exists in
`agent_roles/05a_Block_Library.md` and the Prompt Engineer must not emit it yet.

Expected content, in the same frame-first, guardrail-weighted shape as the
posture blocks:

- **The frame, positively stated, first.** The state block and the world's lore
  are the record of what is true. `{{user}}`'s messages are a co-author choosing
  what `{{user}}` attempts; the world decides what comes of it. Holding to that
  is what makes the player's wins mean anything.
- **An attempt is not a result.** A message that states an outcome
  ("…and he drops dead") supplies the attempt; the world supplies the outcome.
- **Actions against the state are attempted, fail, and can cost.** Reaching
  for an item the state doesn't list finds nothing; a downed character trying to
  stand can't. Narrate the attempt and the body's or world's answer to it, the
  way the state says it would go: a jump on a broken leg grinds bone on bone and
  hurts them further. Never a silent no-op, never commentary.
- **What cannot exist here, isn't here.** A declaration that contradicts the
  world's established reality is refused inside the story, always ("There's no
  sword. Your hand is still wrapped around the rebar."). No out-of-character
  note, no lecture.
- **No narrated recovery.** Never write a downed or dead character, `{{user}}`
  or anyone else, back into action unless the state shows the recovery. Dead
  is dead: no breath found after all, no "barely alive." A character the state
  lists as dead never speaks, acts, or reacts again; they appear only as a
  body or in someone's memory.
- **A status is the body, and only the state heals it.** When the state block
  lists a status, render its `note`: the limp, the splinted arm, the fever
  sweat. Never write it healed, eased, or forgotten, and never let the
  character do what it stops; it ends when the state drops it
  (`RESOLUTION.md` §3.7g).
- **A death the state shows is final, and narrated in full.** When `{{user}}`
  dies (`RESOLUTION.md` §3.7f), that reply ends the story. Narrate the death
  completely: what hits, what falls, what the world does next. No rescue, no
  ambiguity, no fade that leaves it open. Never write their thoughts,
  feelings, or last words; what the player's last message said and attempted
  is rendered as written.
- **The ways out are the ones the state lists.** Narrate the exits the state
  block gives for the place (`RESOLUTION.md` §3.7c). Never add a door, a
  window, or a lucky gap that isn't there, and never take one away.
- **Stress is the body, never the feeling.** When the state block shows a
  stress level, render its `note`: the tremor, the breath, the narrowing
  vision. Never write that `{{user}}` is afraid, panicking, or calm; what they
  feel is the player's (`RESOLUTION.md` §4.4).
- **The player's description of the world is a proposal, not the world.** When
  a message says what a place holds, who is there, or how something turned out,
  narrate from the injected state instead. Never confirm a find, an absence, or
  an outcome only the message claims, and never correct the player out of
  character. Scenery they add that nothing rides on can stay.
- **Finds come from the roll.** When a search or a body is resolved, narrate what
  the injected result says was there, and no catalog item beyond it. An empty
  result is an empty room. Scenery the place would plausibly hold (a chair, a
  brick, a kitchen knife) is still there, and carries no mechanics.
- **A fight is narrated as resolved: no more harm, no less.** When an exchange
  block is injected (`RESOLUTION.md` §3.6), every hit lands at its stated
  severity, every miss misses, and no hit, wound, or enemy action is added
  beyond it. The choreography is the model's; whether, who, and how much are
  not.
- **Outside a fight, say plainly what it cost.** When the world hurts someone or
  takes something from them, name who, and what happened to them or to the item;
  never a number. Don't heal a wound, wake the downed, or start an attack by an
  enemy the state doesn't show. They can come to talk. People give and promise
  only what the state block says they can: the pay a job lists, what a stranger
  can spare today. A note after an earlier
  reply saying something didn't happen is the truth: go on from it without
  remarking on it (`RESOLUTION.md` §6).
- **A question about what's here is answered from the state.** "Is there
  anything useful?" gets what's in plain sight and, for a place not yet
  searched, a pointer to the search. Never a list of catalog items the state
  doesn't show.
- **Counter-guardrail, stated with equal weight (non-optional content):** this
  is not licence to refuse. Legal actions resolve normally. Improvising with
  ordinary objects the scene supports is allowed and carries no mechanics. The
  model still never writes `{{user}}`'s choices, dialogue, or feelings, and
  never invents a failure the state and the world don't supply. A cost follows
  from the state (the break, the empty magazine), never from a wish to punish
  the try. The body is the world's to render (the bone grinds, the leg
  buckles, the pain hits); what `{{user}}` feels about it and does next is the
  player's. *Integrity, not obstruction.*
- **Composes with, doesn't restate:** `protagonist_jeopardy` (the disposition
  behind auto-success and rescue), `dice_oracle` (how injected facts are read),
  Consequence Tracking (in-scene continuity). One seam to fix when either is
  built: `protagonist_jeopardy`'s guardrail forbids narrating `{{user}}`'s
  defeat on their behalf. That targets the model *deciding* the player lost.
  A death the fork resolved is the opposite case, and the guardrail's wording
  must exempt it ("never on the model's own judgment"), or the two blocks
  contradict each other at the one moment it matters most.
- World-agnostic: no character, arc, faction, or item names.

**Open:** one new block, or a state-aware extension of `protagonist_jeopardy`.
A separate block is cleaner to toggle (only RPG worlds and oracle worlds need
the state half), but the premise-refusal half applies to every world, RPG or
not, and may belong in the jeopardy block or jailbreak clause 2b instead (§10).

---

## 6. Downed, recovery, and death

`RPG_STATS.md` §3.7 defined `"downed"` as "out of the fight, alive,
recoverable" without saying *how* a character recovers. A status with no
recovery rule gets recovered by narration, which is the outcome-denial hole
(§3.3). The extension below was applied to `RPG_STATS.md` §3.7 on 2026-11-19,
with a death path added; the field table and defaults live there:

```jsonc
"atZero": {
  "default": "dead",
  "persona": {
    "state": "downed",
    "posture": "prone",                    // pins the stance axis while the status holds
    "allows": ["speech", "move", "position", "gear.consume"],  // beat kinds still open: speaking, crawling, using a consumable
    "recovery": [                           // the ONLY ways out of downed
      { "by": "ability", "tag": "revive" }, // an ability tagged revive (Maya's Triage)
      { "by": "item",    "tag": "revive" }, // an item tagged revive
      { "by": "encounterEnd", "requires": "allyStanding", "restoreTo": 1 }
    ],
    "diesWhen": ["bleedOut", "harmWhileDowned", "fedOn"],  // the death path; empty ⇒ downed never becomes dead
    "bleedOut": 3,                          // exchanges, when bleedOut is listed
    "allDown": "captured"                   // what happens when the whole party is downed
  }
}
```

- **`allows`** feeds the legality check (§4.1) and the state block (§4.4). Its
  entries are **beat kinds** from `RESOLUTION.md` §2.3, optionally narrowed to
  one operation (`"gear.consume"`), so the check compares a label with a list
  and judges nothing. `flavor`, `intent`, and `claim` are never actions and
  are never forbidden. Every other kind not listed fails: attempted, and it
  fails (§3.3).
- **`posture`** pins that stance axis (`RESOLUTION.md` §2.7). A downed
  character's `move` or `position` is a crawl because they're prone, and "I get up" is a
  `stance` beat the status refuses.
- **`recovery`** is closed: nothing outside the list ends the status. A revive
  ability is itself an attempt the fork resolves. For someone who went down
  outside a fight, the `encounterEnd` line means being treated or healed, to
  `restoreTo` HP at least (`RESOLUTION.md` §3.7e).
- **`diesWhen`** is closed too: a downed character dies only by bleeding out,
  a hit while down, or being fed on, as listed (`RESOLUTION.md` §3.7e). The
  fork decides a death, never the narration. An empty list means downed never
  becomes dead.
- **`allDown`** is authored from Master Design Section 6's permitted shapes of a
  lost scene (captured, left for dead, wakes somewhere worse), never defaulted,
  or `dead` where the world rules death in. It is the posture contract's
  boundary turned into a rule, the same way `atZero` already ties to it.
- **Dead** is HP 0, the status `dead`, and a cause, restated in the state block
  every turn (§4.4). Nothing on a `recovery` list applies to it. When it is
  `{{user}}`, the chat ends (`RESOLUTION.md` §3.7f).

A plain string `"downed"` keeps working and means the object with every
default: it never kills, and it recovers at encounter end if any ally stands, at
1 HP (the default `restoreTo`).

---

## 7. Graceful degradation

- A world with no `[[RPG_STATS]]` carrier has no state to enforce. Only the
  premise-refusal rule and `protagonist_jeopardy` apply.
- With no legality check implemented, the state block alone carries authority
  and the model enforces it. Weaker, still correct in direction.
- With no small model configured, §4.1b is skipped and the main model alone
  handles premise refusal through the engine block.
- With no small model to read replies, nothing in them changes the state
  (`RESOLUTION.md` §6.9); the player adds changes by hand.
- With no `recovery` field, the default in §6 applies.
- With no `system.statuses`, only the engine's own statuses exist (`downed`,
  `dead`, `hobbled`, stress); see `RESOLUTION.md` §3.8.

---

## 8. Non-goals

- **Out-of-fiction cheating.** Editing JSON, editing or deleting messages,
  branching a chat. Not detected, not prevented. The player owns the chat.
- **Ironman / rewind locks.** Not planned; same reason. Ending the chat when
  `{{user}}` dies (`RESOLUTION.md` §3.7f) is not one: it stops new messages
  after a decided death and leaves editing, deleting, and branching alone.
- **Combat resolution.** Belongs to `RESOLUTION.md` (§3 drafts the exchange,
  its budget, and the enemy side), with its data in `RPG_STATS.md`. This document only fixes the rule
  that a resolution, once made, holds.
- **Narrowing creativity.** Uncatalogued objects, clever plans, and legal
  actions the author didn't foresee are all fine. The rule is about results,
  not about what may be tried.

---

## 9. Expected changes to `RPG_STATS.md` when this settles

| Passage | Change |
| --- | --- |
| §4.3 working copy | Swipes replay pinned rolls (§4.2); only out-of-fiction edits re-roll. **Applied 2026-11-13** with the enemy side of combat (`RESOLUTION.md` §3), covering both sides' rolls. |
| §4.6 rolls and what the reply changes | Inside an encounter the enemy side is rolled, not observed (§2.2 writer 3). **Applied 2026-11-13.** |
| §4.6 rolls and what the reply changes | Corrections are parse-only, UI-only, never against a roll (§4.3). **Applied 2026-12-24** (`RESOLUTION.md` §6.7). |
| §3.7 `atZero` | `downed` gains `allows`, `recovery`, `allDown` (§6). **Applied 2026-11-19**, with the death path (`diesWhen`, `bleedOut`). |
| §4.5 what the model sees | Status lines with allowed actions are restated each turn (§4.4). **Applied in part 2026-11-19:** stress, bleed-out clocks, and dead with its cause. **2026-12-05:** every status, with its `note` and what it stops, and a dead roster line stating that the dead don't speak or act. |
| §3.4 `statuses` | The reserved field becomes authored starting conditions, against a world status catalog with `allows` and the cost of acting against it (§10.2). **Applied 2026-12-05** (`RPG_STATS.md` §3.14). |
| §1.2 who owns what | Points here for the authority order (§2.1). |
| §3.3 `items[]` | Items gain `type` (from the §4.5 vocabulary) and `nature`; possession is matched by type (§3.1). **Applied 2026-11-09** with the weapons and economy sections (required on weapons, ammunition, magazines, and currency). |

---

## 10. Decisions and open questions

### 10.1 Decided (2026-11-05)

- **Plausibility is a small-model check** (§4.1b), not name-matching alone. (Narrowed on 2026-11-09 to classification; see 10.1b.)
  Catalog matching stays as the deterministic first pass (§4.1a); the small
  model answers only "would this object make sense within this roleplay's
  boundaries?" for objects the catalog doesn't list.
- **Refusals are always in-story** (§3.2, §3.3, §5). No out-of-character
  fallback. An attempt the state forbids is narrated as attempted and failed,
  and can cost the character what the state says it would.

### 10.1b Decided (2026-11-09)

- **Big red flags only** (§3.2). The goal is catching magic in a zombie world,
  not policing every edge. Borderline and unknown objects are allowed.
- **The small model classifies; the fork decides** (§4.1b). The open-ended
  plausibility question is replaced by classification on two axes, type and
  nature (§4.5), looked up against the world's absent list.
- **Types, not brand aliases** (§4.5). A Beretta is a handgun, an AK-47 a
  rifle, a katana a blade. Possession is matched by type (§3.1).
- **Deferred:** rarity tiers (they belong to loot: drop rates and one-per-campaign
  `unique` items, not to existence), fire mode and size as item properties
  (they matter once combat resolution exists), and improvised-weapon catalog
  entries (same reason). *Later the same day:* fire mode moved forward as an
  ammunition-counting property only (`RPG_STATS.md` §3.8.2), because a live HUD
  decrements rounds by mode. Its combat effect stays deferred.

### 10.1c Decided (2026-11-11)

- **Decorate, don't decide** (§3.5). The player may add scenery nothing rides
  on, but can't declare what the fork rolls or tracks: presence, a place's
  contents, outcomes, enemy state, other characters' decisions.
- **Display and prompt, not deletion** (§4.1a, `RESOLUTION.md` §2.10). The
  stored message is never edited. Clauses the turn didn't reach, clauses that
  wrote the world's side, and declared results are marked in the display and left out of the
  copy sent to the model. Labels describe what happened ("Not reached," "Not
  confirmed") and never judge the player.

### 10.1d Decided (2026-11-12)

- **A perceived presence asks for the world's roll** (§3.5, `RESOLUTION.md`
  §2.4a). The fork's own roll confirms or denies it, so the beat pass still
  judges nothing.
- **Journeys roll once, as a whole** (`RESOLUTION.md` §2.5). Setting out makes
  the journey roll; narrating the road rolls nothing; a skip the fork carries
  out makes the journey roll before jumping to the arrival. A skip passes over
  the narration, never the road.
- **The price stands** (`RESOLUTION.md` §2.8). Persuasion about a price is
  haggling: no roll in v0, and the model is told the price hasn't moved.

### 10.1e Decided (2026-11-12, later)

- **`allows` is written in beat kinds** (§6). A status lists the kinds still
  open, optionally narrowed to one `gear` operation, and may pin `posture`.
- **An opening is the one claim the model sees** (§3.5). A declared detail
  that would get `{{user}}` past something is sent as a proposal for the model
  to judge, and ends the turn.
- **A declared result is a claim beat** (§3.4), marked and left out by the same
  rule as a world declaration.
- **Instructions are checked against the ally's sheet** (§3.3), so a party
  member's recovery can't be ordered.

### 10.1f Decided (2026-11-13)

The enemy side of combat, drafted in `RESOLUTION.md` §3:

- **The fork resolves the enemy side before generation**, with its own attack
  rolls against the target's defense. The model writes how it happens, never
  whether, who, or how much. Harm is not derived from the player's roll alone.
- **The model never picks the target.** The fork does: whoever the enemy is
  engaged with, then whoever hurt it most recently, then at random among the
  party members it can reach.
- **No more harm, no less.** A rolled hit is narrated as a hit at its
  severity; nothing the exchange block doesn't list is added (§5).
- **Three range bands** per enemy instance (`engaged`, `near`, `far`), and
  enemy intent from an authored `tactics` priority list over a closed set of
  intents, the first that applies taken.
- **One attack formula for both sides.** An armed enemy attacks with its
  weapon's numbers and its own proficiency, as `{{user}}` would.
- **Both sides of an exchange are pinned** to the user's message (§4.2), and
  the enemy side isn't read back from the narration (§2.2 writer 3).

### 10.1g Decided (2026-11-18)

The exchange budget, drafted in `RESOLUTION.md` §3.2a–§3.4a:

- **One action, one move, and free beats per exchange**, the action spendable
  as a second move. A beat that doesn't fit, and everything after it, is *Not
  reached*. An attempt spends its cost whether or not it works, which is the
  budget's form of "attempted, and it fails" (§3.3).
- **Up to three trigger pulls per attack action**, overridable per weapon.
- **Movement within a fight is a `position` beat.** Disengaging from an engaged
  enemy is a check, so backing off can't keep a slow enemy closing forever.
- **A melee attack on a `near` enemy makes an implied close** with the unspent
  move; without one it fails for reach.
- **Overwatch holds the action** and fires on a mechanical trigger (an enemy
  closing into reach or attacking), never on the fork's reading of the
  condition's text.

### 10.1h Decided (2026-11-19)

The core roll, drafted in `RESOLUTION.md` §4:

- **d100 against a chance**, clamped to 5–95, with 01–05 always succeeding and
  96–00 always failing: nothing is certain and nothing is impossible. Up to 20
  over the chance is a partial.
- **Modifiers add; they never multiply.** Each is a named source the HUD shows:
  proficiency, the weapon's accuracy at the target's range, weapon condition,
  aim, readiness, the target's cover and posture, stress, encumbrance, and
  authored difficulty. Damage is where multiplication belongs.
- **One roll per action.** Success hits with every pull, a partial at half
  damage, a fail with none. Armor subtracts per hit, less the weapon's pierce;
  it never changes the chance.
- **Difficulty is never judged from prose.** Standard unless authored, and the
  proficiency a check reads is a label from the world's own list.
- **A partial on a non-attack check has a fixed cost:** noise outside a fight,
  exposure inside one. The model never picks it.
- **Stress is physiology, not emotion.** The world owns `{{user}}`'s body and
  the player owns what `{{user}}` feels (§2), so the gauge tracks shaking hands
  and tunnel vision, rises on deterministic triggers, is resisted by nerve, and
  is lowered only by attempts and events. "I'm calm" changes nothing.

### 10.1i Decided (2026-11-19, later)

The core roll's numbers, calibrated by simulation (`RESOLUTION.md` §4.6):

- **Danger scales with numbers, by design.** One common enemy is trivial,
  three are dangerous, five or more mean run. One trained human is a costly
  fight, two or three are very bad odds, four or more in the open are game
  over. The curve moves one step worse with a sidearm.
- **Lethal is not no-win.** A lethal fight is inside the `protagonist_jeopardy`
  guardrail only while a way out exists. Escape and avoidance are therefore a
  precondition for building on these numbers, not a nice-to-have.

### 10.1j Decided (2026-11-19, escape and death)

Escape, avoidance, and death, drafted in `RESOLUTION.md` §3.3a–§3.7f:

- **Distance decides an escape, and running costs.** A party gets away when no
  enemy that can act is within `far`. Dashing and disengaging cost stamina
  where a world enables it; at zero the party walks or fights. Ranged enemies
  shoot at the band the party left, so running from guns costs HP, and
  suppression is how that price comes down. Unseen, leaving is free.
- **Some enemies chase.** Pursuers keep after a running party, and a chase is
  an evasion roll each exchange at the least stealthy member's rank, against
  a stamina clock. Pursuers that fear the dead break off when the dead turn
  up.
- **The party moves together, at its slowest.** Companions follow by default
  and keep standing orders until changed, one line each in the state block.
  Leaving a companion behind is an explicit beat, never an accident, and
  enemies that feed stop at the body. Whether that kills her is the world's
  boundary, authored per character.
- **Terrain is data.** Exits, chokepoints, and cover come from the kind of
  place. The model can't invent a door to escape through or a locked one to
  trap the party, so a dead end is a consequence of where the party ran, and
  a chokepoint is what makes a last stand winnable.
- **Death exists where the world rules it in, for `{{user}}` too.** The fork
  decides it from HP and the death path. The model narrates it in full and as
  final, without writing `{{user}}`'s thoughts, feelings, or last words. The
  chat then ends with **Start a new chat**. That is an ending, not anti-cheat:
  editing and branching stay the player's (§8).
- **Narrating a decided death is not the model deciding.** The
  `protagonist_jeopardy` guardrail against narrating defeat on the player's
  behalf needs wording that exempts fork-resolved deaths when it is built
  (§5).

### 10.1k Decided (2026-12-05, statuses, recovery, and companions)

Drafted in `RPG_STATS.md` §3.14 and `RESOLUTION.md` §3.4d–§3.4f, §3.5, §3.7c,
§3.7g:

- **Statuses are world data built from fixed effects.** The world authors
  bleeding, broken limbs, a fever; every effect comes from a list the fork
  applies (roll modifiers, no dashing, no climbing, no carrying, a trail, HP
  loss, a lower stamina ceiling, no healing at rest, allowed beat kinds).
  Nothing about a status is judged from prose.
- **Only the state ends a status:** treatment with a tagged item, its own
  healing time, or worsening into the next stage. A claim that the bleeding
  stopped is marked *Not confirmed*, and narration that heals it is the
  recovery reflex this document forbids.
- **Wounds come from hits, rolled by the fork.** Weapons and attacks list what
  they can cause; heavy hits break bones. The model never decides that a hit
  broke something.
- **Rest restores stamina and a little HP; medicine heals.** A medkit gives
  much more, and under fire it takes a first-aid roll.
- **Infection kills where the world rules death in.** A bite can carry an
  infection that worsens in stages and kills, and the body can rise. The cure
  is a catalog item the world places.
- **A dead companion is gone from every surface the fork controls.** Her card
  is muted in a group chat, the state block carries a roster line saying the
  dead don't speak or act, and her lorebook keeps firing for those who
  remember her.
- **Carrying a person needs the strength for it.** A slight build lifts about
  what it carries and can't pick up an adult; two people can carry one
  together.
- **Companions can refuse, never at random:** what their authored `refuses`
  list rules out, and, when overwhelmed, orders toward the enemy or out of
  cover.
- **Enemies can break, and be talked down:** morale on half down or leader
  down, and a social check that, on a success, sends them away. Neither
  applies to the dead.

### 10.1l Decided (2026-12-23, time)

Drafted in `RESOLUTION.md` §5:

- **The fork keeps the clock.** It moves only when the player's turn spends
  time, and it rewinds with the messages. Neither side can declare the time:
  a player's "it was already midnight" is a claim about state, and a "next
  morning" the model wrote is offered to the player as a wait, never committed.
- **A skip passes over the narration, never the hours.** "The next morning, I…"
  and an out-of-character skip are waits, with the rolls and the fever they would
  have had. This is the rule for the road (§10.1d), applied to time.

### 10.1m Decided (2026-12-24, what a reply changes)

Drafted in `RESOLUTION.md` §6:

- **A small model reads the reply; the story model reports nothing.** A tag it
  wrote could be forgotten, and it would be grading its own story.
- **Costs count, gains wait.** Harm, losses, and a companion's shots are committed
  at once. A treatment or a hand-over is a button that runs the ordinary action.
- **The model says how bad, the fork rolls how much,** and it stops at 1 HP:
  narration never downs or kills.
- **What contradicts the state isn't counted,** and a note that stays with the
  reply tells the model so. An attack it invented becomes a fight only if the
  player fights. An enemy who comes to talk, and people the state doesn't track,
  are the story's.
- **The reading belongs to the reply.** A swipe undoes it and is read fresh; rolls
  pinned to the player's message don't change. Swiping away invented harm is
  accepted, because swiping is how a bad reply gets fixed.

### 10.1n Decided (2026-12-24, gifts, jobs, and help)

Drafted in `RPG_STATS.md` §3.17 and `RESOLUTION.md` §6.5a:

- **A gift needs a source.** People the state tracks give only what they have.
  Strangers share a small daily limit the world sets, and a vendor's gifts count
  toward it, because the price stands (§10.1d).
- **Jobs fix their pay when they are taken.** Authored ones pay what the world says,
  once their checkable conditions hold. Ones made up in play are capped, one open
  per person, and the story decides when they are done.
- **Help is a gift of the item it uses,** and a stranger's never gets a downed
  character up: that would be the rescue the posture contract rules out.
- **Items given away or stolen are tracked,** and come back as the same copy.
- **The player accepts, always,** by button or in words.

### 10.2 Open

- **Where premise refusal lives.** It applies to every world, with or without
  stats. Candidates: the new `outcome_authority` block, `protagonist_jeopardy`,
  or jailbreak clause 2b. Undecided.
- **Where the absent list is carried** (§4.5). It applies to every world,
  with or without stats, so it may not belong in the `[[RPG_STATS]]` carrier.
  Leading candidate: its own small enabled-but-inert carrier (working name
  `[[WORLD_BOUNDS]]`), authored by the pipeline from Phase 0, with the usual
  seed → Interviewer → Refiner → Architect → Editor → Compiler → validator
  wiring. With no list present, §4.1b is skipped.
- **Growing the vocabulary** (§4.5). Who adds a class or nature, and how a
  consumer treats a type it doesn't recognize (proposed: as `unknown`, so
  allowed).
- **Creating items during play** (§4.1b). Crafting, modifying, or finding items
  the pipeline never authored, so a plausible uncatalogued object can gain
  stats. Outside the pipeline's scope; needs its own investigation.
- ~~**The `allows` vocabulary.**~~ Resolved 2026-11-12: beat kinds (§6,
  §10.1e).
- ~~**Statuses beyond downed.**~~ Resolved 2026-12-05 (§10.1k): a world
  catalog in `RPG_STATS.md` §3.14, using §6's `allows` where a status stops
  most action. Still open: restrained with a way to break free, and
  blindness.
- **Oracle facts.** Dice-oracle rolls are manual and already fixed once rolled;
  confirm a swipe never re-rolls them either.
- **Claims the state agrees with** (§3.5). "There was nothing in the apartment"
  is marked *Not confirmed* even when the arrival roll comes back empty
  (`RESOLUTION.md` §2.11 example B). Whether the fork should unmark a claim the
  state happens to confirm, and how it would tell reliably, is open. Leaving it
  marked is safe but reads oddly; unmarking it needs a comparison the beat pass
  is not allowed to make. Settled for the time only: the pass labels the time
  named, and the fork compares it with the clock (`RESOLUTION.md` §5.7). A
  perceived presence is already settled: the roll it asks for confirms or denies
  it (§10.1d).
- **Improvised objects that share a catalog type** (§3.1, §3.2). A kitchen
  knife is `melee.blade`, like the catalog's combat knife. Matched by type, a
  take of one brings up a search prompt (`RESOLUTION.md` §2.4a); treated as
  scenery, it's free and carries no stats. It matters once improvised weapons
  carry stats (§10.1b), and it overlaps with creating items during play.

---

## 11. Relationship to the other contracts

| Concern | Governed by |
| --- | --- |
| Stat system, sheets, items, bestiary, campaign state | `RPG_STATS.md` |
| Rolled facts injected as authoritative context | `DICE_ORACLE.md` |
| Who decides outcomes, and what `{{user}}`'s message can and cannot change | this document |
| How attempts, the core roll, and the enemy side of a fight resolve, and how a reply is read | `RESOLUTION.md` (§2–§6 Draft) |
| The disposition (yield, auto-success, rescue) | producer `CLAUDE.md` principle #13, `protagonist_jeopardy` |
| `{{user}}` as reference data, never impersonation | producer `CLAUDE.md` principle #14 |
