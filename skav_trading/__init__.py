"""
SKAV Trading Platform - Core

Redis Streams broker and message schemas for the SKAV Trading Platform.
This is the core dependency for all SKAV trading services.

Version: 1.0.0
"""

from .broker import MessageBroker, RedisStreamsBroker, BrokerFactory
from .schemas import (
    # Base
    BaseMessage,
    
    # Message types
    NewOrderMessage,
    ModifyOrderMessage,
    CancelOrderMessage,
    ClosePositionMessage,
    TickDataMessage,
    AccountStatusMessage,
    OrderExecutionMessage,
    TradingSignalMessage,
    ErrorMessage,
    HealthCheckMessage,
    
    # Enums
    OrderType,
    OrderStatus,
    MessageType,
    
    # Utilities
    deserialize_message,
)

__version__ = '1.0.0'
__all__ = [
    # Broker
    'MessageBroker',
    'RedisStreamsBroker',
    'BrokerFactory',
    
    # Messages
    'BaseMessage',
    'NewOrderMessage',
    'ModifyOrderMessage',
    'CancelOrderMessage',
    'ClosePositionMessage',
    'TickDataMessage',
    'AccountStatusMessage',
    'OrderExecutionMessage',
    'TradingSignalMessage',
    'ErrorMessage',
    'HealthCheckMessage',
    
    # Enums
    'OrderType',
    'OrderStatus',
    'MessageType',
    
    # Utilities
    'deserialize_message',
]
