"""
Redis Streams broker implementation
Provides message persistence, delivery guarantees, and consumer groups
"""
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Callable, List, Optional, Dict, Any
import redis.asyncio as redis
import time

logger = logging.getLogger(__name__)


class MessageBroker(ABC):
    """Abstract base class for message brokers"""
    
    @abstractmethod
    async def connect(self):
        """Establish connection to broker"""
        pass
    
    @abstractmethod
    async def disconnect(self):
        """Close connection to broker"""
        pass
    
    @abstractmethod
    async def publish(self, topic: str, message: str):
        """Publish message to topic"""
        pass
    
    @abstractmethod
    async def subscribe(self, topics: List[str], callback: Callable):
        """Subscribe to topics with callback"""
        pass
    
    @abstractmethod
    async def unsubscribe(self, topics: List[str]):
        """Unsubscribe from topics"""
        pass


class RedisStreamsBroker(MessageBroker):
    """Redis Streams implementation with message persistence and acknowledgments"""
    
    def __init__(self, host: str = 'localhost', port: int = 6379, 
                 password: Optional[str] = None, db: int = 0,
                 consumer_group: str = 'default_group',
                 consumer_name: Optional[str] = None,
                 max_stream_length: int = 10000,
                 claim_min_idle_time: int = 60000):  # 60 seconds
        self.host = host
        self.port = port
        self.password = password
        self.db = db
        self.consumer_group = consumer_group
        self.consumer_name = consumer_name or f"consumer_{int(time.time())}"
        self.max_stream_length = max_stream_length
        self.claim_min_idle_time = claim_min_idle_time  # For claiming pending messages
        
        self.client: Optional[redis.Redis] = None
        self._subscriptions: Dict[str, asyncio.Task] = {}
        self._running = False
        
    async def connect(self):
        """Connect to Redis and initialize streams"""
        try:
            self.client = await redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=self.db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True
            )
            # Test connection
            await self.client.ping()
            self._running = True
            logger.info(f"Connected to Redis Streams at {self.host}:{self.port}")
            logger.info(f"Consumer group: {self.consumer_group}, Consumer name: {self.consumer_name}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from Redis"""
        self._running = False
        
        # Cancel all subscription tasks
        for task in self._subscriptions.values():
            task.cancel()
        
        if self._subscriptions:
            await asyncio.gather(*self._subscriptions.values(), return_exceptions=True)
        
        if self.client:
            await self.client.close()
        
        logger.info("Disconnected from Redis Streams")
    
    async def publish(self, topic: str, message: str):
        """Publish message to Redis Stream with automatic trimming"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            # Add message to stream with automatic trimming to prevent unlimited growth
            message_id = await self.client.xadd(
                topic,
                {"data": message},
                maxlen=self.max_stream_length,
                approximate=True  # More efficient trimming
            )
            logger.debug(f"Published to {topic}: {message_id} - {message[:100]}...")
            return message_id
        except Exception as e:
            logger.error(f"Failed to publish to {topic}: {e}")
            raise
    
    async def subscribe(self, topics: List[str], callback: Callable):
        """Subscribe to topics using Redis Streams consumer groups"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            # Create consumer groups for each topic
            for topic in topics:
                try:
                    # Try to create consumer group (ignore if already exists)
                    await self.client.xgroup_create(
                        name=topic,
                        groupname=self.consumer_group,
                        id='0',  # Start from beginning
                        mkstream=True  # Create stream if doesn't exist
                    )
                    logger.info(f"Created consumer group '{self.consumer_group}' for topic '{topic}'")
                except redis.ResponseError as e:
                    if "BUSYGROUP" in str(e):
                        logger.debug(f"Consumer group '{self.consumer_group}' already exists for '{topic}'")
                    else:
                        raise
            
            logger.info(f"Subscribed to topics: {topics}")
            
            # Create listener task for all topics
            task = asyncio.create_task(
                self._listen_streams(topics, callback)
            )
            
            # Store task reference
            for topic in topics:
                self._subscriptions[topic] = task
            
        except Exception as e:
            logger.error(f"Failed to subscribe to {topics}: {e}")
            raise
    
    async def _listen_streams(self, topics: List[str], callback: Callable):
        """Listen for messages on subscribed streams using consumer groups with ACK"""
        try:
            # Create streams dict for xreadgroup
            streams = {topic: '>' for topic in topics}  # '>' means only new messages
            
            # Periodically check for pending messages
            last_pending_check = time.time()
            pending_check_interval = 30  # Check every 30 seconds
            
            while self._running:
                try:
                    # First, claim any pending messages that have been idle too long
                    current_time = time.time()
                    if current_time - last_pending_check > pending_check_interval:
                        await self._claim_pending_messages(topics, callback)
                        last_pending_check = current_time
                    
                    # Read new messages from streams
                    messages = await self.client.xreadgroup(
                        groupname=self.consumer_group,
                        consumername=self.consumer_name,
                        streams=streams,
                        count=10,  # Read up to 10 messages at a time
                        block=1000  # Block for 1 second if no messages
                    )
                    
                    if messages:
                        for topic, message_list in messages:
                            for message_id, message_data in message_list:
                                try:
                                    data = message_data.get('data', '')
                                    
                                    logger.debug(f"Received from {topic}: {message_id} - {data[:100]}...")
                                    
                                    # Call callback (can be sync or async)
                                    if asyncio.iscoroutinefunction(callback):
                                        await callback(topic, data)
                                    else:
                                        callback(topic, data)
                                    
                                    # Acknowledge message after successful processing
                                    await self.client.xack(topic, self.consumer_group, message_id)
                                    logger.debug(f"Acknowledged message {message_id} from {topic}")
                                
                                except Exception as e:
                                    logger.error(f"Error processing message {message_id} from {topic}: {e}", exc_info=True)
                                    # Don't ACK failed messages - they'll be retried
                
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    logger.error(f"Error reading from streams: {e}", exc_info=True)
                    await asyncio.sleep(1)  # Prevent tight error loop
        
        except asyncio.CancelledError:
            logger.info(f"Listener cancelled for topics: {topics}")
        except Exception as e:
            logger.error(f"Listener error for {topics}: {e}", exc_info=True)
    
    async def _claim_pending_messages(self, topics: List[str], callback: Callable):
        """Claim and process pending messages that have been idle too long (failover mechanism)"""
        try:
            for topic in topics:
                # Get pending messages summary
                pending_info = await self.client.xpending(topic, self.consumer_group)
                
                if pending_info and pending_info['pending'] > 0:
                    logger.info(f"Found {pending_info['pending']} pending messages in {topic}")
                    
                    # Get detailed pending messages
                    pending_messages = await self.client.xpending_range(
                        name=topic,
                        groupname=self.consumer_group,
                        min='-',
                        max='+',
                        count=100
                    )
                    
                    for pending_msg in pending_messages:
                        message_id = pending_msg['message_id']
                        idle_time = pending_msg['time_since_delivered']
                        consumer = pending_msg['consumer']
                        
                        # Claim messages that have been idle too long
                        if idle_time > self.claim_min_idle_time:
                            logger.warning(f"Claiming idle message {message_id} from {consumer} (idle: {idle_time}ms)")
                            
                            try:
                                # Claim the message
                                claimed = await self.client.xclaim(
                                    name=topic,
                                    groupname=self.consumer_group,
                                    consumername=self.consumer_name,
                                    min_idle_time=self.claim_min_idle_time,
                                    message_ids=[message_id]
                                )
                                
                                if claimed:
                                    # Process claimed message
                                    for msg_id, msg_data in claimed:
                                        try:
                                            data = msg_data.get('data', '')
                                            
                                            if asyncio.iscoroutinefunction(callback):
                                                await callback(topic, data)
                                            else:
                                                callback(topic, data)
                                            
                                            # ACK after successful processing
                                            await self.client.xack(topic, self.consumer_group, msg_id)
                                            logger.info(f"Successfully processed and ACKed claimed message {msg_id}")
                                        
                                        except Exception as e:
                                            logger.error(f"Error processing claimed message: {e}", exc_info=True)
                            
                            except Exception as e:
                                logger.error(f"Error claiming message {message_id}: {e}", exc_info=True)
        
        except Exception as e:
            logger.error(f"Error in claim_pending_messages: {e}", exc_info=True)
    
    async def unsubscribe(self, topics: List[str]):
        """Unsubscribe from topics"""
        try:
            # Cancel and remove subscription tasks
            for topic in topics:
                if topic in self._subscriptions:
                    task = self._subscriptions.pop(topic)
                    task.cancel()
            
            logger.info(f"Unsubscribed from topics: {topics}")
        except Exception as e:
            logger.error(f"Failed to unsubscribe from {topics}: {e}")
    
    async def get_value(self, key: str) -> Optional[str]:
        """Get value from Redis (useful for state management)"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        return await self.client.get(key)
    
    async def set_value(self, key: str, value: str, expiry: Optional[int] = None):
        """Set value in Redis (useful for state management)"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        if expiry:
            await self.client.setex(key, expiry, value)
        else:
            await self.client.set(key, value)
    
    async def delete_value(self, key: str):
        """Delete value from Redis"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        await self.client.delete(key)
    
    async def acquire_lock(self, lock_name: str, timeout: int = 10) -> bool:
        """Acquire a distributed lock"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        # Use SET with NX (only set if not exists) and EX (expiry)
        result = await self.client.set(
            f"lock:{lock_name}", 
            "1", 
            nx=True, 
            ex=timeout
        )
        return result is not None
    
    async def release_lock(self, lock_name: str):
        """Release a distributed lock"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        await self.client.delete(f"lock:{lock_name}")
    
    async def get_stream_info(self, topic: str) -> Dict[str, Any]:
        """Get information about a stream"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            info = await self.client.xinfo_stream(topic)
            return info
        except Exception as e:
            logger.error(f"Error getting stream info for {topic}: {e}")
            return {}
    
    async def get_pending_count(self, topic: str) -> int:
        """Get count of pending (unacknowledged) messages"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            pending_info = await self.client.xpending(topic, self.consumer_group)
            return pending_info['pending'] if pending_info else 0
        except Exception as e:
            logger.error(f"Error getting pending count for {topic}: {e}")
            return 0
    
    async def trim_stream(self, topic: str, maxlen: int):
        """Manually trim a stream to specified length"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            await self.client.xtrim(topic, maxlen=maxlen, approximate=True)
            logger.info(f"Trimmed stream {topic} to ~{maxlen} messages")
        except Exception as e:
            logger.error(f"Error trimming stream {topic}: {e}")
    
    async def delete_consumer_group(self, topic: str):
        """Delete a consumer group (useful for resetting consumption)"""
        if not self.client:
            raise RuntimeError("Not connected to Redis")
        
        try:
            await self.client.xgroup_destroy(topic, self.consumer_group)
            logger.info(f"Deleted consumer group {self.consumer_group} from {topic}")
        except Exception as e:
            logger.error(f"Error deleting consumer group: {e}")
    
    async def health_check(self) -> bool:
        """Check if connection is healthy"""
        try:
            if self.client:
                await self.client.ping()
                return True
        except Exception as e:
            logger.error(f"Health check failed: {e}")
        return False


class BrokerFactory:
    """Factory for creating message brokers"""
    
    @staticmethod
    def create_broker(broker_type: str = 'redis', **kwargs) -> MessageBroker:
        """Create a message broker instance"""
        if broker_type.lower() == 'redis':
            return RedisStreamsBroker(**kwargs)
        # Add other broker types here (RabbitMQ, Kafka, etc.)
        else:
            raise ValueError(f"Unsupported broker type: {broker_type}")
