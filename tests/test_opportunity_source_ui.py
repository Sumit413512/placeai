from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_platform_source_registry_ui_is_mirrored_and_governed():
    app_js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    public_js = (ROOT / "public/static/app-core.js").read_text(encoding="utf-8")
    assert app_js == public_js
    for marker in (
        "Source registry & intake",
        "opportunity-source-form",
        "opportunity-ingest-form",
        "approve-opportunity-source",
        "toggle-opportunity-source",
        "block-opportunity-source",
        "/opportunity-intelligence/admin/sources",
        "/opportunity-intelligence/admin/ingest",
        "Listings never reach students directly",
        "Do not add password bots or scraping",
    ):
        assert marker in app_js
    assert "permission_status:'pending'" in app_js
    assert "is_active:false" in app_js
    assert "submitted_via:'platform_admin_ui'" in app_js
