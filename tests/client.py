"""추가 라이브러리 없이 진짜 서버를 띄워 HTTP로 시험하는 도구."""

import http.cookiejar
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import uvicorn


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """303을 따라가지 않고 그대로 보여 준다."""

    def redirect_request(self, *args):
        return None


class Response:
    def __init__(self, raw):
        self.status = raw.status if hasattr(raw, "status") else raw.code
        self.location = raw.headers.get("location")
        self.text = raw.read().decode()


class Browser:
    """쿠키를 기억하는 작은 브라우저."""

    def __init__(self, base):
        self.base = base
        self.cookies = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPCookieProcessor(self.cookies))

    def get(self, path):
        return self._send(path, None)

    def post(self, path, **form):
        return self._send(path, urllib.parse.urlencode(form).encode())

    def _send(self, path, data):
        try:
            return Response(self._opener.open(self.base + urllib.parse.quote(path, safe="/?=&%"), data))
        except urllib.error.HTTPError as error:
            return Response(error)


class Server:
    """빈 포트에 앱을 띄운다."""

    def __init__(self, app):
        self._socket = socket.socket()
        self._socket.bind(("127.0.0.1", 0))
        self.base = f"http://127.0.0.1:{self._socket.getsockname()[1]}"
        self._server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        self._thread = threading.Thread(target=self._server.run, args=([self._socket],), daemon=True)

    def start(self):
        self._thread.start()
        while not self._server.started:
            time.sleep(0.01)
        return self

    def stop(self):
        self._server.should_exit = True
        self._thread.join()
