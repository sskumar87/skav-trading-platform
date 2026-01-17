# SKAV Trading Platform - Architecture Documentation

## System Overview

SKAV Trading Platform is a production-ready, event-driven system for managing multiple MetaTrader5 accounts using Redis Streams for reliable message delivery.

---

## Architecture Principles

### 1. Event-Driven Design

The platform uses **event-driven architecture** where services communicate through messages:

```
Publisher → Redis Stream → Consumer Groups → Subscribers
```

**Benefits:**
- Loose coupling between services
- Services can be added/removed without affecting others
- Natural scalability
- Replay capability

### 2. Microservices Pattern

Each service is independent and can be:
- Developed separately
- Deployed independently
- Scaled independently
- Maintained by different teams

### 3. Broadcast with Consumer Groups

**Problem:** How to send ONE order to MULTIPLE MT5 accounts?

**Solution:** Consumer Groups

```
Stream: orders/new_order
├── Consumer Group: account_1 → Reads ALL messages
├── Consumer Group: account_2 → Reads ALL messages
└── Consumer Group: account_3 → Reads ALL messages
```

**Each account has its own consumer group, so all accounts receive all messages!**

---

## Core Components

### Redis Streams Broker

**Location:** `skav_trading/broker.py`

**Purpose:** Message backbone with persistence

**Key Features:**
- Message persistence (stored until ACKed)
- Consumer groups (broadcast messaging)
- Message claiming (automatic failover)
- Stream trimming (memory management)

**Class Structure:**
```python
class MessageBroker(ABC):
    """Abstract base class for message brokers"""
    
class RedisStreamsBroker(MessageBroker):
    """Redis Streams implementation"""
    
class BrokerFactory:
    """Factory for creating broker instances"""
```

**Critical Methods:**
```python
async def publish(topic: str, message: str) -> str
    """Publish message to stream, returns message ID"""
    
async def subscribe(topics: List[str], callback: Callable)
    """Subscribe to topics with callback function"""
    
async def _claim_pending_messages()
    """Claim messages idle > claim_min_idle_time"""
```

### Message Schemas

**Location:** `skav_trading/schemas.py`

**Purpose:** Strongly-typed message definitions

**Base Message:**
```python
@dataclass
class BaseMessage:
    message_id: str          # Auto-generated UUID
    message_type: MessageType
    timestamp: str           # Auto-generated ISO timestamp
    source_service: str
```

**Message Types:**

1. **NewOrderMessage** - Create new orders
   - symbol, order_type, volume
   - price (optional for limit orders)
   - stop_loss, take_profit
   - target_accounts (None = all accounts)

2. **ModifyOrderMessage** - Modify existing orders
   - ticket (order ID)
   - new_price, new_sl, new_tp

3. **CancelOrderMessage** - Cancel pending orders
   - ticket

4. **ClosePositionMessage** - Close positions
   - ticket, volume (partial close support)

5. **OrderExecutionMessage** - Execution results
   - ticket, status, fill_price
   - Used for audit trail

6. **TradingSignalMessage** - Strategy signals
   - signal_id, symbol, action
   - strength (confidence level)

7. **AccountStatusMessage** - Account updates
   - balance, equity, margin
   - open_positions, open_orders

8. **ErrorMessage** - Error notifications
   - error_code, error_message
   - original_message_id

9. **HealthCheckMessage** - Service health
   - service_name, status, details

10. **TickDataMessage** - Market data
    - symbol, bid, ask, timestamp

**Serialization:**
```python
# To JSON
json_str = message.to_json()

# From JSON
message = deserialize_message(json_str)
```

---

## Message Flow

### Order Placement Flow

```
1. Strategy Service
   ↓ (creates NewOrderMessage)
   ↓ publish to 'orders/new_order'
   
2. Redis Stream
   ↓ (stores message)
   ↓ (broadcasts to consumer groups)
   
3. MT5 Account Services (all instances)
   ↓ (each reads from own consumer group)
   ↓ (executes order on MT5)
   ↓ (ACKs message)
   ↓ (publishes OrderExecutionMessage)
   
4. Monitoring Service
   ↓ (logs execution to database)
```

