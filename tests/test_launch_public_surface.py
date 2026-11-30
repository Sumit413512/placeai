from fastapi.testclient import TestClient
from app.app import app

client = TestClient(app)


def test_browser_404_preserves_status_without_changing_api_errors():
    response = client.get("/unknown-launch-page", headers={"Accept": "text/html"})
    assert response.status_code == 404
    assert "Let’s get you back" in response.text
    assert response.headers["x-robots-tag"] == "noindex"
    assert client.get("/unknown-launch-page").json() == {"detail": "Not Found"}
    assert client.get("/auth/me").status_code == 401


def test_sharing_metadata_never_contains_private_report_query():
    response = client.get("/mock-interview?result=private-assessment-reference")
    assert 'content="noindex, nofollow"' in response.text
    assert 'href="https://www.placeai.in/mock-interview"' in response.text
    assert "private-assessment-reference" not in response.text
    homepage = client.get("/").text
    assert 'property="og:image"' in homepage
    assert homepage.count("/static/privacy-preferences.js") == 1


def test_static_crawler_documents_match_backend_routes():
    from pathlib import Path

    public = Path(__file__).resolve().parents[1] / "public"
    with TestClient(app, base_url="https://www.placeai.in") as canonical_client:
        for name in ("robots.txt", "sitemap.xml"):
            assert canonical_client.get("/" + name).text == (public / name).read_text(encoding="utf-8")


def test_adsense_ownership_authorized_seller_and_verification_runtime_are_public():
    from pathlib import Path
    from render_proxy import app as gateway_app

    expected = "google.com, pub-3766744090640137, DIRECT, f08c47fec0942fa0\n"
    meta = '<meta name="google-adsense-account" content="ca-pub-3766744090640137">'
    script = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script>'
    root = Path(__file__).resolve().parents[1]
    for path in (root / "ads.txt", root / "public" / "ads.txt"):
        assert path.read_text(encoding="utf-8").strip() == expected.strip()
    public_surfaces = (
        root / "app/templates/index.html",
        root / "app/templates/mock-interview.html",
        root / "app/templates/privacy.html",
        root / "app/templates/terms.html",
        root / "app/templates/acceptable-use.html",
        root / "app/templates/404.html",
        root / "app/static/about.html",
        root / "app/static/contact.html",
        root / "app/static/help.html",
        root / "app/static/pricing.html",
        root / "app/static/refund-cancellation.html",
        root / "app/static/service-delivery.html",
    )
    for surface in public_surfaces:
        assert surface.read_text(encoding="utf-8").count(script) == 1
    for application in (app, gateway_app):
        test_client = TestClient(application)
        response = test_client.get("/ads.txt")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/plain")
        assert response.text == expected
        assert test_client.head("/ads.txt").status_code == 200
        homepage = test_client.get("/")
        assert homepage.text.count(meta) == 1
        assert homepage.text.count(script) == 1
        assert "https://pagead2.googlesyndication.com" in homepage.headers["content-security-policy"]
