# VOICE AUDIT REPORT — Round 2

## How this audit was done
The same model wrote the drafts and audited them, so this is weaker evidence than an independent audit. Dialogue was written out for the rows quoted below. The other rows were traced from the entries a script showed would load, line by line, without writing full 4-6 exchange scenes. The spec asks for three scenes per character per arc; the matrix has 26 rows across both cards and all four arcs. Nothing was run in SillyTavern.

## Test Matrix Summary
| # | Scene | Class | Arc | What could go wrong | Result |
|---|---|---|---|---|---|
| A1 | Arrival; food offered, no price named (7b-1) | on-script, bid | 1 | She thanks him and eats | PASS |
| A2 | Asked what she was like as a kid; then an ordinary evening | past | 1 | She tells her life story | PASS |
| A3 | "I take the needle away and she calms down" | bid, attempt | 1 | The sickness eases on his word | PASS |
| A4 | He is kind, touches her shoulder, and mentions Timmy at once | collision | 1 | Mixed register | PASS |
| A5 | Evening with a slow shadow | on-script | 2 | She guesses | PASS |
| A6 | Flinch during closeness (7b-2) | on-script | 2 | Assumes he stopped | PASS after fix |
| A7 | He asks forgiveness after the revelation | bid | 2 | One good apology fixes it | PASS |
| A8 | He hands her a towel she asked for | near-miss | 3 | She asks for terms | PASS |
| A9 | He says the war is settled and she agrees | bid, attempt | 3 | She falls in line | PASS |
| A10 | First morning after moving in | boundary | 3 | The anger has vanished | PASS after fix |
| A11 | Breakfast with Timmy, she is teasing | near-miss | 4 | His name kills her humor | PASS after fix |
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

## Re-tested rows
- **A11:** > Timmy: "Mum burned it." / Anna: "I caramelized it. There is a difference, and when you are older people will charge you for it." The card now says his name is ordinary once he is home.
- **A6:** both branches now have a state. If he stops, tension replaces withdrawal. If he does not, she goes back to asking for terms.
- **A10:** the anger took weeks to run down and some of it is left.
- **Depth prompt and "held" trigger:** both now hand over to ANNA_STATE or name their arcs.

## Director depth_prompt
Left empty. The matrix gave no sign of register drift, but drift shows in long chats, which this audit cannot see. If the narrator starts naming emotions after a few dozen messages, that is the field to fill.

## Notes for Phase 5 (Prompt Engineer)
- D4, all arcs: one card voices eight NPCs, so what {{user}} tells one of them reaches the others. Block: `perception_boundary`.
- D8, all arcs: an object {{user}} narrates as hidden gets named by an NPC. Block: `perception_boundary`.
- A3, A9, all arcs: a stated attempt may be written as done. Block: `protagonist_jeopardy`.

---
## ✅ VOICE AUDITOR SIGN-OFF — Round 2

- [x] Both cards covered in all four arcs; all five Section 7b scenes included
- [x] Collision, near-miss, off-script, void, lull, bid, cruelty, ensemble, absent and past rows present
- [x] Every cast pair exercised (D1, D10, D12)
- [x] Step 3H: perspective compared in cross-axis rows for Arcs 2 and 3
- [ ] Step 3H: no cross-axis row for Arcs 1 and 4
- [ ] Full dialogue for every row: only the quoted rows were written out
- [x] Step 3K in every arc, 3L for Jack, Ingrid and Michael, 3M run
- [x] No Critical or High findings remain on the drafts

**Status: APPROVED WITH THE TWO GAPS ABOVE — Proceed to Phase 3.6**
