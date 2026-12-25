"""인증과 인가를 맡는 Depends 함수.

load_user    인증: 이 요청을 보낸 사람이 누구인가. 로그인하지 않았으면 None
require_user 인가: 로그인한 사람만 통과. 아니면 라우터 함수가 실행되기 전에 멈춘다
"""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from database import get_db
from models import User
from repositories.user_repository import UserRepository

SESSION_KEY = "user_id"


class LoginRequired(Exception):
    """로그인이 필요한 화면. main.py가 로그인 화면으로 보낸다."""

    def __init__(self, next_url: str):
        self.next_url = next_url


def load_user(request: Request, db: Annotated[Session, Depends(get_db)]) -> User | None:
    user_id = request.session.get(SESSION_KEY)
    if user_id is None:
        return None
    user = UserRepository(db).find(user_id)
    if user is None:  # 쿠키는 남았는데 DB에 없는 회원
        request.session.clear()
    return user


def require_user(request: Request, user: Annotated[User | None, Depends(load_user)]) -> User:
    if user is None:
        # 폼을 보내다 막힌 경우 그 주소는 GET으로 열 수 없으므로 첫 화면으로 돌려보낸다
        raise LoginRequired(request.url.path if request.method == "GET" else "/app")
    return user


def log_in(request: Request, user: User) -> None:
    """로그인 전 세션을 비우고 새로 시작한다."""
    request.session.clear()
    request.session[SESSION_KEY] = user.id
    request.session["user_name"] = user.name


CurrentUser = Annotated[User, Depends(require_user)]
