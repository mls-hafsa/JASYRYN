"""UI acceptance test on isolated demo. Use only a local disposable database."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import os, shutil
from urllib.parse import urlsplit

BASE = os.getenv("BASE_URL", "http://127.0.0.1:3000")
assert urlsplit(BASE).hostname in {"localhost", "127.0.0.1"}
SCREENS = os.getenv("SCREENS")
if SCREENS:
    Path(SCREENS).mkdir(parents=True, exist_ok=True)
errors=[]

def shot(p, key):
    p.evaluate("document.fonts.ready")
    p.evaluate("window.scrollTo(0,0)")
    p.wait_for_timeout(220)
    overflow=p.evaluate("document.documentElement.scrollWidth-innerWidth")
    if overflow>1: errors.append([key,overflow])
    if SCREENS and not key.startswith("tmp-"):
        p.screenshot(path=f"{SCREENS}/{key}.png", full_page=True, animations="disabled")

def button(p, label):
    if label in ("РУС","ҚАЗ"):return p.locator("button[lang="+("kk" if label=="ҚАЗ" else "ru")+"]")
    return p.get_by_role("button",name=label,exact=True)

def fill(p, values):
    for key,value in values.items():
        p.locator('textarea[name='+key+']').fill(value)

def make_page(browser,width=1366,height=820):
    p=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce",locale="ru-RU")
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.on("response", lambda res: errors.append([res.status,res.url.split('?')[0]]) if res.status>=400 else None)
    p.set_default_timeout(6500)
    state = p.request.get(BASE+"/api/state").json()
    assert state["demo"] and len(state["tasks"])>=4
    p.goto(BASE)
    p.locator(".hero").wait_for()
    return p

def run(b):
    p=make_page(b)
    shot(p,'home')
    p.locator('.homeList a[href="#catalog"]').click()
    p.locator('main.catalog').wait_for()
    shot(p,'catalog')
    p.locator('main a[href="#match/action"]').click()
    p.locator('main a[href="#match/profession"]').click()
    p.fill('[name=interest]', 'Учитель информатики')
    p.fill('[name=minutes]', '10')
    p.fill('[name=age]', '16')
    button(p, "Показать пробы").click()
    expect(p.locator('main a[href^="#task/"]').first).to_contain_text("Успеть до звонка")
    p.locator('a[href^="#task/"]').first.click()
    shot(p,'task')
    p.locator('a[href^="#workspace/"]').first.click()
    solution="Запускаю по одному ноутбуку каждые 30 секунд. Последний будет готов через 5 минут."
    fill(p,dict(solution=solution,reason="Пока запускается следующий ноутбук, предыдущий загружается самостоятельно.",check="На шесть запусков уходит три минуты. Ещё две минуты нужны последнему ноутбуку."))
    button(p,"ҚАЗ").click()
    expect(p.locator("html")).to_have_attribute("lang","kk")
    expect(p.locator('[name=solution]')).to_have_value(solution)
    shot(p,"workspace-kk")
    button(p,"РУС").click()
    button(p,"Самопроверка").click()
    expect(p.locator("form [role=status]")).to_contain_text("5:00")
    shot(p,'workspace')
    button(p,"Войти и отправить").click()
    shot(p,'login')
    button(p,"Войти как ученик").click()
    expect(p.locator('[name=solution]')).to_have_value(solution)
    with p.expect_response(lambda r: '/api/draft?' in r.url and r.status == 200):
        button(p, "Сохранить черновик").click()
    p.reload()
    expect(p.locator('[name=solution]')).to_have_value(solution)
    button(p,'Отправить решение').click()
    p.locator('main .history').first.wait_for()
    code=p.locator("input[readonly]").first.input_value()
    assert len(code)==24
    shot(p,'delivered')
    p.locator('.utilities a[href="#dashboard"]').click()
    expect(p.locator(".skills")).to_contain_text("Планирование времени")
    shot(p,'student')
    m=make_page(b)
    button(m,'Войти').click()
    m.locator("aside input").fill(code)
    button(m,'Войти как наставник').click()
    expect(m.get_by_test_id("review-criteria")).to_contain_text("Критерии проверки")
    button(m,'Начать проверку').click()
    m.locator('[name=strength]').wait_for()
    shot(m,'mentor')
    for i,decision in enumerate(["Запросить доработку","Отправить отзыв"]):
        if i==1:
            m.reload()
            button(m,'Начать проверку').click()
        fill(m,dict(strength="Техническая проверка поля 1",advice="Техническая проверка поля 2",next="Техническая проверка поля 3"))
        with m.expect_response(lambda r:'/api/review?' in r.url) as resp:
            button(m,decision).click()
        assert resp.value.status==200
        p.reload()
        if i==0: p.get_by_text("Посмотреть разбор",exact=True).first.click()
        expect(p.get_by_text("Техническая проверка поля 2",exact=True)).to_have_count(i+1)
        if i==0:
            button(p,"Улучшить ответ").click()
            fill(p,dict(solution=solution+" За четыре минуты будут готовы четыре. Для начала предлагаю работать по парам."))
            button(p,"Отправить новую версию").click()
            expect(p.locator('main .history')).to_have_count(2)
            shot(p,"comparison")
    expect(p.locator("main .history")).to_have_count(2)
    expect(p.locator("main .history").last).to_contain_text("Что я изменил")
    # A local Worker uses tab authentication, Django uses the context cookie.
    session = p.evaluate("sessionStorage.getItem('jy-public-session')")
    headers = {"X-Jasyryn-Session": session} if session else {}
    work = p.request.get(BASE + "/api/state", headers=headers).json()["works"][0]
    assert work["status"] == "done" and [v["review"]["decision"] for v in work["versions"]] == ["revise", "done"]
    p.reload()
    expect(p.locator("main .history")).to_have_count(2)
    p.locator(".compare summary").click()
    expect(p.locator(".changeRow")).to_have_count(1)
    expect(p.locator(".compare")).to_contain_text("За четыре минуты")
    shot(p, "changes")
    print('OK: guest, language, self-check, sign in, two browsers, two submissions, correction and re-entry.')
    for w,h in [(360,740),(390,844),(768,1024),(1024,768),(1280,800),(1440,900)]:
        page=make_page(b,w,h)
        for locale in ["ru","kk"]:
            if locale=="kk":
                button(page,"ҚАЗ").click()
                expect(page.locator('html')).to_have_attribute('lang','kk')
            for name,route in [('home','home'), ('catalog','catalog'), ('match','match/action'), ('register','register'), ('how','how')]:
                page.evaluate('(route)=>location.hash=route',route)
                page.locator('main.'+name).wait_for()
                shot(page,f"{w}-{name}-{locale}" if w in (360,1440) else f"tmp-{w}")
        page.close()
    print('OK: 6 sizes × 2 languages × 5 routes.')
    assert not errors, errors

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        try:
            run(browser)
        finally:
            browser.close()
