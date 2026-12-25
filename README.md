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

## 실행 확인

새 가상환경에서 실제로 실행한 출력입니다. 쿠키 파일을 나눠 `haneul`(예약하는 회원)과 `doye`(클래스를 연 회원) 두 사람으로 진행했습니다. 전체 기록은 [docs/run.md](docs/run.md)에 있습니다.

**1. 로그인하지 않으면 막힌다**

```text
$ (.venv/bin/uvicorn main:app > server.log 2>&1 &) ; sleep 4; grep running server.log
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
$ curl -s -i http://localhost:8000/app/classes/1 | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /login?next=/app/classes/1
$ curl -s http://localhost:8000/ | grep -E "로그인|로그아웃|환영합니다" | sed "s/^ *//"
<a href="/login">로그인</a>
<a class="button" href="/login">로그인</a>
```

**2. 로그인 실패와 성공, 달라지는 머리글**

```text
$ curl -s -w "상태 코드 %{http_code}\n" -d "login_id=haneul&password=wrong" http://localhost:8000/login | grep -E "alert|상태"
<p class="notice bad" role="alert">아이디나 비밀번호가 맞지 않습니다.</p>
</html>상태 코드 401
$ curl -s -i -c haneul.txt -d "login_id=haneul&password=haneul-pass-1&next=/app/classes/1" http://localhost:8000/login | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app/classes/1
$ curl -s -o /dev/null -c doye.txt -d "login_id=doye&password=doye-pass-1" http://localhost:8000/login
$ curl -s -b haneul.txt http://localhost:8000/ | grep -E "로그아웃|환영합니다" | sed "s/^ *//"
<span class="hello">김하늘님 환영합니다</span>
<form method="post" action="/logout"><button class="link">로그아웃</button></form>
```

**3. 예약 → 대기 → 확정 → 취소**

```text
$ curl -s -i -b haneul.txt -X POST http://localhost:8000/app/sessions/2/book | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app/classes/1
$ curl -s -b haneul.txt http://localhost:8000/app | grep "badge" | sed "s/^ *//" | head -1
<span class="badge pending">예약 대기</span>
$ curl -s -o /dev/null -w "예약한 회원이 스스로 확정: %{http_code}\n" -b haneul.txt -X POST http://localhost:8000/app/bookings/2/confirm
예약한 회원이 스스로 확정: 403
$ curl -s -o /dev/null -w "클래스를 연 회원이 확정: %{http_code}\n" -b doye.txt -X POST http://localhost:8000/app/bookings/2/confirm
클래스를 연 회원이 확정: 303
$ curl -s -b haneul.txt http://localhost:8000/app | grep "badge" | sed "s/^ *//" | head -1
<span class="badge confirmed">예약 확정</span>
$ curl -s -o /dev/null -w "예약한 회원이 취소: %{http_code}\n" -b haneul.txt -X POST http://localhost:8000/app/bookings/2/cancel
예약한 회원이 취소: 303
$ curl -s -o /dev/null -w "취소한 예약을 다시 확정: %{http_code}\n" -b doye.txt -X POST http://localhost:8000/app/bookings/2/confirm
취소한 예약을 다시 확정: 409
$ python3 -c "import sqlite3; [print(row) for row in sqlite3.connect('database.db').execute('SELECT b.id, u.name, c.title, b.status FROM bookings b JOIN users u ON u.id = b.user_id JOIN class_sessions s ON s.id = b.session_id JOIN classes c ON c.id = s.class_id')]"
(1, '김하늘', '물레로 만드는 머그컵', 'pending')
(2, '김하늘', '물레로 만드는 머그컵', 'cancelled')
```

**4. 연관 데이터가 함께 나오는 화면**: 클래스 → 일정 → 예약 → 회원

```text
$ curl -s -b doye.txt http://localhost:8000/app/classes/1 | grep -E "<h1>|<strong>|class=\"name\"|badge" | sed "s/^ *//"
<h1>물레로 만드는 머그컵</h1>
<strong>2027-01-01 (금) 10:00</strong>
<div><span class="name">김하늘</span><span>55,000원</span></div>
<span class="badge pending">예약 대기</span>
<strong>2027-01-08 (금) 10:00</strong>
<div><span class="name">김하늘</span><span>55,000원</span></div>
<span class="badge cancelled">예약 취소</span>
```

**5. 브라우저 화면**

