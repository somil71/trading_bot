import pytest
from bot.validators import Validator
from bot.exceptions import ValidationError

@pytest.mark.parametrize("raw_dict, expected_error", [
    ({"symbol": "BTCUSDT", "side": "BUY", "order_type": "MARKET", "quantity": 1.0}, None),
    ({"symbol": "ETHUSDT", "side": "SELL", "order_type": "LIMIT", "quantity": 2.0, "price": 3000.0}, None),
    ({"symbol": "ETHUSDT", "side": "SELL", "order_type": "LIMIT", "quantity": 2.0}, "price is required"),
    ({"symbol": "BTCUSDT", "side": "INVALID", "order_type": "MARKET", "quantity": 1.0}, "side must be BUY or SELL"),
    ({"symbol": "BTCUSDT", "side": "BUY", "order_type": "MARKET", "quantity": -1.0}, "quantity must be a positive float"),
    ({"symbol": "BTCUSD", "side": "BUY", "order_type": "MARKET", "quantity": 1.0}, "symbol must end in USDT"),
    ({"symbol": "BTCUSDT", "side": "BUY", "order_type": "TWAP", "quantity": 1.0, "price": 50000.0, "twap_slices": 30}, "twap_slices must be between 2 and 20"),
    ({"symbol": "BTCUSDT", "side": "BUY", "order_type": "MARKET", "quantity": 1.0, "price": 50000.0}, None)
])
def test_validator(raw_dict, expected_error):
    if expected_error:
        with pytest.raises(ValidationError) as exc_info:
            Validator.validate_order_request(raw_dict)
        assert expected_error in str(exc_info.value)
    else:
        req = Validator.validate_order_request(raw_dict)
        assert req.symbol == raw_dict["symbol"]
