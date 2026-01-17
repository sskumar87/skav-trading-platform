# Getting Started with SKAV Trading Platform

## Introduction

Welcome to SKAV Trading Platform! This guide will help you get started with the core messaging infrastructure.

---

## What is SKAV Trading Platform?

SKAV Trading Platform is the **core messaging infrastructure** for building reliable, event-driven trading systems using Redis Streams.

**It provides:**
- Message broker with persistence
- Strongly-typed message schemas
- Consumer groups for broadcast
- Automatic failover
- Delivery guarantees

**It does NOT provide:**
- MT5 integration (see `mt5-service`)
- Trading strategies (see `strategy-service`)
- Monitoring dashboard (see `monitoring-service`)

Think of it as the **foundation** that services build on top of.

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

### Prerequisites

- Python 3.9+
- Redis 5.0+ (for Streams support)

---

## Your First Program

### Step 1: Start Redis

```bash
# Using Docker
docker run -d -p 6379:6379 redis:7-alpine

# Or locally (Mac)
brew install redis
redis-server

# Or locally (Windows)
# Download from https://redis.io/download
```

### Step 2: Create Publisher

```python
# publisher.py
import asyncio
from skav_trading import BrokerFactory

async def main():
    # Create broker
    broker = BrokerFactory.create_broker('redis', host='localhost')
    await broker.connect()
    
    # Publish message
    msg_id = await broker.publish('test/topic', '{"message": "Hello SKAV!"}')
    print(f"Published: {msg_id}")
    
    await broker.disconnect()

asyncio.run(main())
```

### Step 3: Create Subscriber

```python
# subscriber.py
import asyncio
from skav_trading import BrokerFactory

async def main():
    # Create broker with consumer group
    broker = BrokerFactory.create_broker(
        'redis',
        host='localhost',
        consumer_group='my_service'
    )
    await broker.connect()
    
    # Define callback
    async def on_message(topic, message):
        print(f"Received on {topic}: {message}")
    
    # Subscribe
    await broker.subscribe(['test/topic'], on_message)
    
    # Keep running
    await asyncio.Event().wait()

asyncio.run(main())
```

### Step 4: Run

```bash
# Terminal 1: Start subscriber
python subscriber.py

# Terminal 2: Publish messages
python publisher.py
```

**You should see:** "Received on test/topic: ..."

---

## Working with Messages

### Using Typed Messages

```python
from skav_trading import (
    NewOrderMessage, 
    OrderType, 
    MessageType,
    deserialize_message
)

# Create typed message
order = NewOrderMessage(
    message_id="",  # Auto-generated
    message_type=MessageType.NEW_ORDER,
    timestamp="",  # Auto-generated
    source_service="my_strategy",
    symbol="EURUSD",
    order_type=OrderType.BUY,
    volume=0.1,
    stop_loss=1.0900,
    take_profit=1.1100
)

# Serialize
json_str = order.to_json()

# Publish
await broker.publish('orders/new_order', json_str)

# Deserialize
message = deserialize_message(json_str)
print(f"Order for {message.symbol}")
```

---

## Understanding Consumer Groups

### Broadcast Pattern (All Receive)

Use **different consumer groups** for each service:

```python
# Service 1
broker1 = BrokerFactory.create_broker('redis', consumer_group='service_1')

# Service 2
broker2 = BrokerFactory.create_broker('redis', consumer_group='service_2')

# Both subscribe to same topic
await broker1.subscribe(['orders/new'], handler)
await broker2.subscribe(['orders/new'], handler)

# Result: Both services receive ALL messages
```

**Use case:** Broadcasting orders to multiple MT5 accounts

### Load Balancing Pattern (Distributed)

Use **same consumer group** for all instances:

```python
# Instance 1
broker1 = BrokerFactory.create_broker('redis', consumer_group='workers')

# Instance 2
broker2 = BrokerFactory.create_broker('redis', consumer_group='workers')

# Both subscribe
await broker1.subscribe(['tasks'], handler)
await broker2.subscribe(['tasks'], handler)

# Result: Messages split between instances (round-robin)
```

**Use case:** Distributing workload across workers

---

## Configuration

### Basic Configuration

```python
broker = BrokerFactory.create_broker(
    broker_type='redis',      # Only 'redis' currently
    host='localhost',         # Redis hostname
    port=6379,               # Redis port
    password=None,           # Redis password (None = no auth)
    db=0,                    # Redis database (0-15)
    consumer_group='my_app', # Consumer group name
    consumer_name=None       # Auto-generated if None
)
```

### Advanced Configuration

```python
broker = BrokerFactory.create_broker(
    broker_type='redis',
    host='localhost',
    port=6379,
    password='secure_password',
    db=0,
    consumer_group='my_service',
    consumer_name='instance_1',
    max_stream_length=10000,     # Trim to 10k messages
    claim_min_idle_time=60000    # Claim after 60 seconds idle
)
```

---

## Common Patterns

