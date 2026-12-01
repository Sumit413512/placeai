from __future__ import annotations

# Vercel's Python runtime traces imported Python modules reliably, while non-Python
# template files can be omitted from a serverless function bundle. These copies are
# intentional last-resort fallbacks; the canonical editable templates remain under
# app/templates and are preferred whenever they are available at runtime.

INDEX_HTML = '''<!doctype html>
<html lang="en">
<head>
<meta name="google-adsense-account" content="ca-pub-3766744090640137">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script>
<meta name="google-site-verification" content="fS7ndOdPrIk__qy-nSLlj2SRCOGPcQiPyQvGKWSUdG0">
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Learn with video lessons, quizzes and notes, prepare with proctored mock assessments, and manage campus placements in one PlaceAI workspace.">
  <meta name="theme-color" content="#001C49">
  <title>PlaceAI — Campus placement operations</title>
  <link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/app.css">
  <link rel="stylesheet" href="/static/brand.css">
<link rel="canonical" href="https://www.placeai.in/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PlaceAI">
<meta property="og:title" content="PlaceAI — Campus placement operations">
<meta property="og:description" content="Learn with video lessons, quizzes and notes, prepare with proctored mock assessments, and manage campus placements in one PlaceAI workspace.">
<meta property="og:url" content="https://www.placeai.in/">
<meta property="og:image" content="https://www.placeai.in/static/placeai-hero-laptop.webp">
<meta property="og:image:alt" content="PlaceAI campus placement collaboration">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/static/privacy-preferences.css"><script src="/static/privacy-preferences.js" defer></script>
<link rel="stylesheet" href="/static/selected-theme.css?v=20261201-hero-clean3">
<link rel="stylesheet" href="/static/workspace-topnav.css?v=20261201-soft-sidebar1">
<link rel="stylesheet" href="/static/access-portal.css?v=20261130-role-access">
  <link rel="stylesheet" href="/static/learning-hub.css?v=20261023-notes2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-soft-sidebar1">
</head>
<body>
  <div id="toast-region" class="toast-region" aria-live="polite"></div>
  <form id="home-sign-in" action="/sign-in" method="get" hidden></form>

  <div id="marketing-site">
    <a class="placeai-skip-link" href="#top">Skip to main content</a>
    <header class="site-header">
      <a class="brand" href="#top" aria-label="PlaceAI home">
        <span class="brand-mark" aria-hidden="true"><span></span><span></span><span></span></span>
        <span>PlaceAI</span>
      </a>
      <nav class="marketing-nav" aria-label="Primary navigation">
        <a href="#journey">How it works</a>
                <a href="#preparation-lab">Features</a>
        <a href="/static/help.html">Help &amp; Support</a>
      </nav>
      <div class="header-actions">
        <a class="button button-primary" href="/get-started" data-open-get-started>Get started</a>
      </div>
      <a class="mobile-support-link" href="/static/help.html" aria-label="Open Help and Support"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.7 9a2.4 2.4 0 0 1 4.6 1c0 1.8-2.3 2.1-2.3 3.7"/><path d="M12 17h.01"/></svg></a>
      <button class="mobile-menu" data-action="toggle-mobile-menu" aria-label="Open navigation">Menu</button>
    </header>

    <main id="top" tabindex="-1">
      <div class="home-hero-surface">
        <section class="hero section-shell">
          <div class="hero-copy">
            <h1>Placement operations,<br><span>connected end to end.</span></h1>
            <p class="hero-journey-line">Learn · Practice · Get Placed</p>
            <p class="hero-lead">Learn with video lessons, quizzes and downloadable notes. Prepare with proctored mock interviews and assessments, then track your campus applications from eligibility through offers.</p>

          </div>

          <div class="hero-product" aria-label="PlaceAI production workspace information">
            <figure class="hero-photo-card">
              <div class="hero-photo-composition"><img src="/static/placeai-hero-laptop.webp" alt="Illustrative student collaboration scene for the PlaceAI placement journey" loading="eager" fetchpriority="high" decoding="async" width="1672" height="941"><img class="hero-laptop-logo" src="/static/placeai-logo.svg" alt="" aria-hidden="true"></div>
              <figcaption><span>From preparation to placement</span><strong>One connected campus journey.</strong></figcaption>
            </figure>
          </div>
        </section>
      </div>

      <section id="journey" class="learning-journey section-shell" aria-labelledby="learning-journey-title">
        <div class="journey-heading"><span class="section-kicker">From learning to opportunity</span><h2 id="learning-journey-title">A clear path forward.</h2></div>
        <ol class="journey-grid">
          <li class="journey-card"><div class="journey-card-top"><span class="journey-index" aria-hidden="true">01</span><span class="journey-symbol" aria-hidden="true">📖</span></div><h3>Learn</h3><p>Watch guided video lessons, test your understanding with quizzes and revise from detailed notes and PDFs.</p><a href="#preparation-lab">Explore guided learning <span aria-hidden="true">→</span></a></li>
          <li class="journey-card"><div class="journey-card-top"><span class="journey-index" aria-hidden="true">02</span><span class="journey-symbol" aria-hidden="true">🎙️</span></div><h3>Practice</h3><p>Prepare with role-based mock interviews, timed proctored assessments and feedback you can use for your next attempt.</p><a href="#preparation-lab">Explore interview practice <span aria-hidden="true">→</span></a></li>
          <li class="journey-card"><div class="journey-card-top"><span class="journey-index" aria-hidden="true">03</span><span class="journey-symbol" aria-hidden="true">🎯</span></div><h3>Get Placed</h3><p>Connect your readiness to campus opportunities, applications and interviews coordinated in your PlaceAI workspace.</p><a href="/get-started" data-open-get-started>Open your workspace <span aria-hidden="true">→</span></a></li>
        </ol>
      </section>


      <section id="placeai-overview" class="nutshell-section" aria-labelledby="placeai-overview-title">
        <div class="section-shell nutshell-shell">
          <div class="nutshell-heading">
            <h2 id="placeai-overview-title">PlaceAI <span>Overview</span></h2>
            <p>One connected workspace for students, placement teams and recruiters.</p>
          </div>

          <div class="nutshell-highlights" aria-label="PlaceAI core capabilities">
            <div><strong>AI Video Learning</strong><span>Courses, notes &amp; quizzes with guided preparation.</span></div>
            <div><strong>Mock Interviews</strong><span>HR, technical &amp; proctored practice with AI guidance and human oversight.</span></div>
            <div><strong>Placement Progress</strong><span>Roadmaps, applications, interviews &amp; offers in one clear workflow.</span></div>
          </div>

          <div class="nutshell-grid" aria-label="PlaceAI platform strengths">
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="ai-powered" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M17 8c-4.8 0-7 3-7 6.5-3.4.8-5 3.4-5 6.5 0 3 1.7 5.5 4.5 6.5C8.8 32 11.7 36 17 36h3V8h-3Z"/><path d="M20 14h-5m5 8h-7m7 8h-5M28 11v7h7m-7 3h13m-13 6h7v8m-7-1h-4"/><circle cx="37" cy="18" r="2"/><circle cx="42" cy="21" r="2"/><circle cx="37" cy="35" r="2"/><circle cx="24" cy="34" r="2"/></svg></span><strong>AI Powered</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="easy-to-use" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M19 25V15a3 3 0 0 1 6 0v8m0-4a3 3 0 0 1 6 0v6m0-4a3 3 0 0 1 6 0v9c0 7-4.5 12-11.5 12H23c-5.6 0-9.6-2.4-12.5-7.2L7 29.5a3 3 0 0 1 4.6-3.6l7.4 5.2"/><path d="M9 10l4-4m-6 10H2m13-9 2-5"/><circle cx="35" cy="8" r="2"/><circle cx="42" cy="13" r="2"/><path d="M25 10l8-2m3 2 4 2"/></svg></span><strong>Easy to Use</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="industry-focused" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M13 6h22v34H13z"/><path d="M18 13h12m-12 6h12"/><circle cx="24" cy="29" r="5"/><path d="M24 24v10m-5-5h10m-8 5-2 7 5-2 5 2-2-7"/></svg></span><strong>Industry Focused</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="workflow-efficiency" aria-hidden="true"><svg viewBox="0 0 48 48"><circle cx="13" cy="13" r="6"/><path d="M13 9v8m-2-6h3a2 2 0 0 1 0 4h-3"/><path d="M8 40V29h6v11H8Zm13 0V23h6v17h-6Zm13 0V17h6v23h-6Z"/><path d="M18 18l7-6 6 3 10-9m-5 0h5v5"/></svg></span><strong>Workflow Efficiency</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="support" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M10 27v-5a14 14 0 0 1 28 0v5"/><path d="M10 25H7v10h6V25h-3Zm28 0h3v10h-6V25h3Z"/><path d="M35 35c0 5-4 7-9 7h-5"/><circle cx="20" cy="42" r="2"/></svg></span><strong>Help &amp; Support</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="data-driven" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M11 6h20l7 7v28H11z"/><path d="M31 6v8h7"/><path d="M17 31v5m6-10v10m6-14v14"/><circle cx="19" cy="17" r="5"/><path d="M23 21l5 5"/></svg></span><strong>Data Driven</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="private-design" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M24 5l15 6v10c0 10-6 17-15 22C15 38 9 31 9 21V11l15-6Z"/><path d="m16 22 5 5 10-11"/><rect x="28" y="27" width="9" height="8" rx="1.5"/><path d="M30 27v-3a2.5 2.5 0 0 1 5 0v3"/></svg></span><strong>Private by Design</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="end-to-end" aria-hidden="true"><svg viewBox="0 0 48 48"><rect x="5" y="8" width="11" height="9" rx="1"/><rect x="32" y="8" width="11" height="9" rx="1"/><rect x="18.5" y="31" width="11" height="9" rx="1"/><path d="M16 12.5h16M10.5 17v7h13.5m13.5-7v7H24m0 0v7"/><circle cx="24" cy="24" r="5"/><path d="M24 16v3m0 10v3m8-8h-3m-10 0h-3m13.7-5.7-2.1 2.1m-7.2 7.2-2.1 2.1m11.4 0-2.1-2.1m-7.2-7.2-2.1-2.1"/></svg></span><strong>End-To-End</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="placement-ready" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M19 31h10m-9 5h8"/><path d="M15 21a9 9 0 1 1 18 0c0 4-2 6-4 8H19c-2-2-4-4-4-8Z"/><path d="M24 5V2m13 8 3-3M8 10 5 7m2 17H3m42 0h-4"/><path d="M10 36a18 18 0 0 0 28 0"/><path d="m8 32 2 4 4-1m26-3-2 4-4-1"/></svg></span><strong>Placement Ready</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="cloud-deployed" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M12 31h25a7 7 0 0 0 0-14 11 11 0 0 0-20-4 9 9 0 0 0-5 18Z"/><path d="M18 36h14m-9 4h4"/><path d="m31 29 4 4 4-4"/></svg></span><strong>Cloud Deployed</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon" data-icon="https-secure" aria-hidden="true"><svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="17"/><path d="M7 24h34M24 7c5 5 7 11 7 17s-2 12-7 17c-5-5-7-11-7-17s2-12 7-17Z"/><rect x="29" y="27" width="9" height="8" rx="1.5"/><path d="M31 27v-3a2.5 2.5 0 0 1 5 0v3"/></svg></span><strong>HTTPS Secure</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon nutshell-brand-reference nutshell-startup-reference" data-icon="startup-built" aria-hidden="true"><svg class="startup-vector-mark" viewBox="0 0 120 48" role="presentation" focusable="false"><g transform="translate(6 8)"><text x="0" y="23" font-family="Arial,Helvetica,sans-serif" font-size="19" font-weight="800" letter-spacing="-1.15" fill="#111">#startupindia</text><path d="M91 28h9v-9h10" fill="none" stroke="#a96494" stroke-width="2.4" stroke-linecap="square" stroke-linejoin="miter"/></g></svg></span><strong>Start-Up India</strong></div>
            <div class="nutshell-item"><span class="nutshell-icon nutshell-brand-reference nutshell-india-lion" data-icon="built-india" aria-hidden="true"><img class="make-india-upload-mark" src="data:image/png;base64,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[... ELLIPSIZATION ...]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" alt="" role="presentation"></span><strong>Make In India</strong></div>
          </div>
        </div>
      </section>

      <section id="preparation-lab" class="section-shell preparation-section feature-carousel-section">
        <div class="feature-carousel" data-feature-carousel>
          <button class="feature-carousel-arrow feature-carousel-prev" type="button" aria-label="Previous feature" data-feature-prev>‹</button>
          <div class="feature-carousel-stage">
            <article class="feature-slide is-active" data-feature-slide="0">
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 5h16v14H4z M10 9l5 3-5 3z"/></svg></span>
                <div><span class="feature-slide-kicker">Learn with structure</span><h3>Video learning</h3><p>Structured lessons, quizzes, captions and downloadable study material with an industry-relevant learning flow.</p></div>
                <ul><li>Concept-to-interview-ready lessons</li><li>Practice with quizzes and exercises</li><li>Downloadable resources for revision</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore video learning <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/placeai-learning-hero.webp" alt="PlaceAI video learning workspace" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="1" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6m-6 4h6"/></svg></span>
                <div><span class="feature-slide-kicker">Revise clearly</span><h3>Notes and PDFs</h3><p>Clear explanations, visual diagrams and downloadable notes designed for fast revision before assessments and interviews.</p></div>
                <ul><li>Topic-wise revision material</li><li>Downloadable PDFs and notes</li><li>Visual explanations for difficult concepts</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore notes &amp; PDFs <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/placeai-study-clock-detail.webp" alt="PlaceAI study notes and revision experience" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="2" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4-3 7-7 10-4-3-7-6-7-10V6z M9 12l2 2 4-4"/></svg></span>
                <div><span class="feature-slide-kicker">Practice under pressure</span><h3>Mock interviews &amp; assessments</h3><p>Role-based interview practice, timed assessments and actionable feedback that helps students improve attempt by attempt.</p></div>
                <ul><li>HR and technical mock interviews</li><li>Timed, proctored assessment practice</li><li>Structured feedback after each attempt</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore interview practice <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/placeai-interview-hero.webp" alt="PlaceAI mock interview experience" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="3" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 18l5-5 4 3 7-9 M17 7h3v3"/></svg></span>
                <div><span class="feature-slide-kicker">Plan your preparation</span><h3>Study tracker &amp; roadmap</h3><p>Set targets, follow milestones and keep preparation moving forward with a clear role-focused roadmap and progress view.</p></div>
                <ul><li>Daily and weekly study targets</li><li>Career roadmap milestones</li><li>Progress visibility across preparation</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore study planning <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/roadmap-board-hero.webp" alt="PlaceAI career roadmap and planning experience" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="4" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M5 21c1-5 4-7 7-7s6 2 7 7"/></svg></span>
                <div><span class="feature-slide-kicker">Build your candidate identity</span><h3>Resume &amp; profile</h3><p>Keep placement-ready profile information organized and improve the resume students present to opportunities and recruiters.</p></div>
                <ul><li>Organized student profile</li><li>Resume-readiness guidance</li><li>Skills and placement details in one place</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore profile readiness <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/placeai-students-hero.webp" alt="PlaceAI student profile and resume preparation" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="5" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 10l9-5 9 5-9 5-9-5z M6 13v5h12v-5"/></svg></span>
                <div><span class="feature-slide-kicker">Connect preparation to campus hiring</span><h3>Campus opportunities</h3><p>Check eligibility, apply and track campus applications, interviews and offers from the same connected PlaceAI journey.</p></div>
                <ul><li>Eligibility-aware campus opportunities</li><li>Application and interview tracking</li><li>Offer-stage visibility</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore campus opportunities <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/opportunity-workplace.webp" alt="PlaceAI campus opportunity workflow" loading="lazy" decoding="async"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="6" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 7h16v13H4z M8 7V4h8v3 M4 12h16 M10 12v2h4v-2"/></svg></span>
                <div><span class="feature-slide-kicker">Discover beyond campus</span><h3>Job opportunities</h3><p>Surface recent role-aligned opportunities and help students discover openings that match their degree, year and preparation.</p></div>
                <ul><li>Role-aligned opportunity discovery</li><li>Recent listings and eligibility context</li><li>Connected preparation-to-application journey</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore job opportunities <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media"><img src="/static/placeai-hero-approved-hd.webp" alt="PlaceAI job opportunity discovery experience" loading="lazy" decoding="async"></figure>
            </article>
          </div>
          <button class="feature-carousel-arrow feature-carousel-next" type="button" aria-label="Next feature" data-feature-next>›</button>

        </div>
      </section>

      <script src="/static/feature-carousel.js?v=20261201-feature-carousel1" defer></script>

      <section class="cta-section"><div class="section-shell cta-inner"><div><span>Ready for your PlaceAI workspace?</span><h2>Choose your role<br>and continue securely.</h2></div><a class="button button-light button-large" href="/get-started" data-open-get-started>Get started</a></div></section>
    </main>

    <footer class="site-footer section-shell"><a class="brand" href="#top"><span class="brand-mark"><span></span><span></span><span></span></span><span>PlaceAI</span></a><div><p>AI-assisted campus placement operating system.</p><p class="footer-location">Pune, Maharashtra, India</p></div><nav class="site-footer-quick-links" aria-label="Support"><a href="/static/help.html">Help Centre</a><a href="/static/contact.html">Contact</a></nav><span>© 2026 PlaceAI · Privacy-first campus hiring.</span></footer>
  </div>

  <div id="app-shell" class="app-shell hidden">
    <a class="placeai-skip-link" href="#app-content">Skip to workspace content</a>
    <aside class="app-sidebar">
      <div class="sidebar-brand"><a class="brand brand-light" href="/" aria-label="Return to PlaceAI home" title="PlaceAI home"><span class="brand-mark"><span></span><span></span><span></span></span><span>PlaceAI</span></a><button class="sidebar-close" data-action="toggle-sidebar" aria-label="Close sidebar">×</button></div>
      <div class="workspace-pill"><span class="workspace-avatar" id="workspace-avatar" hidden aria-hidden="true">P</span><div><small id="workspace-kind">Workspace</small><strong id="workspace-name">PlaceAI</strong></div></div>
      <nav id="app-nav" class="app-nav" aria-label="Workspace"></nav>
      <div class="sidebar-user-state" hidden aria-hidden="true"><span id="sidebar-avatar"></span><span id="sidebar-user-role"></span></div>
    </aside>
    <button class="sidebar-backdrop" id="sidebar-backdrop" type="button" data-action="toggle-sidebar" aria-label="Close navigation"></button>
    <div class="app-content-wrap">
      <header class="app-topbar"><button class="sidebar-trigger" data-action="toggle-sidebar">Menu</button><div class="topbar-context"><strong class="workspace-welcome">Welcome, <span id="sidebar-user-name"></span></strong><small>Everything you need, one clear workspace</small></div><div hidden><small id="page-eyebrow">Workspace</small><strong id="page-title">Dashboard</strong></div><div class="topbar-actions"><button class="icon-button command-launch" data-action="open-command-palette" title="Search PlaceAI" aria-label="Search PlaceAI"><svg class="command-launch-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>Search <kbd>Ctrl K</kbd></button><button class="icon-button help-centre-button" data-action="open-help-centre" title="Help Centre" aria-label="Open Help Centre"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"/><path d="M9.7 9a2.4 2.4 0 0 1 4.6 1c0 1.8-2.3 2.1-2.3 3.7"/><path d="M12 17h.01"/></svg><span>Help</span></button><button class="icon-button workspace-tool" id="announcements-button" data-view="announcements" title="Announcements" aria-label="Announcements" hidden></button><button class="icon-button workspace-tool" id="notifications-button" data-view="notifications" title="Notifications" aria-label="Notifications"><span class="notification-dot" aria-hidden="true"></span><span class="workspace-tool-label">Notifications</span><b id="notification-count" class="notification-count" aria-hidden="true">0</b></button><button class="account-trigger" type="button" data-action="toggle-account-drawer" aria-controls="account-drawer" aria-expanded="false" title="Open account menu"><span id="account-avatar" aria-hidden="true">U</span><span class="account-trigger-copy"><b>Account</b><small>Profile & privacy</small></span></button><button class="button button-primary button-small" id="context-action">New</button></div></header>
      <main id="app-content" class="app-content" tabindex="-1"><div class="loading-state"><span class="loader"></span><p>Loading your workspace…</p></div></main>
    </div>
  </div>

  <button id="account-drawer-backdrop" class="account-drawer-backdrop hidden" type="button" data-action="close-account-drawer" aria-label="Close account menu"></button>
  <aside id="account-drawer" class="account-drawer hidden" aria-label="Account menu">
    <header><div class="account-avatar-large" id="account-avatar-large" aria-hidden="true">U</div><div><strong id="account-name">User</strong><span id="account-role">Workspace member</span></div><button type="button" data-action="close-account-drawer" aria-label="Close account menu">x</button></header>
    <nav aria-label="Account settings"><button type="button" data-action="open-account-profile"><span>Profile</span><small>Personal and placement details</small></button><a href="/static/privacy.html"><span>Privacy centre</span><small>Data choices and account privacy</small></a><a href="/static/help.html"><span>Help Centre</span><small>Guides and support</small></a></nav>
    <div class="account-drawer-note"><strong>Protected workspace</strong><p>Your role and institution permissions control every record you can access.</p></div>
    <button class="account-signout" type="button" data-action="logout">Sign out</button>
  </aside>

  <div id="auth-overlay" class="modal-overlay hidden" role="dialog" aria-modal="true" aria-labelledby="auth-title" tabindex="-1">
    <div class="auth-modal">
      <button class="modal-close" data-action="close-auth" aria-label="Close">×</button>
      <div class="auth-brand-panel"><a class="brand brand-light" href="#"><span class="brand-mark"><span></span><span></span><span></span></span><span>PlaceAI</span></a><div><span class="auth-panel-kicker">Secure access</span><h2>Sign in to the workspace assigned to you.</h2><p>Choose the role provided with your PlaceAI account. Admin access is limited to approved accounts.</p></div><div class="auth-proof"><span>Verified roles</span><span>Institution data boundaries</span><span>Privacy-first candidate access</span></div></div>
      <div class="auth-form-panel">
        <div id="get-started-view" class="hidden"></div>
        <div id="login-view"><span class="section-kicker">Secure access</span><h2 id="auth-title">Sign in to PlaceAI</h2></div>
        <div id="signup-view" class="hidden"><span class="section-kicker">Account access</span><h2 id="auth-create-title">Create or request access</h2></div>
        <div id="reset-view" class="hidden"><span class="section-kicker">Account recovery</span><h2 id="auth-reset-title">Reset your password</h2><p class="form-intro">Enter your email to request a one-time reset link. For privacy, PlaceAI shows the same confirmation whether or not an account exists.</p><form id="forgot-form" class="form-stack"><label>Email address<input type="email" name="email" required autocomplete="email"></label><button class="button button-primary button-full">Send reset link</button></form><button class="text-button back-link" data-action="show-login">← Back to sign in</button></div>
      </div>
    </div>
  </div>

  <div id="generic-modal" class="modal-overlay hidden" role="dialog" aria-modal="true" aria-label="Dialog" tabindex="-1">
    <div class="generic-modal-card">
      <button class="modal-close" data-action="close-generic-modal" aria-label="Close dialog">×</button>
      <div id="generic-modal-content" class="generic-modal-content"></div>
      <div class="generic-modal-actions"><button id="generic-modal-cancel" class="button button-secondary" type="button" data-action="close-generic-modal">Cancel</button></div>
    </div>
  </div>

  <div id="command-palette" class="command-palette hidden" role="dialog" aria-modal="true" aria-labelledby="command-title">
    <button class="command-backdrop" data-action="close-command-palette" aria-label="Close search"></button>
    <section class="command-card">
      <div class="command-input-row"><span>⌕</span><input id="command-search" type="search" autocomplete="off" placeholder="Search students, companies, jobs, drives…" aria-label="Search PlaceAI"><kbd>Esc</kbd></div>
      <div class="command-meta"><strong id="command-title">Quick search</strong><span>Jump directly to authorized records and workspaces</span></div>
      <div id="command-results" class="command-results"><div class="command-hint">Type at least two characters to search your authorized PlaceAI data.</div></div>
    </section>
  </div>

  <script src="/static/app.js?v=20261124-workspace-guide1" defer></script>
  <script src="/static/opportunities.js?v=20261127-role-prep1" defer></script>
  <link rel="stylesheet" href="/static/opportunities.css?v=20261127-role-prep1">
  <link rel="stylesheet" href="/static/learning-video.css?v=20261017-full-course4">
  <link rel="stylesheet" href="/static/array-readiness.css?v=2">
  <script src="/static/array-readiness.js?v=20261122-readiness3" defer></script>
  <script src="/static/learning-video.js?v=20261123-study-targets1" defer></script>
  <link rel="stylesheet" href="/static/study-tracker.css?v=20261124-learning-visual1">
<link rel="stylesheet" href="/static/evidence-vault.css?v=20261024-zensar1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-soft-sidebar1">
  <script src="/static/study-tracker.js?v=20261124-learning-visual1" defer></script>
  <script src="/static/notes-reader.js?v=20261024-zensar1" defer></script>
  <script src="/static/learning-hub.js?v=20261124-learning-visual1" defer></script>
</body>
</html>
'''

