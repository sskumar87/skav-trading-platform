# Broker API Reference

## Overview

The broker module provides the messaging infrastructure for SKAV Trading Platform using Redis Streams.

---

## Classes

### BrokerFactory

Factory class for creating message broker instances.

#### Methods

##### `create_broker(broker_type: str, **kwargs) -> MessageBroker`

Create and return a message broker instance.

**Parameters:**
- `broker_type` (str): Type of broker to create. Currently only 'redis' is supported.
- `**kwargs`: Broker-specific configuration parameters

**Returns:**
- `MessageBroker`: Configured broker instance

**Raises:**
- `ValueError`: If broker_type is not supported

**Example:**
```python
from skav_trading import BrokerFactory

broker = BrokerFactory.create_broker(
    'redis',
    host='localhost',
    port=6379,
    consumer_group='my_service'
)
```

---

### MessageBroker

Abstract base class defining the message broker interface.

#### Properties

- `host` (str): Redis server hostname
- `port` (int): Redis server port
- `password` (str | None): Redis authentication password
- `db` (int): Redis database number
- `consumer_group` (str): Consumer group name
- `consumer_name` (str): Consumer name within the group
- `max_stream_length` (int): Maximum messages per stream
- `claim_min_idle_time` (int): Claim timeout in milliseconds

#### Abstract Methods

Must be implemented by concrete broker classes.

##### `async connect() -> None`

Connect to the message broker.

**Raises:**
- `ConnectionError`: If connection fails

**Example:**
```python
await broker.connect()
```

##### `async disconnect() -> None`

Disconnect from the message broker.

**Example:**
```python
await broker.disconnect()
```

##### `async publish(topic: str, message: str) -> str`

Publish a message to a topic/stream.

**Parameters:**
- `topic` (str): Topic/stream name
- `message` (str): JSON-serialized message

**Returns:**
- `str`: Message ID from broker

**Example:**
```python
msg_id = await broker.publish('orders/new_order', order.to_json())
print(f"Published: {msg_id}")
```

##### `async subscribe(topics: List[str], callback: Callable) -> None`

Subscribe to topics and process messages with callback.

**Parameters:**
- `topics` (List[str]): List of topic names to subscribe to
- `callback` (Callable): Async function `(topic: str, message: str) -> None`

**Example:**
```python
async def handle_message(topic: str, message: str):
    print(f"Received on {topic}: {message}")

await broker.subscribe(['orders/new_order'], handle_message)
```

##### `async unsubscribe(topics: List[str]) -> None`

Unsubscribe from topics.

**Parameters:**
- `topics` (List[str]): List of topic names to unsubscribe from

**Example:**
```python
await broker.unsubscribe(['orders/new_order'])
```

##### `async health_check() -> bool`

Check broker connection health.

**Returns:**
- `bool`: True if healthy, False otherwise

**Example:**
```python
if await broker.health_check():
    print("Broker is healthy")
```

---

### RedisStreamsBroker

Redis Streams implementation of MessageBroker.

#### Constructor Parameters

```python
RedisStreamsBroker(
    host: str = 'localhost',
    port: int = 6379,
    password: Optional[str] = None,
    db: int = 0,
    consumer_group: str = 'default_group',
    consumer_name: Optional[str] = None,
    max_stream_length: int = 10000,
    claim_min_idle_time: int = 60000
)
```

**Parameters:**
- `host`: Redis server hostname
- `port`: Redis server port
- `password`: Redis password (None for no auth)
- `db`: Redis database number (0-15)
- `consumer_group`: Consumer group name (unique per service instance)
- `consumer_name`: Consumer name (auto-generated if None)
- `max_stream_length`: Max messages per stream before trimming
- `claim_min_idle_time`: Milliseconds before claiming pending messages

#### Additional Methods

##### `async get_stream_info(topic: str) -> Dict[str, Any]`

Get information about a stream.

**Parameters:**
- `topic` (str): Stream name

**Returns:**
- `Dict[str, Any]`: Stream information including length, groups, etc.

