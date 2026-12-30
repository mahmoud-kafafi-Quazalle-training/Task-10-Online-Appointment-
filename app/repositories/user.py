from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, session: Session):
        self._session = session

    def get_by_id(self, user_id: int):
        return self._session.get(User, user_id)

    def get_by_email(self, email: str):
        return self._session.scalar(select(User).where(User.email == email))

    def get_all(self, limit: int, offset: int):
        query = select(User).order_by(User.id).limit(limit).offset(offset)
        return list(self._session.scalars(query))

    def create(self, user: User):
        self._session.add(user)
        return self.update(user)

    def update(self, user: User):
        try:
            self._session.commit()
            self._session.refresh(user)
        except SQLAlchemyError:
            self._session.rollback()
            raise
        return user
