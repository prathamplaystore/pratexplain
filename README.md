# pratexplain

Turns any codebase, setup, or PRD into **one self-contained local HTML architecture report** written for a PM or semi-technical builder:

- **C4 diagrams**: System Context (L1), Containers / FE–BE–DB split (L2), and Components (L3 in Deep mode)
- **As-built map**: every component as a card inside the boundary where it runs, with honest status chips (`live`, `partly`, `off`, `coming`)
- **Sequence diagrams**, **ERD**, and **state/lifecycle diagrams**
- **PM narrative under every diagram**: *What this shows*, *Why it matters*, and paste-ready **Questions to ask AI coder**
- **PRD vs built** (when a spec/PRD exists), **Feature → code map**, **Glossary**, **Risks & tech debt**, and **Open questions**

Reports stay local in `docs/architecture/YYYY-MM-DD/` and are never published or deployed.

![Sample pratexplain HTML report generated from a fictional demo app](assets/sample-report.png)
*Sample report from a fictional web app (`Pulse Billing`), showing colour-coded FE/BE/DB/External layers, planned PRD scope (dashed purple), click-to-zoom Mermaid diagrams, and PM narrative.*

## Real-repo example

Views below were generated verbatim by `/pratexplain deep` on a real ~2,000-LOC Python CLI repository (`photo-dedupe`, 17 source files + spec):

### C4 L2 — Containers
![C4 L2 Containers diagram from a real Deep run](assets/example-l2-containers.png)

### As-built Map (nested boundaries + status chips + planned scope)
![As-built map from a real Deep run](assets/example-map.png)

### Sequence Diagram (colour-banded layers + failure branch)
![Sequence diagram from a real Deep run](assets/example-sequence.png)

<details>
<summary>More views from the same Deep report: C4 L3 Components &amp; Data Model (ERD)</summary>

#### C4 L3 — Components
![C4 L3 Components diagram from a real Deep run](assets/example-l3-components.png)

#### Data Model — ERD
![ERD from a real Deep run](assets/example-erd.png)

</details>

## Works in

| Tool | How to start | What's different |
|---|---|---|
| **Claude Code** (terminal, desktop, IDE, cloud) | `/pratexplain` | Full support: `$ARGUMENTS`, parallel scan/writer subagents (Haiku scan + session-model writer), Browser pane check where available. |
| **Antigravity (`agy`)** | Ask "pratexplain this" (or invoke skill) | Uses the same skill folder in `.agents/skills/pratexplain`, `~/.agents/skills/pratexplain`, or `~/.gemini/config/skills/pratexplain`. Handles unexpanded `$ARGUMENTS` automatically; uses native subagents (`flash` scan + session-model writer) when available; skips Browser pane check if absent. |
| **Codex / Cursor / Gemini CLI / Copilot** | `$pratexplain` or "follow `SKILL.md`" | Uses `scripts/inventory.py` and `scripts/assemble.py` directly; without subagents, Deep runs sequentially in the same session and notes that layers weren't isolated. |
| **Plain chat (no shell)** | Paste `SKILL.md` | Skips Python scripts and writes diagrams/sections directly as text. |

## Install

**Claude Code plugin (recommended, Claude Code 2.1.275+):**

```
/plugin install pratexplain --marketplace prathamplaystore/pratexplain
```

**Claude Code manual install:**

```bash
git clone https://github.com/prathamplaystore/pratexplain ~/.claude/skills/pratexplain
```

On Windows:

```powershell
git clone https://github.com/prathamplaystore/pratexplain "$env:USERPROFILE\.claude\skills\pratexplain"
```

**Antigravity (`agy`) & Codex (shared folder):** clone once into `~/.agents/skills/pratexplain` (Windows: `%USERPROFILE%\.agents\skills\pratexplain`), or project-local `.agents/skills/pratexplain` (Antigravity also discovers `~/.gemini/config/skills/pratexplain`).

Keep the folder layout intact (`SKILL.md` at the top with `scripts/`, `references/` and `templates/` beside it). When installed as a Claude Code plugin alongside another skill with the same name, invoke it as `/pratexplain:pratexplain`. The first run shows an info card; `/pratexplain info` shows it any time.

## Usage

```
/pratexplain                         # asks scan level (Light preselected), mode, scope, depth
/pratexplain light                   # fast map-file scan (4–5 core views)
/pratexplain deep                    # full code scan + spot-checked claims (all views)
/pratexplain deep plan docs/prd.md   # proposed architecture from a PRD before code exists
/pratexplain light delta             # what changed since the previous run
/pratexplain info                    # show the quick-reference info card
```

Or ask in plain English: *"explain the architecture using pratexplainer"*.

### Scan levels

