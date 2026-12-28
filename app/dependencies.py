from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.controllers.admin.users import AdminUserController
from app.controllers.auth import AuthController
from app.controllers.service import ServiceController
from app.controllers.availability import AvailabilityController
from app.controllers.booking import BookingController
from app.controllers.admin.bookings import AdminBookingController
from app.controllers.user import UserController
from app.database import get_db
from app.models.user import User
from app.repositories.service import ServiceRepository
from app.repositories.availability import AvailabilityRepository
from app.repositories.booking import BookingRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.service import ServiceManagementService
from app.services.availability import AvailabilityService
from app.services.booking import BookingService
from app.services.user import UserService


bearer = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


def get_auth_controller(service: AuthService = Depends(get_auth_service)) -> AuthController:
    return AuthController(service)


def get_current_user(
    token: str = Depends(bearer),
    auth: AuthService = Depends(get_auth_service),
) -> User:
    return auth.token_user(token, "access")


def get_active_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")
    return user


def get_user_controller(db: Session = Depends(get_db)):
    return UserController(UserService(UserRepository(db)))


def get_admin_user_controller(db: Session = Depends(get_db)):
    return AdminUserController(UserService(UserRepository(db)))


def get_service_controller(db: Session = Depends(get_db)) -> ServiceController:
    service = ServiceManagementService(ServiceRepository(db), UserRepository(db))
    return ServiceController(service)


def get_availability_controller(db: Session = Depends(get_db)) -> AvailabilityController:
    return AvailabilityController(AvailabilityService(AvailabilityRepository(db)))


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(BookingRepository(db), ServiceRepository(db))


def get_booking_controller(service: BookingService = Depends(get_booking_service)) -> BookingController:
    return BookingController(service)


def get_admin_booking_controller(service: BookingService = Depends(get_booking_service)) -> AdminBookingController:
    return AdminBookingController(service)
