from pathlib import Path

from app.embedded_pages import INDEX_HTML


ROOT = Path(__file__).resolve().parents[1]


def _text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_public_landing_preview_is_mirrored_and_keeps_approved_brand():
    app_html = _text("app/templates/index.html")
    public_html = _text("public/index.html")
    app_css = _text("app/static/app.css")
    public_css = _text("public/static/app.css")
    app_brand = _text("app/static/brand.css")
    public_brand = _text("public/static/brand.css")
    app_brand_system = _text("app/static/brand-system.css")
    public_brand_system = _text("public/static/brand-system.css")

    assert app_html == public_html
    assert INDEX_HTML == app_html
    assert app_css == public_css
    assert app_brand == public_brand
    assert app_brand_system == public_brand_system

    assert "/static/placeai-logo.png" in app_brand
    assert 'href="#journey">How it works</a>' in app_html
    assert 'href="#nutshell">Nutshell</a>' not in app_html
    assert 'href="#preparation-lab">Features</a>' in app_html
    assert 'href="#platform">Platform</a>' not in app_html
    assert 'href="#institutions">Institutions</a>' not in app_html
    assert 'href="#recruiters">Recruiters</a>' not in app_html
    assert 'href="#security">Security</a>' not in app_html
    assert 'id="security"' not in app_html
    assert "Built for institutional trust" not in app_html
    assert "Candidate data stays behind authenticated, role-aware controls." not in app_html

    assert 'id="preparation-lab"' in app_html
    hero = app_html.split('<figure class="hero-photo-card hero-photo-card--cutout">', 1)[1].split("</figure>", 1)[0]
    assert 'src="/static/placeai-hero-cutout.webp"' in hero
    assert hero.count("<img ") == 1
    assert "<figcaption" not in hero
    assert 'Pune, Maharashtra, India' in app_html
    assert "<video" not in app_html.lower()


def test_public_landing_uses_plain_resume_spelling_and_minimal_hero():
    app_html = _text("app/templates/index.html")
    public_html = _text("public/index.html")
    app_css = _text("app/static/app.css")
    public_css = _text("public/static/app.css")
    app_js = _text("app/static/app.js")
    pages_js = _text("pages/assets/placeai-pages.js")
    app_brand_system = _text("app/static/brand-system.css")

    for content in (app_html, public_html, app_js, pages_js):
        assert "Résumé" not in content
        assert "résumé" not in content
        assert "RÉSUMÉ" not in content

    assert '<div class="eyebrow"><span class="eyebrow-dot"></span> Campus placement operations</div>' not in app_html
    assert "PlaceAI public hero refinement — approved minimal direction" in app_css
    assert app_css == public_css
    assert "#marketing-site .eyebrow-dot" in app_css
    assert "display:none" in app_css
    theme = _text("app/static/selected-theme.css")
    assert "PLACEAI_PREVIOUS_DARK_FOOTER_RESTORE_V1" in theme
    assert "background:#302733!important" in theme
    assert "color:#faf6f1!important" in theme
    assert "brand-system.css?v=20261201-soft-sidebar1" in app_html
    assert "Final brand-system exception: the public footer intentionally retains" in app_brand_system
    assert "background:#302733!important" in app_brand_system
    assert "PLACEAI_SOFT_BLUE_WORKSPACE_SIDEBAR_V1" in app_brand_system
    assert "background:linear-gradient(180deg,var(--workspace-sidebar-soft-start)" in app_brand_system
    assert "width:190px!important" in app_brand_system


def test_footer_location_and_sign_in_trust_badges_are_mirrored():
    app_js = _text("app/static/site-refresh.js")
    app_theme = _text("app/static/selected-theme.css")
    app_workspace_runtime = _text("app/static/workspace-runtime.js")
    assert app_js == _text("public/static/site-refresh.js")
    assert app_theme == _text("public/static/selected-theme.css")
    assert app_workspace_runtime == _text("public/static/workspace-runtime.js")
    assert _text("app/static/workspace-topnav.css") == _text("public/static/workspace-topnav.css")
    assert _text("app/static/brand-system.css") == _text("public/static/brand-system.css")
    assert _text("app/static/logo-palette-lock.css") == _text("public/static/logo-palette-lock.css")
    assert "logo-palette-lock.css?v=20261201-soft-sidebar1" in _text("app/templates/index.html")
    assert "PLACEAI_SOFT_BLUE_WORKSPACE_SIDEBAR_FINAL_V1" in _text("app/static/logo-palette-lock.css")
    assert "/static/site-refresh.js?v=20261201-home-lite1" in app_workspace_runtime
    assert "/static/site-refresh.css?v=20261201-dark-footer2" in app_js
    assert "footer.dataset.footerTheme = 'previous-dark'" in app_js
    assert "setProperty('background-color', '#302733', 'important')" in app_js
    assert '<strong>Pune, Maharashtra, India</strong>' in app_js
    assert 'placeai-footer-location' in app_js
    assert '<a href="#security">Security</a>' not in app_js
    assert '#auth-overlay .auth-brand-panel .auth-proof > span' in app_theme
    assert 'font-weight: 700 !important' in app_theme
    for label in ("Verified roles", "Institution data boundaries", "Privacy-first candidate access"):
        assert label in _text("app/templates/index.html")


def test_student_feature_photo_hero_fills_banner_without_blank_side_panel():
    theme = _text("app/static/selected-theme.css")
    assert theme == _text("public/static/selected-theme.css")
    assert "background-size:cover,cover" in theme
    assert "background-size:cover,auto 115%" not in theme
    assert "#app-shell .placeai-study-photo" in theme


def test_public_homepage_is_conversion_focused_and_compact():
    app_html = _text("app/templates/index.html")
    site_refresh = _text("app/static/site-refresh.js")
    assert 'id="journey"' in app_html
    assert 'id="placeai-overview"' in app_html
    assert 'id="preparation-lab"' in app_html
    assert 'id="platform"' not in app_html
    assert 'id="institutions"' not in app_html
    assert 'id="recruiters"' not in app_html
    assert "For placement teams" not in app_html
    assert "For hiring teams" not in app_html
    assert "One operating layer" not in app_html
    assert "Platform Admin" not in app_html
    assert "production-surface-card hero-surface-card" not in app_html
    assert app_html.count('data-feature-slide="') == 7
    assert "Video learning" in app_html
    assert "Notes and PDFs" in app_html
    assert "feature-carousel.js?v=20261201-feature-carousel1" in app_html
    assert '<a href="#journey">How it works</a>' in site_refresh
    assert '<a href="#nutshell">Nutshell</a>' not in site_refresh
    assert '<a href="#preparation-lab">Features</a>' in site_refresh
    assert '<a href="#institutions">Institutions</a>' not in site_refresh
    assert '<a href="#recruiters">Recruiters</a>' not in site_refresh

