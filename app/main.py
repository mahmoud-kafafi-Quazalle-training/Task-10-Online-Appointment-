from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.routers.admin.users import router as admin_users_router
from app.routers.auth import router as auth_router
from app.routers.providers import router as providers_router
from app.routers.services import router as services_router
from app.routers.availabilities import router as availabilities_router
from app.routers.bookings import router as bookings_router
from app.routers.admin.bookings import router as admin_bookings_router
from app.routers.users import router as users_router
from app.exceptions import (
    ConflictError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
    TokenConfigurationError,
    UnauthorizedError,
)
from app.handlers.errors import (
    handle_conflict,
    handle_database_error,
    handle_forbidden,
    handle_invalid_input,
    handle_not_found,
    handle_token_configuration,
    handle_unauthorized,
    handle_validation_error,
)


def create_app():
    application = FastAPI(title="Online Appointment Booking System")
    application.add_exception_handler(UnauthorizedError, handle_unauthorized)
    application.add_exception_handler(TokenConfigurationError, handle_token_configuration)
    application.add_exception_handler(NotFoundError, handle_not_found)
    application.add_exception_handler(ConflictError, handle_conflict)
    application.add_exception_handler(InvalidInputError, handle_invalid_input)
    application.add_exception_handler(ForbiddenError, handle_forbidden)
    application.add_exception_handler(SQLAlchemyError, handle_database_error)
    application.add_exception_handler(RequestValidationError, handle_validation_error)

    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(admin_users_router)
    application.include_router(services_router)
    application.include_router(availabilities_router)
    application.include_router(bookings_router)
    application.include_router(admin_bookings_router)
    application.include_router(providers_router)
    return application


app = create_app()
