"""Real local Virtual Company browser journey; no production account or provider."""
# ruff: noqa: F811
import sqlite3
from uuid import uuid4

import pytest
from playwright.sync_api import expect

from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


@pytest.fixture(scope="module", autouse=True)
def enable_local_virtual_company():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("PLACEAI_LABS_LOCAL_TEST", "1")
        yield


def test_virtual_company_end_to_end(browser, local_server):
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    email = f"virtual-company-{uuid4().hex[:12]}@example.com"
    password = "Virtual company browser audit 2026!"
    created = context.request.post(
        BASE_URL + "/auth/signup",
        data={"email": email, "username": "vc-" + uuid4().hex[:12], "password": password},
    )
    assert created.status == 201, created.text()
    with sqlite3.connect(local_server) as db:
        db.execute(
            "UPDATE users SET email_verified=1, workspace_guide_pending=0 WHERE id=?",
            (created.json()["id"],),
        )
        db.commit()

    page = context.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1','declined')")
    page.goto(BASE_URL + "/sign-in?role=student", wait_until="domcontentloaded")
    form = page.locator("#role-login-form")
    form.locator("[name=email]").fill(email)
    form.locator("[name=password]").fill(password)
    form.locator("button[type=submit]").click()
    page.get_by_role(
        "dialog", name="Add an extra layer of protection", exact=True
    ).get_by_role("button", name="Skip for now").click()
    expect(page.locator("html")).to_have_attribute(
        "data-placeai-workspace-ready", "true", timeout=20000
    )

    nav = page.locator('#app-nav [data-view="virtual-company"]')
    expect(nav).to_be_visible()
    nav.click()
    expect(page.get_by_role("heading", name="Work the ticket, not a chatbot")).to_be_visible()
    expect(page.locator(".vc-simulation-badge").first).to_have_text("Simulation")
    expect(page.locator("[data-vc-empty]")).to_contain_text("PlaceAI Practice Company")
    expect(page.locator("[data-vc-empty]")).to_contain_text("Junior Software Engineer")
    expect(page.locator("[data-vc-empty]")).to_contain_text("not employment")

    page.get_by_role("button", name="Start simulation", exact=True).click()
    expect(page.locator("[data-vc-detail]")).to_contain_text("SIM-ENG-101")
    expect(page.locator(".vc-state-pill")).to_have_text("onboarding")
    expect(page.locator("[data-vc-detail]")).not_to_contain_text("Reported result")
    expect(page.locator("[data-vc-detail]")).not_to_contain_text("The discount was added")

    page.get_by_role("button", name="Begin ticket").click()
    expect(page.locator(".vc-state-pill")).to_have_text("reproducing")
    expect(page.locator("[data-vc-detail]")).to_contain_text("Reproduce the reported defect")
    expect(page.locator("[data-vc-detail]")).to_contain_text("130")
    expect(page.locator("[data-vc-detail]")).to_contain_text("110")

    page.get_by_role("button", name="Reproduce bug").click()
    expect(page.locator(".vc-state-pill")).to_have_text("implementing")
    editor = page.get_by_label("Simulation code editor")
    expect(editor).to_contain_text("final = total + discount")

    correct_source = (
        "def checkout(total):\n"
        "    discount = 10\n"
        "    final = total - discount\n"
        "    return final\n"
        "price = checkout(120)\n"
        "print(price)"
    )
    editor.fill(correct_source)
    page.get_by_role("button", name="Run code").click()
    expect(page.locator(".vc-test-result")).to_contain_text("Program output: 110")
    page.get_by_role("button", name="Save draft").click()
    expect(page.locator("[data-vc-status]")).to_have_text("Draft saved.")

    page.reload(wait_until="domcontentloaded")
    expect(page.locator("html")).to_have_attribute(
        "data-placeai-workspace-ready", "true", timeout=20000
    )
    page.locator('#app-nav [data-view="virtual-company"]').click()
    expect(page.locator(".vc-state-pill")).to_have_text("implementing")
    expect(page.get_by_label("Simulation code editor")).to_have_value(correct_source)

    page.get_by_role("button", name="Submit fix").click()
    expect(page.locator(".vc-state-pill")).to_have_text("review")
    expect(page.locator("[data-vc-status]")).to_contain_text(
        "Visible and hidden checkout tests passed"
    )
    expect(page.locator("[data-vc-detail]")).to_contain_text("Defend the root cause")
    expect(page.locator("[data-vc-detail]")).to_contain_text(
        "The discount was added instead of subtracted."
    )

    page.get_by_label("The program failed because it did not print a result.").check()
    page.get_by_role("button", name="Complete code review").click()
    expect(page.locator(".vc-state-pill")).to_have_text("review")
    expect(page.locator("[data-vc-status]")).to_contain_text(
        "does not match the defect"
    )

    page.get_by_label("The discount was added instead of subtracted.").check()
    page.get_by_role("button", name="Complete code review").click()
    expect(page.locator(".vc-state-pill")).to_have_text("completed")
    expect(page.locator("[data-vc-detail]")).to_contain_text("Ticket completed")
    expect(page.locator("[data-vc-detail]")).to_contain_text(
        "not employment history"
    )
    expect(page.locator("[data-vc-detail]")).to_contain_text("Tests passed")
    expect(page.locator("[data-vc-detail]")).to_contain_text("Root cause confirmed")

    for width in (768, 390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    context.close()
