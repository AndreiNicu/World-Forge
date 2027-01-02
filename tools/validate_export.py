#!/usr/bin/env python3
"""Read-only validator for World Forge Export/ JSON packages.

Checks the failure modes that slip past "the JSON parses":

  all .json   - strict UTF-8 decode (catches UTF-16 / wrong-encoding writes)
              - mojibake markers ("a-circumflex-euro" / stray "A-tilde" sequences left by
                a Windows-1252 round-trip of em-dashes and curly quotes)
              - strict json.loads parse
              - no inline revision marker (<!-- REVISED IN R[N] --> / <!-- CREATED IN
                R[N] -->) leaked into a string value; those belong only in Drafts/, and
                in an Export value they render into the SillyTavern prompt at runtime
  cards       - data.system_prompt and data.post_history_instructions begin with
                {{original}} on its own line
              - data.extensions.depth_prompt structure present
              - data.extensions.world_forge.style_override present (null or 7-key object)
              - records whether any card carries a recognized Director tag (for the
                export-set WORLD_FORGE_SYNC §2 check below)
  lorebooks   - every entry's position is an integer in 0..7
              - atDepth (position 4) entries carry an integer depth
              - uid values unique within the file
              - every entry's object key equals String(uid) (ST renders entries via
                entries[uid]; mismatched keys import but never show in the GUI)
              - no snake_case/legacy alias fields (case_sensitive, match_whole_words,
                use_regex, characterFilterNames, characterFilterExclude) - native World
                Info uses camelCase and the characterFilter object
              - no `group` shared by several enabled entries: ST keeps one of them per
                turn. FAIL when a constant entry is among them, since it must fire every
                turn; WARN when all are keyed, where one-of-many can be intended
              - any [[NPC_MANIFEST]] entry (NPC Memory Contract): at most one per file;
                carrier has disable:true / key:[]; content parses as a JSON object with
                an integer schema; lorebook.kind in the allowed enum; every npc has a
                valid slug id + displayName; every multi-word npc's aliases include the
                bare first name (WORLD_FORGE_SYNC §3); every facet/scene uid resolves to
                an entry in the same file
              - any [[WORLD_CALENDAR]] entry (WORLD_FORGE_SYNC §5) is WARN-only (the seam
                is optional and degrades gracefully): at most one per file; carrier is
                enabled (disable:false, unlike the manifest) so the Scene Tracker sees it;
                content parses as a JSON object; start/end month is 0-11; weekdayOfDay1 is
                0-6; end is an object, null, or "infinite"; its length in days agrees
                with one a card or always-on entry states ("thirty-one days until")
              - secondary keys (check_secondary_keys, WARN): no `keysecondary` made of
                "the <theme>" labels or notes in brackets, and none on NPC entries,
                WORLD_PULSE or the intimate rule entries, all of which keeps an entry from
                loading; any others outside intimacy entries are listed for a second look,
                except cast pair entries, "NPC — A (Relationship to B)" waiting for B's name
              - scan depth (check_scan_depth, WARN): NPC, cast pair and keyed intimacy
                entries carry their own scanDepth; null means the global setting, which is
                2 messages by default
              - recursion flags (check_recursion, WARN): constant entries need
                preventRecursion, intimacy and cast pair entries need both flags, or fired
                entries load others that nobody in the chat mentioned
              - any [[DICE_TABLES]] entry (DICE_ORACLE §2/§3) is WARN-only (optional,
                degrades gracefully): at most one per file; carrier is enabled
                (disable:false) so the Dice tab sees it; content parses as a JSON object
                with an integer schema (currently 2); every procedure has a slug id +
                >=1 valid step; each step is a pick (pool/inline array) xor a
                roll+outcomes; every `when` references an earlier step id in the same
                procedure; pool names resolve; any `mode` is recount/event and any
                `turns` duration (payload or procedure) is a positive int
              - any [[BODY_CYCLES]] entry (BODY_CYCLES §2/§3, schema 1) is WARN-only
                (optional, degrades gracefully): at most one per file; carrier is
                enabled (disable:false); content parses as a JSON object with
                schema 1 and no schema-2-only fields (concealed above all - a schema-1
                consumer injects it unconcealed, §5.2); cycles is an array; every
                cycle has a unique slug id, non-empty phases with a name and integer
                days >= 1 (one-line notes), and startDay an int in 1..cycle length
  presets     - prompts array and prompt_order present; every enabled prompt_order
                identifier resolves to a prompt; a high reasoning_effort with openai_max_tokens
                under 8192 is a WARN
  export set  - WORLD_FORGE_SYNC §2: if any manifest declares kind:"director", at least
                one exported card must carry a recognized director tag (directory runs only)
              - BODY_CYCLES §3.2 (WARN): every [[BODY_CYCLES]] cycle id matches an npc id
                in some [[NPC_MANIFEST]] in the set, or the Scene Tracker cannot join it
                to its roster (directory runs only)
              - WORLD_FORGE_SYNC §3.4 (WARN): no manifest alias is shared by two
                characters, {{user}} included, across every manifest checked
              - ages (check_people): FAIL when a character with intimate content has a
                stated age under 18, or a line saying they read / look / act younger than
                that (WARN when such a character is only named in someone else's intimate
                content); WARN when an NPC entry states no age (the opening "Name is
                thirty-four" or an Age field)
              - entry keys (check_people, WARN): a key on several characters' own entries
                loads all of them; an intimacy entry with topic words in `key`, or with
                no intimate context required by `keysecondary`, fires in ordinary scenes

Warnings (lines prefixed [WARN]) never change exit status; only failures do.

This script NEVER modifies files. It exists as a deterministic backstop for the
Compiler's pre-save guards (agent_roles/04_The_Compiler.md) and the manual checks in
Phase 5.5 - not as a replacement for either. Stdlib only; no dependencies.

Usage:
    python tools/validate_export.py <Export directory or single .json file>

Exit status: 0 = all checks passed, 1 = at least one failure, 2 = usage error.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

# NPC Memory Contract slug rule (section 4): lowercase, _-separated, no leading/trailing/double _.
SLUG_RE = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
NPC_MANIFEST_MARKER = "[[NPC_MANIFEST]]"
WORLD_CALENDAR_MARKER = "[[WORLD_CALENDAR]]"
DICE_TABLES_MARKER = "[[DICE_TABLES]]"
BODY_CYCLES_MARKER = "[[BODY_CYCLES]]"
# Fields BODY_CYCLES schema 2 (draft) adds. The pipeline emits schema 1 only until the
# consumer reads schema 2 (BODY_CYCLES status note, §5.2).
BODY_CYCLES_V2_TOP = ("shapes", "clocks")
BODY_CYCLES_V2_CYCLE = ("subject", "shape", "follows", "inject", "concealed")
BODY_CYCLES_V2_PHASE = ("during", "tags", "lead", "window")
# Inline revision markers belong only on the Drafts side; the Export side's sole
# revision marker is REVISED_FILES.md. A marker that reached a JSON string value
# leaked through the mini-Compiler (agent_roles/revise/04_The_Compiler_mini.md
# Foundational Rule 9) and would render verbatim into the SillyTavern prompt.
REVISION_MARKER_RE = re.compile(r"<!--\s*(?:REVISED|CREATED) IN R.*?-->")

MOJIBAKE_MARKERS = ("â€", "Ã©", "Ã¨", "Ã±", "Â ")
FORBIDDEN_ENTRY_FIELDS = (
    "case_sensitive", "match_whole_words", "use_regex",
    "characterFilterNames", "characterFilterExclude",
)
STYLE_OVERRIDE_KEYS = {
    "perspective_override", "tense_override", "narration_marker_override",
    "dialogue_marker_override", "emphasis_marker_override", "directives",
    "override_rationale",
}

# Manifest lorebook.kind enum (NPC Memory Contract / WORLD_FORGE_SYNC §2).
LOREBOOK_KIND_ENUM = {"npc", "arc", "world", "group", "director"}

# WORLD_FORGE_SYNC.md §2: the recognized Director / NPC-host card tag set, matched
# case/accent-insensitively with hyphens, underscores, and spaces all equivalent.
# Normalizing collapses "world-director"/"world director" and
# "npc-controller"/"npc controller" to one form each.
DIRECTOR_TAG_NAMES = {"director", "npc", "world director", "npc controller"}

# Honorifics are not a "first name" for the WORLD_FORGE_SYNC §3 bare-first-name check.
HONORIFICS = {
    "mr", "mrs", "ms", "miss", "mx", "dr", "prof", "professor", "sir",
    "madam", "madame", "lady", "lord", "st", "fr", "rev", "capt", "captain",
    "col", "gen", "sgt", "lt", "maj",
}


def normalize_tag(value):
    """Lowercase, strip accents, and collapse -/_/whitespace to single spaces."""
    if not isinstance(value, str):
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"[\s\-_]+", " ", stripped).strip().lower()


def alias_token(value):
    """Lowercase a name/alias and trim surrounding punctuation for comparison."""
    if not isinstance(value, str):
        return ""
    return value.strip().strip(".,'\"").lower()


def bare_first_name(display_name):
    """The first non-honorific token of a multi-word display name, else None."""
    tokens = [t for t in str(display_name or "").split() if alias_token(t) not in HONORIFICS]
    return tokens[0] if len(tokens) > 1 else None


def collect_names(payload, characters):
    """Add a manifest's characters to {id: {"names": set, "required": set}}.

    Names are compared the way the consumer does (trimmed, lowercased). "required"
    holds the ones a character must keep even when shared: its displayName and bare
    first name (WORLD_FORGE_SYNC §3.3). {{user}} is collected as one more character.
    """
    def key(value):
        return value.strip().lower() if isinstance(value, str) else ""

    def add(cid, display_name, aliases):
        entry = characters.setdefault(cid, {"names": set(), "required": set()})
        first = bare_first_name(display_name)
        entry["required"] |= {key(display_name), alias_token(first)} - {""}
        aliases = aliases if isinstance(aliases, list) else []
        entry["names"] |= {key(n) for n in [display_name, *aliases]} - {""}

    npcs = payload.get("npcs")
    for npc in npcs if isinstance(npcs, list) else []:
        if isinstance(npc, dict) and isinstance(npc.get("id"), str):
            add(npc["id"], npc.get("displayName"), npc.get("aliases"))
    personas = payload.get("personas")
    user = personas.get("user") if isinstance(personas, dict) else None
    if isinstance(user, dict):
        add("{{user}}", user.get("name"), user.get("aliases"))


def shared_alias_warnings(characters):
    """One message per name that several characters carry (WORLD_FORGE_SYNC §3.4)."""
    owners = {}
    for cid, entry in characters.items():
        for name in entry["names"]:
            owners.setdefault(name, []).append(cid)
    messages = []
    for name, ids in sorted(owners.items()):
        if len(ids) < 2:
            continue
        removable = sorted(i for i in ids if name not in characters[i]["required"])
        if removable:
            messages.append(f"[[NPC_MANIFEST]] alias {name!r} is shared by {sorted(ids)}; it identifies "
                            f"nobody, so remove it from the aliases of {removable} "
                            "(WORLD_FORGE_SYNC §3.4)")
        else:
            messages.append(f"[[NPC_MANIFEST]] {sorted(ids)} share the name {name!r}; memory cannot tell "
                            "them apart by it, so consider renaming one (WORLD_FORGE_SYNC §3.4)")
    return messages


def begins_with_original(text):
    """The field must start with {{original}} on its own line."""
    if not isinstance(text, str):
        return False
    lines = text.splitlines()
    return bool(lines) and lines[0].strip() == "{{original}}"


def check_card(data, fail, info=None):
    card = data.get("data", {})
    if info is not None:
        tags = card.get("tags") or data.get("tags") or []
        if any(normalize_tag(t) in DIRECTOR_TAG_NAMES for t in tags):
            info["director_card_tag"] = True
    for field in ("system_prompt", "post_history_instructions"):
        value = card.get(field, "")
        if not begins_with_original(value):
            fail(f"card {field} does not begin with {{{{original}}}} on its own line")
    extensions = card.get("extensions", {})
    depth_prompt = extensions.get("depth_prompt")
    if not isinstance(depth_prompt, dict) or "prompt" not in depth_prompt:
        fail("data.extensions.depth_prompt missing or malformed (mandatory structure; prompt may be empty)")
    world_forge = extensions.get("world_forge")
    if not isinstance(world_forge, dict) or "style_override" not in world_forge:
        fail("data.extensions.world_forge.style_override missing (must be null or a 7-key object)")
    else:
        override = world_forge["style_override"]
        if override is not None:
            if not isinstance(override, dict) or set(override.keys()) != STYLE_OVERRIDE_KEYS:
                fail("style_override is populated but does not have exactly the 7 required keys")
    if info is not None:
        card = data.get("data") if isinstance(data.get("data"), dict) else {}
        for field in ("scenario", "first_mes"):
            for days in stated_horizons(card.get(field)):
                info.setdefault("horizons", {}).setdefault(days, f"card {card.get('name')} ({field})")
        info.setdefault("people", {"npc": [], "intimacy": [], "other": []})["other"].append(
            (str(card.get("name") or ""),
             {"comment": f"card {card.get('name')}", "content": card.get("description")}))


def check_manifest(entry, valid_uids, fail):
    """Validate an [[NPC_MANIFEST]] carrier and its JSON payload (NPC Memory Contract).

    valid_uids is the set of uids present in this lorebook file; facet/scene uids
    must resolve against it (each manifest is a per-file carrier whose uids are
    file-local).
    """
    if entry.get("disable") is not True:
        fail("[[NPC_MANIFEST]] carrier must have disable: true (it must never reach the prompt)")
    if entry.get("key") not in (None, []):
        fail("[[NPC_MANIFEST]] carrier should have key: [] (it never activates)")
    content = entry.get("content")
    try:
        payload = json.loads(content) if isinstance(content, str) else None
    except json.JSONDecodeError as exc:
        fail(f"[[NPC_MANIFEST]] content is not valid JSON: {exc}")
        return
    if not isinstance(payload, dict):
        fail("[[NPC_MANIFEST]] content must be a single JSON object")
        return
    if not isinstance(payload.get("schema"), int):
        fail("[[NPC_MANIFEST]] payload missing integer 'schema'")
    lorebook = payload.get("lorebook")
    kind = lorebook.get("kind") if isinstance(lorebook, dict) else None
    if kind is not None and kind not in LOREBOOK_KIND_ENUM:
        fail(f"[[NPC_MANIFEST]] lorebook.kind {kind!r} not in "
             f"{sorted(LOREBOOK_KIND_ENUM)} (NPC Memory Contract / WORLD_FORGE_SYNC §2)")
    seen_ids = set()
    for i, npc in enumerate(payload.get("npcs") or []):
        if not isinstance(npc, dict):
            fail(f"[[NPC_MANIFEST]] npcs[{i}] is not an object")
            continue
        nid = npc.get("id")
        if not isinstance(nid, str) or not SLUG_RE.match(nid):
            fail(f"[[NPC_MANIFEST]] npc id {nid!r} is not a valid slug (lowercase, _-separated)")
        elif nid in seen_ids:
            fail(f"[[NPC_MANIFEST]] duplicate npc id {nid!r} - two characters collide on one "
                 "memory key; canonical names must disambiguate")
        else:
            seen_ids.add(nid)
        display_name = npc.get("displayName")
        if not display_name:
            fail(f"[[NPC_MANIFEST]] npc {nid!r} missing displayName")
        else:
            # WORLD_FORGE_SYNC.md §3: a multi-word npc's aliases MUST include the bare
            # first name, or the Scene Tracker round-trip slugifies "Anna" to a
            # different id than "anna_larsson" and the NPC's memory silently splits.
            first = bare_first_name(display_name)
            if first is not None:
                alias_tokens = {alias_token(a) for a in (npc.get("aliases") or [])}
                if alias_token(first) not in alias_tokens:
                    fail(f"[[NPC_MANIFEST]] npc {nid!r} aliases must include the bare first "
                         f"name {first!r} of {display_name!r} (WORLD_FORGE_SYNC §3 - the "
                         "Scene Tracker resolves prose first names to ids via aliases)")
        facets = npc.get("facets")
        if isinstance(facets, dict):
            for fkey, fuid in facets.items():
                if fuid not in valid_uids:
                    fail(f"[[NPC_MANIFEST]] npc {nid!r} facet {fkey!r} -> uid {fuid!r} "
                         "not found in this lorebook")
    for i, scene in enumerate(payload.get("scenes") or []):
        if not isinstance(scene, dict):
            fail(f"[[NPC_MANIFEST]] scenes[{i}] is not an object")
            continue
        sid = scene.get("id")
        if not isinstance(sid, str) or not SLUG_RE.match(sid):
            fail(f"[[NPC_MANIFEST]] scene id {sid!r} is not a valid slug")
        suid = scene.get("uid")
        if suid is not None and suid not in valid_uids:
            fail(f"[[NPC_MANIFEST]] scene {sid!r} -> uid {suid!r} not found in this lorebook")
    return kind


def check_world_calendar(entry, warn):
    """Validate a [[WORLD_CALENDAR]] carrier (WORLD_FORGE_SYNC §5) — WARN-only.

    The seam is optional and the Scene Tracker no-ops on anything malformed, so
    nothing here is fatal; these warnings catch producer mistakes that would make
    the date seed silently do nothing.
    """
    # Unlike [[NPC_MANIFEST]] (disable:true), the calendar carrier is read from
    # getSortedEntries() with an explicit !disable filter, so a disabled entry is
    # silently skipped and the world seeds nothing.
    if entry.get("disable") is True:
        warn("[[WORLD_CALENDAR]] carrier has disable:true; the Scene Tracker reads it with a "
             "!disable filter and will skip it (WORLD_FORGE_SYNC §5.2) - emit it enabled with "
             "key:[] and constant:false so it stays inert but visible")
    content = entry.get("content")
    try:
        payload = json.loads(content) if isinstance(content, str) else None
    except json.JSONDecodeError as exc:
        warn(f"[[WORLD_CALENDAR]] content is not valid JSON: {exc}")
        return
    if not isinstance(payload, dict):
        warn("[[WORLD_CALENDAR]] content must be a single JSON object")
        return
    schema = payload.get("schema")
    if schema is not None and not isinstance(schema, int):
        warn(f"[[WORLD_CALENDAR]] 'schema' should be an integer, got {schema!r}")
    wd = payload.get("weekdayOfDay1")
    if wd is not None and not (isinstance(wd, int) and 0 <= wd <= 6):
        warn(f"[[WORLD_CALENDAR]] 'weekdayOfDay1' should be an integer 0-6 (0=Sun), got {wd!r}")
    for which in ("start", "end"):
        node = payload.get(which)
        # `end` may legitimately be null or "infinite" (open-ended); `start` may be absent.
        if node is None or (which == "end" and node == "infinite"):
            continue
        if not isinstance(node, dict):
            suffix = ' (or null / "infinite")' if which == "end" else ""
            warn(f"[[WORLD_CALENDAR]] '{which}' should be an object {{month, year}}{suffix}, "
                 f"got {node!r}")
            continue
        month = node.get("month")
        if not (isinstance(month, int) and 0 <= month <= 11):
            warn(f"[[WORLD_CALENDAR]] '{which}.month' should be a 0-indexed integer 0-11 "
                 f"(0=January, 11=December), got {month!r}")


def calendar_days(payload):
    """Days from the 1st of `start` to the last day of `end`, or None when open-ended or malformed."""
    nodes = [payload.get("start"), payload.get("end")] if isinstance(payload, dict) else []
    if len(nodes) != 2 or not all(
            isinstance(n, dict) and _is_int(n.get("month")) and 0 <= n["month"] <= 11
            and _is_int(n.get("year")) for n in nodes):
        return None
    start, end = ((n["year"], n["month"]) for n in nodes)
    days = 0
    while start <= end and days < 100000:
        year, month = start
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        days += 29 if month == 1 and leap else (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[month]
        start = (year + month // 11, (month + 1) % 12)
    return days


def stated_horizons(text):
    """Story lengths in days a text states: "thirty-one days until", "Day 1 of 31"."""
    found = set()
    for match in HORIZON_RE.finditer(str(text or "")):
        token = next(g for g in match.groups() if g).lower()
        found.add(int(token) if token.isdigit() else NUMBER_WORDS[token])
    return found


def check_horizon(info, warn):
    """WORLD_FORGE_SYNC §5.3: the calendar's length against the length the world states."""
    for days in info.get("calendar_days", []):
        if days == 0:
            warn("[[WORLD_CALENDAR]] ends before it starts (WORLD_FORGE_SYNC §5.3)")
            continue
        # Off by one is only a matter of counting the last day. A calendar runs to the end
        # of its month, so only a surplus of a whole month points to the wrong `end`.
        stated = info.get("horizons", {})
        if any(abs(days - n) <= 1 for n in stated):
            continue
        for n, label in sorted(stated.items()):
            if days < n or days - n >= 28:
                warn(f"[[WORLD_CALENDAR]] runs {days} days, but {label} says {n}; `end` is the last "
                     "month played, not the month of a reset on the 1st (WORLD_FORGE_SYNC §5.3)")


