"""폼에서 받은 값의 검사. 통과한 값만 서비스가 사용한다."""

import re
from datetime import datetime, timedelta

from pydantic import BaseModel, field_validator

from auth.password import MAX_BYTES
from database import now


def to_text(value, name, maximum):
    text = value.strip()
    if not text:
        raise ValueError(f"{name}을 입력해 주세요.")
    if len(text) > maximum:
        raise ValueError(f"{name}은 {maximum}자까지 쓸 수 있습니다. 지금 {len(text)}자입니다.")
    return text


def to_number(value, name, minimum, maximum):
    """글자를 정수로 바꾼다. 55,000처럼 쉼표가 있어도 받는다."""
    text = value.strip().replace(",", "")
    if not text:
        raise ValueError(f"{name}을 입력해 주세요.")
    if not (text.isascii() and text.isdigit()) or not minimum <= int(text[:12]) <= maximum:
        raise ValueError(f"{name}은 {minimum:,}부터 {maximum:,} 사이의 숫자로 입력해 주세요.")
    return int(text)


class SignupInput(BaseModel):
    login_id: str
    name: str
    password: str

    @field_validator("login_id")
    @classmethod
    def check_login_id(cls, value):
        text = value.strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{3,19}", text):
            raise ValueError("아이디는 영문으로 시작하고 영문, 숫자, 밑줄로 4~20자여야 합니다.")
        return text

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        return to_text(value, "이름", 20)

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(value) < 8:
            raise ValueError("비밀번호는 8자 이상이어야 합니다.")
        if len(value.encode()) > MAX_BYTES:
            raise ValueError("비밀번호가 너무 깁니다. 영문 72자, 한글 24자까지 쓸 수 있습니다.")
        return value


class ClassInput(BaseModel):
    title: str
    price: int
    description: str

    @field_validator("title")
    @classmethod
    def check_title(cls, value):
        return to_text(value, "제목", 60)

    @field_validator("price", mode="before")
    @classmethod
    def check_price(cls, value):
        return to_number(str(value), "가격", 0, 10_000_000)

    @field_validator("description")
    @classmethod
    def check_description(cls, value):
        text = value.strip()
        if len(text) > 2000:
            raise ValueError(f"소개는 2,000자까지 쓸 수 있습니다. 지금 {len(text):,}자입니다.")
        return text


class SessionInput(BaseModel):
    starts_at: datetime
    capacity: int

    @field_validator("starts_at", mode="before")
    @classmethod
    def check_starts_at(cls, value):
        try:
            starts_at = datetime.strptime(value.strip(), "%Y-%m-%dT%H:%M")
        except ValueError:
            raise ValueError("날짜와 시각을 골라 주세요.") from None
        if not now() < starts_at < now() + timedelta(days=366):
            raise ValueError("지금부터 1년 안의 시각을 골라 주세요.")
        return starts_at

    @field_validator("capacity", mode="before")
    @classmethod
    def check_capacity(cls, value):
        return to_number(str(value), "정원", 1, 100)
