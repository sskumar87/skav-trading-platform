"""
Message schemas for the MT5 trading platform
All messages are serialized as JSON for pub/sub
"""
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid
import json


class OrderType(Enum):
    BUY = "BUY"
    SELL = "SELL"
    BUY_LIMIT = "BUY_LIMIT"
    SELL_LIMIT = "SELL_LIMIT"
    BUY_STOP = "BUY_STOP"
    SELL_STOP = "SELL_STOP"


class OrderStatus(Enum):
    PENDING = "PENDING"
    VALIDATED = "VALIDATED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class MessageType(Enum):
    NEW_ORDER = "NEW_ORDER"
    MODIFY_ORDER = "MODIFY_ORDER"
    CANCEL_ORDER = "CANCEL_ORDER"
    CLOSE_POSITION = "CLOSE_POSITION"
    TICK_DATA = "TICK_DATA"
    ACCOUNT_STATUS = "ACCOUNT_STATUS"
    TRADING_SIGNAL = "TRADING_SIGNAL"
    ERROR = "ERROR"
    HEALTH_CHECK = "HEALTH_CHECK"


@dataclass
class BaseMessage:
    """Base class for all messages"""
    message_id: str
    message_type: MessageType
    timestamp: str
    source_service: str
    
    def __post_init__(self):
        if not self.message_id:
            self.message_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_json(self) -> str:
        """Serialize to JSON"""
        data = asdict(self)
        # Convert enums to values
        for key, value in data.items():
            if isinstance(value, Enum):
                data[key] = value.value
            elif isinstance(value, datetime):
                data[key] = value.isoformat()
        return json.dumps(data)
    
    @classmethod
    def from_json(cls, json_str: str):
        """Deserialize from JSON"""
        data = json.loads(json_str)
        # Convert string values back to enums where applicable
        if 'message_type' in data:
            data['message_type'] = MessageType(data['message_type'])
        return cls(**data)


@dataclass
class NewOrderMessage(BaseMessage):
    """Message for creating a new order"""
    symbol: str
    order_type: OrderType
    volume: float
    price: Optional[float] = None  # For limit/stop orders
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    comment: Optional[str] = None
    magic_number: Optional[int] = None
    target_accounts: Optional[List[str]] = None  # If None, broadcast to all
    
    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.order_type, str):
            self.order_type = OrderType(self.order_type)


@dataclass
class ModifyOrderMessage(BaseMessage):
    """Message for modifying an existing order"""
    ticket: int
    price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    target_accounts: Optional[List[str]] = None


@dataclass
class CancelOrderMessage(BaseMessage):
    """Message for canceling an order"""
    ticket: int
    target_accounts: Optional[List[str]] = None


@dataclass
class ClosePositionMessage(BaseMessage):
    """Message for closing a position"""
    ticket: int
    volume: Optional[float] = None  # Partial close if specified
    target_accounts: Optional[List[str]] = None


@dataclass
class TickDataMessage(BaseMessage):
    """Real-time tick data"""
    symbol: str
    bid: float
    ask: float
    last: float
    volume: int
    time_msc: int


@dataclass
class AccountStatusMessage(BaseMessage):
    """Account status update"""
    account_id: str
    balance: float
    equity: float
    margin: float
    free_margin: float
    margin_level: float
    profit: float
    open_positions: int
    pending_orders: int
    connected: bool


@dataclass
class OrderExecutionMessage(BaseMessage):
    """Order execution result"""
    account_id: str
    order_id: str  # Original message ID
    ticket: Optional[int] = None  # MT5 ticket number
    status: OrderStatus = OrderStatus.PENDING
    symbol: Optional[str] = None
    volume: Optional[float] = None
    price: Optional[float] = None
    error_code: Optional[int] = None
    error_message: Optional[str] = None
    execution_time_ms: Optional[float] = None
    
    def __post_init__(self):
        super().__post_init__()
        if isinstance(self.status, str):
            self.status = OrderStatus(self.status)


@dataclass
class TradingSignalMessage(BaseMessage):
    """Trading signal from strategy"""
    signal_id: str
    symbol: str
    action: str  # BUY, SELL, CLOSE
    strength: float  # Signal strength 0-1
    entry_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ErrorMessage(BaseMessage):
    """Error notification"""
    error_type: str
    error_code: Optional[int] = None
    error_message: str
    context: Optional[Dict[str, Any]] = None
    severity: str = "ERROR"  # DEBUG, INFO, WARNING, ERROR, CRITICAL


@dataclass
class HealthCheckMessage(BaseMessage):
    """Service health check"""
    service_name: str
    status: str  # HEALTHY, DEGRADED, UNHEALTHY
    metrics: Optional[Dict[str, Any]] = None
    uptime_seconds: Optional[float] = None


# Message factory for deserialization
def deserialize_message(json_str: str) -> BaseMessage:
    """Deserialize JSON to appropriate message type"""
    data = json.loads(json_str)
    message_type = MessageType(data.get('message_type'))
    
    type_mapping = {
        MessageType.NEW_ORDER: NewOrderMessage,
        MessageType.MODIFY_ORDER: ModifyOrderMessage,
        MessageType.CANCEL_ORDER: CancelOrderMessage,
        MessageType.CLOSE_POSITION: ClosePositionMessage,
        MessageType.TICK_DATA: TickDataMessage,
        MessageType.ACCOUNT_STATUS: AccountStatusMessage,
        MessageType.TRADING_SIGNAL: TradingSignalMessage,
        MessageType.ERROR: ErrorMessage,
        MessageType.HEALTH_CHECK: HealthCheckMessage,
    }
    
    message_class = type_mapping.get(message_type, BaseMessage)
    
    # Convert enum strings back to enums
    if 'order_type' in data:
        data['order_type'] = OrderType(data['order_type'])
    if 'status' in data:
        data['status'] = OrderStatus(data['status'])
    
    return message_class(**data)
