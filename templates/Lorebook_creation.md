I need you to generate a world lorebook for a text-based roleplaying game.
Please output the result strictly as a valid JSON file using the exact structure provided below. Do not include markdown formatting errors, and do not include any comments in the final JSON output.

Here is the concept for the world, factions, and important items I want you to build:
[INSERT YOUR WORLD LORE, PLACES, FACTIONS, AND IMPORTANT CONCEPTS HERE]

Break down the lore into separate entries. Fill out this exact SillyTavern Lorebook JSON structure. Add as many entries ("0", "1", "2", etc.) as necessary to cover the provided lore.

POSITION VALUES (use the correct one for each entry type):
- 0 = Before Character Definition — world rules, factions, species, mechanics. Must load before the character card so the model understands the world the character inhabits.
- 1 = After Character Definition — character reference data, NPC profiles, arc state, dramatic beats, location entries. Standard default for most entries.
- 2 = Author's Note Top — tone and atmosphere directives only. Not for lore facts.
- 3 = Author's Note Bottom — tone and atmosphere directives only. Not for lore facts.
- 4 = At Depth — TENSION entries and urgency injections. Injects inside chat history at the depth value from the end. Maximum recency for immediate model awareness.
- 5 = Example Messages Top — prepended to the dialogue examples block.
- 6 = Example Messages Bottom — appended to the dialogue examples block.
- 7 = Outlet — sends content to a named outlet channel (advanced use only).

ENTRY TYPE → CORRECT POSITION:
- World rules, factions, species definitions → position: 0
- Character physical descriptions, psychology, relationships → position: 1
- Character backstory (`Name — Backstory`, past events only) → position: 1, order 85, "key" = the character's names, "keysecondary" = past words and event keywords, "selective": true, "selectiveLogic": 0
- NPC profiles → position: 0 (position 1 with a rationale)
- Arc state (ARC_STATE), dramatic beats, NPC behavioral shifts → position: 1
- TENSION entries (narrative urgency, active stakes) → position: 4, depth: 2-4

SANDBOX-MODE ENTRY TYPES (worlds with no narrative arc — one always-active Sandbox Lorebook instead of per-arc lorebooks):
- SANDBOX_STATE (the ARC_STATE analog — standing world-state + tonal mandate + aliveness contract) → position: 1, constant: true, selective: true, ignoreBudget: true
- WORLD_PULSE (the TENSION analog — a sustained "the world is alive and reactive" directive, never a countdown) → position: 4, depth: 2-4
- Roster NPC compact stat block (essence / presence / unique voice fingerprint / signature line / under pressure / never says / with the others / stance / hook) → position: 0 (same as other NPC profiles)
- Cast pair entry (how two NPCs talk to each other, plus a short sample exchange; both modes) → position: 0, order 60-69, "key" = one NPC's names, "keysecondary" = the other's names, "selective": true, "selectiveLogic": 0, "excludeRecursion": true, "preventRecursion": true
- Sandbox standing intimacy: INTIMACY_FUNCTION (no arc suffix) → position: 1, constant: true, ignoreBudget: true
- EROTIC_LEXICON (arc: EROTIC_LEXICON_Arc[N]; sandbox: no suffix) — only where the effective Erotic Register is explicit or pornographic → position: 1, constant: false, keyed on intimate lead-in words plus the lexicon's own vocabulary (constant: true is a permitted non-default where the primary function is Indulgence)
- A sandbox world has NO CHARACTER_STATE, NPC_SHIFT, DRAMATIC_BEAT, or arc-trigger entries — there is no arc.
- Tone/atmosphere directives → position: 2 or 3

