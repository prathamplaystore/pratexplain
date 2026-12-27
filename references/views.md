# Core Views: Spec & Mermaid Skeletons

Use `flowchart` for C4 views (Mermaid's experimental C4 syntax renders poorly). One diagram per `parts/NN-<id>.diagram.md`. **Never write `classDef`s**: `scripts/assemble.py` injects them, styles ER entities, and builds per-diagram colour legends.

Use `flowchart TB` for C4 views when >4 boxes would sit in one row; `LR` only for short chains. Max ~12 nodes per diagram.

## Classes (injected by `assemble.py`)
- Layers: `:::person` (teal) · `:::fe` (blue) · `:::be` (green) · `:::db` (orange) · `:::ext` (grey)
- Modifiers (add on a separate line so the node keeps its layer colour): `class api,worker inferred` (dashed) · `class api new` (Plan) · `class api changed` (Delta)
- Planned from PRD (standalone): `wh[Webhooks<br/><small>planned · PRD §4</small>]:::planned`

Node label format: `Name<br/><small>Technology</small>`. Avoid `(` `)` `[` `]` `{` `}` inside unquoted node labels and `;` inside sequence messages (`assemble.py` auto-fixes both, but prefer `·` or `,`). Edge labels: `verb + protocol`, e.g. `-- "reads/writes (SQL)" -->`.

## C4 L1 — System Context (`10-l1.diagram.md`)
System as ONE box, actors, and external systems.
```mermaid
flowchart TB
  user([Merchant]):::person -- "uses (browser)" --> sys[Acme Payments<br/><small>the system</small>]:::be
  sys -- "charges cards (HTTPS)" --> pg[Payment Gateway]:::ext
  sys -- "sends email (SMTP API)" --> mail[SendGrid]:::ext
```

## C4 L2 — Container (`20-l2.diagram.md`)
Separately running/storing pieces inside the system boundary, tech, and protocols. Every L1 actor reappears wired to the container they use; externals stay outside.
```mermaid
flowchart TB
  user([Merchant]):::person
  subgraph boundary [Acme Payments]
    web[Web App<br/><small>React SPA</small>]:::fe
    api[API<br/><small>Node / Express</small>]:::be
    worker[Worker<br/><small>BullMQ</small>]:::be
    db[(Postgres)]:::db
  end
  pg[Payment Gateway]:::ext
  user -- "uses" --> web
  web -- "calls (HTTPS/JSON)" --> api
  api -- "reads/writes (SQL)" --> db
  api -- "enqueues jobs" --> worker
  worker -- "charges (HTTPS)" --> pg
```

## C4 L3 — Component (`40-l3.diagram.md`, Deep only)
Main modules/services/jobs inside ONE important container (max 2 containers, one diagram each). Boundary = the container.

## Sequence diagrams (`50-seq-*.diagram.md`)
Step-by-step core user/data journey with main failure branch (`alt`). Group participants in coloured `box` bands so the legend applies:
People `rgb(217,236,234)` · Frontend `rgb(226,229,244)` · Backend `rgb(220,239,220)` · Data `rgb(246,230,212)` · External `rgb(230,232,233)`. Planned steps: `rect rgb(235,228,245)`.
```mermaid
sequenceDiagram
  box rgb(217,236,234) People
    actor U as Merchant
  end
  box rgb(226,229,244) Frontend
    participant W as Web App
  end
  box rgb(220,239,220) Backend
    participant A as API
  end
  box rgb(246,230,212) Data
    participant D as Postgres
  end
  box rgb(230,232,233) External
    participant G as Payment Gateway
  end
  U->>W: Click "Pay"
  W->>A: POST /payments
  A->>D: insert payment (status=created)
  A->>G: create charge
  alt success
    G-->>A: 200 charge_id
    A->>D: update status=paid
    A-->>W: 201 paid
  else declined / timeout
    G-->>A: error
    A->>D: update status=failed
    A-->>W: 402 show retry
  end
```

## ERD (`60-erd.diagram.md`)
Data entities, PM-relevant fields (ids, status, amounts, FKs, timestamps; max ~6/entity), relationships. `assemble.py` colours all entities as Data and `*_PLANNED` as planned.
```mermaid
erDiagram
  MERCHANT ||--o{ PAYMENT : receives
  PAYMENT ||--o{ REFUND : has
  PAYMENT { string id PK  string merchant_id FK  int amount  string status  datetime created_at }
```

## State diagram (`70-state.diagram.md`, Deep only)
Lifecycle of a key entity's status: allowed transitions, triggers, dead-end states, and unguarded transitions.
```mermaid
stateDiagram-v2
  [*] --> created
  created --> paid: gateway success
  created --> failed: declined / timeout
  paid --> refunded: refund API
  failed --> [*]
```
