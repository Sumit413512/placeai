import json

from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def test_admin_can_run_screening_and_download_candidate_evidence(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    submitted = []
    approved = []
    job_path = "/platform/screening/jobs/synthetic-job"
    run_path = job_path + "/runs/synthetic-run"

    def api_response(route):
        path = route.request.url.split(BASE_URL, 1)[-1].split("?", 1)[0]
        summary = {"id": "synthetic-run", "status": "completed", "total_applicants": 2, "processed_applicants": 2, "scored_applicants": 1, "target_count": 1, "shortlist_approved_at": "2027-01-01T12:00:00" if approved else None}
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
    page.locator('#app-nav [data-view="screening"]').click()
    page.get_by_label("Partnership role").select_option("synthetic-job")
    page.get_by_role("button", name="Open role", exact=True).click()
    assert page.get_by_label("Required skills").input_value() == "Python"
    page.get_by_label("Relevant projects").fill("REST API | REST APIs")
    page.get_by_label("Target shortlist size").fill("1")
    page.get_by_role("button", name="Run screening", exact=True).click()
    page.get_by_text("Review cutoff group", exact=True).wait_for()
    assert page.get_by_text("Manual review", exact=True).is_visible()
    page.get_by_text("View evidence", exact=True).first.click()
    assert page.get_by_text("REST API · Applied evidence (p. 1, line 4)", exact=True).is_visible()
    with page.expect_download() as report:
        page.get_by_role("button", name="Download PDF", exact=True).first.click()
    assert report.value.suggested_filename == "screening-evidence.pdf"
    assert submitted == [{"target_count": 1, "skills": ["Python"], "projects": ["REST API | REST APIs"], "experience": [], "achievements": [], "tools": []}]
    page.get_by_role("checkbox", name="Choose candidate 1").check()
    assert page.get_by_text("1 of 1 chosen", exact=True).is_visible()
    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Approve shortlist", exact=True).click()
    page.get_by_text("Shortlist approved for Backend Engineer.", exact=False).wait_for()
    assert approved == [{"application_ids": ["synthetic-app"]}]
    page.close()
