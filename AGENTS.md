# AGENTS.md — standing instructions for agentic tools

> Read this first. It applies to Kilo Code, Cline, and any other agentic IDE
> tool opening this workspace. It is deliberately short — it routes you to the right
> document for your session type instead of duplicating them.

---

## First: which kind of session is this?

### A. Running the pipeline (most sessions)

The user typed `/worldforge brainstorm`, `/worldforge start`, `/worldforge revise`,
`/worldforge resync-preset`, `/worldforge convert`, `/worldforge audition`,
`/worldforge postmortem`, or a `resume`/`skip`/`status` variant.

- **Open `workflows/world-forge.md` and follow it.** It is the **router** and the
  source of truth for what runs when: it dispatches build runs to four stage files
  (`world-forge-discovery.md` → `world-forge-drafting.md` → `world-forge-validation.md`
  → `world-forge-construction.md`). Load the router plus the *active* stage file only —
  never all of them. Revise runs live in `workflows/world-forge-revise.md`,
  convert runs in `workflows/world-forge-convert.md`, and preset resync / audition /
  post-mortem / post-launch routing in `workflows/world-forge-postlaunch.md`.
- **Kilo Code: run commands through `WorldForge-Orchestrator`.** The shipped
  `kilo.jsonc` makes it the workspace `default_agent`, so new sessions start on it; the
  user types `/worldforge …` to it. Its system prompt is the router, and
  its `permission` block lets it write only the ledger and dispatch only `WorldForge-*`
  agents. If you are Kilo's general-purpose **Code** agent and receive a `/worldforge`
  command, tell the user to switch to `WorldForge-Orchestrator` — if they want you to
  proceed anyway, follow the same dispatch rules below (you are not permission-restricted,
  so the rules are on you).
- **Interactive agents need a relay.** Dispatched agents cannot ask the user questions
  directly; their questions come back as their result. Relay them verbatim, never answer
  on the user's behalf, and pass the user's reply back verbatim to the same child session
  (router → DISPATCH PROTOCOL rule 5).
- **Kilo Code Subagent Delegation:** Whether you are the orchestrator or the Code agent, do not run the pipeline commands inline. Use your subagent delegation tool (the `task` tool) to route the command to the correct custom subagent:
  - `/worldforge brainstorm` or `/world-forge brainstorm` → Dispatch to `WorldForge-Brainstormer` (optional ideation upstream of Phase 0; writes informal `Brainstorm_Notes.md`, no World Seed)
  - `/worldforge start` or `/world-forge start` → Dispatch to `WorldForge-Interviewer`
  - `/worldforge revise` or `/world-forge revise` (with `--freeform`, `--target`, etc.) → Dispatch to `WorldForge-Reviser`
  - `/worldforge convert` or `/world-forge convert` → Dispatch to `WorldForge-Converter`
  - `/worldforge postmortem` or `/world-forge postmortem` → Dispatch to `WorldForge-PostMortem` (read-only play-log fault attribution; writes only its `Drafts/PostMortem_*` findings log and report, plus helper scripts in `_wf_scratch/`). `/worldforge postmortem --close <report>` dispatches the same agent to edit only the report's `## Status` block
  - `/worldforge apply-corrections` → Show the user the Prompt Engineer's corrections and ask which to apply, then dispatch `WorldForge-Architect` (or `WorldForge-IntimacyArchitect` for intimacy files) and after it `WorldForge-Compiler`; the `-mini` agents for a revision (`workflows/world-forge-construction.md` Phase 5.5). Never edit `Drafts/` or `Export/` yourself
  - `/worldforge resume phase[N]` → Dispatch to the custom agent defined for Phase N (e.g., `WorldForge-Editor` for Phase 3)
- **If a dispatch or model call fails, never do the phase's work inline.** Retry the
  dispatch; if it stays unavailable, set the Pipeline State Ledger `status` to `BLOCKED`,
  halt, and surface it to the user (router → DISPATCH PROTOCOL rule 1). An inline-produced
  phase has no agent spec, no Context Manifest, and no valid sign-off — treat its output
  as if the phase never ran.
- **If you are a dispatched phase agent, your spec names your output files.** Write
  exactly the paths in your spec's OUTPUT / sign-off section (round number filled in),
  even when the dispatch message suggests a different name: the spec wins. Your Kilo
  `permission` map allows only those paths. A denied write means you used a path your
  spec does not give you. Re-read your spec's output section and write to that path.
  Never probe with other names or test files. If the spec's own path is denied, stop and
  report it as a configuration bug (router → DISPATCH PROTOCOL rule 6 and its
  runtime-enforcement note).
