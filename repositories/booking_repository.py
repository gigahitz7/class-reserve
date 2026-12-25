"""예약 표에 접근한다."""

from enum import Enum

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from models import Booking, BookingStatus, ClassSession, StudioClass

WITH_CLASS = joinedload(Booking.session).joinedload(ClassSession.studio_class).joinedload(StudioClass.host)


class AddResult(Enum):
    ADDED = 1
    FULL = 2
    DUPLICATE = 3


class BookingRepository:
    def __init__(self, db: Session):
        self._db = db

    def find(self, booking_id: int) -> Booking | None:
        return self._db.scalar(select(Booking).options(WITH_CLASS).where(Booking.id == booking_id))

    def find_by_user(self, user_id: int, status: BookingStatus | None = None) -> list[Booking]:
        query = select(Booking).options(WITH_CLASS).where(Booking.user_id == user_id)
        if status is not None:
            query = query.where(Booking.status == status.value)
        return list(self._db.scalars(query.order_by(Booking.id.desc())))

    def add_if_seat_left(self, booking: Booking, capacity: int) -> AddResult:
        """예약을 먼저 넣고, 정원을 넘었으면 되돌린다.

        "자리 확인 → 저장" 순서면 마지막 한 자리에 두 사람이 동시에 들어올 수 있다.
        INSERT를 보내는 순간 SQLite가 쓰기 잠금을 걸어 다른 예약은 기다리게 되므로,
        그 뒤에 센 인원은 커밋할 때까지 바뀌지 않는다.
        """
        self._db.add(booking)
        try:
            self._db.flush()
        except IntegrityError:
            self._db.rollback()
            return AddResult.DUPLICATE
        taken = self._db.scalar(
            select(func.count()).select_from(Booking).where(
                Booking.session_id == booking.session_id, Booking.status != BookingStatus.CANCELLED.value
            )
        )
        if taken > capacity:
            self._db.rollback()
            return AddResult.FULL
        self._db.commit()
        return AddResult.ADDED

    def save_change(self, booking: Booking, before: BookingStatus) -> bool:
        """상태가 아직 before일 때만 저장한다. 그 사이 누가 먼저 바꿨으면 False.

        회원의 취소와 연 사람의 확정이 동시에 들어와도 취소가 덮어써지지 않는다.
        """
        target, changed_at = booking.status, booking.changed_at
        self._db.expire(booking)  # 객체에만 적힌 변경은 버리고 조건을 건 UPDATE로 보낸다
        result = self._db.execute(
            update(Booking)
            .where(Booking.id == booking.id, Booking.status == before.value)
            .values(status=target, changed_at=changed_at)
        )
        self._db.commit()
        return result.rowcount == 1
