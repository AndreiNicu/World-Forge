---
description: World Forge build Stage 4 — Construction (Phase 4 Compiler, Phase 5 Prompt Engineer, Phase 5.5 Apply Corrections). Dispatched by workflows/world-forge.md.
---

# WORLD FORGE — STAGE 4: CONSTRUCTION
*Stage file 4 of 4 — dispatched by the router (`workflows/world-forge.md`). Not a standalone entry point.*

**Phases:** Phase 4 (the Compiler) · Phase 5 (the Prompt Engineer) · Phase 5.5 (Apply Approved Corrections, conditional)

**Entry conditions (read from the Pipeline State Ledger; halt if unmet):** ledger rows `3`, `3.5`, `3.6`, `3.7` are each `COMPLETE` or legitimately `SKIPPED`, with their report files and sign-off anchors verified on disk (Stage 3 exit gate). The Compiler additionally re-verifies the ledger itself before compiling (router → PIPELINE STATE LEDGER contract). Resumes (`resume phase4` / `resume phase5`) re-enter here per the checkpoint discipline's resume-from-disk rule.

**Exit conditions:** `Export/` verified (including `tools/validate_export.py` when a Python runtime is available), `Export/Prompt_Engineer_Audit.md` signed off, Phase 5.5 recommendations applied or declined where present → ledger `status: COMPLETE` → **PIPELINE COMPLETE**.

**Governing router sections (not restated here):** PIPELINE STATE LEDGER, CHECKPOINT DISCIPLINE, DISPATCH PROTOCOL — all in `workflows/world-forge.md`. Every phase below runs by dispatching its agent; never inline.

---

## PHASE 4: IMPLEMENTATION — THE COMPILER

**Invoke:** `@agent_roles/04_The_Compiler.md`
**Input:** Approved `Drafts/` (with Voice + Arc Transition + Intimacy sign-offs as applicable) + `templates/` + `Notes_Quick_Reference.md` (+ `Notes_On_functionality.md` schema sections on demand)
**Output:** `Export/` directory

**Read `Notes_Quick_Reference.md` first**, then the `Notes_On_functionality.md` schema sections the Compiler spec's Context Manifest names (§5.1b V3 card, §5.2 World Info file, §6 gotchas). `Notes_On_functionality.md` is the authoritative ST runtime reference — where it contradicts the quick reference, templates, or this document, it takes precedence.