PRIVACY_HTML = '''<!doctype html><html lang="en"><head><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="PlaceAI Privacy Policy"><title>Privacy Policy — PlaceAI</title><link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" type="image/svg+xml" href="/static/placeai-icon.svg"><link rel="stylesheet" href="/static/legal.css"><link rel="canonical" href="https://www.placeai.in/privacy">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PlaceAI">
<meta property="og:title" content="Privacy Policy — PlaceAI">
<meta property="og:description" content="PlaceAI Privacy Policy">
<meta property="og:url" content="https://www.placeai.in/privacy">
<meta property="og:image" content="https://www.placeai.in/static/placeai-hero-laptop.webp">
<meta property="og:image:alt" content="PlaceAI campus placement collaboration">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/static/selected-theme.css?v=20261111-warm2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head><body><div class="legal-shell"><header class="legal-top"><a class="legal-brand" href="/">PlaceAI</a><nav class="legal-nav" aria-label="Legal"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/acceptable-use">Acceptable Use</a><a href="/">Back to PlaceAI</a></nav></header><section class="legal-hero"><span class="legal-kicker">Legal & privacy</span><h1>Privacy Policy</h1><p>This policy explains how PlaceAI handles personal and institutional information when providing campus placement operations, applicant workflows, recruiter tools and AI-assisted features.</p><div class="legal-meta">Effective: 24 November 2026</div></section><main class="legal-card"><div class="legal-note">PlaceAI is designed for controlled institutional use. Institution-specific contractual or data-processing terms may provide additional protections and take precedence where applicable.</div><h2>1. Information we process</h2><p>Depending on your role and the features your institution enables, PlaceAI may process account and identity information; academic and student profile information; resumes and supporting documents; job applications, eligibility results, interviews, attendance and offers; recruiter and company verification information; communications, audit events and security logs; and technical information necessary to operate and secure the service.</p><h2>2. Why we process information</h2><p>We use information to authenticate users, provide role-based placement workflows, manage institution and recruiter operations, evaluate configured eligibility criteria, support interview and application workflows, send account and security communications, prevent abuse, maintain auditability, diagnose service issues and provide authorized AI-assisted analysis.</p><h2>3. Institutions and authorized users</h2><p>For institution-managed records, the relevant institution may determine why and how student or placement information is used. PlaceAI processes that information to provide the service and according to the institution's authorized configuration, applicable agreements and law. Users must only access information they are authorized to handle.</p><h2>4. AI-assisted features</h2><p>PlaceAI sends the minimum information necessary for a requested AI feature to its configured providers: OpenAI, Google Gemini or, when the free pilot is enabled, Groq. Provider availability depends on the feature and configuration. AI output is practice coaching or decision support for authorized human review, and is not a guaranteed hiring, placement or eligibility decision. Public-market roadmap evidence may be collected from public job feeds without an AI API.</p><h3>Optional live video interview practice</h3><p>When this feature is enabled and a student explicitly opts in, PlaceAI connects the student's live camera, microphone and spoken conversation to Tavus, a third-party real-time video AI provider. The provider renders an interactive AI interviewer and processes the live audiovisual session to respond. PlaceAI does not create an assessment score or save a local video recording from this optional practice call. The provider may process or retain session data according to its service configuration and privacy terms; institutions should review these settings and contractual terms before enabling this feature. The call is practice only and is not used to make hiring decisions, infer personality or score emotions from facial appearance. Students can decline the live call and continue using the existing assessment feature.</p><h3>Recorded spoken answers</h3><p>With explicit consent, descriptive answers can be recorded separately as voice and HR answers as camera-and-microphone clips. Legacy assessments may contain a single HR video. The assessment notice identifies the configured processor before recording. Switching an existing recording to Groq requires the student's updated consent. Groq processing is enabled only after its Zero Data Retention setting is verified; audio/video files are submitted for transcription, and selected video frames may be analyzed for directly visible communication observations. Speech recognition and sampled frames do not establish pronunciation accuracy, continuous-video behavior, personality, emotion, honesty or employment suitability.</p><p>The student and authorized staff in the same institution may review private recordings for 30 days. Scheduled cleanup removes expired recording bytes while reports and feedback may remain. For Gemini processing, PlaceAI requests deletion of the uploaded provider copy after analysis; the Files API also expires uploads after 48 hours. For Groq processing, inference requests use Zero Data Retention rather than persistent remote file storage. Quota limits can delay analysis; complete results appear together after every required question has been evaluated. Recordings and submitted answers are preserved while analysis is pending, subject to retention expiry.</p><h2>5. Service providers and international processing</h2><p>PlaceAI uses infrastructure and communications providers to host the application, database, transactional email and AI functionality. These providers may process information in jurisdictions outside the user's location. PlaceAI limits provider access to what is necessary to deliver and secure the service.</p><h2>6. Cookies and session information</h2><p>PlaceAI uses essential authentication and security mechanisms required to sign users in, maintain authorized sessions and protect accounts. PlaceAI does not require advertising cookies to operate the placement workspace.</p><p>If you choose Google sign-in, PlaceAI receives a verified Google account identifier, email and name to authenticate and link your account. Google sign-in does not grant PlaceAI access to Gmail messages or Drive files and does not change your assigned role.</p><p>Optional first-party page-usage analytics run only after you choose to allow them in Privacy choices. You can decline or withdraw permission at any time using the Privacy choices control. We respect browser Do Not Track and Global Privacy Control signals. Analytics use random identifiers stored as keyed hashes and omit assessment answers, recordings, passwords, full referral URLs and page query strings. Essential sign-in and security cookies continue to work when analytics are declined.</p><h2>7. Retention</h2><p>Information is retained for as long as required to provide the service, satisfy institutional instructions, preserve legitimate security and audit records, meet contractual obligations or comply with applicable law. Retention requirements may vary by institution and record type.</p><h2>8. Security</h2><p>PlaceAI uses role-based authorization, institution scoping, encrypted HTTPS transport, secure password handling, session controls, audit records, rate limiting, security headers, dependency scanning and production health checks. No online service can guarantee absolute security, so suspected security incidents should be reported promptly through the authorized PlaceAI support channel.</p><h2>9. Your choices and rights</h2><p>Users may request access, correction or other action concerning personal information through their institution where the institution manages that information, or through the PlaceAI support/access channel for platform-managed information. Requests are handled subject to identity verification, institutional responsibilities and applicable law.</p><h2>10. Student and age considerations</h2><p>PlaceAI is intended primarily for higher-education placement operations. Institutions are responsible for ensuring that accounts and student information are collected and used with the appropriate authority, notice or consent required by applicable law.</p><h2>11. Changes to this policy</h2><p>We may update this policy when the service, providers, legal requirements or data practices change. The effective date above will be updated when material revisions are published.</p><h2>12. Contact</h2><p>For privacy or data-handling questions, use the PlaceAI access/support channel or the support contact supplied by your institution. Security vulnerabilities should be reported through the process described in PlaceAI's Security Policy.</p></main><footer class="legal-footer"><span>© 2026 PlaceAI</span><span><a href="/terms">Terms</a> · <a href="/acceptable-use">Acceptable Use</a></span></footer></div></body></html>'''

