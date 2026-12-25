"""회원가입과 로그인 규칙."""

from auth.password import DUMMY_HASH, hash_password, verify_password
from models import User
from repositories.user_repository import UserRepository
from schemas.forms import SignupInput
from services.errors import InvalidInput
from services.validation import validate


class UserService:
    def __init__(self, users: UserRepository):
        self._users = users

    def sign_up(self, form: dict[str, str]) -> User:
        data = validate(SignupInput, form)
        user = User(login_id=data["login_id"], name=data["name"], password_hash=hash_password(data["password"]))
        if not self._users.add(user):
            raise InvalidInput({"login_id": "이미 쓰고 있는 아이디입니다."})
        return user

    def authenticate(self, login_id: str, password: str) -> User | None:
        """아이디와 비밀번호가 맞으면 회원을, 아니면 None을 돌려준다.

        아이디가 없을 때도 해시 비교를 한 번 한다. 응답 시간 차이로
        "이 아이디는 있다"를 알아내지 못하게 하기 위해서다.
        """
        user = self._users.find_by_login_id(login_id.strip().lower())
        matched = verify_password(password, user.password_hash if user else DUMMY_HASH)
        return user if user and matched else None
