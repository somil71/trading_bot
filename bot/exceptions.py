class BotBaseException(Exception):
    pass

class APIError(BotBaseException):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"APIError {status_code}: {message}")

class NetworkError(BotBaseException):
    pass

class ValidationError(BotBaseException):
    pass

class InsufficientFundsError(APIError):
    pass
