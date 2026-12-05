"""Browser verification for the evidence-aware Career Roadmap starting point."""
from uuid import uuid4

from playwright.sync_api import expect
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Organization, StudentProfile, User, UserRole
from app.roadmap_models import CareerRoadmap
from app.utils import get_hashed_password
from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def sign_in(page, email, password):
    page.goto(BASE_URL + "/sign-in?role=student", wait_until="load")
    page.locator("#role-login-form input[name=email]").fill(email)
    page.locator("#role-login-form input[name=password]").fill(password)
    page.locator("#role-login-form button[type=submit]").click()
    page.get_by_role("button", name="Skip for now", exact=True).click()
    expect(page.locator("#auth-overlay")).to_be_hidden()


def test_saved_roadmap_shows_self_reported_skills_and_placeai_evidence_separately(browser, local_server):
    engine = create_engine("sqlite:///" + str(local_server))
    suffix = uuid4().hex[:8]
    password = "RoadmapEvidence2026!"
    email = f"roadmap-evidence-{suffix}@example.com"

    with Session(engine) as db:
        org = Organization(
            name="Roadmap Evidence College",
            slug="roadmap-evidence-" + suffix,
            is_active=True,
        )
        db.add(org)
        db.flush()
        user = User(
            email=email,
            username="roadmap-evidence-" + suffix,
            hashed_password=get_hashed_password(password),
            role=UserRole.student,
            email_verified=True,
            is_active=True,
            organization_id=org.id,
        )
        db.add(user)
        db.flush()
        profile = StudentProfile(
            user_id=user.id,
            organization_id=org.id,
            full_name="Roadmap Evidence Student",
            degree="B.Tech",
            branch="CSE",
            is_verified=True,
        )
        db.add(profile)
        db.flush()

        snapshot = {
            "version": "placeai-roadmap-evidence-1",
            "supportable_record_count": 1,
            "counts": {
                "independently_assessed": 1,
                "simulated_workplace": 0,
                "practice_observed": 0,
                "project_contribution": 0,
            },
            "skill_tags": ["python", "variables"],
            "items": [{
                "evidence_class": "independently_assessed",
                "title": "Variables and expressions",
                "verification": "specific_placeai_assessment",
                "limitation": "Specific PlaceAI assessment evidence; not broad skill mastery.",
                "skill_tags": ["python", "variables"],
            }],
            "note": (
                "This snapshot is separate from self-reported current skills. Related PlaceAI evidence does not "
                "create a mastery, employability or hiring-readiness score, and lack of PlaceAI evidence does not "
                "mean the student lacks a skill."
            ),
        }
        row = CareerRoadmap(
            student_id=profile.id,
            title="Backend Engineer Career Roadmap",
            target_role="Backend Engineer",
            target_field="Software",
            market_region="India",
            ai_provider="openai",
            ai_model="test",
        )
        row.request_input = {
            "interests": [],
            "target_roles": ["Backend Engineer"],
            "target_fields": ["Software"],
            "current_skills": ["Python", "FastAPI"],
            "experience_level": "beginner",
            "market_region": "India",
            "hours_per_week": 10,
            "desired_timeline_days": 90,
            "learning_style": None,
            "goals_constraints": None,
        }
        row.market_snapshot = {
            "as_of": "2026-12-05",
            "region": "India",
            "target_roles": ["Backend Engineer"],
            "demand_signals": ["Current public-market signal"],
            "in_demand_skills": ["Python", "SQL"],
            "tools_and_technologies": ["Python"],
            "entry_level_expectations": ["Build practical projects"],
            "market_notes": [],
        }
        row.roadmap = {
            "estimated_days": 90,
            "weekly_hours": 10,
            "learning_pattern": {},
            "phases": [{
                "phase": 1,
                "name": "Foundation",
                "days": 30,
                "outcomes": ["Build one backend exercise"],
                "skills": [],
                "projects": [],
                "practice": [],
                "milestone": "Complete the exercise",
            }],
            "advanced_next_steps": [],
            "portfolio_plan": [],
            "interview_preparation": [],
            "disclaimer": "Guidance only.",
            "placeai_evidence_snapshot": snapshot,
        }
        row.sources = [{"title": "Current market source", "url": "https://example.com/market"}]
        db.add(row)
        db.commit()

    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1','declined')")
    sign_in(page, email, password)
    page.goto(BASE_URL + "/?view=roadmap", wait_until="load")

    evidence = page.locator(".roadmap-starting-evidence")
    expect(evidence).to_be_visible()
    expect(evidence).to_contain_text("Your starting evidence")
    expect(evidence).to_contain_text("Skills you entered")
    expect(evidence).to_contain_text("Python")
    expect(evidence).to_contain_text("FastAPI")
    expect(evidence).to_contain_text("Variables and expressions")
    expect(evidence).to_contain_text("Independently assessed")
    expect(evidence).to_contain_text("not broad skill mastery")
    expect(evidence).to_contain_text("No readiness score is created")
    expect(evidence).to_contain_text("lack of PlaceAI evidence does not mean the student lacks a skill")

    expect(page.locator(".roadmap-evidence")).to_contain_text("Market evidence used")
    expect(page.locator(".roadmap-evidence")).to_contain_text("Current market source")

    for width in (1440, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), width

    context.close()
    engine.dispose()