- **Light (default)**: runs `scripts/inventory.py` (deterministic folder tree, manifests, routes/CLI, SQL/ORM schemas, env key names, planning docs) and reads only the inventory + README/PRD. Produces 4–5 core views (Context, Containers, compact Map, 1 Sequence, ERD if schema exists) plus Feature → code and Open questions.
- **Deep (⚠️ high token use)**: runs `scripts/inventory.py`, launches cheaper/faster read-only scan subagents (`haiku` / `flash` tier) over disjoint file sets, then launches a fresh report-writer subagent that spot-checks the top 5 claims per layer against disk before assembling all views (including L3 components, 2–3 sequences, state diagram, glossary, risks, and optional views on request).

### Modes & depth

- **Modes**: `Explain` (existing code, default) · `Plan` (proposed architecture from a PRD, tagging `new`/`existing`) · `Delta` (diff against last run in `docs/architecture/`).
- **Depth**: `Exec` · `PM` (default) · `Engineer`.

## Measured token use (Light vs Deep)

Measured on a real mid-size Python CLI repository (17 source files, ~2,000 LOC, 33 tests, SQLite schema + 190-line spec) in Claude Code (`claude-sonnet-5-5`, with `claude-haiku-5-5` for Deep scan agents):

| Run | Views / Diagrams | Wall time | Peak main context | Total tokens (incl. cache) | Est. API cost |
|---|---|---:|---:|---:|---:|
| **Light** | 8 sections · 4 diagrams | ~60 s | ~65k | ~341k–392k | **$0.22–$0.31** |
| **Deep** | 15 sections · 9 diagrams | ~3.5 min | ~52k *(isolated in subagents)* | ~718k Sonnet + ~592k Haiku | **$0.57** |

> Larger repositories (100+ files, multiple services) will use proportionally more tokens in Deep mode—often $1–$5+—because scan agents read more code. Start with **Light** to get oriented, then run **Deep** on the whole repo or a single folder/feature.

## How it stays lean

- `scripts/inventory.py` (Python 3 stdlib) extracts tree, manifests, entry points, routes, schemas, env key names (never values), CI files, and test counts once before the model reads anything.
- `scripts/assemble.py` (Python 3 stdlib) injects all CSS, colour `classDef`s, per-diagram colour legends, sticky nav, Mermaid loader, click-to-zoom modal, and auto-fixes common Mermaid syntax traps (brackets in labels, `;` in sequence messages).
- `references/` files (`info-card.md`, `fragments.md`, `views.md`, `pm-layer.md`, `modes.md`, `deep.md`) load progressively only when that path is taken; agents never read the full 24 KB HTML template.
- Runs checkpoint to `_scan/` and `parts/` so interrupted runs resume without redoing finished work.

## Requirements & limits

- **Python 3** (standard library only) for `scripts/inventory.py` and `scripts/assemble.py`.
- **Internet when opening the HTML report** to load Mermaid 11 (jsDelivr) and Google Fonts. Offline viewing falls back gracefully to showing raw Mermaid source with a notice.
- **Light scan accuracy**: Light does not read code line by line; READMEs may be stale, runtime wiring (DI, plugins, hooks) is easy to miss, ERDs can be partial, and statuses are inferred. Always verify before acting.
- **Browser verification**: in environments without a Browser pane, diagrams are syntax-sanitised by `assemble.py` but not render-checked in a browser—open the generated HTML once to confirm.
- **Optional Deep views**: the *Change impact & code health* optional view uses `npx madge` / `npx depcruise` (JS/TS) or `pydeps` (Python) if you accept it.

## Layout

```
pratexplain/
├── SKILL.md                   # Skill entrypoint (< 6 KB)
├── scripts/
│   ├── inventory.py           # Deterministic repo inventory (stdlib only)
│   └── assemble.py            # Assembles parts/ + meta.json into HTML + diagrams.md
├── references/
│   ├── info-card.md           # Shown on /pratexplain info or first run
│   ├── fragments.md           # Compact HTML part catalogue (replaces reading templates)
│   ├── views.md               # Core Mermaid diagram specs & colour classes
│   ├── pm-layer.md            # PM narrative, accuracy & end-section rules
│   ├── modes.md               # Plan, Delta, PRD-vs-built & Deep optional views
│   └── deep.md                # Deep scan/writer subagent briefs & sizing
├── templates/
│   ├── prat-explainer.html    # Base CSS template (used by assemble.py)
│   └── diagram-addon.html     # Diagram CSS, zoom modal & Mermaid loader
├── .claude-plugin/            # Claude Code plugin & marketplace manifests
└── assets/                    # Demo & real-repo report screenshots
```

## License

[MIT](LICENSE)
