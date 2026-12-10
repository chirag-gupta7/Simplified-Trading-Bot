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
class BasicBotError(RuntimeError):
    """Error raised by BasicBot operations."""
class BasicBot:
    """Reusable wrapper around Binance Futures interactions.
    This class intentionally contains no trading strategy logic; it only handles
    order placement and client setup for Futures (testnet or mainnet).
    """
    _ALLOWED_SIDES = {"BUY", "SELL"}
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        *,
        recv_window: int | None = None,
        logger: Optional[logging.Logger] = None,
        config: Optional[BinanceConfig] = None,
    ) -> None:
        """Initialize the bot with credentials and configure a Futures client.
        Time synchronization occurs automatically during initialization.
        """
        self._logger = logger or get_logger("basic_bot")
        # Load config if not provided and credentials are missing
        if config is None and (api_key is None or api_secret is None):
            config = load_config()
        if config is not None:
            api_key = api_key or config.api_key
            api_secret = api_secret or config.api_secret
            recv_window = recv_window if recv_window is not None else config.recv_window
            self._use_testnet = config.use_testnet
            futures_url = config.futures_url
        elif api_key is not None and api_secret is not None:
            recv_window = recv_window if recv_window is not None else 5_000
            self._use_testnet = True
            futures_url = "https://testnet.binancefuture.com/fapi"
        else:
            raise ValueError("Either config or both api_key and api_secret must be provided")
        if not api_key or not api_secret:
            raise ValueError("API key and secret are required for BasicBot")
        self._client = Client(api_key=api_key, api_secret=api_secret)
        self._client.FUTURES_URL = futures_url
        self._client.RECV_WINDOW = recv_window
        self._logger.info(
            "BasicBot initialized | env=%s | recv_window_ms=%s",
            "testnet" if self._use_testnet else "mainnet",
            self._client.RECV_WINDOW,
        )
        self._sync_time()
    def _sync_time(self) -> None:
        """Synchronize local time offset with the exchange server."""
        try:
            self._logger.info("TIME_SYNC request | op=TIME_SYNC")
            server_time = self._client.get_server_time()
            server_ts = server_time["serverTime"]
        except Exception as exc:  # noqa: BLE001
            self._logger.error("TIME_SYNC failed | error=%s", exc)
            raise BasicBotError("Failed to fetch server time") from exc
        local_ts = int(time.time() * 1000)
        self._client.TIME_OFFSET = server_ts - local_ts
        self._logger.info("TIME_SYNC success | offset_ms=%s", self._client.TIME_OFFSET)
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
        """Place a MARKET futures order."""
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
        """Place a LIMIT GTC futures order."""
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
    def place_stop_loss_limit(
        self,
        *,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
    ) -> Optional[Dict[str, Any]]:
        """Place a STOP_LOSS_LIMIT futures order.
        Args:
            symbol: Trading pair symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price to execute at once stop is triggered
            stop_price: Stop trigger price
        """
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if price <= 0:
            raise ValueError("price must be positive")
        if stop_price <= 0:
            raise ValueError("stop_price must be positive")
        normalized_symbol = self._normalize_symbol(symbol)
        normalized_side = self._validate_side(side)
        request = {
            "symbol": normalized_symbol,
            "side": normalized_side,
            "type": Client.FUTURE_ORDER_TYPE_STOP,
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": Client.TIME_IN_FORCE_GTC,
        }
        self._logger.info(
            "STOP_LOSS_LIMIT request | symbol=%s | side=%s | qty=%s | price=%s | stop_price=%s",
            normalized_symbol,
            normalized_side,
            quantity,
            price,
            stop_price,
        )
        try:
            response = self._client.futures_create_order(**request)
            self._logger.info("STOP_LOSS_LIMIT success | response=%s", response)
            return response
        except BinanceAPIException as exc:
            self._logger.error(
                "STOP_LOSS_LIMIT failed | symbol=%s | side=%s | qty=%s | price=%s | stop_price=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                price,
                stop_price,
                exc,
            )
            return None
        except Exception as exc:  # noqa: BLE001
            self._logger.exception(
                "STOP_LOSS_LIMIT unexpected failure | symbol=%s | side=%s | qty=%s | price=%s | stop_price=%s | error=%s",
                normalized_symbol,
                normalized_side,
                quantity,
                price,
                stop_price,
                exc,
            )
            return None
