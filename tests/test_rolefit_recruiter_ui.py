"""Exercise RoleFit's recruiter view with in-memory, synthetic responses only."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def test_recruiter_interface_requires_confirmed_criteria_and_supports_manual_shortlist():
    js = (ROOT / "app/static/rolefit-workspace.js").read_text()
    css = (ROOT / "app/static/rolefit-workspace.css").read_text()
    assert js == (ROOT / "public/static/rolefit-workspace.js").read_text()
    assert css == (ROOT / "public/static/rolefit-workspace.css").read_text()
    shell = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
      <body><main id="app"></main><script type="module">
      import { mountRecruiterRoleFit } from '/static/rolefit-workspace.js';
      let confirmed;
      const criteria = [{label: 'Python variables', importance: 'required', weight: 10}];
      const profile = {student_id:'s1', full_name:'Practice Candidate', rolefit_score:65,
        required_evidence_score:65, all_required_met:false,
        criteria:[{...criteria[0], matched:true, evidence_class:'practice_observed',
          verification:'server_observed_practice', evidence_titles:['PlaceAI practice: python variables'],
          evidence_status:'supported', evidence_proofs:[{criterion_key:'python variables',
            title:'PlaceAI practice: python variables', evidence_class:'practice_observed',
            verification:'server_observed_practice', limitation:'Specific practice, not an independent assessment'}],
          limitation:'Specific practice, not an independent assessment'},
          {label:'SQL', importance:'preferred', weight:5, matched:false,
            evidence_status:'unknown', evidence_proofs:[], evidence_titles:[],
            limitation:'No supportable PlaceAI evidence matched this criterion. This does not prove the candidate lacks the skill.'}],
        shortlisted:false};
      async function api(path, options={}) {
        if (path === '/recruiters/rolefit/jobs') return [{id:'j1', title:'Engineer Intern', approval_status:'approved', is_active:true}];
        if (path.endsWith('/blueprints/latest')) {
          if (!confirmed) throw Object.assign(new Error('No criteria yet'), {status:404});
          return confirmed;
        }
        if (path.endsWith('/suggested-blueprint')) return {criteria};
        if (path.endsWith('/blueprints')) {
          if (options.method !== 'POST') throw Error('Invalid criteria request');
          confirmed = {id:'r1', revision_number:1, criteria:JSON.parse(options.body).criteria};
          return confirmed;
        }
        if (path.endsWith('/runs')) {
          if (JSON.parse(options.body).role_revision_id !== confirmed.id) throw Error('Unconfirmed criteria');
          return {id:'run1', role_revision:confirmed, candidates:[profile]};
        }
        if (path.endsWith('/shortlist')) {
          if (!path.endsWith('/run1/candidates/s1/shortlist')) throw Error('Candidate mismatch');
          profile.shortlisted = JSON.parse(options.body).shortlisted;
          return {shortlisted:profile.shortlisted};
        }
        throw Error('Unexpected request: ' + path);
      }
      mountRecruiterRoleFit({root:document.querySelector('#app'), api, isCurrent:()=>true});
      </script></body></html>"""
    executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    with sync_playwright() as playwright:
        launch = {"executable_path": executable} if executable else {}
        browser = playwright.chromium.launch(headless=True, **launch)
        page = browser.new_page(viewport={"width": 1200, "height": 800})
        try:
            def mock(route):
                path = route.request.url.partition("https://rolefit.test")[2].split("?")[0]
                if path == "/static/rolefit-workspace.js":
                    route.fulfill(body=js, content_type="application/javascript")
                elif path == "/static/rolefit-workspace.css":
                    route.fulfill(body=css, content_type="text/css")
                elif path == "/":
                    route.fulfill(body=shell, content_type="text/html")
                else:
                    route.abort()
            page.route("https://rolefit.test/**", mock)
            page.goto("https://rolefit.test/")
            run = page.get_by_role("button", name="Review matching candidates")
            expect(run).to_be_disabled()
            page.get_by_text("Confirm criteria", exact=True).click()
            expect(run).to_be_enabled()
            page.get_by_label("Weight", exact=True).press("ArrowUp")
            expect(run).to_be_disabled()
            page.get_by_text("Confirm criteria", exact=True).click()
            run.click()
            expect(page.locator(".rolefit-candidate")).to_be_visible()
            expect(page.locator(".rolefit-candidate h3")).to_have_text("Practice Candidate")
            expect(page.locator(".rolefit-candidate")).to_contain_text("65 / 100 required-evidence support")
            page.locator(".rolefit-candidate summary").click()
            expect(page.locator(".rolefit-candidate details[open] li strong").first).to_have_text("Python variables: Observed practice")
            expect(page.locator(".rolefit-candidate details[open]")).to_contain_text("PlaceAI practice: python variables")
            expect(page.locator(".rolefit-candidate details[open]")).to_contain_text("server_observed_practice")
            expect(page.locator(".rolefit-candidate details[open]")).to_contain_text("SQL: Unknown — no supporting evidence shared")
            page.get_by_role("button", name="Add to shortlist").click()
            expect(page.get_by_role("button", name="Remove from shortlist")).to_have_attribute("aria-pressed", "true")
            page.get_by_role("button", name="Remove from shortlist").click()
            expect(page.get_by_role("button", name="Add to shortlist")).to_have_attribute("aria-pressed", "false")
            for width in (390, 320):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        finally:
            browser.close()