### Message Lifecycle

```
PUBLISHED → PENDING → ACKNOWLEDGED
    ↓          ↓           ↓
 In Stream  Claimed    Removed
            (if idle)
```

**States:**
- **Published:** Message added to stream
- **Pending:** Read by consumer, not yet ACKed
- **Claimed:** Idle message claimed by another consumer (failover)
- **Acknowledged:** Successfully processed, removed from pending

---

## Consumer Groups Strategy

### Why Consumer Groups?

**Goal:** Broadcast messages to multiple MT5 accounts

**Problem with traditional pub/sub:**
- Fire-and-forget (no persistence)
- No delivery guarantees
- No failover

**Solution with Consumer Groups:**
- Each MT5 account = unique consumer group
- All groups read ALL messages
- Independent consumption tracking
- Automatic failover via claiming

### Configuration

```python
# Account 1
broker1 = BrokerFactory.create_broker(
    'redis',
    consumer_group='account_1'  # Unique!
)

# Account 2
broker2 = BrokerFactory.create_broker(
    'redis',
    consumer_group='account_2'  # Unique!
)

# Both subscribe to same stream
await broker1.subscribe(['orders/new_order'], handle_order)
await broker2.subscribe(['orders/new_order'], handle_order)

# Both receive ALL messages independently
```

---

## Reliability Features

### 1. Message Persistence

**Problem:** Service crashes → lost messages

**Solution:** Redis Streams + AOF persistence

```conf
# redis.conf
appendonly yes
appendfsync everysec
```

**Result:** Messages survive:
- Service restarts
- Redis restarts
- System crashes

### 2. Delivery Guarantees

**Mechanism:** ACK-based confirmation

```python
# Service reads message
message = await broker.read_message()

# Process order
result = execute_order(message)

# Only ACK if successful
if result.success:
    await broker.acknowledge(message_id)
else:
    # Message stays in PENDING state
    # Will be claimed by another consumer
```

**Guarantee:** At-least-once delivery

### 3. Automatic Failover

**Scenario:** Service crashes with pending messages

**Solution:** Message claiming

```python
# In broker._claim_pending_messages()
# Runs periodically (every 30 seconds)

pending = await redis.xpending(stream, group)
for msg in pending:
    if msg.idle_time > claim_min_idle_time:  # 60 seconds
        # Claim message
        await redis.xclaim(stream, group, consumer, msg.id)
        # Process claimed message
```

**Result:** Zero message loss on service failure

### 4. Idempotency

**Problem:** Duplicate processing if message delivered twice

**Solution:** Idempotency checks

```python
# In MT5 service
processed_messages = set()  # In-memory cache

async def handle_order(topic, message):
    msg_id = message['message_id']
    
    if msg_id in processed_messages:
        logger.info(f"Duplicate message {msg_id}, skipping")
        return
    
    # Process order
    execute_order(message)
    
    # Mark as processed
    processed_messages.add(msg_id)
```

---

## Scalability Considerations

### Horizontal Scaling

**MT5 Services:**
- Each account = separate service instance
- Unlimited accounts supported
- Linear scaling

**Strategy Services:**
- Multiple strategy instances possible
- Each publishes to same streams
- Round-robin processing

**Monitoring Services:**
- Single instance typically sufficient
- Can scale for analytics workload

### Stream Management

**Problem:** Unlimited growth

**Solution:** Stream trimming

```python
max_stream_length = 10000  # Keep last 10k messages

await redis.xtrim(stream, maxlen=max_stream_length, approximate=True)
```

**Trade-off:**
- Memory: 1-5MB per stream (10k messages)
- History: Last 10k messages available
- Performance: Minimal overhead

---

## Cross-Platform Architecture

### Deployment Options

