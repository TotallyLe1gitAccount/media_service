from exceptions.core import AppError


class UserAlreadyExistsError(AppError):
    status_code = 409
    code = "user_already_exists"

class InvalidUserOrPasswordError(AppError):
    status_code = 401
    code = "invalid_credentials"