| 로그인 전 | 로그인 후 |
|---|---|
| ![로그인 전](docs/screens/1-before-login.png) | ![로그인 후](docs/screens/3-after-login.png) |
| **보호 화면을 열면** | **내 예약: 예약 대기** |
| ![로그인 필요](docs/screens/2-login-required.png) | ![예약 대기](docs/screens/4-pending.png) |
| **확정된 뒤** | **취소한 뒤** |
| ![예약 확정](docs/screens/6-confirmed.png) | ![예약 취소](docs/screens/7-cancelled.png) |

클래스를 연 회원의 화면. 예약자 명단과 확정 버튼은 이 회원에게만 보입니다.

![여는 회원 화면](docs/screens/5-host-view.png)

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
- **양방향의 부작용:** 서로를 가리키므로 끝없이 따라갈 수 있습니다.

  | 부작용 | 언제 생기나 | 여기서는 |
  |---|---|---|
  | 순환 참조 | 예약 → 일정 → 예약 → … 객체를 통째로 JSON으로 바꾸면 끝나지 않고 오류가 남 | ORM 객체를 JSON으로 내보내지 않음. API를 만든다면 필요한 칸만 담은 Pydantic 모델(`BookingView`에 `class_title`처럼 글자만)로 한 방향으로 잘라서 내보냄 |
  | 파일끼리의 순환 `import` | `user.py`와 `booking.py`가 서로를 불러옴 | 관계를 `Mapped["Booking"]`처럼 이름(글자)으로 적고 `models/__init__.py`가 한꺼번에 불러옴 |
  | 뜻하지 않은 쿼리 | `user.bookings`를 읽는 순간 SELECT가 나감 | 아래 로딩 정책으로 미리 읽음 |

- **로딩 정책:** 기본값은 지연 로딩(`lazy="select"`)입니다. 관계를 처음 읽는 순간에 쿼리를 보냅니다. 한 건만 다룰 때(예약하기, 확정하기)는 필요한 것만 읽으므로 그대로 두었습니다. 여러 건을 그리는 목록에서는 저장소가 미리 읽습니다. 하나를 가리키는 쪽(클래스 → 여는 회원)은 `joinedload`로 한 번에, 여럿을 가리키는 쪽(클래스 → 일정들)은 행이 불어나지 않게 `selectinload`로 읽습니다. 모델에 `lazy="joined"`를 적지 않은 이유는, 필요 없는 화면에서도 늘 함께 읽게 되기 때문입니다. 세션이 닫힌 뒤 지연 로딩을 하면 `DetachedInstanceError`가 나는데, 화면을 세션이 열려 있는 동안 그리므로 여기서는 생기지 않습니다.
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

단순 CRUD라면 `status` 칸을 아무 값으로나 고칠 수 있습니다. 그러면 취소한 예약이 확정으로 되살아나거나 정원보다 많은 사람이 예약됩니다. 그래서 상태는 `become`을 거쳐서만 바뀌고, 라우터에는 규칙을 두지 않았습니다. 규칙을 라우터에 적으면 "내 예약"과 "클래스 상세" 두 화면의 취소 버튼이 서로 다르게 움직일 수 있고, 규칙을 시험하려면 매번 웹 요청을 흉내 내야 합니다.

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

## 앞으로 바꾼다면

### 세션 대신 JWT로

핵심은 `auth/dependencies.py`입니다. `load_user`가 쿠키의 회원 번호 대신 `Authorization: Bearer …`의 토큰을 풀어 회원을 찾고, `log_in`은 토큰을 만들어 돌려줍니다. 로그인 응답(`routers/public.py`)과 머리글의 이름 표시(`routers/common.py`)도 함께 고칩니다. 보호 화면의 라우터와 서비스는 `CurrentUser`만 받으므로 그대로입니다.

| | 세션 쿠키 (지금) | JWT |
|---|---|---|
| 로그인 정보가 있는 곳 | 서명한 쿠키. 브라우저가 저절로 보냄 | 토큰. 프로그램이 요청마다 붙임 |
| 맞는 곳 | 서버가 화면을 그리는 웹 | 모바일 앱, 다른 서비스가 부르는 API |
| 조심할 공격 | 다른 사이트가 내 쿠키로 요청을 보내는 것(CSRF). `SameSite=Lax`로 막음 | 자바스크립트가 토큰을 훔치는 것(XSS) |
| 강제 로그아웃 | 지금은 불가. 세션 내용을 서버 저장소에 두면 가능 | 만료될 때까지 불가. 막을 토큰 목록을 따로 두어야 함 |

