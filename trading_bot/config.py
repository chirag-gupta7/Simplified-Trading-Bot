"""Configuration management for the trading bot.

Loads Binance credentials and runtime settings from environment variables. Never
hardcode secrets here. Supports optional .env files via python-dotenv when
available.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    # Optional dependency; used if present to load .env files during development.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    load_dotenv = None


@dataclass
class BinanceConfig:
    """Runtime configuration for Binance connectivity."""

    api_key: str
    api_secret: str
    use_testnet: bool = True
    recv_window: int = 5_000

    @property
    def futures_url(self) -> str:
        """Return the appropriate Futures endpoint based on the environment."""
        if self.use_testnet:
            return "https://testnet.binancefuture.com/fapi"
        return "https://fapi.binance.com/fapi"


def _maybe_load_dotenv(env_path: Path) -> None:
    """Load a .env file if python-dotenv is installed and the file exists."""
    if load_dotenv is None:
        return
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)


def _get_env(name: str, *, default: Optional[str] = None) -> str:
    value = os.getenv(name, default if default is not None else None)
    if value is None or value.strip() == "":
        raise ValueError(f"Missing required environment variable: {name}")
    return value.strip()


def load_config(env_path: Optional[Path] = None) -> BinanceConfig:
    """Load configuration from environment variables or an optional .env file.

    Env vars:
        BINANCE_API_KEY (required)
        BINANCE_API_SECRET (required)
        BINANCE_USE_TESTNET (optional, default: true)
        BINANCE_RECV_WINDOW (optional, default: 5000 ms)
    """
    env_file = env_path or Path(__file__).resolve().parent.parent / ".env"
    _maybe_load_dotenv(env_file)

    api_key = _get_env("BINANCE_API_KEY")
    api_secret = _get_env("BINANCE_API_SECRET")

    use_testnet_raw = os.getenv("BINANCE_USE_TESTNET", "true").lower()
    use_testnet = use_testnet_raw in {"1", "true", "yes", "on"}

    recv_window_raw = os.getenv("BINANCE_RECV_WINDOW", "5000")
    try:
        recv_window = int(recv_window_raw)
    except ValueError as exc:
        raise ValueError("BINANCE_RECV_WINDOW must be an integer (milliseconds)") from exc

    if recv_window <= 0:
        raise ValueError("BINANCE_RECV_WINDOW must be positive")

    return BinanceConfig(
        api_key=api_key,
        api_secret=api_secret,
        use_testnet=use_testnet,
        recv_window=recv_window,
    )
