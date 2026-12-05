# config/demo — DEMO configuration

Everything in this directory is **demonstration data only**.

- `watchlist.json` — a fictional watchlist. Every ticker is prefixed
  `DEMO`; no real company, position, price, or cost appears anywhere.
  Use it to exercise the tools and the watch-state format.
- `weather_sites.json` — three example locations for
  `tools/weather_dual_compare.py`. Replace with your own sites.
- `state_example.json` — the shape of a watch-state file: what fired,
  when, and what is still pending. The state file, not a chat message,
  is the authoritative record.
- `grok_trial_rubric.md` — the four measures (timeliness, format
  compliance, leak count, rumour hit rate) and the go/no-go decision
  rule for the Grok/X intelligence layer.

To run the demo, copy this directory to `config/local/` (git-ignored)
and edit the copies. Nothing here connects to a real account, a real
broker, or a real portfolio.
