"""서비스가 던지는 예외. main.py의 전역 처리기가 한 가지 모양의 화면으로 바꾼다."""


class ServiceError(Exception):
    """사용자에게 이유를 알려 줄 수 있는 실패."""

    status_code = 400
    title = "요청을 처리하지 못했습니다"


class NotFound(ServiceError):
    status_code = 404
    title = "찾을 수 없습니다"


class Forbidden(ServiceError):
    status_code = 403
    title = "권한이 없습니다"


class Conflict(ServiceError):
    """지금 상태에서는 할 수 없는 일(마감, 중복, 이미 취소됨)."""

    status_code = 409
    title = "지금은 할 수 없습니다"


class InvalidInput(Exception):
    """폼 입력 오류. errors는 {입력칸 이름: 안내 문구}이고 라우터가 폼에 다시 보여 준다."""

    def __init__(self, errors: dict[str, str]):
        super().__init__(errors)
        self.errors = errors