TERMS_HTML = '''<!doctype html><html lang="en"><head><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="PlaceAI Terms of Use"><title>Terms of Use — PlaceAI</title><link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" type="image/svg+xml" href="/static/placeai-icon.svg"><link rel="stylesheet" href="/static/legal.css"><link rel="canonical" href="https://www.placeai.in/terms">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PlaceAI">
<meta property="og:title" content="Terms of Use — PlaceAI">
<meta property="og:description" content="PlaceAI Terms of Use">
<meta property="og:url" content="https://www.placeai.in/terms">
<meta property="og:image" content="https://www.placeai.in/static/placeai-hero-laptop.webp">
<meta property="og:image:alt" content="PlaceAI campus placement collaboration">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/static/selected-theme.css?v=20261111-warm2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head><body><div class="legal-shell"><header class="legal-top"><a class="legal-brand" href="/">PlaceAI</a><nav class="legal-nav" aria-label="Legal"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/acceptable-use">Acceptable Use</a><a href="/">Back to PlaceAI</a></nav></header><section class="legal-hero"><span class="legal-kicker">Legal & service terms</span><h1>Terms of Use</h1><p>These terms govern access to PlaceAI unless a separate written agreement with an institution or customer applies.</p><div class="legal-meta">Effective: 12 September 2026</div></section><main class="legal-card"><div class="legal-note">A signed institution or enterprise agreement may contain additional or different terms. If there is a conflict, the signed agreement controls for that customer.</div><h2>1. The service</h2><p>PlaceAI provides software for campus placement operations, student readiness, recruiter workflows, placement drives, interviews, offers, reporting, account administration and AI-assisted decision support.</p><h2>2. Authorized access</h2><p>You may use PlaceAI only through an account and role you are authorized to use. You must provide accurate information, protect credentials, comply with your institution's policies and promptly report suspected unauthorized access. Privileged accounts may be provisioned only by authorized administrators.</p><h2>3. Institution and recruiter responsibilities</h2><p>Institutions and recruiters are responsible for the lawfulness, accuracy and appropriateness of information they submit, the permissions they grant, and employment or placement decisions they make. PlaceAI provides workflow and decision-support tooling; it does not act as an employer, placement agency or guarantor of employment.</p><h2>4. AI-assisted features</h2><p>AI-generated summaries, rankings, recommendations, interview assistance and other outputs can be incomplete or inaccurate. Authorized users must independently review material outputs before relying on them. PlaceAI must not be used to make prohibited or unlawful automated decisions about individuals.</p><h2>5. Acceptable use</h2><p>You must comply with the PlaceAI Acceptable Use Policy. You may not attempt to bypass authorization controls, scrape restricted candidate information, interfere with the service, upload malicious content, impersonate another person or organization, or use PlaceAI in violation of applicable law.</p><h2>6. User and customer content</h2><p>Users and customers retain rights they hold in information they submit. They grant PlaceAI the limited rights necessary to host, process, transmit, secure and display that information to provide the service and satisfy authorized instructions.</p><h2>7. Intellectual property</h2><p>PlaceAI, its software, interfaces, branding and platform materials are protected by applicable intellectual-property laws. Except for rights expressly granted to use the service, no ownership rights are transferred.</p><h2>8. Availability and changes</h2><p>PlaceAI may modify, improve or temporarily suspend parts of the service for maintenance, security, provider outages or operational reasons. Commercial availability commitments, support levels and service-level terms apply only when stated in a separate written agreement.</p><h2>9. Account suspension</h2><p>PlaceAI may restrict or suspend access when reasonably necessary to protect users, institutions, data or infrastructure; investigate abuse; comply with law; or address material violations of these terms. Where appropriate, affected customers will be given notice and a reasonable opportunity to resolve the issue.</p><h2>10. Disclaimers</h2><p>To the extent permitted by applicable law, the service is provided on an "as available" basis unless a separate written agreement states otherwise. PlaceAI does not guarantee placement outcomes, employment offers, candidate suitability, recruiter legitimacy or uninterrupted operation.</p><h2>11. Liability</h2><p>Any liability limitations, indemnities or commercial remedies applicable to an institutional customer should be defined in that customer's signed agreement. Nothing in these public terms excludes rights or liabilities that cannot legally be excluded.</p><h2>12. Governing requirements</h2><p>Use of PlaceAI is subject to applicable law, including applicable privacy, employment, education, cybersecurity and data-protection requirements. Customer-specific governing-law and dispute-resolution terms may be set in signed commercial agreements.</p><h2>13. Changes</h2><p>We may update these terms as PlaceAI evolves. Material changes will be reflected by a revised effective date and, where required, additional notice.</p><h2>14. Contact</h2><p>Questions about these terms should be raised through the PlaceAI access/support channel or the support contact supplied by your institution.</p></main><footer class="legal-footer"><span>© 2026 PlaceAI</span><span><a href="/privacy">Privacy</a> · <a href="/acceptable-use">Acceptable Use</a></span></footer></div></body></html>'''

