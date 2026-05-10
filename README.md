# TradingView → Claude → Alpaca Bot

Receives TradingView alerts via webhook, has Claude analyze them against your preferred setups, and places paper trades on Alpaca.

## Setups monitored
- **EMA Cross** — 10 EMA crossing the 50 or 200 EMA
- **RSI Double Bottom** — Two RSI lows in oversold zone, second higher than first
- **Cipher B Double Bottom** — WaveTrend double bottom green dot (buy) / red dot (sell)

## Quick start

### 1. Install dependencies
```bash
cd server
pip install -r requirements.txt
```

### 2. Configure keys
```bash
cp .env.example .env
# Edit .env and fill in your keys
```

Keys needed:
- `ANTHROPIC_API_KEY` — from console.anthropic.com
- `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` — from alpaca.markets (Paper Trading tab)

### 3. Run the server
```bash
cd server
python app.py
```

### 4. Expose with ngrok (free)
```bash
# Install: https://ngrok.com/download
ngrok http 5000
# Copy the HTTPS URL shown (e.g. https://abc123.ngrok.io)
```

### 5. Add TradingView alerts
1. Open a chart on TradingView
2. Add the Pine Script from `pine_scripts/` as an indicator
3. Create an alert → set **Webhook URL** to `https://your-ngrok-url/webhook`
4. Set the alert message to the JSON from the Pine Script `alertcondition`

## Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/webhook` | POST | Receives TradingView alerts |
| `/health` | GET | Server status |
| `/trades` | GET | Last 50 trade decisions |

## Safety
- `DRY_RUN=true` in `.env` logs all signals but never places real orders — **start here**
- Set `DRY_RUN=false` only when you're confident in the setup
- `TRADE_SIZE_USD` controls max dollars per trade
