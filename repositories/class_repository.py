"""클래스와 일정 표에 접근한다."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from models import Booking, ClassSession, StudioClass

# 화면이 쓰는 연관 데이터를 미리 함께 읽는다. 없으면 클래스마다 쿼리가 따로 나간다(N+1 문제).
WITH_DETAILS = (
    joinedload(StudioClass.host),
    selectinload(StudioClass.sessions).selectinload(ClassSession.bookings).joinedload(Booking.user),
)


class ClassRepository:
    def __init__(self, db: Session):
        self._db = db

    def find_all(self, keyword: str = "") -> list[StudioClass]:
        query = select(StudioClass).options(*WITH_DETAILS).order_by(StudioClass.id.desc())
        if keyword:
            query = query.where(StudioClass.title.contains(keyword, autoescape=True))
        return list(self._db.scalars(query))

    def find_by_host(self, host_id: int) -> list[StudioClass]:
        query = select(StudioClass).options(*WITH_DETAILS).where(StudioClass.host_id == host_id)
        return list(self._db.scalars(query.order_by(StudioClass.id.desc())))

    def find(self, class_id: int) -> StudioClass | None:
        return self._db.scalar(select(StudioClass).options(*WITH_DETAILS).where(StudioClass.id == class_id))

    def find_session(self, session_id: int) -> ClassSession | None:
        return self._db.get(ClassSession, session_id)

    def add(self, item: StudioClass) -> StudioClass:
        self._db.add(item)
        self._db.commit()
        return item

    def add_session(self, item: ClassSession) -> bool:
        """일정을 저장한다. 같은 클래스에 같은 시각이 이미 있으면 False."""
        self._db.add(item)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            return False
        return True

    def save(self) -> None:
        self._db.commit()

    def delete(self, item: StudioClass) -> None:
        self._db.delete(item)
        self._db.commit()