ACCEPTABLE_USE_HTML = '''<!doctype html><html lang="en"><head><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="PlaceAI Acceptable Use Policy"><title>Acceptable Use — PlaceAI</title><link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" type="image/svg+xml" href="/static/placeai-icon.svg"><link rel="stylesheet" href="/static/legal.css"><link rel="canonical" href="https://www.placeai.in/acceptable-use">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PlaceAI">
<meta property="og:title" content="Acceptable Use — PlaceAI">
<meta property="og:description" content="PlaceAI Acceptable Use Policy">
<meta property="og:url" content="https://www.placeai.in/acceptable-use">
<meta property="og:image" content="https://www.placeai.in/static/placeai-hero-laptop.webp">
<meta property="og:image:alt" content="PlaceAI campus placement collaboration">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/static/selected-theme.css?v=20261111-warm2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head><body><div class="legal-shell"><header class="legal-top"><a class="legal-brand" href="/">PlaceAI</a><nav class="legal-nav" aria-label="Legal"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/acceptable-use">Acceptable Use</a><a href="/">Back to PlaceAI</a></nav></header><section class="legal-hero"><span class="legal-kicker">Platform safeguards</span><h1>Acceptable Use Policy</h1><p>This policy protects students, institutions, recruiters and the PlaceAI service from misuse.</p><div class="legal-meta">Effective: 12 September 2026</div></section><main class="legal-card"><h2>1. Use only authorized data</h2><p>Do not access, upload, export, share or process candidate, institution or recruiter information unless you are authorized to do so. Do not use PlaceAI to create a public candidate directory or bypass institution access controls.</p><h2>2. Protect accounts and credentials</h2><p>Do not share privileged credentials, reuse another user's account, defeat authentication or session controls, probe another tenant, or attempt to obtain passwords, reset tokens, API keys or other secrets.</p><h2>3. No harmful or unlawful activity</h2><p>Do not use PlaceAI for malware, phishing, fraud, harassment, unlawful surveillance, unauthorized scraping, denial-of-service activity, credential attacks, security-control bypasses or any activity that violates applicable law.</p><h2>4. Fair and lawful placement decisions</h2><p>Do not use PlaceAI or its AI features to make unlawful discriminatory decisions. Institutions and recruiters remain responsible for lawful, human-reviewed hiring and placement practices and for independently validating material AI-assisted outputs.</p><h2>5. Recruiter integrity</h2><p>Recruiters must accurately represent their identity, organization, opportunities, compensation and hiring process. False company information, deceptive jobs, unauthorized fee collection, impersonation or misleading placement claims are prohibited.</p><h2>6. Student integrity</h2><p>Students must not intentionally falsify academic records, identity documents, resumes, certifications, application information or interview-related records. Institutions may apply their own disciplinary policies in addition to this policy.</p><h2>7. Platform integrity</h2><p>Do not reverse engineer protected components where prohibited by law, automate excessive requests, circumvent rate limits, interfere with monitoring, exploit vulnerabilities, or use the service in a manner that materially degrades availability for others.</p><h2>8. AI inputs and outputs</h2><p>Do not submit confidential information to AI-assisted features unless its use is authorized for that workflow. AI output must not be presented as verified fact without appropriate human review.</p><h2>9. Enforcement</h2><p>PlaceAI may investigate suspected violations and may restrict access where necessary to protect users, data or infrastructure. Serious violations may be reported to the relevant institution, customer or lawful authority when required.</p><h2>10. Reporting concerns</h2><p>Report suspected abuse, unauthorized access, fraudulent recruiter activity or security issues through the authorized PlaceAI support channel or your institution's placement team.</p></main><footer class="legal-footer"><span>© 2026 PlaceAI</span><span><a href="/privacy">Privacy</a> · <a href="/terms">Terms</a></span></footer></div></body></html>'''

