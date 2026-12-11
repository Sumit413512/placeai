from types import SimpleNamespace

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import StudentProfile, User, UserRole
from app.roadmap_models import CareerRoadmap
from app.routers import career_roadmap


def test_generate_roadmap_persists_server_evidence_separately(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    with sessions() as db:
        user = User(
            email="roadmap-evidence@example.invalid",
            username="roadmap-evidence",
            hashed_password="local-test",
            role=UserRole.student,
            is_active=True,
            email_verified=True,
        )
        db.add(user)
        db.flush()
        profile = StudentProfile(
            user_id=user.id,
            full_name="Roadmap Evidence Student",
            degree="B.Tech",
            branch="CSE",
            skills_json='["Python","FastAPI"]',
        )
        db.add(profile)
        db.commit()
        db.refresh(user)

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
            "note": "Separate evidence.",
        }
        captured = {}

        monkeypatch.setattr(
            career_roadmap,
            "ensure_roadmap_access",
            lambda current_user, db: {"allowed": True, "access_source": "institution"},
        )
        monkeypatch.setattr(
            career_roadmap.skill_passport,
            "roadmap_evidence_snapshot",
            lambda db, current_user, limit=12: snapshot,
        )

        def fake_generate_market_roadmap(**kwargs):
            captured.update(kwargs)
            return (
                {
                    "title": "Backend Engineer Roadmap",
                    "market_snapshot": {
                        "as_of": "2026-12-05",
                        "region": "India",
                        "target_roles": ["Backend Engineer"],
                        "demand_signals": ["Current public-market signal"],
                        "in_demand_skills": ["Python", "SQL"],
                        "tools_and_technologies": ["Python"],
                        "entry_level_expectations": ["Build practical projects"],
                        "market_notes": [],
                    },
                    "estimated_days": 90,
                    "weekly_hours": 10,
                    "learning_pattern": {},
                    "phases": [{
                        "phase": 1,
                        "name": "Foundation",
                        "days": 30,
                        "outcomes": ["Build one project"],
                        "skills": [],
                        "projects": [],
                        "practice": [],
                        "milestone": "Complete project",
                    }],
                    "advanced_next_steps": [],
                    "portfolio_plan": [],
                    "interview_preparation": [],
                    "disclaimer": "Guidance only.",
                },
                [{"title": "Market source", "url": "https://example.com/market"}],
                "gpt-test",
            )

        monkeypatch.setattr(career_roadmap, "generate_market_roadmap", fake_generate_market_roadmap)

        request = career_roadmap.CareerRoadmapRequest(
            target_roles=["Backend Engineer"],
            target_fields=["Software"],
            current_skills=["Python", "FastAPI"],
            market_region="India",
            hours_per_week=10,
        )
        http_request = Request({"type": "http", "headers": []})
        response = career_roadmap.generate_roadmap(
            request=request,
            http_request=http_request,
            current_user=user,
            db=db,
        )

        assert captured["evidence_snapshot"] == snapshot
        assert captured["request_data"]["current_skills"] == ["Python", "FastAPI"]
        assert response["input"]["current_skills"] == ["Python", "FastAPI"]
        assert response["evidence_snapshot"] == snapshot
        assert "placeai_evidence_snapshot" not in response["roadmap"]
        assert response["sources"] == [{"title": "Market source", "url": "https://example.com/market"}]

        saved = db.query(CareerRoadmap).filter_by(id=response["id"]).one()
        assert saved.request_input["current_skills"] == ["Python", "FastAPI"]
        assert saved.roadmap["placeai_evidence_snapshot"] == snapshot
        assert saved.sources == [{"title": "Market source", "url": "https://example.com/market"}]

    engine.dispose()
