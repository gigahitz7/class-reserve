"""클래스와 일정에 관한 규칙."""

from models import ClassSession, StudioClass, User
from repositories.class_repository import ClassRepository
from schemas.forms import ClassInput, SessionInput
from services.errors import Conflict, Forbidden, InvalidInput, NotFound
from services.validation import validate


class ClassService:
    def __init__(self, classes: ClassRepository):
        self._classes = classes

    def search(self, keyword: str) -> list[StudioClass]:
        return self._classes.find_all(keyword.strip())

    def hosted_by(self, user: User) -> list[StudioClass]:
        return self._classes.find_by_host(user.id)

    def get(self, class_id: int) -> StudioClass:
        item = self._classes.find(class_id)
        if item is None:
            raise NotFound("삭제되었거나 주소가 잘못된 클래스입니다.")
        return item

    def get_own(self, user: User, class_id: int) -> StudioClass:
        """로그인만으로는 부족하다. 클래스를 연 사람만 고칠 수 있다."""
        item = self.get(class_id)
        if item.host_id != user.id:
            raise Forbidden("이 클래스를 연 회원만 할 수 있습니다.")
        return item

    def open(self, user: User, form: dict[str, str]) -> StudioClass:
        return self._classes.add(StudioClass(host_id=user.id, **validate(ClassInput, form)))

    def edit(self, user: User, class_id: int, form: dict[str, str]) -> None:
        item = self.get_own(user, class_id)
        for name, value in validate(ClassInput, form).items():
            setattr(item, name, value)
        self._classes.save()

    def delete(self, user: User, class_id: int) -> None:
        item = self.get_own(user, class_id)
        if any(session.active_bookings for session in item.sessions):
            raise Conflict("예약한 회원이 있어 삭제할 수 없습니다. 예약을 먼저 취소해 주세요.")
        self._classes.delete(item)

    def add_session(self, user: User, class_id: int, form: dict[str, str]) -> None:
        item = self.get_own(user, class_id)
        if not self._classes.add_session(ClassSession(class_id=item.id, **validate(SessionInput, form))):
            raise InvalidInput({"starts_at": "같은 시각의 일정이 이미 있습니다."})