def some(labels, sep=", "):
    return sep.join(labels[:3]) + (f" (+{len(labels) - 3} more)" if len(labels) > 3 else "")


def waits_for_other(facet, secondary):
    """True for a cast pair entry, "NPC — A (Relationship to B)": a secondary key names B."""
    match = re.match(r"relationship to\s+(.+)$", facet or "", re.I)
    if not match:
        return False
    other = set(normalize_tag(match.group(1)).split()) - {"the", "a", "of", "and"}
    return any(other & set(normalize_tag(k).split()) for k in secondary)


# "Anna Johansson — Backstory" waits for a past word by design (Architect §7.B2).
BACKSTORY_RE = re.compile(r"^(?!NPC\b).+ — Backstory$", re.I)


def check_secondary_keys(entries, warn):
    """WARN on secondary keys that keep an entry from ever loading.

    SillyTavern needs a `key` match and a `keysecondary` match, both as literal text.
    """
    labels, gated, others = [], [], []
    for entry in entries.values():
        if (not isinstance(entry, dict) or entry.get("disable") or entry.get("constant")
                or not entry.get("selective") or entry.get("selectiveLogic") not in (0, 3)):
            continue
        name = str(entry.get("comment") or entry.get("uid"))
        secondary = _keys(entry, "keysecondary")
        if not secondary:
            continue
        npc = NPC_COMMENT_RE.match(name)
        if STANDING_ENTRY_RE.match(name) or (npc and not (npc.group(2) or "").lower().startswith("relationship")):
            gated.append(name)
            continue
        if npc and entry["selectiveLogic"] == 0 and waits_for_other(npc.group(2), secondary):
            continue
        # "the register", "mommy (in-scene)": a theme or a note, not something chat contains.
        unusable = [k for k in secondary if k.startswith("the ") or re.search(r"[()\[\]]", k)]
        # With AND ANY one usable key is enough; half of them being labels is still a sign
        # that the list was written as themes.
        if unusable and (entry["selectiveLogic"] == 3 or 2 * len(unusable) >= len(secondary)):
            labels.append(f"{name} ({', '.join(unusable)})")
        elif not (NPC_INTIMACY_RE.match(name) or PROFILE_RE.match(name) or INTIMATE_NAME_RE.search(name)
                  or (BACKSTORY_RE.match(name) and entry["selectiveLogic"] == 0)):
            others.append(name)
    rule = "(Architect, secondary-key rule)"
    if gated:
        warn(f"standing or NPC entries with a second condition in `keysecondary`: {some(gated)}; they stay "
             f"out of scenes that need them - empty `keysecondary` {rule}")
    if labels:
        warn(f"`keysecondary` holds labels chat rarely contains word for word: {some(labels, '; ')}; the "
             f"entry needs one as well as a `key` - use words from play, or empty `keysecondary` {rule}")
    if others:
        warn(f"{len(others)} entries load only when chat has a `keysecondary` word as well as a `key`: "
             f"{some(others)}; empty `keysecondary` unless that is intended {rule}")


