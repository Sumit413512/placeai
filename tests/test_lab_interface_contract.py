from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_lab_runtime_assets_remain_mirrored_and_functional():
    source = (ROOT / "app/static/app.js").read_text()
    assert source == (ROOT / "public/static/app-core.js").read_text()
    bootstrap = (ROOT / "public/static/app.js").read_text()
    assert bootstrap != source
    assert "__PLACEAI_PRODUCTION_BOOTSTRAP__" in bootstrap
    assert "/static/app-core.js" in bootstrap
    for marker in (
        'data-lab-path',
        'data-lab-action="focus"',
        'data-lab-mode-switcher',
        'data-lab-mode="example"',
        'data-lab-mode="practice"',
        'data-lab-verification',
        'data-lab-assessment',
        'data-lab-action="assessment-submit"',
        'data-lab-action="verify-exit"',
        'data-vc-stages',
        'skill-passport',
        'Your evidence, with its source attached',
        'Private · not a score',
        'data-passport-counts',
        'data-passport-sections',
        'Task created',
        'Historical source unavailable',
        'Historical provenance mismatch',
        'Ship an engineering ticket in simulation',
        'Simulated company',
        "aria-current','step'",
        'data-vc-status',
        'data-vc-code',
        'data-vc-action="run"',
        'data-vc-action="submit"',
        'data-lab-action="play"',
        'data-lab-stack',
        'data-builder-journey',
        'data-builder-discovery',
        'data-builder-validation',
        'data-builder-mvp',
        'data-builder-mvp-state',
        'data-builder-planning-state',
        'data-builder-requirement',
        'data-builder-decision',
        'Requirements & engineering decisions',
        'Save requirement revision',
        'Save decision revision',
        'data-builder-engineering-evidence',
        'Add engineering evidence',
        'Student-recorded only',
        'PlaceAI has not independently verified this external reference.',
        'data-builder-mvp-current',
        'MVP product brief',
        'brief_stale_after_discovery_change',
        'brief_review_after_new_evidence',
        'validation_required',
        'mvp.can_create',
        'Build from evidence, not assumptions',
        'Tested assumption:',
        'Project evidence snapshot:',
        'independently assessed.',
        "['Learning','virtual-company','Virtual Company']",
        'Simulated workplace',
        'This is not employment or an employer-issued experience record.',
    ):
        assert marker in source


def test_lab_design_is_responsive_and_respects_reduced_motion():
    css = (ROOT / "app/static/labs.css").read_text()
    assert css == (ROOT / "public/static/labs.css").read_text()
    assert "@media (max-width: 720px)" in css
    assert "prefers-reduced-motion: reduce" in css
    assert ".lab-focus .lab-grid" in css
    assert "--lab-blue: var(--pa-lock-blue-600, #0068e6)" in css
    assert "--lab-navy: var(--pa-lock-navy-900, #001c49)" in css
    assert ".lab-verification" in css
    assert ".lab-assessment-panel" in css
    assert ".vc-stage-strip" in css
    assert ".vc-summary-grid" in css
    assert ".vc-ticket-panel" in css
    assert ".passport-workspace" in css
    assert ".passport-class-grid" in css
    assert ".passport-provenance" in css
    assert ".passport-source-warning" in css
    assert ".builder-engineering-evidence" in css
    assert "--lab-line: var(--pa-lock-line, #d9e7f6)" in css
    assert "var(--lab-border)" not in css


def test_every_served_workspace_shell_loads_lab_styles():
    for path in ("app/templates/index.html", "app/embedded_pages.py", "public/index.html"):
        assert "/static/labs.css" in (ROOT / path).read_text()
