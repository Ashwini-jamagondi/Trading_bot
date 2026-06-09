"""
Order placement logic for Binance Futures Testnet.

Provides a clean OrderManager class that:
- Accepts validated order parameters
- Constructs the appropriate API payload
- Returns a structured OrderResult
- Logs all activity
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceClient, BinanceAPIError, BinanceNetworkError
from .logging_config import get_logger
from .validators import validate_order_params

logger = get_logger("orders")


@dataclass
class OrderResult:
    """Structured representation of an order response."""

    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    stop_price: Optional[str] = None
    status: Optional[str] = None
    time_in_force: Optional[str] = None
    raw_response: Dict[str, Any] = field(default_factory=dict)
    error_code: Optional[int] = None
    error_message: Optional[str] = None

    def print_summary(self) -> None:
        """Print a formatted order summary to stdout."""
        sep = "─" * 52
        if self.success:
            print(f"\n{'✅ ORDER PLACED SUCCESSFULLY':^52}")
            print(sep)
            print(f"  Order ID       : {self.order_id}")
            print(f"  Client Order ID: {self.client_order_id}")
            print(f"  Symbol         : {self.symbol}")
            print(f"  Side           : {self.side}")
            print(f"  Type           : {self.order_type}")
            print(f"  Status         : {self.status}")
            print(f"  Orig Qty       : {self.orig_qty}")
            print(f"  Executed Qty   : {self.executed_qty}")
            if self.avg_price and float(self.avg_price) > 0:
                print(f"  Avg Price      : {self.avg_price}")
            if self.price and float(self.price) > 0:
                print(f"  Limit Price    : {self.price}")
            if self.stop_price and float(self.stop_price) > 0:
                print(f"  Stop Price     : {self.stop_price}")
            if self.time_in_force:
                print(f"  Time in Force  : {self.time_in_force}")
        else:
            print(f"\n{'❌ ORDER FAILED':^52}")
            print(sep)
            print(f"  Error Code     : {self.error_code}")
            print(f"  Error Message  : {self.error_message}")
        print(sep + "\n")

    def to_dict(self) -> Dict[str, Any]:
        return {k: str(v) if isinstance(v, Decimal) else v
                for k, v in self.__dict__.items()}


class OrderManager:
    """
    High-level order interface.
    Validates inputs, delegates to BinanceClient, and returns OrderResult objects.
    """

    def __init__(self, client: BinanceClient) -> None:
        self.client = client

    # ──────────────────────────────────────────────────────────────────────────
    # Public methods
    # ──────────────────────────────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: str | float,
    ) -> OrderResult:
        """Place a MARKET order."""
        params = validate_order_params(
            symbol=symbol,
            side=side,
            order_type="MARKET",
            quantity=quantity,
        )
        self._log_request_summary(params)
        return self._execute(params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str | float,
        price: str | float,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """Place a LIMIT order with GTC time-in-force by default."""
        params = validate_order_params(
            symbol=symbol,
            side=side,
            order_type="LIMIT",
            quantity=quantity,
            price=price,
        )
        params["time_in_force"] = time_in_force
        self._log_request_summary(params)
        return self._execute(params)

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str | float,
        price: str | float,
        stop_price: str | float,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """Place a STOP_MARKET / Stop-Limit order (bonus order type)."""
        params = validate_order_params(
            symbol=symbol,
            side=side,
            order_type="STOP_LIMIT",
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        params["time_in_force"] = time_in_force
        self._log_request_summary(params)
        return self._execute(params)

    def place_order_from_args(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: Optional[str | float] = None,
        stop_price: Optional[str | float] = None,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """
        Generic dispatcher — useful from the CLI layer so it doesn't need to
        know which specific method to call.
        """
        order_type_upper = order_type.strip().upper()
        if order_type_upper == "MARKET":
            return self.place_market_order(symbol, side, quantity)
        elif order_type_upper == "LIMIT":
            return self.place_limit_order(symbol, side, quantity, price, time_in_force)
        elif order_type_upper == "STOP_LIMIT":
            return self.place_stop_limit_order(
                symbol, side, quantity, price, stop_price, time_in_force
            )
        else:
            raise ValueError(f"Unsupported order type: {order_type}")

    # ──────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _log_request_summary(self, params: Dict[str, Any]) -> None:
        display = {k: str(v) for k, v in params.items()}
        logger.info("Order request: %s", json.dumps(display))

    def _build_api_payload(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Convert validated params dict to Binance API field names."""
        order_type = params["order_type"]
        # Map STOP_LIMIT -> STOP (Binance Futures uses STOP for stop-limit)
        api_type = "STOP" if order_type == "STOP_LIMIT" else order_type

        payload: Dict[str, Any] = {
            "symbol": params["symbol"],
            "side": params["side"],
            "type": api_type,
            "quantity": str(params["quantity"]),
        }

        if params.get("price"):
            payload["price"] = str(params["price"])
        if params.get("stop_price"):
            payload["stopPrice"] = str(params["stop_price"])
        if params.get("time_in_force"):
            payload["timeInForce"] = params["time_in_force"]

        return payload

    def _execute(self, params: Dict[str, Any]) -> OrderResult:
        payload = self._build_api_payload(params)

        try:
            response = self.client.place_order(**payload)
            logger.info("Order response: %s", json.dumps(response))
            return self._parse_response(response)
        except BinanceAPIError as exc:
            logger.error(
                "API error placing order: code=%s msg=%s", exc.code, exc.message
            )
            return OrderResult(
                success=False,
                error_code=exc.code,
                error_message=exc.message,
            )
        except BinanceNetworkError as exc:
            logger.error("Network error placing order: %s", exc)
            return OrderResult(
                success=False,
                error_code=-1,
                error_message=str(exc),
            )

    @staticmethod
    def _parse_response(response: Dict[str, Any]) -> OrderResult:
        return OrderResult(
            success=True,
            order_id=response.get("orderId"),
            client_order_id=response.get("clientOrderId"),
            symbol=response.get("symbol"),
            side=response.get("side"),
            order_type=response.get("type"),
            orig_qty=response.get("origQty"),
            executed_qty=response.get("executedQty"),
            avg_price=response.get("avgPrice"),
            price=response.get("price"),
            stop_price=response.get("stopPrice"),
            status=response.get("status"),
            time_in_force=response.get("timeInForce"),
            raw_response=response,
        )