def check_scan_depth(entries, warn):
    """WARN on entries that would drop out mid-scene at SillyTavern's default scan depth."""
    short = []
    for entry in entries.values():
        if not isinstance(entry, dict) or entry.get("disable") or entry.get("constant"):
            continue
        name = str(entry.get("comment") or entry.get("uid"))
        if (NPC_COMMENT_RE.match(name) or PROFILE_RE.match(name) or INTIMATE_LABEL_RE.search(name)) \
                and entry.get("scanDepth") is None:
            short.append(name)
    if short:
        warn(f"{len(short)} NPC or intimacy entries have no `scanDepth`, so SillyTavern looks for their "
             f"keys in the last 2 messages unless the user raised the setting: {some(short)}; set 6 "
             "(Compiler, Scan depth)")


def check_recursion(entries, warn):
    """WARN on entries whose text can load others, or that others' text can load.

    SillyTavern scans the text of fired entries for more keys by default (global setting).
    """
    leaking, reachable = [], []
    for entry in entries.values():
        if not isinstance(entry, dict) or entry.get("disable"):
            continue
        name = str(entry.get("comment") or entry.get("uid"))
        npc = NPC_COMMENT_RE.match(name)
        pair = (npc and entry.get("selective") and entry.get("selectiveLogic") == 0
                and waits_for_other(npc.group(2), _keys(entry, "keysecondary")))
        isolated = pair or PROFILE_RE.match(name) or INTIMATE_LABEL_RE.search(name)
        if (entry.get("constant") or isolated) and not entry.get("preventRecursion"):
            leaking.append(name)
        # A constant entry is always loaded, so nothing is gained by shielding it.
        if isolated and not entry.get("constant") and not entry.get("excludeRecursion"):
            reachable.append(name)
    rule = "(Compiler, Recursion flags)"
    if leaking:
        warn(f"{len(leaking)} always-on, intimacy or cast pair entries can load other entries through "
             f"their own text: {some(leaking)}; set preventRecursion true {rule}")
    if reachable:
        warn(f"{len(reachable)} intimacy or cast pair entries can be loaded by another entry's text "
             f"instead of chat: {some(reachable)}; set excludeRecursion true {rule}")


