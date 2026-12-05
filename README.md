# grok-bot-research-agent

An autonomous investment-research agent built on the Grok Bot pattern:
an AI that lives on its own computer and does real work.

Repository: https://github.com/3243546576879809-tech/grok-bot-research-agent

## What it is

Imagine a small research team that never sleeps: it watches prices,
reads company announcements, patrols breaking news, and files
everything where it belongs — then hands you a short, sourced summary
when something actually matters. This project is that team, run by one
agent on its own computer.

The agent works on a schedule, not when asked. Every morning it
digests the day's news. Every hour it patrols for breaking events.
During trading hours it checks price bands every 30 minutes. Each
finding goes to its own topic channel, one message per item, so nothing
gets silently dropped — every run reports how many items it promised
versus how many actually arrived.

## What it does, day to day

- **Pulls its own data.** Prices, company filings, and weather data
  come from small free tools in `tools/` — no paid data feed, no login,
  no key. Every number carries its source and time.
- **Checks names against written rules.** Each covered company has a
  card: what the business does, what "cheap" and "expensive" mean for
  it, and the exact conditions under which the thesis is wrong. A
  price band only exists if it was approved in a named framework — a
  hunch never quietly becomes a price.
- **Remembers in files, not in chat.** A ledger tracks positions. A
  state file per monitor records what fired and when, so an alert
  fires once instead of repeating. A decision log records every rule
  change and who approved it.
- **Protects its own record.** Before any scheduled task is changed,
  the current instructions are snapshotted; after the change, the new
  text is read back and snapshotted too. Nothing is ever rewritten
  from a summary or from memory.

## How Grok fits in

Grok is the agent's eyes on X — its social-media intelligence layer.
Three times a day, Grok scans X across five topics and emails the
results to the agent. The agent then does the judgement work:

- duplicates against its own news collection are dropped;
- items that match its own sourcing are re-published from the agent's
  own source, never on Grok's word;
- rumour-grade items are quarantined as unconfirmed and never enter a
  published product.

Two rules keep this honest: Grok's output is a paraphrase, not a
direct reading of the source post, so its evidence is always graded
half a step lower; and no alert may rest on Grok evidence alone —
Grok can only raise the watch level or start a first-hand check.

The Grok link is a **time-boxed trial**, not a dependency. It has a
dated go/no-go evaluation — 10 December 2026 — scored on four
measures: on-time delivery, format compliance, duplicates missed, and
how often quarantined rumours later checked out. If it fails, the
whole link is cancelled and the agent's own collection carries on
unchanged. The scoring sheet is `config/demo/grok_trial_rubric.md`.

## What is real and running today

- Scheduled Grok scans of X, three slots a day, five topics, delivered
  by email and triaged by the agent.
- A daily morning digest and an hourly breaking-news patrol.
- Per-topic price-band watches (30-minute intraday checks, close
  checks after the bell) with state files that prevent repeat alerts.
- Three working tools, all free and keyless: a unified quote pull, an
  HKEX filings lookup, and a dual-source weather check.
- A dated Grok evaluation (10 December 2026) with a written rubric.

## What's in this repo

```
.
├── README.md
├── LICENSE
├── docs/
│   ├── architecture.md        # how the agent is put together, in plain words
│   └── application-brief.md   # one-page brief for the Grok for Builders application
├── tools/
│   ├── README.md
│   ├── hkexnews.py            # HKEX filings lookup (official servlet)
│   ├── qquote.py              # unified quote pull (stocks + futures)
│   └── weather_dual_compare.py# dual-source 72h-min-temperature check
└── config/
    └── demo/
        ├── README.md
        ├── watchlist.json     # fictional watchlist (DEMO tickers)
        ├── weather_sites.json # example locations for the weather tool
        ├── state_example.json # shape of a watch-state file
        └── grok_trial_rubric.md
```

The tools are supporting evidence, not the project: the project is the
agent — the schedule, the rules, the memory, and the delivery. The
demo configuration is fictional throughout. Copy `config/demo/` to
`config/local/` (git-ignored) and edit the copies to point at real names.

## Try the demo

```bash
# Quote pull (free sources, no key)
python3 tools/qquote.py stock 00001.HK
python3 tools/qquote.py futures SR2701

# Filings lookup (HKEXnews official servlet, no key)
python3 tools/hkexnews.py 00001 --from 2026-11-28 --to 2026-12-01

# Dual-source weather check (Open-Meteo is keyless; second source optional)
python3 tools/weather_dual_compare.py --sites config/demo/weather_sites.json
```

Every tool prints JSON and fails loudly (`ok: false`) instead of
inventing an answer.

## What this is / is not

- **This is** a reference implementation of the Grok Bot pattern — an
  autonomous agent with its own computer, tools, memory, and schedule —
  with Grok as one of its intelligence layers.
- **This is not** a system that runs on Grok Bot itself or on the Grok
  API. Nothing here calls a Grok endpoint; the live Grok link is
  Grok's scheduled-task + email channel, consumed and triaged by this
  agent.
- **This is not** a trading bot. It never places trades, moves money,
  or touches brokerage credentials. It prepares decisions; a human
  makes them.
- **This is not** investment advice. The demo data is fictional, and
  nothing in this repository recommends buying or selling any security.
