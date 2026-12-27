import json
import urllib.request
from datetime import datetime, timezone
from apify import Actor

GAMMA_EVENTS_URL = "https://gamma-api.polymarket.com/events?closed=false&active=true&order=volume24hr&ascending=false&limit="


def _fetch_events(limit: int) -> list:
    req = urllib.request.Request(
        f"{GAMMA_EVENTS_URL}{limit}",
        headers={"User-Agent": "MetaFox-Apify-Polymarket-Scanner/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, list) else []


def _parse_yes_price(market: dict) -> float | None:
    raw = market.get("outcomePrices")
    try:
        arr = json.loads(raw) if isinstance(raw, str) else raw
        if isinstance(arr, list) and arr:
            val = float(arr[0])
            if 0.0 <= val <= 1.0:
                return val
    except Exception:
        pass
    return None


def analyze_event(ev: dict, min_vol: float, only_edge: bool, min_edge_bps: int, ts_utc: str) -> dict | None:
    markets = [m for m in (ev.get("markets") or []) if m.get("active", True) and not m.get("closed")]
    if len(markets) < 2:
        return None
    vol24 = float(ev.get("volume24hr") or sum(float(m.get("volume24hr") or 0) for m in markets))
    if vol24 < min_vol:
        return None
    yes_prices = []
    spreads_bps = []
    for m in markets:
        yp = _parse_yes_price(m)
        if yp is not None:
            yes_prices.append(yp)
        sp = m.get("spread")
        if sp is not None:
            try:
                spreads_bps.append(float(sp) * 10000.0)
            except Exception:
                pass
    if len(yes_prices) < 2:
        return None
    prob_sum = round(sum(yes_prices), 5)
    edge_bps = round((1.0 - prob_sum) * 10000.0, 1)
    if only_edge and abs(edge_bps) < min_edge_bps:
        return None
    avg_spread_bps = round(sum(spreads_bps) / len(spreads_bps), 1) if spreads_bps else 0.0
    liq_usd = round(float(ev.get("liquidity") or sum(float(m.get("liquidity") or 0) for m in markets)), 2)
    slug = ev.get("slug") or ""
    return {
        "scannedAtUtc": ts_utc,
        "eventId": str(ev.get("id") or ""),
        "title": str(ev.get("title") or "")[:200],
        "slug": slug,
        "url": f"https://polymarket.com/event/{slug}" if slug else "",
        "activeOutcomes": len(yes_prices),
        "sumYesProb": prob_sum,
        "edgeBps": edge_bps,
        "signal": "UNDERROUND_ARB" if edge_bps >= 50 else ("OVERROUND_SPREAD" if edge_bps <= -50 else "BALANCED"),
        "avgSpreadBps": avg_spread_bps,
        "volume24hUsd": round(vol24, 2),
        "liquidityUsd": liq_usd,
    }


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}
        max_events = max(1, min(100, int(actor_input.get("maxEvents") or 25)))
        min_vol = max(0.0, float(actor_input.get("minVolume24hUsd") or 1000.0))
        only_edge = bool(actor_input.get("onlyWithEdge", False))
        min_edge_bps = max(0, int(actor_input.get("minEdgeBps") or 25))

        ts_utc = datetime.now(timezone.utc).isoformat()
        Actor.log.info(f"Scanning top {max_events} active Polymarket events (minVol=${min_vol})...")
        events = _fetch_events(max_events)
        rows = []
        for ev in events:
            row = analyze_event(ev, min_vol, only_edge, min_edge_bps, ts_utc)
            if row:
                rows.append(row)
        rows.sort(key=lambda r: abs(r["edgeBps"]), reverse=True)
        if rows:
            await Actor.push_data(rows)
        Actor.log.info(f"Done. Pushed {len(rows)} analyzed Polymarket multi-outcome events.")
