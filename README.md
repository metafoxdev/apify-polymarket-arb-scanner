# Polymarket Arbitrage & Spread Scanner (Apify Actor)

Scans live active **Polymarket** multi-outcome prediction markets in real time to detect:

- **Sum-of-YES Underround Arbitrage (`edgeBps > 0`)**: Markets where total implied probability sums below `1.00`.
- **Overround / Wide Spreads (`edgeBps < 0`)**: Overpriced multi-outcome books for liquidity provision or shorting opportunities.
- **24h Volume, Liquidity & Average Spread (bps)** for every event.

## Output Schema

Each dataset row contains:
- `scannedAtUtc`
- `eventId`, `title`, `slug`, `url`
- `activeOutcomes`
- `sumYesProb`, `edgeBps`, `signal` (`UNDERROUND_ARB` | `OVERROUND_SPREAD` | `BALANCED`)
- `avgSpreadBps`, `volume24hUsd`, `liquidityUsd`

## Zero-Key Live API Alternative (`x402` / `MCP`)

Also available as an instant zero-key pay-per-call API (`$0.05 USDC` on Base) and Remote MCP Server:
- Storefront: https://metafox.dev/x402/docs
- Remote MCP: `https://metafox.dev/x402/mcp`
