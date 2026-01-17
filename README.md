# SKAV Trading Platform

<div align="center">

![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

**Production-ready event-driven trading platform for MetaTrader5**

Core messaging infrastructure with Redis Streams

</div>

---

## Overview

SKAV Trading Platform provides the **core messaging infrastructure** for building reliable, event-driven trading systems. Built on Redis Streams for message persistence, delivery guarantees, and automatic failover.

### Architecture

```
skav-trading-platform (core)
    ├── Redis Streams broker
    ├── Message schemas
    └── Consumer groups
    
    ↓ (used by services)
    
    ├── mt5-service
    ├── strategy-service
    └── monitoring-service
```

---

## ✨ Features

- **Message Persistence** - All messages stored in Redis Streams
- **Delivery Guarantees** - ACK-based confirmation
- **Consumer Groups** - Broadcast messaging with independent consumption
- **Automatic Failover** - Pending messages claimed by other consumers
- **Message Schemas** - Strongly typed message definitions
- **Cross-Platform** - Works on Windows, macOS, and Linux

---

## Installation

### From PyPI (when published)

```bash
pip install skav-trading-platform
```

### From Source

```bash
git clone https://github.com/YOUR_ORG/skav-trading-platform.git
cd skav-trading-platform
pip install -e .
```

---

## Quick Start

### Basic Usage

```python
from skav_trading import BrokerFactory, NewOrderMessage, OrderType, MessageType

# Create broker
broker = BrokerFactory.create_broker(
    'redis',
    host='localhost',
    port=6379,
    consumer_group='my_service'
)

# Connect
await broker.connect()

# Create and publish order
order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="my_app",
    symbol="EURUSD",
    order_type=OrderType.BUY,
    volume=0.1
)

msg_id = await broker.publish('orders/new_order', order.to_json())

# Subscribe to messages
async def on_message(topic, message):
    print(f"Received: {message}")

await broker.subscribe(['orders/new_order'], on_message)
```

---

## Message Types

### Trading Orders

- `NewOrderMessage` - Create new trading orders
- `ModifyOrderMessage` - Modify existing orders
- `CancelOrderMessage` - Cancel pending orders
- `ClosePositionMessage` - Close open positions

### Status Updates

- `AccountStatusMessage` - Account status updates
- `OrderExecutionMessage` - Order execution results
- `TradingSignalMessage` - Trading strategy signals

### System

- `ErrorMessage` - Error notifications
- `HealthCheckMessage` - Service health status
- `TickDataMessage` - Market tick data

---

## Configuration

### Broker Parameters

```python
broker = BrokerFactory.create_broker(
    broker_type='redis',
    host='localhost',              # Redis host
    port=6379,                     # Redis port
    password=None,                 # Redis password (recommended for production)
    db=0,                          # Redis database
    consumer_group='my_group',     # Consumer group (unique per service)
    consumer_name='my_consumer',   # Consumer name
    max_stream_length=10000,       # Max messages per stream
    claim_min_idle_time=60000      # Claim timeout (milliseconds)
)
```

---

## SKAV Ecosystem

This is the **core package** used by all SKAV services:

### Services

- **[mt5-service](https://github.com/YOUR_ORG/mt5-service)** - MetaTrader5 integration
  - Order execution
  - Account management
  - Multi-account support

- **[strategy-service](https://github.com/YOUR_ORG/strategy-service)** - Trading strategies
  - Signal generation
  - Strategy framework
  - Technical indicators

- **[monitoring-service](https://github.com/YOUR_ORG/monitoring-service)** - Observability
  - Event logging
  - Analytics
  - Performance metrics

### Installation with Services

```bash
# Install core
pip install skav-trading-platform

# Install services you need
pip install mt5-service
pip install strategy-service
pip install monitoring-service
```

---

## Cross-Platform Deployment

### Option 1: All on Windows

```bash
# Start Redis
docker-compose up -d redis

# Run services
python -m mt5_service.launcher
```

### Option 2: Redis on Mac, Services on Windows

**On MacBook (Redis):**
```bash
brew install redis
redis-server config/redis.conf
```

**On Windows (Services):**
```python
# Configure broker with MacBook IP
broker = BrokerFactory.create_broker(
    'redis',
    host='192.168.1.100',  # MacBook IP
    password='your_password'
)
```

---

## API Reference

### BrokerFactory

```python
BrokerFactory.create_broker(broker_type: str, **kwargs) -> MessageBroker
```

Create a message broker instance.

### MessageBroker Methods

```python
async def connect() -> None
async def disconnect() -> None
async def publish(topic: str, message: str) -> str
async def subscribe(topics: List[str], callback: Callable) -> None
async def unsubscribe(topics: List[str]) -> None
async def health_check() -> bool
async def get_stream_info(topic: str) -> Dict
async def get_pending_count(topic: str) -> int
async def trim_stream(topic: str) -> None
```

---

## Examples

### Example 1: Publisher

```python
from skav_trading import BrokerFactory, NewOrderMessage

broker = BrokerFactory.create_broker('redis')
await broker.connect()

order = NewOrderMessage(
    message_id="",
    message_type=MessageType.NEW_ORDER,
    timestamp="",
    source_service="publisher",
    symbol="GBPUSD",
    order_type=OrderType.BUY,
    volume=0.5
)

await broker.publish('orders/new_order', order.to_json())
```

### Example 2: Consumer

```python
from skav_trading import BrokerFactory

broker = BrokerFactory.create_broker(
    'redis',
    consumer_group='mt5_account_1'  # Unique per account
)
await broker.connect()

async def handle_order(topic, message):
    # Process order
    print(f"Processing: {message}")

await broker.subscribe(['orders/new_order'], handle_order)
```

---

## Dependencies

- `redis` >= 4.0.0
- Python 3.9+

---

## Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run tests
pytest tests/

# Run with coverage
pytest tests/ --cov=skav_trading
```

---

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Cross-Platform Deployment](docs/CROSS_PLATFORM.md)
- [Redis Streams Guide](docs/REDIS_STREAMS.md)
- [API Reference](docs/API.md)

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

## Support

- **Issues**: [GitHub Issues](https://github.com/YOUR_ORG/skav-trading-platform/issues)
- **Discussions**: [GitHub Discussions](https://github.com/YOUR_ORG/skav-trading-platform/discussions)

---

<div align="center">

**SKAV Trading Platform - Built with ❤️ for reliable trading automation**

</div>
