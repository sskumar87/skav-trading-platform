# Redis Streams Architecture Guide

## Why Redis Streams Over Pub/Sub?

### Redis Pub/Sub Limitations (Fire-and-Forget)
❌ **No Message Persistence** - Messages lost if no subscribers connected  
❌ **No Delivery Guarantees** - No way to know if message was received  
❌ **No Message History** - Can't replay or recover missed messages  
❌ **No Acknowledgments** - Can't confirm message processing  

### Redis Streams Benefits
✅ **Message Persistence** - All messages stored in stream  
✅ **Delivery Guarantees** - ACK-based confirmation  
✅ **Consumer Groups** - Multiple consumers, each processes different messages  
✅ **Message History** - Can read from any point in stream  
✅ **Automatic Failover** - Pending messages claimed by other consumers  
✅ **At-least-once Delivery** - Messages redelivered until acknowledged  

---

## How Redis Streams Works for Trading

### Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    Redis Stream: orders/new_order         │
│  [msg1] [msg2] [msg3] [msg4] [msg5] [msg6] [msg7] ...   │
└──────────────────────────────────────────────────────────┘
                           │
                    Consumer Group: "mt5_services"
                           │
        ┌──────────────────┼──────────────────┬──────────────┐
        │                  │                   │              │
   Consumer 1         Consumer 2          Consumer 3    Consumer 4
   (Account 1)        (Account 2)         (Account 3)   (Account 4)
        │                  │                   │              │
        │                  │                   │              │
    READ msg1          READ msg2           READ msg3      READ msg4
    PROCESS ✓          PROCESS ✓           PROCESS ✓      PROCESS ✓
    ACK msg1           ACK msg2            ACK msg3       ACK msg4
```

**Key Points:**
- Each consumer in the group receives **different** messages (load balancing)
- Messages are **persistent** - stored until acknowledged
- If a consumer crashes, **pending messages are claimed** by another consumer
- **Exactly the behavior we want**: One order → All accounts execute independently

---

## Consumer Group Strategy

### Why Consumer Groups Don't Fit Our Use Case

❌ **Problem**: Consumer groups distribute messages among consumers (load balancing)
- Message 1 → Consumer A
- Message 2 → Consumer B  
- Message 3 → Consumer C

But we need:
- Message 1 → ALL Consumers (broadcast)

### Solution: Each Account = Separate Consumer Group

```
Stream: orders/new_order

Consumer Group: "account_1"  →  Consumer: "account_1_service"
Consumer Group: "account_2"  →  Consumer: "account_2_service"  
Consumer Group: "account_3"  →  Consumer: "account_3_service"
```

**Result**: Each account service reads ALL messages from the stream independently!

---

## Updated Implementation

### Broker Configuration

```python
# Each MT5 service creates its own consumer group
broker = BrokerFactory.create_broker(
    'redis',
    host='localhost',
    port=6379,
    consumer_group=f'account_{account_id}',  # Unique per account
    consumer_name=f'service_{account_id}_{timestamp}',
    max_stream_length=10000,  # Keep last 10k messages
    claim_min_idle_time=60000  # Claim messages idle > 60 seconds
)
```

### Message Publishing

```python
# Publish to stream
await broker.publish('orders/new_order', order.to_json())
# Returns: message_id (e.g., '1234567890-0')
```

**What Happens:**
1. Message added to Redis Stream with unique ID
2. Message persisted to disk (if Redis persistence enabled)
3. All consumer groups notified of new message
4. Each consumer group tracks its own position in stream

### Message Consumption

```python
# Each service subscribes
await broker.subscribe(['orders/new_order'], callback)
```

**What Happens:**
1. Consumer group created (if doesn't exist)
2. Service reads new messages with `XREADGROUP`
3. Processes message
4. Sends ACK to Redis
5. If processing fails, message stays in pending list
6. After 60s idle, another consumer can claim pending messages

---

## Message Lifecycle

### Happy Path
```
1. Order published to stream
   └─> Message ID: 1234567890-0

