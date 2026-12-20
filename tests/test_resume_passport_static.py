from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_resume_passport_workspace_is_mirrored_and_cache_busted():
    app = _text("app/static/app.js")
    core = _text("public/static/app-core.js")
    bootstrap = _text("public/static/app.js")
    template = _text("app/templates/index.html")
    embedded = _text("app/embedded_pages.py")
    public_index = _text("public/index.html")

    assert app == core
    assert "__PLACEAI_PRODUCTION_BOOTSTRAP__" in bootstrap
    assert "app-core.js?v=20261205-resume-passport1" in bootstrap
    for shell in (template, embedded, public_index):
        assert "app.js?v=20261205-resume-passport1" in shell
        assert "labs.css?v=20261205-skill-passport3" in shell


def test_resume_passport_ui_states_score_boundary_and_has_no_auto_insert_action():
    app = _text("app/static/app.js")

    assert 'data-resume-passport' in app
    assert "Evidence you can substantiate" in app
    assert "these records add 0 ATS points by themselves" in app
    assert "are never auto-inserted into your resume" in app
    assert 'data-view="skill-passport"' in app
    assert "documentation_guidance" in app
    assert "passport_evidence_notice" in app
    assert "data-resume-passport-insert" not in app


def test_resume_scoring_modules_do_not_depend_on_skill_passport():
    evidence = _text("app/resume_evidence.py")
    ats = _text("app/resume_ats.py")

    assert "skill_passport" not in evidence
    assert "skill_passport" not in ats
    assert "Local evidence rubric; no external AI upload" in evidence
    assert "Documentary coverage is not a verified skill" in evidence
