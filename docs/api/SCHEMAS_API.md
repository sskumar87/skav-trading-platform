# Message Schemas API Reference

## Overview

The schemas module defines all message types used in SKAV Trading Platform with strong typing and serialization.

---

## Base Classes

### BaseMessage

Base class for all messages.

**Attributes:**
- `message_id` (str): Unique message identifier (UUID)
- `message_type` (MessageType): Type of message
- `timestamp` (str): ISO 8601 timestamp
- `source_service` (str): Service that created the message

**Methods:**

#### `to_dict() -> dict`

Convert message to dictionary.

**Returns:**
- `dict`: Message as dictionary

#### `to_json() -> str`

Serialize message to JSON string.

**Returns:**
- `str`: JSON-serialized message

#### `from_dict(cls, data: dict) -> BaseMessage`

Create message from dictionary.

**Parameters:**
- `data` (dict): Message data

**Returns:**
- `BaseMessage`: Deserialized message

**Example:**
```python
from skav_trading import NewOrderMessage, OrderType, MessageType

# Create message
order = NewOrderMessage(
    message_id="",  # Auto-generated
    message_type=MessageType.NEW_ORDER,
    timestamp="",  # Auto-generated
    source_service="strategy_service",
    symbol="EURUSD",
    order_type=OrderType.BUY,
    volume=0.1
)

# Serialize
json_str = order.to_json()

# Deserialize
restored = NewOrderMessage.from_dict(json.loads(json_str))
```

---

## Enumerations

### MessageType

Message type enumeration.

**Values:**
- `NEW_ORDER` - New order request
- `MODIFY_ORDER` - Modify existing order
- `CANCEL_ORDER` - Cancel pending order
- `CLOSE_POSITION` - Close open position
- `ACCOUNT_STATUS` - Account status update
- `ORDER_EXECUTION` - Order execution result
- `TRADING_SIGNAL` - Trading strategy signal
- `ERROR` - Error notification
- `HEALTH_CHECK` - Service health status
- `TICK_DATA` - Market tick data

### OrderType

Order type enumeration.

**Values:**
- `BUY` - Market buy order
- `SELL` - Market sell order
- `BUY_LIMIT` - Buy limit order
- `SELL_LIMIT` - Sell limit order
- `BUY_STOP` - Buy stop order
- `SELL_STOP` - Sell stop order
- `BUY_STOP_LIMIT` - Buy stop limit order
- `SELL_STOP_LIMIT` - Sell stop limit order

### OrderStatus

Order status enumeration.

**Values:**
- `PENDING` - Order pending execution
- `EXECUTED` - Order successfully executed
- `FAILED` - Order execution failed
- `CANCELLED` - Order cancelled
- `MODIFIED` - Order modified
- `REJECTED` - Order rejected by broker

---

## Trading Messages

### NewOrderMessage

Message for creating new trading orders.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `symbol` (str): Trading symbol (e.g., "EURUSD")
- `order_type` (OrderType): Type of order
- `volume` (float): Order volume/lot size
- `price` (float | None): Order price (required for limit orders)
- `stop_loss` (float | None): Stop loss price
- `take_profit` (float | None): Take profit price
- `comment` (str | None): Order comment
- `magic_number` (int | None): Magic number for identification
- `target_accounts` (List[str] | None): Target account IDs (None = all accounts)

**Example:**
```python
from skav_trading import NewOrderMessage, OrderType, MessageType

# Market order
market_order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="strategy",
    symbol="GBPUSD",
    order_type=OrderType.BUY,
    volume=0.5,
    stop_loss=1.2500,
    take_profit=1.2700
)

# Limit order
limit_order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="strategy",
    symbol="EURUSD",
    order_type=OrderType.BUY_LIMIT,
    volume=0.1,
    price=1.1000,  # Required for limit orders
    stop_loss=1.0950,
    take_profit=1.1050,
    comment="Support level entry",
    magic_number=12345
)

# Targeted order (specific accounts only)
targeted_order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="strategy",
    symbol="USDJPY",
    order_type=OrderType.SELL,
    volume=0.2,
    target_accounts=["account_1", "account_3"]  # Only these accounts
)
```

---

### ModifyOrderMessage

Message for modifying existing orders.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `ticket` (int): Order ticket number
- `new_price` (float | None): New order price
- `new_sl` (float | None): New stop loss
- `new_tp` (float | None): New take profit

**Example:**
```python
modify = ModifyOrderMessage(
    message_id="",
    message_type=MessageType.MODIFY_ORDER,
    timestamp="",
    source_service="risk_manager",
    ticket=123456,
    new_sl=1.0950,  # Move stop loss
    new_tp=1.1100   # Move take profit
)
```

---

### CancelOrderMessage

Message for cancelling pending orders.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `ticket` (int): Order ticket number
- `reason` (str | None): Cancellation reason