### Request-Reply Pattern

```python
# Service A: Send request
request_id = await broker.publish('requests/process', 
    '{"request_id": "123", "data": "..."}')

# Service B: Process and reply
async def handle_request(topic, message):
    # Process request
    result = process(message)
    
    # Send reply
    await broker.publish('replies/processed',
        f'{{"request_id": "123", "result": "{result}"}}')

await broker.subscribe(['requests/process'], handle_request)
```

### Pub-Sub with Filtering

```python
# Publisher
await broker.publish('events/order', '{"symbol": "EURUSD", ...}')
await broker.publish('events/order', '{"symbol": "GBPUSD", ...}')

# Subscriber with filter
async def handle_order(topic, message_str):
    message = json.loads(message_str)
    
    if message['symbol'] == 'EURUSD':
        # Only process EURUSD
        process_order(message)

await broker.subscribe(['events/order'], handle_order)
```

### Error Handling

```python
async def resilient_service():
    while True:
        try:
            broker = BrokerFactory.create_broker('redis')
            await broker.connect()
            
            async def handler(topic, msg):
                try:
                    # Process message
                    process(msg)
                except Exception as e:
                    # Log error but don't crash
                    logger.error(f"Processing error: {e}")
            
            await broker.subscribe(['orders/new'], handler)
            await asyncio.Event().wait()
            
        except ConnectionError:
            logger.error("Lost connection, reconnecting...")
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            await asyncio.sleep(5)

asyncio.run(resilient_service())
```

---

## Health Monitoring

### Check Broker Health

```python
async def monitor():
    broker = BrokerFactory.create_broker('redis')
    await broker.connect()
    
    while True:
        # Health check
        healthy = await broker.health_check()
        print(f"Broker healthy: {healthy}")
        
        # Stream info
        info = await broker.get_stream_info('orders/new_order')
        print(f"Stream length: {info.get('length', 0)}")
        
        # Pending messages
        pending = await broker.get_pending_count('orders/new_order')
        print(f"Pending: {pending}")
        
        await asyncio.sleep(30)

asyncio.run(monitor())
```

---

## Next Steps

### For MT5 Integration

See `mt5-service` repository for:
- Order execution on MetaTrader5
- Multi-account management
- Position tracking

### For Trading Strategies

See `strategy-service` repository for:
- Strategy framework
- Signal generation
- Technical indicators

### For Monitoring

See `monitoring-service` repository for:
- Event logging
- Analytics
- Performance metrics

---

## Common Issues

### Connection Refused

**Problem:** Can't connect to Redis

**Solution:**
```bash
# Check if Redis is running
redis-cli ping

# Should return PONG

# If not, start Redis
redis-server
```

### Messages Not Received

**Problem:** Subscriber doesn't receive messages

**Check:**
1. Subscriber started before publishing?
2. Topic names match exactly?
3. Consumer group created?

**Debug:**
```bash
# Check stream exists
redis-cli XLEN orders/new_order

# Check consumer groups
redis-cli XINFO GROUPS orders/new_order
```

### Memory Growing

**Problem:** Redis memory increasing

**Solution:**
```python
# Enable stream trimming
broker = BrokerFactory.create_broker(
    'redis',
    max_stream_length=10000  # Keeps last 10k messages
)

# Or manually trim
await broker.trim_stream('orders/new_order')
```

---

## Resources

### Documentation

- [System Architecture](../architecture/SYSTEM_ARCHITECTURE.md)
- [Redis Streams Guide](../architecture/REDIS_STREAMS_GUIDE.md)
- [Broker API Reference](../api/BROKER_API.md)
- [Schemas API Reference](../api/SCHEMAS_API.md)

### Examples

- See `examples/` directory for more patterns
- Check service repositories for real-world usage

### Community

- GitHub Issues: Report bugs
- GitHub Discussions: Ask questions
- Main Platform: https://github.com/YOUR_ORG/skav-trading-platform

---

## Quick Reference

### Import Everything

```python
from skav_trading import (
    # Factory
    BrokerFactory,
    
    # Messages
    NewOrderMessage,
    ModifyOrderMessage,
    CancelOrderMessage,
    ClosePositionMessage,
    OrderExecutionMessage,
    TradingSignalMessage,
    AccountStatusMessage,
    ErrorMessage,
    HealthCheckMessage,
    TickDataMessage,
    
    # Enums
    OrderType,
    OrderStatus,
    MessageType,
    
    # Utilities
    deserialize_message
)
```

### Minimal Publisher

```python
broker = BrokerFactory.create_broker('redis')
await broker.connect()
await broker.publish('topic', 'message')
await broker.disconnect()
```

### Minimal Subscriber

```python
broker = BrokerFactory.create_broker('redis', consumer_group='my_group')
await broker.connect()
await broker.subscribe(['topic'], lambda t, m: print(m))
await asyncio.Event().wait()
```

---

**You're ready to build with SKAV Trading Platform!** 🚀
