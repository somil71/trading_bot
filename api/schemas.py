from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class PlaceOrderRequest(BaseModel):
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    twap_slices: Optional[int] = None
    twap_interval_seconds: Optional[int] = None

class OrderHistoryItem(BaseModel):
    id: int
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    order_id: Optional[int] = None
    status: str
    executed_qty: float
    avg_price: float
    placed_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class HealthResponse(BaseModel):
    status: str
    testnet_reachable: bool
    timestamp: datetime
    
    model_config = ConfigDict(from_attributes=True)

class APIErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
