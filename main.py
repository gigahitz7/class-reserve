"""손끝 공방 예약 서비스. 실행: uvicorn main:app --reload"""

import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

import database
from auth.dependencies import LoginRequired
from routers import app as app_router
from routers import public
from routers.common import templates
from seed import seed
from services.errors import ServiceError


@asynccontextmanager
async def lifespan(app: FastAPI):
    """없는 표를 만들고, 빈 DB면 테스트 계정을 넣는다."""
    database.Base.metadata.create_all(database.engine)
    if os.environ.get("SEED", "on") != "off":
        with database.SessionLocal() as db:
            seed(db)
    yield


app = FastAPI(title="손끝 공방", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

# 세션 쿠키에 서명하는 열쇠. 코드에 적으면 저장소를 본 누구나 로그인 쿠키를 만들 수 있으므로
# 환경 변수로 받는다. 없으면 실행할 때마다 새로 만들고, 서버를 다시 켜면 로그인이 풀린다.
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    session_cookie="studio_session",
    max_age=60 * 60 * 24,
    same_site="lax",  # 다른 사이트의 폼이 내 로그인으로 POST를 보내지 못하게 한다(CSRF)
    https_only=os.environ.get("HTTPS_ONLY") == "on",
)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(public.router)
app.include_router(app_router.router)


# ---- 전역 예외 처리 ----

def message(request: Request, title: str, body: str, status_code: int):
    return templates.TemplateResponse(request, "message.html", {"title": title, "body": body}, status_code=status_code)


@app.exception_handler(LoginRequired)
def go_to_login(request: Request, error: LoginRequired):
    request.session["notice"] = "로그인이 필요한 화면입니다."
    return RedirectResponse(f"/login?next={quote(error.next_url)}", status_code=303)


@app.exception_handler(ServiceError)
def show_service_error(request: Request, error: ServiceError):
    return message(request, error.title, str(error), error.status_code)


@app.exception_handler(RequestValidationError)  # /app/classes/abc 처럼 번호가 아닌 주소
def show_bad_address(request: Request, error: RequestValidationError):
    return message(request, "찾을 수 없습니다", "주소를 다시 확인해 주세요.", 404)


@app.exception_handler(HTTPException)
def show_http_error(request: Request, error: HTTPException):
    title = "없는 페이지입니다" if error.status_code == 404 else "처리할 수 없는 요청입니다"
    return message(request, title, "주소를 다시 확인해 주세요.", error.status_code)