def _check_dice_turns(turns, where, warn):
    """WARN if a DICE_ORACLE 'turns' duration (§3.6) is present but not a positive int.

    Optional at both payload and procedure level; omitted => 1. The consumer clamps
    a bad value rather than erroring, so this only flags a likely producer mistake.
    """
    if turns is None:
        return
    if not isinstance(turns, int) or isinstance(turns, bool) or turns < 1:
        warn(f"[[DICE_TABLES]] {where} 'turns' should be an integer >= 1, got "
             f"{turns!r} (DICE_ORACLE §3.6; omitted => 1)")


def check_dice_tables(entry, warn):
    """Validate a [[DICE_TABLES]] carrier (DICE_ORACLE §2/§3, schema 2) - WARN-only.

    The dice oracle is optional and the Scene Tracker's Dice tab no-ops on
    anything malformed (falling back to its built-in demo tables), so nothing
    here is fatal; these warnings catch producer mistakes that would make the
    world silently provide no tables or drop procedures/steps.
    """
    # Like [[WORLD_CALENDAR]] (and unlike [[NPC_MANIFEST]]), the carrier is read
    # from getSortedEntries() with an explicit !disable filter, so a disabled
    # entry is silently skipped and the world provides no tables.
    if entry.get("disable") is True:
        warn("[[DICE_TABLES]] carrier has disable:true; the Dice tab reads it with a "
             "!disable filter and will skip it (DICE_ORACLE §2) - emit it enabled with "
             "key:[] and constant:false so it stays inert but visible")
    content = entry.get("content")
    try:
        payload = json.loads(content) if isinstance(content, str) else None
    except json.JSONDecodeError as exc:
        warn(f"[[DICE_TABLES]] content is not valid JSON: {exc}")
        return
    if not isinstance(payload, dict):
        warn("[[DICE_TABLES]] content must be a single JSON object")
        return
    schema = payload.get("schema")
    if not isinstance(schema, int):
        warn(f"[[DICE_TABLES]] payload should have an integer 'schema', got {schema!r}")

    # Payload-level 'turns' (DICE_ORACLE §3.6): optional positive int, default 1.
    _check_dice_turns(payload.get("turns"), "payload", warn)

    # Pools: map of name -> non-empty array of strings.
    pools = payload.get("pools", {})
    pool_names = set()
    if pools in (None, {}):
        pass
    elif not isinstance(pools, dict):
        warn(f"[[DICE_TABLES]] 'pools' should be an object of name -> string[], got {pools!r}")
    else:
        for name, arr in pools.items():
            if not (isinstance(arr, list) and any(isinstance(v, str) and v.strip() for v in arr)):
                warn(f"[[DICE_TABLES]] pool {name!r} should be a non-empty array of strings")
            else:
                pool_names.add(name)

    procedures = payload.get("procedures")
    if not isinstance(procedures, list) or not procedures:
        warn("[[DICE_TABLES]] payload should have a non-empty 'procedures' array "
             "(a payload with no valid procedures reads as absent - DICE_ORACLE §5)")
        return

    for i, proc in enumerate(procedures):
        if not isinstance(proc, dict):
            warn(f"[[DICE_TABLES]] procedures[{i}] is not an object")
            continue
        pid = proc.get("id")
        if not (isinstance(pid, str) and SLUG_RE.match(pid)):
            warn(f"[[DICE_TABLES]] procedure[{i}] id {pid!r} is not a valid slug "
                 "(lowercase, _-separated)")
        # 'mode' (DICE_ORACLE §3.7): optional; recount (default) | event. Any other
        # value degrades to recount consumer-side, so this is a producer-hint WARN.
        mode = proc.get("mode")
        if mode is not None and mode not in ("recount", "event"):
            warn(f"[[DICE_TABLES]] procedure {pid!r} has mode {mode!r}; expected "
                 "'recount' or 'event' (any other value degrades to 'recount' - "
                 "DICE_ORACLE §3.7)")
        # Per-procedure 'turns' (DICE_ORACLE §3.6): optional positive int, overrides payload.
        _check_dice_turns(proc.get("turns"), f"procedure {pid!r}", warn)
        steps = proc.get("steps")
        if not isinstance(steps, list) or not steps:
            warn(f"[[DICE_TABLES]] procedure {pid!r} has no 'steps' array "
                 "(a procedure with no valid steps is dropped - DICE_ORACLE §3.1)")
            continue
        seen_step_ids = set()
        for j, step in enumerate(steps):
            if not isinstance(step, dict):
                warn(f"[[DICE_TABLES]] procedure {pid!r} step[{j}] is not an object")
                continue
            sid = step.get("id")
            if not isinstance(sid, str) or not sid:
                warn(f"[[DICE_TABLES]] procedure {pid!r} step[{j}] missing string 'id'")
            # A step is a pick XOR a roll (DICE_ORACLE §3.2).
            is_pick = isinstance(step.get("pick"), (str, list))
            is_roll = "roll" in step and isinstance(step.get("outcomes"), dict)
            if is_pick == is_roll:
                warn(f"[[DICE_TABLES]] procedure {pid!r} step {sid!r} must be exactly one of "
                     "a `pick` (pool name / inline array) or a `roll` with `outcomes`")
            # pick -> a named pool must resolve (an inline array is self-contained).
            if isinstance(step.get("pick"), str) and step["pick"] not in pool_names:
                warn(f"[[DICE_TABLES]] procedure {pid!r} step {sid!r} picks unknown/empty "
                     f"pool {step['pick']!r}")
            # `when` may only reference an EARLIER step in the same procedure.
            when = step.get("when")
            if when is not None:
                if not isinstance(when, dict):
                    warn(f"[[DICE_TABLES]] procedure {pid!r} step {sid!r} 'when' should be an object")
                else:
                    for ref in when:
                        if ref not in seen_step_ids:
                            warn(f"[[DICE_TABLES]] procedure {pid!r} step {sid!r} 'when' references "
                                 f"{ref!r}, which is not an earlier step in this procedure "
                                 "(DICE_ORACLE §3.3)")
            if isinstance(sid, str) and sid:
                seen_step_ids.add(sid)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def check_body_cycles(entry, warn, info=None):
    """Validate a [[BODY_CYCLES]] carrier (BODY_CYCLES §2/§3, schema 1) - WARN-only.

    Cycles are optional and the Scene Tracker drops anything malformed with a
    console warning, so nothing here is fatal; these warnings catch producer
    mistakes that would make a cycle silently seed nothing, seed wrongly, or (for
    schema-2 fields) be read by a schema-1 consumer in a way the contract calls
    unsafe. Cycle ids are collected into info for the export-set manifest join.
    """
    # Same enabled-but-inert convention as [[WORLD_CALENDAR]] / [[DICE_TABLES]].
    if entry.get("disable") is True:
        warn("[[BODY_CYCLES]] carrier has disable:true; the Scene Tracker reads it with a "
             "!disable filter and will skip it (BODY_CYCLES §2) - emit it enabled with "
             "key:[] and constant:false so it stays inert but visible")
    if entry.get("key") not in (None, []) or entry.get("constant") is True:
        warn("[[BODY_CYCLES]] carrier should be inert (key:[] and constant:false) so it never "
             "reaches the prompt (BODY_CYCLES §2)")
    content = entry.get("content")
    try:
        payload = json.loads(content) if isinstance(content, str) else None
    except json.JSONDecodeError as exc:
        warn(f"[[BODY_CYCLES]] content is not valid JSON: {exc}")
        return
    if not isinstance(payload, dict):
        warn("[[BODY_CYCLES]] content must be a single JSON object")
        return
    schema = payload.get("schema")
    if schema != 1 or not _is_int(schema):
        warn(f"[[BODY_CYCLES]] 'schema' should be the integer 1, got {schema!r} (schema 2 is a "
             "draft the Scene Tracker does not read yet - BODY_CYCLES status note)")
    for field in BODY_CYCLES_V2_TOP:
        if field in payload:
            warn(f"[[BODY_CYCLES]] payload carries schema-2 field {field!r}; emit schema-1 fields "
                 "only until the consumer implements schema 2 (BODY_CYCLES §5.2)")
    cycles = payload.get("cycles")
    if not isinstance(cycles, list):
        warn("[[BODY_CYCLES]] payload should have a 'cycles' array (BODY_CYCLES §3.1)")
        return
    if not cycles:
        warn("[[BODY_CYCLES]] 'cycles' is empty - identical to no carrier; drop the entry")
        return
    seen_ids = set()
    for i, cycle in enumerate(cycles):
        if not isinstance(cycle, dict):
            warn(f"[[BODY_CYCLES]] cycles[{i}] is not an object")
            continue
        cid = cycle.get("id")
        where = f"cycle {cid!r}" if isinstance(cid, str) else f"cycles[{i}]"
        if not (isinstance(cid, str) and SLUG_RE.match(cid)):
            warn(f"[[BODY_CYCLES]] {where} id is not a valid slug (MEMORY_CONTRACT §4 rule; "
                 "a cycle with no id is dropped)")
        elif cid in seen_ids:
            warn(f"[[BODY_CYCLES]] {where} appears twice - one cycle per character in schema 1 "
                 "(a second one's identity is unspecified, BODY_CYCLES §5.2)")
        else:
            seen_ids.add(cid)
            if info is not None:
                info.setdefault("cycle_ids", set()).add(cid)
        for field in BODY_CYCLES_V2_CYCLE:
            if field in cycle:
                extra = (" - a schema-1 consumer injects it with no concealment framing, the "
                         "one unsafe case" if field == "concealed" else "")
                warn(f"[[BODY_CYCLES]] {where} carries schema-2 field {field!r}{extra} "
                     "(BODY_CYCLES §5.2)")
        label = cycle.get("label")
        if label is not None and not (isinstance(label, str) and label.strip()):
            warn(f"[[BODY_CYCLES]] {where} 'label' should be a non-empty string or omitted")
        phases = cycle.get("phases")
        if not isinstance(phases, list) or not phases:
            warn(f"[[BODY_CYCLES]] {where} has no non-empty 'phases' array (the cycle is dropped)")
            continue
        length = 0
        valid_lengths = True
        for j, phase in enumerate(phases):
            if not isinstance(phase, dict):
                warn(f"[[BODY_CYCLES]] {where} phases[{j}] is not an object")
                valid_lengths = False
                continue
            pname = phase.get("name")
            if not (isinstance(pname, str) and pname.strip()):
                warn(f"[[BODY_CYCLES]] {where} phases[{j}] missing a non-empty 'name'")
            days = phase.get("days")
            if not (_is_int(days) and days >= 1):
                warn(f"[[BODY_CYCLES]] {where} phase {pname!r} 'days' should be an integer >= 1, "
                     f"got {days!r} (the cycle is dropped)")
                valid_lengths = False
            else:
                length += days
            note = phase.get("note")
            if note is not None:
                if not isinstance(note, str):
                    warn(f"[[BODY_CYCLES]] {where} phase {pname!r} 'note' should be a string")
                elif "\n" in note:
                    warn(f"[[BODY_CYCLES]] {where} phase {pname!r} note spans several lines; keep "
                         "it to one - it is injected every reply while the phase lasts (§3.3)")
            for field in BODY_CYCLES_V2_PHASE:
                if field in phase:
                    warn(f"[[BODY_CYCLES]] {where} phase {pname!r} carries schema-2 field "
                         f"{field!r} (BODY_CYCLES §5.2)")
        start = cycle.get("startDay")
        if start is not None:
            if not (_is_int(start) and start >= 1):
                warn(f"[[BODY_CYCLES]] {where} 'startDay' should be an integer >= 1, got "
                     f"{start!r} (the consumer falls back to 1)")
            elif valid_lengths and start > length:
                warn(f"[[BODY_CYCLES]] {where} 'startDay' {start} exceeds the cycle length "
                     f"{length}; the consumer wraps it, but the producer should resolve the "
                     "opening point within one cycle (§6)")


