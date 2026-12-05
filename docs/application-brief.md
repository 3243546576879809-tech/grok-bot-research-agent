# Application brief — grok-bot-research-agent

One page, for the Grok for Builders application. Repository:
https://github.com/3243546576879809-tech/grok-bot-research-agent

## The project in three sentences

This is an autonomous investment-research agent built on the Grok Bot
pattern — an AI that lives on its own computer and does real work. On
a schedule it gathers its own market data, filings, and news, checks
each covered company against written rules, remembers what it already
reported, and delivers each finding to its own topic channel. Grok is
its eyes on X: scheduled Grok scans of social chatter, delivered by
email and triaged by the agent under a dated evaluation framework.

## Why this fits Grok for Builders

- **Category: Builder.** This is a one-person build, not a company and
  not an open-source maintenance role. The applicant builds and runs
  the agent himself.
- **It builds with Grok, not just on Grok.** Grok is a working part of
  the system — the X/social intelligence layer — with its own evidence
  rules, routing, and evaluation. The project exists to make that
  layer useful and to keep it honest.
- **It is the Grok Bot shape.** An agent with its own computer,
  tools, memory, schedule, and delivery channels, doing real daily
  work — the same pattern Grok Bot itself is built on, implemented
  here as a reference system.

## What Grok does in the system

- Three scheduled scans of X a day, across five topics (flagship-model
  chatter, a daily news digest, AI-compute supply, a biotech name,
  overseas sentiment), delivered by email.
- The agent triages every item: duplicates dropped, matches
  re-published from the agent's own source, rumours quarantined as
  unconfirmed and kept out of published products.
- Evidence discipline: Grok output is a paraphrase, not a direct
  reading of the source post, so it is graded half a step lower, and
  no alert may rest on Grok evidence alone.

## What is verifiably running today

- Scheduled Grok scans of X, three slots a day, five topics, delivered
  by email and triaged by the agent.
- A daily morning digest and an hourly breaking-news patrol.
- Per-topic price-band watches (30-minute intraday checks, close
  checks after the bell) with state files that prevent repeat alerts.
- Three working tools, all free and keyless: a unified quote pull, an
  HKEX filings lookup, and a dual-source weather check — in `tools/`,
  with their readmes.
- A dated Grok evaluation — **10 December 2026** — scored on four
  measures: on-time delivery, format compliance, duplicates missed,
  and how often quarantined rumours later checked out. The rubric is
  `config/demo/grok_trial_rubric.md`. If the layer fails, it is
  cancelled and the agent's own collection carries on unchanged.

## Honest scope notes

- This system does **not** run on Grok Bot itself or on the Grok API.
  Nothing in the repo calls a Grok endpoint. The live Grok link is
  Grok's scheduled-task + email channel, consumed and triaged by this
  agent. The project is a reference implementation of the same
  pattern, with Grok as one intelligence layer.
- It is **not** a trading bot. It never places trades, moves money, or
  touches brokerage credentials. It prepares decisions; a human makes
  them.
- It is **not** investment advice. All configuration in the repo is
  fictional demo data (tickers prefixed `DEMO`); no real positions,
  costs, or account details appear anywhere.
- The applicant does not code. The value of the project is the system
  design — the schedule, the written rules, the memory discipline, the
  evidence grading, and the evaluation framework — plus the small
  real tools that support it.