**Example:**
```python
info = await broker.get_stream_info('orders/new_order')
print(f"Stream length: {info['length']}")
```

##### `async get_pending_count(topic: str) -> int`

Get count of pending messages for this consumer group.

**Parameters:**
- `topic` (str): Stream name

**Returns:**
- `int`: Number of pending messages

**Example:**
```python
pending = await broker.get_pending_count('orders/new_order')
if pending > 100:
    print(f"Warning: {pending} pending messages")
```

##### `async trim_stream(topic: str) -> None`

Trim stream to max_stream_length.

**Parameters:**
- `topic` (str): Stream name

**Example:**
```python
await broker.trim_stream('orders/new_order')
```

##### `async delete_consumer_group(topic: str) -> None`

Delete the consumer group from a stream.

**Parameters:**
- `topic` (str): Stream name

**Example:**
```python
await broker.delete_consumer_group('orders/new_order')
```

#### Private Methods

##### `async _claim_pending_messages() -> None`

Automatically claim messages that have been idle > claim_min_idle_time.
Called periodically by background task.

This provides automatic failover - if a service crashes with pending messages,
another service will claim and process them after the timeout.

##### `async _maintain_connection() -> None`

Background task that periodically checks connection health and reconnects if needed.

##### `async _process_messages(topics: List[str], callback: Callable) -> None`

Main message processing loop. Reads messages from subscribed streams and calls
the callback function.

---

## Usage Examples

### Basic Pub/Sub

```python
from skav_trading import BrokerFactory
import asyncio

async def main():
    # Create publisher
    publisher = BrokerFactory.create_broker('redis', host='localhost')
    await publisher.connect()
    
    # Create subscriber
    subscriber = BrokerFactory.create_broker(
        'redis',
        host='localhost',
        consumer_group='my_service'
    )
    await subscriber.connect()
    
    # Subscribe
    async def on_message(topic, message):
        print(f"Received: {message}")
    
    await subscriber.subscribe(['test/topic'], on_message)
    
    # Publish
    await publisher.publish('test/topic', '{"data": "hello"}')
    
    # Wait for message
    await asyncio.sleep(1)
    
    # Cleanup
    await publisher.disconnect()
    await subscriber.disconnect()

asyncio.run(main())
```

### Order Broadcasting

```python
from skav_trading import BrokerFactory, NewOrderMessage, OrderType, MessageType

async def broadcast_order():
    # Create broker
    broker = BrokerFactory.create_broker('redis')
    await broker.connect()
    
    # Create order
    order = NewOrderMessage(
        message_id="",
        message_type=MessageType.NEW_ORDER,
        timestamp="",
        source_service="strategy",
        symbol="EURUSD",
        order_type=OrderType.BUY,
        volume=0.1,
        stop_loss=1.0900,
        take_profit=1.1100
    )
    
    # Publish to all accounts
    msg_id = await broker.publish('orders/new_order', order.to_json())
    print(f"Order broadcasted: {msg_id}")
    
    await broker.disconnect()
```

### Consumer with ACK

```python
from skav_trading import BrokerFactory, deserialize_message

async def consume_orders(account_id: str):
    broker = BrokerFactory.create_broker(
        'redis',
        consumer_group=f'account_{account_id}'  # Unique per account
    )
    await broker.connect()
    
    async def handle_order(topic, message_str):
        # Deserialize
        message = deserialize_message(message_str)
        
        try:
            # Process order
            print(f"Processing order: {message.symbol}")
            # ... execute on MT5 ...
            
            # Message is auto-ACKed by broker
            print("Order executed successfully")
            
        except Exception as e:
            # Don't ACK on error - let it be claimed
            print(f"Order failed: {e}")
            raise
    
    await broker.subscribe(['orders/new_order'], handle_order)
    
    # Keep running
    await asyncio.Event().wait()

asyncio.run(consume_orders('account_1'))
```

### Health Monitoring

