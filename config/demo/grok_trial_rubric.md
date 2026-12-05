# Grok trial evaluation rubric (DEMO)

How the Grok/X intelligence layer is judged. The layer is a **trial**:
it earns its place on evidence, or it is removed without touching the
rest of the system.

## The layer under evaluation

Grok runs scheduled scans of X (three slots a day), sends the results by
email, and the agent triages them: duplicates against the agent's own
collection are dropped, items that match the agent's own sourcing are
re-published from the agent's own source, and rumour-grade items are
quarantined as unconfirmed and never enter a published product.

Standing rules for the layer:

- Grok output is a model paraphrase, not a direct reading of the source
  post. Evidence is downgraded half a grade (A counts as B, B as C,
  D stays D).
- An item with no traceable source post (account + timestamp) is capped
  at grade C.
- No trigger may rest on Grok evidence alone. Grok can only raise
  watch density or start a first-hand check.
- Every item carried into the record is labelled as Grok/X paraphrase,
  with the source-post link and first-publication time.

## The four measures

| # | Measure | What counts |
|---|---------|-------------|
| 1 | Timeliness | Share of scheduled slots delivered on time (arrival within the agreed window). A slot with no new signal still owes one silence line — silence is a deliverable, not an absence. |
| 2 | Format compliance | Share of deliveries in the agreed format (subject prefix, no stray header lines, acknowledgement marker only on the first reply after an instruction change). |
| 3 | Leak count | Items the agent's own collection already had that Grok surfaced as new — i.e. duplicates the layer failed to catch, and, conversely, substantive items Grok missed that the agent's own collection caught. |
| 4 | Rumour hit rate | Of the quarantined rumour-grade items, how many were later confirmed by a primary source — and how many were later disproved or never confirmed. |

## Decision rule

At the dated evaluation point, the burden of proof is on Grok: the
layer must show a net contribution (items the agent would otherwise
have missed, confirmed by a primary source) that outweighs its noise
(late slots, format misses, duplicates). If it does not, the whole
Grok link is cancelled and the agent's own collection continues
unchanged. The trial window is closed with it — no lingering
dependency.

## Why this rubric is in the repo

A channel that cannot be scored cannot be trusted. The rubric is the
mechanism that keeps a convenience (a second pair of eyes on X) from
quietly becoming a dependency.
