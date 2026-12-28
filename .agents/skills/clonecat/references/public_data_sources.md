# Curated Sovereign Free Primary Data Sources (`$0/mo`)

Reference registry for `clonecat` reconstructions so cloned subsystems rely on authoritative public
feeds instead of brittle scraping.

## Macro Economics & Central Banks (ForexFactory Alternative -> `MacroPulse`)
- **US Macro Series & Releases**: FRED (`api.stlouisfed.org` — free API key), BLS (`bls.gov/schedule`), BEA (`bea.gov`), Federal Reserve Press RSS (`federalreserve.gov/feeds/press_monetary.xml`).
- **Eurozone / UK / Japan / Global**: ECB Press RSS (`ecb.europa.eu/rss/press.html`), Eurostat (`ec.europa.eu/eurostat`), ONS UK (`ons.gov.uk`), Bank of England, Bank of Japan, OECD Data API, StatsSA (`statssa.gov.za`) & SARB (`resbank.co.za`) for ZAR macro.
- **Consensus & Schedule Mirrors**: Disk-cached + rate-limited multi-mirror weekly JSON schedules with graceful static recurring schedule fallback (FOMC/CPI/NFP/PCE).

## Crypto Market Data & Derivatives (Coinglass / TradingView Alt -> `DerivPulse` / `ChartForge`)
- **Historical Bulk OHLCV & AggTrades**: `data.binance.vision` (S3 public static archives, globally accessible).
- **Live Spot/Perp Tickers, Funding, Open Interest & Orderbooks**: Public REST & WebSocket APIs from OKX, Hyperliquid L1 (`api.hyperliquid.xyz/info`), Bybit v5, Coinbase Exchange, Kraken, and Binance (geo-routed).
- **Options IV / Max Pain / GEX**: Deribit Public API (`deribit.com/api/v2/public/*`, zero auth required).

## On-Chain, Stablecoins & Crypto News (`WhaleLens`)
- **TVL, Stablecoin Flows & CEX Transparency**: DefiLlama Public API (`api.llama.fi`, `stablecoins.llama.fi`).
- **Bitcoin Mempool & Fees**: `mempool.space/api/v1/*`.
- **Sentiment**: Alternative.me Fear & Greed API (`api.alternative.me/fng/`).
- **Crypto News Wire**: Public RSS feeds (CoinTelegraph, CoinDesk, Decrypt, CryptoSlate, The Block, Federal Reserve).

## Web Analytics & Product Telemetry (Plausible / PostHog Lite -> `PulseMetrics`)
- First-party `< 2 KB` cookieless `navigator.sendBeacon` JS snippet writing to DuckDB / Firestore / SQLite with daily rollups and zero third-party cookies.
