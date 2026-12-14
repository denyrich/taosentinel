"""TaoSentinel core: subnet health scoring, anomaly alerts, snapshot diffing.

Pure stdlib, read-only. A *snapshot* is a list of subnet dicts:
  netuid, name, price_tao (alpha price in TAO), ema_price_tao,
  emission_pct (share of network emission, 0-100), pool_tao (liquidity),
  validators, miners, max_uids, validator_stakes (list of TAO, optional)
Missing optional fields degrade gracefully (component scored neutrally and
flagged in the explanation) instead of crashing.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field, asdict

@dataclass
class Alert:
    netuid: int
    code: str
    severity: str  # info | warn | critical
    message: str
    value: float | None = None

@dataclass
class Scored:
    netuid: int
    name: str
    score: float
    grade: str
    components: dict = field(default_factory=dict)
    alerts: list = field(default_factory=list)

def _clamp(x, lo=0.0, hi=100.0): return max(lo, min(hi, x))

def hhi(stakes):
    """Herfindahl-Hirschman concentration of validator stake, 0..1."""
    total = sum(stakes or [])
    if not total: return None
    return sum((s / total) ** 2 for s in stakes)

def grade(score):
    return "A" if score >= 80 else "B" if score >= 65 else "C" if score >= 50 else "D" if score >= 35 else "F"

def score_subnet(sn: dict) -> Scored:
    """Explainable 0-100 health score. Weights sum to 100."""
    comp, alerts = {}, []
    uid, name = int(sn["netuid"]), str(sn.get("name") or f"SN{sn['netuid']}")

    # Emission share (25): log scale, 2%+ of network emission = full marks.
    em = float(sn.get("emission_pct") or 0)
    comp["emission"] = round(_clamp(25 * math.log10(1 + em) / math.log10(3), hi=25), 2)
    if em < 0.05:
        alerts.append(Alert(uid, "LOW_EMISSION", "warn",
                            f"emission share {em:.3f}% — near deregistration territory", em))

    # Liquidity (25): log scale on pool TAO, 10k TAO = full marks.
    pool = float(sn.get("pool_tao") or 0)
    comp["liquidity"] = round(_clamp(25 * math.log10(1 + pool) / 4, hi=25), 2)
    if pool < 500:
        alerts.append(Alert(uid, "THIN_LIQUIDITY", "warn",
                            f"pool only {pool:,.0f} TAO — slippage risk on alpha trades", pool))

    # Validator set (15): count saturating at 64.
    vals = int(sn.get("validators") or 0)
    comp["validators"] = round(_clamp(15 * vals / 64, hi=15), 2)
    if vals and vals < 16:
        alerts.append(Alert(uid, "FEW_VALIDATORS", "warn",
                            f"only {vals} validators — consensus is fragile", vals))

    # Miner saturation (10): full-but-not-capped is healthiest.
    miners, cap = int(sn.get("miners") or 0), int(sn.get("max_uids") or 256)
    ratio = miners / cap if cap else 0
    comp["saturation"] = round(_clamp(10 * (1 - abs(ratio - 0.85)), hi=10), 2)
    if ratio >= 0.98:
        alerts.append(Alert(uid, "SATURATED", "info",
                            f"{miners}/{cap} UIDs filled — new miners face burn/queue", ratio))

    # Price vs EMA divergence (15): spot far from EMA = unstable/manipulable.
    price, ema = float(sn.get("price_tao") or 0), float(sn.get("ema_price_tao") or 0)
    if price and ema:
        div = abs(price - ema) / ema
        comp["price_stability"] = round(_clamp(15 * (1 - div * 2), hi=15), 2)
        if div > 0.20:
            alerts.append(Alert(uid, "EMA_DIVERGENCE", "critical" if div > 0.4 else "warn",
                                f"spot {price:.4f}τ vs EMA {ema:.4f}τ ({div:.0%} divergence)", div))
    else:
        comp["price_stability"] = 7.5  # neutral when unknown, never silently 0/full

    # Validator concentration (10) via HHI of stakes.
    conc = hhi(sn.get("validator_stakes"))
    if conc is None:
        comp["decentralisation"] = 5.0
    else:
        comp["decentralisation"] = round(_clamp(10 * (1 - conc), hi=10), 2)
        if conc > 0.25:
            alerts.append(Alert(uid, "VALIDATOR_CONCENTRATION", "warn",
                                f"validator stake HHI {conc:.2f} — a few validators dominate", conc))

    score = round(sum(comp.values()), 1)
    if em < 0.05 and pool < 500:
        alerts.append(Alert(uid, "DEREG_RISK", "critical",
                            "low emission AND thin liquidity — prune candidate", score))
    return Scored(uid, name, score, grade(score), comp, alerts)

def analyze(snapshot: list[dict]) -> list[Scored]:
    return sorted((score_subnet(s) for s in snapshot), key=lambda s: -s.score)

def all_alerts(snapshot):
    out = []
    for s in analyze(snapshot): out.extend(s.alerts)
    order = {"critical": 0, "warn": 1, "info": 2}
    return sorted(out, key=lambda a: (order[a.severity], a.netuid))

def diff_snapshots(old: list[dict], new: list[dict],
                   price_drop=0.15, emission_drop=0.30) -> list[Alert]:
    """Change alerts between two snapshots — the monitoring primitive."""
    o = {int(s["netuid"]): s for s in old}
    n = {int(s["netuid"]): s for s in new}
    alerts = []
    for uid in sorted(n.keys() - o.keys()):
        alerts.append(Alert(uid, "NEW_SUBNET", "info", f"SN{uid} appeared in snapshot"))
    for uid in sorted(o.keys() - n.keys()):
        alerts.append(Alert(uid, "REMOVED_SUBNET", "critical", f"SN{uid} disappeared (deregistered?)"))
    for uid in sorted(o.keys() & n.keys()):
        op, np_ = float(o[uid].get("price_tao") or 0), float(n[uid].get("price_tao") or 0)
        if op and np_ and (np_ - op) / op <= -price_drop:
            alerts.append(Alert(uid, "PRICE_DROP", "warn",
                                f"alpha price {op:.4f}τ → {np_:.4f}τ ({(np_-op)/op:.0%})", np_))
        oe, ne = float(o[uid].get("emission_pct") or 0), float(n[uid].get("emission_pct") or 0)
        if oe and (ne - oe) / oe <= -emission_drop:
            alerts.append(Alert(uid, "EMISSION_DROP", "warn",
                                f"emission share {oe:.3f}% → {ne:.3f}% ({(ne-oe)/oe:.0%})", ne))
        ov, nv = int(o[uid].get("validators") or 0), int(n[uid].get("validators") or 0)
        if ov and nv < ov * 0.8:
            alerts.append(Alert(uid, "VALIDATOR_EXODUS", "critical",
                                f"validators {ov} → {nv}", nv))
    return alerts

def webhook_payload(alerts, source="taosentinel"):
    """Slack/Discord-compatible payload. Dry-run by default: caller sends."""
    lines = [f"[{a.severity.upper()}] SN{a.netuid} {a.code}: {a.message}" for a in alerts]
    return {"source": source, "text": "\n".join(lines) or "TaoSentinel: no alerts",
            "alerts": [asdict(a) for a in alerts]}