2. Consumer reads message
   └─> Status: PENDING (unacknowledged)

3. Consumer processes order
   └─> MT5 execution

4. Consumer ACKs message
   └─> Status: ACKNOWLEDGED (removed from pending)
```

### Failure & Recovery
```
1. Order published to stream
   └─> Message ID: 1234567890-0

2. Consumer A reads message
   └─> Status: PENDING

3. Consumer A crashes before ACK
   └─> Message remains PENDING

4. After 60 seconds idle time
   └─> Consumer B claims message
   └─> Consumer B processes
   └─> Consumer B ACKs
   └─> Complete!
```

---

## Configuration Options

### Stream Length Management

```python
max_stream_length=10000  # Keep last 10k messages
```

**Purpose**: Prevent streams from growing infinitely  
**Effect**: Automatic trimming, approximate (for performance)  
**Trade-off**: Very old messages may be removed

### Claim Idle Time

```python
claim_min_idle_time=60000  # 60 seconds in milliseconds
```

**Purpose**: How long before claiming pending messages  
**Recommendation**: 
- Development: 10-30 seconds
- Production: 60-120 seconds

### Consumer Group Name

```python
consumer_group=f'account_{account_id}'
```

**Critical**: Each account must have unique consumer group to receive all messages

### Consumer Name

```python
consumer_name=f'service_{account_id}_{timestamp}'
```

**Purpose**: Identify specific service instance (useful for debugging)

---

## Operational Features

### Monitor Pending Messages

```python
# Check how many unacknowledged messages
count = await broker.get_pending_count('orders/new_order')
print(f"Pending: {count}")
```

### Stream Information

```python
# Get stream stats
info = await broker.get_stream_info('orders/new_order')
print(f"Length: {info['length']}")
print(f"Last ID: {info['last-generated-id']}")
```

### Manual Trimming

```python
# Trim to specific size
await broker.trim_stream('orders/new_order', maxlen=5000)
```

### Reset Consumer Group

```python
# Delete and recreate consumer group (development only!)
await broker.delete_consumer_group('orders/new_order')
```

---

## Advantages for Trading Platform

### 1. **No Lost Orders**
- Service restart → Reads pending messages
- Network hiccup → Messages persisted
- Redis restart → Messages on disk (if AOF/RDB enabled)

### 2. **Exactly-Once Processing**
- Idempotency checks prevent duplicate execution
- Message IDs tracked in service
- ACK only after successful execution

### 3. **Automatic Failover**
- Service crashes → Another service claims pending messages
- High availability without complex orchestration

### 4. **Audit Trail**
- All messages stored in stream
- Can replay for debugging
- Complete order history

### 5. **Backpressure Handling**
- Services process at their own pace
- Fast services don't wait for slow ones
- Natural load balancing

---

## Redis Persistence Configuration

### Enable Persistence (Critical for Production!)

**Option 1: AOF (Append-Only File) - Recommended for Trading**

```conf
# redis.conf
appendonly yes
appendfsync everysec  # Write to disk every second
```

**Option 2: RDB (Snapshot)**

```conf
# redis.conf
save 900 1      # Save after 900s if 1 key changed
save 300 10     # Save after 300s if 10 keys changed
save 60 10000   # Save after 60s if 10000 keys changed
```

**Recommendation**: Use **both** AOF and RDB for maximum durability

### Data Durability Levels

| Configuration | Durability | Performance | Risk |
|---------------|------------|-------------|------|
| No persistence | None | Fastest | ⚠️ All data lost on crash |
| `appendfsync no` | Low | Fast | Lost since last OS flush |
| `appendfsync everysec` | Good | Medium | Lost last 1 second |
| `appendfsync always` | Maximum | Slow | No data loss |

**For Trading**: Use `appendfsync everysec` (good balance)

---

## Monitoring & Debugging

### Redis CLI Commands

```bash
# View stream length
redis-cli XLEN orders/new_order

