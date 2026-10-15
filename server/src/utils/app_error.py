class AppError(Exception):
    status_code: int = 500
    headers: dict[str, str] | None = None


    def __init__(self, message: str = "Something went wrong"):
        self.message = message
        super().__init__(message)


class NotFoundError(AppError):
    status_code: int = 404

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message)


class BadRequestError(AppError):
    status_code: int= 400

    def __init__(self, message: str = "Bad Request Error"):
        super().__init__(message)


class ValidationError(AppError):
    status_code: int = 400

    def __init__(self, message: str = "Validation Failed"):
        super().__init__(message)

class UnauthorizedError(AppError):
    status_code: int = 401

    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message)

class ForbiddenError(AppError):
    status_code: int = 403

    def __init__(self, message: str = "Forbidden"):
        super().__init__(message)

class ConflictError(AppError):
    status_code: int = 409

    def __init__(self, message: str = "Conflict"):
        super().__init__(message)                

class TooManyRequestsError(AppError):
    status_code: int = 429

    def __init__(self, message: str = "You have exceeded the daily limit of requests. Please try again tomorrow.", retry_after: int | None = None):
        super().__init__(message)
        if retry_after is not None:
            self.headers = {"Retry-After": str(retry_after)}

class ServiceUnavailableError(AppError):
    status_code: int = 503

    def __init__(self, message: str = "Service unavailable"):
        super().__init__(message)