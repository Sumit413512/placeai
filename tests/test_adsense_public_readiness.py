from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

RESOURCE_FILES = (
    "resources.html",
    "campus-placement-readiness-guide.html",
    "ats-resume-evidence-guide.html",
    "mock-interview-practice-guide.html",
    "campus-hiring-shortlisting-guide.html",
)


def test_adsense_publisher_identity_and_ads_txt_are_consistent():
    ads_txt = (ROOT / "ads.txt").read_text(encoding="utf-8").strip()
    home = (ROOT / "app" / "templates" / "index.html").read_text(encoding="utf-8")
    assert ads_txt == "google.com, pub-3766744090640137, DIRECT, f08c47fec0942fa0"
    assert 'ca-pub-3766744090640137' in home
    assert 'pagead2.googlesyndication.com/pagead/js/adsbygoogle.js' in home


def test_public_resource_pages_are_substantive_and_indexable():
    for name in RESOURCE_FILES:
        app_copy = ROOT / "app" / "static" / name
        public_copy = ROOT / "public" / "static" / name
        assert app_copy.exists(), name
        assert public_copy.exists(), name
        content = app_copy.read_text(encoding="utf-8")
        assert content == public_copy.read_text(encoding="utf-8")
        assert '<meta name="description"' in content
        assert '<link rel="canonical"' in content
        assert 'noindex' not in content.lower()
        # Avoid publishing thin placeholder pages as AdSense inventory while
        # allowing the resource index to stay concise.
        visible_text = re.sub(r"<[^>]+>", " ", content)
        visible_words = re.findall(r"\\b[\\w'-]+\\b", visible_text)
        minimum_words = 120 if name == "resources.html" else 450
        assert len(visible_words) >= minimum_words, (name, len(visible_words))


def test_homepage_links_to_public_resources():
    home = (ROOT / "app" / "templates" / "index.html").read_text(encoding="utf-8")
    public_home = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    assert home == public_home
    assert '/static/resources.html' in home
    assert 'id="public-resources"' in home
    for name in RESOURCE_FILES[1:]:
        assert f'/static/{name}' in home


def test_sitemap_and_runtime_include_public_resources():
    sitemap = (ROOT / "public" / "sitemap.xml").read_text(encoding="utf-8")
    app_py = (ROOT / "app" / "app.py").read_text(encoding="utf-8")
    for name in RESOURCE_FILES:
        assert f'https://www.placeai.in/static/{name}' in sitemap
        assert f'"{name}"' in app_py


def test_robots_keeps_public_static_content_crawlable():
    robots = (ROOT / "public" / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots
    assert "Allow: /" in robots
    assert "Disallow: /static/" not in robots
    for account_path in ("/sign-in", "/register", "/get-started"):
        assert f"Disallow: {account_path}" in robots
    assert "Sitemap: https://www.placeai.in/sitemap.xml" in robots


def test_privacy_policy_discloses_adsense_and_protects_private_student_data():
    policy = (ROOT / "app" / "templates" / "privacy.html").read_text(encoding="utf-8")
    public_policy = (ROOT / "public" / "privacy.html").read_text(encoding="utf-8")
    assert policy == public_policy
    assert "Advertising and Google AdSense" in policy
    assert "Google-certified consent management platform" in policy
    assert "private student records" in policy


def test_account_entry_pages_do_not_load_adsense_runtime():
    app_py = (ROOT / "app" / "app.py").read_text(encoding="utf-8")
    assert 'if request.url.path != "/":' in app_py
    assert "preventing the ad" in app_py
    assert "pagead2.googlesyndication.com/pagead/js/adsbygoogle.js" in app_py