**Example:**
```python
cancel = CancelOrderMessage(
    message_id="",
    message_type=MessageType.CANCEL_ORDER,
    timestamp="",
    source_service="risk_manager",
    ticket=123456,
    reason="Risk limit exceeded"
)
```

---

### ClosePositionMessage

Message for closing open positions.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `ticket` (int): Position ticket number
- `volume` (float | None): Volume to close (None = close all)
- `reason` (str | None): Close reason

**Example:**
```python
# Close entire position
close_all = ClosePositionMessage(
    message_id="",
    message_type=MessageType.CLOSE_POSITION,
    timestamp="",
    source_service="strategy",
    ticket=123456
)

# Partial close
close_partial = ClosePositionMessage(
    message_id="",
    message_type=MessageType.CLOSE_POSITION,
    timestamp="",
    source_service="strategy",
    ticket=123456,
    volume=0.5,  # Close only 0.5 lots
    reason="Take partial profit"
)
```

---

## Status Messages

### OrderExecutionMessage

Message reporting order execution results.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `account_id` (str): Account that executed order
- `ticket` (int | None): Resulting ticket number
- `status` (OrderStatus): Execution status
- `fill_price` (float | None): Actual fill price
- `original_message_id` (str): ID of original order message
- `error_message` (str | None): Error details if failed

**Example:**
```python
# Successful execution
execution = OrderExecutionMessage(
    message_id="",
    message_type=MessageType.ORDER_EXECUTION,
    timestamp="",
    source_service="mt5_service",
    account_id="account_1",
    ticket=789012,
    status=OrderStatus.EXECUTED,
    fill_price=1.1023,
    original_message_id="uuid-of-order-message"
)

# Failed execution
failed = OrderExecutionMessage(
    message_id="",
    message_type=MessageType.ORDER_EXECUTION,
    timestamp="",
    source_service="mt5_service",
    account_id="account_2",
    ticket=None,
    status=OrderStatus.FAILED,
    fill_price=None,
    original_message_id="uuid-of-order-message",
    error_message="Insufficient margin"
)
```

---

### AccountStatusMessage

Message with account status information.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `account_id` (str): Account identifier
- `balance` (float): Account balance
- `equity` (float): Account equity
- `margin` (float): Used margin
- `free_margin` (float): Free margin
- `margin_level` (float): Margin level percentage
- `open_positions` (int): Number of open positions
- `open_orders` (int): Number of pending orders

**Example:**
```python
status = AccountStatusMessage(
    message_id="",
    message_type=MessageType.ACCOUNT_STATUS,
    timestamp="",
    source_service="mt5_service",
    account_id="account_1",
    balance=10000.00,
    equity=10250.50,
    margin=500.00,
    free_margin=9750.50,
    margin_level=2050.10,
    open_positions=3,
    open_orders=2
)
```

---

## Strategy Messages

### TradingSignalMessage

Message with trading strategy signals.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `signal_id` (str): Unique signal identifier
- `symbol` (str): Trading symbol
- `action` (str): Signal action ("BUY", "SELL", "HOLD", "EXIT")
- `strength` (float): Signal strength/confidence (0.0 - 1.0)
- `indicators` (dict | None): Supporting indicator values
- `reason` (str | None): Signal reasoning

**Example:**
```python
signal = TradingSignalMessage(
    message_id="",
    message_type=MessageType.TRADING_SIGNAL,
    timestamp="",
    source_service="sma_strategy",
    signal_id="sma_cross_1234",
    symbol="EURUSD",
    action="BUY",
    strength=0.85,
    indicators={
        "sma_20": 1.1020,
        "sma_50": 1.1000,
        "rsi": 45
    },
    reason="SMA 20 crossed above SMA 50"
)
```

---

## System Messages

### ErrorMessage

Message for error notifications.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `error_code` (str): Error code
- `error_message` (str): Human-readable error message
- `original_message_id` (str | None): ID of message that caused error
- `stack_trace` (str | None): Stack trace (for debugging)

**Example:**
```python
error = ErrorMessage(
    message_id="",
    message_type=MessageType.ERROR,
    timestamp="",
    source_service="mt5_service",
    error_code="ORDER_EXECUTION_FAILED",
    error_message="Order rejected: Invalid volume",
    original_message_id="uuid-of-failed-order",
    stack_trace="Traceback (most recent call last)..."
)
```

---

### HealthCheckMessage

Message for service health status.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `service_name` (str): Name of service
- `status` (str): Health status ("HEALTHY", "DEGRADED", "UNHEALTHY")
- `details` (dict | None): Additional health details
- `uptime_seconds` (int | None): Service uptime

**Example:**
```python
health = HealthCheckMessage(
    message_id="",
    message_type=MessageType.HEALTH_CHECK,
    timestamp="",
    source_service="mt5_service",
    service_name="mt5_account_1",
    status="HEALTHY",
    details={
        "mt5_connected": True,
        "broker_connected": True,
        "pending_messages": 5
    },
    uptime_seconds=86400
)
```

