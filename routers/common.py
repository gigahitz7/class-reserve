"""라우터가 함께 쓰는 것: 템플릿, 서비스 조립, 이동과 알림."""

from pathlib import Path as FilePath
from typing import Annotated

from fastapi import Depends, Path, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from repositories.booking_repository import BookingRepository
from repositories.class_repository import ClassRepository
from repositories.user_repository import UserRepository
from services.booking_service import BookingService
from services.class_service import ClassService
from services.user_service import UserService


def shared_context(request: Request) -> dict:
    """모든 화면의 머리글에 필요한 값. 알림은 한 번 보여 주면 사라진다."""
    return {"user_name": request.session.get("user_name"), "notice": request.session.pop("notice", None)}


templates = Jinja2Templates(
    directory=FilePath(__file__).parent.parent / "templates", context_processors=[shared_context]
)

Db = Annotated[Session, Depends(get_db)]


def get_user_service(db: Db) -> UserService:
    return UserService(UserRepository(db))


def get_class_service(db: Db) -> ClassService:
    return ClassService(ClassRepository(db))


def get_booking_service(db: Db) -> BookingService:
    return BookingService(BookingRepository(db), ClassRepository(db))


Users = Annotated[UserService, Depends(get_user_service)]
Classes = Annotated[ClassService, Depends(get_class_service)]
Bookings = Annotated[BookingService, Depends(get_booking_service)]
Id = Annotated[int, Path(ge=1, le=2**63 - 1)]  # SQLite 정수의 최댓값


def go(request: Request, url: str, notice: str) -> RedirectResponse:
    """POST 처리 후 303으로 이동한다(PRG). 알림은 세션에 담아 다음 화면에 보여 준다."""
    request.session["notice"] = notice
    return RedirectResponse(url, status_code=303)


def show(request: Request, name: str, errors: dict | None = None, **context):
    """화면을 그린다. 입력 오류가 있으면 422로 응답한다."""
    context["errors"] = errors or {}
    return templates.TemplateResponse(request, name, context, status_code=422 if errors else 200)