def check_lorebook(data, fail, info=None, warn=None):
    entries = data.get("entries")
    if not isinstance(entries, dict):
        fail("lorebook root has no entries dictionary")
        return
    if info is not None:
        collect_people(entries, info.setdefault("people", {"npc": [], "intimacy": [], "other": []}))
    valid_uids = {e.get("uid") for e in entries.values() if isinstance(e, dict)}
    seen_uids = {}
    manifests = []
    calendars = []
    dice_tables = []
    body_cycles = []
    groups = {}
    for key, entry in entries.items():
        label = entry.get("comment") or key
        position = entry.get("position")
        if not isinstance(position, int) or not 0 <= position <= 7:
            fail(f"entry '{label}': position {position!r} outside world_info_position enum 0-7")
        if position == 4 and not isinstance(entry.get("depth"), int):
            fail(f"entry '{label}': position 4 (atDepth) without an integer depth")
        uid = entry.get("uid")
        if uid in seen_uids:
            fail(f"entry '{label}': uid {uid!r} duplicates entry '{seen_uids[uid]}'")
        else:
            seen_uids[uid] = label
        if str(uid) != key:
            fail(f"entry '{label}': object key {key!r} != String(uid) {str(uid)!r} - "
                 "ST looks entries up via entries[uid]; this entry imports but never renders in the GUI")
        aliases = [field for field in FORBIDDEN_ENTRY_FIELDS if field in entry]
        if aliases:
            fail(f"entry '{label}': snake_case/legacy alias field(s) {aliases} - native World Info "
                 "uses camelCase (caseSensitive, matchWholeWords, scanDepth, useGroupScoring) "
                 "and the optional characterFilter object")
        if not entry.get("disable"):
            # ST splits `group` on commas; an entry can be in several groups.
            for name in {g.strip() for g in str(entry.get("group") or "").split(",")} - {""}:
                groups.setdefault(name, []).append(entry)
        comment = str(entry.get("comment") or "")
        if comment.startswith(NPC_MANIFEST_MARKER):
            manifests.append(entry)
        if WORLD_CALENDAR_MARKER in comment:
            calendars.append(entry)
        elif info is not None and entry.get("constant") and not entry.get("disable"):
            for days in stated_horizons(entry.get("content")):
                info.setdefault("horizons", {}).setdefault(days, f"entry '{label}'")
        if DICE_TABLES_MARKER in comment:
            dice_tables.append(entry)
        if BODY_CYCLES_MARKER in comment:
            body_cycles.append(entry)
    if len(manifests) > 1:
        fail(f"{len(manifests)} [[NPC_MANIFEST]] entries in one lorebook - the contract allows at most one")
    for entry in manifests:
        kind = check_manifest(entry, valid_uids, fail)
        if info is not None and kind == "director":
            info["director_manifest"] = True
        if info is not None:
            # Collect npc ids for the BODY_CYCLES export-set join (best effort; the
            # manifest's own failures are reported by check_manifest above).
            try:
                payload = json.loads(entry.get("content") or "")
            except (json.JSONDecodeError, TypeError):
                payload = None
            if isinstance(payload, dict):
                collect_names(payload, info.setdefault("characters", {}))
                for npc in payload.get("npcs") or []:
                    if isinstance(npc, dict) and isinstance(npc.get("id"), str):
                        info.setdefault("npc_ids", set()).add(npc["id"])
    # The per-lorebook toggle in the SillyTavern fork switches the competition off.
    if not data.get("disable_inclusion_group_competition"):
        for name, members in groups.items():
            if len(members) < 2:
                continue
            shared = (f"{len(members)} enabled entries share group '{name}' - SillyTavern keeps only "
                      "one of them per turn")
            constants = [str(e.get("comment") or e.get("uid")) for e in members if e.get("constant")]
            if constants:
                fail(f"{shared}, so always-on entries get dropped ({', '.join(constants)}); "
                     "set group to \"\"")
            elif warn is not None:
                warn(f"{shared}; set group to \"\" unless they are meant to be one-of-many")
    if warn is not None:
        if len(calendars) > 1:
            warn(f"{len(calendars)} [[WORLD_CALENDAR]] entries in one lorebook - the Scene Tracker "
                 "uses the first and ignores the rest (WORLD_FORGE_SYNC §5.2)")
        for entry in calendars:
            check_world_calendar(entry, warn)
        if info is not None and calendars:
            try:
                days = calendar_days(json.loads(calendars[0].get("content") or ""))
            except (json.JSONDecodeError, TypeError):
                days = None
            if days is not None:
                info.setdefault("calendar_days", []).append(days)
        check_secondary_keys(entries, warn)
        check_scan_depth(entries, warn)
        check_recursion(entries, warn)
        if len(dice_tables) > 1:
            warn(f"{len(dice_tables)} [[DICE_TABLES]] entries in one lorebook - the Dice tab "
                 "uses the first and ignores the rest (DICE_ORACLE §2)")
        for entry in dice_tables:
            check_dice_tables(entry, warn)
        if len(body_cycles) > 1:
            warn(f"{len(body_cycles)} [[BODY_CYCLES]] entries in one lorebook - the contract allows "
                 "at most one; put every cycle in a single payload (BODY_CYCLES §2)")
        for entry in body_cycles:
            check_body_cycles(entry, warn, info)


