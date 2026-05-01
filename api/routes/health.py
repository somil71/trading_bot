from fastapi import APIRouter, Depends
from ..schemas import HealthResponse
from ..dependencies import get_order_service
from bot.orders import OrderService
import datetime

router = APIRouter()

@router.get("", response_model=HealthResponse)
async def health_check(service: OrderService = Depends(get_order_service)):
    status = "ok"
    reachable = True
    try:
        await service.client.get_exchange_info("BTCUSDT")
    except Exception:
        status = "degraded"
        reachable = False
        
    return HealthResponse(
        status=status,
        testnet_reachable=reachable,
        timestamp=datetime.datetime.utcnow()
    )
