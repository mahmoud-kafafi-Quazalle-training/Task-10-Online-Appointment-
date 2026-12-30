class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class ForbiddenError(Exception):
    pass


class UnauthorizedError(Exception):
    pass


class TokenConfigurationError(Exception):
    pass
