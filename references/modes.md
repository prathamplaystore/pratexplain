# Modes, PRD Comparison & Deep Optional Views

Read this file only when using **Plan mode**, **Delta mode**, a **planning doc (PRD/spec)** was found, or **Deep optional views** apply.

## 1. Plan mode (from a PRD / spec / idea)
- Read the doc instead of code (still check the repo if one is in scope to identify `existing` parts).
- Tag every component `new` or `existing`. In Mermaid flowcharts add `class nodeId new` (purple thick border) alongside its layer class (`:::be`).
- Add a **Decide before building** section listing architectural choices the PRD leaves open (sync vs async, DB choice, auth model, build vs buy).

## 2. Planned scope from a PRD (Explain and Delta; Light and Deep)
Check `_scan/inventory.md` for planning docs (`PRD*`, `*spec*`, `*roadmap*`, `docs/`, `CHANGES.md`, `TODO*`). If several conflict, use the newest and state which one was used. Tell the user which file is used and include its planned items unless they decline:
- **Map**: planned parts become `coming` cards (`class="t coming"`, chip `c-plan`) in a "Coming next" zone or inside their target zone, with `where` citing the PRD section (e.g. `PRD §4.2`).
- **Diagrams**: planned containers/components/steps use `:::planned` (dashed purple) and say `(planned)` in the label. Sequence diagrams wrap planned steps in `rect rgb(235,228,245)` with a `Note over` saying "planned". ERD suffixes entity names with `_PLANNED`. Never style planned items as built, and never use 🚫 for planned items.
- **PRD vs built** (`parts/80-prd.html`): table with columns `Item | Status | PRD ref | Where in code / note` covering **Built as planned**, **Planned, not built yet** (`coming`), and **Built, not in the PRD** (possible scope creep or stale PRD). Skip copy-level details.
- Include a **Question to ask AI coder** for each planned item that affects architecture.
- If PRD and code disagree on what's built, trust the code and log the mismatch in Risks.

## 3. Delta mode (what changed since last run)
- Find the most recent previous run in `docs/architecture/` and diff the new `diagrams.md` against the previous `diagrams.md`.
- Write `parts/05-delta.html` (`<!-- nav: What changed -->`, `id="delta"`) before all other sections: added / removed / changed components, flows, and entities, naming both run dates.
- Mark changed Mermaid nodes with `class nodeId changed`.
- Flag drift from the previous plan: planned items not built, and built items never planned.

## 4. Optional views (Deep only — ask first)
Offer only when genuinely useful for this repo. Always explain what the view shows *and* why it helps this specific codebase, never just the name. Example:
> "This repo has 3 files imported by 20+ modules and two import loops. Want a **Change impact & code health** view? It ranks riskiest-to-change files, circular imports, and outdated libraries before refactoring."

| Optional view | Offer when | How to build (`parts/75-*.diagram.md` or `.html`) |
|---|---|---|
| C4 L4 Class diagram | OO-heavy backend and user wants internals. | `classDiagram`, one module only, max ~8 classes, public methods only. |
| Change impact & code health | Many cross-imports, refactor planned, or tangled code. | Generate via tool, never hand-draw: JS/TS `npx madge --json <src>` (`--circular`) or `npx depcruise --output-type json <src>`; Python `pydeps <pkg> --show-deps --no-output` (or short AST import script). Report tables: **Riskiest to change** (module · imported by N · features), **Import loops**, **Key libraries** (`npm outdated`/`npm audit`/`pip list --outdated`). |
| Data flow / sensitive data | Personal, financial or credential data moves through system. | `flowchart LR` source → processing → storage → destinations. Mark sensitive nodes with `🔒`; mark boundary crossings. Pair with map egress section. |
| Deployment view | Multiple environments, containers, cron, or cloud resources. | `flowchart` with subgraphs per environment/host; show cron/schedulers and secrets location. |
