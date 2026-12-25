"""처음 실행할 때 넣는 테스트 계정과 예시 클래스. 회원이 한 명이라도 있으면 아무것도 하지 않는다."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from auth.password import hash_password
from database import now
from models import Booking, ClassSession, StudioClass, User

# 연습용 계정이다. 외부에 공개할 때는 SEED=off로 실행한다.
ACCOUNTS = (("doye", "한도예", "doye-pass-1"), ("haneul", "김하늘", "haneul-pass-1"), ("doyun", "이도윤", "doyun-pass-1"))


def seed(db: Session) -> None:
    if db.scalar(select(User.id).limit(1)) is not None:
        return
    host, guest, other = (User(login_id=i, name=n, password_hash=hash_password(p)) for i, n, p in ACCOUNTS)
    day = now().replace(hour=10, minute=0, second=0, microsecond=0)
    mug = StudioClass(title="물레로 만드는 머그컵", price=55000, description="흙 반죽부터 손잡이 붙이기까지 2시간 동안 진행합니다.\n구운 컵은 3주 뒤에 찾아가세요.")
    mug.sessions = [ClassSession(starts_at=day + timedelta(days=7), capacity=2), ClassSession(starts_at=day + timedelta(days=14), capacity=3)]
    candle = StudioClass(title="소이 캔들 만들기", price=35000, description="좋아하는 향을 골라 두 개를 만듭니다.")
    candle.sessions = [ClassSession(starts_at=day + timedelta(days=10, hours=9), capacity=6)]
    host.classes = [mug]
    guest.classes = [candle]
    db.add_all([host, guest, other])
    db.flush()
    db.add(Booking(user_id=guest.id, session_id=mug.sessions[0].id, amount=mug.price))
    db.commit()
