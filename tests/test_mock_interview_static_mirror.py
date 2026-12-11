from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_mock_interview_frontend_is_mirrored_for_vercel_static_delivery():
    app_js = _text("app/static/mock-interview.js")
    public_js = _text("public/static/mock-interview.js")
    assert app_js == public_js
    assert _text("app/static/module-hr-avatar.js") == _text("public/static/module-hr-avatar.js")
    assert "Resilient role-grounded practice" in app_js
    assert "resilient_baseline" in app_js


def test_interview_intelligence_secure_ui_is_mirrored():
    app_html = _text("app/templates/mock-interview.html")
    public_html = _text("public/mock-interview.html")
    app_css = _text("app/static/mock-interview.css")
    public_css = _text("public/static/mock-interview.css")
    app_js = _text("app/static/mock-interview.js")
    public_js = _text("public/static/mock-interview.js")

    assert app_html == public_html
    assert app_css == public_css
    assert app_js == public_js
    assert 'id="question-text"' in app_html
    assert "$('#question-text').textContent=q.question" in app_js
    assert 'id="integrity-overlay"' in app_html
    assert 'id="run-liveness"' in app_html
    assert "TOTAL_QUESTIONS" in app_js
    assert "FULL_MOCK" not in app_js
    assert "requestFullscreen" in app_js
    assert "FaceDetector" in app_js
    assert "clipboard" in app_js.lower()


def test_proctored_assessment_navigation_and_warning_ui_contract():
    html = _text("app/templates/mock-interview.html")
    css = _text("app/static/mock-interview.css")
    js = _text("app/static/mock-interview.js")

    assert 'id="save-question"' in html
    assert 'id="next-question"' in html
    assert 'id="section-nav"' in html
    assert 'id="integrity-warning-badge"' in html
    assert 'id="integrity-event-list"' in html
    assert 'PROCTORED TEST' in html
    assert 'Save &amp; Next' in html
    assert "const status=attempted?'attempted':isCurrent?'current':'unattempted';" in js
    assert "const currentClass=isCurrent?' is-current':'';" in js
    assert "palette-question" in js
    assert ".palette-question.attempted.is-current" in css
    assert ".palette-question.current.is-current" in css
    assert "integrityWarningLimit:4" in js
    assert "autoTerminateForIntegrity" in js
    assert "/mock-interview/proctor-frame" in js
    assert "mobile_phone_detected" in js
    assert "background:#7f1d1d" in css or "#7f1d1d" in css


def test_mcq_options_use_single_delegated_handler_and_navigator_is_expandable():
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")

    assert "area.onclick=function(event)" in js
    assert "event.target.closest('.option-button')" in js
    assert "aria-checked" in js
    assert "data-section-toggle" in js
    assert "toggleNavigatorSection" in js
    assert "palette-section-toggle" in css
    assert "palette-question-wrap" in css
    assert ".option-select-indicator" in css
    assert "demo==='assessment'" in js


def test_mcq_interaction_and_expandable_navigator_contract():
    html = _text("app/templates/mock-interview.html")
    css = _text("app/static/mock-interview.css")
    js = _text("app/static/mock-interview.js")

    assert "mock-interview.css?v=20261205-evidence-defence1" in html
    assert "mock-interview.js?v=20261205-evidence-defence1" in html
    assert 'role="radiogroup"' in js
    assert 'role="radio"' in js
    assert "option-select-indicator" in js
    assert "aria-checked" in js
    assert "data-section-toggle" in js
    assert "palette-question-wrap" in js
    assert "expandedSections" in js
    assert ".option-select-indicator" in css
    assert "pointer-events:none" in css


def test_mcq_handler_uses_collection_helper_and_delegated_click_handler():
    js = _text("app/static/mock-interview.js")
    assert "area.onclick=function(event)" in js
    assert "$('.option-button',area).forEach(function(button,i)" in js
    assert "$('.option-button',area).forEach(function(x)" in js


def test_mcq_fail_safe_blocks_progression_when_options_are_invalid():
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")
    assert "options.length!==4" in js
    assert "mcq_options_invalid" in js
    assert "Question options unavailable" in js
    assert ".answer-load-error" in css


def test_proctor_runtime_is_required_and_active_in_preview_and_production():
    html = _text("app/templates/mock-interview.html")
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")

    worker = _text("app/static/proctor-worker.js")
    assert worker == _text("public/static/proctor-worker.js")
    assert "@tensorflow/tfjs@4.22.0" in worker
    assert "/static/vendor/proctor-v1/tf.min.js" in worker
    assert "/dist/tf.min.js" not in html
    assert "@tensorflow-models/coco-ssd@2.2.3" in worker
    assert "new Worker('/static/proctor-worker.js" in js
    assert 'data-check="screen"' in html
    assert 'data-check="proctor"' in html
    assert 'data-check="monitor"' in html
    assert 'id="proctor-warning-banner"' in html
    assert "ensureProctorModel" in js
    assert "runLocalProctorCheck" in js
    assert "scheduleLocalProctorCheck(1800)" in js
    assert "scheduleLocalProctorCheck(2500)" in js
    assert "item.class==='cell phone'" in js
    assert "candidate_not_visible" in js
    assert "multiple_people" in js
    assert "integrityWarningLimit:4" in js
    assert "getDisplayMedia" in js
    assert "screen_share_stopped" in js
    assert "currentMonitorStatus" in js
    assert ".proctor-warning-banner" in css
    assert "if(previewMode||!state.assessmentActive" in js  # only secondary cloud vision is preview-disabled
    assert "Preview workflow passed" not in js


