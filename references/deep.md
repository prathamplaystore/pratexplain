# Deep Mode: Subagent Briefs & Sizing

Read this file only when running **Deep** mode.

## 1. Parallel scan subagents
Read `_scan/inventory.md` first to see repo size and active layers (skip empty layers). Launch read-only scan subagents in parallel in one turn using a cheaper/faster model (`model: "haiku"` in Claude Code, `flash` in Antigravity; if rejected, retry without a model override). If this harness has no subagents, run the scan in this session writing `_scan/<layer>.md` and note it wasn't isolated.

- **Small repos (`<25` source files or `<3,000` LOC)**: launch **1** combined scan agent writing `_scan/repo.md` (avoids multi-agent startup overhead and file overlap).
- **Medium / large repos**: launch up to **4** parallel agents — `fe` (UI, routes, state, API clients), `be` (services, handlers, CLI, workers, hooks/middleware), `data` (DB, schema/migrations/models, stores, caches), `integrations` (external APIs/SDKs, env/config, deploy, auth, cron). Assign each agent an explicit, **disjoint** set of folders/files from `_scan/inventory.md` so no two agents read the same file.

Brief per agent (fill `<layer>`, `<repo>`, `<run_dir>`, `<assigned files/dirs>`):
> Read `<run_dir>/_scan/inventory.md` first — do not re-list the repo. Read-only scan of `<layer>` in `<repo>`, restricted to: `<assigned files/dirs>`. Use grep/glob first, then batch parallel file reads (4–6 files per turn; finish in ≤6 turns). Don't read files outside your assignment and don't modify any file except your output. Write max ~150 lines to `<run_dir>/_scan/<layer>.md`: components (name · role · file path), connections (from → to · protocol), data entities, status evidence (tests/logs/config), code-vs-doc mismatches/risks, unknowns marked `inferred`. End with **Top claims**: 10 most important facts, each with a file path. Reply with only a 10-line summary and the file path.

Keep only the 10-line summaries in the main session, never the full `_scan/*.md` contents.

## 2. Optional views
If an optional view in `references/modes.md` §4 fits this repo, ask the user (explaining what it shows *and* why it helps here) before launching the report writer. Record choices in `_scan/plan.md`.

## 3. Fresh report-writer subagent
Launch ONE fresh subagent (session's default model, no earlier chat) with paths to `<run_dir>`, `_scan/plan.md`, level/mode/depth, `references/views.md`, `references/fragments.md`, `references/pm-layer.md`, (`references/modes.md` if Plan/Delta/PRD/optional views apply), and `scripts/assemble.py`:

> Read only `_scan/*.md` and the listed `references/` files (batch reads in 1 turn) — never read `templates/*.html`. Spot-check the top 5 **Top claims** from each `_scan/<layer>.md` by opening the cited files in parallel in 1 turn; mark any that fail as `inferred` or drop them. List `parts/` first and write only missing parts (one part per Write call, ≤150 lines each, batching 5–8 independent parts in parallel per turn; keep diagrams tight — max 1–2 L3, 2–3 sequences). Follow all diagram, HTML-escaping and 🚫 rules in `references/views.md`, `references/fragments.md` and `references/pm-layer.md`. Run `python3 "<skill>/scripts/assemble.py" "<run_dir>"` (`python` on Windows). Reply with only: the report path, views made, and top 3 Questions to ask AI coder.

If it stops midway, launch another report writer with the same brief; it resumes from `parts/`.
