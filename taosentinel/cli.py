"""TaoSentinel CLI: analyze | alerts | diff | report | price | chain"""
from __future__ import annotations
import argparse, csv, html, io, json, sys
from .core import analyze, all_alerts, diff_snapshots, webhook_payload
from .providers import load_snapshot, tao_price_usd, chain_status, ProviderError

DEFAULT = "data/sample_snapshot.json"

def _safe(raw, key):
    try:
        x = float(raw.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0
    return x if x == x and abs(x) != float("inf") and x > 0 else 0.0

def _table(rows):
    print(f"{'SN':>4} {'name':<22} {'score':>6} {'gr':<3} {'emis%':>7} {'pool τ':>10} {'price τ':>9} alerts")
    for s, raw in rows:
        print(f"{s.netuid:>4} {s.name[:22]:<22} {s.score:>6} {s.grade:<3} "
              f"{_safe(raw, 'emission_pct'):>7.3f} {_safe(raw, 'pool_tao'):>10,.0f} "
              f"{_safe(raw, 'price_tao'):>9.4f} {len(s.alerts)}")

def cmd_analyze(a):
    snap = load_snapshot(a.snapshot)
    scored = analyze(snap)
    by_uid = {int(s["netuid"]): s for s in snap}
    if a.format == "json":
        print(json.dumps([{"netuid": s.netuid, "name": s.name, "score": s.score,
                           "grade": s.grade, "components": s.components,
                           "alerts": [x.code for x in s.alerts]} for s in scored], indent=2))
    elif a.format == "csv":
        w = csv.writer(sys.stdout); w.writerow(["netuid", "name", "score", "grade", "alerts"])
        for s in scored: w.writerow([s.netuid, s.name, s.score, s.grade, ";".join(x.code for x in s.alerts)])
    else:
        _table([(s, by_uid[s.netuid]) for s in scored[:a.limit]])
    return 0

def cmd_alerts(a):
    alerts = all_alerts(load_snapshot(a.snapshot))
    if a.webhook_payload:
        print(json.dumps(webhook_payload(alerts), indent=2)); return 0
    for x in alerts: print(f"[{x.severity.upper():8}] SN{x.netuid:<4} {x.code:<26} {x.message}")
    print(f"\n{len(alerts)} alert(s)")
    return 1 if any(x.severity == "critical" for x in alerts) else 0

def cmd_diff(a):
    alerts = diff_snapshots(load_snapshot(a.old), load_snapshot(a.new))
    for x in alerts: print(f"[{x.severity.upper():8}] SN{x.netuid:<4} {x.code:<20} {x.message}")
    print(f"\n{len(alerts)} change alert(s)")
    return 1 if any(x.severity == "critical" for x in alerts) else 0

def cmd_report(a):
    snap = load_snapshot(a.snapshot); scored = analyze(snap)
    try: price = tao_price_usd(timeout=6)
    except ProviderError: price = None
    rows = "".join(
        f"<tr><td>{s.netuid}</td><td>{html.escape(s.name)}</td><td>{s.score}</td><td>{s.grade}</td>"
        f"<td>{html.escape(', '.join(x.code for x in s.alerts) or '—')}</td></tr>" for s in scored)
    change = price.get("usd_24h_change") if price else None
    price_line = (f"TAO ${price['usd']:,.2f} ({change:+.2f}% 24h, CoinGecko public)"
                  if price and isinstance(change, (int, float))
                  else f"TAO ${price['usd']:,.2f} (CoinGecko public)" if price
                  else "TAO price unavailable (offline)")
    doc = (f"<!doctype html><meta charset=utf-8><title>TaoSentinel report</title>"
           f"<style>body{{font-family:system-ui;margin:2rem;background:#0b0f14;color:#e6edf3}}"
           f"table{{border-collapse:collapse}}td,th{{border:1px solid #30363d;padding:.4rem .7rem}}</style>"
           f"<h1>🛡 TaoSentinel subnet health report</h1><p>{html.escape(price_line)}</p>"
           f"<table><tr><th>SN</th><th>Name</th><th>Score</th><th>Grade</th><th>Alerts</th></tr>{rows}</table>"
           f"<p>Read-only analytics. Not financial advice.</p>")
    with open(a.out, "w") as f: f.write(doc)
    print(f"wrote {a.out} ({len(scored)} subnets)")
    return 0

def cmd_price(a):
    print(json.dumps(tao_price_usd(), indent=2)); return 0

def cmd_chain(a):
    try:
        print(json.dumps(chain_status(timeout=a.timeout), indent=2)); return 0
    except ProviderError as e:
        print(f"Finney RPC unreachable from this network ({e}).\n"
              "Snapshot commands (analyze/alerts/diff/report) work fully offline.", file=sys.stderr)
        return 2

def main(argv=None):
    p = argparse.ArgumentParser(prog="taosentinel", description="Bittensor subnet health monitoring & alerts (read-only)")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in [("analyze", cmd_analyze), ("alerts", cmd_alerts), ("report", cmd_report)]:
        sp = sub.add_parser(name); sp.add_argument("--snapshot", default=DEFAULT); sp.set_defaults(fn=fn)
        if name == "analyze":
            sp.add_argument("--format", choices=["table", "json", "csv"], default="table")
            sp.add_argument("--limit", type=int, default=50)
        if name == "alerts": sp.add_argument("--webhook-payload", action="store_true")
        if name == "report": sp.add_argument("--out", default="report.html")
    sp = sub.add_parser("diff"); sp.add_argument("old"); sp.add_argument("new"); sp.set_defaults(fn=cmd_diff)
    sub.add_parser("price").set_defaults(fn=cmd_price)
    sp = sub.add_parser("chain"); sp.add_argument("--timeout", type=float, default=10); sp.set_defaults(fn=cmd_chain)
    a = p.parse_args(argv)
    if getattr(a, "limit", 1) < 1:
        print("error: --limit must be >= 1", file=sys.stderr); return 2
    try: return a.fn(a)
    except (ProviderError, FileNotFoundError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr); return 2

if __name__ == "__main__":
    raise SystemExit(main())