def check_preset(data, fail, warn=None):
    prompts = data.get("prompts")
    order = data.get("prompt_order")
    if not isinstance(prompts, list) or not prompts:
        fail("preset has no prompts array")
        return
    if not isinstance(order, list) or not order:
        fail("preset has no prompt_order array")
        return
    known = {p.get("identifier") for p in prompts if isinstance(p, dict)}
    for character in order:
        for item in character.get("order", []):
            identifier = item.get("identifier")
            if item.get("enabled") and identifier not in known:
                fail(f"prompt_order references enabled identifier '{identifier}' with no matching prompt")
    limit = data.get("openai_max_tokens")
    effort = data.get("reasoning_effort")
    if warn is not None and _is_int(limit) and limit < 8192 and effort in ("high", "max"):
        warn(f"openai_max_tokens is {limit} with reasoning_effort {effort!r}; thinking counts against "
             "that limit, so replies come back empty or cut off - use 8192 or more")


def classify(data):
    if isinstance(data, dict):
        if str(data.get("spec", "")).startswith("chara_card"):
            return "card"
        if "entries" in data:
            return "lorebook"
        if "prompts" in data and "prompt_order" in data:
            return "preset"
    return "other"


def validate_file(path, info=None):
    failures = []
    warnings = []
    fail = failures.append
    warn = warnings.append

    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        fail(f"not valid UTF-8 ({exc}) - was this written through PowerShell?")
        return failures, warnings

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        fail(f"JSON parse error: {exc}")
        return failures, warnings

    # Scan the decoded content, not the raw file: \u-escaped mojibake is still mojibake.
    unescaped = json.dumps(data, ensure_ascii=False)
    for marker in MOJIBAKE_MARKERS:
        if marker in unescaped:
            fail(f"mojibake marker {marker!r} found - em-dashes/curly quotes were corrupted by a re-encode")
            break

    leaked = REVISION_MARKER_RE.findall(unescaped)
    if leaked:
        sample = leaked[0] if len(leaked) == 1 else f"{leaked[0]} (+{len(leaked) - 1} more)"
        fail(f"inline revision marker leaked into a JSON value: {sample} - markers belong only in "
             "Drafts/; strip them (mini-Compiler Foundational Rule 9). They render into the prompt at runtime")

    kind = classify(data)
    if kind == "card":
        check_card(data, fail, info)
    elif kind == "lorebook":
        check_lorebook(data, fail, info, warn)
    elif kind == "preset":
        check_preset(data, fail, warn)
    return failures, warnings


# --- ages and entry keys -----------------------------------------------------------
# Comments are "NPC — Name" / "NPC — Name (Facet)", "NPC_INTIMACY — Name", and
# "[CHAR]_<ENTRY>" for the full profiles (agent_roles/06_The_Intimacy_Architect.md §6).
NPC_COMMENT_RE = re.compile(r"^NPC\s*[—–-]\s*([^(]+?)\s*(?:\((.*)\))?\s*$")
NPC_INTIMACY_RE = re.compile(r"^NPC_INTIMACY\s*[—–-]\s*([^(]+?)\s*(?:\(.*\))?\s*$")
PROFILE_RE = re.compile(
    r"^(.+?)_(?:INTIMACY_BASELINE|TRAUMA_MAP|BODY_REACTIONS|VULNERABILITY_SHAPE|VOICE_IN_INTIMACY|"
    r"HARD_LIMITS_AND_HARD_YESES|AFTERMATH|INTIMACY_RELATIONSHIP_DELTAS|SHAME_STRUCTURE|"
    r"INTIMATE_EMBODIMENT)$")

