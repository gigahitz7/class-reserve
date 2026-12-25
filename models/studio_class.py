"""회원이 여는 원데이 클래스."""

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, now


class StudioClass(Base):
    __tablename__ = "classes"
    __table_args__ = (CheckConstraint("price >= 0"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    host_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(60))
    price: Mapped[int]
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=now)

    host: Mapped["User"] = relationship(back_populates="classes")
    # 일정은 클래스 없이는 뜻이 없으므로 클래스를 지우면 함께 지운다.
    # 살아 있는 예약이 있으면 ClassService.delete가 먼저 막는다.
    sessions: Mapped[list["ClassSession"]] = relationship(
        back_populates="studio_class", cascade="all, delete-orphan", order_by="ClassSession.starts_at"
    )
