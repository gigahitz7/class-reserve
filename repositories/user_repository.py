"""회원 표에 접근한다."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import User


class UserRepository:
    def __init__(self, db: Session):
        self._db = db

    def find(self, user_id: int) -> User | None:
        return self._db.get(User, user_id)

    def find_by_login_id(self, login_id: str) -> User | None:
        return self._db.scalar(select(User).where(User.login_id == login_id))

    def add(self, user: User) -> bool:
        """저장한다. 이미 있는 아이디면 False.

        "있는지 조회 → 저장" 사이에 다른 사람이 같은 아이디로 가입할 수 있다.
        그래서 조회 대신 DB의 UNIQUE 제약에 판단을 맡긴다.
        """
        self._db.add(user)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            return False
        return True