def test_render_assessment_demo_requires_real_preflight_instead_of_bypassing_proctoring():
    js = _text("app/static/mock-interview.js")
    demo_block = js.split("if(demo==='assessment'){", 1)[1].split("if(demo==='result'||demo==='integrity'){", 1)[0]
    assert "$('#system-panel').classList.remove('hidden')" in demo_block
    assert "$('#interview-panel').classList.remove('hidden')" not in demo_block
    assert "renderQuestion()" not in demo_block


def test_mock_assessment_copy_is_professional_and_drops_plus_marketing():
    html = _text("app/templates/mock-interview.html")
    assert "Secure Placement Assessment" in html
    assert "Mock Interview Coach" in html
    assert "assessment-photo-hero" in html
    assert "50+" not in html
    assert "50-question minimum" not in html


def test_preview_mode_does_not_treat_all_render_hosts_as_demo():
    js = _text("app/static/mock-interview.js")
    assert "placeai-interview-intelligence-preview.onrender.com" in js
    assert "location.hostname.endsWith('.onrender.com')" not in js
    assert "get('preview') === '1'" in js


def test_integrity_warning_overlay_does_not_pause_assessment_clock():
    js = _text("app/static/mock-interview.js")
    assert "if(!state.assessmentActive || state.finishing || state.autoSubmittedIntegrity) return;" in js
    timer_block = js.split("function startTimer()", 1)[1].split("function updateIntegrityWarningUI()", 1)[0]
    assert "integrity-overlay" not in timer_block


def test_executable_coding_workspace_is_mirrored_and_cache_busted():
    html = _text("app/templates/mock-interview.html")
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")

    assert "mock-interview.css?v=20261205-evidence-defence1" in html
    assert "mock-interview.js?v=20261205-evidence-defence1" in html
    assert "code-workspace" in js
    assert "code-language" in js
    assert "run-code" in js
    assert "submit-code-tests" in js
    assert "/mock-interview/code/run" in js
    assert "Run Code" in js
    assert "Submit Code" in js
    assert ".code-editor" in css
    assert ".code-test-result" in css
    assert ".review-code" in css


def test_coding_editor_is_presented_inside_technical_assessment_family():
    js = _text("app/static/mock-interview.js")
    assert "Technical Assessment · Fundamentals" in js
    assert "Technical Assessment · Programming & Debugging" in js
    assert "Technical Assessment · Coding Editor" in js
    assert "Coding Challenges" not in js


def test_coding_editor_has_line_numbers_and_real_tab_indentation():
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")
    assert 'id="code-line-numbers"' in js
    assert "updateCodeLineNumbers" in js
    assert "event.key!=='Tab'" in js
    assert "this.setRangeText(indent,start,end,'end')" in js
    assert ".code-line-numbers" in css
    assert ".code-editor-frame" in css


def test_pending_results_have_a_24_hour_status_and_verified_email_copy():
    js = _text("app/static/mock-interview.js")
    html = _text("app/templates/mock-interview.html")
    assert "Your complete report is expected within 24 hours" in js
    assert "View report status" in js
    assert "verified registered email" in js
    assert "report-email-status" in html


def test_spoken_questions_show_live_microphone_state_and_per_question_timer():
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")
    assert "Microphone on · Listening" in js
    assert "spoken-question-timer" in js
    assert "clip?.deadline" in js
    assert "getByteFrequencyData" in js
    assert "spoken-frequency-bars" in js
    assert ".spoken-listening-indicator.listening" in css
    assert ".spoken-listening-indicator.voice-active" in css
    assert "@keyframes micListening" in css


def test_exam_start_keeps_ui_responsive_and_reduces_proctoring_work():
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")
    assert "state.proctorModel.detect(canvas,10,0.32)" in js
    assert "scheduleLocalProctorCheck(1800)" in js
    assert "requestIdleCallback(run,{timeout:900})" in js
    assert "Starting assessment…" in js
    assert ".button.is-loading" in css


def test_mock_interview_hero_photo_fills_banner_without_blank_side_panel():
    css = _text("app/static/mock-interview.css")
    assert "background-size:cover,cover" in css
    assert "background-size:cover,auto 119%" not in css
    assert "background-position:center,62% center" in css


def test_evidence_aware_interview_preflight_is_small_truthful_and_mirrored():
    html = _text("app/templates/mock-interview.html")
    js = _text("app/static/mock-interview.js")
    css = _text("app/static/mock-interview.css")

    assert 'id="evidence-questioning-note"' in html
    assert 'id="evidence-questioning-title"' in html
    assert 'id="evidence-questioning-copy"' in html
    assert "Evidence-aware questioning" in html
    assert "does not add points" in html
    assert "state.session?.evidence_questioning" in js
    assert "evidenceNote.classList.remove('hidden')" in js
    assert "evidenceNote.classList.add('hidden')" in js
    assert "Evidence classes considered:" in js
    assert ".evidence-questioning-note" in css
    assert "var(--pa-lock-blue-200,#a9ceff)" in css
    assert "mock-interview.css?v=20261205-evidence-defence1" in html
    assert "mock-interview.js?v=20261205-evidence-defence1" in html