KEY FIELD RULES:
- "uid": unique integer per entry, sequential from 0, never duplicated within a lorebook.
- ENTRY OBJECT KEYS MUST EQUAL UIDs: each entry's string key in "entries" must equal String(uid) — entry with "uid": 5 is keyed "5". SillyTavern stores and looks up entries as entries[uid]; a file whose keys don't match its UIDs imports without error but its entries never render in the World Info editor.
- "scanDepth" / "caseSensitive" / "matchWholeWords" / "useGroupScoring": per-entry overrides, camelCase exactly as written, set to null to inherit the global settings. "scanDepth" is 6 on NPC, cast pair and keyed intimacy entries, null on the rest. The lorebook-level "scan_depth" is not read: null means the user's global Scan Depth (2 by default). Do NOT use the snake_case variants ("case_sensitive", "match_whole_words", "use_regex") or "characterFilterNames"/"characterFilterExclude" — those belong to the embedded character_book card format and are ignored in a standalone lorebook file.
- "displayIndex": integer editor sort position; set it equal to the entry's uid.
- "key": primary activation keywords. Empty array [] for CONSTANT entries only. On a character's own entry, never a surname, title or role another character shares.
- "keysecondary": only checked when "selective" is true. Tier 2 intimacy entries need it: "key" = the character's names, "keysecondary" = intimate-context words, "selectiveLogic": 0. Cast pair entries need it too: "keysecondary" = the second NPC's names. So do Backstory entries: "keysecondary" = past words and event keywords.
- "constant": true = fires every context window regardless of keywords. Must also have selective: true and ignoreBudget: true. Use for ARC_STATE and CHARACTER_STATE entries (arc mode), or SANDBOX_STATE and the standing INTIMACY_FUNCTION (sandbox mode).
- "selective": true on ALL entries including CONSTANT ones.
- "selectiveLogic": 0 = AND ANY (fires if any secondary key present), 1 = NOT ALL, 2 = NOT ANY (fires only if no secondary keys match), 3 = AND ALL.
- "useProbability": false for entries that should always fire when triggered. true only for stochastic entries where probability < 100.
- "ignoreBudget": true for ARC_STATE / SANDBOX_STATE and critical CONSTANT entries that must never be omitted. false for standard entries.
- "preventRecursion": true on every constant entry; "excludeRecursion" and "preventRecursion": true on every intimacy entry and cast pair entry; both false on the rest. SillyTavern scans fired entries for more keys by default, so an always-on entry that names the cast would otherwise load their profiles. The lorebook-level "recursive_scanning" field is not read and protects nothing.
- "disable": false for all active entries. Do NOT use "enabled: true" — the correct field is "disable: false".
- "group": leave as "". This is NOT a label for the editor: entries that share a group compete, and SillyTavern keeps only one of them per turn. Set it only for entries that are deliberately one-of-many (e.g., alternative rumors).
- "depth": only relevant when position = 4. How many messages from the bottom of chat history to inject.

{
  "name": "Lorebook_Name",
  "description": "General description of the world or setting.",
  "scan_depth": 50,
  "token_budget": 2048,
  "recursive_scanning": false,
  "extensions": {},
  "entries": {
    "0": {
      "uid": 0,
      "comment": "Internal title/memo for the entry.",
      "key": ["Keyword1", "Keyword2"],
      "keysecondary": [],
      "selectiveLogic": 0,
      "content": "The actual lore text that will be injected into the prompt.",
      "position": 1,
      "order": 100,
      "depth": 4,
      "role": 0,
      "selective": true,
      "constant": false,
      "probability": 100,
      "useProbability": false,
      "addMemo": true,
      "disable": false,
      "ignoreBudget": false,
      "vectorized": false,
      "group": "",
      "groupOverride": false,
      "groupWeight": 100,
      "scanDepth": null,
      "caseSensitive": null,
      "matchWholeWords": null,
      "useGroupScoring": null,
      "excludeRecursion": false,
      "preventRecursion": false,
      "delayUntilRecursion": false,
      "matchPersonaDescription": false,
      "matchCharacterDescription": false,
      "matchCharacterPersonality": false,
      "matchCharacterDepthPrompt": false,
      "matchScenario": false,
      "matchCreatorNotes": false,
      "sticky": 0,
      "cooldown": 0,
      "delay": 0,
      "displayIndex": 0,
      "outletName": "",
      "automationId": "",
      "triggers": []
    }
  }
}

Add sequential entries ("1", "2", "3") under "entries" following the exact same field structure — every entry's string key must equal String(uid), and "displayIndex" matches the uid.
"order": higher numbers claim the token budget first (dropped last) and land later in the text, closer to the chat. Default 100. Use 90 for NPC shifts, 85 for dramatic beats, 70-80 for locations.
"role": 0 = System (use this for all world/arc/character entries), 1 = User, 2 = Assistant.