- **Pipeline files are READ-ONLY at runtime:** everything under `agent_roles/`,
  `templates/`, `workflows/`, plus `Notes_On_functionality.md` and
  `Notes_Quick_Reference.md`. You write only to the world project's `Drafts/`, `Export/`,
  `World_Seed.md`, and report files. If you find yourself about to edit a pipeline file
  mid-run, stop and surface it to the user — an agent went off-script.
- **Load only what each phase needs.** Every agent spec begins with a
  `📂 CONTEXT MANIFEST` listing exactly what to load. Honor it. In particular, never load
  `Samples/`, `wiki/`, `CLAUDE.md`, `CHANGELOG.md`, or `tutorial.md` during a run — they
  are human-facing or maintenance material and only burn context.
- **For SillyTavern runtime questions** (position values, lorebook flags, token budget,
  prompt assembly order): consult `Notes_Quick_Reference.md` first. Open the full
  `Notes_On_functionality.md` only when the quick reference does not settle the question
  or the agent spec explicitly requires a section of it.

### B. Editing the pipeline itself (maintenance)

The user asked you to change agent specs, templates, workflows, or documentation.

- **Read `CLAUDE.md` completely before any edit.** It holds the load-bearing
  architectural principles, the cross-file consistency table (most pipeline files have
  paired files that must change together), and the editing protocol.
- Never edit pipeline files while a `/worldforge` run is in progress — the runtime agent
  is reading them.

---

## Hard invariants (one line each — full rationale in `CLAUDE.md`)

1. **Three-tier lorebook architecture.** Tier 1 world (position 0), Tier 2 character
   (position 1), Tier 3 arc/sandbox (modular). Every piece of content belongs to exactly
   one tier.
2. **The `{{original}}` mandate.** Every card's `system_prompt` and
   `post_history_instructions` begins with `{{original}}` on its own line. Engine rules
   live in the preset; character specifics live in cards/lorebooks. Never mix the two.
3. **Audit/apply separation.** Editor, Voice/Arc/Intimacy Auditors, and Prompt Engineer
   are read-only on the files they audit. Only the Architects write drafts; only the
   Compiler writes Export/ JSON (narrow preset-only exceptions documented in CLAUDE.md #3).
4. **Position values come from the table**, not from memory — `Notes_Quick_Reference.md`
   has the enum (0–7); `Notes_On_functionality.md` is the authority behind it.
5. **Every lorebook entry carries a `Position Rationale:`** — `DEFAULT` or a one-sentence
   justification.
6. **ARC_STATE / SANDBOX_STATE entries use the two-subsection structure** — descriptive
   situation + binding Tonal Mandate with imperative directives.
7. **Export JSON is written as UTF-8, never through PowerShell.** After Phase 4, the
   read-only check `python tools/validate_export.py <Export dir>` verifies parse validity,
   mojibake, `{{original}}` presence, and position enums. It never modifies files.
8. **A phase is complete only when its artifact is on disk.** A ledger row goes `COMPLETE`
   only after the phase's output file is read back and contains its sign-off anchor
   (router → DISPATCH PROTOCOL rule 2). At stage boundaries, the read-only check
   `python tools/validate_pipeline_state.py <project folder>` re-verifies the ledger's
   claims against the artifacts. It never modifies files.

---

## Context discipline (all models — not a hard window limit)

This pipeline was sized against 200K-context frontier models. Nominal windows vary
widely (DeepSeek 4 Pro: 1M; GLM 5: 200K; others differ) — do not treat any fixed number
as the constraint. The real constraint is that **effective recall and instruction
adherence degrade well before nominal limits on every current model**, and what degrades
first is exactly what this pipeline depends on: hard-fail rules mid-spec, position
tables, sign-off checklists. So:

- **Use per-phase custom agents** — strongly recommended on any model (clean window per
  phase + persona isolation so the Editor stays strict), and effectively mandatory on
  200K-and-below windows for large worlds, where inline runs genuinely overflow by
  Phase 3. See `wiki/Kilo-Code-Setup.md` §5.
- The shipped `.kilocodeignore` keeps `Samples/` and maintenance docs out of
  auto-included context. Do not remove entries from it to "be thorough."
- The `📂 CONTEXT MANIFEST` blocks exist primarily for you. When a manifest says "load on
  demand," that means *do not preload* — open the file at the step that needs it. A
  bigger window is headroom for the *world's* drafts and history, not an invitation to
  preload reference material the phase does not need.
