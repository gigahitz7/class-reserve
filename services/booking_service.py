"""예약의 상태를 바꾸는 규칙. 이 서비스의 핵심이다.

    (예약) → 예약 대기 → 예약 확정
                 └──────────┴→ 예약 취소

어떤 상태로 갈 수 있는지는 models/booking.py가, 누가 언제 바꿀 수 있는지는 여기서 정한다.
"""

from models import Booking, BookingStatus, User
from repositories.booking_repository import AddResult, BookingRepository
from repositories.class_repository import ClassRepository
from services.errors import Conflict, Forbidden, NotFound


class BookingService:
    def __init__(self, bookings: BookingRepository, classes: ClassRepository):
        self._bookings = bookings
        self._classes = classes

    def mine(self, user: User, status: str = "") -> list[Booking]:
        """내 예약. status가 아는 상태가 아니면 전체를 보여 준다."""
        chosen = next((item for item in BookingStatus if item.value == status), None)
        return self._bookings.find_by_user(user.id, chosen)

    def book(self, user: User, session_id: int) -> int:
        """일정을 예약하고(대기 상태) 클래스 번호를 돌려준다."""
        session = self._classes.find_session(session_id)
        if session is None:
            raise NotFound("없는 일정입니다.")
        studio_class = session.studio_class
        if studio_class.host_id == user.id:
            raise Conflict("내가 연 클래스는 예약할 수 없습니다.")
        if session.is_over:
            raise Conflict("이미 시작한 일정입니다.")
        booking = Booking(user_id=user.id, session_id=session.id, amount=studio_class.price)
        result = self._bookings.add_if_seat_left(booking, session.capacity)
        if result is AddResult.DUPLICATE:
            raise Conflict("이미 예약한 일정입니다.")
        if result is AddResult.FULL:
            raise Conflict("자리가 모두 찼습니다.")
        return studio_class.id

    def confirm(self, user: User, booking_id: int) -> Booking:
        """대기 → 확정. 클래스를 연 사람만."""
        booking = self._get(booking_id)
        if booking.session.studio_class.host_id != user.id:
            raise Forbidden("클래스를 연 회원만 예약을 확정할 수 있습니다.")
        return self._change(booking, BookingStatus.CONFIRMED)

    def cancel(self, user: User, booking_id: int) -> Booking:
        """대기·확정 → 취소. 예약한 사람과 클래스를 연 사람만."""
        booking = self._get(booking_id)
        if user.id not in (booking.user_id, booking.session.studio_class.host_id):
            raise Forbidden("예약한 회원이나 클래스를 연 회원만 취소할 수 있습니다.")
        return self._change(booking, BookingStatus.CANCELLED)

    def _get(self, booking_id: int) -> Booking:
        booking = self._bookings.find(booking_id)
        if booking is None:
            raise NotFound("없는 예약입니다.")
        return booking

    def _change(self, booking: Booking, target: BookingStatus) -> Booking:
        before = booking.state
        if booking.session.is_over:
            raise Conflict("이미 시작한 일정의 예약은 바꿀 수 없습니다.")
        if not booking.can_become(target):
            raise Conflict(f"지금 ‘{before.label}’ 상태라 ‘{target.label}’ 상태로 바꿀 수 없습니다.")
        booking.become(target)
        if not self._bookings.save_change(booking, before):
            raise Conflict("그 사이 예약 상태가 바뀌었습니다. 화면을 새로 열어 확인해 주세요.")
        return booking
