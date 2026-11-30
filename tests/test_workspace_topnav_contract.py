from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_top_navigation_assets_and_account_drawer_are_mirrored():
    app_css = (ROOT / "app/static/workspace-topnav.css").read_text(encoding="utf-8")
    public_css = (ROOT / "public/static/workspace-topnav.css").read_text(encoding="utf-8")
    app_js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    public_core = (ROOT / "public/static/app-core.js").read_text(encoding="utf-8")
    template = (ROOT / "app/templates/index.html").read_text(encoding="utf-8")
    public_index = (ROOT / "public/index.html").read_text(encoding="utf-8")
    bootstrap = (ROOT / "public/static/app.js").read_text(encoding="utf-8")

    assert app_css == public_css
    assert app_js == public_core
    assert template == public_index
    assert "workspace-topnav.css?v=20261130-topnav2" in bootstrap
    assert 'aria-label="Return to PlaceAI home"' in template
    assert "font-size:14px!important" in app_css
    assert "border-radius:999px!important" in app_css
    assert 'id="account-drawer"' in template
    assert 'id="account-avatar"' in template
    assert "id !== 'profile'" in app_js
    assert "open-account-profile" in app_js
    assert "@media(min-width:861px)" in app_css
    assert "@media(max-width:860px)" in app_css


def test_registration_remains_role_first_and_minimal():
    access_js = (ROOT / "app/static/access-portal.js").read_text(encoding="utf-8")
    assert "roleCards(createRole, 'create')" in access_js
    assert "studentSignupForm" in access_js
    assert "controlledAccessForm" in access_js
    assert "No automatic privileged account creation." in access_js
