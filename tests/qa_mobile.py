"""Keyboard journey on a touch viewport. Cold-load timings use Chromium, not a device."""
from statistics import median
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from qa_network import BASE, CHROMIUM, MOBILE, button, check_layout, watch


def focus_next(p, target, max_tabs=15):
    for _ in range(max_tabs):
        p.keyboard.press("Tab")
        if target.evaluate("el => el === document.activeElement"):
            assert target.evaluate("""el => {
              const style = getComputedStyle(el)
              return style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0
            }""")
            return
    raise AssertionError("Target unreachable from keyboard")


def keyboard(context):
    p = context.new_page()
    p.set_default_timeout(7000)
    p.goto(BASE)
    p.locator(".hero").wait_for()
    menu = button(p, "Меню")
    focus_next(p, menu)
    p.keyboard.press("Enter")
    expect(p.locator('nav [href="#home"]')).to_be_focused()
    p.keyboard.press("Escape")
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded", "false")
    p.keyboard.press("Space")
    expect(p.locator('nav [href="#home"]')).to_be_focused()
    focus_next(p, p.locator('nav [href="#catalog"]'), 1)
    p.keyboard.press("Enter")
    p.locator("main.catalog").wait_for()
    expect(menu).to_have_attribute("aria-expanded", "false")
    focus_next(p, p.locator('main a[href^="#task/"]').first)
    p.keyboard.press("Enter")
    p.locator("main.task").wait_for()
    check_layout(p)
    focus_next(p, p.locator('main a[href^="#workspace/"]').first)
    p.keyboard.press("Enter")
    p.locator("main.workspace").wait_for()
    for key in ("solution", "reason", "check"):
        target = p.locator(f"textarea[name={key}]")
        focus_next(p, target)
        p.keyboard.type("Keyboard test " + key)
    focus_next(p, button(p, "Самопроверка"), 1)
    p.keyboard.press("Enter")
    expect(p.locator("form [role=status]")).to_be_visible()
    check_layout(p)
    print("OK keyboard: mobile menu, Escape, catalog, task, three fields, self-check")
    p.close()


def timing(browser, slow):
    context = browser.new_context(**MOBILE)
    errors = watch(context)
    p = context.new_page()
    if slow:
        cdp = context.new_cdp_session(p)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 150, "downloadThroughput": 125000,
            "uploadThroughput": 32000, "connectionType": "cellular3g",
        })
    p.add_init_script("""new MutationObserver((records, observer) => {
      if (document.querySelector('.hero a.btn')) {
        observer.disconnect()
        window.ctaTime = performance.now()
      }
    }).observe(document, {subtree:true, childList:true})""")
    p.goto(BASE, wait_until="domcontentloaded")
    # Poll via locators, so this check works with the Worker's strict script-src policy.
    p.locator(".hero a.btn").first.wait_for()
    hero = p.locator(".heroArt")
    hero.wait_for()
    hero.evaluate("img => img.decode()")
    assert hero.evaluate("img => img.complete && img.naturalWidth > 0")
    check_layout(p)
    data = p.evaluate("""() => {
        const entries = performance.getEntriesByType('resource')
        const img = entries.find(e => e.name === document.querySelector('.heroArt').currentSrc)
        return [window.ctaTime, img.responseEnd]
    }""")
    assert not errors, errors
    context.close()
    assert all(value > 0 for value in data), data
    return [round(v) for v in data]


def run(browser):
    assert urlsplit(BASE).hostname in {"localhost", "127.0.0.1", "::1"}
    ctx = browser.new_context(**MOBILE)
    errors = watch(ctx)
    assert ctx.request.get(BASE + "/api/state").json()["demo"]
    keyboard(ctx)
    assert not errors, errors
    ctx.close()
    print("Chromium", browser.version)
    for slow in (False, True):
        data = [timing(browser, slow) for i in range(3)]
        print("Throttled" if slow else "Local", "CTA in DOM and hero response in ms:",
              data, "medians:", [median(group) for group in zip(*data)])


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROMIUM)
        try:
            run(browser)
        finally:
            browser.close()
