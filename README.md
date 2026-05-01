# Trading Bot – Binance Futures Testnet (USDT-M)

A Python trading bot that places Market, Limit, and TWAP orders on Binance Futures Testnet via direct REST calls using `httpx`. Built with a clean layered architecture, structured JSON logging, and a rich CLI interface.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── client.py          # Binance HTTP client (request signing, error mapping)
│   ├── orders.py          # Order placement logic (Market, Limit, TWAP)
│   ├── validators.py      # Pydantic v2 input validation
│   ├── models.py          # Typed data models (Result[T], OrderRequest, OrderResponse)
│   ├── exceptions.py      # Custom exception hierarchy
│   ├── logging_config.py  # Structured JSON logger
│   └── cli.py             # Typer CLI entry point
├── logs/
│   ├── market_order.log   # Sample MARKET order log (live run)
│   ├── limit_order.log    # Sample LIMIT order log (live run)
│   └── trading_bot.log    # Full structured JSON log of the session
├── frontend/              # Bonus: React Trading Terminal UI
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone and navigate

```bash
git clone <repository_url>
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the `trading_bot/` directory:

```env
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

> Get your API key from [testnet.binancefuture.com](https://testnet.binancefuture.com) after logging in with a Binance account.

---

## How to Run

### Place a MARKET order

```bash
python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002
```

### Place a LIMIT order

```bash
python -m bot.cli place --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3200
```

### Place a TWAP order (Bonus)

TWAP splits a large order into equal slices, executed at timed intervals to minimize market impact.

```bash
python -m bot.cli twap --symbol BTCUSDT --side BUY --quantity 0.01 --slices 5 --interval 10
```

This executes 5 slices of 0.002 BTC each, 10 seconds apart (~40 seconds total). The CLI shows a live spinner and estimated duration.

---

## Sample Output

```
╭─ Order Request Summary ─────────────────────────────╮
│ Symbol: BTCUSDT                                      │
│ Side:   BUY                                          │
│ Type:   MARKET                                       │
│ Qty:    0.002                                        │
╰──────────────────────────────────────────────────────╯

[green]✓ Order placed successfully[/green]

╭─ Order Result ───────────────────────────────────────╮
│  Field        │ Value                                │
│  Order ID     │ 13096460615                          │
│  Status       │ NEW                                  │
│  Executed Qty │ 0.002                                │
│  Avg Price    │ 0.0                                  │
╰──────────────────────────────────────────────────────╯
```

---

## Architecture & Design Decisions

### Layered Structure
| Layer | File | Responsibility |
|---|---|---|
| HTTP | `client.py` | Signs requests, maps HTTP errors to typed exceptions |
| Business Logic | `orders.py` | Validates precision, places orders, handles TWAP concurrency |
| Validation | `validators.py` | Pydantic v2 models with strict field constraints |
| CLI | `cli.py` | Typer commands, Rich output panels and tables |

### Result Pattern
`orders.py` never raises exceptions for business failures. Every method returns `Result[T]`:
```python
Result(success=True, data=OrderResponse(...))
Result(success=False, error="precision error")
```
This forces the caller (CLI/API) to explicitly handle both paths, making errors impossible to ignore.

### Exception Hierarchy
```
BotBaseException
├── ValidationError    → 400 Bad Request
├── NetworkError       → 503 Service Unavailable
├── InsufficientFunds  → 422 Unprocessable
└── APIError           → maps Binance error codes
```

### Logging
All API calls are logged as structured JSON to `logs/trading_bot.log`. The signature is never logged. Example:
```json
{"asctime": "2026-05-01 18:01:04", "levelname": "INFO", "name": "bot.client",
 "message": "POST .../fapi/v1/order", "params": {"symbol": "BTCUSDT", "side": "BUY", ...}}
```

---

## Assumptions

- All operations target Binance Futures Testnet (USDT-M perpetual contracts only).
- Quantity precision is validated against the symbol's `LOT_SIZE` step using `Decimal` arithmetic (not float) to prevent floating-point errors.
- TWAP orders execute concurrently via `asyncio.gather` with error isolation per slice — if one slice fails, the others continue and a partial failure is reported.
- The bot does **not** manage positions or leverage — it only places entry orders.

---

## Bonus Features Implemented

| Feature | Details |
|---|---|
| **TWAP order type** | Splits quantity into N concurrent async slices with interval delays |
| **Enhanced CLI UX** | Rich spinner, duration estimate, colored panels, and result tables |
| **FastAPI REST API** | Full REST layer with SSE log streaming and SQLite order history |
| **React Trading Terminal** | Dark-mode UI with live log stream, order form, and order history |

---

## Log Files

Real log files from live test runs against `demo-fapi.binance.com` (Binance Futures Demo) are included in `logs/`:

- `logs/market_order.log` — BTCUSDT BUY MARKET 0.002 → Order ID `13096460615`
- `logs/limit_order.log` — ETHUSDT SELL LIMIT 0.01 @ $3200 → Order ID `8676549303`
