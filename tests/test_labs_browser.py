"""Real local browser and backend; no provider or production account."""
# ruff: noqa: F811
import sqlite3
from datetime import date
from uuid import uuid4
import pytest
from playwright.sync_api import expect
from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def assert_no_horizontal_overflow(page):
    result = page.evaluate("""() => {
      const viewport = innerWidth;
      const documentWidth = document.documentElement.scrollWidth;
      const offenders = [...document.querySelectorAll('body *')].map(el => {
        const rect = el.getBoundingClientRect();
        return {
          tag: el.tagName,
          cls: typeof el.className === 'string' ? el.className : '',
          marker: [...el.attributes]
            .filter(a => a.name.startsWith('data-builder') || a.name.startsWith('data-lab'))
            .map(a => a.name + '=' + a.value).join(' '),
          left: Math.round(rect.left),
          right: Math.round(rect.right),
          width: Math.round(rect.width),
          scrollWidth: el.scrollWidth,
          clientWidth: el.clientWidth,
        };
      }).filter(item =>
        item.right > viewport + 1 ||
        item.left < -1 ||
        item.scrollWidth > item.clientWidth + 1
      ).sort((a,b) =>
        Math.max(b.right-viewport,b.scrollWidth-b.clientWidth) -
        Math.max(a.right-viewport,a.scrollWidth-a.clientWidth)
      ).slice(0, 12);
      return {viewport, documentWidth, offenders};
    }""")
    assert result["documentWidth"] <= result["viewport"] + 1, result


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
    anonymous_company = context.request.get(BASE_URL+"/virtual-company/status")
    assert anonymous_company.status == 401
    assert "no-store" in anonymous_company.headers.get("cache-control", "").lower()
    anonymous_passport = context.request.get(BASE_URL+"/skill-passport/status")
    assert anonymous_passport.status == 401
    assert "no-store" in anonymous_passport.headers.get("cache-control", "").lower()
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

    verify = page.locator('[data-lab-action="verify-start"]')
    expect(page.locator("[data-lab-verification]")).to_be_visible()
    expect(verify).to_be_enabled()
    verify.click()
    expect(page.locator("[data-lab-assessment]")).to_be_visible()
    expect(page.locator("[data-lab-assessment-policy]")).to_contain_text("external tools")
    expect(page.locator(".lab-mode-switcher")).to_be_hidden()
    expect(page.locator('[data-lab-action="hint"]')).to_be_hidden()
    expect(page.locator('[data-lab-action="predict"]')).to_be_hidden()
    expect(page.locator('[data-lab-action="submit"]')).to_be_hidden()
    expect(page.locator('[data-lab-action="assessment-submit"]')).to_be_visible()

    page.locator('[data-lab-action="verify-exit"]').click()
    expect(page.locator("[data-lab-assessment]")).to_be_hidden()
    expect(page.locator('[data-lab-action="verify-start"]')).to_have_text("Resume verification")
    page.locator('[data-lab-mode="debug"]').click()
    expect(page.locator('[data-lab-action="hint"]')).to_be_hidden()
    page.locator('[data-lab-action="verify-start"]').click()
    expect(page.locator("[data-lab-assessment]")).to_be_visible()
    expect(page.locator('[data-lab-action="assessment-submit"]')).to_be_visible()

    starter = page.locator("[data-lab-code]").input_value()
    if "unit_price" in starter:
        assessment_source, expected_total = (
            "unit_price = 9\nunits = 6\namount = unit_price * units\nprint(amount)", "54"
        )
    elif "ticket_price" in starter:
        assessment_source, expected_total = (
            "ticket_price = 12\nticket_count = 5\ntotal = ticket_price * ticket_count\nprint(total)", "60"
        )
    else:
        assert "box_cost" in starter
        assessment_source, expected_total = (
            "box_cost = 8\nbox_count = 7\norder_total = box_cost * box_count\nprint(order_total)", "56"
        )
    page.locator("[data-lab-code]").fill(assessment_source)
    page.locator('[data-lab-action="run"]').click()
    expect(page.locator("[data-lab-final]")).to_have_text(expected_total)
    page.locator('[data-lab-action="assessment-submit"]').click()
    expect(page.locator("[data-lab-status]")).to_contain_text("Independent assessment passed")
    expect(page.locator("[data-lab-status]")).to_contain_text("not broad Python mastery")
    expect(page.locator('[data-lab-action="assessment-submit"]')).to_be_hidden()
    expect(page.locator("[data-lab-verification-copy]")).to_contain_text("Version 1 passed")

    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)
    page.set_viewport_size({"width":1440,"height":1000})
    page.locator('[data-lab-action="verify-exit"]').click()
    expect(page.locator("[data-lab-assessment]")).to_be_hidden()
    expect(page.locator(".lab-mode-switcher")).to_be_visible()
    expect(page.locator('[data-lab-mode="example"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator('[data-lab-action="verify-start"]')).to_have_text("Try another verification")

    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)
    page.set_viewport_size({"width":1440,"height":1000})
    page.locator("[data-lab-lesson]").select_option("python.functions.v1")
    expect(page.locator("[data-lab-title]")).to_have_text("Functions and parameters")
    page.locator('[data-lab-action="run"]').click()
    expect(page.locator("[data-lab-final]")).to_have_text("12")
    page.locator('[data-lab-action="next"]').click()
    expect(page.locator("[data-lab-stack]")).to_contain_text("double(number=6)")
    page.locator('#app-nav [data-view="virtual-company"]').click()
    expect(page.locator(".vc-simulated-badge").first).to_contain_text("Simulated")
    expect(page.get_by_text("Simulated company").first).to_be_visible()
    expect(page.locator(".vc-stage[aria-current=\"step\"]")).to_have_text("Onboard")
    assert "is-done" not in (page.locator(".vc-stage").first.get_attribute("class") or "").split()
    expect(page.get_by_role("heading", name="Ship an engineering ticket in simulation")).to_be_visible()
    page.get_by_role("button", name="Start simulated role").click()
    expect(page.get_by_role("heading", name="1. Team onboarding")).to_be_visible()
    page.get_by_role("button", name="Join sprint").click()
    expect(page.get_by_role("heading", name="2. Reproduce CART-214")).to_be_visible()
    page.get_by_role("button", name="Reproduce bug").click()
    expect(page.locator("[data-vc-status]")).to_contain_text("actual 28")
    expect(page.get_by_role("heading", name="3. Fix CART-214")).to_be_visible()

    company_code = page.locator("[data-vc-code]")
    fixed_source = "unit_price = 25\n\ndef line_total(quantity):\n    return unit_price * quantity\n\nprint(line_total(3))"
    company_code.fill(fixed_source)
    page.get_by_role("button", name="Run workspace").click()
    expect(page.locator("[data-vc-output]")).to_contain_text("Execution output: 75")
    page.get_by_role("button", name="Submit patch").click()
    expect(page.get_by_text("Senior review request")).to_be_visible()
    expect(page.locator("[data-vc-review]")).to_contain_text("negative quantities")

    # Review state and source are server-persisted, not a client-only wizard.
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-placeai-workspace-ready", "true", timeout=20000)
    page.locator('#app-nav [data-view="virtual-company"]').click()
    expect(page.get_by_text("Senior review request")).to_be_visible()
    expect(page.locator("[data-vc-code]")).to_have_value(fixed_source)

    guarded_source = "unit_price = 25\n\ndef line_total(quantity):\n    if quantity < 0:\n        quantity = 0\n    return unit_price * quantity\n\nprint(line_total(3))"
    page.locator("[data-vc-code]").fill(guarded_source)
    page.get_by_role("button", name="Submit review patch").click()
    expect(page.get_by_role("heading", name="CART-214 shipped in simulation")).to_be_visible()
    expect(page.locator(".vc-complete")).to_contain_text("not employment history")
    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)

    # Completed evidence remains viewable after refresh through /virtual-company/latest.
    page.set_viewport_size({"width":1440,"height":1000})
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-placeai-workspace-ready", "true", timeout=20000)
    page.locator('#app-nav [data-view="virtual-company"]').click()
    expect(page.get_by_role("heading", name="CART-214 shipped in simulation")).to_be_visible()

    page.locator('#app-nav [data-view="builder-lab"]').click()
    create=page.locator("[data-builder-create]")
    create.locator('[name="title"]').fill("Campus expense tracker")
    create.locator('[name="problem"]').fill("Track total spending for a campus activity.")
    create.locator("button").click()
    expect(page.locator("[data-project-title]")).to_have_text("Campus expense tracker")
    expect(page.locator("[data-builder-validation-state]")).to_contain_text("Define the customer/problem assumption")
    discovery=page.locator("[data-builder-discovery]")
    discovery.locator('[name="customer_segment"]').fill("Students organizing campus activities")
    discovery.locator('[name="current_alternative"]').fill("Group chat plus a shared spreadsheet")
    discovery.locator('[name="riskiest_assumption"]').fill("Students will switch tools when coordination becomes repetitive")
    discovery.locator('[name="success_signal"]').fill("A student completes one shared plan without returning to group chat")
    discovery.get_by_role("button", name="Save discovery revision").click()
    expect(page.locator("[data-builder-validation-state]")).to_contain_text("no evidence yet")
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "validation_required")
    expect(page.locator("[data-builder-mvp]")).to_be_hidden()
    validation=page.locator("[data-builder-validation]")
    validation.locator('[name="method"]').select_option("interview")
    validation.locator('[name="participant_type"]').select_option("student")
    validation.locator('[name="observed_on"]').fill(date.today().isoformat())
    validation.locator('[name="finding"]').fill("The student preferred one shared list but wanted payment details kept private.")
    validation.locator('[name="outcome"]').select_option("mixed")
    validation.get_by_role("button", name="Add validation evidence").click()
    expect(page.locator("[data-builder-validation-state]")).to_contain_text("not independent market validation")
    expect(page.locator("[data-builder-mvp]")).to_be_visible()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_needed")
    expect(page.locator("[data-builder-validation-list]")).to_contain_text("payment details kept private")
    expect(page.locator("[data-builder-validation-list]")).to_contain_text("Students will switch tools")

    mvp=page.locator("[data-builder-mvp]")
    expect(page.locator("[data-builder-mvp-state]")).to_contain_text("No MVP brief exists")
    mvp.locator('[name="user_outcome"]').fill("A student coordinates one shared activity without switching tools.")
    mvp.locator('[name="value_proposition"]').fill("Keep the minimum shared plan and status in one private workspace.")
    mvp.locator('[name="must_haves"]').fill("Create one shared plan\nTrack one shared total")
    mvp.locator('[name="non_goals"]').fill("Payments\nPublic social feed")
    mvp.locator('[name="success_measure"]').fill("One student completes the plan without returning to group chat.")
    mvp.locator('[name="constraints"]').fill("No participant contact details\nMobile-first layout")
    mvp.get_by_role("button", name="Save MVP brief revision").click()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_current")
    expect(page.locator("[data-builder-mvp-state]")).to_contain_text("linked to the current discovery assumption")
    expect(page.locator("[data-builder-mvp-current]")).to_contain_text("Students will switch tools")
    expect(page.locator("[data-builder-mvp-state]")).not_to_contain_text("product-market fit")

    validation=page.locator("[data-builder-validation]")
    validation.locator('[name="method"]').select_option("observation")
    validation.locator('[name="participant_type"]').select_option("student")
    validation.locator('[name="observed_on"]').fill(date.today().isoformat())
    validation.locator('[name="finding"]').fill("A later observation showed the shared-total handoff needs clearer status.")
    validation.locator('[name="outcome"]').select_option("challenges")
    validation.get_by_role("button", name="Add validation evidence").click()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_review_after_new_evidence")
    expect(page.locator("[data-builder-mvp-state]")).to_contain_text("New validation evidence")
    page.locator("[data-builder-mvp]").locator('[name="value_proposition"]').fill("Keep the shared plan and handoff status explicit in one private workspace.")
    page.locator("[data-builder-mvp]").get_by_role("button", name="Save MVP brief revision").click()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_current")

    discovery=page.locator("[data-builder-discovery]")
    discovery.locator('[name="riskiest_assumption"]').fill("Students will invite a peer before creating a second plan")
    discovery.locator('[name="success_signal"]').fill("A peer joins the first plan before a second plan is created")
    discovery.get_by_role("button", name="Save discovery revision").click()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_stale_after_discovery_change")
    expect(page.locator("[data-builder-mvp-state]")).to_contain_text("earlier discovery assumption")
    expect(page.locator("[data-builder-mvp-current]")).to_contain_text("Students will switch tools")
    expect(page.locator("[data-builder-mvp]")).to_be_hidden()

    validation=page.locator("[data-builder-validation]")
    validation.locator('[name="method"]').select_option("observation")
    validation.locator('[name="participant_type"]').select_option("student")
    validation.locator('[name="observed_on"]').fill(date.today().isoformat())
    validation.locator('[name="finding"]').fill("A student invited a peer once the shared-plan purpose was made explicit.")
    validation.locator('[name="outcome"]').select_option("supports")
    validation.get_by_role("button", name="Add validation evidence").click()
    expect(page.locator("[data-builder-mvp]")).to_be_visible()
    expect(page.locator("[data-builder-mvp-state]")).to_contain_text("Use the new evidence")

    page.locator("[data-builder-mvp]").get_by_role("button", name="Save MVP brief revision").click()
    expect(page.locator("[data-builder-mvp-badge]")).to_have_attribute("data-state", "brief_current")
    expect(page.locator("[data-builder-mvp-history] .builder-mvp-history-item")).to_have_count(2)

    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "requirements_needed")
    requirement=page.locator("[data-builder-requirement]")
    requirement.locator('[name="source_must_have"]').select_option(label="Create one shared plan")
    requirement.locator('[name="title"]').fill("Create one private shared plan")
    requirement.locator('[name="description"]').fill("An organizer can create a private shared plan with explicit handoff status.")
    requirement.locator('[name="acceptance_criteria"]').fill("A valid plan is saved\nThe plan remains visible after refresh")
    requirement.locator('[name="priority"]').select_option("must")
    requirement.get_by_role("button", name="Save requirement revision").click()
    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "architecture_needed")
    expect(page.locator("[data-builder-requirement-current]")).to_contain_text("Create one private shared plan")
    expect(page.locator("[data-builder-requirement-current]")).to_contain_text("MVP must-have: Create one shared plan")

    decision=page.locator("[data-builder-decision]")
    decision.locator('[name="decision_type"]').select_option("architecture")
    decision.locator('[name="decision"]').fill("Use one server-owned project API and private relational state.")
    decision.locator('[name="rationale"]').fill("The first MVP needs explicit ownership and recoverable state.")
    decision.locator('[name="alternatives"]').fill("Store only local browser state")
    decision.locator('[name="risks"]').fill("Server persistence adds request latency and storage cost")
    decision.locator("[data-builder-decision-requirements] input").first.check()
    decision.get_by_role("button", name="Save decision revision").click()
    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "planning_current")
    expect(page.locator("[data-builder-decision-current]")).to_contain_text("server-owned project API")
    expect(page.locator("[data-builder-planning-state]")).not_to_contain_text("scalable")

    # A new MVP revision invalidates current engineering planning until the student
    # explicitly reviews/carries requirement and decision history forward.
    mvp=page.locator("[data-builder-mvp]")
    mvp.locator('[name="value_proposition"]').fill("Keep the shared plan, handoff and scope boundary explicit.")
    mvp.get_by_role("button", name="Save MVP brief revision").click()
    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "planning_stale_after_mvp_change")
    expect(page.locator("[data-builder-requirement-current]")).to_contain_text("No current requirements yet")

    req_history=page.locator("[data-builder-requirement-history] details")
    req_history.locator("summary").click()
    req_history.get_by_role("button", name="Revise requirement").first.click()
    requirement=page.locator("[data-builder-requirement]")
    expect(requirement.locator('[name="source_must_have"]')).to_have_value("Create one shared plan")
    requirement.locator('[name="description"]').fill("An organizer can create a private shared plan reviewed against the revised MVP.")
    requirement.get_by_role("button", name="Save requirement revision").click()
    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "architecture_needed")

    decision_history=page.locator("[data-builder-decision-history] details")
    decision_history.locator("summary").click()
    decision_history.get_by_role("button", name="Revise decision").first.click()
    decision=page.locator("[data-builder-decision]")
    decision.locator('[name="rationale"]').fill("Re-reviewed against the revised MVP and current requirement.")
    decision.locator("[data-builder-decision-requirements] input").first.check()
    decision.get_by_role("button", name="Save decision revision").click()
    expect(page.locator("[data-builder-planning-badge]")).to_have_attribute("data-state", "planning_current")

    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)
    page.set_viewport_size({"width":1440,"height":1000})
    task=page.locator("[data-builder-task]")
    task.locator('[name="title"]').fill("Calculate total")
    task.locator('[name="concept"]').select_option("python.loops.v1")
    task.locator('[name="requirement_revision_id"]').select_option(index=1)
    task.locator("button").click()
    expect(page.locator(".builder-task-requirement")).to_contain_text("Create one private shared plan")
    page.get_by_role("button",name="Learn: Loops and running totals").click()
    expect(page.locator("[data-lab-title]")).to_have_text("Loops and running totals")
    page.locator("[data-lab-return]").click()
    expect(page.locator("[data-project-title]")).to_have_text("Campus expense tracker")
    engineering=page.locator("[data-builder-engineering-evidence]")
    expect(engineering).to_be_visible()
    engineering.locator('[name="artifact_type"]').select_option("repository")
    engineering.locator('[name="title"]').fill("Campus expense tracker repository")
    engineering.locator('[name="reference_url"]').fill("https://github.com/example/campus-expense-tracker")
    engineering.locator('[name="summary"]').fill("Student-recorded source reference for the requirement-linked implementation task.")
    engineering.locator('[name="task_id"]').select_option(label="Calculate total")
    engineering.locator('[name="requirement_revision_id"]').select_option(index=1)
    engineering.get_by_role("button", name="Add engineering evidence").click()
    evidence_list=page.locator("[data-builder-engineering-evidence-list]")
    expect(evidence_list).to_contain_text("Campus expense tracker repository")
    expect(evidence_list).to_contain_text("Verification: student-recorded")
    expect(evidence_list).to_contain_text("PlaceAI has not independently verified this external reference")
    expect(evidence_list).to_contain_text("Task: Calculate total")
    expect(evidence_list).to_contain_text("Requirement:")
    expect(evidence_list.get_by_role("link", name="Open HTTPS reference")).to_have_attribute(
        "rel", "noopener noreferrer"
    )
    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)
    page.set_viewport_size({"width":1440,"height":1000})

    task_checkbox=page.get_by_role("checkbox", name="Calculate total", exact=True)
    task_checkbox.check()
    expect(task_checkbox).to_be_checked()

    page.locator('#app-nav [data-view="skill-passport"]').click()
    expect(page.get_by_role("heading", name="Your evidence, with its source attached")).to_be_visible()
    expect(page.locator(".passport-private")).to_contain_text("Private · not a score")
    expect(page.locator('[data-passport-count="independently_assessed"] strong')).to_have_text("1")
    expect(page.locator('[data-passport-count="simulated_workplace"] strong')).to_have_text("1")
    expect(page.locator('[data-passport-count="practice_observed"] strong')).to_have_text("1")
    expect(page.locator('[data-passport-count="project_contribution"] strong')).to_have_text("1")
    expect(page.locator('[data-passport-class="independently_assessed"]')).to_contain_text("Variables and expressions")
    expect(page.locator('[data-passport-class="simulated_workplace"]')).to_contain_text("CART-214")
    expect(page.locator('[data-passport-class="project_contribution"]')).to_contain_text("Calculate total")
    expect(page.locator(".passport-limitations")).to_contain_text("not a mastery, employability or hiring score")
    count_values = page.locator(".passport-class-card strong").all_text_contents()
    assert all("%" not in value for value in count_values)
    page.locator('[data-passport-class="independently_assessed"] details summary').first.click()
    expect(page.locator('[data-passport-class="independently_assessed"] .passport-provenance')).to_contain_text("variables-product-v1")
    page.locator('[data-passport-class="project_contribution"] details summary').first.click()
    expect(page.locator('[data-passport-class="project_contribution"] .passport-provenance')).to_contain_text("Task created")
    for width in (768, 390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert_no_horizontal_overflow(page)

    page.set_viewport_size({"width":390,"height":844})
    assert_no_horizontal_overflow(page)
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-placeai-workspace-ready", "true", timeout=20000)
    page.set_viewport_size({"width":1440,"height":1000})
    page.locator('#app-nav [data-view="coding-lab"]').click()
    expect(page.locator("[data-lab-progress]")).to_contain_text("1/1 unique challenges passed")
    context.close()
