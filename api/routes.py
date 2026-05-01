from fastapi import APIRouter, HTTPException, BackgroundTasks, Request
from sse_starlette.sse import EventSourceResponse
from typing import Optional, List
from pydantic import BaseModel
import asyncio
import os
import json
from bot.orders import OrderService
from bot.client import BinanceClient
from bot.validators import Validator
from bot.logging_config import get_logger
from .database import insert_order, get_orders
from bot.models import OrderType

router = APIRouter()
logger = get_logger("api")

def get_service():
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    client = BinanceClient(base_url, api_key, api_secret)
    return OrderService(client, logger)

class APIOrderRequest(BaseModel):
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    twap_slices: Optional[int] = 5
    twap_interval_seconds: Optional[int] = 30

@router.post("/orders")
async def place_order(req: APIOrderRequest):
    try:
        raw_dict = req.dict(exclude_none=True)
        bot_req = Validator.validate_order_request(raw_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    service = get_service()
    
    if bot_req.order_type == OrderType.MARKET:
        res = await service.place_market(bot_req)
        await insert_order(
            symbol=bot_req.symbol, side=bot_req.side.value, order_type="MARKET",
            status=res.data.status if res.success else "FAILED",
            quantity=bot_req.quantity,
            order_id=res.data.order_id if res.success else None,
            executed_qty=res.data.executed_qty if res.success else 0.0,
            avg_price=res.data.avg_price if res.success else 0.0,
            error=res.error if not res.success else None
        )
        if not res.success:
            raise HTTPException(status_code=400, detail=res.error)
        return {"success": True, "data": res.data.model_dump()}

    elif bot_req.order_type == OrderType.LIMIT:
        res = await service.place_limit(bot_req)
        await insert_order(
            symbol=bot_req.symbol, side=bot_req.side.value, order_type="LIMIT",
            status=res.data.status if res.success else "FAILED",
            quantity=bot_req.quantity, price=bot_req.price,
            order_id=res.data.order_id if res.success else None,
            executed_qty=res.data.executed_qty if res.success else 0.0,
            avg_price=res.data.avg_price if res.success else 0.0,
            error=res.error if not res.success else None
        )
        if not res.success:
            raise HTTPException(status_code=400, detail=res.error)
        return {"success": True, "data": res.data.model_dump()}
        
    elif bot_req.order_type == OrderType.TWAP:
        res = await service.place_twap(bot_req)
        success_count = sum(1 for r in res.data if r.success) if res.success and res.data else 0
        total_slices = bot_req.twap_slices
        status = f"COMPLETED ({success_count}/{total_slices})" if res.success else "FAILED"
        
        await insert_order(
            symbol=bot_req.symbol, side=bot_req.side.value, order_type="TWAP",
            status=status,
            quantity=bot_req.quantity, price=bot_req.price,
            error=res.error if not res.success else None
        )
        if not res.success:
            raise HTTPException(status_code=400, detail=res.error)
        
        out_data = []
        for r in res.data:
            if r.success:
                out_data.append({"success": True, "data": r.data.model_dump()})
            else:
                out_data.append({"success": False, "error": r.error})
        return {"success": True, "data": out_data}

@router.get("/orders")
async def fetch_orders():
    orders = await get_orders()
    return {"orders": orders}

async def log_generator(request: Request):
    log_file = os.path.join(os.path.dirname(__file__), "..", "logs", "trading_bot.log")
    if not os.path.exists(log_file):
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        open(log_file, "w").close()
        
    with open(log_file, "r") as f:
        f.seek(0, 2)
        while True:
            if await request.is_disconnected():
                break
            line = f.readline()
            if not line:
                await asyncio.sleep(0.5)
                continue
            yield {"event": "log", "data": line.strip()}

@router.get("/logs/stream")
async def stream_logs(request: Request):
    return EventSourceResponse(log_generator(request))
