import asyncio
from decimal import Decimal
from typing import List, Optional
from logging import Logger
from .models import OrderRequest, OrderResponse, Result, OrderType
from .client import BinanceClient
from .exceptions import BotBaseException, ValidationError

class OrderService:
    def __init__(self, client: BinanceClient, logger: Logger):
        self.client = client
        self.logger = logger

    async def _validate_symbol_precision(self, symbol: str, quantity: float, price: Optional[float]) -> None:
        try:
            info = await self.client.get_exchange_info(symbol)
            symbols = info.get("symbols", [])
            sym_info = next((s for s in symbols if s.get("symbol") == symbol), None)
            
            if not sym_info:
                raise ValidationError("invalid symbol")
            
            filters = sym_info.get("filters", [])
            for f in filters:
                if f["filterType"] == "LOT_SIZE":
                    step_size = float(f["stepSize"])
                    step_size_dec = Decimal(str(step_size))
                    qty_dec = Decimal(str(quantity))
                    if float(qty_dec % step_size_dec) > step_size / 10.0:
                        raise ValidationError("precision error")
                elif f["filterType"] == "PRICE_FILTER" and price is not None:
                    tick_size = float(f["tickSize"])
                    tick_dec = Decimal(str(tick_size))
                    price_dec = Decimal(str(price))
                    if float(price_dec % tick_dec) > tick_size / 10.0:
                        raise ValidationError("precision error")
        except BotBaseException as e:
            raise e
        except Exception as e:
            self.logger.error(f"Error validating precision: {e}")
            raise ValidationError(f"Could not validate symbol precision: {e}")

    def _build_response(self, raw: dict) -> OrderResponse:
        return OrderResponse(
            order_id=raw.get("orderId", 0),
            symbol=raw.get("symbol", ""),
            side=raw.get("side", ""),
            status=raw.get("status", ""),
            executed_qty=float(raw.get("executedQty") or 0.0),
            avg_price=float(raw.get("avgPrice") or 0.0),
            raw=raw
        )

    async def place_market(self, req: OrderRequest) -> Result[OrderResponse]:
        try:
            await self._validate_symbol_precision(req.symbol, req.quantity, None)
            params = {
                "symbol": req.symbol,
                "side": req.side.value,
                "type": "MARKET",
                "quantity": req.quantity
            }
            raw = await self.client.place_order(params)
            return Result(success=True, data=self._build_response(raw))
        except BotBaseException as e:
            self.logger.error(f"Error placing market order: {str(e)}")
            return Result(success=False, error=str(e))
        except Exception as e:
            self.logger.error(f"Unexpected error: {str(e)}")
            return Result(success=False, error=str(e))

    async def place_limit(self, req: OrderRequest) -> Result[OrderResponse]:
        try:
            if req.price is None:
                return Result(success=False, error="Price is required for LIMIT order")
            await self._validate_symbol_precision(req.symbol, req.quantity, req.price)
            params = {
                "symbol": req.symbol,
                "side": req.side.value,
                "type": "LIMIT",
                "quantity": req.quantity,
                "price": req.price,
                "timeInForce": "GTC"
            }
            raw = await self.client.place_order(params)
            return Result(success=True, data=self._build_response(raw))
        except BotBaseException as e:
            self.logger.error(f"Error placing limit order: {str(e)}")
            return Result(success=False, error=str(e))
        except Exception as e:
            self.logger.error(f"Unexpected error: {str(e)}")
            return Result(success=False, error=str(e))

    async def place_twap(self, req: OrderRequest) -> Result[List[OrderResponse]]:
        try:
            self.logger.info(
                "Starting TWAP order",
                extra={
                    "symbol": req.symbol,
                    "slices": req.twap_slices,
                    "interval_seconds": req.twap_interval_seconds,
                    "expected_duration_seconds": (req.twap_slices - 1) * req.twap_interval_seconds
                }
            )
            await self._validate_symbol_precision(req.symbol, req.quantity / req.twap_slices, req.price)
            
            base_slice = round(req.quantity / req.twap_slices, 8)
            last_slice = round(req.quantity - (base_slice * (req.twap_slices - 1)), 8)
            
            async def _place_slice(delay: int, qty: float) -> Result[OrderResponse]:
                await asyncio.sleep(delay)
                slice_req = OrderRequest(
                    symbol=req.symbol,
                    side=req.side,
                    order_type=OrderType.MARKET,
                    quantity=qty
                )
                return await self.place_market(slice_req)

            tasks = [
                _place_slice(i * req.twap_interval_seconds, base_slice if i < req.twap_slices - 1 else last_slice)
                for i in range(req.twap_slices)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            responses = []
            for r in results:
                if isinstance(r, Result) and r.success and r.data:
                    responses.append(r.data)
                elif isinstance(r, Exception):
                    self.logger.error(f"Slice exception isolated: {str(r)}")
                else:
                    self.logger.error(f"Slice failed: {r.error if isinstance(r, Result) else 'Unknown'}")
                    
            failed_count = req.twap_slices - len(responses)
            if failed_count > 0:
                self.logger.warning(
                    "TWAP partially executed",
                    extra={"successful_slices": len(responses), "failed_slices": failed_count}
                )
                return Result(
                    success=False,
                    data=responses,
                    error=f"{failed_count} of {req.twap_slices} slices failed"
                )
            return Result(success=True, data=responses)
        except Exception as e:
            self.logger.error(f"Unexpected TWAP wrapper error: {str(e)}")
            return Result(success=False, error=str(e))