MOCK_INTERVIEW_HTML = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="PlaceAI Secure Placement Assessment — role-aligned, proctored campus assessment with section controls, integrity monitoring and question-level performance analysis.">
  <meta name="theme-color" content="#001C49">
  <title>PlaceAI — Secure Placement Assessment</title>
  <link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" type="image/svg+xml" href="/static/placeai-icon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/api-errors.css">
  <link rel="stylesheet" href="/static/mock-interview.css?v=20261127-photo-placement1">
  <link rel="stylesheet" href="/static/brand.css">
  <link rel="stylesheet" href="/static/ui-fixes.css">
<link rel="canonical" href="https://www.placeai.in/mock-interview">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PlaceAI">
<meta property="og:title" content="PlaceAI — Secure Placement Assessment">
<meta property="og:description" content="PlaceAI Secure Placement Assessment — role-aligned, proctored campus assessment with section controls, integrity monitoring and question-level performance analysis.">
<meta property="og:url" content="https://www.placeai.in/mock-interview">
<meta property="og:image" content="https://www.placeai.in/static/placeai-hero-approved-hd.webp">
<meta property="og:image:alt" content="PlaceAI campus placement collaboration">
<meta name="twitter:card" content="summary_large_image">
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="/static/selected-theme.css?v=20261127-photo-placement1">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head>
<body>
<header class="topbar">
  <a class="brand" href="/"><span class="brand-mark"><i></i><i></i><i></i></span><span>PlaceAI</span></a>
  <div class="top-actions">
    <a href="/">Back to PlaceAI</a>
  </div>