**Option 1: All on Windows**
```
Windows Machine
├── Redis (Docker or native)
├── MT5 Services
├── Strategy Service
└── Monitoring Service
```

**Option 2: Distributed (Recommended)**
```
MacBook/Linux Server          Windows Machine
├── Redis                 →   ├── MT5 Service 1
├── Monitoring Service    →   ├── MT5 Service 2
└── Strategy Service      →   └── MT5 Service 3
```

**Benefits of distributed:**
- Redis on reliable server (Mac/Linux)
- MT5 services where they must be (Windows)
- Better resource utilization

### Network Configuration

**Redis Configuration:**
```conf
# /usr/local/etc/redis.conf (Mac)
bind 0.0.0.0           # Allow remote connections
requirepass PASSWORD    # Security
appendonly yes         # Persistence
```

**Service Configuration:**
```yaml
# config.yaml (Windows)
broker:
  host: 192.168.1.100  # Mac IP
  port: 6379
  password: PASSWORD
```

---

## Performance Characteristics

### Latency

| Metric | Value | Notes |
|--------|-------|-------|
| Publish | <1ms | Local Redis |
| Consume | <1ms | Local Redis |
| Cross-network | 1-5ms | LAN |
| End-to-end | 5-10ms | Strategy → MT5 |

### Throughput

| Metric | Value | Notes |
|--------|-------|-------|
| Messages/sec | 100k+ | Redis Streams |
| Orders/sec | 1000+ | Per MT5 instance |
| Concurrent accounts | Unlimited | Linear scaling |

### Memory

| Component | Memory | Notes |
|-----------|--------|-------|
| Stream (10k msg) | 1-5MB | Per stream |
| Consumer group | <1MB | Per group |
| Redis total | 100-500MB | Typical usage |

---

## Security Considerations

### 1. Redis Authentication

**Always use password in production:**
```conf
requirepass VeryStrongPassword123WithSymbols!@#
```

### 2. Network Security

**Firewall rules:**
```bash
# Only allow specific IPs
iptables -A INPUT -p tcp --dport 6379 -s 192.168.1.0/24 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -j DROP
```

### 3. Credential Management

**Never commit:**
- config.yaml (contains passwords)
- .env files
- Any file with credentials

**Use .gitignore:**
```
config/config.yaml
*.db
*.log
.env
```

### 4. SSL/TLS (Optional)

For Redis over internet:
```python
broker = BrokerFactory.create_broker(
    'redis',
    host='redis.example.com',
    port=6380,
    ssl=True,
    ssl_cert_reqs='required'
)
```

---

## Monitoring and Observability

### Health Checks

**Built-in health check:**
```python
is_healthy = await broker.health_check()
# Returns True if Redis connected and responsive
```

### Stream Monitoring

**Check stream length:**
```python
info = await broker.get_stream_info('orders/new_order')
print(f"Length: {info['length']}")
```

**Check pending messages:**
```python
pending_count = await broker.get_pending_count('orders/new_order')
if pending_count > 100:
    alert("High pending message count!")
```

### Database Logging

**Monitoring service logs:**
- All orders (NewOrderMessage)
- All executions (OrderExecutionMessage)
- All errors (ErrorMessage)
- Service health (HealthCheckMessage)

**SQLite database schema:**
```sql
CREATE TABLE executions (
    id INTEGER PRIMARY KEY,
    message_id TEXT UNIQUE,
    timestamp TEXT,
    account_id TEXT,
    symbol TEXT,
    order_type TEXT,
    volume REAL,
    status TEXT,
    ticket INTEGER,
    fill_price REAL
);
```

---

## Error Handling

### Service-Level Errors

```python
try:
    result = await execute_order(order)
except Exception as e:
    # Log error
    logger.error(f"Order execution failed: {e}")
    
    # Publish error message
    error_msg = ErrorMessage(
        message_id="",
        message_type=MessageType.ERROR,
        timestamp="",
        source_service="mt5_service",
        error_code="ORDER_EXECUTION_FAILED",
        error_message=str(e),
        original_message_id=order.message_id
    )
    await broker.publish('errors/execution', error_msg.to_json())
    
    # Don't ACK - let message be claimed
    return
```

