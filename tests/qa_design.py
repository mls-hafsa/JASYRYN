"""Local demo only. Check both builds, real categories and both display languages."""
from pathlib import Path
import os
import secrets
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from qa_network import BASE, CHROMIUM, button, check_layout, watch

WIDTHS = [360, 390, 768, 1024, 1280, 1440]


def inspect(page, name):
    for language in ["ru", "kk"]:
        page.locator(f'button[lang={language}]').click()
        expect(page.locator("html")).to_have_attribute("lang", language)
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 840})
            check_layout(page)
            if os.getenv("SCREENS") and width in (360, 1440):
                assert not page.locator(".demo details[open]").count()
                page.screenshot(path=Path(os.environ["SCREENS"]) / f"{width}-{name}-{language}.png",
                                animations="disabled", full_page=True)
    page.locator("button[lang=ru]").click()
    expect(page.locator("html")).to_have_attribute("lang", "ru")
    print("OK", name, "RU/KK × 6 widths")


def run(browser):
    assert urlsplit(BASE).hostname in {"localhost", "127.0.0.1", "::1"}
    ctx = browser.new_context(reduced_motion="reduce")
    errors = watch(ctx)
    state = ctx.request.get(BASE + "/api/state").json()
    assert state["demo"] and not state["user"]
    p = ctx.new_page()
    p.set_default_timeout(9000)
    p.goto(BASE)
    expect(p.locator(".heroArt")).to_have_attribute("src", "/flight.svg")
    expect(p.locator(".pathways a")).to_have_count(3)
    p.locator('.homeList a[href="#catalog"]').click()
    cards = p.locator(".listing")
    initial = len([t for t in state["tasks"] if t["status"] == "open"])
    expect(cards).to_have_count(initial)
    button(p, "Технологии").click()
    expect(cards).to_have_count(3)
    p.set_viewport_size({"width": 360, "height": 740})
    expect(p.locator(".categoryPicker")).to_have_value("tech")
    p.locator(".categoryPicker").select_option("nature")
    expect(cards).to_have_count(2)
    p.get_by_role("searchbox").fill("тілші")
    expect(cards).to_have_count(0)
    inspect(p, "no-results")
    button(p, "Сбросить фильтры").click()
    expect(cards).to_have_count(initial)
    cards.first.click()
    inspect(p, "task")
    p.locator('a[href^="#workspace/"]').click()
    for count, key in enumerate(["solution", "reason", "check"], 1):
        p.fill(f"textarea[name={key}]", "Тест поля " + key)
        expect(p.locator(".writing progress")).to_have_attribute("value", str(count))
    inspect(p, "editor-fields")
    button(p, "Войти и отправить").click()
    inspect(p, "login")
    public = p.locator('main a[href="#register"]').count() == 0
    button(p, "Войти как ученик").click()
    expect(p.locator("form small[aria-live]")).to_contain_text("сохранён")
    button(p, "Отправить решение").click()
    p.locator(".history").first.wait_for()
    p.locator('.utilities a[href="#dashboard"]').click()
    inspect(p, "student")
    button(p, "Войти как демонаставник").click()
    button(p, "Начать проверку").click()
    p.locator("textarea[name=strength]").wait_for()
    inspect(p, "mentor")
    p.locator('header a[href="#settings"].settings').click()
    inspect(p, "settings")
    assert not errors, errors
    ctx.close()

    p = browser.new_page(reduced_motion="reduce")
    errors = watch(p.context)
    p.goto(BASE)
    p.locator('.pathways a').last.click()
    if public:
        p.wait_for_url("**/#how/organization")
        expect(p.locator(".notice")).to_contain_text("полной версии")
        expect(p.locator('main a[href="#login"]')).to_be_visible()
    else:
        p.wait_for_url("**/#register/organization")
        p.fill("input[name=name]", "Учебный специалист")
        p.fill("input[name=email]", secrets.token_hex(8) + "@example.invalid")
        p.fill("input[name=password]", secrets.token_urlsafe(22))
        button(p, "Зарегистрироваться").click()
        p.wait_for_url("**/#org/apply")
        expect(p.locator(".tabs button").last).to_have_attribute("aria-pressed", "true")
        inspect(p, "org-application")
        p.fill("input[name=name]", "Тестовая организация")
        p.fill("textarea[name=basis]", "Изолированная проверка. Вымышленные сведения.")
        button(p, "Подать заявку").click()
        expect(p.locator(".orgStatus")).to_contain_text("Тестовая организация")
        p.locator('a[href="#build"]').click()
        inspect(p, "builder")
    assert not errors, errors
    p.context.close()
    print("OK role paths and demo boundary")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROMIUM)
        try:
            run(browser)
        finally:
            browser.close()
