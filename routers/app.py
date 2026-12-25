"""로그인해야 볼 수 있는 화면. 모두 /app 아래에 있다.

라우터 전체에 require_user를 걸었다. 새 화면을 추가할 때 깜빡해도 저절로 보호된다.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request

from auth.dependencies import CurrentUser, require_user
from models import BookingStatus
from routers.common import Bookings, Classes, Id, go, show
from services.errors import InvalidInput

router = APIRouter(prefix="/app", dependencies=[Depends(require_user)])


def read_class_form(
    title: Annotated[str, Form()] = "", price: Annotated[str, Form()] = "", description: Annotated[str, Form()] = "",
) -> dict[str, str]:
    return {"title": title, "price": price, "description": description}


ClassForm = Annotated[dict[str, str], Depends(read_class_form)]


@router.get("")
def dashboard(request: Request, user: CurrentUser, classes: Classes, bookings: Bookings, status: str = ""):
    """회원 상세: 내 예약과 내가 연 클래스."""
    return show(
        request, "app/dashboard.html",
        me=user, bookings=bookings.mine(user, status), status=status, statuses=list(BookingStatus), classes=classes.hosted_by(user),
    )


# ---- 클래스 ----

@router.get("/classes")
def list_classes(request: Request, classes: Classes, q: str = ""):
    return show(request, "app/classes.html", classes=classes.search(q), keyword=q.strip())


@router.get("/classes/new")
def new_class(request: Request):
    return show(request, "app/class_form.html", form={}, class_id=None)


@router.post("/classes/new")
def open_class(request: Request, user: CurrentUser, classes: Classes, form: ClassForm):
    try:
        item = classes.open(user, form)
    except InvalidInput as error:
        return show(request, "app/class_form.html", error.errors, form=form, class_id=None)
    return go(request, f"/app/classes/{item.id}", "클래스를 열었습니다. 이제 일정을 추가해 주세요.")


@router.get("/classes/{class_id}")
def show_class(request: Request, user: CurrentUser, classes: Classes, class_id: Id):
    return show(request, "app/class_detail.html", item=classes.get(class_id), me=user, form={})


@router.get("/classes/{class_id}/edit")
def edit_class_form(request: Request, user: CurrentUser, classes: Classes, class_id: Id):
    item = classes.get_own(user, class_id)
    form = {"title": item.title, "price": item.price, "description": item.description}
    return show(request, "app/class_form.html", form=form, class_id=class_id)


@router.post("/classes/{class_id}/edit")
def edit_class(request: Request, user: CurrentUser, classes: Classes, class_id: Id, form: ClassForm):
    try:
        classes.edit(user, class_id, form)
    except InvalidInput as error:
        return show(request, "app/class_form.html", error.errors, form=form, class_id=class_id)
    return go(request, f"/app/classes/{class_id}", "수정한 내용을 저장했습니다.")


@router.post("/classes/{class_id}/delete")
def delete_class(request: Request, user: CurrentUser, classes: Classes, class_id: Id):
    classes.delete(user, class_id)
    return go(request, "/app", "클래스를 삭제했습니다.")


@router.post("/classes/{class_id}/sessions")
def add_session(
    request: Request, user: CurrentUser, classes: Classes, class_id: Id,
    starts_at: Annotated[str, Form()] = "", capacity: Annotated[str, Form()] = "",
):
    form = {"starts_at": starts_at, "capacity": capacity}
    try:
        classes.add_session(user, class_id, form)
    except InvalidInput as error:
        return show(request, "app/class_detail.html", error.errors, item=classes.get(class_id), me=user, form=form)
    return go(request, f"/app/classes/{class_id}", "일정을 추가했습니다.")


# ---- 예약: 상태가 바뀌는 기능 ----

@router.post("/sessions/{session_id}/book")
def book(request: Request, user: CurrentUser, bookings: Bookings, session_id: Id):
    class_id = bookings.book(user, session_id)
    return go(request, f"/app/classes/{class_id}", "예약을 신청했습니다. 클래스를 연 회원이 확정하면 ‘예약 확정’으로 바뀝니다.")


@router.post("/bookings/{booking_id}/confirm")
def confirm(request: Request, user: CurrentUser, bookings: Bookings, booking_id: Id):
    booking = bookings.confirm(user, booking_id)
    return go(request, f"/app/classes/{booking.session.class_id}", f"{booking.user.name}님의 예약: 예약 대기 → 예약 확정")


@router.post("/bookings/{booking_id}/cancel")
def cancel(request: Request, user: CurrentUser, bookings: Bookings, booking_id: Id):
    booking = bookings.cancel(user, booking_id)
    if booking.user_id == user.id:
        return go(request, "/app", f"{booking.session.studio_class.title}: 예약을 취소했습니다.")
    return go(request, f"/app/classes/{booking.session.class_id}", f"{booking.user.name}님의 예약을 취소했습니다.")
