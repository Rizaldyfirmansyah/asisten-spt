class AppError(Exception):
    """Error rendered as {"error": {"code", "message"}} (SRS §4)."""

    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
        super().__init__(message)