### Connection Errors

**Auto-reconnection:**
```python
# In broker.py
async def _maintain_connection(self):
    while self._running:
        try:
            if not await self.health_check():
                logger.warning("Connection lost, reconnecting...")
                await self.connect()
        except:
            pass
        await asyncio.sleep(30)
```

---

## Testing Strategy

### Unit Tests

**Test message serialization:**
```python
def test_message_serialization():
    msg = NewOrderMessage(...)
    json_str = msg.to_json()
    restored = deserialize_message(json_str)
    assert restored == msg
```

**Test broker operations:**
```python
@pytest.mark.asyncio
async def test_publish_subscribe():
    broker = BrokerFactory.create_broker('redis')
    await broker.connect()
    
    received = []
    await broker.subscribe(['test'], lambda t, m: received.append(m))
    await broker.publish('test', '{"data": "test"}')
    
    await asyncio.sleep(1)
    assert len(received) == 1
```

### Integration Tests

**Test full order flow:**
```python
@pytest.mark.integration
async def test_order_flow():
    # Setup services
    strategy = StrategyService()
    mt5 = MT5Service()
    monitor = MonitoringService()
    
    # Place order
    await strategy.publish_order(...)
    await asyncio.sleep(2)
    
    # Verify execution
    assert monitor.get_executions() == 1
```

---

## Best Practices

### 1. Message Design

**DO:**
- Keep messages small (<1KB)
- Use strongly-typed schemas
- Include message_id for idempotency
- Include timestamp for debugging

**DON'T:**
- Embed large payloads
- Use arbitrary JSON structures
- Skip message_id or timestamp

### 2. Consumer Group Naming

**DO:**
```python
consumer_group = f"account_{account_id}"  # Unique per account
```

**DON'T:**
```python
consumer_group = "mt5_service"  # Same for all accounts!
```

### 3. Error Recovery

**DO:**
- Log all errors
- Publish error messages
- Don't ACK failed messages
- Let claiming handle recovery

**DON'T:**
- Silently swallow errors
- ACK messages that failed
- Infinite retry loops

### 4. Configuration

**DO:**
- Use environment variables
- Keep configs in separate files
- Use .gitignore for sensitive data

**DON'T:**
- Hardcode credentials
- Commit passwords
- Share same config across environments

---

## Troubleshooting

### Message Not Delivered

**Check:**
1. Stream exists: `XINFO STREAM orders/new_order`
2. Consumer group exists: `XINFO GROUPS orders/new_order`
3. Pending messages: `XPENDING orders/new_order group_name`

**Fix:**
```bash
# Delete and recreate consumer group
redis-cli XGROUP DESTROY orders/new_order account_1
redis-cli XGROUP CREATE orders/new_order account_1 0
```

### High Pending Messages

**Cause:** Services not processing fast enough

**Fix:**
1. Check service health
2. Scale horizontally (more instances)
3. Optimize processing logic

### Memory Issues

**Cause:** Streams growing unbounded

**Fix:**
```python
# Enable trimming
max_stream_length = 10000
await broker.trim_stream('orders/new_order')
```

---

## Future Enhancements

### Planned Features

1. **Multi-Broker Support**
   - RabbitMQ adapter
   - Kafka adapter
   - Plugin architecture

2. **Advanced Monitoring**
   - Grafana dashboards
   - Prometheus metrics
   - Real-time alerting

3. **Strategy Backtesting**
   - Historical data replay
   - Performance metrics
   - Optimization tools

4. **Risk Management**
   - Position sizing
   - Drawdown limits
   - Correlation checks

---

This architecture documentation captures the complete design and implementation of the SKAV Trading Platform's core infrastructure.
