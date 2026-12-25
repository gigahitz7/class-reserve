"""회원."""

from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, now


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    login_id: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(60))  # 비밀번호 원문은 어디에도 저장하지 않는다
    created_at: Mapped[datetime] = mapped_column(default=now)

    # 회원을 지우는 기능은 없다. 클래스나 예약이 있는 회원을 지우면 다른 회원의 예약
    # 기록까지 사라지므로 cascade를 걸지 않고, 외래 키가 삭제를 막게 두었다.
    classes: Mapped[list["StudioClass"]] = relationship(back_populates="host")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="user")
