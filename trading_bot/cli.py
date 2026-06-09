#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
  python cli.py --symbol ETHUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 3200 --stop-price 3150
  python cli.py --list-open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure project root is importable regardless of working directory
sys.path.insert(0, str(Path(__file__).parent))

from bot import BinanceClient, OrderManager, setup_logging, get_logger
from bot.client import BinanceAPIError, BinanceNetworkError
from bot.validators import validate_order_params


def _get_credentials() -> tuple[str, str]:
    """
    Load API credentials from environment variables.
    Falls back to prompting the user if not set.
    """
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET", "").strip()

    if not api_key:
        api_key = input("Enter your Binance Testnet API Key: ").strip()
    if not api_secret:
        api_secret = input("Enter your Binance Testnet API Secret: ").strip()

    if not api_key or not api_secret:
        print("❌  API credentials are required. Exiting.")
        sys.exit(1)

    return api_key, api_secret


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Place orders on Binance Futures Testnet (USDT-M).\n\n"
            "Credentials are read from environment variables:\n"
            "  BINANCE_TESTNET_API_KEY\n"
            "  BINANCE_TESTNET_API_SECRET\n\n"
            "If not set, you will be prompted to enter them."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  Place a MARKET BUY:\n"
            "    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001\n\n"
            "  Place a LIMIT SELL:\n"
            "    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000\n\n"
            "  Place a STOP_LIMIT BUY (bonus):\n"
            "    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \\\n"
            "        --quantity 0.001 --price 95000 --stop-price 94500\n\n"
            "  List open orders:\n"
            "    python cli.py --list-open-orders --symbol BTCUSDT\n"
        ),
    )

    # ── Order parameters ───────────────────────────────────────────────────────
    order_group = parser.add_argument_group("Order parameters")
    order_group.add_argument(
        "--symbol", "-s",
        type=str,
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    order_group.add_argument(
        "--side",
        type=str,
        choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    order_group.add_argument(
        "--type", "-t",
        dest="order_type",
        type=str,
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        help="Order type",
    )
    order_group.add_argument(
        "--quantity", "-q",
        type=str,
        help="Order quantity (base asset amount)",
    )
    order_group.add_argument(
        "--price", "-p",
        type=str,
        default=None,
        help="Limit price (required for LIMIT and STOP_LIMIT orders)",
    )
    order_group.add_argument(
        "--stop-price",
        type=str,
        default=None,
        dest="stop_price",
        help="Stop trigger price (required for STOP_LIMIT orders)",
    )
    order_group.add_argument(
        "--tif",
        type=str,
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        dest="time_in_force",
        help="Time-in-force for LIMIT orders (default: GTC)",
    )

    # ── Utility commands ───────────────────────────────────────────────────────
    util_group = parser.add_argument_group("Utility commands")
    util_group.add_argument(
        "--list-open-orders",
        action="store_true",
        help="List open orders (optionally filtered by --symbol)",
    )
    util_group.add_argument(
        "--ping",
        action="store_true",
        help="Check API connectivity",
    )

    # ── Logging ────────────────────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO)",
    )

    return parser


def print_order_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
    stop_price: str | None,
) -> None:
    """Print a clean order request summary before placing."""
    sep = "─" * 52
    print(f"\n{'📋 ORDER REQUEST SUMMARY':^52}")
    print(sep)
    print(f"  Symbol         : {symbol.upper()}")
    print(f"  Side           : {side.upper()}")
    print(f"  Type           : {order_type.upper()}")
    print(f"  Quantity       : {quantity}")
    if price:
        print(f"  Limit Price    : {price}")
    if stop_price:
        print(f"  Stop Price     : {stop_price}")
    print(sep)


def run_place_order(args: argparse.Namespace, manager: OrderManager) -> int:
    """Validate inputs, print summary, place order, print result. Returns exit code."""
    logger = get_logger("cli")

    # Guard: required params for place-order mode
    missing = [
        f"--{f}" for f, v in [
            ("symbol", args.symbol),
            ("side", args.side),
            ("type (--type)", args.order_type),
            ("quantity", args.quantity),
        ] if not v
    ]
    if missing:
        print(f"❌  Missing required argument(s): {', '.join(missing)}")
        return 2

    # Validate up-front for friendly error messages
    try:
        validate_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"❌  Validation error: {exc}")
        logger.warning("Validation failed: %s", exc)
        return 2

    print_order_request_summary(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    result = manager.place_order_from_args(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.time_in_force,
    )

    result.print_summary()
    return 0 if result.success else 1


def run_list_open_orders(args: argparse.Namespace, client: BinanceClient) -> int:
    """List open orders and print them. Returns exit code."""
    symbol = args.symbol
    print(f"\n📂 Fetching open orders{f' for {symbol.upper()}' if symbol else ''}…\n")
    try:
        orders = client.get_open_orders(symbol=symbol)
        if not orders:
            print("  (no open orders)")
        else:
            for o in orders:
                print(
                    f"  [{o.get('orderId')}] {o.get('symbol')} | "
                    f"{o.get('side')} {o.get('type')} | "
                    f"qty={o.get('origQty')} | "
                    f"price={o.get('price')} | "
                    f"status={o.get('status')}"
                )
        print()
        return 0
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"❌  Failed to fetch orders: {exc}")
        return 1


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Initialise logging early
    setup_logging(log_level=args.log_level)
    logger = get_logger("cli")

    api_key, api_secret = _get_credentials()

    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    # ── Ping ──────────────────────────────────────────────────────────────────
    if args.ping:
        ok = client.ping()
        print("✅  API is reachable." if ok else "❌  API is unreachable.")
        sys.exit(0 if ok else 1)

    # ── List open orders ──────────────────────────────────────────────────────
    if args.list_open_orders:
        sys.exit(run_list_open_orders(args, client))

    # ── Place order (default mode) ────────────────────────────────────────────
    manager = OrderManager(client=client)
    sys.exit(run_place_order(args, manager))


if __name__ == "__main__":
    main()
