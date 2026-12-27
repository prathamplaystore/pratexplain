# PM Layer: Narrative, Accuracy & End Sections

## Under every diagram
- **What this shows**: 2 lines, plain language (gloss jargon).
- **Why it matters**: the risk, cost, user impact, or decision it informs.
- **Questions to ask AI coder**: 2–4 concrete, checkable paste-ready prompts specific to this repo.
  - Good: *"Show me where `payment.status` can go from `paid` back to `created`, or confirm it can't."*
  - Good: *"What happens to a queued job if the worker crashes mid-run? Is there a retry and a log line I can see?"*
  - Avoid vague prompts (*"Is this scalable?"*).

**Depth tuning:**
- **Exec**: 1 line each for What/Why, 1 question/diagram; skip L3 and state diagram unless critical.
- **PM** (default): as above.
- **Engineer**: add file paths under node lists, edge protocols, and 3–4 questions.

## Accuracy rules
- Trace every component, edge and entity to a file path (list in `sources:`).
- Prefix every statement that something does **not exist in code** with 🚫 (e.g. `🚫 no local database`, `🚫 no backend in this repo`). Never use 🚫 for planned items.
- Mark anything not read in code as **inferred** (dashed node / `partly` chip). Never present a guess as fact.
- Never invent endpoints, tables, services or numbers. Unknowns → Open questions.
- Use the same name for the same thing across every view (prefer names used in code).
- Status chips must be honest: `live` only when verified (tests, logs, or confirmed run).
- If code and docs disagree, trust the code and log the mismatch in Risks.

## End-of-report sections
- **Feature → code map** (`90-features.html`): table `Feature / thing you might change | Where | Notes` (10–20 rows; top 10 in Light). Focus on things a PM is likely to ask an AI coder to change.
- **Glossary** (`91-glossary.html`, Deep): system-specific terms, acronyms and domain words, one line each.
- **Risks & tech debt** (`92-risks.html`, Deep): single points of failure, missing retries/timeouts, secrets in code, untested critical paths, hard-coded config, workarounds masking limits, code/doc mismatches. Columns: `Risk | Where | Impact | Question to ask AI coder`.
- **Open questions & assumptions** (`93-open.html`): everything inferred or unknown, so next steps are obvious.
