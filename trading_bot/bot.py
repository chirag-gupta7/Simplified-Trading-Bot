"""Binance interaction layer.

All communication with Binance lives here. No user I/O logic.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from .config import BinanceConfig, load_config
from .logger import get_logger


class TradingBotError(RuntimeError):
    """Domain-specific error for trading bot operations."""


class BasicBotError(RuntimeError):
    """Error raised by BasicBot operations."""


class BinanceBot:
    """Encapsulates Binance Futures client interactions."""

    def __init__(self, config: BinanceConfig, logger: logging.Logger) -> None:
        self._config = config
        self._logger = logger
        self._client = Client(api_key=config.api_key, api_secret=config.api_secret)

        # Route to testnet or mainnet explicitly
        self._client.FUTURES_URL = config.futures_url
        self._client.RECV_WINDOW = config.recv_window

        self._logger.info(
            "Initializing Binance client | testnet=%s | recv_window_ms=%s",
            config.use_testnet,
            config.recv_window,
        )
        self._sync_time()

    def _sync_time(self) -> None:
        """Synchronize local time offset with the exchange server."""
        try:
            self._logger.info("TIME_SYNC request | op=TIME_SYNC")
            server_time = self._client.get_server_time()
            server_ts = server_time["serverTime"]
        except Exception as exc:  # noqa: BLE001 - propagate as domain error
            self._logger.error("TIME_SYNC failed | error=%s", exc)
            raise TradingBotError("Failed to fetch server time") from exc

        local_ts = int(time.time() * 1000)
        self._client.TIME_OFFSET = server_ts - local_ts
        self._logger.info("TIME_SYNC success | offset_ms=%s", self._client.TIME_OFFSET)

    def get_account_balance(self) -> Any:
        """Return futures account balance details."""
        try:
            self._logger.info("BALANCE request | op=GET_BALANCE")
            balance = self._client.futures_account_balance()
            self._logger.info("BALANCE success | entries=%s", len(balance))
            return balance
        except (BinanceAPIException, BinanceRequestException) as exc:
            self._logger.error("BALANCE failed | error=%s", exc)
            raise TradingBotError(f"Failed to fetch account balance: {exc.message}") from exc
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("BALANCE unexpected failure | error=%s", exc)
            raise TradingBotError("Unexpected error fetching account balance") from exc

    def get_price(self, symbol: str) -> Dict[str, Any]:
        """Fetch the latest ticker price for a symbol."""
        normalized = symbol.upper().strip()
        if not normalized:
            raise TradingBotError("Symbol must be provided")

        try:
            self._logger.info("PRICE request | op=GET_PRICE | symbol=%s", normalized)
            ticker = self._client.futures_symbol_ticker(symbol=normalized)
            self._logger.info(
                "PRICE success | symbol=%s | price=%s", ticker.get("symbol"), ticker.get("price")
            )
            return ticker
        except (BinanceAPIException, BinanceRequestException) as exc:
            self._logger.error("PRICE failed | symbol=%s | error=%s", normalized, exc)
            raise TradingBotError(f"Failed to fetch price for {normalized}: {exc.message}") from exc
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("PRICE unexpected failure | symbol=%s | error=%s", normalized, exc)
            raise TradingBotError(f"Unexpected error fetching price for {normalized}") from exc

    def place_test_order(
        self,
        *,
        symbol: str,
        side: str,
        order_type: str = Client.ORDER_TYPE_MARKET,
        quantity: float,
        price: Optional[float] = None,
        time_in_force: str = Client.TIME_IN_FORCE_GTC,
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """Place a test order (no fill) on Binance Futures.

        This uses the Binance test endpoint and will not execute a real trade.
        """
        normalized_symbol = symbol.upper().strip()
        normalized_side = side.upper().strip()

        if quantity <= 0:
            raise TradingBotError("Quantity must be positive")

        params: Dict[str, Any] = {
            "symbol": normalized_symbol,
            "side": normalized_side,
            "type": order_type,
            "quantity": quantity,
            "reduceOnly": reduce_only,
            "newOrderRespType": "RESULT",
        }

        if order_type == Client.ORDER_TYPE_LIMIT:
            if price is None or price <= 0:
                raise TradingBotError("Price must be positive for LIMIT orders")
            params["price"] = price
            params["timeInForce"] = time_in_force

        try:
            self._logger.info(
                "TEST_ORDER request | op=TEST_ORDER | symbol=%s | side=%s | type=%s | qty=%s | price=%s",
                normalized_symbol,
                normalized_side,
                order_type,
                quantity,
                params.get("price"),
            )
            response = self._client.futures_create_order(test=True, **params)
            self._logger.info("TEST_ORDER success | response=%s", response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            self._logger.error(
                "TEST_ORDER failed | symbol=%s | side=%s | type=%s | error=%s",
                normalized_symbol,
                normalized_side,
                order_type,
                exc,
            )
            raise TradingBotError(
                f"Failed to place test order {normalized_side} {normalized_symbol}: {exc.message}"
            ) from exc
        except Exception as exc:  # noqa: BLE001
            self._logger.exception(
                "TEST_ORDER unexpected failure | symbol=%s | side=%s | type=%s | error=%s",
                normalized_symbol,
                normalized_side,
                order_type,
                exc,
            )
            raise TradingBotError(
                f"Unexpected error placing test order for {normalized_symbol}"
            ) from exc


class BasicBot:
    """Reusable wrapper around Binance Futures Testnet interactions.

    This class intentionally contains no trading strategy logic; it only handles
    order placement and client setup for Futures Testnet.
    """

    _TESTNET_FUTURES_URL = "https://testnet.binancefuture.com/fapi"
    _ALLOWED_SIDES = {"BUY", "SELL"}

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        *,
        recv_window: int | None = None,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        """Initialize the bot with credentials and configure a testnet client.

        No network calls or trading logic occur in the constructor.
        """
        self._logger = logger or get_logger("basic_bot")

        if api_key is None or api_secret is None:
            cfg = load_config()
            api_key = api_key or cfg.api_key
            api_secret = api_secret or cfg.api_secret
            recv_window = recv_window if recv_window is not None else cfg.recv_window
        else:
            recv_window = recv_window if recv_window is not None else 5_000

        if not api_key or not api_secret:
            raise ValueError("API key and secret are required for BasicBot")

        self._client = Client(api_key=api_key, api_secret=api_secret)
        self._client.FUTURES_URL = self._TESTNET_FUTURES_URL
        self._client.RECV_WINDOW = recv_window

        self._logger.info(
            "BasicBot initialized | env=testnet | recv_window_ms=%s",
            self._client.RECV_WINDOW,
        )

    def _validate_side(self, side: str) -> str:
        normalized = side.strip().upper()
        if normalized not in self._ALLOWED_SIDES:
            raise ValueError("side must be BUY or SELL")
        return normalized

    def _normalize_symbol(self, symbol: str) -> str:
        normalized = symbol.strip().upper()
        if not normalized:
            raise ValueError("symbol must be provided")
        return normalized

    def place_market_order(self, *, symbol: str, side: str, quantity: float) -> Optional[Dict[str, Any]]:
        """Place a MARKET futures order on testnet."""
        if quantity <= 0:
            raise ValueError("quantity must be positive")

        normalized_symbol = self._normalize_symbol(symbol)
        normalized_side = self._validate_side(side)

        request = {
            "symbol": normalized_symbol,
            "side": normalized_side,
            "type": Client.ORDER_TYPE_MARKET,
            "quantity": quantity,
        }

        self._logger.info(
            "MARKET_ORDER request | symbol=%s | side=%s | qty=%s",
            normalized_symbol,
            normalized_side,
            quantity,
        )

        try:
            response = self._client.futures_create_order(**request)
            self._logger.info("MARKET_ORDER success | response=%s", response)
            return response
        except BinanceAPIException as exc:
            self._logger.error(
                "MARKET_ORDER failed | symbol=%s | side=%s | qty=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                exc,
            )
            return None
        except Exception as exc:  # noqa: BLE001
            self._logger.exception(
                "MARKET_ORDER unexpected failure | symbol=%s | side=%s | qty=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                exc,
            )
            return None

    def place_limit_order(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Optional[Dict[str, Any]]:
        """Place a LIMIT GTC futures order on testnet."""
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if price <= 0:
            raise ValueError("price must be positive")

        normalized_symbol = self._normalize_symbol(symbol)
        normalized_side = self._validate_side(side)

        request = {
            "symbol": normalized_symbol,
            "side": normalized_side,
            "type": Client.ORDER_TYPE_LIMIT,
            "quantity": quantity,
            "price": price,
            "timeInForce": Client.TIME_IN_FORCE_GTC,
        }

        self._logger.info(
            "LIMIT_ORDER request | symbol=%s | side=%s | qty=%s | price=%s",
            normalized_symbol,
            normalized_side,
            quantity,
            price,
        )

        try:
            response = self._client.futures_create_order(**request)
            self._logger.info("LIMIT_ORDER success | response=%s", response)
            return response
        except BinanceAPIException as exc:
            self._logger.error(
                "LIMIT_ORDER failed | symbol=%s | side=%s | qty=%s | price=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                price,
                exc,
            )
            return None
        except Exception as exc:  # noqa: BLE001
            self._logger.exception(
                "LIMIT_ORDER unexpected failure | symbol=%s | side=%s | qty=%s | price=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                price,
                exc,
            )
            return None