**Builds:**
- Character Card JSON per card (`system_prompt`, `post_history_instructions`, and `data.extensions.depth_prompt` mandatory fields, never empty)
- `User.md` — `{{user}}` Persona Description text (passed through from `Drafts/User.md` unchanged; paste-ready for ST persona)
- All lorebook/register files are prefixed with `[WorldName]_` (the world-name token, as in `[WorldName]_ChatPreset.json`) so a world's whole lorebook set groups together in ST's filename-sorted World Info list (Compiler file-naming convention before Step 5). Cards and `User.md` are not prefixed.
- `[WorldName]_[ProtagonistName]_Lorebook.json` — Tier 2, {{user}} identity reference
- `[WorldName]_World_Lorebook.json` — Tier 1, entries at `position: 0` by default
- `[WorldName]_[CharName]_Lorebook.json` — Tier 2, one per character/NPC, each entry at the position its draft gives (character entries normally `1`, NPC profiles and cast pairs `0`)
- `[WorldName]_[CharName]_Intimacy_Profile.json` — Tier 2, one per character/NPC with intimate presence (principal full profiles; roster NPC compact stat blocks may share `[WorldName]_NPC_Intimacy_Roster.json`), all entries at `position: 1`. Compiled from Phase 2.5 drafts when present.
- `[WorldName]_Arc[N]_Lorebook.json` — Tier 3, one per arc (min 8 entries each, ARC_STATE at `position: 1` with `ignoreBudget: true`, TENSION at `position: 4`) — *arc mode*
- Tier 3 intimacy register — *arc mode:* `[WorldName]_Arc[N]_Intimacy_Register.json` per arc with intimate beats; *sandbox mode:* a single `[WorldName]_Sandbox_Intimacy_Register.json` (standing INTIMACY_FUNCTION CONSTANT with `ignoreBudget: true`). Compiled from Phase 2.5 drafts when present.
- An inert `[[NPC_MANIFEST]]` entry embedded in each NPC/scene-bearing lorebook — the NPC Memory Contract index consumed by the `npc-memory` ST extension (Compiler Step 7.7; CLAUDE.md principle #12). Additive; not a separate file.

**Golden Rule:** One draft entry = one JSON entry. Never merge.

**Post-compile check (read-only):** if a Python runtime is available, run `python tools/validate_export.py Export/` after the last file is written. It verifies UTF-8 integrity (mojibake markers), strict JSON parse, `{{original}}` presence on both card override fields, position enum range, and UID uniqueness — the exact failure modes of the Compiler's pre-save guards, checked deterministically. It never modifies files. Failures mean the source is wrong: fix and re-compile; do not hand-edit Export/ JSON.

In SillyTavern: import the individual lorebooks — `[WorldName]_World_Lorebook.json` and the per-character lorebooks (plus character intimacy profiles) stay enabled permanently; swap the arc lorebooks (including arc intimacy registers) in and out as the story advances. In the **World Info** panel, expand **Global World Info/Lorebook activation settings** and set **Scan Depth** to `4`. SillyTavern's default of 2 looks for keywords only in the last two messages, and it ignores the depth written in a lorebook file. This setting applies to every world you play. In the same place, keep **Match Whole Words** on, as it is by default: with it off, a short keyword also fires inside longer words ("Vance" in "advance"). In **User Settings → Persona Management**, create the persona for this world, paste the Persona Description block from `Export/User.md` into the Description field, and link `[WorldName]_[ProtagonistName]_Lorebook.json` in the Lorebook field.

**Artifact gate (Phase 4):** `Export/` populated per the build list above and `Export/Compiler_Log.md` contains `COMPILER SIGN-OFF`.

---

## PHASE 5: RUNTIME VALIDATION — THE PROMPT ENGINEER

**Invoke:** `@agent_roles/05_The_Prompt_Engineer.md`
**Input:** All `Export/` files + `Notes_Quick_Reference.md` + `Notes_On_functionality.md` (§5.2, §5.10, §8 mandatory) + `templates/Chat_Completion_Preset_template.json` + `agent_roles/05a_Block_Library.md` (Workstream B only) + `Drafts/Master_Design.md` + the Phase 5 notes section of the latest `Drafts/Voice_Audit_Report_[Round N].md`
**Output:** `Export/Prompt_Engineer_Audit.md` + `Export/[WorldName]_ChatPreset.json` + `Export/Authors_Note_Suggestions.md`

**Read `Notes_Quick_Reference.md` plus `Notes_On_functionality.md` §5.2 / §5.10 / §8 completely before beginning (rest of the file on demand). For Workstream B, load `templates/Chat_Completion_Preset_template.json` as the structural reference and `agent_roles/05a_Block_Library.md` as the block library — do not author the preset from scratch.**

**Workstream A — Audit (read-only against Export/):** Reviews every lorebook entry (including intimacy profiles and registers) for position correctness, injection order, keyword coverage, token budget risk. Reviews every character card for `system_prompt`, `post_history_instructions`, and `depth_prompt`. Produces audit report with **recommended corrections** for any issues found. The Prompt Engineer does NOT modify Export/ JSON files — recommendations are surfaced in Sections 7 and 8 of the audit report as numbered corrections for the user to approve (Phase 5.5). The audit report's status line distinguishes "COMPLETE — pipeline ready" (no recommendations generated) from "AUDIT COMPLETE — N corrections awaiting approval" (recommendations outstanding).

**Workstream B — Chat Preset:** Begins with the Section 5.0b Block Selection Rationale — an analytical write-up that names this world's archetype, predicts 4-8 specific runtime failure modes, and maps each failure mode to the block(s) that address it. Block selection is the *outcome* of this analysis, not a checklist. **User-stated runtime directives (Master Design Section 12, from World Seed Section 9) enter the analysis as requirements, not suggestions:** every directive must be implemented in a world-tunable block — an extended world-specific core block, an adapted optional block, or a custom block — with the mapping shown in a Runtime Directive Coverage table; directives never land in the Main Prompt, Jailbreak, or Formatting blocks or inside `<style_contract>` (the world-agnostic engine surfaces of the override architecture). The agent then starts from `templates/Chat_Completion_Preset_template.json` and authors content for the 8 core blocks (Main, Deep Think, Arc Guardian, Lore Integration, Spatial Awareness, Sensory Embodiment, Formatting, Jailbreak), enables/disables the 2 conditional core blocks (Multi-Character Dynamics for 2+ AI cards or Director NPC; NSFW for Section 8 in scope), and adds optional blocks from the menu (Subtext, Consequence Tracking, Power Asymmetry, Atmosphere & Dread, Internal Monologue Discipline, Time & Continuity Anchors, Cultural Voice & Diction, Opening Variation, Perception Boundary, NPC Ensemble & Enrichment) or custom blocks as the Rationale warrants. **Sandbox worlds** default to enabling Multi-Character Dynamics, including NPC Ensemble & Enrichment (NPC-to-NPC dialogue, ensemble prose scaling, organic NPC enrichment within guardrails), and weighting Sensory Embodiment high — see the Section 5.0b sandbox-mode block guidance. **The Main Prompt's `<style_contract>` block is parameterized from Master Design Section 11a (perspective, tense, marker enums); the active-speaker rule is included only when Section 11c reports `is_multi_perspective: true`; the DIRECTOR-CARD RULE line (SHARED §3d) is included only when Section 11c reports `has_director_card: true` — it keeps Director-card turns coherent when the perspective line's `{{char}}` macro resolves to the Director card's name; the Formatting block is the slim deferral form referencing both `<style_contract>` and `<style_override>` by name.** NSFW when enabled covers thematic function discipline, voice & sound register (onomatopoeia mapped to body reactions, slurred speech mechanics, voice register shifts), body coordination (pre-scene retrieval of physical facts, multi-body geometry mapping, narrated adaptation when geometry doesn't work natively), hard limits, and world hard rules. Verifies `forbid_overrides: false` on `main` and `jailbreak`. Runs the Section 5f Pass 1 + Pass 2 self-validation before saving. Produces `[WorldName]_ChatPreset.json` ready for ST import.

**Author's Note suggestions (Build mode only):** alongside the audit and preset, the Prompt Engineer writes `Export/Authors_Note_Suggestions.md` — a small player-facing file with a primer on SillyTavern's Author's Note plus 3–5 world-tuned example notes the player can paste in to steer a scene transiently. Suggestions only; it modifies no other file (see agent Section 4c).

Appends SIGN-OFF to audit file.

**Artifact gate (Phase 5):** `Export/Prompt_Engineer_Audit.md` contains `PROMPT ENGINEER SIGN-OFF` and `Export/[WorldName]_ChatPreset.json` exists and parses.

---

## PHASE 5.5: APPLY APPROVED CORRECTIONS (conditional)

**Invoke:** `/worldforge apply-corrections`, or the user applies them by hand
**Input:** `Export/Prompt_Engineer_Audit.md` Sections 7 and 8 + the user's approval of specific corrections
**Output:** Corrected `Drafts/` files, then the matching `Export/` files, and a `CORRECTIONS APPLIED` block in `Export/Compiler_Log.md`

**Conditional phase.** Runs only if the audit has recommendations in Sections 7 or 8. If its status is "COMPLETE — pipeline ready", skip this phase.

**Nothing is applied without the user's approval.** The Prompt Engineer recommends and stays read-only; the user decides; the agents that own the files write them. An auditor that applied its own corrections would be approving its own work.

1. **Ask.** Show the user every correction from Sections 7 and 8 with its ID (`C1`, `C2`, …), file, current value, recommended value and reason, copied from the audit. Ask which to apply: all, some (by ID), or none. The user may also reword one; their wording then replaces the recommended value. Do not recommend an answer, and do not treat silence or an earlier "go ahead" as approval. An audit written before IDs existed has none: number its corrections in the order they appear, Section 7 first.
2. **Correct the drafts.** Dispatch `WorldForge-Architect` with the approved IDs, the audit's path and any rewording (Architect Section 11). Corrections to intimacy profiles or registers go to `WorldForge-IntimacyArchitect` instead (its Section 12). The drafts come first because later revisions compile from them: a fix made only in `Export/` is lost the next time that entry is revised.
3. **Correct the export.** Dispatch `WorldForge-Compiler` with the same IDs and rewording, which ones an Architect returned as `EXPORT-ONLY` or `NOT APPLIED`, and which the user declined, for the log (Compiler Section 7). It changes only the approved entries and fields and keeps every UID.
4. **Check.** Read the `CORRECTIONS APPLIED` block in `Export/Compiler_Log.md`: every approved ID is `APPLIED` or has a reason. Run `python tools/validate_export.py Export/` if a Python runtime is available. Tell the user about every ID that was not applied, and ask them to reword it, decline it, or fix it by hand.

A correction is a small edit to an existing entry or card field, so the Editor and auditors do not run again. A recommendation that needs a new entry, a rewritten character or a changed Master Design is not a correction: leave it out and tell the user it needs `/worldforge resume phase2` or, once shipped, `/worldforge revise`.

**By hand:** the user may instead edit each named `Export/` file. Tell them to make the same change in the matching `Drafts/` file, for the reason in step 2.

**Declined corrections** do not block completion. If the user declines all of them, dispatch nothing. The phase is done when every correction is applied or declined.

**Not for shipped worlds.** Once the ledger is `COMPLETE`, the drafts may have moved on from the audit. Changes go through `/worldforge revise`.

→ **PIPELINE COMPLETE.**

---

## STAGE EXIT (PIPELINE COMPLETE)

1. Verify the Phase 4 and Phase 5 artifact gates above on disk; confirm every Phase 5.5 recommendation (if any) is applied or declined.
2. If a Python runtime is available: `python tools/validate_export.py Export/` and `python tools/validate_pipeline_state.py <project folder>` (both read-only). Resolve any reported failure before declaring completion.
3. Set the ledger `status: COMPLETE`. The world is ready for SillyTavern import. Post-launch changes go through the operations in `workflows/world-forge-postlaunch.md` — never through re-editing `Drafts/` or `Export/` by hand.
