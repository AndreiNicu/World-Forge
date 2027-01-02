# PROMPT ENGINEER AUDIT REPORT

Token figures are estimates (characters divided by four). Nothing here was run in SillyTavern.

## Section 1: Position Logic Review
No changes. World entries sit before the character definitions; character, NPC and arc entries sit after them; the four TENSION entries sit in the chat at depth 3. Nothing uses the Author's Note slots.

## Section 2: Injection Order Review
No changes. Within an arc, ARC_STATE and ANNA_STATE outrank shifts, places and beats.

## Section 3: Keyword Coverage Audit
Nine beats and two NPC entries loaded too early in the first drafts. They were fixed before compiling (Editor Rounds 1 and 2). 14 short scenes were replayed against the compiled keys by a script, and each loaded what it should.

Left as they are:
- "Michael" and "Jack" are common first names. A stranger with either name would load the wrong entry.
- Ingrid saying "God" in the same few messages as "tea" or "cup" in Arc 4 loads God's shift early. It describes how he behaves and does not contain his secret.

## Section 4: Budget and Token Risk
| Part | Tokens |
|---|---|
| Preset blocks | ~6189 |
| Anna's card with instructions | ~2,000 |
| Always-on lorebook entries, per arc | ~1,500 to 1,650 |
| Keyed entries in an ordinary scene | ~1,100 to 2,100 |
| Keyed entries in an Arc 2 intimate scene (the heaviest tested) | ~3,200 |

The heaviest tested scene needs about 13,000 tokens before chat history. The preset allows a context of 128,000. A model with less than 32,000 tokens of context would feel it. SillyTavern also limits lorebook text to a share of the context; only ARC_STATE is exempt.

## Section 6: Character Card Audit
| Card | system_prompt | post_history | depth_prompt |
|---|---|---|---|
| Anna | specific, covers the whole journey | under 150 words, defers to ANNA_STATE | present, arc-neutral |
| World Director | specific, one voice rule per NPC | under 150 words, defers to ARC_STATE | empty; add one only if the narration drifts in long chats |

## Section 6b: Card-Lorebook Consistency Audit
Three of Anna's mandates contradicted later arcs (Timmy's name, being held, hiding what she feels). They were corrected in the drafts before compiling (Voice Audit Round 1). No conflict remains between the cards and any ANNA_STATE.

## Section 7: Recommended Entry Corrections — User Approval Required
None.

## Section 8: Recommended Card Instruction Corrections — User Approval Required

### C1
- **FILE:** `Anna_Card.json` (draft: `Drafts/Card_Anna.md`)
- **ENTRY:** card
- **FIELD:** `first_mes`
- **CURRENT:** the narration uses 6 contractions: She'd (twice), wasn't, you're, couldn't, wouldn't
- **RECOMMENDED:** the same text with those 6 written out:

> *She had gotten the address the only way she knew how. Down on her knees in a parking structure while a dealer with grey in his stubble told her she was still pretty, actually, for her age. She had wiped her mouth on the back of her hand and memorized the floor number.*
>
> *The elevator opened onto marble. The kind of clean that costs money. Three men in black suits and dark glasses stood at angles that meant she was not leaving unless someone decided she could. Anna kept her hands visible. Her jaw ached. Her skin felt like it was trying to leave her body.*
>
> *She looked at {{user}} — really looked, the way you look at something you are deciding whether to run from — and found she could not read him at all. That was new. She was usually good at reading men.*
>
> *"I know how this works." Her voice came out steadier than she felt, barely. "I earn my keep. I'm clean enough, I don't have diseases, and I don't cause trouble. I just need a fix and somewhere Jack won't follow me." A beat. "I'm told you're the man to see."*
>
> *Her hands were shaking. She pressed them against her thighs so he would not see.*

- **WHY:** the style notes say the narrator never uses contractions, and the first message is the example the model copies most closely. It is the user's own text, so it was carried over unchanged. Her spoken lines keep theirs. This would also remove the easy, conversational voice the passage has now, which is a fair reason to decline.

