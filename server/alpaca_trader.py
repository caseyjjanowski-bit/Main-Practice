import os
import math
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

_client = None


def get_client() -> TradingClient:
    global _client
    if _client is None:
        _client = TradingClient(
            api_key=os.environ["ALPACA_API_KEY"],
            secret_key=os.environ["ALPACA_SECRET_KEY"],
            paper=True,
        )
    return _client


def get_qty(symbol: str, trade_usd: float, qty_multiplier: float) -> int:
    """Calculate share quantity based on current price and dollar amount."""
    client = get_client()
    asset = client.get_asset(symbol)
    # Get latest quote price via account snapshot
    snapshot = client.get_stock_latest_quote(symbol)
    price = float(snapshot[symbol].ask_price or snapshot[symbol].bid_price)
    qty = math.floor((trade_usd * qty_multiplier) / price)
    return max(qty, 1)


def place_order(symbol: str, signal: str, trade_usd: float, qty_multiplier: float) -> dict:
    """Place a market order. Returns order details."""
    client = get_client()

    side = OrderSide.BUY if signal == "buy" else OrderSide.SELL
    qty = get_qty(symbol, trade_usd, qty_multiplier)

    req = MarketOrderRequest(
        symbol=symbol,
        qty=qty,
        side=side,
        time_in_force=TimeInForce.DAY,
    )

    order = client.submit_order(req)
    return {
        "order_id": str(order.id),
        "symbol": order.symbol,
        "side": str(order.side),
        "qty": str(order.qty),
        "status": str(order.status),
    }


def get_position(symbol: str) -> dict | None:
    """Return current open position for a symbol, or None."""
    try:
        pos = get_client().get_open_position(symbol)
        return {"qty": str(pos.qty), "side": str(pos.side), "avg_entry": str(pos.avg_entry_price)}
    except Exception:
        return None
