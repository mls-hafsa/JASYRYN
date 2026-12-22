"""HTTP smoke test. Only for a disposable, local DEMO_MODE database. Python 3.10+."""
from http.cookiejar import CookieJar
import json
from secrets import token_hex
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.parse import urlsplit


class Browser:
    def __init__(self, base):
        self.jar = CookieJar()
        self.client = build_opener(HTTPCookieProcessor(self.jar))
        self.base = base
        assert self.call()["demo"] is True, "This test requires DEMO_MODE=True"

    def call(self, endpoint="state", expected=200, lang="ru", **data):
        request = Request(self.base + "/api/" + endpoint + "?lang=" + lang)
        if endpoint != "state":
            csrf = next(c.value for c in self.jar if c.name == "csrftoken")
            request.add_header("X-CSRFToken", csrf)
            request.add_header("Content-Type", "application/json")
            request.data = json.dumps(data).encode()
        try:
            response = self.client.open(request, timeout=10)
        except HTTPError as e:
            response = e
        assert response.status == expected, (endpoint, response.status, expected)
        assert "no-store" in response.headers["Cache-Control"]
        return json.load(response)


def run(base):
    assert urlsplit(base).hostname in ("127.0.0.1", "localhost", "::1")
    student, mentor, other = (Browser(base) for _ in range(3))
    start = student.call("demo", role="student")
    room = start["user"]["room"]
    task = next(t for t in start["tasks"] if t["slug"] == "bell")
    assert task["status"] == "open" and task["demo"]
    original = dict(taskId=task["id"], solution="Технический тест передачи",
                    reason="Проверка последовательности", check="Тест сохранения данных")
    assert mentor.call("demo", role="mentor", room=room)["works"] == []
    other.call("demo", role="mentor")
    student.call("draft", **original)
    assert not mentor.call()["works"]
    key = token_hex(16)
    for _ in range(2):
        work = student.call("submit", key=key, **original)["works"][0]
        assert len(work["versions"]) == 1
    assert mentor.call()["works"][0]["id"] == work["id"]
    assert not other.call()["works"]
    other.call("start-review", expected=403, workId=work["id"])
    for number, decision in enumerate(("revise", "done"), start=1):
        current = mentor.call("start-review", workId=work["id"])["works"][0]
        assert current["status"] == "reviewing"
        # Explicit technical markers only. No account of any real person is involved.
        mentor.call("review", workId=work["id"], number=number,
                    strength="Тест поля 1", advice="Тест поля 2", next="Тест поля 3", decision=decision)
        student.call("logout")
        restored = student.call("demo", lang="kk", role="student", room=room)
        after = restored["works"][0]
        assert after["status"] == decision and len(after["versions"]) == number
        assert after["versions"][-1]["review"]["advice"] == "Тест поля 2"
        if decision == "revise":
            original["solution"] = "Технический тест второй версии"
            student.call("submit", key=token_hex(16), baseNumber=1, **original)
    assert len(student.call()["works"]) == 1
    assert not student.call("logout-all")["user"]
    print("OK: private draft, delivery, replay, isolated queue, two versions, review, re-entry and RU/KK.")


if __name__ == "__main__":
    run(sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:3000")
