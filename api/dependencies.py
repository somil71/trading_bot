from fastapi import Request
import aiosqlite
from bot.orders import OrderService

def get_order_service(request: Request) -> OrderService:
    return request.app.state.order_service

def get_db(request: Request) -> aiosqlite.Connection:
    return request.app.state.db
