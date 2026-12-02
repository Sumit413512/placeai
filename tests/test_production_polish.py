from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_production_polish_assets_are_mirrored() -> None:
    assert _read("app/static/production-polish.js") == _read("public/static/production-polish.js")
    assert _read("app/static/production-polish.css") == _read("public/static/production-polish.css")
    assert _read("app/static/legal-links.js") == _read("public/static/legal-links.js")


def test_polish_loader_and_mobile_navigation_contract() -> None:
    loader = _read("app/static/legal-links.js")
    polish = _read("app/static/production-polish.js")
    styles = _read("app/static/production-polish.css")
    template = _read("app/templates/index.html")

    assert "'/static/production-polish.js?v=20261202-account-routing'" in loader
    assert 'data-action="toggle-mobile-menu"' in template
    assert ".mobile-menu[data-action=\"toggle-mobile-menu\"]" in polish
    assert "setMobileNavigation(!header?.classList.contains('mobile-open'))" in polish
    assert "event.stopImmediatePropagation();" in polish
    assert "aria-expanded" in polish
    assert "Close navigation" in polish
    assert "#marketing-site .site-header.mobile-open .marketing-nav" in styles
    assert "display: flex !important" in styles
    assert "#marketing-site .site-header.mobile-open .header-actions" in styles


def test_login_summary_is_deterministically_synchronized_and_spaced() -> None:
    polish = _read("app/static/production-polish.js")
    styles = _read("app/static/production-polish.css")

    for role in ("student", "recruiter", "institution_admin", "platform_admin"):
        assert f"{role}:" in polish
    assert "syncLoginRoleSummary" in polish
    assert '[data-access-role-mode="login"].is-selected' in polish
    assert "data.accessSummaryLabel" not in polish
    assert "label.dataset.accessSummaryLabel" in polish
    assert "detail.dataset.accessSummaryDetail" in polish
    assert "summary.setAttribute('aria-live', 'polite')" in polish
    assert ".access-selection-summary b" in styles
    assert "display: block" in styles
    assert "margin-top: 3px" in styles


def test_recruiter_inline_cancel_remains_in_normal_flow() -> None:
    app_css = _read("app/static/ui-fixes.css")
    public_css = _read("public/static/ui-fixes.css")
    assert app_css == public_css

    rule = app_css.split(".auth-inline-cancel", 1)[1].split("}", 1)[0]
    assert "position: static" in rule
    assert "box-shadow: none" in rule


def test_premium_theme_and_help_are_site_wide_and_mirrored() -> None:
    theme = _read("app/static/selected-theme.css")
    template = _read("app/templates/index.html")

    assert theme == _read("public/static/selected-theme.css")
    assert _read("app/static/legal.css") == _read("public/static/legal.css")
    assert _read("app/static/help.html") == _read("public/static/help.html")
    assert template == _read("public/index.html")

    assert "PLACEAI_LOGO_BLUE_WHITE_SYSTEM_V1_5" in theme
    assert "--pa-logo-navy:#001c49" in theme
    assert "--pa-logo-blue:#0075fb" in theme
    assert '--font-body:"DM Sans"' in theme
    assert '--font-display:"Manrope"' in theme
    final_theme = theme.split("/* PLACEAI_LOGO_BLUE_WHITE_SYSTEM_V1", 1)[1]
    for banned_colour in ("#5b3fd4", "#6648df", "#17142b", "#211a3d", "#6a3044", "#732b3d"):
        assert banned_colour not in final_theme
    assert _read("app/static/brand-system.css") == _read("public/static/brand-system.css")
    assert "#app-shell .topbar-actions .help-centre-button" in theme
    assert "display: inline-flex !important" in theme

    assert 'href="/static/help.html">Help &amp; Support</a>' in template
    assert 'class="mobile-support-link"' in template
    assert 'class="icon-button help-centre-button"' not in template
    assert 'href="/privacy">Privacy Centre</a>' in template
    assert 'href="/static/help.html">Help Centre</a>' in template
