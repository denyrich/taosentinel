"""Read-only data providers. No wallet, no keys, no signing, ever.

- CoinGecko public API (no key): live TAO/USD price.
- Finney JSON-RPC (public Opentensor endpoint, no key): chain head, lock
  cost, subnet-to-prune. NOTE: unreachable from some sandboxed networks
  (egress proxy SSL timeout observed 2026-12-14); every call has a short
  timeout and raises ProviderError so the CLI can fall back to snapshots.
- Snapshot JSON files: export from taostats / your own indexer, or the
  bundled labelled sample in data/. Taostats' API needs a paid token, so
  TaoSentinel deliberately does not depend on it.
"""
from __future__ import annotations
import json, urllib.request, urllib.error

FINNEY_RPC = "https://entrypoint-finney.opentensor.ai:443"
COINGECKO = ("https://api.coingecko.com/api/v3/simple/price"
             "?ids=bittensor&vs_currencies=usd&include_24hr_change=true")

class ProviderError(RuntimeError): pass

def _get_json(url, timeout=10):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "taosentinel/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:
        raise ProviderError(f"GET {url} failed: {e}") from e

def tao_price_usd(timeout=10) -> dict:
    d = _get_json(COINGECKO, timeout).get("bittensor") or {}
    if "usd" not in d: raise ProviderError("CoinGecko response missing price")
    return {"usd": d["usd"], "usd_24h_change": d.get("usd_24h_change"), "source": "coingecko-public"}

def rpc(method, params=None, timeout=10, endpoint=FINNEY_RPC):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}).encode()
    try:
        req = urllib.request.Request(endpoint, data=body,
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": "taosentinel/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
    except Exception as e:
        raise ProviderError(f"RPC {method} failed: {e}") from e
    if "error" in d: raise ProviderError(f"RPC {method} error: {d['error']}")
    return d.get("result")

def chain_status(timeout=10) -> dict:
    head = rpc("chain_getHeader", timeout=timeout) or {}
    lock_rao = rpc("subnetInfo_getLockCost", timeout=timeout)
    prune = rpc("subnetInfo_getSubnetToPrune", timeout=timeout)
    return {"block": int(head.get("number", "0x0"), 16) if head else None,
            "subnet_lock_cost_tao": (lock_rao / 1e9) if isinstance(lock_rao, (int, float)) else lock_rao,
            "subnet_to_prune": prune, "source": "finney-rpc-public"}

def load_snapshot(path) -> list[dict]:
    try:
        with open(path) as f: data = json.load(f)
    except json.JSONDecodeError as e:
        raise ProviderError(f"{path}: invalid JSON: {e}") from e
    rows = data.get("subnets") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ProviderError(f"{path}: expected non-empty subnet list")
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or "netuid" not in r:
            raise ProviderError(f"{path}: row missing netuid: {r!r}")
        uid = r["netuid"]
        if isinstance(uid, bool) or not isinstance(uid, int) or uid < 0:
            raise ProviderError(f"{path}: invalid netuid: {uid!r}")
        if uid in seen:
            raise ProviderError(f"{path}: duplicate netuid: {uid}")
        seen.add(uid)
    return rows
