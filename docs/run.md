# 실행 기록

새 가상환경에 `requirements.txt`만 설치하고 얻은 출력 원문입니다. 브라우저 두 개를 쓰는 것처럼 쿠키 파일을 나눠, 클래스를 연 `doye`(한도예)와 예약하는 `haneul`(김하늘)로 실행했습니다.

## 1. 로그인 전: 보호 화면은 로그인으로 이동

```text
$ (.venv/bin/uvicorn main:app > server.log 2>&1 &) ; sleep 4; cat server.log
INFO:     Started server process [15971]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
$ curl -s http://localhost:8000/ | grep -E "로그인|로그아웃|환영합니다"
      <a href="/login">로그인</a>
    <a class="button" href="/login">로그인</a>
$ curl -s -i http://localhost:8000/app/classes/1 | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /login?next=/app/classes/1
$ curl -s -i -X POST http://localhost:8000/app/sessions/2/book | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /login?next=/app
```

## 2. 로그인 실패와 성공

```text
$ curl -s -w "상태 코드 %{http_code}\n" -d "login_id=haneul&password=wrong" http://localhost:8000/login | grep -E "alert|상태"
<p class="notice bad" role="alert">아이디나 비밀번호가 맞지 않습니다.</p>
</html>상태 코드 401
$ curl -s -i -c haneul.txt -d "login_id=haneul&password=haneul-pass-1&next=/app/classes/1" http://localhost:8000/login | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app/classes/1
$ curl -s -o /dev/null -c doye.txt -d "login_id=doye&password=doye-pass-1" http://localhost:8000/login
$ curl -s -b haneul.txt http://localhost:8000/ | grep -E "로그인|로그아웃|환영합니다"
      <span class="hello">김하늘님 환영합니다</span>
      <form method="post" action="/logout"><button class="link">로그아웃</button></form>
    <p class="notice" role="status">로그인했습니다.</p>
```

로그인 전에는 `로그인`과 `회원가입`, 로그인 후에는 `김하늘님 환영합니다`와 `로그아웃`이 보입니다.

## 3. 예약 → 대기 → 확정

김하늘 회원이 2번 일정을 예약하고, 한도예 회원이 확정합니다.

```text
$ curl -s -i -b haneul.txt -X POST http://localhost:8000/app/sessions/2/book | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app/classes/1
$ curl -s -b haneul.txt http://localhost:8000/app | grep -E "class=\"name\"|badge" | sed "s/^ *//" | head -2
<a class="name" href="/app/classes/1">물레로 만드는 머그컵</a>
<span class="badge pending">예약 대기</span>
$ curl -s -i -b haneul.txt -X POST http://localhost:8000/app/bookings/2/confirm | grep -iE "^HTTP"
HTTP/1.1 403 Forbidden
$ curl -s -i -b doye.txt -X POST http://localhost:8000/app/bookings/2/confirm | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app/classes/1
$ curl -s -b haneul.txt "http://localhost:8000/app?status=confirmed" | grep -E "class=\"name\"|badge" | sed "s/^ *//" | head -2
<a class="name" href="/app/classes/1">물레로 만드는 머그컵</a>
<span class="badge confirmed">예약 확정</span>
```

예약한 회원이 스스로 확정하려 하면 403으로 막힙니다. 클래스를 연 회원이 확정하자 `예약 대기`가 `예약 확정`으로 바뀌었습니다.

## 4. 취소하면 되돌릴 수 없다

```text
$ curl -s -i -b haneul.txt -X POST http://localhost:8000/app/bookings/2/cancel | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /app
$ curl -s -b doye.txt -w "상태 코드 %{http_code}\n" -X POST http://localhost:8000/app/bookings/2/confirm | grep -E "<h1>|<p>지금|상태 코드"
<h1>지금은 할 수 없습니다</h1>
<p>지금 ‘예약 취소’ 상태라 ‘예약 확정’ 상태로 바꿀 수 없습니다.</p>
</html>상태 코드 409
$ python3 -c "import sqlite3; [print(row) for row in sqlite3.connect('database.db').execute('SELECT b.id, u.name, c.title, b.status, b.amount FROM bookings b JOIN users u ON u.id = b.user_id JOIN class_sessions s ON s.id = b.session_id JOIN classes c ON c.id = s.class_id')]"
(1, '김하늘', '물레로 만드는 머그컵', 'pending', 55000)
(2, '김하늘', '물레로 만드는 머그컵', 'cancelled', 55000)
```

## 5. 연관 데이터가 함께 나오는 화면

한도예 회원의 화면입니다. 클래스 → 일정 → 예약 → 회원으로 이어지는 관계가 한 화면에 나옵니다.

```text
$ curl -s -b doye.txt http://localhost:8000/app/classes/1 | grep -E "<h1>|<strong>|class=\"name\"|badge|자리 남음" | sed "s/^ *//"
<h1>물레로 만드는 머그컵</h1>
<strong>2027-01-01 (금) 10:00</strong>
<span>1자리 남음 · 정원 2명</span>
<div><span class="name">김하늘</span><span>55,000원</span></div>
<span class="badge pending">예약 대기</span>
<strong>2027-01-08 (금) 10:00</strong>
<span>3자리 남음 · 정원 3명</span>
<div><span class="name">김하늘</span><span>55,000원</span></div>
<span class="badge cancelled">예약 취소</span>
```

## 6. 비밀번호는 해시로만 저장

```text
$ python3 -c "import sqlite3; [print(row) for row in sqlite3.connect('database.db').execute('SELECT login_id, substr(password_hash, 1, 12) || \"...\" FROM users')]"
('doye', '$2b$12$BBiG2...')
('haneul', '$2b$12$gN8Sl...')
('doyun', '$2b$12$D6xVg...')
```

## 7. 로그아웃

쿠키 파일을 새로 받은 뒤 보호 화면을 다시 열었습니다.

```text
$ curl -s -i -b haneul.txt -c haneul.txt -X POST http://localhost:8000/logout | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /
$ curl -s -i -b haneul.txt http://localhost:8000/app | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /login?next=/app
```

## 8. 자동 테스트

```text
$ .venv/bin/python -m unittest -v 2>&1 | grep -E "ok$|FAIL|ERROR|^OK" | sed -E 's/ \(tests[^)]*\)//'
test_bad_input_and_missing_pages ... ok
test_delete_policy ... ok
test_forged_cookie_is_ignored ... ok
test_full_flow ... ok
마지막 한 자리에 열 명이 동시에 예약해도 한 명만 성공한다. ... ok
test_login_logout_changes_screen ... ok
test_next_never_leaves_the_site ... ok
test_past_session_is_closed ... ok
test_price_change_keeps_booked_amount ... ok
test_signup_hashes_password ... ok
test_status_rules ... ok
test_visitor_is_sent_to_login_from_every_protected_page ... ok
test_who_may_change ... ok
OK
```
