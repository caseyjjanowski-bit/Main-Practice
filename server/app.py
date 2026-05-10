"""
TradingView → Claude → Alpaca webhook server.

Run:
    pip install -r requirements.txt
    cp ../.env.example ../.env   # fill in your keys
    python app.py

Then expose locally with ngrok:
    ngrok http 5000
Paste the ngrok HTTPS URL into your TradingView alert webhook field.
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv(Path(__file__).parent.parent / ".env")

from claude_analyzer import analyze_signal
from alpaca_trader import get_position, place_order

app = Flask(__name__)

LOG_PATH = Path(__file__).parent.parent / "logs" / "trades.jsonl"
LOG_PATH.parent.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

TRADE_SIZE_USD = float(os.getenv("TRADE_SIZE_USD", "500"))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")


def _log_event(event: dict):
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(event) + "\n")


@app.route("/webhook", methods=["POST"])
def webhook():
    # Optional secret verification
    if WEBHOOK_SECRET:
        incoming = request.args.get("secret") or request.headers.get("X-Webhook-Secret", "")
        if incoming != WEBHOOK_SECRET:
            return jsonify({"error": "unauthorized"}), 401

    try:
        alert = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "invalid JSON"}), 400

    if not alert or "symbol" not in alert:
        return jsonify({"error": "missing symbol"}), 400

    symbol = alert["symbol"].upper().replace(".", "/")  # e.g. AAPL or BTC/USD
    log.info("Received alert: %s", alert)

    # Ask Claude whether to trade
    try:
        decision = analyze_signal(alert)
    except Exception as e:
        log.error("Claude error: %s", e)
        return jsonify({"error": "claude_error", "detail": str(e)}), 500

    log.info("Claude decision: %s", decision)

    result = {
        "timestamp": datetime.utcnow().isoformat(),
        "alert": alert,
        "decision": decision,
        "order": None,
        "dry_run": DRY_RUN,
    }

    if decision.get("action") in ("buy", "sell") and decision.get("confidence") in ("high", "medium"):
        qty_mult = float(decision.get("qty_multiplier", 1.0))

        if DRY_RUN:
            log.info("DRY RUN — would place %s on %s (multiplier %.1f)", decision["action"], symbol, qty_mult)
            result["order"] = {"dry_run": True, "action": decision["action"], "symbol": symbol}
        else:
            # Skip if we already have a position in the same direction
            pos = get_position(symbol)
            if pos and pos["side"].lower() == decision["action"]:
                log.info("Already in %s position on %s — skipping", pos["side"], symbol)
                result["order"] = {"skipped": "already_in_position", "position": pos}
            else:
                try:
                    order = place_order(symbol, decision["action"], TRADE_SIZE_USD, qty_mult)
                    result["order"] = order
                    log.info("Order placed: %s", order)
                except Exception as e:
                    log.error("Alpaca order error: %s", e)
                    result["order"] = {"error": str(e)}
    else:
        log.info("Signal ignored by Claude: %s", decision.get("reason"))

    _log_event(result)
    return jsonify(result), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "dry_run": DRY_RUN}), 200


@app.route("/trades", methods=["GET"])
def trades():
    if not LOG_PATH.exists():
        return jsonify([]), 200
    events = [json.loads(line) for line in LOG_PATH.read_text().splitlines() if line.strip()]
    return jsonify(events[-50:]), 200  # last 50 trades


if __name__ == "__main__":
    mode = "DRY RUN" if DRY_RUN else "LIVE TRADING"
    log.info("Starting server in %s mode on port 5000", mode)
    app.run(host="0.0.0.0", port=5000, debug=False)
