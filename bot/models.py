from enum import Enum
from typing import Optional, Generic, TypeVar, Any, Dict, List
from pydantic import BaseModel, Field
from dataclasses import dataclass

class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    TWAP = "TWAP"

class OrderRequest(BaseModel):
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    twap_slices: int = Field(default=5)
    twap_interval_seconds: int = Field(default=30)

class OrderResponse(BaseModel):
    order_id: int
    symbol: str
    side: str
    status: str
    executed_qty: float
    avg_price: float
    raw: Dict[str, Any]

T = TypeVar("T")

@dataclass
class Result(Generic[T]):
    success: bool
    data: Optional[T] = None
    error: Optional[str] = None
