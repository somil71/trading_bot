from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, field_validator, model_validator, ValidationError as PydanticValidationError
from .models import OrderRequest, OrderSide, OrderType
from .exceptions import ValidationError

class InternalOrderValidator(BaseModel):
    symbol: str = Field(..., min_length=3, max_length=10)
    side: str
    order_type: str
    quantity: float = Field(..., gt=0)
    price: Optional[float] = None
    twap_slices: int = Field(default=5, ge=2, le=20)
    twap_interval_seconds: int = Field(default=30, ge=5, le=300)

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        v = v.upper()
        if not v.endswith("USDT"):
            raise ValueError("symbol must end in USDT")
        return v

    @field_validator('side')
    @classmethod
    def validate_side(cls, v: str) -> str:
        v = v.upper()
        if v not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")
        return v

    @model_validator(mode='after')
    def validate_price_for_limit(self) -> 'InternalOrderValidator':
        if self.order_type in ("LIMIT", "TWAP"):
            if self.price is None or self.price <= 0:
                raise ValueError("price is required and must be positive for LIMIT and TWAP orders")
        return self

class Validator:
    @staticmethod
    def validate_order_request(raw_dict: Dict[str, Any]) -> OrderRequest:
        try:
            validated = InternalOrderValidator(**raw_dict)
            return OrderRequest(
                symbol=validated.symbol,
                side=OrderSide(validated.side),
                order_type=OrderType(validated.order_type),
                quantity=validated.quantity,
                price=validated.price,
                twap_slices=validated.twap_slices,
                twap_interval_seconds=validated.twap_interval_seconds
            )
        except PydanticValidationError as e:
            errs = [f"{err['loc'][-1]}: {err['msg']}" for err in e.errors()]
            raise ValidationError("; ".join(errs))
