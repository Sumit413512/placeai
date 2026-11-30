from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_premium_left_workspace_assets_and_account_drawer_are_mirrored():
    app_css = (ROOT / "app/static/workspace-topnav.css").read_text(encoding="utf-8")
    public_css = (ROOT / "public/static/workspace-topnav.css").read_text(encoding="utf-8")
    app_js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    public_core = (ROOT / "public/static/app-core.js").read_text(encoding="utf-8")
    template = (ROOT / "app/templates/index.html").read_text(encoding="utf-8")
    public_index = (ROOT / "public/index.html").read_text(encoding="utf-8")
    bootstrap = (ROOT / "public/static/app.js").read_text(encoding="utf-8")
    workspace_js = (ROOT / "app/static/workspace-experience.js").read_text(encoding="utf-8")
    public_workspace_js = (ROOT / "public/static/workspace-experience.js").read_text(encoding="utf-8")

    assert app_css == public_css
    assert app_js == public_core
    assert template == public_index
    assert "workspace-topnav.css?v=20261201-mobile-stability1" in bootstrap
    assert "workspace-experience.js?v=20261201-mobile-stability1" in bootstrap
    assert workspace_js == public_workspace_js
    assert "table.style.setProperty('min-width', '0', 'important')" in workspace_js
    assert "Mobile stability: keep the account menu" in app_css
    assert "animation:none!important" in app_css
    assert "position:sticky" in app_css
    assert 'aria-label="Return to PlaceAI home"' in template
    assert "--workspace-sidebar:#211c1e" in app_css
    assert "background:#6a3044!important" in app_css
    assert "grid-template-columns:286px minmax(0,1fr)!important" in app_css
    assert "font-size:14px!important" in app_css
    assert "width:46px!important" in app_css
    assert 'id="account-drawer"' in template
    assert 'class="sidebar-signout"' not in template
    assert 'class="account-signout"' in template
    assert 'id="account-avatar"' in template
    assert "id !== 'profile'" in app_js
    assert "open-account-profile" in app_js
    assert "@media(max-width:1060px) and (min-width:761px)" in app_css
    assert "@media(max-width:760px)" in app_css


def test_registration_remains_role_first_and_minimal():
    access_js = (ROOT / "app/static/access-portal.js").read_text(encoding="utf-8")
    assert "roleCards(startRole, 'start')" in access_js
    assert "Choose your PlaceAI role" in access_js
    assert 'data-start-action="login"' in access_js
    assert 'data-start-action="create"' in access_js
    assert "studentSignupForm" in access_js
    assert "controlledAccessForm" in access_js
    assert "No automatic privileged account creation." in access_js