</header>

<main class="shell">
  <section class="hero assessment-hero assessment-photo-hero" aria-label="Mock Interview Coach">
    <div class="hero-copy">
      <h1>Mock Interview Coach</h1>
      <p>Practice your answers. Build confidence.</p>
    </div>
  </section>

  <div id="preview-banner" class="preview-banner hidden"><strong>Assessment preview</strong><span>This preview uses sample assessment data. Camera, screen-share and on-device proctoring checks run when you grant permission; no biometric identity matching is performed.</span></div>
  <div id="auth-state" class="notice">Checking your student session…</div>

  <section id="live-coach" class="panel live-coach" aria-labelledby="live-coach-title" hidden>
    <header class="live-coach-intro">
      <div><span class="live-coach-eyebrow">Optional · face-to-face practice</span>
        <h2 id="live-coach-title">Meet your AI interviewer</h2>
        <p>Speak with a responsive, on-screen interviewer who listens to your answers and asks follow-up questions. This is a real-time video call, separate from the scored, proctored placement assessment below.</p>
      </div>
      <span class="live-coach-chip">Live video practice</span>
    </header>
    <form id="live-coach-form" class="live-coach-form">
      <label>Role you're preparing for
        <input id="live-coach-role" type="text" maxlength="80" minlength="2" required autocomplete="off" placeholder="e.g. Software Engineer Intern">
      </label>
      <label>Interview focus
        <select id="live-coach-focus"><option value="balanced">Balanced</option><option value="technical">Technical</option><option value="behavioral">Behavioral</option><option value="hr">HR and communication</option></select>
      </label>
      <label>Conversation language
        <select id="live-coach-language"><option value="english">English</option><option value="hinglish">Hinglish</option><option value="hindi">Hindi</option></select>
      </label>
      <label class="live-coach-consent"><input id="live-coach-consent" type="checkbox" required>
        <span>I understand this optional practice uses my camera, microphone and conversation with the third-party real-time video provider Tavus. I consent to that processing. It is not a proctored exam or a hiring decision; provider data handling follows its policies. No PlaceAI assessment score is generated from this call.</span>
      </label>
      <video id="live-coach-preview" class="live-coach-preview" autoplay muted playsinline aria-label="Camera permission check preview" hidden></video>
      <div class="live-coach-actions">
        <button id="live-coach-start" class="button primary" type="submit" disabled>Start face-to-face interview</button>
        <p id="live-coach-status" class="live-coach-status" role="status" aria-live="polite">Sign in with your student account to check live video availability.</p>
      </div>
    </form>
    <div id="live-coach-room" class="live-coach-room" hidden>
      <iframe id="live-coach-frame" class="live-coach-frame" title="Live AI interviewer video conversation"
        allow="camera; microphone; autoplay; fullscreen" referrerpolicy="no-referrer"></iframe>
      <div class="live-coach-call-controls"><span>Private practice · not scored · <strong id="live-coach-timer" role="timer" aria-label="Time remaining">10:00</strong> remaining</span>
        <button id="live-coach-end" class="button secondary" type="button">End interview</button></div>
    </div>
  </section>

  <section id="setup-panel" class="panel hidden">
    <div class="panel-head">
      <div><span class="step">01 · Assessment setup</span><h2>Prepare your placement assessment</h2><p>PlaceAI builds the assessment from the selected opportunity, role requirements and the institution's standardized placement blueprint.</p></div>
      <span class="status-pill">Standardized blueprint</span>
    </div>

    <div class="setup-layout">
      <div>
        <form id="setup-form" class="setup-form"><input type="hidden" value="15" data-legacy-practice-max aria-hidden="true"><input type="hidden" name="difficulty" value="mixed" aria-hidden="true">
          <label>Target opportunity
            <select id="job-select" name="job_id" required><option value="">Loading opportunities…</option></select>
          </label>
          <div class="locked-setting">
            <span>Assessment configuration</span>
            <strong>Standardized placement assessment</strong>
            <small>Coverage, section sequence, difficulty and timing are controlled by the assigned assessment blueprint.</small>
          </div>
          <button class="button primary button-wide" type="submit">Continue to secure system check</button>
        </form>

        <div class="assessment-policy">
          <strong>Secure assessment rules</strong>
          <ul>
            <li>Questions are delivered one at a time and cannot be revisited after moving forward.</li>
            <li>Question content is protected and candidate-watermarked during the assessment.</li>
            <li>Copy/paste, tab switching, full-screen exits, screen-share interruption and supported multi-monitor signals are monitored.</li>
            <li>Camera proctoring checks candidate presence, multiple-person events and visible mobile-phone signals.</li>
            <li>Repeated confirmed integrity warnings can automatically submit the assessment for institutional review.</li>
          </ul>
        </div>
      </div>

      <aside class="blueprint-card">
        <div class="blueprint-title"><span>Assessment map</span><strong>Section-based structure</strong></div>
        <div id="blueprint-list" class="blueprint-list"></div>
        <div class="blueprint-total"><span>Coverage is standardized by role and assessment blueprint.</span><b>10 sections</b></div>
      </aside>
    </div>
  </section>

  <section id="system-panel" class="panel hidden">
    <div class="panel-head">
      <div><span class="step">02 · Secure preflight</span><h2>System &amp; proctoring check</h2><p>Camera, microphone, entire-screen sharing, on-device proctoring, active presence and secure-browser controls must pass before the assessment can begin.</p></div>
      <span id="system-status-pill" class="status-pill neutral">Not checked</span>
    </div>

    <div class="system-grid">
      <div>
        <div class="camera-card">
          <video id="camera-preview" playsinline muted></video>
          <div id="camera-placeholder" class="camera-placeholder"><span>Camera preview</span><small>Your camera feed appears here after permission is granted.</small></div>
          <div class="camera-footer"><span id="device-label">No media access yet</span><span class="live-indicator hidden" id="camera-live">LIVE</span></div>
        </div>
        <div class="liveness-card">
          <div><span class="card-kicker">Active liveness</span><strong id="liveness-title">Not started</strong><small id="liveness-help">Run the system check first. PlaceAI will then verify one-person presence and live movement before entry.</small></div>
          <button id="run-liveness" class="button secondary" type="button" disabled>Run liveness check</button>
        </div>
      </div>

      <div class="checks-card">
        <div class="check-row" data-check="browser"><span class="check-icon">1</span><div><strong>Supported browser</strong><small>Required secure-browser capabilities</small></div><b>Checking</b></div>
        <div class="check-row" data-check="camera"><span class="check-icon">2</span><div><strong>Camera access</strong><small>Continuous candidate and object monitoring</small></div><b>Required</b></div>
        <div class="check-row" data-check="microphone"><span class="check-icon">3</span><div><strong>Microphone access</strong><small>Required for interview and monitored stages</small></div><b>Required</b></div>
        <div class="check-row" data-check="screen"><span class="check-icon">4</span><div><strong>Entire-screen sharing</strong><small>Screen-share interruption is an integrity event</small></div><b>Required</b></div>
        <div class="check-row" data-check="proctor"><span class="check-icon">5</span><div><strong>On-device proctor model</strong><small>Person-count and mobile-phone object detection</small></div><b>Required</b></div>
        <div class="check-row" data-check="liveness"><span class="check-icon">6</span><div><strong>Active presence check</strong><small>Candidate presence plus live movement challenge</small></div><b>Required</b></div>
        <div class="check-row" data-check="fullscreen"><span class="check-icon">7</span><div><strong>Full-screen mode</strong><small>Full-screen exits generate warnings</small></div><b>Required</b></div>
        <div class="check-row" data-check="monitor"><span class="check-icon">8</span><div><strong>Single-monitor check</strong><small>Blocks known extended-display configurations where supported</small></div><b>Checking</b></div>
        <div class="check-row" data-check="clipboard"><span class="check-icon">9</span><div><strong>Clipboard control</strong><small>Copy, paste and context-menu actions are restricted</small></div><b>Enabled</b></div>
        <div class="check-row" data-check="visibility"><span class="check-icon">10</span><div><strong>Focus monitoring</strong><small>Tab and window changes are recorded</small></div><b>Enabled</b></div>
      </div>
    </div>

    <div class="consent-row">
      <label class="consent"><input id="consent-check" type="checkbox"><span>I understand that this proctored assessment uses camera, microphone, entire-screen sharing, full-screen/focus monitoring and on-device object detection for integrity signals. Confirmed warnings are recorded for institutional review. I consent to recording my spoken answers, including camera-and-microphone HR answers, and sending my face, voice and answers to Google Gemini for communication and answer-quality feedback. PlaceAI keeps recordings private for 30 days for me and authorized institution staff. Analysis can continue after submission; the complete result appears together after all sections are ready. This is practice feedback for human review.</span></label>
      <div class="system-actions"><button id="run-check" class="button secondary" type="button">Run system check</button><button id="start-assessment" class="button primary" type="button" disabled>Start proctored assessment</button></div>
    </div>
  </section>

  <section id="interview-panel" class="assessment-shell hidden">
    <aside class="assessment-sidebar">
      <div class="proctor-header">
        <div><span class="proctor-dot"></span><strong>PROCTORED TEST</strong></div>
        <span id="integrity-warning-badge">0 / 4 warnings</span>
      </div>

      <div class="assessment-brand">
        <span class="eyebrow">Live assessment</span>
        <strong id="interview-title">Placement simulation</strong>
        <small id="interview-context"></small>
      </div>

      <div class="timer-card compact-timer">
        <div><span>Total remaining</span><strong id="total-timer">01:45:00</strong></div>
        <div class="progress-track"><i id="total-progress"></i></div>
      </div>

      <div class="assessment-camera-card">
        <video id="assessment-camera" playsinline muted></video>
        <div class="assessment-camera-meta">
          <span><i class="camera-status-dot"></i> Camera live</span>

        </div>
      </div>

      <div class="palette-head">
        <div><strong>Question navigator</strong><small>Forward-only assessment</small></div>
        <span id="palette-progress">0 / 50</span>
      </div>
      <nav id="section-nav" class="section-nav question-navigator" aria-label="Assessment question status"></nav>
      <div class="palette-legend" aria-label="Question status legend">
        <span><i class="legend-dot attempted"></i>Attempted</span>
        <span><i class="legend-dot current"></i>Current</span>
        <span><i class="legend-dot unattempted"></i>Not attempted</span>
      </div>

      <div class="integrity-summary">
        <span><i class="integrity-dot"></i> Secure monitoring active</span>
        <small id="integrity-count">0 integrity events</small>
      </div>
    </aside>

    <div class="assessment-main">
      <div id="proctor-warning-banner" class="proctor-warning-banner hidden" role="alert" aria-live="assertive">
        <div><span>Integrity warning</span><strong id="proctor-warning-title">Proctoring event detected</strong><small id="proctor-warning-detail"></small></div>
        <b id="proctor-warning-count">1 / 4</b>
      </div>

      <div class="assessment-toolbar">
        <div><span id="section-label">Section</span><strong id="question-progress">Question 1 of 50</strong></div>
        <div class="toolbar-right">
          <div class="section-clock"><small>Section</small><span id="section-timer">12:00</span></div>
          <span class="forward-badge">Forward-only</span>
          <span class="proctor-live-badge" title="Camera and exam activity monitoring"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="currentColor"/></svg> <b id="camera-proctor-status">Monitoring active</b></span>
        </div>
      </div>

      <div class="question-stage">
        <div class="question-badges"><span id="question-section" class="category"></span><span id="question-difficulty" class="category"></span><span class="category secure-question">Protected question</span></div>
        <div id="question-canvas-wrap" class="protected-question">
          <p id="question-text" class="readable-question"></p><small id="question-watermark" class="question-watermark"></small>
        </div>
        <p id="question-guidance" class="question-guidance">Read the question and choose your answer. Save the current response, then use Save &amp; Next to permanently move forward.</p>
        <div id="answer-area" class="answer-area"></div>
      </div>

      <div class="assessment-actionbar">
        <div>
          <span id="autosave-state">Response not saved</span>
          <small>Once you move forward, this question cannot be reopened.</small>
        </div>
        <div class="assessment-action-buttons">
          <button id="save-question" class="button secondary" type="button">Save answer</button>
          <button id="next-question" class="button primary" type="button">Save &amp; Next</button>
        </div>
      </div>
    </div>
  </section>

  <section id="analysis-panel" class="panel analysis-panel hidden">
    <div class="analysis-head">
      <div class="analysis-spinner" aria-hidden="true"><i></i><i></i><i></i></div>
      <div><span class="step">03 · Deep answer analysis</span><h2>PlaceAI is grading every response</h2><p id="analysis-message">Checking system-graded answers and preparing question-level AI evaluation.</p></div>
    </div>
    <div class="analysis-steps">
      <div class="analysis-step active" data-analysis-step="objective"><span>01</span><div><strong>Objective grading</strong><small>Compare MCQ responses with protected server-side answer keys.</small></div><b>Running</b></div>
      <div class="analysis-step" data-analysis-step="subjective"><span>02</span><div><strong>AI answer evaluation</strong><small>Score each open-ended response for correctness, relevance, reasoning and completeness.</small></div><b>Queued</b></div>
      <div class="analysis-step" data-analysis-step="sections"><span>03</span><div><strong>Section analytics</strong><small>Aggregate question scores without hiding weak sections behind a single average.</small></div><b>Queued</b></div>
      <div class="analysis-step" data-analysis-step="plan"><span>04</span><div><strong>Coaching report</strong><small>Build corrections, ideal approaches, weak-topic diagnosis and next-practice actions.</small></div><b>Queued</b></div>
    </div>
    <div class="analysis-note"><strong>No instant guessed score.</strong><span>All section results appear together after answer grading and HR video analysis are complete. If AI evaluation fails, PlaceAI withholds the final score instead of fabricating one.</span></div>
    <div class="form-actions"><button id="retry-analysis" class="button secondary hidden" type="button">Retry analysis</button><button id="return-to-setup" class="button secondary hidden" type="button">Return to assessment setup</button></div>
  </section>

  <section id="result-panel" class="panel result-panel hidden">
    <div class="panel-head result-head">
      <div><span class="step">04 · Assessment intelligence</span><h2>Complete performance report</h2><p>Answer-key correctness, sandbox-executed coding, AI-evaluated descriptive answers and integrity signals are shown separately.</p></div>
      <div class="score-badge"><strong id="overall-score">—</strong><span>/100 IRI</span></div>
    </div>

    <div id="analysis-status-banner" class="result-alert hidden"></div>

    <section id="hr-video-report" class="result-section hidden">
      <div class="result-section-head"><div><span class="card-kicker">Recorded HR answers</span><h3>Your communication and answer feedback</h3></div></div>
      <p id="hr-video-summary"></p>
      <p id="hr-playback-status" class="disclaimer" role="status"></p>
      <button id="load-hr-recording" type="button" class="button secondary">Load private recording</button>
      <video id="hr-result-video" class="hidden" controls playsinline preload="none" aria-label="Your private HR answer recording" style="width:100%;max-height:480px"></video>
    </section>

    <div class="result-hero-grid">
      <article class="report-card performance">
        <span>Interview Readiness Index</span>
        <strong id="report-iri">—</strong>
        <p id="overall-feedback">Complete the assessment to generate evidence-based coaching.</p>
        <div class="grading-method"><span>Grading</span><b id="grading-method-label">Answer key + sandbox + question-level AI</b></div>
      </article>
      <article class="report-card integrity">
        <span>Assessment integrity</span>
        <strong id="integrity-status">Review ready</strong>
        <p id="integrity-summary-text">Integrity events are surfaced for human review and are not treated as proof of misconduct.</p>
        <div class="integrity-result-meta"><span>Warnings</span><b id="result-warning-count">0 / 4</b></div>
      </article>
    </div>

    <div class="score-summary-grid">
      <article class="score-stat"><span>Total</span><strong id="summary-total">—</strong><small>questions</small></article>
      <article class="score-stat"><span>Correct / strong</span><strong id="summary-correct">—</strong><small>responses</small></article>
      <article class="score-stat partial"><span>Partial / acceptable</span><strong id="summary-partial">—</strong><small>responses</small></article>
      <article class="score-stat wrong"><span>Incorrect / weak</span><strong id="summary-incorrect">—</strong><small>responses</small></article>
      <article class="score-stat insufficient"><span>Unanswered / insufficient</span><strong id="summary-insufficient">—</strong><small>responses</small></article>
      <article class="score-stat"><span>Objective accuracy</span><strong id="summary-objective">—</strong><small>system graded</small></article>
      <article class="score-stat"><span>Open-ended average</span><strong id="summary-subjective">—</strong><small>AI + relevance gate</small></article>
      <article class="score-stat"><span>Coding tests</span><strong id="summary-coding">—</strong><small>passed / total</small></article>
    </div>

    <section id="integrity-report-panel" class="result-section integrity-report-section">
      <div class="result-section-head">
        <div><span class="card-kicker">Proctoring evidence</span><h3>Integrity timeline</h3><p>Browser, camera and AI-vision signals are recorded separately from academic performance.</p></div>
        <div class="integrity-institution"><span>Institution</span><strong id="integrity-institution-name">—</strong></div>
      </div>
      <div id="integrity-termination-note" class="integrity-termination-note hidden"></div>
      <div id="integrity-event-list" class="integrity-event-list"></div>
    </section>

    <section class="result-section">
      <div class="result-section-head"><div><span class="card-kicker">Section performance</span><h3>Where the score came from</h3></div><p>No section is hidden behind the overall score.</p></div>
      <div class="section-table-wrap">
        <table class="section-table">
          <thead><tr><th>Section</th><th>Score</th><th>Correct/Strong</th><th>Partial</th><th>Wrong/Weak</th><th>Insufficient</th><th>Evaluated</th></tr></thead>
          <tbody id="section-performance"></tbody>
        </table>
      </div>
    </section>

    <section class="result-section">
      <div class="result-section-head"><div><span class="card-kicker">Competency profile</span><h3>Section score distribution</h3></div></div>
      <div id="dimension-grid" class="dimension-grid"></div>
    </section>

    <div class="two-col result-coaching">
      <article class="feedback-box good"><h3>Strongest areas</h3><ul id="strength-list"></ul></article>
      <article class="feedback-box"><h3>Highest-value improvements</h3><ul id="improvement-list"></ul></article>
    </div>
    <div class="two-col">
      <article class="feedback-box"><h3>Weak topics to revise</h3><ul id="weak-topic-list"></ul></article>
      <article class="feedback-box good"><h3>Next practice plan</h3><ol id="practice-plan-list"></ol></article>
    </div>

    <section class="result-section question-review-section">
      <div class="result-section-head">
        <div><span class="card-kicker">Question-level report</span><h3>Review every answer</h3><p>See your response, verdict, score, correct answer or AI reasoning, missing points and a stronger approach.</p></div>
        <div class="review-filters" id="review-filters">
          <button class="review-filter active" type="button" data-review-filter="all">All</button>
          <button class="review-filter" type="button" data-review-filter="correct">Correct / strong</button>
          <button class="review-filter" type="button" data-review-filter="partial">Partial</button>
          <button class="review-filter" type="button" data-review-filter="incorrect">Wrong / weak</button>
          <button class="review-filter" type="button" data-review-filter="insufficient">Insufficient</button>
        </div>
      </div>
      <div id="answer-feedback" class="answer-feedback detailed-feedback"></div>
    </section>

    <p id="result-disclaimer" class="disclaimer"></p>
    <p id="report-email-status" class="disclaimer" role="status"></p>
    <div class="form-actions result-actions">
      <button id="retry-analysis-result" class="button secondary hidden" type="button">Retry incomplete AI analysis</button>
      <button class="button primary" id="practice-again" type="button">Return to assessment setup</button>
    </div>
  </section>

  <section id="history-panel" class="panel hidden">
    <div class="panel-head"><div><span class="step">Progress</span><h2>Previous attempts</h2><p>Track improvement across role-specific simulations.</p></div></div>
    <div id="history-list" class="history-list"></div>
  </section>
