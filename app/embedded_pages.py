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
<link rel="stylesheet" href="/static/privacy-preferences.css?v=20261202-blue-surfaces"><script src="/static/privacy-preferences.js" defer></script>
<link rel="stylesheet" href="/static/selected-theme.css?v=20261202-action-palette">
<link rel="stylesheet" href="/static/workspace-topnav.css?v=20261202-blue-surfaces">
<link rel="stylesheet" href="/static/access-portal.css?v=20261202-sidebar-art">
  <link rel="stylesheet" href="/static/learning-hub.css?v=20261023-notes2">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-soft-sidebar1">
<link rel="stylesheet" href="/static/public-resources-preview.css?v=20261207">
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
        <a href="/static/resources.html">Resources</a>\n        <a href="/static/help.html">Help &amp; Support</a>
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

          <div class="hero-product">
            <figure class="hero-photo-card hero-photo-card--cutout">
              <img src="/static/placeai-hero-cutout.webp" alt="University students collaborating around a laptop" width="1254" height="1254" loading="eager" fetchpriority="high">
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


      <section id="public-resources" class="public-resources-section section-shell" aria-labelledby="public-resources-title">
        <div class="public-resources-heading"><span class="section-kicker">Open PlaceAI field guides</span><h2 id="public-resources-title">Learn the methodology before you sign in.</h2></div>
        <p class="public-resources-intro">Public, practical guidance on placement readiness, ATS resumes, mock interviews and explainable candidate shortlisting. These pages are available without an account.</p>
        <ol class="public-resource-grid">
          <li class="public-resource-card"><span class="public-resource-index" aria-hidden="true">01</span><h3>Placement readiness</h3><p>Turn skills, evidence, eligibility and application execution into a repeatable preparation system.</p><a href="/static/campus-placement-readiness-guide.html">Read the guide <span aria-hidden="true">→</span></a></li>
          <li class="public-resource-card"><span class="public-resource-index" aria-hidden="true">02</span><h3>ATS resume evidence</h3><p>Build a parsable, role-aligned resume around evidence instead of a made-up universal score.</p><a href="/static/ats-resume-evidence-guide.html">Read the guide <span aria-hidden="true">→</span></a></li>
          <li class="public-resource-card"><span class="public-resource-index" aria-hidden="true">03</span><h3>Mock interview practice</h3><p>Use deliberate practice, structured reasoning and actionable feedback rather than memorized scripts.</p><a href="/static/mock-interview-practice-guide.html">Read the guide <span aria-hidden="true">→</span></a></li>
          <li class="public-resource-card"><span class="public-resource-index" aria-hidden="true">04</span><h3>Candidate shortlisting</h3><p>Use explicit criteria, inspectable evidence, uncertainty and human review for campus hiring.</p><a href="/static/campus-hiring-shortlisting-guide.html">Read the guide <span aria-hidden="true">→</span></a></li>
        </ol>
        <p class="public-resource-hub-link"><a href="/static/resources.html">Open the full resource hub <span aria-hidden="true">→</span></a></p>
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
            <div class="nutshell-item"><span class="nutshell-icon nutshell-brand-reference nutshell-india-lion" data-icon="built-india" aria-hidden="true"><img class="make-india-upload-mark" src="/static/placeai-make-india-approved.webp" alt="Make In India lion" loading="eager" decoding="async"></span><strong>Make In India</strong></div>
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
              <figure class="feature-slide-media"><img src="/static/placeai-notes-preview-source.png" alt="PlaceAI study notes and revision experience" loading="lazy" decoding="async"><img src="data:image/webp;base64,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pLpLoefzq5q4hUaw1tXPyQBew6/HAIJNmw2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NhCUU+pAMjmByNd7LbpbTfHXbp38Ri7R2oEmzYbNane+GzWp3vhs1qd74bNane+GzWp3vhs1qd74bNane+GwhV2aml11MUjecLfGutT/l3/rmfGeygBVeTZsNmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDYQyIaJGQSXQ8/tS/HeTk8n0xTiBLryq8mzYbNane+GzWp3vhs1qd74bNane+GzWp3vhs1qd74bNane+GwhTHyRJDIAuXvbeg5Mer3RJMBeKqXFQ62q6ktfCkJAkfRowrZVFy+jkqTZsNmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98NmtTvfDZrU73w2a1O98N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" alt="" aria-hidden="true" style="position:absolute;inset:0;pointer-events:none;"></figure>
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
              <figure class="feature-slide-media feature-slide-photo"><img src="/static/placeai-resume-carousel.webp" alt="Student holding a resume with a profile photo" width="1448" height="1086"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="5" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M3 10l9-5 9 5-9 5-9-5z M6 13v5h12v-5"/></svg></span>
                <div><span class="feature-slide-kicker">Connect preparation to campus hiring</span><h3>Campus opportunities</h3><p>Check eligibility, apply and track campus applications, interviews and offers from the same connected PlaceAI journey.</p></div>
                <ul><li>Eligibility-aware campus opportunities</li><li>Application and interview tracking</li><li>Offer-stage visibility</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore campus opportunities <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media feature-slide-photo"><img src="/static/placeai-campus-carousel.webp" alt="Students meeting a recruiter at a campus placement drive" width="1448" height="1086"></figure>
            </article>

            <article class="feature-slide" data-feature-slide="6" hidden>
              <div class="feature-slide-copy">
                <span class="feature-slide-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 7h16v13H4z M8 7V4h8v3 M4 12h16 M10 12v2h4v-2"/></svg></span>
                <div><span class="feature-slide-kicker">Discover beyond campus</span><h3>Job opportunities</h3><p>Surface recent role-aligned opportunities and help students discover openings that match their degree, year and preparation.</p></div>
                <ul><li>Role-aligned opportunity discovery</li><li>Recent listings and eligibility context</li><li>Connected preparation-to-application journey</li></ul>
                <a class="feature-slide-cta" href="/get-started" data-open-get-started>Explore job opportunities <span aria-hidden="true">→</span></a>
              </div>
              <figure class="feature-slide-media feature-slide-photo"><img src="/static/placeai-job-carousel.webp" alt="Graduate browsing job listings on a laptop" width="1448" height="1086"></figure>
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
      <header class="app-topbar"><button class="sidebar-trigger" data-action="toggle-sidebar">Menu</button><div class="topbar-context"><strong class="workspace-welcome">Welcome, <span id="sidebar-user-name"></span></strong></div><div hidden><small id="page-eyebrow">Workspace</small><strong id="page-title">Dashboard</strong></div><div class="topbar-actions"><button class="icon-button command-launch" data-action="open-command-palette" title="Search PlaceAI" aria-label="Search PlaceAI"><svg class="command-launch-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>Search <kbd>Ctrl K</kbd></button><button class="icon-button workspace-tool" id="announcements-button" data-view="announcements" title="Announcements" aria-label="Announcements" hidden></button><button class="icon-button workspace-tool" id="notifications-button" data-view="notifications" title="Notifications" aria-label="Notifications"><span class="notification-dot" aria-hidden="true" hidden></span></button><div class="account-menu">
        <button class="account-trigger" type="button" data-action="toggle-account-drawer" aria-controls="account-drawer" aria-expanded="false" aria-label="Account menu"><span id="account-avatar" aria-hidden="true">U</span><span class="account-trigger-copy"><b id="account-name">Account</b></span><svg class="account-trigger-caret" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg></button>
        <aside id="account-drawer" class="account-drawer hidden" aria-label="Account menu" aria-hidden="true">
          <nav aria-label="Account settings">
            <button type="button" data-action="open-account-profile">Profile</button>
            <a href="/privacy">Privacy Centre</a>
            <a href="/static/help.html">Help Centre</a>
            <button type="button" data-view="approvals" hidden>Profile approvals</button>
          </nav>
          <button class="account-signout" type="button" data-action="logout">Sign out</button>
        </aside>
      </div><button class="button button-primary button-small" id="context-action">New</button></div></header>
      <main id="app-content" class="app-content" tabindex="-1"><div class="loading-state"><span class="loader"></span><p>Loading your workspace…</p></div></main>
    </div>
  </div>

  <div id="auth-overlay" class="modal-overlay hidden" role="dialog" aria-modal="true" aria-labelledby="auth-title" tabindex="-1">
    <a class="auth-home-brand" href="/" aria-label="PlaceAI home">
      <img src="/static/placeai-logo.png" alt="" width="2048" height="712">
    </a>
    <div class="auth-modal">
      <button class="modal-close" data-action="close-auth" aria-label="Close">×</button>
      <div class="auth-form-panel">
        <div id="get-started-view" class="hidden"></div>
        <div id="login-view"><h2 id="auth-title">Sign in to PlaceAI</h2></div>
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

  <script src="/static/app.js?v=20261204-labs-release-gate" defer></script>
  <script src="/static/opportunities.js?v=20261127-role-prep1" defer></script>
  <link rel="stylesheet" href="/static/opportunities.css?v=20261127-role-prep1">
  <link rel="stylesheet" href="/static/learning-video.css?v=20261017-full-course4">
  <link rel="stylesheet" href="/static/array-readiness.css?v=2">
  <script src="/static/array-readiness.js?v=20261122-readiness3" defer></script>
  <script src="/static/learning-video.js?v=20261123-study-targets1" defer></script>
  <link rel="stylesheet" href="/static/study-tracker.css?v=20261203-study-dialogs">