_ONES = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
_TEENS = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
          "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
NUMBER_WORDS = {w: i for i, w in enumerate(_ONES + _TEENS, start=1)}
for _i, _ten in enumerate(_TENS, start=2):
    NUMBER_WORDS[_ten] = _i * 10
    for _j, _one in enumerate(_ONES, start=1):
        NUMBER_WORDS[f"{_ten}-{_one}"] = _i * 10 + _j
_NUM = r"(\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")\b"
_NOT_AGE = (r"(?![.'’′]?\d|['’′\"])(?!-?\s*(?:foot|feet|inch|cm\b|centi|met(?:er|re)|minute|hour|day|week|month|second|"
            r"times?\b|percent|%|of\b|years?\b(?![\s-]+(?:old|of\s+age)\b)))")
# An age is trusted only where the pipeline puts it (an Age field, the opening "Name is
# thirty-four", an embodied baseline), so another person's age in the text is not taken.
POSITION_RATIONALE_RE = re.compile(r"^\W*Position Rationale\b[^\n]*\n+", re.I)
AGE_FIELD_RE = re.compile(r"\b(?:age|embodied baseline)\b[:*\s]*:[*\s]*" + _NUM + _NOT_AGE, re.I)
AGE_OPENING = (r"^\W*NAME\b[^.\n]{0,60}?(?:\b(?:is|was)|,|\(|—)\s*(?:an?\s+)?(?:about\s+|around\s+)?"
               + _NUM + _NOT_AGE
               # An age ends the phrase; "three to six weeks" and "two sisters" do not.
               + r"(?=\s*(?:[.,;:)—–-]|$|and\b|but\b|years?\b|now\b|when\b|in\b))")

_MINOR = (r"(?:1[0-7]|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)\b" + _NOT_AGE)
YOUTH_CUE_RE = re.compile(
    r"\b(?:read|look|sound|act|seem|appear|pass|behave)(?:s|es|ed|ing)?\s+(?:\w+\s+){0,3}?"
    r"(?:(?:younger\s+than|under|below)\s+(?:18|eighteen|" + _MINOR + r")"
    r"|(?:like|as|for|closer\s+to)\s+(?:an?\s+)?" + _MINOR + r")"
    r"|\b(?:read|look|sound|pass)(?:s|es|ed|ing)?\s+(?:like|as|for)\s+an?\s+"
    r"(?:teen\w*|child|kid|school-?(?:girl|boy)|little\s+(?:girl|boy)|"
    r"(?:\d|" + "|".join(_ONES) + r")-year-old)\b"
    r"|\b" + _MINOR + r"\s+in\s+(?:mind|body|spirit|manner)\b", re.I)

# Words ordinary scenes contain. In `key` any topic word is wrong; these also fail to
# gate anything in `keysecondary` (the keying rule in 06_The_Intimacy_Architect.md §6).
EVERYDAY_WORDS = {
    "after", "afterward", "body", "breath", "cleanup", "crack", "desire", "dialogue", "exposed",
    "freeze", "hide", "leaving", "limit", "panic", "refuse", "response", "shame", "skin", "sleep",
    "speech", "staying", "touch", "trigger", "voice", "vulnerable", "want", "words",
}
TOPIC_WORDS = EVERYDAY_WORDS | {
    "aftermath", "attraction", "dissociate", "drop guard", "intimacy", "intimate", "moan", "sex",
    "sexuality", "trauma", "unguarded",
}


# A story length, not any count of days: "31 days until midnight", "Day 1 of 31".
HORIZON_RE = re.compile(
    r"\b" + _NUM + r"\s+days\s+(?:until|till|before\s+(?:the|it|every)|left|remain(?:ing)?|to\s+go)\b"
    r"|\bday\s+(?:1|one)\s+of\s+" + _NUM, re.I)

# Rules and pressures that govern a kind of scene, or every scene.
STANDING_ENTRY_RE = re.compile(
    r"(?:WORLD_PULSE|INTIMATE_SCENE_TYPES|INTIMATE_HARD_RULES|EROTIC_LEXICON)(?![a-z])")
# Intimacy entries are meant to have a second condition; check_people looks at theirs.
INTIMATE_NAME_RE = re.compile(r"INTIMA(?:TE|CY)", re.I)
# Only the Intimacy Architect's own labels: "Anna — Intimacy and Trust" is ordinary lore.
INTIMATE_LABEL_RE = re.compile(r"INTIMA(?:TE|CY)_|_INTIMA(?:TE|CY)|EROTIC_LEXICON")


def stated_age(content, name):
    """The age an entry gives its own character, else None."""
    # Compiled entries may open with their Position Rationale line.
    text = POSITION_RATIONALE_RE.sub("", str(content or ""))
    first = re.escape(bare_first_name(name) or name)
    honorific = r"(?:\w+\.?\s+)?"
    match = (AGE_FIELD_RE.search(text)
             or re.search(AGE_OPENING.replace("NAME", honorific + first), text.strip(), re.I))
    if not match:
        return None
    token = match.group(1).lower()
    return int(token) if token.isdigit() else NUMBER_WORDS[token]


def collect_people(entries, people):
    """Sort a lorebook's enabled character entries into people["npc"] / people["intimacy"]."""
    for entry in entries.values():
        if not isinstance(entry, dict) or entry.get("disable"):
            continue
        comment = str(entry.get("comment") or "").strip()
        npc = NPC_COMMENT_RE.match(comment)
        if npc:
            if not (npc.group(2) or "").lower().startswith("relationship"):
                people["npc"].append((npc.group(1), entry))
            continue
        intimate = NPC_INTIMACY_RE.match(comment) or PROFILE_RE.match(comment)
        if intimate:
            people["intimacy"].append((intimate.group(1).replace("_", " "), entry))
            continue
        # "Name — Facet": the protagonist's own entries.
        other = re.match(r"^([^\[(]+?)\s+[—–]\s+(.+)$", comment)
        if other and not other.group(2).lower().startswith("relationship"):
            people["other"].append((other.group(1), entry))


def _keys(entry, field):
    keys = entry.get(field)
    return [k.strip().lower() for k in keys if isinstance(k, str)] if isinstance(keys, list) else []


