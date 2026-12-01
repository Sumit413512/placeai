from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def test_selected_palette_survives_dynamic_styles_and_auth_dialog(browser):  # noqa: F811
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto(BASE_URL, wait_until="load")
    assert page.locator("body").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
    assert page.locator(".sidebar-bottom").count() == 0
    for role in ("student", "recruiter", "institution_admin", "platform_admin"):
        page.goto(BASE_URL + f"/sign-in?role={role}", wait_until="load")
        assert page.locator("#auth-overlay").is_visible()
        assert page.locator('#role-login-form input[name="role"]').input_value() == role
        submit = page.locator('#role-login-form button[type="submit"]')
        page.mouse.move(0, 0)
        assert submit.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(0, 104, 230)"
        assert submit.evaluate("el => getComputedStyle(el).color") == "rgb(255, 255, 255)"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.close()


def test_theme_covers_assessment_and_legal_pages_without_revealing_hidden_panels(browser):  # noqa: F811
    page = browser.new_page(viewport={"width": 390, "height": 844})
    for path in ("/privacy", "/terms", "/acceptable-use", "/static/contact.html", "/mock-interview?preview=1"):
        page.goto(BASE_URL + path, wait_until="load")
        assert page.locator("body").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
        if path.startswith("/mock-interview"):
            assert (
                page.locator(".assessment-sidebar").evaluate("el => getComputedStyle(el).backgroundColor")
                == "rgb(255, 255, 255)"
            )
            assert (
                page.locator(".proctor-header strong").evaluate("el => getComputedStyle(el).color")
                == "rgb(255, 255, 255)"
            )
            assert (
                page.locator(".assessment-camera-meta span").evaluate("el => getComputedStyle(el).color")
                == "rgb(255, 255, 255)"
            )
            assert page.locator("#result-panel").is_hidden()
            assert page.locator("#interview-panel").is_hidden()
        else:
            assert (
                page.locator(".legal-card").evaluate("el => getComputedStyle(el).backgroundColor")
                == "rgb(255, 255, 255)"
            )
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.close()


def _contrast(foreground, background):
    import re

    def luminance(colour):
        values = [int(v) / 255 for v in re.findall(r"[\d.]+", colour)[:3]]
        channels = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]
        return sum(v * weight for v, weight in zip(channels, (.2126, .7152, .0722)))

    light, dark = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (light + .05) / (dark + .05)


def test_editorial_cards_and_footer_remain_readable_on_mobile_and_desktop(browser):  # noqa: F811
    import os
    from pathlib import Path

    page = browser.new_page()
    for width in (390, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(BASE_URL, wait_until="load")
        footer = page.locator("#marketing-site .placeai-footer")
        footer.wait_for(state="visible")
        footer_bg = footer.evaluate("el => getComputedStyle(el).backgroundColor")
        assert footer_bg == "rgb(48, 39, 51)"
        for label in footer.locator("p, h3, a").all():
            if label.is_visible():
                colour = label.evaluate("el => getComputedStyle(el).color")
                assert _contrast(colour, footer_bg) >= 4.5
        assert page.locator(".hero h1 span").evaluate("el => getComputedStyle(el).color") == "rgb(0, 104, 230)"
        cards = page.locator(".journey-card")
        backgrounds = cards.evaluate_all("els => els.map(el => getComputedStyle(el).backgroundColor)")
        assert len(set(backgrounds)) == 3
        for card, background in zip(cards.all(), backgrounds):
            colour = card.locator("p").evaluate("el => getComputedStyle(el).color")
            assert _contrast(colour, background) >= 4.5
        primary = page.locator('.hero [data-open-get-started]')
        colours = primary.evaluate("el => [getComputedStyle(el).color, getComputedStyle(el).backgroundColor]")
        assert _contrast(*colours) >= 4.5
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert page.locator("#auth-overlay").is_hidden()
        assert page.locator("#app-shell").is_hidden()
        directory = os.getenv("PLACEAI_DESIGN_SCREENSHOTS")
        if directory:
            Path(directory).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(directory) / f"homepage-{width}.png"), full_page=True)
            consent = page.get_by_role("button", name="Essential only", exact=True)
            if consent.is_visible():
                consent.click()
            page.locator(".hero").scroll_into_view_if_needed()
            page.screenshot(path=str(Path(directory) / f"hero-{width}.png"))
            footer.scroll_into_view_if_needed()
            page.screenshot(path=str(Path(directory) / f"footer-{width}.png"))
    page.close()


def test_homepage_header_leads_directly_to_hero_and_get_started_keeps_roles(browser):
    page = browser.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1', 'declined')")
    for width in (1440, 390):
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(BASE_URL, wait_until="load")
        assert page.locator("#workspace-entry").count() == 0
        header = page.locator("#marketing-site .site-header").bounding_box()
        hero = page.locator("#marketing-site .home-hero-surface").bounding_box()
        assert abs(hero["y"] - header["y"] - header["height"]) <= 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.locator('.hero [data-open-get-started]').click()
        page.locator('#login-view [data-access-role]').first.wait_for()
        assert page.url.endswith("/sign-in?role=student")
        assert page.locator('#login-view [data-access-role]').count() == 4
    page.close()


