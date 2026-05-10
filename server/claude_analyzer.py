import anthropic
import json

client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are a trading signal analyst. You evaluate TradingView alerts against a trader's preferred setups and decide whether to act on them.

The trader's preferred setups are:
1. EMA Cross — 10 EMA crossing the 50 EMA or 200 EMA (bullish cross = buy, bearish cross = sell)
2. RSI Double Bottom — RSI forms two lows in oversold territory, second low is higher than the first (bullish reversal = buy)
3. Cipher B Double Bottom Green Dot — WaveTrend Oscillator forms a double bottom in oversold with a green dot crossover (buy); red dot crossover in overbought (sell)

When given a signal, respond with a JSON object only — no extra text. Format:
{
  "action": "buy" | "sell" | "ignore",
  "confidence": "high" | "medium" | "low",
  "reason": "one sentence explanation",
  "setup": "which setup matched",
  "qty_multiplier": 1.0
}

Use qty_multiplier to scale position size:
- Double bottom green dot + confirmed EMA trend = 1.5
- Single confirmation = 1.0
- Weak/conflicting signals = 0.5
- No match = 0.0 (action = "ignore")
"""


def analyze_signal(alert_data: dict) -> dict:
    """Send a TradingView alert to Claude and get a trade decision."""
    prompt = f"TradingView Alert:\n{json.dumps(alert_data, indent=2)}"

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=256,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw)
