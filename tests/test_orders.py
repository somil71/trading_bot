import pytest
from bot.orders import OrderService
from bot.models import OrderRequest, OrderSide, OrderType
from bot.exceptions import APIError, NetworkError, InsufficientFundsError

@pytest.fixture
def mock_client(mocker):
    client = mocker.AsyncMock()
    client.get_exchange_info.return_value = {
        "symbols": [{"symbol": "BTCUSDT", "filters": []}]
    }
    return client

@pytest.fixture
def order_service(mock_client, mocker):
    logger = mocker.Mock()
    return OrderService(mock_client, logger)

@pytest.mark.asyncio
async def test_successful_market_order(order_service, mock_client):
    mock_client.place_order.return_value = {"orderId": 123, "status": "FILLED", "executedQty": "1.0", "avgPrice": "50000.0"}
    req = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, order_type=OrderType.MARKET, quantity=1.0)
    res = await order_service.place_market(req)
    assert res.success is True
    assert res.data.order_id == 123
    assert res.data.status == "FILLED"

@pytest.mark.asyncio
async def test_successful_limit_order(order_service, mock_client):
    mock_client.place_order.return_value = {"orderId": 124, "status": "NEW", "executedQty": "0.0", "avgPrice": "0.0"}
    req = OrderRequest(symbol="BTCUSDT", side=OrderSide.SELL, order_type=OrderType.LIMIT, quantity=1.0, price=55000.0)
    res = await order_service.place_limit(req)
    assert res.success is True
    assert res.data.order_id == 124

@pytest.mark.asyncio
async def test_api_error_propagation(order_service, mock_client):
    mock_client.place_order.side_effect = APIError(400, "Bad Request")
    req = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, order_type=OrderType.MARKET, quantity=1.0)
    res = await order_service.place_market(req)
    assert res.success is False
    assert "APIError 400: Bad Request" in res.error

@pytest.mark.asyncio
async def test_network_error_propagation(order_service, mock_client):
    mock_client.place_order.side_effect = NetworkError("Timeout")
    req = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, order_type=OrderType.MARKET, quantity=1.0)
    res = await order_service.place_market(req)
    assert res.success is False
    assert "Timeout" in res.error

@pytest.mark.asyncio
async def test_insufficient_funds_error(order_service, mock_client):
    mock_client.place_order.side_effect = InsufficientFundsError(400, "Insufficient funds")
    req = OrderRequest(symbol="BTCUSDT", side=OrderSide.BUY, order_type=OrderType.MARKET, quantity=1.0)
    res = await order_service.place_market(req)
    assert res.success is False
    assert "Insufficient funds" in res.error
