"""예약. 회원과 일정을 잇고, 상태가 바뀐다."""

from datetime import datetime
from enum import Enum

from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, now


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"

    @property
    def label(self) -> str:
        return {"pending": "예약 대기", "confirmed": "예약 확정", "cancelled": "예약 취소"}[self.value]


# 지금 상태에서 갈 수 있는 다음 상태. 취소는 끝이라 되돌릴 수 없다.
NEXT_STATUSES = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {BookingStatus.CANCELLED},
    BookingStatus.CANCELLED: set(),
}


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        # 한 회원은 한 일정에 살아 있는 예약을 하나만 가진다. 취소한 뒤에는 다시 예약할 수 있다.
        Index(
            "one_active_booking", "user_id", "session_id", unique=True,
            sqlite_where=text("status <> 'cancelled'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    session_id: Mapped[int] = mapped_column(ForeignKey("class_sessions.id"), index=True)
    status: Mapped[str] = mapped_column(default=BookingStatus.PENDING.value)
    amount: Mapped[int]  # 예약한 순간의 가격. 나중에 가격이 바뀌어도 그대로다
    created_at: Mapped[datetime] = mapped_column(default=now)
    changed_at: Mapped[datetime] = mapped_column(default=now)

    user: Mapped["User"] = relationship(back_populates="bookings")
    session: Mapped["ClassSession"] = relationship(back_populates="bookings")

    @property
    def state(self) -> BookingStatus:
        return BookingStatus(self.status or BookingStatus.PENDING)

    @property
    def is_active(self) -> bool:
        return self.state is not BookingStatus.CANCELLED

    def can_become(self, target: BookingStatus) -> bool:
        return target in NEXT_STATUSES[self.state]

    def become(self, target: BookingStatus) -> None:
        """상태를 바꾸는 유일한 길. 허용되지 않은 변화는 여기서 막힌다."""
        if not self.can_become(target):
            raise ValueError(f"{self.state.value} → {target.value}")
        self.status = target.value
        self.changed_at = now()
