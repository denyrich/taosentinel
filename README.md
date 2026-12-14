# 🛡 TaoSentinel — Bittensor Subnet Health Monitoring & Alerts

**2026 Bittensor Global Hackathon (HackQuest) — Track 2: Developer Tools & Infrastructure**
Built during the hackathon window (started 14 Dec 2026). Greenfield, open-source (MIT).

Dashboards show you subnet numbers. **TaoSentinel tells you when something is wrong** —
an alert-first, zero-dependency, read-only monitoring tool for subnet owners, validators,
miners and alpha holders. No wallet, no signing, no API key, no `pip install`.

## What it does

- **Explainable health score (0–100, A–F)** per subnet from 6 weighted components:
  emission share (25), pool liquidity (25), validator count (15), price-vs-EMA
  stability (15), miner saturation (10), validator-stake decentralisation via HHI (10).
  Every score ships its component breakdown — no black box.
- **Anomaly alerts**: `LOW_EMISSION`, `THIN_LIQUIDITY`, `EMA_DIVERGENCE`,
  `VALIDATOR_CONCENTRATION`, `FEW_VALIDATORS`, `SATURATED`, and composite
  `DEREG_RISK` (low emission + thin liquidity = prune candidate).
- **Snapshot diffing** — the monitoring primitive: `PRICE_DROP`, `EMISSION_DROP`,
  `VALIDATOR_EXODUS`, `NEW_SUBNET`, `REMOVED_SUBNET` between any two snapshots.
  Cron it, diff hourly, pipe `--webhook-payload` JSON to Slack/Discord/Telegram.
- **Live TAO price** from the CoinGecko public API (no key).
- **Finney chain status** via the public Opentensor JSON-RPC endpoint (block head,
  subnet lock cost, subnet-to-prune) with graceful offline fallback.
- **HTML report** generator for sharing a one-page health overview.
- Output as table / JSON / CSV for piping into other tools. Exit code 1 when a
  critical alert fires, so CI/cron can gate on it.

## Quick start

```bash
git clone https://github.com/denyrich/taosentinel && cd taosentinel
python3 -m taosentinel analyze                 # ranked health table (sample snapshot)
python3 -m taosentinel alerts                  # anomaly alerts, critical first
python3 -m taosentinel diff data/sample_snapshot_prev.json data/sample_snapshot.json
python3 -m taosentinel price                   # live TAO/USD (CoinGecko public)
python3 -m taosentinel chain                   # Finney RPC: head, lock cost, prune target
python3 -m taosentinel report --out report.html
python3 -m unittest discover -s tests          # 15 tests
```

Python 3.10+, standard library only.

## Data sources (honest labels)

| Source | Key? | Status |
|---|---|---|
| CoinGecko public API | no | ✅ live, verified 14 Dec 2026 ($148.72) |
| Finney JSON-RPC `entrypoint-finney.opentensor.ai:443` | no | ⚠️ implemented; unreachable from some sandboxed networks (egress-proxy SSL timeout) — short timeout + clear error, snapshot commands unaffected |
| Snapshot JSON (`data/sample_snapshot.json`) | — | ⚠️ **sample values, illustrative** — schema-compatible with taostats/indexer exports; drop in a real export via `--snapshot` |
| Taostats API | paid token | deliberately **not** a dependency |

Snapshot schema: `netuid, name, price_tao, ema_price_tao, emission_pct, pool_tao,
validators, miners, max_uids, validator_stakes[]` (all but `netuid` optional —
missing fields score neutrally and are visible in the component breakdown).

## Architecture

```
taosentinel/core.py       scoring, alerts, diffing, webhook payload (pure, tested)
taosentinel/providers.py  CoinGecko / Finney RPC / snapshot loader (read-only)
taosentinel/cli.py        analyze | alerts | diff | report | price | chain
data/                     labelled sample snapshots (current + previous for diff demo)
tests/                    15 unit tests, stdlib unittest
demo/                     headless demo-video generator + demo.mp4 (31s)
```

## Pitch / go-to-market

- **Problem**: 100+ subnets, dTAO alpha prices, emission and validator sets move
  constantly. Owners/validators discover deregistration risk, EMA divergence or
  validator exodus *after* the damage. Existing explorers are dashboards you must
  remember to open; nobody pages you.
- **Users**: subnet owners (prune-risk early warning), validators (concentration /
  exodus), miners (saturation before burning registration), alpha holders
  (liquidity + divergence before trading).
- **Wedge**: free open-source CLI that runs anywhere in cron/CI in 10 seconds —
  zero install, zero keys. Land in subnet Discords/ops runbooks first.
- **Monetisation**: hosted alerting tier (multi-subnet watchlists, Telegram/Discord
  delivery, historical diffs, SLA) at $9–29/mo per team; free CLI stays free.
  Comparable spend already exists (paid taostats API tiers).
- **Roadmap**: direct `subnetInfo_getAllDynamicInfo` SCALE decoding for keyless
  live snapshots → hosted watcher → per-validator metagraph anomaly detection
  (weight-copying signals) → alert API for other dev tools.

## Safety

Read-only by design: no wallet, no keys, no signing, no transactions, no paid APIs.
Not financial advice.