</main>

<div id="integrity-overlay" class="integrity-overlay hidden" role="dialog" aria-modal="true">
  <div class="integrity-dialog">
    <span class="card-kicker">Assessment paused</span>
    <h2 id="integrity-overlay-title">Secure full-screen was interrupted</h2>
    <p id="integrity-overlay-text">This event has been added to the integrity timeline. Restore the secure environment to continue.</p>
    <div class="integrity-warning-meter">Warning <strong id="overlay-warning-number">1</strong> of <strong>4</strong></div>
    <button id="restore-secure-mode" class="button primary" type="button">Restore secure mode</button>
  </div>
</div>

<div id="toast" class="toast hidden" role="status" aria-live="polite"></div>
<script src="/static/api-errors.js" defer></script>
<script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.es2017.min.js" defer></script>
<script src="https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.3/dist/coco-ssd.min.js" defer></script>
<script src="/static/mock-interview.js?v=20261124-live-avatar1" defer></script>
<script src="/static/live-interview.js?v=20261124-live-avatar2" defer></script>
</body>
</html>
'''

NOT_FOUND_HTML = '''<!doctype html>
<html lang="en"><head><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found — PlaceAI</title><link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" href="/static/placeai-icon.svg"><link rel="stylesheet" href="/static/legal.css"><link rel="stylesheet" href="/static/selected-theme.css?v=20261111-warm2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head>
<body><div class="legal-shell"><header class="legal-top"><a class="legal-brand" href="/">PlaceAI</a></header><main class="legal-card"><p>404 · Page not found</p><h1>Let’s get you back to PlaceAI.</h1><p>This page may have moved, or the address may be incomplete. Your account and saved assessments are unaffected.</p><p><a href="/">Open PlaceAI</a> · <a href="/mock-interview">Open Interview Intelligence</a> · <a href="/static/contact.html">Contact support</a></p></main></div></body></html>
'''