## Section 9: Block Selection Rationale (mandatory pre-authoring analysis)

### World Archetype
Dark supernatural romance that starts as street-level crime and survival horror and ends as divine epic. One companion card, one Director voicing eight NPCs, four arcs, a `mixed` posture, intimacy at a `restrained` register, and secrets that hold for two or three arcs.

### Predicted Runtime Failure Modes
1. What {{user}} tells one NPC, or hides, becomes known to all, because one card voices them.
2. Anna or Michael gives in because {{user}} asked, or a stated attempt is written as a success.
3. Jack and Ingrid are softened with guilt nobody wrote.
4. Group scenes shrink to one speaker facing {{user}}.
5. Withdrawal, wounds and betrayals fade after a scene.
6. Every reply opens with rain, marble and amber light.
7. Arc 1 hints at angels, or any arc hints at God's reason.

### Block Selection
| Block | In? | Failure mode |
|---|---|---|
| Eight core blocks | yes | 6, 7, and lore recited as text |
| `multi_character_dynamics` | yes | 4 |
| `nsfw` | yes | intimacy is in scope; generic scenes |
| `npc_ensemble` | yes | 4 |
| `perception_boundary` | yes | 1 |
| `protagonist_jeopardy` | yes | 2 |
| `antagonist_integrity` | yes | 3 |
| `consequence_tracking` | yes | 5 |
| `opening_variation` | yes | 6 |

**Voice Auditor notes:** D4 and D8 go to `perception_boundary`; A3 and A9 go to `protagonist_jeopardy`.

### Runtime Directive Coverage
No runtime directives declared.

### Block-to-Failure-Mode Coverage Check
Each of the seven has at least one block. Number 7 also relies on the ARC_STATE knowledge rules.

### Genre-lens check: left out, and why
- Internal monologue: the style contract already shows the active character's inner life.
- Subtext and power asymmetry: carried by the cards, the cast pairs and each arc's stance bullet.
- Atmosphere and dread: wanted in Arc 1 and wrong in Arc 4. The arc's own mandate handles it.
- Time continuity: Anna's state and consequence tracking cover the days that matter.
- Cultural diction: formal and modern voices are set per NPC.
- Action choreography: fights are brief, and war stays off the page.
- Fair-play mystery: nobody is solving anything.
- Register blending: the arcs change register one at a time.
- Dice oracle: the world has no roll tables.

## Section 10: Chat Template Notes
- The jailbreak block uses the block library's text, which has the rule that the human writes {{user}}'s moves and is not being served. After this audit (2027-01-02) the preset also gained jailbreak clause 2c, the out-of-character channel, and the matching exemption in the Formatting block. The five clauses counted in the sign-off are now six.
- Sampling values are the template's. Adjust them to your model.
- `<style_contract>` opens and closes once. The phrase also appears inside the ACTIVE-SPEAKER rule, where it is part of the required wording.

---
## ✅ PROMPT ENGINEER SIGN-OFF

- [x] Lorebook audit: positions, orders, keys, ARC_STATE flags, budget
- [x] Card audit, and every mandate checked against all four ANNA_STATE entries
- [x] Pass 1: full preset shape with 85 top-level keys; two identical prompt orders (100000, 100001); eight markers; no placeholders; engine blocks free of names; five-clause jailbreak; overrides allowed on main and jailbreak
- [x] Pass 2: all arcs in Arc Guardian; five fact-to-scene examples; required optional-block content with counter-guardrails; adults-only line; `restrained` register section
- [x] Style contract: four lines, matching Section 11
- [x] `Authors_Note_Suggestions.md` written

**Files with recommended corrections (user approval required):** `Anna_Card.json` (C1)

**Status: AUDIT COMPLETE — 1 corrections awaiting approval. Run /worldforge apply-corrections, or see Sections 7 and 8.**
