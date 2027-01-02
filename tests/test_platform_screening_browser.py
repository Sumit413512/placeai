import json

import pytest
from playwright.sync_api import expect

from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


@pytest.mark.parametrize("width", [390, 1440])
def test_admin_can_run_screening_and_download_candidate_evidence(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 960})
    submitted = []
    approved = []
    run_finished = False
    job_path = "/platform/screening/jobs/synthetic-job"
    run_path = job_path + "/runs/synthetic-run"

    def api_response(route):
        path = route.request.url.split(BASE_URL, 1)[-1].split("?", 1)[0]
        summary = {"id": "synthetic-run", "status": "completed" if run_finished else "running", "total_applicants": 2, "processed_applicants": 2 if run_finished else 1, "scored_applicants": 1, "target_count": 1, "shortlist_approved_at": "2027-01-01T12:00:00" if approved else None}
        if path.startswith("/static/"):
            route.continue_()
            return
        if path == "/auth/me":
            data = {"id": "ui-admin", "username": "Test Admin", "email": "ui-admin@example.test", "role": "platform_admin"}
        elif path == "/platform/overview":
            data = dict(organizations=0, students=2, recruiters=1, active_jobs=1, applications=2, access_requests=0)
        elif path == "/platform/screening/jobs":
            data = {"items": [{"id": "synthetic-job", "title": "Backend Engineer", "company_name": "Synthetic Partner"}], "has_more": False}
        elif path == job_path:
            data = {"id": "synthetic-job", "title": "Backend Engineer", "description": "Build safe APIs", "required_skills": ["Python"],
                    "dimensions": [{"key": "skills", "label": "Required skills", "weight": 30}, {"key": "projects", "label": "Relevant projects", "weight": 30}],
                    "latest_run": summary if submitted else None}
        elif path == job_path + "/runs" and route.request.method == "POST":
            submitted.append(route.request.post_data_json)
            data = {**summary, "status": "queued"}
        elif path == run_path:
            data = {**summary, "has_more": False, "review_boundary": 90, "items": [
                {"candidate_number": 1, "application_id": "synthetic-app", "score": 90, "shortlisted": bool(approved),
                 "breakdown": [{"label": "Projects", "points": 30, "weight": 30, "criteria": [
                     {"criterion": "REST API", "state": "documented", "source": {"page": 1, "line": 4}}
                 ]}]},
                {"candidate_number": 2, "application_id": "synthetic-unreadable", "score": None, "breakdown": []},
            ]}
        elif path == run_path + "/approve-shortlist":
            approved.append(route.request.post_data_json)
            data = summary
        elif path == run_path + "/reports/synthetic-app.pdf":
            route.fulfill(content_type="application/pdf", body=b"%PDF-1.4\n%%EOF")
            return
        elif path == "/enterprise/notifications":
            data = {"items": [], "unread": 0}
        else:
            data = {}
        route.fulfill(content_type="application/json", body=json.dumps(data))

    for pattern in ("**/auth/**", "**/enterprise/**", "**/platform/**", "**/billing/**", "**/ai/**", "**/integration*/**"):
        page.route(pattern, api_response)
    page.goto(BASE_URL, wait_until="domcontentloaded")
    page.get_by_role("button", name="Essential only", exact=True).click()
    if width == 390 and page.get_by_role("button", name="Menu", exact=True).is_visible():
        page.get_by_role("button", name="Menu", exact=True).click()
    page.locator('#app-nav [data-view="screening"]').click()
    page.get_by_label("Partnership role").select_option("synthetic-job")
    page.get_by_role("button", name="Open role", exact=True).click()
    assert page.get_by_label("Required skills").input_value() == "Python"
    page.get_by_label("Relevant projects").fill("REST API | REST APIs")
    page.get_by_label("Target shortlist size").fill("1")
    page.get_by_role("button", name="Run screening", exact=True).click()
    expect(page.get_by_role("progressbar", name="Applicants processed")).to_have_attribute("value", "1")
    run_finished = True
    page.get_by_role("button", name="Refresh results", exact=True).click()
    page.get_by_text("Review cutoff group", exact=True).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    result_filter = page.get_by_label("Filter this page")
    result_filter.select_option("manual")
    expect(page.get_by_text("Review cutoff group", exact=True)).to_be_hidden()
    expect(page.get_by_text("1 shown", exact=True)).to_be_visible()
    result_filter.select_option("recommended")
    expect(page.get_by_text("No candidates match this filter on the current page.", exact=True)).to_be_visible()
    result_filter.select_option("")
    expect(page.locator('[data-screening-group="manual"]').get_by_text("Manual review", exact=True)).to_be_visible()
    evidence = page.get_by_role("button", name="View evidence for candidate 1", exact=True)
    evidence.click()
    dialog = page.get_by_role("dialog", name="Candidate 1", exact=True)
    expect(dialog.get_by_text("Applied evidence · Page 1, line 4", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(evidence).to_be_focused()
    with page.expect_download() as report:
        page.get_by_role("button", name="Download PDF for candidate 1", exact=True).click()
    assert report.value.suggested_filename == "screening-evidence.pdf"
    assert submitted == [{"target_count": 1, "skills": ["Python"], "projects": ["REST API | REST APIs"], "experience": [], "achievements": [], "tools": []}]
    page.get_by_role("checkbox", name="Choose candidate 1").check()
    assert page.get_by_text("1 of 1 chosen", exact=True).is_visible()
    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Approve shortlist", exact=True).click()
    page.get_by_role("heading", name="Shortlist approved", exact=True).wait_for()
    assert approved == [{"application_ids": ["synthetic-app"]}]
    page.close()
