# class-reserve

회원이 직접 원데이 클래스를 열고, 다른 회원이 예약하는 웹 서비스입니다. 예약은 **대기 → 확정 → 취소**로 상태가 바뀝니다. 앞서 만든 [class-board](https://github.com/gigahitz7/class-board)에 로그인, 회원, 일정, 예약을 더했습니다.

## 실행

| 항목 | 버전 |
|---|---|
| Python | 3.10 이상 (3.13에서 확인) |
| FastAPI / Starlette | 0.168 / 1.7 에서 확인 |
| SQLAlchemy | 2.1 에서 확인 |
| Uvicorn, Jinja2, python-multipart | 0.54, 3.1, 0.0.32 에서 확인 |
| itsdangerous, bcrypt | 2.2, 5.1 에서 확인 |

```bash
python3 -m venv .venv                  # 1. 가상환경 만들기
source .venv/bin/activate              #    Windows: .venv\Scripts\activate
pip install -r requirements.txt        # 2. 패키지 설치
uvicorn main:app --reload              # 3. 서버 실행
```

브라우저에서 <http://localhost:8000>을 엽니다. 처음 실행하면 `database.db`와 테스트 계정, 예시 클래스 2개가 만들어집니다. 처음 상태로 되돌리려면 `database.db`를 지우고 다시 실행합니다.

```bash
python -m unittest                     # 자동 테스트 13개. 임시 DB를 쓰므로 database.db는 그대로입니다
```

| 환경 변수(선택) | 뜻 |
|---|---|
| `SECRET_KEY` | 로그인 쿠키에 서명하는 열쇠. 없으면 실행할 때마다 새로 만들어 서버를 다시 켤 때 로그인이 풀림 |
| `SEED=off` | 테스트 계정을 만들지 않음 |
| `HTTPS_ONLY=on` | 쿠키를 HTTPS로만 보냄 |

## 테스트 계정

회원은 DB에 저장합니다. 아래 계정은 빈 DB에 자동으로 만들어지는 연습용입니다. 회원가입으로 새 계정을 만들 수도 있습니다.

| 아이디 | 비밀번호 | 이름 | 해 볼 일 |
|---|---|---|---|
| `doye` | `doye-pass-1` | 한도예 | 연 클래스에서 김하늘의 예약 확정하기 |
| `haneul` | `haneul-pass-1` | 김하늘 | 내 예약 보기, 취소하기 |
| `doyun` | `doyun-pass-1` | 이도윤 | 새로 예약하기 |

상태 변경을 보려면 `doye`로 로그인 → **클래스** → 물레로 만드는 머그컵 → **확정**을 누르고, `haneul`로 로그인해 **내 예약**을 엽니다.

## 공개/보호 경로

| 구분 | 경로 | 로그인하지 않고 열면 |
|---|---|---|
| 공개 | `/`, `/signup`, `/login`, `/logout`, `/static/**` | 그대로 보임 |
| 보호 | `/app/**` 전부 | 303으로 `/login?next=원래 주소`. 로그인하면 원래 화면으로 돌아감 |

| 보호 화면 안에서 | 할 수 있는 사람 | 아니면 |
|---|---|---|
| 클래스 수정, 삭제, 일정 추가, 예약 확정 | 그 클래스를 연 회원 | 403 |
| 예약 취소 | 예약한 회원, 클래스를 연 회원 | 403 |
| 예약자 명단 보기 | 클래스를 연 회원 | 화면에 나오지 않음 |

## 주요 기능 경로

| 경로 | 방식 | 하는 일 |
|---|---|---|
| `/signup`, `/login`, `/logout` | GET·POST, GET·POST, POST | 가입, 로그인, 로그아웃 |
| `/app`, `/app?status=confirmed` | GET | 내 예약(상태별로 거르기), 내가 연 클래스 |
| `/app/classes`, `/app/classes?q=머그` | GET | 클래스 목록, 제목 검색 |
| `/app/classes/new` | GET·POST | 클래스 열기 |
| `/app/classes/{번호}` | GET | 상세, 일정, 예약 |
| `/app/classes/{번호}/edit`, `/delete` | GET·POST, POST | 수정, 삭제 |
| `/app/classes/{번호}/sessions` | POST | 일정 추가 |
| `/app/sessions/{번호}/book` | POST | 예약하기 → **예약 대기** |
| `/app/bookings/{번호}/confirm` | POST | **예약 대기 → 예약 확정** |
| `/app/bookings/{번호}/cancel` | POST | **대기·확정 → 예약 취소** |

## 인증 방식: 세션(쿠키)을 고른 이유

- 화면을 서버가 그리는(SSR) 서비스라 브라우저가 주소를 열 때마다 저절로 따라가는 쿠키가 맞습니다. JWT를 헤더에 넣으려면 자바스크립트가 필요합니다.
- 쿠키를 자바스크립트가 읽을 수 없어(HttpOnly) 토큰을 빼앗길 위험이 줄어듭니다.
- 쿠키에는 회원 번호, 이름, 알림 문구만 들어 있고 서명이 붙습니다. 내용을 바꾸면 서명이 맞지 않아 로그인하지 않은 것으로 봅니다.
- **한계:** Starlette의 세션은 내용을 서버가 아니라 서명한 쿠키에 담습니다. 그래서 서버가 특정 로그인을 강제로 끊을 수 없습니다. 유효 기간을 하루로 두었습니다. 여러 서비스나 모바일 앱이 함께 쓰는 API라면 JWT를 검토할 만합니다.

## 요청이 지나가는 길

로그인하지 않은 요청은 라우터 함수에 닿기 전에 멈춥니다.

```mermaid
flowchart TD
  A["요청 /app/bookings/2/confirm"] --> B["SessionMiddleware<br>쿠키 서명 확인"]
  B --> C["load_user<br>인증: 누구인가"]
  C --> D{"require_user<br>인가: 로그인했는가"}
  D -- 아니요 --> E["LoginRequired<br>→ 303 /login"]
  D -- 예 --> F["routers/app.py"]
  F --> G["BookingService.confirm<br>클래스를 연 회원인가"]
  G -- 아니요 --> H["Forbidden → 403"]
  G -- 예 --> I["Booking.become<br>대기에서 갈 수 있는 상태인가"]
  I -- 아니요 --> J["Conflict → 409"]
  I -- 예 --> K["저장 → 303 → 결과 화면"]
```

| 단계 | 물음 | 위치 | 아니면 |
|---|---|---|---|
| 인증 | 누구인가 | `auth/dependencies.py`의 `load_user` | `None`(손님) |
| 인가 1 | 로그인했는가 | `auth/dependencies.py`의 `require_user` | 303 로그인 화면 |
| 인가 2 | 이 데이터의 주인인가 | `services/`의 `get_own`, `confirm`, `cancel` | 403 |

"로그인했는데 권한 없는 사람도 들어가지는" 구멍은 인가 2를 빠뜨릴 때 생깁니다. 버튼을 화면에서 숨기는 것만으로는 부족합니다. 주소를 직접 입력해 요청을 보낼 수 있으므로 서비스가 매번 확인합니다.

`require_user`는 `/app` 라우터 전체에 걸려 있습니다. 새 화면을 추가하면서 깜빡해도 저절로 보호됩니다. 테스트가 `/app` 아래 12개 경로를 모두 로그인 없이 열어 확인합니다.

## 모델과 관계

```mermaid
erDiagram
  USER ||--o{ STUDIO_CLASS : "연다"
  STUDIO_CLASS ||--o{ CLASS_SESSION : "일정"
  CLASS_SESSION ||--o{ BOOKING : "예약"
  USER ||--o{ BOOKING : "예약한다"
  USER { int id PK
    string login_id UK
    string name
    string password_hash }
  STUDIO_CLASS { int id PK
    int host_id FK
    string title
    int price }
  CLASS_SESSION { int id PK
    int class_id FK
    datetime starts_at
    int capacity }
  BOOKING { int id PK
    int user_id FK
    int session_id FK
    string status
    int amount }
```

1:N 관계 4개를 모두 `relationship` + `back_populates` 양방향으로 연결했습니다. 회원과 일정은 원래 다대다 관계지만, 예약에는 상태와 금액이 있으므로 `Booking`이라는 모델로 풀었습니다.

**객체로 읽는 관계.** 표에는 `session_id = 2`라는 숫자만 있지만, 코드에서는 점을 찍어 따라갑니다.

```python
booking.session.studio_class.title   # 예약 → 일정 → 클래스의 제목
booking.user.name                    # 예약한 회원
studio_class.sessions[0].bookings    # 클래스 → 첫 일정의 예약 목록
```

- **외래 키를 N쪽에 둔 이유:** 클래스 하나에 일정이 여럿이므로, 클래스 표에 일정 번호를 적으려면 칸이 몇 개 필요한지 알 수 없습니다. 일정 쪽에 클래스 번호 하나를 적으면 됩니다.
- **양방향으로 연결한 이유:** 화면마다 출발점이 다릅니다. "내 예약"은 예약에서 클래스로, "클래스 상세"는 클래스에서 예약으로 갑니다. `back_populates`는 두 방향이 같은 관계임을 알려, 한쪽을 바꾸면 다른 쪽도 맞춰지게 합니다.
- **N+1 문제:** 목록을 그리며 클래스마다 일정을 따로 읽으면 클래스가 100개일 때 쿼리가 100번 더 나갑니다. `repositories/class_repository.py`에서 `selectinload`, `joinedload`로 미리 함께 읽습니다.

| 부모를 지우면 | 정책 | 이유 |
|---|---|---|
| 클래스 → 일정 → 예약 | `cascade="all, delete-orphan"` | 클래스 없는 일정, 일정 없는 예약은 뜻이 없음. 살아 있는 예약이 있으면 서비스가 삭제를 먼저 막음 |
| 회원 → 클래스, 예약 | cascade 없음 | 한 회원을 지웠다고 다른 회원의 예약 기록까지 사라지면 안 됨. 외래 키가 막음 |

## 상태 변경 로직을 둔 곳

| 정하는 것 | 파일 |
|---|---|
| 어떤 상태에서 어디로 갈 수 있나 | `models/booking.py`의 `NEXT_STATUSES`, `become` |
| 누가, 언제 바꿀 수 있나 | `services/booking_service.py` |
| 동시에 들어온 요청을 안전하게 저장 | `repositories/booking_repository.py` |

단순 CRUD라면 `status` 칸을 아무 값으로나 고칠 수 있습니다. 그러면 취소한 예약이 확정으로 되살아나거나 정원보다 많은 사람이 예약됩니다. 그래서 상태는 `become`을 거쳐서만 바뀌고, 라우터에는 규칙을 두지 않았습니다.

**마지막 한 자리:** "자리 확인 → 저장" 순서면 두 사람이 동시에 확인하고 둘 다 저장할 수 있습니다. 먼저 저장해 쓰기 잠금을 얻은 뒤 인원을 세고, 넘으면 되돌립니다. 테스트에서 열 명이 동시에 예약해 한 명만 성공하는 것을 확인했습니다.

## 폴더

| 폴더 | 역할 |
|---|---|
| `auth/` | 비밀번호 해싱, `load_user`, `require_user` |
| `routers/` | 요청에서 값 꺼내기, 화면 고르기, 303 이동 |
| `services/` | 권한, 예약 규칙, 입력 검사 |
| `repositories/` | SQLAlchemy로 저장·조회 |
| `models/` | ORM 모델 4개와 상태 규칙 |
| `schemas/` | 폼 값 검사(Pydantic) |
| `templates/`, `static/` | Jinja2 화면, CSS |

## 보너스

- **전역 예외 처리:** `ServiceError`(400, 403, 404, 409)를 `main.py` 한 곳에서 같은 모양의 안내 화면으로 바꿉니다.
- **검색·필터:** 클래스 제목 검색, 내 예약을 상태별로 거르기.
- **비밀번호 해싱과 회원가입:** bcrypt. 원문은 저장하지 않습니다.
- **하지 않은 것:** 소셜 로그인과 외부 배포.

실제 요청과 응답은 [docs/run.md](docs/run.md)에 있습니다.
