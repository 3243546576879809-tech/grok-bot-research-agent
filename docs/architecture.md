# Architecture

An autonomous investment-research agent built on the Grok Bot pattern:
an AI that lives on its own computer and does real work. It runs on a
VM with a filesystem, a browser, scheduled jobs, tools, persistent
memory, and multi-channel delivery. Grok is one of its intelligence
layers, not its runtime.

## The idea in one paragraph

Most AI assistants wait to be asked. This one doesn't. It wakes up on
a schedule, gathers its own data, checks it against written rules,
remembers what it already reported, and delivers each finding to the
right channel. The human's job is to decide; the agent's job is to
make sure the decision is made with fresh, sourced, checkable facts —
and to say plainly when it doesn't have them.

## The six parts

### 1. Gathering — it fetches its own data

The agent only trusts data it can fetch again. Every source is free,
and every number carries its source and time.

- Prices and futures: Eastmoney, Sina, 10jqka, and the official CZCE
  daily file, through one tool (`tools/qquote.py`) that tries a primary
  source and falls back to a second one.
- Company announcements: the HKEXnews disclosure portal, through its
  official search backend (`tools/hkexnews.py`).
- Weather and event windows for commodity-linked watches: two
  independent forecast sources, compared over the same window
  (`tools/weather_dual_compare.py`).
- Social-first leads and rumours: Grok scans of X (see "The Grok
  layer" below).
- Anything load-bearing — a price, a filing, an event date — is checked
  against a second source before it enters a conclusion. A missing
  value is reported as missing, never filled in.

### 2. Thinking — a small research desk, not one big prompt

The reasoning is organised like a tiny research team. Each desk has a
written job description, and those descriptions are the closest thing
the system has to a constitution.

- **Macro desk** — policy, interest rates, liquidity, and the calendar
  of scheduled data releases and meetings.
- **Sector desks** — one per coverage area (for example AI hardware,
  new energy, consumer). A company joins a desk only by passing that
  desk's definition test, which looks at what the business actually
  earns money from — not at a concept label.
- **Company desk** — one card per covered name: the business, the
  financials, what "cheap" and "expensive" mean for it, and the exact
  conditions that would prove the thesis wrong.
- **Valuation desk** — price bands and normalised earnings, with one
  hard rule: a price band only exists if it was approved in a named
  framework. A tendency never quietly becomes a price.
- **Risk desk** — governance screening and accounting red flags, plus
  the conditions under which a thesis is dead.
- **Data desk** — owns the tools, the channel register, and the health
  checks. It supplies data and tooling; it does not make research
  judgements.

Two habits govern every output:

- **Judge by actions, not words.** A claim about any actor is scored
  on verifiable actions already taken. Promises are background only,
  and anything "about to happen" is labelled a forecast.
- **Evidence over inference.** For any important judgement, roughly
  80–85% must be hard evidence and at most 15–20% inference — and the
  inference share is stated next to the judgement, together with what
  would change it.

### 3. Hands — small tools

The tools in `tools/` each do one job, print JSON, and fail loudly
instead of inventing an answer. Desks consume their output; they don't
re-implement it. See `tools/README.md`.

### 4. Memory — files, not vibes

The agent's memory is a set of files:

- **A ledger** — one line per position (quantity, cost, currency),
  reconciled against broker statements.
- **A state file per monitor** — what fired, when, and whether it
  already reported, so an alert fires once until the price leaves the
  band and comes back. The state file, not a chat message, is the
  record.
- **A decision log** — every rule change, with who approved it and when.

Two rules protect the record:

- **Snapshot before editing.** Before any scheduled task's
  instructions are changed, the current text is saved with a
  timestamp; after the change, the new text is read back and saved
  too. A task is never rewritten from a summary or from memory.
- **Read the original before revising.** Any revision starts by reading
  the current full text, not someone's paraphrase of it.

### 5. Schedule — work runs on a clock

Typical cadences in the live system: a morning digest, an hourly patrol
for breaking news (tighter overnight), price-band checks every
30 minutes during trading hours, and a close check after the bell.
Delivery has a hard limit of one message per turn, so a long issue is
never bundled into a single handoff — items go out one per message,
and each run reports a count check (items promised vs. items actually
delivered), so a silent drop is visible the same day.

### 6. Delivery — the right channel for each topic

Each topic has its own channel. An update about one company goes to
that company's channel, never to the main channel; the main channel is
for decisions and cross-topic summaries only. Long analysis is
delivered complete in one message, never in truncated instalments.
Every file arrives with a card that opens it directly — a summary plus
a file path is not a delivery.

## The Grok layer

Grok is the agent's eyes on X, and it is kept deliberately small.
Three times a day, Grok scans X across five topics and emails the
results to the agent. The agent then does the judgement work:
duplicates against its own collection are dropped; items that match
its own sourcing are re-published from the agent's own source, never
on Grok's word; rumour-grade items are quarantined as unconfirmed and
never enter a published product.

Two rules keep this honest. First, Grok's output is a paraphrase, not
a direct reading of the source post, so its evidence is always graded
half a step lower — and an item with no traceable source post (account
plus timestamp) is capped at the lowest usable grade. Second, no alert
may rest on Grok evidence alone: Grok can only raise the watch level
or start a first-hand check.

The layer is a **time-boxed trial** with a dated go/no-go evaluation
(10 December 2026), scored on four measures — on-time delivery,
format compliance, duplicates missed, and how often quarantined
rumours later checked out. The burden of proof is on Grok: if it
fails, the whole link is cancelled and the agent's own collection
carries on unchanged. The scoring sheet is
`config/demo/grok_trial_rubric.md`.

## What the agent does not do

- It never places trades, moves money, or touches brokerage
  credentials. Decisions belong to the human; the agent prepares them.
- It never presents a tendency as a price band, and never lets a trial
  channel become a dependency.
- It never stores a credential in its workspace, and never puts a real
  position, cost, or account identifier into a shared document. The
  demo configuration in `config/demo/` is fictional throughout.
