"""Race a real local match response against an edit, then check fresh profiles."""
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from qa_network import BASE, CHROMIUM, MOBILE, button, check_layout


def run(browser):
    assert urlsplit(BASE).hostname in {"localhost", "127.0.0.1"}
    for options in (MOBILE, {"viewport": {"width": 1280, "height": 800}}):
        p = browser.new_page(**options)
        p.goto(BASE + "/#match/profession")
        field = p.locator('[name=interest]')
        field.fill("Юрист")
        delayed = []
        p.route("**/api/match?*", lambda route: delayed.append(route), times=1)
        submit = button(p, "Показать пробы")
        with p.expect_request("**/api/match?*"):
            submit.click()
        field.fill("Переводчик")
        route = delayed.pop()
        route.fulfill(response=route.fetch())
        expect(submit).to_be_enabled()
        panel = p.locator("main [aria-live=polite]")
        expect(panel).to_contain_text("С чего начать?")
        for query, title in [("Переводчик", "Смысл в одной фразе"),
                             ("заңгер", "Что случилось с фонарём?"),
                             ("деректер", "Где прибавилось читателей?")]:
            field.fill(query)
            submit.click()
            expect(panel.locator('a[href^="#task/"]').first).to_contain_text(title)
            check_layout(p)
        p.locator('[name=age]').fill("13")
        submit.click()
        expect(panel).to_contain_text("Для твоего возраста")
        p.locator('[name=age]').fill("16")
        field.fill("Бэкенд әзірлеуші")
        minutes = p.locator('[name=minutes]')
        minutes.fill("15")
        p.locator('a[href="#match/action"]').first.click()
        expect(minutes).to_have_value("15")
        p.locator('a[href="#match/profession"]').first.click()
        expect(field).to_have_value("Бэкенд әзірлеуші")
        submit.click()
        button(p, "У меня есть 20 мин").click()
        expect(minutes).to_have_value("20")
        expect(panel.locator(".listing").first).to_contain_text("Заявка пришла дважды")
        check_layout(p)
        p.locator('.results a[href="#catalog"]').click()
        search = p.get_by_role("searchbox")
        search.fill("тілші")
        expect(p.locator(".listing")).to_have_count(1)
        expect(p.locator(".listing")).to_contain_text("Журналист")
        p.get_by_label("Время", exact=True).select_option("10")
        expect(p.locator(".empty")).to_contain_text("Совпадений нет")
        button(p, "Сбросить фильтры").click()
        expect(search).to_have_value("")
        p.get_by_label("Профессия", exact=True).select_option(label="Инженер-конструктор")
        expect(p.locator(".listing")).to_have_count(1)
        check_layout(p)
        p.context.close()
    print("OK: stale response, profiles, age, time adjustment, bilingual search, filter reset, mobile and desktop")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROMIUM)
        try:
            run(browser)
        finally:
            browser.close()
