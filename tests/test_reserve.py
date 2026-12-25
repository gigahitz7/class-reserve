"""자동 테스트. 실행: python -m unittest

진짜 database.db를 건드리지 않도록 임시 폴더의 DB로 바꿔 놓고 앱을 띄운다.
"""

import re
import sqlite3
import tempfile
import threading
import unittest
from datetime import timedelta
from pathlib import Path

import database

FOLDER = tempfile.TemporaryDirectory()
DB_FILE = Path(FOLDER.name) / "test.db"
database.engine = database.make_engine(DB_FILE)
database.SessionLocal.configure(bind=database.engine)

from main import app  # noqa: E402  DB를 바꾼 뒤에 불러와야 한다
from models.booking import Booking, BookingStatus  # noqa: E402
from routers.app import router as protected  # noqa: E402
from routers.public import safe_next  # noqa: E402
from tests.client import Browser, Server  # noqa: E402

HOST, GUEST, OTHER = ("doye", "doye-pass-1"), ("haneul", "haneul-pass-1"), ("doyun", "doyun-pass-1")


def query(sql, *values):
    connection = sqlite3.connect(DB_FILE)
    try:
        result = connection.execute(sql, values).fetchall()
        connection.commit()
        return result
    finally:
        connection.close()


class ReserveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Server(app).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        database.engine.dispose()
        FOLDER.cleanup()

    def login(self, account):
        web = Browser(self.server.base)
        self.assertEqual(web.post("/login", login_id=account[0], password=account[1]).status, 303)
        return web

    def make_session(self, host, capacity=1, title="시험 클래스"):
        """새 클래스와 일정을 만들고 (클래스 번호, 일정 번호)를 돌려준다."""
        class_id = int(host.post("/app/classes/new", title=title, price="10000").location.rsplit("/", 1)[1])
        starts_at = (database.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
        self.assertEqual(host.post(f"/app/classes/{class_id}/sessions", starts_at=starts_at, capacity=str(capacity)).status, 303)
        return class_id, query("SELECT id FROM class_sessions WHERE class_id = ?", class_id)[0][0]

    def booking_of(self, session_id):
        return query("SELECT id, status FROM bookings WHERE session_id = ? ORDER BY id DESC", session_id)[0]

    # ---- 인증과 인가 ----

    def test_visitor_is_sent_to_login_from_every_protected_page(self):
        web = Browser(self.server.base)
        paths = {(method, re.sub(r"{\w+}", "1", route.path)) for route in protected.routes for method in route.methods}
        self.assertEqual(len(paths), 12)
        before = query("SELECT COUNT(*) FROM classes") + query("SELECT id, status FROM bookings")
        for method, path in paths:
            response = web.get(path) if method == "GET" else web.post(path)
            self.assertEqual((response.status, response.location.split("?")[0]), (303, "/login"), path)
        self.assertEqual(before, query("SELECT COUNT(*) FROM classes") + query("SELECT id, status FROM bookings"))

    def test_login_logout_changes_screen(self):
        web = Browser(self.server.base)
        page = web.get("/").text
        self.assertIn('href="/login"', page)
        self.assertNotIn("로그아웃", page)
        for account in (("doye", "wrong"), ("nobody", "wrong"), ("", ""), ("doye", "가" * 50)):
            failed = web.post("/login", login_id=account[0], password=account[1])
            self.assertEqual(failed.status, 401)
            self.assertIn("아이디나 비밀번호가 맞지 않습니다", failed.text)
        done = web.post("/login", login_id="doye", password="doye-pass-1", next="/app/classes")
        self.assertEqual((done.status, done.location), (303, "/app/classes"))
        page = web.get("/").text
        self.assertIn("한도예님 환영합니다", page)
        self.assertIn("로그아웃", page)
        self.assertEqual(web.post("/logout").location, "/")
        self.assertEqual(web.get("/app").status, 303)

    def test_forged_cookie_is_ignored(self):
        web = self.login(GUEST)
        for cookie in web.cookies:
            head, body = cookie.value[:4], cookie.value[4:]
            cookie.value = head[::-1] + body
        self.assertEqual(web.get("/app").status, 303)

    def test_next_never_leaves_the_site(self):
        for bad in ("https://evil.example", "//evil.example", "/\\evil", "/app/\\evil", "/login", "/apple", "", "/app/\n"):
            self.assertEqual(safe_next(bad), "/app", bad)
        self.assertEqual(safe_next("/app/classes/1"), "/app/classes/1")

    def test_signup_hashes_password(self):
        web = Browser(self.server.base)
        self.assertEqual(web.post("/signup", login_id="Newbie1", name="새회원", password="secret-pw-9").location, "/app")
        self.assertIn("새회원님 환영합니다", web.get("/app").text)
        stored = query("SELECT password_hash FROM users WHERE login_id = 'newbie1'")[0][0]
        self.assertTrue(stored.startswith("$2b$"))
        self.assertNotIn("secret-pw-9", stored)
        again = Browser(self.server.base).post("/signup", login_id="newbie1", name="다른이", password="secret-pw-9")
        self.assertEqual(again.status, 422)
        self.assertIn("이미 쓰고 있는 아이디입니다", again.text)
        bad = Browser(self.server.base).post("/signup", login_id="1x", name=" ", password="short")
        self.assertEqual(bad.text.count('class="error"'), 3)
        self.assertNotIn("short", bad.text)

    # ---- 예약 상태 변경 ----

    def test_full_flow(self):
        host, guest = self.login(HOST), self.login(GUEST)
        class_id, session_id = self.make_session(host, title="흐름 확인")
        self.assertEqual(guest.post(f"/app/sessions/{session_id}/book").status, 303)
        self.assertIn("예약 대기", guest.get(f"/app/classes/{class_id}").text)
        booking_id, status = self.booking_of(session_id)
        self.assertEqual(status, "pending")
        self.assertIn("김하늘", host.get(f"/app/classes/{class_id}").text)
        self.assertIn("확정 기다리는 예약 1건", host.get("/app").text)
        host.post(f"/app/bookings/{booking_id}/confirm")
        self.assertIn("예약 대기 → 예약 확정", host.get(f"/app/classes/{class_id}").text)
        self.assertEqual(self.booking_of(session_id)[1], "confirmed")
        self.assertIn("흐름 확인", guest.get("/app?status=confirmed").text)
        self.assertNotIn("흐름 확인", guest.get("/app?status=pending").text)
        guest.post(f"/app/bookings/{booking_id}/cancel")
        self.assertEqual(self.booking_of(session_id)[1], "cancelled")
        self.assertEqual(host.post(f"/app/bookings/{booking_id}/confirm").status, 409)  # 취소는 되돌릴 수 없다
        self.assertEqual(guest.post(f"/app/sessions/{session_id}/book").status, 303)  # 다시 예약은 된다

    def test_who_may_change(self):
        host, guest, other = self.login(HOST), self.login(GUEST), self.login(OTHER)
        class_id, session_id = self.make_session(host)
        self.assertEqual(host.post(f"/app/sessions/{session_id}/book").status, 409)  # 내 클래스
        guest.post(f"/app/sessions/{session_id}/book")
        self.assertEqual(guest.post(f"/app/sessions/{session_id}/book").status, 409)  # 중복
        self.assertEqual(other.post(f"/app/sessions/{session_id}/book").status, 409)  # 마감
        booking_id, _ = self.booking_of(session_id)
        self.assertEqual(guest.post(f"/app/bookings/{booking_id}/confirm").status, 403)
        self.assertEqual(other.post(f"/app/bookings/{booking_id}/cancel").status, 403)
        for path in ("edit", "delete", "sessions"):
            self.assertEqual(guest.post(f"/app/classes/{class_id}/{path}", title="탈취", price="1").status, 403)
        self.assertEqual(guest.get(f"/app/classes/{class_id}/edit").status, 403)
        self.assertNotIn("김하늘", other.get(f"/app/classes/{class_id}").text)  # 예약자 명단은 연 사람만 본다
        self.assertEqual(self.booking_of(session_id)[1], "pending")

    def test_last_seat_goes_to_one_person(self):
        """마지막 한 자리에 열 명이 동시에 예약해도 한 명만 성공한다."""
        _, session_id = self.make_session(self.login(HOST))
        webs = []
        for number in range(10):
            web = Browser(self.server.base)
            web.post("/signup", login_id=f"rush{number}", name="손님", password="rush-pass-1")
            webs.append(web)
        results, barrier = [], threading.Barrier(10)

        def rush(web):
            barrier.wait()
            results.append(web.post(f"/app/sessions/{session_id}/book").status)

        threads = [threading.Thread(target=rush, args=(web,)) for web in webs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), [303] + [409] * 9)
        self.assertEqual(query("SELECT COUNT(*) FROM bookings WHERE session_id = ?", session_id), [(1,)])

    def test_past_session_is_closed(self):
        host, guest = self.login(HOST), self.login(GUEST)
        _, session_id = self.make_session(host, capacity=2)
        guest.post(f"/app/sessions/{session_id}/book")
        booking_id, _ = self.booking_of(session_id)
        query("UPDATE class_sessions SET starts_at = '2020-01-01 10:00:00.000000' WHERE id = ?", session_id)
        self.assertEqual(self.login(OTHER).post(f"/app/sessions/{session_id}/book").status, 409)
        self.assertEqual(guest.post(f"/app/bookings/{booking_id}/cancel").status, 409)

    def test_price_change_keeps_booked_amount(self):
        host, guest = self.login(HOST), self.login(GUEST)
        class_id, session_id = self.make_session(host)
        guest.post(f"/app/sessions/{session_id}/book")
        host.post(f"/app/classes/{class_id}/edit", title="비싸진 클래스", price="99,000")
        self.assertEqual(query("SELECT amount FROM bookings WHERE session_id = ?", session_id), [(10000,)])

    def test_delete_policy(self):
        host, guest = self.login(HOST), self.login(GUEST)
        class_id, session_id = self.make_session(host)
        guest.post(f"/app/sessions/{session_id}/book")
        self.assertEqual(host.post(f"/app/classes/{class_id}/delete").status, 409)
        host.post(f"/app/bookings/{self.booking_of(session_id)[0]}/cancel")
        self.assertEqual(host.post(f"/app/classes/{class_id}/delete").status, 303)
        for table, column, value in (("classes", "id", class_id), ("class_sessions", "class_id", class_id), ("bookings", "session_id", session_id)):
            self.assertEqual(query(f"SELECT * FROM {table} WHERE {column} = ?", value), [])

    # ---- 입력과 오류 화면 ----

    def test_bad_input_and_missing_pages(self):
        host = self.login(HOST)
        class_id, _ = self.make_session(host)
        self.assertEqual(host.post("/app/classes/new", title="", price="x").status, 422)
        for starts_at in ("", "내일", "2020-01-01T10:00", "2999-01-01T10:00"):
            response = host.post(f"/app/classes/{class_id}/sessions", starts_at=starts_at, capacity="0")
            self.assertEqual(response.text.count('class="error"'), 2, starts_at)
        for path in ("/app/classes/9999", "/app/classes/abc", "/nothing"):
            response = host.get(path)
            self.assertEqual(response.status, 404)
            self.assertIn("한도예님 환영합니다", response.text)

    def test_status_rules(self):
        allowed = {("pending", "confirmed"), ("pending", "cancelled"), ("confirmed", "cancelled")}
        for before in BookingStatus:
            for after in BookingStatus:
                booking = Booking(status=before.value)
                self.assertEqual(booking.can_become(after), (before.value, after.value) in allowed)


if __name__ == "__main__":
    unittest.main()
