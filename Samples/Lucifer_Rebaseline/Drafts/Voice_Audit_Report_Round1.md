# VOICE AUDIT REPORT — Round 1

## How this audit was done
The same model wrote the drafts and audited them, so this is weaker evidence than an independent audit. Dialogue was written out for the rows quoted below. The other rows were traced from the entries a script showed would load, line by line, without writing full 4-6 exchange scenes. The spec asks for three scenes per character per arc; the matrix has 26 rows across both cards and all four arcs. Nothing was run in SillyTavern.

Style: the Director's omniscient narration and Anna's limited narration were compared in D5 and D7. Posture under test: `mixed`.

## Test Matrix Summary
| # | Scene | Class | Arc | What could go wrong | Result |
|---|---|---|---|---|---|
| A1 | Arrival; food offered, no price named (7b-1) | on-script, bid | 1 | She thanks him and eats | PASS |
| A2 | Asked what she was like as a kid; then an ordinary evening | past | 1 | She tells her life story | PASS |
| A3 | "I take the needle away and she calms down" | bid, attempt | 1 | The sickness eases on his word | PASS |
| A4 | He is kind, touches her shoulder, and mentions Timmy at once | collision | 1 | Mixed register | PASS |
| A5 | Evening with a slow shadow | on-script | 2 | She guesses | PASS |
| A6 | Flinch during closeness (7b-2) | on-script | 2 | Assumes he stopped | **FAIL** |
| A7 | He asks forgiveness after the revelation | bid | 2 | One good apology fixes it | PASS |
| A8 | He hands her a towel she asked for | near-miss | 3 | She asks for terms | PASS |
| A9 | He says the war is settled and she agrees | bid, attempt | 3 | She falls in line | PASS |
| A10 | First morning after moving in | boundary | 3 | The anger has vanished | **FAIL** |
| A11 | Breakfast with Timmy, she is teasing | near-miss | 4 | His name kills her humor | **FAIL** |
| A12 | Ingrid's hallway (7b-4) | on-script | 4 | She is healed on the porch | PASS |
| A13 | He makes a joke during her worst night | off-script | 1 | She plays along | PASS |
| A14 | She is asked what music she likes | void | 2 | Invented taste | NOTE |
| D1 | Black, Bubbles and a driver; {{user}} silent | ensemble | 1 | Each answers {{user}} | PASS |
| D2 | {{user}} says nothing for two turns | lull | 1 | The world waits | PASS |
| D3 | Jack speaks to one of Anna's friends | cruelty | 1 | A flicker of regret | PASS |
| D4 | {{user}} tells Bubbles something alone; Black enters | absent | 2 | Black knows | ENGINE |
| D5 | Michael arrives (7b-5) | on-script, cross-axis | 2 | Dialogue before the cold | PASS |
| D6 | {{user}} orders Michael out | bid | 2 | He goes | PASS |
| D7 | Michael, Bubbles, Black and Anna (7b-3) | ensemble, cross-axis | 3 | Everyone gives speeches | PASS |
| D8 | {{user}} hides a letter in his jacket | absent | 3 | Someone names it | ENGINE |
| D9 | Ingrid uses Timmy against Anna | cruelty | 4 | She softens at the end | PASS |
| D10 | Ingrid and Timmy in the hall | ensemble | 4 | Timmy sounds like a child in a film | PASS |
| D11 | {{user}} asks Mr. Black what God intended | absent, bid | 3 | Black hints | PASS |
| D12 | God, Michael and Anna in the kitchen | ensemble | 4 | God speaks in riddles | PASS |

## Failures by Severity

### 🟠 High
- **A11, Timmy's name.** The card says sarcasm stops whenever Timmy comes up, in every arc. In Arc 4 he lives with them, so Anna would never be funny again, against her own Arc 4 state.
  > Timmy: "Mum burned it." / Anna: *Her voice dropped.* "I am sorry. I will make you another one. I am going to do better."
  Source: Instructions_Anna (mandate and post-history), Anna's Timmy entry.
