import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.constants.user import UserRole
from app.models.availability import Availability
from app.models.user import User
from app.models.booking import Booking
from app.models.service import Service
from app.repositories.availability import AvailabilityRepository
from app.repositories.booking import BookingRepository
from app.repositories.service import ServiceRepository
from app.schemas.availability import AvailabilityCreate
from app.schemas.booking import BookingCreate
from app.services.availability import AvailabilityService
from app.services.booking import BookingService
from app.exceptions import ConflictError
from app.constants.booking import BookingStatus
from sqlalchemy.exc import IntegrityError


@pytest.fixture
def postgres_engine():
    url = os.getenv("APPOINTMENTS_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set APPOINTMENTS_TEST_DATABASE_URL to an isolated migrated PostgreSQL test database.")
    engine = create_engine(url)
    if engine.dialect.name != "postgresql" or not engine.url.database.endswith("_test"):
        pytest.fail("Concurrency tests require an isolated PostgreSQL database ending in _test.")
    yield engine
    engine.dispose()


def test_postgres_rejects_simultaneous_overlapping_availabilities(postgres_engine):
    with Session(postgres_engine) as session:
        provider = User(
            full_name="Concurrency Provider", email=f"concurrency-{uuid4()}@example.org",
            hashed_password="test only", role=UserRole.Provider, is_active=True,
        )
        session.add(provider)
        session.commit()
        provider_id = provider.id

    start = datetime.now(timezone.utc) + timedelta(days=30)
    end = start + timedelta(hours=1)
    barrier = Barrier(2)

    def attempt():
        with Session(postgres_engine) as session:
            provider = session.get(User, provider_id)
            service = AvailabilityService(AvailabilityRepository(session))
            barrier.wait(timeout=10)
            try:
                service.create(provider, AvailabilityCreate(start_time=start, end_time=end))
                return "created"
            except ConflictError:
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: attempt(), range(2)))
    assert sorted(results) == ["conflict", "created"]
    with Session(postgres_engine) as session:
        assert len(session.query(Availability).filter_by(provider_id=provider_id).all()) == 1


def test_postgres_allows_only_one_simultaneous_booking(postgres_engine):
    suffix = uuid4()
    start = datetime.now(timezone.utc) + timedelta(days=40)
    with Session(postgres_engine) as session:
        provider = User(full_name="Booking Provider", email=f"booking-provider-{suffix}@example.org",
                        hashed_password="test only", role=UserRole.Provider, is_active=True)
        customer_a = User(full_name="Customer A", email=f"booking-a-{suffix}@example.org",
                          hashed_password="test only", role=UserRole.Customer, is_active=True)
        customer_b = User(full_name="Customer B", email=f"booking-b-{suffix}@example.org",
                          hashed_password="test only", role=UserRole.Customer, is_active=True)
        session.add_all([provider, customer_a, customer_b])
        session.flush()
        service = Service(name="Booking Test", description="", price=10, duration=30,
                          provider_id=provider.id, is_active=True)
        availability = Availability(provider_id=provider.id, start_time=start,
                                    end_time=start + timedelta(hours=1), is_available=True)
        session.add_all([service, availability])
        session.commit()
        customer_ids = [customer_a.id, customer_b.id]
        service_id = service.id
        availability_id = availability.id

    barrier = Barrier(2)

    def attempt(customer_id):
        with Session(postgres_engine) as session:
            actor = session.get(User, customer_id)
            booking_service = BookingService(BookingRepository(session), ServiceRepository(session))
            barrier.wait(timeout=10)
            try:
                booking_service.create(actor, BookingCreate(service_id=service_id,
                                                             availability_id=availability_id))
                return "created"
            except ConflictError:
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt, customer_ids))
    assert sorted(results) == ["conflict", "created"]
    with Session(postgres_engine) as session:
        bookings = session.query(Booking).filter_by(availability_id=availability_id).all()
        assert len(bookings) == 1 and bookings[0].status == BookingStatus.Pending
        assert session.get(Availability, availability_id).is_available is False
        session.add(Booking(customer_id=customer_ids[1], service_id=service_id,
                            availability_id=availability_id, status=BookingStatus.Confirmed))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
