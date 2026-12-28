# AlphaDesk Quant — Risk, Compliance & Non-Advisory Guardrails

1. **Software, Not Financial Advice**: AlphaDesk Quant is an analytical backtesting, statistical evaluation, and execution-journaling tool. No outputs, ML probabilities, EV grades, or AI Consultant responses constitute financial, investment, or trading advice.
2. **Execution Safety Default**: `ALPHADESK_LIVE_EXECUTION_ENABLED=false` is enforced by default. No exchange trading API keys are stored or required for full operation.
3. **Statistical Integrity**:
   - Strategies with fewer than `30` trades trigger automatic small-sample warnings.
   - Out-of-sample Walk-Forward degradation flags potential overfitting or regime shifts.
   - No guaranteed profitability claims are permitted in UI copy or AI Consultant outputs.
4. **Public Data Compliance**: Only sanctioned public market data endpoints and official public archive buckets (`data.binance.vision`, OKX/Hyperliquid/Binance public REST/WS) are accessed.
