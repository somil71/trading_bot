from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional, List
import aiosqlite

from ..schemas import PlaceOrderRequest, OrderHistoryItem, APIErrorResponse
from ..dependencies import get_order_service, get_db
from ..db import save_order, get_orders
from bot.orders import OrderService
from bot.validators import Validator
from bot.exceptions import ValidationError, NetworkError, BotBaseException
from bot.models import OrderType

router = APIRouter()

@router.post("", response_model=OrderHistoryItem, status_code=201)
async def create_order(
    req: PlaceOrderRequest,
    service: OrderService = Depends(get_order_service),
    db: aiosqlite.Connection = Depends(get_db)
):
    try:
        raw_dict = req.model_dump(exclude_none=True)
        bot_req = Validator.validate_order_request(raw_dict)
    except ValidationError as e:
        return JSONResponse(
            status_code=400,
            content=APIErrorResponse(error="Validation Error", detail=str(e)).model_dump()
        )
        
    try:
        if bot_req.order_type == OrderType.MARKET:
            res = await service.place_market(bot_req)
        elif bot_req.order_type == OrderType.LIMIT:
            res = await service.place_limit(bot_req)
        elif bot_req.order_type == OrderType.TWAP:
            res = await service.place_twap(bot_req)
            from bot.models import OrderResponse
            mock_resp = OrderResponse(
                order_id=0,
                symbol=req.symbol,
                side=req.side,
                status="TWAP_COMPLETED" if res.success else "TWAP_FAILED",
                executed_qty=req.quantity,
                avg_price=req.price or 0.0,
                raw={}
            )
            res.data = mock_resp
        else:
            res = await service.place_market(bot_req)
            
        if not res.success:
            return JSONResponse(
                status_code=422,
                content=APIErrorResponse(error="Order Placement Failed", detail=res.error).model_dump()
            )
            
        await save_order(db, req, res.data)
        
        from datetime import datetime
        history_item = OrderHistoryItem(
            id=0,
            symbol=req.symbol,
            side=req.side,
            order_type=req.order_type,
            quantity=req.quantity,
            price=req.price,
            order_id=res.data.order_id,
            status=res.data.status,
            executed_qty=res.data.executed_qty,
            avg_price=res.data.avg_price,
            placed_at=datetime.utcnow()
        )
        return history_item
        
    except NetworkError as e:
        return JSONResponse(
            status_code=503,
            content=APIErrorResponse(error="Network Error", detail=str(e)).model_dump()
        )
    except BotBaseException as e:
        return JSONResponse(
            status_code=400,
            content=APIErrorResponse(error="Bot Error", detail=str(e)).model_dump()
        )

@router.get("", response_model=List[OrderHistoryItem])
async def list_orders(
    limit: int = Query(50, ge=1, le=100),
    symbol: Optional[str] = None,
    db: aiosqlite.Connection = Depends(get_db)
):
    rows = await get_orders(db, limit, symbol)
    items = [OrderHistoryItem(**row) for row in rows]
    return items
