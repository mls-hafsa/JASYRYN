"""Network loss, guest and student drafts, duplicate protection and shared-device logout."""
import os
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.getenv("BASE_URL", "http://127.0.0.1:3000").rstrip("/")
CHROMIUM = os.getenv("CHROMIUM") or shutil.which("chromium")
MOBILE = dict(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True,
              reduced_motion="reduce", locale="ru-RU")


def button(p, text):
    return p.get_by_role("button", name=text, exact=True)


def watch(context):
    errors = []
    context.on("weberror", lambda e: errors.append(str(e.error)))
    context.on("response", lambda r: errors.append((r.status, urlsplit(r.url).path)) if r.status >= 400 else None)

    def console(m):
        # Chromium logs our intentional network disconnects as resource errors.
        if m.type == "error" and not m.text.startswith("Failed to load resource: net::ERR_"):
            errors.append(m.text[:120])
    context.on("console", console)
    return errors


def check_layout(p):
    p.evaluate("document.fonts.ready")
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), p.url


def run(browser):
    assert urlsplit(BASE).hostname in {"localhost", "127.0.0.1", "::1"}
    ctx = browser.new_context(**MOBILE)
    errors = watch(ctx)
    state = ctx.request.get(BASE + "/api/state").json()
    assert state["demo"] and not state["user"]
    task = next(t for t in state["tasks"] if t["slug"] == "bell" and t["demo"])
    workspace = BASE + "/#workspace/" + str(task["id"])
    p = ctx.new_page()
    p.set_default_timeout(6500)
    p.goto(workspace)
    fields = dict(solution="Технический тест решения", reason="Проверка <em>сохранения</em> поля",
                  check="Техническая проверка после сбоя")
    solution = p.locator("textarea[name=solution]")
    for key, text in fields.items():
        p.locator(f"textarea[name={key}]").fill(text)
    ctx.set_offline(True)
    button(p, "ҚАЗ").click()
    expect(p.locator(".toast")).to_contain_text("Серверге қосылу")
    expect(p.locator("html")).to_have_attribute("lang", "ru")
    button(p, "Самопроверка").click()
    expect(p.get_by_role("alert")).to_contain_text("Нет связи")
    expect(solution).to_have_value(fields["solution"])
    ctx.set_offline(False)
    button(p, "ҚАЗ").click()
    expect(p.locator("html")).to_have_attribute("lang", "kk")
    expect(p.get_by_role("alert")).to_have_count(0)
    check_layout(p)
    p.reload()
    for key, text in fields.items():
        expect(p.locator(f"textarea[name={key}]")).to_have_value(text)
    button(p, "РУС").click()
    button(p, "Войти и отправить").click()
    p.locator('main a[href="#register"]').click()
    p.locator('main a[href="#login"]').click()
    button(p, "Войти как ученик").click()
    expect(solution).to_have_value(fields["solution"])
    status = p.locator("form small[aria-live]")
    expect(status).to_contain_text("сохранён")
    print("OK guest: offline self-check, failed and recovered RU/KK, reload, registration screen and demo login")

    fields["solution"] += " после отключения"
    ctx.set_offline(True)
    solution.fill(fields["solution"])
    error = p.get_by_role("alert")
    expect(error).to_contain_text("Нет связи")
    with p.expect_event("requestfailed", predicate=lambda request: "/api/submit?" in request.url):
        button(p, "Отправить решение").click()
    expect(error).to_contain_text("Нет связи")
    expect(solution).to_have_value(fields["solution"])
    check_layout(p)
    ctx.set_offline(False)
    button(p, "Сохранить черновик").click()
    expect(status).to_contain_text("сохранён")
    expect(error).to_have_count(0)
    p.reload()
    for key, text in fields.items():
        expect(p.locator(f"textarea[name={key}]")).to_have_value(text)
    print("OK student: offline autosave and submit, explicit save after reconnection, server draft restored")

    # The server commits a submission but the browser never gets that response.
    responses = []
    def drop_reply(route):
        response = route.fetch()
        responses.append(response.status)
        route.abort("connectionreset")
    p.route("**/api/submit?*", drop_reply, times=1)
    button(p, "Отправить решение").click()
    expect(error).to_contain_text("Нет связи")
    assert responses == [200]
    expect(solution).to_have_value(fields["solution"])
    button(p, "Отправить решение").click()
    expect(p.locator(".history")).to_have_count(1)
    works = ctx.request.get(BASE + "/api/state").json()["works"]
    assert len(works) == len(works[0]["versions"]) == 1
    assert works[0]["versions"][0]["solution"] == fields["solution"]
    print("OK server accepted submission, reply lost, exact retry, one version")

    other = ctx.new_page()
    other.goto(workspace)
    expect(other.locator(".history")).to_contain_text(fields["solution"])
    expect(other.locator(".history")).to_contain_text(fields["reason"])
    expect(other.locator(".history em")).to_have_count(0)
    print("OK saved user markup is rendered as plain text after reload")
    other.locator("details summary").click()
    code = other.locator("input[readonly]").input_value()
    assert len(code) == 24
    check_layout(other)
    button(p, "Меню").click()
    button(p, "Выйти").click()
    for page in (p, other):
        expect(page.locator("main.home")).to_be_visible()
        expect(button(page, "Войти")).to_be_visible()
        page.goto(workspace)
        expect(page.locator("textarea[name=solution]")).to_have_value("")
        assert page.evaluate("""([answer,code]) => {
          const s = document.body.innerHTML + JSON.stringify(localStorage) + JSON.stringify(sessionStorage);
          return !s.includes(answer) && !s.includes(code)
        }""", [fields["solution"], code])
    state = ctx.request.get(BASE + "/api/state").json()
    assert not state["user"] and not state["works"]
    assert not errors, errors
    print("OK two-tab logout: no old answer, room code or session. No unexpected JS or HTTP errors.")
    ctx.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROMIUM)
        try:
            run(browser)
        finally:
            browser.close()
