import os
import aiosqlite
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from bot.client import BinanceClient
from bot.orders import OrderService
from bot.logging_config import get_logger
from bot.exceptions import BotBaseException, ValidationError, NetworkError

from .db import init_db
from .schemas import APIErrorResponse
from .routes import orders, health, stream

logger = get_logger("api.app")

@asynccontextmanager
async def lifespan(app: FastAPI):
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    
    client = BinanceClient(base_url, api_key, api_secret)
    app.state.binance_client = client
    app.state.order_service = OrderService(client, logger)
    
    db_path = os.getenv("DB_PATH", "data/orders.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = await aiosqlite.connect(db_path)
    await init_db(conn)
    app.state.db = conn
    
    yield
    
    await app.state.binance_client.close()
    await conn.close()

def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    app.include_router(orders.router, prefix="/api/orders", tags=["orders"])
    app.include_router(health.router, prefix="/api/health", tags=["health"])
    app.include_router(stream.router, prefix="/api/stream", tags=["stream"])
    
    if os.path.exists("../frontend/dist"):
        app.mount("/static", StaticFiles(directory="../frontend/dist", html=True), name="static")

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = [f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors()]
        return JSONResponse(
            status_code=400,
            content=APIErrorResponse(error="Validation Error", detail=", ".join(errors)).model_dump()
        )

    @app.exception_handler(BotBaseException)
    async def bot_exception_handler(request: Request, exc: BotBaseException):
        status_code = 400
        if isinstance(exc, NetworkError):
            status_code = 503
        elif isinstance(exc, ValidationError):
            status_code = 400
            
        return JSONResponse(
            status_code=status_code,
            content=APIErrorResponse(error=exc.__class__.__name__, detail=str(exc)).model_dump()
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled exception",
            extra={"path": str(request.url), "error": str(exc)},
            exc_info=True
        )
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": None}
        )
        
    return app