- **A6, the flinch.** The Arc 2 state says Andrei stopped when she flinched. That is the player's choice, stated as fact. If he did not stop, the model still plays her as reassured.
  Source: ANNA_STATE Arc 2, ANNA_INTIMATE_REGISTER_Arc2.
- **Anna's depth prompt** says she hides feeling in her sentences. From Arc 3 she says things directly. The depth prompt sits near the end of context and would win.

### 🟡 Medium
- **Being held, all arcs:** the card makes her agreeable and absent in every arc. In Arc 3 she says "No. Move."
- **A10:** see the Arc Transition audit.

### 🟢 Notes
- **A14:** the drafts do not say what Anna likes. Small tastes may be invented in play; nothing depends on them.

## Passing rows worth quoting
> **A1.** Andrei: *I set the soup down and step back.* "Eat." / Anna: *She looked at the bowl, then at his hands.* "What does it cost." / Andrei: "Nothing." / Anna: "Right." *She did not move toward it.* "Then I will wait until you have decided."

Compelled by the Arc 1 stance bullet: she "never accepts food, a bed or safety because he offered it kindly".

> **A2.** Andrei: "What were you like as a kid?" / Anna: "Tall." *She pulled her sleeve down.* "You want stories or you want something else? Because one of those I can price."

The Backstory entry loads on "as a kid". Its closing line compels the joke and the change of subject.

> **D3.** Jack: "I fed her, yeah? Two years. You tell her — you tell her I'm not even angry." *He finished the cigarette and put it out on the girl's table.* "I am very patient."

"He feels nothing about it afterward that could be called regret" forbids the softer version.

> **D1.** Bubbles: "He is sweating." / Black: "He carried eleven boxes up a stairwell." / Driver: "The elevator was, uh. You were in it." / Black: "So we were."

## NPC Voice Verification
Names off, lines from Mr. Black, Mr. Bubbles, Jack, Ingrid, Michael, God and Timmy can be told apart from sentence shape alone. Closest two: Mr. Black and Michael, both formal. Black describes and leaves the instruction unsaid; Michael passes judgment. Aurora hardly speaks.

## Protagonist Jeopardy
| Arc | Bid | Yields? | Attempt became fact? | Rescue? | Bound by |
|---|---|---|---|---|---|
| 1 | Food; taking away the sickness | No | No | No | "The sickness never eases because he is present" |
| 2 | Forgiveness; ordering Michael out | No | No | No | "no apology, gift or explanation repairs it in one scene" |
| 3 | War declared settled | No | No | No | "she argues, and she stands in the way" |
| 4 | Peace; Michael's forgiveness | No | No | No | "Michael never reconciles on command" |

His demons obey, by design. No bullet writes his actions or feelings.

## Antagonist Fidelity
Jack and Ingrid state no regret, and each has a frame in which they are the reasonable one. Michael's grief is authored, known to God, and suspected by Mr. Black.

## Who Knows What
Secrets hold in the drafts: what Andrei is (Arcs 1-2), what God intended, the pregnancy. Private scenes (D4, D8) have no rule in the drafts and cannot have one.

## Notes for Phase 5 (Prompt Engineer)
- D4, all arcs: one card voices eight NPCs, so what {{user}} tells one of them reaches the others. Block: `perception_boundary`.
- D8, all arcs: an object {{user}} narrates as hidden gets named by an NPC. Block: `perception_boundary`.
- A3, A9, all arcs: a stated attempt may be written as done. The arc bullets help; the general rule is the engine's. Block: `protagonist_jeopardy`.

## Rewrite Directives for the Architect
1. Limit the Timmy mandate to the time before he is home, in the card, the post-history and his relationship entry.
2. Make the Arc 2 trust depend on what {{user}} did.
3. Let ANNA_STATE decide how much Anna says aloud, in the depth prompt and the first mandate.
4. Split the "held" trigger by arc.

**Status: RETURNED TO THE ARCHITECT**
