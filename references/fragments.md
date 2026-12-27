# HTML Part Fragments (never read `templates/*.html`)

`scripts/assemble.py` adds all CSS, header, nav, colour legends, Mermaid loader and zoom dialog. Never read `templates/prat-explainer.html` or `templates/diagram-addon.html`.

Every `parts/NN-<id>.html` starts with `<!-- nav: Label -->` and puts a unique `id` on its outer `<section>`. Always HTML-escape untrusted repo text (`&`, `<`, `>`) inside `.html` parts.

## Chips & card classes
- Chips: `c-live` (verified) · `c-part` (running/unverified/inferred) · `c-off` (disabled) · `c-plan` (planned from PRD).
- Cards: `.t` (default), `.t.heat` (infra/DB), `.t.out` (external), `.t.off` (disabled/adjacent), `.t.coming` (planned from PRD; `where` = PRD section). Every card has `<span class="where">path</span>` (else mark `inferred`).

## Map (`parts/30-map.html`)
Nest by where things run (outermost = external). Light: zones + cards only. Deep: may add lanes / key-value / comparison below.
```html
<!-- nav: Map -->
<section class="zone" id="map" aria-label="As-built map">
  <header><h2>As-built map</h2><span class="as">where each part runs</span></header>
  <section class="zone outside" aria-label="External">
    <header><h2>External</h2><span class="as">leaves the host</span></header>
    <div class="grid">
      <div class="t out"><div class="top"><span class="as">Role</span><span class="chip c-live">live</span></div><h3>Service</h3><p>Role &amp; guardrails.</p><span class="where">src/client.ts</span></div>
    </div>
  </section>
  <section class="zone core" aria-label="Host">
    <header><h2>Host / Runtime</h2><span class="as">runs locally</span></header>
    <div class="split">
      <section class="zone sub"><header><h3>Application</h3></header><div class="grid">
        <div class="t"><div class="top"><span class="as">API</span><span class="chip c-part">partly</span></div><h3>Server</h3><p>Port, limits, role.</p><span class="where">src/server.ts</span></div>
      </div></section>
      <section class="zone sub plain"><header><h3>Data</h3></header><div class="grid">
        <div class="t heat"><div class="top"><span class="as">DB</span><span class="chip c-live">live</span></div><h3>Postgres</h3><p>Tables &amp; writers.</p><span class="where">migrations/001.sql</span></div>
      </div></section>
    </div>
    <section class="zone plan"><header><h2>Coming next</h2></header><div class="grid">
      <div class="t coming"><div class="top"><span class="as">Planned</span><span class="chip c-plan">coming</span></div><h3>Webhooks</h3><p>Summary.</p><span class="where">PRD §4.2</span></div>
    </div></section>
  </section>
</section>
```

## Optional Deep blocks (only when helpful)
- Lanes: `<div class="lanes"><div class="lane"><h3>Trigger</h3><p class="sub">Scope</p><ol class="steps"><li class="s-step"><div class="st-head"><span class="k k-step">step</span><span class="st-when">when</span><span class="why why-d">by design</span></div><div class="st-name">Name</div><div class="st-body">Detail</div></li></ol></div></div>` (`s-hook`/`k-hook`, `s-tool`/`k-tool`, `s-cmd`/`k-cmd`, `s-script`/`k-script`, `s-step`/`k-step`; `why-w` = workaround).
- Key-value list: `<div class="bound"><div><b>Label</b><span>Detail</span></div></div>`.
- Pills: `<div class="tools"><span class="tool"><b>name</b>: note</span><span class="tool off"><b>name</b>: off</span></div>`.
- Comparison: `<div class="cmpwrap"><table class="cmp"><thead><tr><th>Area</th><th>Standard</th><th>This setup</th><th>Why</th></tr></thead><tbody>...</tbody></table></div>`.

## Table section (`80-prd.html`, `90-features.html`, `91-glossary.html`, `92-risks.html`, `93-open.html`, `05-delta.html`)
```html
<!-- nav: Feature → code -->
<section class="zone" id="features" aria-label="Feature to code map">
  <header><h2>Feature → code map</h2></header>
  <div class="cmpwrap"><table class="tbl">
    <thead><tr><th>Feature</th><th>Where</th><th>Notes</th></tr></thead>
    <tbody><tr><td>Checkout</td><td><code>src/checkout/</code></td><td>Note</td></tr></tbody>
  </table></div>
</section>
```

## Diagram part (`parts/NN-<id>.diagram.md`) & `meta.json`
```
id: l2
nav: Containers
title: Containers: the FE / BE / DB split
kind: C4 L2
what: The running pieces and how they talk.
why: Shows the single service that owns every write.
ask: What happens to an in-flight request if server.ts restarts mid-write?
sources: src/api/server.ts · src/billing/service.ts
```
Then one ```` ```mermaid ```` block (no `classDef`s; repeat `ask:` per question).
`meta.json`: `{"title", "level": "light"|"deep", "mode", "scope", "depth", "commit", "as_of", "lede", "provenance", "deep_would_add", "warning"}`.