def test_homepage_nutshell_is_truthful_responsive_and_brand_readable(browser):  # noqa: F811
    page = browser.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1', 'declined')")
    for width in (1440, 390):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(BASE_URL, wait_until="load")
        section = page.locator(".nutshell-section")
        section.wait_for(state="visible")
        assert page.locator("#nutshell-title").inner_text() == "PlaceAI In A Nutshell"
        assert page.locator(".nutshell-highlights > div").count() == 3
        assert page.locator(".nutshell-item").count() == 13
        assert page.locator(".nutshell-icon").count() == 13
        assert page.locator(".nutshell-startup-reference .startup-vector-mark").count() == 1
        assert page.locator(".nutshell-india-lion .india-lion-vector-mark").count() == 1
        icon_keys = page.locator(".nutshell-icon").evaluate_all("els => els.map(el => el.dataset.icon)")
        assert icon_keys == [
            "ai-powered", "easy-to-use", "industry-focused", "workflow-efficiency",
            "support", "data-driven", "private-design", "end-to-end",
            "placement-ready", "cloud-deployed", "https-secure", "startup-built", "built-india"
        ]
        labels = page.locator(".nutshell-item strong").all_inner_texts()
        assert "AI Powered" in labels
        assert "Data Driven" in labels
        assert "Private by Design" in labels
        assert "End-To-End" in labels
        assert "Cloud Deployed" in labels
        assert "HTTPS Secure" in labels
        assert "Startup Built" in labels
        assert "Built in India" in labels
        assert page.locator(".startup-reference-image").count() == 0
        assert page.locator(".india-lion-reference-image").count() == 0
        startup_box = page.locator(".startup-vector-mark").bounding_box()
        lion_box = page.locator(".india-lion-vector-mark").bounding_box()
        assert 64 <= startup_box["width"] <= 68
        assert 28 <= startup_box["height"] <= 32
        assert 66 <= lion_box["width"] <= 70
        assert 30 <= lion_box["height"] <= 34
        assert page.locator(".startup-vector-mark text").text_content() == "#startupindia"
        assert page.locator(".india-lion-vector-mark text").text_content() == "BUILT IN INDIA"
        for selector in (".startup-vector-mark", ".india-lion-vector-mark"):
            assert page.locator(selector).evaluate("el => getComputedStyle(el).shapeRendering") == "geometricprecision"
        section_text = section.inner_text()
        for unsupported in ("15M+", "11.5M+", "93%+", "Best in Industry", "High ROI",
                            "AWS Cloud", "Start-Up India", "Make In India", "ISO 9001",
                            "ISO 27001", "SOC 2", "CERT-In"):
            assert unsupported not in section_text
        icon = page.locator(".nutshell-icon").first
        assert icon.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(232, 250, 245)"
        assert icon.evaluate("el => getComputedStyle(el).color") == "rgb(105, 101, 121)"
        assert icon.locator("svg").evaluate("el => getComputedStyle(el).strokeWidth") == "1.45px"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.close()


def test_workspace_sidebar_uses_soft_blue_fade_and_clear_identity(browser):  # noqa: F811
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(BASE_URL, wait_until="load")
    page.evaluate("""
        () => {
          document.querySelector('#marketing-site').classList.add('hidden');
          const shell = document.querySelector('#app-shell');
          shell.classList.remove('hidden');
          document.querySelector('#workspace-kind').textContent = 'Student Workspace';
          document.querySelector('#workspace-name').hidden = true;
          document.querySelector('#app-nav').innerHTML =
            '<div class="nav-group-label">Workspace</div>' +
            '<button type="button" data-view="dashboard" class="active">' +
            '<span class="nav-icon" aria-hidden="true"></span><span class="nav-label">Dashboard</span></button>';
        }
    """)
    sidebar = page.locator("#app-shell .app-sidebar")
    background = sidebar.evaluate("el => getComputedStyle(el).backgroundImage")
    assert "linear-gradient" in background
    assert "rgb(241, 247, 255)" in background
    assert "rgb(220, 236, 255)" in background

    logo = page.locator("#app-shell .sidebar-brand .brand-mark")
    assert logo.bounding_box()["width"] >= 185
    assert logo.bounding_box()["height"] >= 60

    identity = page.locator("#workspace-kind")
    assert identity.inner_text() == "Student Workspace"
    assert identity.evaluate("el => getComputedStyle(el).whiteSpace") == "nowrap"
    assert int(identity.evaluate("el => getComputedStyle(el).fontWeight")) >= 700
    assert identity.evaluate("el => getComputedStyle(el).color") == "rgb(11, 35, 64)"

    active = page.locator('#app-nav button[data-view="dashboard"]')
    assert active.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(207, 228, 251)"
    assert active.evaluate("el => getComputedStyle(el).color") == "rgb(18, 59, 102)"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.close()


def test_homepage_trust_section_is_removed(browser):  # noqa: F811
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(BASE_URL, wait_until="load")
    assert page.locator("#security").count() == 0
    assert page.locator('a[href="#security"]').count() == 0
    body = page.locator("#marketing-site").inner_text()
    assert "Built for institutional trust" not in body
    assert "Candidate data stays behind authenticated, role-aware controls." not in body
    assert "Verified workspace access" not in body
    assert "Secure account recovery" not in body
    assert "Reliable AI behavior" not in body
    page.close()


def test_homepage_compact_conversion_structure(browser):  # noqa: F811
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.goto(BASE_URL, wait_until="load")
    assert page.locator("#journey").count() == 1
    assert page.locator("#nutshell").count() == 1
    assert page.locator("#preparation-lab").count() == 1
    assert page.locator("#platform").count() == 0
    assert page.locator("#institutions").count() == 0
    assert page.locator("#recruiters").count() == 0
    assert page.locator(".hero-surface-card").count() == 0
    assert page.locator("#preparation-lab .preparation-grid > article").count() == 6
    assert page.locator('a[href="#journey"]').count() >= 1
    assert page.locator('a[href="#nutshell"]').count() >= 1
    assert page.locator('a[href="#preparation-lab"]').count() >= 1
    body = page.locator("#marketing-site").inner_text()
    for removed in (
        "Built for institutional trust",
        "One operating layer",
        "For placement teams",
        "For hiring teams",
        "Institution controls",
        "Controlled recruiter access",
    ):
        assert removed not in body
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.close()

