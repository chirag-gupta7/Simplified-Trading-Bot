"""Command-line user input collection and validation for the trading bot.
This module gathers and validates order parameters using interactive prompts.
No Binance logic or trading orchestration lives here.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping, Optional
class _Color:
    GREEN = "\033[92m"
    RED = "\033[91m"
    CYAN = "\033[96m"
    RESET = "\033[0m"
def _c(text: str, color: str) -> str:
    return f"{color}{text}{_Color.RESET}"
@dataclass
class CLIArgs:
    """Validated user inputs for a single order request."""
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float]
    stop_price: Optional[float]
    leverage: int
    use_testnet: bool
def _prompt(message: str) -> str:
    return input(message).strip()
def _require_symbol() -> str:
    while True:
        value = _prompt("Enter trading pair (e.g., BTCUSDT): ").upper()
        if value:
            return value
        print("Symbol cannot be empty. Please try again.")
def _require_side() -> str:
    while True:
        value = _prompt("Enter side (BUY/SELL): ").upper()
        if value in {"BUY", "SELL"}:
            return value
        print("Side must be BUY or SELL. Please try again.")
def _require_order_type() -> str:
    while True:
        value = _prompt("Enter order type (MARKET/LIMIT/STOP_LOSS_LIMIT): ").upper()
        if value in {"MARKET", "LIMIT", "STOP_LOSS_LIMIT"}:
            return value
        print("Order type must be MARKET, LIMIT, or STOP_LOSS_LIMIT. Please try again.")
def _require_positive_float(field: str) -> float:
    while True:
        raw = _prompt(f"Enter {field}: ")
        try:
            val = float(raw)
        except ValueError:
            print(f"{field.capitalize()} must be a number. Please try again.")
            continue
        if val <= 0:
            print(f"{field.capitalize()} must be greater than 0. Please try again.")
            continue
        return val
def collect_order_inputs() -> CLIArgs:
    """Interactively collect and validate order parameters from the user."""
    print("\n" + _c("=== New Order ===", _Color.CYAN))
    symbol = _require_symbol()
    side = _require_side()
    order_type = _require_order_type()
    quantity = _require_positive_float("quantity")
    price: Optional[float] = None
    stop_price: Optional[float] = None
    if order_type == "LIMIT":
        price = _require_positive_float("price")
    elif order_type == "STOP_LOSS_LIMIT":
        stop_price = _require_positive_float("stop price")
        price = _require_positive_float("limit price")
    return CLIArgs(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        leverage=1,
        use_testnet=True,
    )
def parse_args(argv: Optional[list[str]] = None) -> CLIArgs:  # noqa: ARG001
    """Compatibility wrapper to match existing main() signature.
    Ignores argv and collects inputs interactively.
    """
    return collect_order_inputs()
def prompt_menu() -> str:
    """Display a simple menu and return the chosen action."""
    print("\n" + _c("=== Trading Bot Menu ===", _Color.CYAN))
    print("1) Place order")
    print("2) Exit")
    while True:
        choice = _prompt("Select an option (1-2): ")
        if choice == "1":
            return "order"
        if choice == "2":
            return "exit"
        print("Please enter 1 or 2.")
def display_order_summary(order_response: Mapping[str, Any]) -> None:
    """Render a human-readable summary of an order response."""
    order_id = order_response.get("orderId") or order_response.get("order_id")
    status = order_response.get("status")
    executed_qty = order_response.get("executedQty") or order_response.get("executed_qty")
    price = order_response.get("price")
    print("\n" + _c("=== Order Result ===", _Color.CYAN))
    print(f"  Order ID         : {order_id if order_id is not None else 'N/A'}")
    print(f"  Status           : {status if status is not None else 'N/A'}")
    print(f"  Executed Qty     : {executed_qty if executed_qty is not None else 'N/A'}")
    if price is not None:
        print(f"  Price            : {price}")
    else:
        print("  Price            : N/A (not returned for MARKET or absent)")
    print(_c("Success", _Color.GREEN))
