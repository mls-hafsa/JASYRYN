"""Run ONLY on an isolated local demo instance with a disposable admin.
Creates clearly marked test records. Does not call external services.
"""
from datetime import datetime, timedelta, timezone
import os
import secrets
from playwright.sync_api import sync_playwright,expect
import shutil
from browser_demo import make_page, button, errors, shot, fill, BASE

tag=''.join(secrets.choice('abcdefghkmnopqr') for _ in range(10))
password=secrets.token_urlsafe(20)
title="Тест "+tag+" · Расписание встреч"
def enter(p,name,role):
    p.goto(BASE+"/#register"+("/mentor" if role=="mentor" else ""))
    if role=="mentor":
        p.locator('input[name=name]').fill('Тестовый специалист')
    p.locator('input[name=email]').fill(name)
    p.locator('input[name=password]').fill(password)
    button(p,'Зарегистрироваться').click()
    p.wait_for_url("**/#"+('mentor' if role=="mentor" else 'dashboard'))

def submit(p,action,operate):
    with p.expect_response(lambda r:'/api/'+action+'?' in r.url) as result:
        operate()
    res=result.value
    assert res.status==200,(res.status,action)
    return res.json()

def moderate(admin,model,pk):
    admin.goto(BASE+'/admin/core/'+model+'/'+str(pk)+'/change/')
    if model=='task':
        admin.check('#id_approved')
    else:
        admin.select_option('#id_status','verified')
    admin.fill('#id_reason','Изолированный автотест, вымышленная запись.')
    admin.click('input[name=_save]')
    admin.wait_for_url('**/admin/core/'+model+'/')

def run(b):
    m=make_page(b)
    enter(m,'qa-mentor-'+tag+'@example.invalid','mentor')
    m.locator('header a[href="#org"]').first.click()
    m.locator('input[name=name]').first.fill("Учебный стенд")
    m.locator('textarea[name=basis]').first.fill("Сценарий для технической проверки без партнёров.")
    org=submit(m,'org',button(m,'Подать заявку').click)['orgs'][0]
    assert org['status']=='pending'
    m.locator('a[href="#build"]').click()
    m.fill('[name=context]',"В учебном расписании две группы запросили аудиторию на одно время.")
    m.fill('[name=decision]',"Как согласовать время двух групп с учётом перерыва?")
    m.fill('[name=skill]',"Планирование")
    m.select_option('[name=action]',label="Спланировать")
    if m.locator(".toast").is_visible(): m.locator(".toast").click()
    shot(m,"builder")
    submit(m,'generate',button(m,'Собрать заготовку').click)
    m.fill('[name=profession]',"Координатор")
    shot(m,"editor")
    m.fill('[name=title]',title)
    with m.expect_response(lambda r:'/api/task?' in r.url) as res:
        button(m,'Сохранить черновик').click()
    assert res.value.status==200,res.value.text()[:180]
    task=next(t for t in res.value.json()['tasks'] if t['title']==title)
    m.wait_for_url("**/#org")
    if m.locator(".toast").is_visible(): m.locator(".toast").click()
    shot(m,"organization")
    guest=make_page(b)
    viewer=b.new_context().request
    def live():
        return any(t['id']==task['id'] for t in viewer.get(BASE+'/api/state').json()['tasks'])
    assert not live()
    a=make_page(b)
    a.goto(BASE+'/admin/')
    a.fill('#id_username',os.environ['TEST_ADMIN'])
    a.fill('#id_password',os.environ['TEST_ADMIN_PASSWORD'])
    a.click('input[type=submit]')
    a.wait_for_url(BASE+"/admin/")
    moderate(a,'organization',org['id'])
    assert not live()
    moderate(a,'task',task['id'])
    assert not live()
    m.reload()
    m.fill('input[name=capacity]',"1")
    now=datetime.now(timezone(timedelta(hours=5)))
    for k,h in (("deadline",2),("replyBy",3)):
        m.fill('input[name='+k+']',(now+timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M"))
    submit(m,'accept',button(m,'Принять задание').click)
    assert live()
    mail='qa-student-'+tag+'@example.invalid'
    enter(guest,mail,'student')
    guest.goto(BASE+'/#task/'+str(task['id']))
    guest.locator('a[href^="#workspace/"]').click()
    fill(guest,dict(solution="Технический тест доставки",reason="Технический тест обоснования",check="Технический тест проверки"))
    submit(guest,'submit',button(guest,'Отправить решение').click)
    assert not live()
    m.locator('header a[href="#mentor"]').first.click()
    m.reload()
    assert mail not in m.locator('body').inner_text()
    button(m,'Начать проверку').click()
    fill(m,dict(strength="Тест поля один",advice="Тест поля два",next="Тест поля три"))
    submit(m,'review',button(m,'Отправить отзыв').click)
    guest.goto(BASE+"/#settings")
    guest.locator("main.settings").wait_for()
    submit(guest,'logout',guest.locator('main').get_by_role('button',name='Выйти',exact=True).click)
    guest.goto(BASE+'/#login')
    guest.fill('[name=email]',mail)
    guest.fill('[name=password]',password)
    submit(guest,'login',guest.locator('form button.primary').click)
    guest.get_by_text("Посмотреть разбор",exact=True).first.click()
    expect(guest.get_by_text("Тест поля два",exact=True)).to_be_visible()
    m.goto(BASE + "/#org")
    m.reload()
    expect(m.get_by_test_id("org-insights")).to_be_visible()
    org_state = m.request.get(BASE + "/api/state").json()["orgs"][0]
    assert org_state["insights"] == dict(participants=1, submitted=1, completed=1,
                                        reviews=1, revised=0, oldestWaitMinutes=None)
    shot(m, "insights")
    assert not errors,errors
    print("OK: separate admin, organization, constructor, consent, limit, registered pupil, assigned mentor, re-entry.")

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        try:
            run(browser)
        finally:
            browser.close()