```python
async def monitor_broker_health():
    broker = BrokerFactory.create_broker('redis')
    await broker.connect()
    
    while True:
        # Check health
        healthy = await broker.health_check()
        
        if not healthy:
            print("WARNING: Broker unhealthy!")
        
        # Check pending messages
        pending = await broker.get_pending_count('orders/new_order')
        if pending > 50:
            print(f"WARNING: {pending} pending messages")
        
        # Check stream length
        info = await broker.get_stream_info('orders/new_order')
        print(f"Stream length: {info['length']}")
        
        await asyncio.sleep(30)
```

### Error Recovery

```python
async def resilient_consumer():
    broker = BrokerFactory.create_broker('redis')
    
    while True:
        try:
            await broker.connect()
            
            async def handle(topic, msg):
                print(f"Received: {msg}")
            
            await broker.subscribe(['orders/new_order'], handle)
            await asyncio.Event().wait()
            
        except Exception as e:
            print(f"Error: {e}, reconnecting in 5s...")
            await asyncio.sleep(5)
```

---

## Configuration Best Practices

### Consumer Group Naming

**For broadcast (all services receive all messages):**
```python
# Each MT5 account gets unique group
broker1 = BrokerFactory.create_broker('redis', consumer_group='account_1')
broker2 = BrokerFactory.create_broker('redis', consumer_group='account_2')

# Both receive ALL messages
```

**For load balancing (messages distributed across services):**
```python
# Same group for all instances
broker1 = BrokerFactory.create_broker('redis', consumer_group='workers')
broker2 = BrokerFactory.create_broker('redis', consumer_group='workers')

# Messages split between instances
```

### Stream Length Management

```python
# Low volume (< 100 msg/day)
max_stream_length = 1000

# Medium volume (< 10k msg/day)
max_stream_length = 10000  # Default

# High volume (> 10k msg/day)
max_stream_length = 50000
```

### Claim Timeout

```python
# Fast failover (10 seconds)
claim_min_idle_time = 10000

# Balanced (60 seconds) - Default
claim_min_idle_time = 60000

# Slow failover (5 minutes)
claim_min_idle_time = 300000
```

---

## Thread Safety

**All methods are async and not thread-safe.**

For multi-threaded applications, create separate broker instances per thread:

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

def worker_thread(thread_id):
    async def run():
        broker = BrokerFactory.create_broker('redis')
        await broker.connect()
        # ... use broker ...
        await broker.disconnect()
    
    asyncio.run(run())

with ThreadPoolExecutor(max_workers=4) as executor:
    for i in range(4):
        executor.submit(worker_thread, i)
```

---

## Performance Considerations

### Connection Pooling

Single broker instance reuses one Redis connection:
```python
# Good: Reuse broker
broker = BrokerFactory.create_broker('redis')
await broker.connect()

for i in range(1000):
    await broker.publish('topic', f'message {i}')

# Bad: Create new broker each time
for i in range(1000):
    broker = BrokerFactory.create_broker('redis')
    await broker.connect()
    await broker.publish('topic', f'message {i}')
    await broker.disconnect()
```

### Batch Publishing

```python
# Efficient
messages = [msg1, msg2, msg3, ...]
for msg in messages:
    await broker.publish('topic', msg.to_json())

# Consider using pipeline for better performance
```

### Subscribe Pattern

```python
# Efficient: Subscribe to multiple topics at once
await broker.subscribe(['orders/new', 'orders/modify', 'orders/cancel'], handler)

# Inefficient: Separate subscriptions
await broker.subscribe(['orders/new'], handler)
await broker.subscribe(['orders/modify'], handler)
await broker.subscribe(['orders/cancel'], handler)
```

---

## Error Codes

Broker methods may raise:

- `ConnectionError`: Redis connection failed
- `TimeoutError`: Operation timed out
- `ValueError`: Invalid parameters
- `redis.RedisError`: Redis-specific errors

Always wrap broker calls in try/except for production:

```python
try:
    await broker.publish('topic', message)
except ConnectionError:
    logger.error("Lost connection to broker")
    # Handle reconnection
except Exception as e:
    logger.error(f"Unexpected error: {e}")
```

---

This API reference covers all public methods and common usage patterns for the SKAV Trading Platform broker module.
