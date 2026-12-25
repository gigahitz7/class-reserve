"""비밀번호 해싱(bcrypt)."""

import bcrypt

MAX_BYTES = 72  # bcrypt가 읽는 최대 길이


def hash_password(password: str) -> str:
    """회원마다 다른 소금(salt)을 섞어, 같은 비밀번호도 다른 값이 되게 한다."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode()
    return len(raw) <= MAX_BYTES and bcrypt.checkpw(raw, password_hash.encode())


# 없는 아이디로 로그인할 때도 같은 시간이 걸리게 하려고 비교용으로 쓰는 값
DUMMY_HASH = hash_password("dummy")
