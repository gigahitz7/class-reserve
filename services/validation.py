"""폼 값 검사 결과를 서비스의 예외로 바꾼다."""

from pydantic import BaseModel, ValidationError

from services.errors import InvalidInput


def validate(schema: type[BaseModel], form: dict[str, str]) -> dict:
    try:
        return schema(**form).model_dump()
    except ValidationError as error:
        raise InvalidInput({str(e["loc"][0]): str(e["ctx"]["error"]) for e in error.errors()}) from error
