---
name: pratexplain
description: >-
  Turns a codebase or PRD into one local HTML architecture report for a PM
  (C4, sequence, ERD, state, as-built map, "Questions to ask AI coder").
  Light (default) or Deep; Explain, Plan, Delta. Use for /pratexplain
  (light/deep/info), "pratexplain", "pratexplainer", "prat-explainer",
  or mapping/explaining system architecture.
---

# pratexplain

Build one local HTML architecture report for a PM (parts, where they run, data, journeys, Questions to ask AI coder). Never publish or deploy it.

Resolve `scripts/`, `references/` and `templates/` relative to this `SKILL.md` (`${CLAUDE_SKILL_DIR}` in Claude Code; if unexpanded, use this file's folder).

## 0. Info card & first run
Args (if literal `$ARGUMENTS`, use user's message): `$ARGUMENTS`.
If `info` / "what does pratexplain do": read `references/info-card.md`, send as-is, stop.
Else check `.welcomed` in `${CLAUDE_PLUGIN_DATA}` (if set) or skill folder; if missing, send `references/info-card.md` as-is, create empty `.welcomed` if writable, then continue to §1 silently.

## 1. Ask (one message, skip stated items)
0. **Light or Deep** (always ask first unless stated: `light`/`deep`/`quick`/`full`). Exact titles & descriptions:
   - `Light (Recommended)` — `Reads repo inventory, README and planning docs (no line-by-line code read), makes 4–5 core views (system context, containers, map, main journey, data model), low token use. ⚠️ May be inaccurate: READMEs may be stale, runtime wiring (DI/plugins/hooks) easy to miss, ERD can be partial, status mostly inferred, sequences reconstructed from route names not traced.`
   - `Deep ⚠️ Very high token use` — `Parallel subagents read the code layer by layer; all views, optional views offered. Often tens to hundreds of thousands of tokens on a medium repo, more on large ones.`
   Default: **Light**.
1. **Mode**: Explain (default with code), Plan (PRD/spec), Delta (vs last run in `docs/architecture/`).
2. **Scope**: whole repo, folder/feature, or PR/branch.
3. **Depth**: Exec, PM (default), Engineer (Deep only; Light uses fixed 1-line narrative).

## 2. Folder, resume & fallbacks
Run dir: `<project>/docs/architecture/YYYY-MM-DD[-light]/`, or CWD.
Files: `_scan/inventory.md`, `_scan/<layer>.md` (Deep), `_scan/plan.md`, `meta.json`, `parts/NN-<id>.diagram.md|.html`, `pratexplain[-light].html`, `diagrams.md`.
**Resume**: match `meta.json` (`commit`, `scope`, `mode`, `depth`); reuse non-empty outputs if all match (note in 1 line), else use `-2`/`-3` dir and write `meta.json` at start.
**Fallbacks** (state skips): no shell/Python → manual; no subagents → sequential Deep in-session; no Browser pane → skip render check.

## 3. Scan
Run the deterministic inventory first (`python` on Windows if `python3` fails; quote paths):
```
python3 "<skill>/scripts/inventory.py" "<repo>" "<run_dir>/_scan/inventory.md"
```
Read `references/modes.md` **only** if Plan/Delta mode or a planning doc (`PRD*`, `*spec*`, `*roadmap*`, `TODO*`) appears in `_scan/inventory.md`.
- **Light**: read `_scan/inventory.md`, README, and any listed planning doc. Don't open source files one by one (at most 1–2 if a container/route/schema is missing). No subagents.
- **Deep**: read `references/deep.md` and follow its parallel-scan workflow.

## 4. Views (save to `_scan/plan.md`)
Context and Containers first, then Map.

| # | View | Light | Deep |
|---|---|---|---|
| 05 | Delta | Delta only | Delta only |
| 10 | C4 L1 Context | ✅ | ✅ |
| 20 | C4 L2 Containers (all L1 actors) | ✅ | ✅ |
| 30 | Map | zones + cards | full (+ lanes/examples if useful) |
| 40 | C4 L3 Components (max 2) | – | ✅ |
| 50 | Sequence | 1 (main) | 2–3 |
| 60 | ERD | if schema/DB | if structured store |
| 70 | State | – | if entity has lifecycle |
| 75 | Optional (`references/modes.md`) | – | ask first |
| 80 | PRD vs built | if PRD found | if PRD found |
| 90+ | End | Feature→code (top 10), Open Qs | Feature→code, Glossary, Risks, Open Qs |

Light: no optional views; set `"deep_would_add"` in `meta.json`.

## 5. Write parts & assemble
**Never write full HTML by hand. NEVER read `templates/*.html`.** Read `references/views.md` + `references/fragments.md` (Deep also reads `references/pm-layer.md`; `references/modes.md` only if needed).
- **Light**: write `meta.json` and `parts/` in parallel batches (1 part/Write, ≤150 lines each), then run `python3 "<skill>/scripts/assemble.py" "<run_dir>"` (`python` on Windows).
- **Deep**: launch one fresh report-writer subagent (`references/deep.md` §3: spot-checks top 5 claims/layer on disk, batches writes, runs `assemble.py`).

**Narrative**: Light = 1 line `what`/`why`, 1 `ask`. Deep = `references/pm-layer.md`.
**Hard rules**: C4 uses `flowchart TB` if >4 boxes/row (`LR` only for short chains), max ~12 nodes/diagram. Same names across views; every box traced to a file path; `inferred` dashed. Classes `fe` `be` `db` `ext` `person` `inferred` `planned` `new` `changed` (no `classDef`s); sequences use coloured `box` bands (`references/views.md`). Prefix anything absent in code (no DB/backend/tests/auth, not wired) with **🚫** everywhere; never use 🚫 for planned items (`coming`/`planned`). Never invent endpoints/tables/services (unknowns → Open Qs). Snippets ≤5 lines.

## 6. Verify & hand back
`assemble.py` auto-fixes bracketed flowchart labels and `;` in sequences. If a Browser pane exists, run **one** check on the `file://` HTML (no screenshots):
```js
await new Promise(r => setTimeout(r, 6000));
({ done: document.body.dataset.mermaid, errors: [...document.querySelectorAll('pre.mermaid')].filter(p => /Syntax error/i.test(p.textContent)).map(p => p.closest('section').id) })
```
Fix listed parts, re-assemble, re-check once; else say render wasn't verified. Delta: `references/modes.md` §3.
Reply briefly: report link, views made, optional views offered/skipped, top 3 Questions to ask AI coder.
