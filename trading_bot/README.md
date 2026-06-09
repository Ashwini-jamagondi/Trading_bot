# 🤖 Binance Futures Testnet Trading Bot

A clean, production-style Python trading bot for placing orders on the **Binance Futures Testnet (USDT-M)**. Built with structured layers, full logging, and robust validation.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Low-level REST client (signing, retries, error handling)
│   ├── orders.py            # Order placement logic + OrderResult dataclass
│   ├── validators.py        # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py   # Rotating file + console log handlers
├── cli.py                   # argparse CLI entry point
├── logs/
│   └── trading_bot.log      # Sample log output (market + limit + stop-limit orders)
├── README.md
└── requirements.txt
```

---

## ⚙️ Setup

### 1. Clone / unzip the project

```bash
cd trading_bot
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate      # macOS / Linux
.venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with GitHub or register
3. Navigate to **API Management** → **Create API Key**
4. Copy your **API Key** and **API Secret**

### 5. Set credentials as environment variables

```bash
# macOS / Linux
export BINANCE_TESTNET_API_KEY="your_api_key_here"
export BINANCE_TESTNET_API_SECRET="your_api_secret_here"

# Windows PowerShell
$env:BINANCE_TESTNET_API_KEY = "your_api_key_here"
$env:BINANCE_TESTNET_API_SECRET = "your_api_secret_here"
```

> If not set, the CLI will prompt you to enter them interactively.

---

## 🚀 How to Run

### Check connectivity

```bash
python cli.py --ping
```

### Place a MARKET BUY order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT SELL order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

### Place a STOP_LIMIT BUY order (bonus order type)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_LIMIT \
  --quantity 0.001 \
  --price 95000 \
  --stop-price 94500
```

### Place a LIMIT order with IOC time-in-force

```bash
python cli.py --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3200 --tif IOC
```

### List open orders

```bash
python cli.py --list-open-orders
python cli.py --list-open-orders --symbol BTCUSDT
```

### Increase log verbosity

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## 📋 Example Output

```
📋 ORDER REQUEST SUMMARY
────────────────────────────────────────────────────
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Quantity       : 0.001
────────────────────────────────────────────────────

           ✅ ORDER PLACED SUCCESSFULLY
────────────────────────────────────────────────────
  Order ID       : 4751829301
  Client Order ID: x-hqKnN3XH3ce04ba65
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Orig Qty       : 0.001
  Executed Qty   : 0.001
  Avg Price      : 69421.50
────────────────────────────────────────────────────
```

---

## 📄 Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log`.

- **File handler**: DEBUG level (full detail including request params and raw responses)
- **Console handler**: INFO level (clean human-readable output)
- Log files rotate at 5 MB with 3 backups kept

Sample log entries are included in `logs/trading_bot.log` covering:
- A MARKET BUY order (status: FILLED)
- A LIMIT SELL order (status: NEW)
- A STOP_LIMIT BUY order (bonus)
- A validation error example
- An API error example (insufficient margin)

---

## 🧱 Architecture

| Layer | File | Responsibility |
|---|---|---|
| **Client** | `bot/client.py` | HMAC signing, HTTP retries, raw API calls |
| **Validation** | `bot/validators.py` | Input sanitisation, cross-field rules |
| **Orders** | `bot/orders.py` | Order dispatch, response parsing, `OrderResult` |
| **Logging** | `bot/logging_config.py` | Rotating file + console handlers |
| **CLI** | `cli.py` | Argument parsing, user I/O, exit codes |

---

## ✅ Supported Order Types

| Type | Description |
|---|---|
| `MARKET` | Executes immediately at market price |
| `LIMIT` | Rests in the book at a specified price |
| `STOP_LIMIT` | *(Bonus)* Triggers a limit order when stop price is hit |

---

## 🔒 Assumptions

- All trading is on **USDT-M Perpetual Futures** (testnet)
- Credentials are treated as secrets — never logged or printed
- Quantity precision must match the symbol's `stepSize` on the exchange (the testnet is forgiving; production would require `GET /fapi/v1/exchangeInfo` for exact filters)
- Default time-in-force for LIMIT orders is `GTC` (Good Till Cancelled)
- The bot uses `STOP` as the Binance API type for Stop-Limit orders, since that is the correct Binance Futures endpoint value

---

## 📦 Dependencies

```
requests>=2.31.0   # HTTP client with retry support
urllib3>=2.0.0     # HTTP library (used by requests)
```

No third-party Binance SDK is used — all API calls are raw REST with HMAC-SHA256 signing.