<link rel="stylesheet" href="/static/evidence-vault.css?v=20261204-labs-release-gate">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261202-sidebar-art">
  <script src="/static/study-tracker.js?v=20261203-study-dialogs" defer></script>
  <script src="/static/notes-reader.js?v=20261024-zensar1" defer></script>
  <script src="/static/learning-hub.js?v=20261203-study-calendar3" defer></script>
</body>
</html>
'''

NOT_FOUND_HTML = '''<!doctype html>
<html lang="en"><head><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found — PlaceAI</title><link rel="icon" type="image/png" sizes="96x96" href="/static/placeai-favicon-96.png">
<link rel="icon" href="/static/placeai-icon.svg"><link rel="stylesheet" href="/static/legal.css"><link rel="stylesheet" href="/static/selected-theme.css?v=20261202-action-palette">
<link rel="stylesheet" href="/static/brand-system.css?v=20261201-logo-blue1">
<link rel="stylesheet" href="/static/logo-palette-lock.css?v=20261201-placeai-logo-only1">
</head>
<body><div class="legal-shell"><header class="legal-top"><a class="legal-brand" href="/">PlaceAI</a></header><main class="legal-card"><p>404 · Page not found</p><h1>Let’s get you back to PlaceAI.</h1><p>This page may have moved, or the address may be incomplete. Your account and saved assessments are unaffected.</p><p><a href="/">Open PlaceAI</a> · <a href="/mock-interview">Open Interview Intelligence</a> · <a href="/static/contact.html">Contact support</a></p></main></div></body></html>
'''