def test_student_cannot_share_without_confirmation_and_can_stop_from_own_choices():
    js = (ROOT / "app/static/rolefit-workspace.js").read_text()
    css = (ROOT / "app/static/rolefit-workspace.css").read_text()
    shell = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
      <body><main id="app"></main><script type="module">
      import { mountStudentRoleFit } from '/static/rolefit-workspace.js';
      const role = {role_title:'Engineer Intern', company:'Example Employer', role_revision_id:'r1'};
      const target = '/students/rolefit/revisions/r1/sharing';
      const expires = '2027-01-04T12:00:00Z';
      let sharing = false;
      async function api(path, options={}) {
        if (path.endsWith('/choices')) return {
          available: [role], outstanding: sharing ? [{...role, expires_at_utc:expires}] : []
        };
        if (path !== target) throw Error('Wrong role');
        if (options.method === 'PUT') {
          const consent = JSON.parse(options.body);
          if (!consent.confirmation || consent.policy_version !== 'notice-1') throw Error('Consent missing');
          sharing = true;
          return {sharing};
        }
        if (options.method === 'DELETE') { sharing = false; return {sharing}; }
        return {...role, recipient_company:role.company, proposed_expires_at_utc:expires,
          sharing_expires_at_utc:expires, policy_version:'notice-1', shared:['Technical skill evidence'],
          purpose:'Recruiter review for this role only.', choice:'Optional; not part of your application.', sharing};
      }
      mountStudentRoleFit({root:document.querySelector('#app'), api, isCurrent:()=>true});
      </script></body></html>"""
    executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    with sync_playwright() as playwright:
        launch = {"executable_path": executable} if executable else {}
        browser = playwright.chromium.launch(headless=True, **launch)
        page = browser.new_page(viewport={"width": 390, "height": 800})
        try:
            def mock(route):
                path = route.request.url.partition("https://rolefit.test")[2].split("?")[0]
                if path == "/static/rolefit-workspace.js":
                    route.fulfill(body=js, content_type="application/javascript")
                elif path == "/static/rolefit-workspace.css":
                    route.fulfill(body=css, content_type="text/css")
                elif path == "/":
                    route.fulfill(body=shell, content_type="text/html")
                else:
                    route.abort()
            page.route("https://rolefit.test/**", mock)
            page.goto("https://rolefit.test/")
            page.get_by_label("Role and company").select_option("r1")
            expect(page.locator(".rolefit-form li")).to_have_text("Technical skill evidence")
            consent = page.get_by_role("checkbox", name="I choose to share the listed evidence with this recruiter for this role.")
            expect(consent).not_to_be_checked()
            grant = page.get_by_role("button", name="Share evidence for this role")
            expect(grant).to_be_disabled()
            consent.check()
            expect(grant).to_be_enabled()
            grant.click()
            expect(page.locator(".rolefit-status")).to_have_text("Evidence sharing is on for this role.")
            stop = page.get_by_role("button", name="Stop sharing for Engineer Intern at Example Employer")
            expect(stop).to_be_visible()
            for width in (390, 320):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            stop.click()
            expect(page.locator(".rolefit-status")).to_contain_text("Sharing stopped.")
            expect(stop).to_have_count(0)
        finally:
            browser.close()
