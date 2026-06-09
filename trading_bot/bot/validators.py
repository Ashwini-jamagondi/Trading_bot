"""
Input validation helpers for order parameters.
All validators raise ValueError with a descriptive message on bad input.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


def validate_symbol(symbol: str) -> str:
    """Return uppercased symbol or raise ValueError."""
    s = symbol.strip().upper()
    if not s or not s.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Must be alphanumeric (e.g. BTCUSDT)."
        )
    return s


def validate_side(side: str) -> str:
    """Return uppercased side or raise ValueError."""
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    """Return uppercased order type or raise ValueError."""
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return t


def validate_quantity(quantity: str | float) -> Decimal:
    """Parse and validate quantity; must be a positive number."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return qty


def validate_price(price: str | float | None) -> Optional[Decimal]:
    """
    Parse and validate price.
    Returns None if price is None (allowed for MARKET orders).
    Raises ValueError for non-positive values.
    """
    if price is None:
        return None
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than zero, got {p}.")
    return p


def validate_stop_price(stop_price: str | float | None) -> Optional[Decimal]:
    """Parse and validate stop price for STOP_LIMIT orders."""
    return validate_price(stop_price)


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """
    Validate all order parameters together and enforce cross-field rules.
    Returns a dict of validated (clean) values.
    """
    clean = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price),
        "stop_price": validate_stop_price(stop_price),
    }

    if clean["order_type"] == "LIMIT" and clean["price"] is None:
        raise ValueError("Price is required for LIMIT orders.")

    if clean["order_type"] == "STOP_LIMIT":
        if clean["price"] is None:
            raise ValueError("Price (limit price) is required for STOP_LIMIT orders.")
        if clean["stop_price"] is None:
            raise ValueError("Stop price is required for STOP_LIMIT orders.")

    return clean