화면을 React 같은 별도 프로그램으로 떼어 내고 이 서비스를 API로 바꾼다면 두 가지를 더 정해야 합니다.

**1. 토큰을 어디에 둘까**

| 보관 장소 | 장점 | 위험 |
|---|---|---|
| `localStorage` | 만들기 쉬움. 새로고침해도 남음 | 페이지에 끼어든 자바스크립트가 읽어 갈 수 있음(XSS) |
| 자바스크립트 변수 | 저장되지 않아 훔치기 어려움 | 새로고침하면 사라짐 |
| `HttpOnly` 쿠키 | 자바스크립트가 읽지 못함 | 저절로 보내지므로 CSRF 방어가 다시 필요 |

짧게(15분쯤) 쓰는 접근 토큰은 변수에, 길게 쓰는 갱신 토큰은 `HttpOnly` 쿠키에 두는 방식이 균형이 좋습니다. 접근 토큰이 만료되면 갱신 토큰으로 새로 받고, 로그아웃하면 서버에 저장해 둔 갱신 토큰을 지웁니다. 그래서 강제 로그아웃도 최대 15분 안에 됩니다.

**2. CORS**

지금은 화면과 서버의 주소가 같아 CORS 설정이 없습니다. 화면을 `https://app.example.com`, API를 `https://api.example.com`으로 나누면 브라우저가 다른 출처의 응답을 막습니다. `CORSMiddleware`에 허용할 화면 주소를 정확히 적습니다. 쿠키를 함께 보내려면 `allow_credentials=True`가 필요하고, 이때는 `allow_origins=["*"]`를 쓸 수 없습니다. CORS는 브라우저가 지키는 규칙일 뿐 로그인 확인을 대신하지 않으므로 `require_user`는 그대로 필요합니다.

실패했을 때의 응답도 바뀝니다. 지금은 303으로 로그인 화면에 보내지만, API는 401을 돌려주고 화면 이동은 받는 쪽이 정합니다.

### 관리자처럼 역할이 늘어나면

1. `User`에 `role` 칸을 더합니다. 이미 있는 표라 마이그레이션이 필요합니다(`create_all`은 있는 표에 칸을 더하지 않음).
2. `auth/dependencies.py`에 `require_admin`을 만듭니다. `require_user`를 `Depends`로 받아 로그인 확인을 다시 쓰고, 역할만 더 확인합니다.
3. 관리자 라우터에 `dependencies=[Depends(require_admin)]`을 겁니다. 서비스와 화면의 기존 코드는 그대로입니다.

### 상태가 하나 늘어나면 (예: 확정 → 수강 완료)

`models/booking.py`에서 `BookingStatus`에 값 하나, `NEXT_STATUSES`에 "확정 → 완료" 한 줄을 더하고, `services/booking_service.py`에 "수업이 끝난 뒤, 연 회원만" 규칙을 가진 함수를 만듭니다. 갈 수 있는 길이 표 한 곳에 모여 있어, 빠뜨린 규칙이 라우터나 화면에 숨어 있지 않습니다.

### 이용자가 많아져 서버를 여러 대로 늘리면

- 모든 서버가 같은 `SECRET_KEY`를 써야 합니다. 다르면 다른 서버로 요청이 갈 때마다 로그인이 풀립니다.
- SQLite 파일은 여러 서버가 함께 쓸 수 없어 PostgreSQL 같은 서버형 데이터베이스로 옮깁니다. 이때 "마지막 한 자리"의 잠금 방식도 바꿔야 합니다. 지금은 INSERT가 DB 전체의 쓰기를 잠그는 SQLite의 성질에 기대고 있습니다. PostgreSQL에서는 일정 행을 `SELECT … FOR UPDATE`로 잠근 뒤 인원을 셉니다.

## 보너스

- **전역 예외 처리:** `ServiceError`(400, 403, 404, 409)를 `main.py` 한 곳에서 같은 모양의 안내 화면으로 바꿉니다.
- **검색·필터:** 클래스 제목 검색, 내 예약을 상태별로 거르기.
- **비밀번호 해싱과 회원가입:** bcrypt. 원문은 저장하지 않습니다.
- **하지 않은 것:** 소셜 로그인과 외부 배포.
