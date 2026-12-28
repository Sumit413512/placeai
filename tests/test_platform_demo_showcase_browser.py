from __future__ import annotations

import json
from urllib.parse import parse_qs, urlsplit

from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def test_platform_admin_demo_showcase_button_runs_all_five_batches(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    batch_requests = []
    page_errors = []
    temporary_password = "Synthetic-Showcase-Test-Password-Only-2026!"

    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())

    def respond(route):
        request = route.request
        parsed = urlsplit(request.url)
        path = parsed.path

        if path == "/auth/me":
            data = {
                "id": "demo-showcase-browser-test",
                "username": "Platform admin test",
                "email": "platform-admin@example.test",
                "role": "platform_admin",
            }
        elif path == "/platform/overview":
            data = {
                "organizations": 0,
                "students": 0,
                "recruiters": 0,
                "active_jobs": 0,
                "applications": 0,
                "access_requests": 0,
            }
        elif path == "/platform/demo-showcase/seed":
            batch = int(parse_qs(parsed.query).get("batch_number", ["1"])[0])
            batch_requests.append((request.method, batch))
            data = {
                "job_id": "synthetic-showcase-job",
                "total_candidates": 100,
                "new_candidates": 20,
                "already_existing": 0,
                "applications_created_or_updated": 20,
                "batch_start": (batch - 1) * 20 + 1,
                "batch_end": batch * 20,
                "batch_size": 20,
                "is_complete": batch == 5,
                "recruiter_email": "showcase-recruiter@placeai.test",
                "temporary_password": temporary_password if batch == 1 else None,
                "batch_number": batch,
                "batch_count": 5,
                "notice": "Fictional candidate profiles and resumes for demonstration only.",
            }
        elif path == "/enterprise/notifications":
            data = {"items": [], "unread": 0}
        elif path == "/learning-hub":
            data = {"items": [], "generation_available": True}
        else:
            data = {}

        route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps(data),
        )

    patterns = (
        "**/auth/**",
        "**/enterprise/**",
        "**/students/**",
        "**/recruiters/**",
        "**/institutions/**",
        "**/platform/**",
        "**/billing/**",
        "**/ai/**",
        "**/jobs/**",
        "**/intelligence/**",
        "**/learning-hub*",
    )
    for pattern in patterns:
        page.route(pattern, respond)

    try:
        page.goto(BASE_URL, wait_until="load")
        page.get_by_role("button", name="Essential only", exact=True).click()
        page.locator("#app-shell").wait_for(state="visible")
        button = page.get_by_role("button", name="Create / refresh 100 demo candidates", exact=True)
        button.wait_for(state="visible")
        button.click()

        page.get_by_role(
            "heading", name="100 synthetic candidates prepared", exact=True
        ).wait_for(timeout=15000)

        assert batch_requests == [("POST", number) for number in range(1, 6)]
        assert page.get_by_text("showcase-recruiter@placeai.test").is_visible()
        assert page.get_by_text(temporary_password, exact=True).is_visible()
        assert "Action failed" not in page.locator("#toast-region").inner_text()
        assert not page_errors, page_errors
    finally:
        page.close()
