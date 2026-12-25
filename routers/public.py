"""누구나 볼 수 있는 화면: 홈, 회원가입, 로그인, 로그아웃."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from auth.dependencies import load_user, log_in
from models import User
from routers.common import Users, go, show, templates
from services.errors import InvalidInput

router = APIRouter()

Visitor = Annotated[User | None, Depends(load_user)]


def safe_next(url: str) -> str:
    """로그인 후 갈 곳. 우리 서비스의 보호 화면만 허용한다.

    그대로 믿으면 /login?next=https://가짜주소 링크로 다른 사이트에 보낼 수 있다.
    """
    inside = url == "/app" or url.startswith("/app/")
    return url if inside and "\\" not in url and url.isprintable() else "/app"


@router.get("/")
def home(request: Request, user: Visitor):
    return show(request, "home.html")


@router.get("/signup")
def signup_form(request: Request, user: Visitor):
    return show(request, "signup.html", form={}) if user is None else RedirectResponse("/app", 303)


@router.post("/signup")
def sign_up(
    request: Request, users: Users,
    login_id: Annotated[str, Form()] = "", name: Annotated[str, Form()] = "", password: Annotated[str, Form()] = "",
):
    try:
        user = users.sign_up({"login_id": login_id, "name": name, "password": password})
    except InvalidInput as error:
        return show(request, "signup.html", error.errors, form={"login_id": login_id, "name": name})
    log_in(request, user)
    return go(request, "/app", f"{user.name}님, 가입을 환영합니다.")


@router.get("/login")
def login_form(request: Request, user: Visitor, next: str = "/app"):
    if user is not None:
        return RedirectResponse(safe_next(next), 303)
    return show(request, "login.html", next=safe_next(next), login_id="", failed=False)


@router.post("/login")
def login(
    request: Request, users: Users,
    login_id: Annotated[str, Form()] = "", password: Annotated[str, Form()] = "", next: Annotated[str, Form()] = "/app",
):
    user = users.authenticate(login_id, password)
    if user is None:
        context = {"next": safe_next(next), "login_id": login_id, "failed": True, "errors": {}}
        return templates.TemplateResponse(request, "login.html", context, status_code=401)
    log_in(request, user)
    return go(request, safe_next(next), "로그인했습니다.")


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return go(request, "/", "로그아웃했습니다.")
