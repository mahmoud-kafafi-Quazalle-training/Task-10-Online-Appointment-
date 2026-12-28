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
from app.repositories.availability import AvailabilityRepository
from app.schemas.availability import AvailabilityCreate
from app.services.availability import AvailabilityService
from app.exceptions import ConflictError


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