# View stream messages
redis-cli XRANGE orders/new_order - + COUNT 10

# View consumer groups
redis-cli XINFO GROUPS orders/new_order

# View consumers in group
redis-cli XINFO CONSUMERS orders/new_order account_1

# View pending messages
redis-cli XPENDING orders/new_order account_1

# View detailed pending
redis-cli XPENDING orders/new_order account_1 - + 10
```

### Common Issues

**Issue: Messages not being consumed**
```bash
# Check if consumer group exists
redis-cli XINFO GROUPS orders/new_order

# Check stream has messages
redis-cli XLEN orders/new_order
```

**Issue: Many pending messages**
```bash
# Check pending count
redis-cli XPENDING orders/new_order account_1

# Possible causes:
# 1. Service crashed before ACK
# 2. Processing taking too long
# 3. Service not sending ACK
```

**Issue: Duplicate processing**
```python
# Ensure idempotency check is working
# Check processed message IDs in service
```

---

## Migration from Pub/Sub

### What Changed

| Pub/Sub | Redis Streams |
|---------|---------------|
| `PUBLISH topic msg` | `XADD topic * data msg` |
| `SUBSCRIBE topic` | `XREADGROUP group consumer topic` |
| No ACK | `XACK topic group msg_id` |
| Fire-and-forget | Persistent until ACK |

### Code Changes

**Before (Pub/Sub):**
```python
await broker.publish('orders/new_order', message)
# No confirmation, message gone
```

**After (Streams):**
```python
msg_id = await broker.publish('orders/new_order', message)
# Returns message ID, message persisted
```

**Before (Pub/Sub):**
```python
# Service crashes → missed all messages during downtime
```

**After (Streams):**
```python
# Service restarts → reads all unACKed messages
# No message loss!
```

---

## Best Practices

### 1. Always Enable Redis Persistence
```conf
appendonly yes
appendfsync everysec
```

### 2. Monitor Pending Messages
```python
# Alert if pending > threshold
if await broker.get_pending_count(topic) > 100:
    alert("Too many pending messages!")
```

### 3. Set Appropriate Claim Times
- Too short: Premature claiming during normal processing
- Too long: Slow recovery from failures
- Recommendation: 2-3x normal processing time

### 4. Implement Idempotency
```python
if message_id in processed_messages:
    await broker.client.xack(topic, group, message_id)
    return  # Already processed
```

### 5. Use Unique Consumer Groups per Account
```python
consumer_group=f'account_{account_id}'  # Each account gets all messages
```

### 6. Trim Streams Appropriately
```python
max_stream_length=10000  # Balance between history and memory
```

### 7. Log Message IDs
```python
logger.info(f"Processing message {msg_id} from {topic}")
# Useful for debugging and auditing
```

---

## Performance Considerations

### Throughput
- Redis Streams can handle **100k+ messages/sec**
- Much faster than needed for trading orders
- Bottleneck will be MT5 execution, not Redis

### Latency
- Pub/Sub: ~0.1ms
- Streams: ~0.5-1ms (slightly higher due to persistence)
- Still sub-millisecond for trading

### Memory Usage
- Streams use more memory than Pub/Sub (persistence)
- With 10k message limit: ~1-10MB per stream
- Monitor with `INFO memory` command

---

## Summary

Redis Streams provides the **reliability** needed for a production trading platform:

✅ **Message Persistence** - No lost orders  
✅ **Delivery Guarantees** - Confirmed execution  
✅ **Automatic Recovery** - Failover without data loss  
✅ **Audit Trail** - Complete message history  
✅ **Still Fast** - Sub-millisecond latency  

**The trade-off**: Slightly more complexity and memory usage  
**The benefit**: Sleep soundly knowing orders won't be lost! 😴💰
