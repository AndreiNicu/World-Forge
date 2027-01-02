# COMPILER LOG: Lucifer (rebaseline)

Compiled from `Drafts/` after Editor Round 2, Voice Round 2, Arc Transition Round 2 and Intimacy Round 1.

## Files
| Lorebook | Entries | Memory manifest |
|---|---|---|
| Lucifer_Andrei_Intimacy_Profile.json | 1 | no |
| Lucifer_Andrei_Lorebook.json | 8 | yes |
| Lucifer_Anna_Intimacy_Profile.json | 8 | no |
| Lucifer_Anna_Lorebook.json | 10 | yes |
| Lucifer_Arc1_Intimacy_Register.json | 4 | no |
| Lucifer_Arc1_Lorebook.json | 11 | yes |
| Lucifer_Arc2_Intimacy_Register.json | 4 | no |
| Lucifer_Arc2_Lorebook.json | 12 | yes |
| Lucifer_Arc3_Intimacy_Register.json | 4 | no |
| Lucifer_Arc3_Lorebook.json | 11 | yes |
| Lucifer_Arc4_Intimacy_Register.json | 4 | no |
| Lucifer_Arc4_Lorebook.json | 14 | yes |
| Lucifer_WorldDirector_NPC_Lorebook.json | 11 | yes |
| Lucifer_World_Lorebook.json | 18 | no |

Also: `Anna_Card.json`, `WorldDirector_Card.json`, `User.md` (unchanged copy of the draft).

## Setting up in SillyTavern

### Scan Depth
> In the **World Info** panel, expand **Global World Info/Lorebook activation settings** and set **Scan Depth** to `4`. SillyTavern's default of 2 looks for keywords only in the last two messages, and it ignores the depth written in a lorebook file. This setting applies to every world you play. In the same place, keep **Match Whole Words** on, as it is by default: with it off, a short keyword also fires inside longer words ("Vance" in "advance").

### Persona
1. In SillyTavern: open **User Settings → Persona Management**.
2. Create (or select) the persona for this world. Set the persona name to the in-world name found in the `# {{user}} PERSONA — [Name]` heading at the top of `Export/User.md`.
3. Open `Export/User.md`. Copy the text between `--- BEGIN PERSONA DESCRIPTION ---` and `--- END PERSONA DESCRIPTION ---` and paste it into the persona's **Description** field.
4. In the same persona editor, find the **Lorebook** field and link `Lucifer_Andrei_Lorebook.json`.
5. Activate this persona before starting the chat. The persona description is the always-on baseline; the linked lorebook fires on keyword triggers for fuller detail.

### Arc files
Load the World, Anna and World Director NPC lorebooks and both intimacy profiles for the whole story. Load **one** arc at a time: its lorebook and its intimacy register together. At an arc change, unload both files of the old arc and load both of the new one. `User.md` lists the small persona change for each arc.

### Running chats
This is a rebuild with new entry IDs. Chats started with the old Lucifer files keep using the old files. Start a new chat for this version.

## Validator
`python tools/validate_export.py Export/`: 17 JSON files, 0 failures, 5 warnings. All five are the same notice: some entries load only when a second keyword is also in the chat. That is intended for the relationship, backstory, religion and touch entries, two intimacy entries, the Michael/God pair, and God's Arc 4 shift.

## Gap Report
None for required fields. The World Director's `depth_prompt` is empty on purpose (Voice Audit Round 2).

---
## ✅ COMPILER SIGN-OFF

- [x] All files above written; each lorebook's internal name matches its filename
- [x] Every object key equals its entry's uid; `displayIndex` matches; `group` empty; no `enabled` field
- [x] Four ARC_STATE entries: constant, selective, no key, `ignoreBudget`
- [x] Constant entries do not trigger others; scan depth and recursion flags follow the tables
- [x] Both cards: `{{original}}` first, `depth_prompt` and `style_override` fields present
- [x] Director tags agree with the NPC lorebook's manifest kind
- [x] 7 manifests, 9 character ids; {{user}} is listed only as the persona
- [x] No calendar, dice or body-cycle carrier, because the seed declares none
- [x] UTF-8 intact, no unknown fields
- [x] Ledger checked before compiling

**Status: COMPLETE — World Forge pipeline finished.**

## CORRECTIONS APPLIED (2027-01-02)
- C1 — APPLIED — Export/Anna_Card.json, first_mes
Validator: 17 files, 0 failures, 5 warnings (the same second-keyword notices as above)
