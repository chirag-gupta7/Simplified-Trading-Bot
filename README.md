# Binance Futures Trading Bot

A Python-based trading bot for Binance Futures Testnet with clean architecture, strict separation of concerns, and production-grade logging.

## ⚠️ Testnet Only

This bot is designed for **Binance Futures Testnet** only. It is not production-ready for live trading with real money.

## Overview

This project demonstrates:
- Clean modular architecture with separation of concerns
- Defensive error handling and comprehensive logging
- Interactive CLI with input validation
- Safe testing environment using Binance Futures Testnet

## Architecture

```
trading_bot/
├── bot.py        # Binance Futures interaction (BasicBot class)
├── cli.py        # User input collection & validation
├── config.py     # Environment-based configuration
├── logger.py     # Centralized logging setup
├── main.py       # Application orchestration
└── bot.log       # Runtime logs
```

**Design Principles:**
- No trading logic in `__init__`
- All API calls wrapped in try-except with context logging
- No hardcoded secrets
- Reusable, extendable components

## Features

- **Order Types**: Market, Limit (GTC), and Stop-Limit orders
- **Sides**: BUY and SELL
- **Input Validation**: Strict validation with retry loops
- **Logging**: Timestamped logs to console and file (bot.log)
- **Error Handling**: All Binance API errors caught and logged with context
- **Interactive Menu**: Repeat operations without restarting

## Setup

### Prerequisites

- Python 3.10+
- Binance Futures Testnet account ([register here](https://testnet.binancefuture.com/))
- Testnet API key and secret

### Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install python-binance python-dotenv
```

3. Create a `.env` file in the project root (or set environment variables):
```bash
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_USE_TESTNET=true
BINANCE_RECV_WINDOW=5000
```

**Important**: Never commit your `.env` file or expose real credentials.

## Usage

Run the bot:
```bash
python -m trading_bot/main
```

The interactive menu will prompt you to:
1. Place an order (Market or Limit)
2. Exit

### Example Flow

```
=== Trading Bot Menu ===
1) Place order
2) Exit
Select an option (1-2): 1

=== New Order ===
Enter trading pair (e.g., BTCUSDT): BTCUSDT
Enter side (BUY/SELL): BUY
Enter order type (MARKET/LIMIT): MARKET
Enter quantity: 0.001

=== Order Result ===
  Order ID         : 123456789
  Status           : NEW
  Executed Qty     : 0.001
  Price            : N/A (not returned for MARKET or absent)
Success
```

## Logging

All operations are logged with:
- Timestamp
- Log level (INFO, ERROR, WARNING)
- Operation context (symbol, side, order type)
- Full request and response details

**Log format**: `YYYY-MM-DD HH:MM:SS - LEVEL - logger_name - message`

Logs are written to:
- Console (stdout)
- `trading_bot/bot.log` (rotating file, 1MB max, 3 backups)

## Supported Order Types

| Type        | Description                                      |
|-------------|--------------------------------------------------|
| MARKET      | Executes immediately at best price               |
| LIMIT       | Executes at specified price (GTC)                |
| STOP_LIMIT  | Executes at limit price when stop price triggered|

## Error Handling

- All Binance API calls are wrapped in try-except blocks
- Errors include timestamp, operation name, symbol, and context
- Bot logs failures without crashing
- Invalid inputs are rejected with clear messages and retry prompts

## Limitations

- **Testnet only** (not configured for live trading)
- No trading strategies or indicators
- No risk management (position limits, stop-loss)
- No automated testing suite yet
- Interactive CLI only (no batch/scripted mode)
- No order cancellation or modification features yet

## Future Improvements

- Implement risk management (max position size, daily loss limits)
- Add strategy modules (indicators, signals)
- Build automated test suite (pytest)
- Add order management (cancel, modify, view open orders)
- Create batch execution mode for scripted trading
- Add WebSocket for real-time price feeds
- Implement mainnet toggle with safety guardrails

## Testnet Resources

- **Testnet Registration**: https://testnet.binancefuture.com/
- **API Documentation**: https://binance-docs.github.io/apidocs/futures/en/

## Disclaimer

This software is for educational and testing purposes only. It connects to Binance Futures **Testnet**, which uses fake funds. Do not use this bot for live trading without:
- Extensive additional testing
- Risk management implementation
- Proper security audit
- Understanding of financial risks

**Trading cryptocurrency futures carries significant risk. Use at your own risk.**

## License

This project is provided as-is for educational purposes.
