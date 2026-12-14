# HackQuest submission — copy-paste fields
2026 Bittensor Global Hackathon · deadline 12 Jan 2027 23:59 UTC+8 (22:59 WIB)
https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon

## Project name
TaoSentinel — Bittensor Subnet Health Monitoring & Alerts

## Track
Track 2: Developer Tools & Infrastructure (Monitoring and analytics)

## Short description (one-liner)
Alert-first, zero-dependency, read-only monitoring for Bittensor subnets: explainable health scores, anomaly alerts (deregistration risk, EMA divergence, validator concentration/exodus), snapshot diffing and webhook-ready payloads — no wallet, no API key.

## Full description
Dashboards show subnet numbers; TaoSentinel tells you when something is wrong. It scores every subnet 0–100 (A–F) from six explainable components — emission share, pool liquidity, validator count, price-vs-EMA stability, miner saturation, and validator-stake decentralisation (HHI) — and fires severity-ranked alerts: LOW_EMISSION, THIN_LIQUIDITY, EMA_DIVERGENCE, VALIDATOR_CONCENTRATION, FEW_VALIDATORS, SATURATED, and composite DEREG_RISK. Snapshot diffing detects PRICE_DROP, EMISSION_DROP, VALIDATOR_EXODUS, and new/removed subnets between any two snapshots, with Slack/Discord-compatible webhook payloads and a critical-alert exit code for cron/CI gating. Live TAO price comes from the CoinGecko public API (no key); Finney chain status (block head, subnet lock cost, subnet-to-prune) uses the public Opentensor JSON-RPC endpoint with graceful offline fallback. Pure Python 3 stdlib — no pip install, no wallet, no signing, no paid APIs. 15 unit tests pass. Sample snapshot values are clearly labelled illustrative and schema-compatible with taostats/indexer exports.

## Tech stack
Python 3 (standard library only), CoinGecko public API, Bittensor Finney JSON-RPC (public endpoint), HTML report generator, unittest

## Links
- GitHub repo: https://github.com/denyrich/taosentinel
- Demo video: demo/demo.mp4 in repo (31s) — upload to YouTube and paste URL here: [PENDING Deny upload]
- Live demo: run `python3 -m taosentinel analyze` (no hosted demo; CLI tool)

## Pitch / GTM (short pitch field)
Problem: with 100+ subnets, owners/validators/miners discover deregistration risk, EMA divergence or validator exodus after the damage; explorers are dashboards nobody remembers to open. TaoSentinel pages you instead. Wedge: free open-source CLI in cron/CI, zero install, zero keys, landing in subnet ops runbooks and Discords. Monetisation: hosted alerting tier (watchlists, Telegram/Discord delivery, historical diffs) $9–29/mo per team; paid taostats tiers prove willingness to pay for subnet data. Roadmap: keyless live snapshots via subnetInfo SCALE decoding → hosted watcher → metagraph anomaly detection (weight-copying) → alert API.

## Disclosure (pre-existing work)
Greenfield: built during the hackathon window starting 14 Dec 2026. No pre-existing code reused. Sample snapshot data is illustrative, labelled as such in repo and README.

## Demo video script (if re-recording with voice, ~90s)
1. (0:00) "TaoSentinel — subnet monitoring that alerts you, not another dashboard."
2. (0:10) Run `analyze`: ranked health scores with grades.
3. (0:30) Run `alerts`: critical EMA divergence first, dereg-risk logic.
4. (0:50) Run `diff` prev vs now: price drop, emission drop, removed subnet.
5. (1:10) Run `price` (live) + tests passing. "Zero dependencies, no wallet, no key."
6. (1:25) GTM line + repo URL.
