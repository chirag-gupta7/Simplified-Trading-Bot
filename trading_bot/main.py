"""Application entry point and orchestration."""
# GLOBAL CONTEXT — DO NOT IGNORE
# This project is a modular Python-based Binance Futures trading bot.
# All code generated in this project is interconnected and must remain compatible across files and future extensions.
# Established architecture (MUST BE PRESERVED):
# Folder structure:
# trading_bot/
# ├── bot.py        # Binance Futures interaction only
# ├── cli.py        # User input & validation only
# ├── config.py     # Environment-based config & secrets
# ├── logger.py     # Logging configuration only
# ├── main.py       # App orchestration only
# └── bot.log       # Runtime logs
# Core principles:
# * Strict separation of concerns
# * No mixing of responsibilities across files
# * Defensive programming (assume real money risk)
# * Binance Futures Testnet via python-binance
# * Reusable, extendable class-based design
# * Logging instead of printing
# * Explicit error handling everywhere
# * Future features (strategies, risk, live trading) must plug in cleanly
# Existing components:
# * BasicBot class encapsulates all Binance Futures logic
# * **init** performs setup only (no trading logic)
# * Market and Limit orders implemented via futures_create_order
# * All API calls wrapped in try-except with full logging
# All future code MUST:
# * Respect existing design decisions
# * Extend functionality without breaking compatibility
# * Avoid re-architecting unless explicitly instructed
# * Assume other files already exist and are used
# If ambiguity exists, choose the safest, most maintainable option.
from __future__ import annotations
import sys
from dataclasses import replace
from pathlib import Path
# Support both direct execution and module execution
if __name__ == "__main__" and __package__ is None:
    # Add parent directory to path for direct execution
    parent_dir = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(parent_dir))
    import trading_bot.cli as cli
    import trading_bot.logger as logger
    from trading_bot.bot import BasicBot, BasicBotError
    from trading_bot.config import BinanceConfig, load_config
else:
    from . import cli, logger
    from .bot import BasicBot, BasicBotError
    from .config import BinanceConfig, load_config
def _apply_cli_overrides(cfg: BinanceConfig, args: cli.CLIArgs) -> BinanceConfig:
    """Return a config instance that respects CLI overrides."""
    if cfg.use_testnet == args.use_testnet:
        return cfg
    return replace(cfg, use_testnet=args.use_testnet)
def main(argv: list[str] | None = None) -> int:
    logger.setup_logging()
    log = logger.get_logger("main")
    log.info("Application start")
    try:
        cfg = load_config()
        bot = BasicBot(logger=logger.get_logger("bot"), config=cfg)
        while True:
            action = cli.prompt_menu()
            if action == "exit":
                log.info("User selected exit")
                break
            args = cli.collect_order_inputs()
            cfg = _apply_cli_overrides(cfg, args)
            log.info(
                "User intent | symbol=%s | side=%s | type=%s | qty=%s | price=%s | stop_price=%s | testnet=%s",
                args.symbol,
                args.side,
                args.order_type,
                args.quantity,
                args.price,
                args.stop_price,
                cfg.use_testnet,
            )
            if args.order_type == "MARKET":
                result = bot.place_market_order(
                    symbol=args.symbol,
                    side=args.side,
                    quantity=args.quantity,
                )
            elif args.order_type == "LIMIT":
                result = bot.place_limit_order(
                    symbol=args.symbol,
                    side=args.side,
                    quantity=args.quantity,
                    price=args.price if args.price is not None else 0.0,
                )
            elif args.order_type == "STOP_LOSS_LIMIT":
                result = bot.place_stop_loss_limit(
                    symbol=args.symbol,
                    side=args.side,
                    quantity=args.quantity,
                    price=args.price if args.price is not None else 0.0,
                    stop_price=args.stop_price if args.stop_price is not None else 0.0,
                )
            else:
                log.error("Unknown order type: %s", args.order_type)
                continue
            if result:
                log.info(
                    "Order executed successfully | type=%s | symbol=%s | side=%s",
                    args.order_type,
                    args.symbol,
                    args.side,
                )
                cli.display_order_summary(result)
            else:
                log.error(
                    "Order execution failed | type=%s | symbol=%s | side=%s",
                    args.order_type,
                    args.symbol,
                    args.side,
                )
    except BasicBotError as exc:
        log.error("Trading bot error: %s", exc)
        return 2
    except Exception as exc:  # noqa: BLE001
        log.exception("Unexpected fatal error: %s", exc)
        return 3
    finally:
        log.info("Application shutdown")
    return 0
if __name__ == "__main__":
    sys.exit(main())