---

### TickDataMessage

Message with market tick data.

**Extends:** `BaseMessage`

**Additional Attributes:**
- `symbol` (str): Trading symbol
- `bid` (float): Bid price
- `ask` (float): Ask price
- `volume` (int | None): Tick volume

**Example:**
```python
tick = TickDataMessage(
    message_id="",
    message_type=MessageType.TICK_DATA,
    timestamp="",
    source_service="market_data_feed",
    symbol="EURUSD",
    bid=1.1020,
    ask=1.1022,
    volume=100
)
```

---

## Utility Functions

### deserialize_message

Deserialize JSON string to appropriate message object.

**Signature:**
```python
def deserialize_message(json_str: str) -> BaseMessage
```

**Parameters:**
- `json_str` (str): JSON-serialized message

**Returns:**
- `BaseMessage`: Deserialized message of correct type

**Raises:**
- `ValueError`: If message_type is unknown
- `json.JSONDecodeError`: If JSON is invalid

**Example:**
```python
from skav_trading import deserialize_message

# Receive message as string
message_str = '{"message_type": "NEW_ORDER", "symbol": "EURUSD", ...}'

# Deserialize to correct type
message = deserialize_message(message_str)

# Check type
if isinstance(message, NewOrderMessage):
    print(f"Order for {message.symbol}")
elif isinstance(message, OrderExecutionMessage):
    print(f"Execution: {message.status}")
```

---

## Message Creation Patterns

### Auto-Generated Fields

message_id and timestamp are auto-generated if empty:

```python
order = NewOrderMessage(
    message_id="",  # Will be auto-generated UUID
    message_type=MessageType.NEW_ORDER,
    timestamp="",  # Will be auto-generated ISO timestamp
    source_service="my_service",
    symbol="EURUSD",
    order_type=OrderType.BUY,
    volume=0.1
)

print(order.message_id)  # "550e8400-e29b-41d4-a716-446655440000"
print(order.timestamp)   # "2026-01-17T10:30:00.123456"
```

### Message Chaining

Link messages using message_id:

```python
# 1. Create order
order = NewOrderMessage(...)
await broker.publish('orders/new_order', order.to_json())

# 2. Report execution (link via original_message_id)
execution = OrderExecutionMessage(
    message_id="",
    message_type=MessageType.ORDER_EXECUTION,
    timestamp="",
    source_service="mt5_service",
    account_id="account_1",
    ticket=123456,
    status=OrderStatus.EXECUTED,
    fill_price=1.1023,
    original_message_id=order.message_id  # Link!
)
await broker.publish('account/executions', execution.to_json())
```

### Partial Messages

Some fields are optional:

```python
# Minimal order (market order)
simple_order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="strategy",
    symbol="EURUSD",
    order_type=OrderType.BUY,
    volume=0.1
    # price, stop_loss, take_profit, comment all optional
)

# Full order (all fields)
full_order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="strategy",
    symbol="EURUSD",
    order_type=OrderType.BUY_LIMIT,
    volume=0.1,
    price=1.1000,
    stop_loss=1.0950,
    take_profit=1.1050,
    comment="Support level entry",
    magic_number=12345,
    target_accounts=["account_1"]
)
```

---

## Validation

Messages validate required fields on creation:

```python
# Missing required field
try:
    order = NewOrderMessage(
        message_id="",
        message_type=MessageType.NEW_ORDER,
        timestamp="",
        source_service="strategy",
        symbol="EURUSD",
        order_type=OrderType.BUY
        # Missing: volume (required!)
    )
except TypeError:
    print("Missing required field")

# Invalid type
try:
    order = NewOrderMessage(
        message_id="",
        message_type=MessageType.NEW_ORDER,
        timestamp="",
        source_service="strategy",
        symbol="EURUSD",
        order_type="INVALID",  # Should be OrderType enum
        volume=0.1
    )
except ValueError:
    print("Invalid order type")
```

---

## Best Practices

### 1. Always Use Enums

```python
# Good
order_type=OrderType.BUY

# Bad
order_type="BUY"
```

### 2. Provide Source Service

```python
# Good
source_service="my_strategy_v2"

# Bad
source_service=""
```

### 3. Use Type Hints

```python
from skav_trading import NewOrderMessage

def process_order(order: NewOrderMessage):
    # IDE autocomplete works
    print(order.symbol)
```

### 4. Handle Deserialization Errors

```python
try:
    message = deserialize_message(json_str)
except ValueError as e:
    logger.error(f"Unknown message type: {e}")
except json.JSONDecodeError as e:
    logger.error(f"Invalid JSON: {e}")
```

---

This API reference covers all message types and utilities in the SKAV Trading Platform schemas module.
