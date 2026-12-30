"""Проверка локального демо. Требует playwright и Chromium."""

import os

from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH"), args=["--disable-gpu"]
    )
    page = browser.new_page(viewport={"width": 1280, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8000")
    expect(page.locator("#result")).to_contain_text("100%")
    page.locator("#saved button").click()
    expect(page.locator("#record")).to_contain_text("95%")
    page.fill("#right", "с л а з ы")
    page.select_option("#method", "stress-v2")
    page.click("#calc button")
    expect(page.locator("#result")).to_contain_text("50%")
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path="docs/rhymes.png", full_page=True)
    page.click("#moderate")
    page.fill("#token", "wrong")
    page.click("#access button")
    expect(page.locator("#items")).to_contain_text("Доступ запрещён")
    page.fill("#token", "demo-local-only")
    page.click("#access button")
    expect(page.locator(".row")).to_have_count(3)
    page.locator(".row").first.click()
    expect(page.locator("#choice")).to_contain_text("rhyme_disagreement")
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path="docs/moderation.png", full_page=True)
    page.check("#active")
    expect(page.locator(".row")).to_have_count(2)
    page.set_viewport_size({"width": 375, "height": 812})
    for tab in ["moderate", "analyze"]:
        page.click("#" + tab)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#moderate")
    page.click("#logout")
    expect(page.locator(".row")).to_have_count(0)
    assert not errors, errors
    browser.close()
    print("Chromium OK")
