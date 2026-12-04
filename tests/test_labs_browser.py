"""Real local browser and backend; no provider or production account."""
# ruff: noqa: F811
import sqlite3
from uuid import uuid4
import pytest
from playwright.sync_api import expect
from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


@pytest.fixture(scope="module", autouse=True)
def enable_local_labs():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("PLACEAI_LABS_LOCAL_TEST", "1")
        yield


def test_labs_learning_to_project(browser, local_server):
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    email = f"lab-{uuid4().hex[:12]}@example.com"
    password = "Browser audit unique credential 2026!"
    result = context.request.post(BASE_URL+"/auth/signup", data={
        "email": email, "username": "lab-"+uuid4().hex[:12], "password": password})
    assert result.status == 201, result.text()
    with sqlite3.connect(local_server) as db:
        db.execute("UPDATE users SET email_verified=1, workspace_guide_pending=0 WHERE id=?", (result.json()["id"],))
        db.commit()
    page = context.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1','declined')")
    page.goto(BASE_URL+"/sign-in?role=student", wait_until="domcontentloaded")
    form=page.locator("#role-login-form")
    form.locator("[name=email]").fill(email)
    form.locator("[name=password]").fill(password)
    form.locator("button[type=submit]").click()
    page.get_by_role("dialog", name="Add an extra layer of protection", exact=True).get_by_role("button",name="Skip for now").click()
    expect(page.locator("html")).to_have_attribute("data-placeai-workspace-ready", "true", timeout=20000)
    # A newly registered student's guide can be dismissed via its own controls.
    page.locator('#app-nav [data-view="coding-lab"]').click()
    expect(page.locator("[data-lab-title]")).to_have_text("Variables and expressions")
    expect(page.locator('[data-lab-mode="example"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator('[data-lab-action="submit"]')).to_be_hidden()
    expect(page.locator('[data-lab-action="hint"]')).to_be_hidden()
    page.locator("[data-lab-prediction]").fill("15")
    page.locator('[data-lab-action="predict"]').click()
    expect(page.locator("[data-lab-status]")).to_contain_text("Correct.")
    page.locator('[data-lab-action="run"]').click()
    expect(page.locator("[data-lab-final]")).to_have_text("15")
    page.locator('[data-lab-action="next"]').click()
    expect(page.locator("[data-lab-step]")).to_contain_text("Step 2")
    page.locator('[data-lab-mode="debug"]').click()
    expect(page.locator('[data-lab-mode="debug"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator('[data-lab-action="hint"]')).to_be_visible()
    expect(page.locator('[data-lab-action="submit"]')).to_be_hidden()
    expect(page.locator("[data-lab-predict-block]")).to_be_hidden()
    page.locator('[data-lab-mode="practice"]').click()
    expect(page.locator('[data-lab-mode="practice"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("[data-lab-predict-block]")).to_be_hidden()
    expect(page.locator('[data-lab-action="submit"]')).to_be_visible()
    page.locator('[data-lab-action="hint"]').click()
    expect(page.locator("[data-lab-status]")).to_contain_text("Hint 1/5")
    page.locator("[data-lab-code]").fill("price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)")
    page.locator('[data-lab-action="submit"]').click()
    expect(page.locator("[data-lab-status]")).to_contain_text("passed")
    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.set_viewport_size({"width":1440,"height":1000})
    page.locator("[data-lab-lesson]").select_option("python.functions.v1")
    expect(page.locator("[data-lab-title]")).to_have_text("Functions and parameters")
    page.locator('[data-lab-action="run"]').click()
    expect(page.locator("[data-lab-final]")).to_have_text("12")
    page.locator('[data-lab-action="next"]').click()
    expect(page.locator("[data-lab-stack]")).to_contain_text("double(number=6)")
    page.locator('#app-nav [data-view="builder-lab"]').click()
    create=page.locator("[data-builder-create]")
    create.locator('[name="title"]').fill("Campus expense tracker")
    create.locator('[name="problem"]').fill("Track total spending for a campus activity.")
    create.locator("button").click()
    expect(page.locator("[data-project-title]")).to_have_text("Campus expense tracker")
    task=page.locator("[data-builder-task]")
    task.locator('[name="title"]').fill("Calculate total")
    task.locator('[name="concept"]').select_option("python.loops.v1")
    task.locator("button").click()
    page.get_by_role("button",name="Learn: Loops and running totals").click()
    expect(page.locator("[data-lab-title]")).to_have_text("Loops and running totals")
    page.locator("[data-lab-return]").click()
    expect(page.locator("[data-project-title]")).to_have_text("Campus expense tracker")
    page.get_by_label("Calculate total").check()
    expect(page.get_by_label("Calculate total")).to_be_checked()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-placeai-workspace-ready", "true", timeout=20000)
    page.set_viewport_size({"width":1440,"height":1000})
    page.locator('#app-nav [data-view="coding-lab"]').click()
    expect(page.locator("[data-lab-progress]")).to_contain_text("1/1 unique challenges passed")
    context.close()
