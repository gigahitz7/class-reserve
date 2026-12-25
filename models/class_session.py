"""클래스가 실제로 열리는 일정(회차)."""

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, now


class ClassSession(Base):
    __tablename__ = "class_sessions"
    __table_args__ = (UniqueConstraint("class_id", "starts_at"), CheckConstraint("capacity > 0"))

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    starts_at: Mapped[datetime]
    capacity: Mapped[int]

    studio_class: Mapped["StudioClass"] = relationship(back_populates="sessions")
    # 예약도 일정 없이는 뜻이 없다. 여기까지 오는 것은 모두 취소된 예약뿐이다.
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="Booking.id"
    )

    @property
    def active_bookings(self) -> list["Booking"]:
        return [booking for booking in self.bookings if booking.is_active]

    @property
    def seats_left(self) -> int:
        return self.capacity - len(self.active_bookings)

    @property
    def is_over(self) -> bool:
        return self.starts_at <= now()
