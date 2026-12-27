# pratexplain Info Card

Send the block below as-is, filling nothing:

> **pratexplain** turns a codebase, setup or PRD into one local HTML report a PM can read: an as-built map of every part (status, where it runs, where it's configured), C4 diagrams (context, containers = FE/BE/DB split, components), sequence diagrams of key journeys, ERD and lifecycle diagrams. Every diagram comes with *What this shows / Why it matters / Questions to ask AI coder*, and the report ends with a feature → code map, risks and open questions. Reports are saved in `docs/architecture/YYYY-MM-DD/` and never published.
>
> **Scan levels**
> - **Light** (default): reads the deterministic repo inventory and map files (README, manifests, entry points, routes, schema, config) and makes 4–5 core views (system context, containers, map, main journey, data model). Low token use. ⚠️ May be inaccurate — see the Light warning.
> - **Deep** ⚠️ **Very high token use**: parallel subagents read the code layer by layer; all views, optional views offered. Often tens to hundreds of thousands of tokens on a medium repo.
>
> **Modes**
> - **Explain**: map the system from existing code.
> - **Plan**: proposed architecture from a PRD/spec, parts tagged new / existing.
> - **Delta**: what changed since the last run, drift from plan.
>
> **Depth**: Exec · PM (default) · Engineer.
>
> **Invoke**
> - `/pratexplain`: asks the questions (Light preselected)
> - `/pratexplain light` · `/pratexplain deep`: skip the scan-level question
> - `/pratexplain deep plan docs/prd.md` · `/pratexplain light delta`: combine level, mode and target
> - `/pratexplain info`: this card
> - or say "explain the architecture using pratexplainer"
