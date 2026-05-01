import hmac
import hashlib
import time
import httpx
from typing import Dict, Any
from .exceptions import APIError, NetworkError, InsufficientFundsError, ValidationError
from .logging_config import get_logger

logger = get_logger(__name__)

class BinanceClient:
    def __init__(self, base_url: str, api_key: str, api_secret: str):
        self.base_url = base_url
        self.api_key = api_key
        self.api_secret = api_secret
        self.client = httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        await self.client.aclose()

    def _sign_request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        signed_params = params.copy()
        signed_params["timestamp"] = int(time.time() * 1000)
        query_string = "&".join([f"{k}={v}" for k, v in signed_params.items()])
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        signed_params["signature"] = signature
        return signed_params

    def _handle_error(self, response: httpx.Response):
        try:
            data = response.json()
            code = data.get("code", 0)
            msg = data.get("msg", "Unknown error")
        except ValueError:
            raise APIError(response.status_code, "Invalid JSON response from Binance")

        if code == -2019:
            raise InsufficientFundsError(response.status_code, msg)
        elif code == -1121:
            raise ValidationError("invalid symbol")
        elif code == -1111:
            raise ValidationError("precision error")
        else:
            raise APIError(response.status_code, msg)

    async def _post(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        signed_params = self._sign_request(params)
        headers = {"X-MBX-APIKEY": self.api_key}
        
        log_params = signed_params.copy()
        log_params.pop("signature", None)
        logger.info(f"POST {url}", extra={"params": log_params})

        try:
            response = await self.client.post(url, params=signed_params, headers=headers)
        except httpx.TimeoutException:
            logger.error("Network timeout POSTing to Binance")
            raise NetworkError("Timeout connecting to Binance")
        except httpx.ConnectError as e:
            logger.error(f"Connection error: {e}")
            raise NetworkError(f"Connection error: {e}")
        except httpx.RequestError as e:
            logger.error(f"Network error: {e}")
            raise NetworkError(f"Network error: {e}")

        logger.info(f"Response {response.status_code}", extra={"url": url})
        if not (200 <= response.status_code < 300):
            self._handle_error(response)

        try:
            return response.json()
        except ValueError:
            raise APIError(response.status_code, "Invalid JSON response from Binance")

    async def _get(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        if params is None:
            params = {}
        url = f"{self.base_url}{endpoint}"
        headers = {"X-MBX-APIKEY": self.api_key}
        
        logger.info(f"GET {url}", extra={"params": params})

        try:
            response = await self.client.get(url, params=params, headers=headers)
        except httpx.TimeoutException:
            logger.error("Network timeout GETting from Binance")
            raise NetworkError("Timeout connecting to Binance")
        except httpx.ConnectError as e:
            logger.error(f"Connection error: {e}")
            raise NetworkError(f"Connection error: {e}")
        except httpx.RequestError as e:
            logger.error(f"Network error: {e}")
            raise NetworkError(f"Network error: {e}")

        logger.info(f"Response {response.status_code}", extra={"url": url})
        if not (200 <= response.status_code < 300):
            self._handle_error(response)

        try:
            return response.json()
        except ValueError:
            raise APIError(response.status_code, "Invalid JSON response from Binance")

    async def place_order(self, params: Dict[str, Any]) -> Dict[str, Any]:
        return await self._post("/fapi/v1/order", params)

    async def get_exchange_info(self, symbol: str) -> Dict[str, Any]:
        return await self._get("/fapi/v1/exchangeInfo", {"symbol": symbol})