def check_people(people, fail, warn):
    """Ages and trigger keys across every character entry seen."""
    npcs = {}
    for name, entry in people["npc"]:
        npcs.setdefault(name, []).append(entry)

    def same_person(name, other):
        a, b = set(normalize_tag(name).split()), set(normalize_tag(other).split())
        return a <= b or b <= a

    def full_name(name):
        """An intimacy prefix (ANNA) resolved to the one NPC it can mean, else itself."""
        wanted = normalize_tag(name)
        exact = [n for n in npcs if normalize_tag(n) == wanted]
        partial = [n for n in npcs if set(wanted.split()) <= set(normalize_tag(n).split())]
        found = exact or partial
        if len(found) != 1:
            return name
        # A card character with the same first name could own the profile instead.
        rivals = [n for n, _ in people["other"] if set(wanted.split()) <= set(normalize_tag(n).split())
                  and not same_person(n, found[0])]
        return name if rivals and not exact else found[0]

    intimate = {}
    for name, entry in people["intimacy"]:
        intimate.setdefault(full_name(name), []).append(entry)

    for name in sorted(set(intimate) - set(npcs)):
        maybe = [n for n in npcs if normalize_tag(name) and same_person(name, n)]
        if maybe:
            warn(f"intimacy entries for {name} could belong to {', '.join(maybe)} or to someone else of "
                 "that name, so ages were not checked against the NPC entry; use the full name in "
                 "the entry comments")

    for name, profile in sorted(intimate.items()):
        # Cards and the protagonist's lorebook, matched by name.
        others = [e for n, e in people["other"] if normalize_tag(n) and same_person(name, n)]
        for entry in npcs.get(name, []) + profile + others:
            label = entry.get("comment")
            age = stated_age(entry.get("content"), name)
            if age is not None and age < 18:
                fail(f"entry '{label}': {name} has intimate content and a stated age of {age}; "
                     "the character must be an adult or have no intimate content")
            cue = YOUTH_CUE_RE.search(str(entry.get("content") or ""))
            if cue:
                fail(f"entry '{label}': {name} has intimate content and is described as younger "
                     f"than eighteen ({cue.group(0)!r}); send it back to the Architect")

    # Someone can have intimate presence through another character's entry alone.
    profiles = [(n, str(e.get("content") or "")) for n, e in people["intimacy"]]
    for name, entries in sorted(npcs.items()):
        if name in intimate:
            continue
        first = bare_first_name(name) or name
        named_in = sorted({full_name(n) for n, text in profiles
                           if re.search(r"\b" + re.escape(first) + r"\b", text)})
        for entry in entries:
            cue = YOUTH_CUE_RE.search(str(entry.get("content") or ""))
            if cue and named_in:
                warn(f"entry '{entry.get('comment')}': {name} is described as younger than eighteen "
                     f"({cue.group(0)!r}) and is named in the intimate content of "
                     f"{', '.join(named_in)}; if they have any part in it, that is a hard fail "
                     "(Editor Step 4.9a)")

    ageless = sorted(n for n, es in npcs.items() if all(stated_age(e.get("content"), n) is None for e in es))
    if ageless:
        warn(f"NPC entries that state no age: {', '.join(ageless)}; the NPC entry is often the only "
             "one loaded, so the model guesses (Architect §7.E age rule)")

    owners = {}
    for name, entry in people["npc"]:
        for key in _keys(entry, "key"):
            owners.setdefault(key, set()).add(name)
    first_names = {alias_token(bare_first_name(n) or n) for n in npcs}
    for key, names in sorted(owners.items()):
        if len(names) > 1 and key not in first_names:
            warn(f"key {key!r} is on the entries of {', '.join(sorted(names))}, so it loads all of "
                 "them; remove it unless it means those characters at once (Architect §7)")

    topical, ungated, everyday = [], [], {}
    for name, entry in people["intimacy"]:
        if entry.get("constant"):
            continue
        label = str(entry.get("comment"))
        # A key is this character's name if their NPC entry uses it too, or it is part of
        # their name; without an NPC entry (a card character) only known topic words count.
        person = full_name(name)
        known = {k for e in npcs.get(person, []) for k in _keys(e, "key")}
        extra = {k for k in _keys(entry, "key") if k not in known
                 and not set(normalize_tag(k).split()) <= set(normalize_tag(person).split())}
        if extra if known else extra & TOPIC_WORDS:
            topical.append(label)
        secondary = _keys(entry, "keysecondary")
        if not secondary or not entry.get("selective") or entry.get("selectiveLogic") not in (0, 3):
            ungated.append(label)
        own = set(normalize_tag(person).split())
        for key in secondary:
            if key in EVERYDAY_WORDS or (key in first_names and key not in own):
                everyday.setdefault(key, []).append(label)

    rule = "(Intimacy Architect §6 keying rule)"
    if topical:
        warn(f"{len(topical)} intimacy entries have more than the character's names in `key`, "
             f"which fires them outside intimate scenes: {some(topical)}; keep only the character's names there {rule}")
    if ungated:
        warn(f"{len(ungated)} intimacy entries need no intimate context to fire: {some(ungated)}; "
             f"set selective, selectiveLogic 0 and context words in `keysecondary` {rule}")
    if everyday:
        warn(f"everyday words or other characters' names in intimacy `keysecondary`: "
             f"{', '.join(sorted(everyday))} {rule}")


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    target = Path(argv[1])
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(target.glob("*.json"))
    else:
        print(f"error: {target} is not a file or directory")
        return 2
    if not files:
        print(f"error: no .json files found in {target}")
        return 2

    # Cross-file facts collected while validating individual files, used for the
    # WORLD_FORGE_SYNC §2 export-set check below.
    info = {"director_manifest": False, "director_card_tag": False}

    total_failures = 0
    total_warnings = 0
    for path in files:
        failures, warnings = validate_file(path, info)
        status = "PASS" if not failures else "FAIL"
        print(f"[{status}] {path.name}")
        for message in failures:
            print(f"       - {message}")
        for message in warnings:
            print(f"       [WARN] {message}")
        total_failures += len(failures)
        total_warnings += len(warnings)

    # WORLD_FORGE_SYNC §2: a Director-role world (a lorebook manifest with
    # kind:"director") must ship a card carrying a recognized director tag, or the
    # group-chat router and Scene Tracker have no host to bind to. Only checkable
    # across a full export set, so skip it for single-file invocations.
    if target.is_dir() and info["director_manifest"] and not info["director_card_tag"]:
        msg = ("a manifest declares lorebook.kind:\"director\" but no exported card carries a "
               "recognized director tag (world-director / npc-controller / director / npc); the "
               "group-chat router and Scene Tracker classify the host card by tag alone "
               "(WORLD_FORGE_SYNC §2)")
        print(f"[FAIL] (export set)\n       - {msg}")
        total_failures += 1

    # WORLD_FORGE_SYNC §3.4: a name several characters share identifies nobody. Checked
    # over every manifest seen, since family members often live in separate lorebooks.
    shared = shared_alias_warnings(info.get("characters", {}))
    if shared:
        print("[WARN] (export set)")
        for message in shared:
            print(f"       [WARN] {message}")
        total_warnings += len(shared)

    # WORLD_FORGE_SYNC §5.3: the length is stated on the card or in another lorebook.
    horizon = []
    check_horizon(info, horizon.append)
    if horizon:
        print("[WARN] (export set)")
        for message in horizon:
            print(f"       [WARN] {message}")
        total_warnings += len(horizon)

    # Ages and entry keys. Profiles and NPC entries usually sit in separate lorebooks, so
    # this runs over everything seen rather than per file.
    people_failures, people_warnings = [], []
    check_people(info.get("people", {"npc": [], "intimacy": [], "other": []}),
                 people_failures.append, people_warnings.append)
    if people_failures or people_warnings:
        print(f"[{'FAIL' if people_failures else 'WARN'}] (characters)")
        for message in people_failures:
            print(f"       - {message}")
        for message in people_warnings:
            print(f"       [WARN] {message}")
        total_failures += len(people_failures)
        total_warnings += len(people_warnings)

    # BODY_CYCLES §3.2: the Scene Tracker resolves a cycle's slug id to its roster
    # through the NPC manifest, so a cycle id no manifest declares reaches nobody.
    # WARN-only (the seam degrades gracefully); directory runs only.
    if target.is_dir():
        orphans = sorted(info.get("cycle_ids", set()) - info.get("npc_ids", set()))
        if orphans:
            print("[WARN] (export set)\n       [WARN] [[BODY_CYCLES]] cycle id(s) "
                  f"{orphans} match no npc id in any [[NPC_MANIFEST]]; the Scene Tracker joins "
                  "a cycle to its roster through the manifest, so these reach nobody "
                  "(BODY_CYCLES §3.2 / §6)")
            total_warnings += len(orphans)

    print(f"\n{len(files)} file(s) checked, {total_failures} failure(s), {total_warnings} warning(s).")
    return 1 if total_failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except BrokenPipeError:
        # Output was piped into a reader that closed early (e.g. `| head`);
        # exit quietly like other Unix CLIs instead of dumping a traceback.
        sys.stderr.close()
        sys.exit(1)
