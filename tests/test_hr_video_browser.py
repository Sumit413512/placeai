"""Browser regression checks with synthetic media and stubbed provider responses."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from test_browser_smoke import BASE_URL, ROOT, browser, local_server  # noqa: F401


def test_exam_start_responds_immediately_and_proctor_uses_reduced_frame(browser):  # noqa: F811
    page = browser.new_page()
    script = (ROOT / "app/static/mock-interview.js").read_text(encoding="utf-8")
    script = script.rsplit("})();", 1)[0] + "window.startPerfTest={state,startAssessment,detectProctorObjects};})();"
    page.route("**/static/mock-interview.js*", lambda route: route.fulfill(body=script, content_type="application/javascript"))
    page.goto(f"{BASE_URL}/mock-interview?preview=1", wait_until="domcontentloaded")
    page.wait_for_function("() => window.startPerfTest")
    dimensions = page.evaluate("""async () => {
      const source=document.createElement('canvas');source.width=1280;source.height=720;
      source.getContext('2d').fillRect(0,0,1280,720);
      const video=document.querySelector('#assessment-camera');
      video.srcObject=source.captureStream(5);await video.play();
      const state=startPerfTest.state;
      state.proctorModelReady=true;
      state.proctorModel={detect(input){return Promise.resolve([{width:input.width,height:input.height}]);}};
      const result=await startPerfTest.detectProctorObjects(video);
      video.srcObject.getTracks().forEach(track=>track.stop());
      return result[0];
    }""")
    assert dimensions == {"width": 320, "height": 240}
    start_state = page.evaluate("""() => {
      const state=startPerfTest.state;
      state.systemReady=true;state.session={interview_id:'preview'};state.answers=[];
      state.questions=[{question_id:1,question:'Warm-up question',section:'quantitative',answer_type:'mcq',options:['A','B']}];
      document.querySelector('#consent-check').checked=true;
      const button=document.querySelector('#start-assessment');button.disabled=false;
      document.querySelector('#interview-panel').requestFullscreen=()=>new Promise(resolve=>setTimeout(resolve,250));
      startPerfTest.startAssessment();
      return {label:button.textContent,busy:button.getAttribute('aria-busy'),loading:button.classList.contains('is-loading')};
    }""")
    assert start_state == {"label": "Starting assessment…", "busy": "true", "loading": True}
    page.close()


def test_saved_pending_attempt_never_hijacks_lab_entry_and_history_does_not_retry(browser):
    page = browser.new_page()
    requests = []
    page.add_init_script("sessionStorage.setItem('placeai-assessment-result:student', 'saved')")
    page.route("**/auth/refresh", lambda route: route.fulfill(json={"access_token": "test-token"}))
    page.route("**/auth/me", lambda route: route.fulfill(json={"id": "student", "role": "student"}))
    page.route("**/mock-interview/jobs", lambda route: route.fulfill(json=[]))
    page.route("**/mock-interview/history", lambda route: route.fulfill(json=[{
        "id": "saved", "job_title": "Analyst", "overall_score": None, "analysis_status": "pending"}]))
    def pending(route):
        requests.append(route.request.method)
        route.fulfill(json={"status": "pending", "queued": False})
    page.route("**/mock-interview/saved/result", pending)
    page.route("**/mock-interview/saved/retry", lambda route: requests.append("UNEXPECTED_RETRY"))
    page.goto(f"{BASE_URL}/mock-interview", wait_until="domcontentloaded")
    page.locator('[data-saved-result="saved"]').wait_for()
    assert page.locator("#setup-panel").is_visible()
    assert page.locator("#analysis-panel").is_hidden()
    assert requests == []
    page.locator('[data-saved-result="saved"]').click()
    page.locator("#retry-analysis").wait_for(state="visible")
    assert requests == ["GET"]
    assert "current processing status" in page.locator("#analysis-message").inner_text()
    assert page.locator(".analysis-step.done").count() == 0
    page.locator("#return-to-setup").click()
    assert page.locator("#setup-panel").is_visible()
    assert page.locator("#analysis-panel").is_hidden()
    page.locator('[data-saved-result="saved"]').click()
    page.locator("#retry-analysis").wait_for(state="visible")
    page.route("**/mock-interview/saved/retry", lambda route: route.fulfill(json={"queued": True}, status=202))
    page.clock.install()
    page.locator("#retry-analysis").click()
    page.wait_for_function("() => document.querySelector('#analysis-message').textContent.includes('saved securely')")
    page.locator("#return-to-setup").click()
    prior_reads = len(requests)
    page.clock.fast_forward(15000)
    assert page.locator("#setup-panel").is_visible()
    assert page.locator("#analysis-panel").is_hidden()
    assert len(requests) == prior_reads
    page.close()


def test_continuous_hr_video_auto_submits_and_withholds_partial_results(browser):
    page = browser.new_page()
    script = (ROOT / "app/static/mock-interview.js").read_text(encoding="utf-8")
    # Test-only access to the existing controller; no production test hook is shipped.
    script = script.rsplit("})();", 1)[0] + "window.hrTest={state,renderQuestion,startTimer};})();"
    page.route("**/static/mock-interview.js*", lambda route: route.fulfill(body=script, content_type="application/javascript"))
    page.route("**/auth/refresh", lambda route: route.fulfill(json={"access_token": "test-token"}))
    page.route("**/auth/me", lambda route: route.fulfill(json={"id": "synthetic-student", "role": "student"}))
    page.route("**/mock-interview/jobs", lambda route: route.fulfill(body="[]", content_type="application/json"))
    page.route("**/mock-interview/history", lambda route: route.fulfill(body="[]", content_type="application/json"))
    events, chunks, ready = [], [], {"value": False}

    def clock(status="recording"):
        now = datetime.now(timezone.utc)
        return {"status": status, "chunk_count": 0, "server_time": now.isoformat(),
                "question_deadline_at": (now + timedelta(seconds=150)).isoformat(),
                "deadline_at": (now + timedelta(seconds=600)).isoformat(), "max_bytes": 28 * 1024 * 1024}

    def api(route):
        path = route.request.url.split(BASE_URL)[-1]
        events.append(path)
        if path.endswith("/start"):
            assert route.request.post_data_json["consent"] is True
            route.fulfill(json=clock())
        elif "/chunks/" in path:
            chunks.append(route.request.post_data_buffer)
            route.fulfill(json={"saved": True})
        elif path.endswith("/advance"):
            qid = route.request.post_data_json["question_id"]
            route.fulfill(json=clock("recorded" if qid == 4 else "recording"))
        elif path.endswith("/submit"):
            assert route.request.post_data_json["chunks"] == len(chunks)
            assert chunks and b"".join(chunks).startswith(b"\x1a\x45\xdf\xa3")
            route.fulfill(json=clock("submitted"))
        elif path.endswith("/result"):
            route.fulfill(json={"status": "pending", "result": None})
        elif path.endswith("/recording"):
            video = b"".join(chunks)
            route.fulfill(body=video, content_type="video/webm", status=206,
                          headers={"Content-Range": f"bytes 0-{len(video)-1}/{len(video)}"})
        elif path.endswith("/retry") and ready["value"]:
            route.fulfill(json={"analysis_status": "complete", "overall_score": 78,
                                "overall_feedback": "Complete report", "evaluations": [],
                                "hr_video": {"summary": "Clear examples; practice shorter conclusions.",
                                             "retention_days": 30, "mime_type": "video/webm",
                                             "size_bytes": sum(map(len, chunks)),
                                             "recording_url": "/mock-interview/synthetic/hr/recording"}})
        else:
            route.fulfill(status=503, json={"detail": "Your exam is saved. Analysis is pending."})

    page.route("**/mock-interview/synthetic/hr/**", api)
    page.route("**/mock-interview/synthetic/result", api)
    page.route("**/mock-interview/synthetic/retry", api)
    page.route("**/mock-interview/evaluate", api)
    page.goto(f"{BASE_URL}/mock-interview", wait_until="domcontentloaded")
    page.wait_for_function("() => window.hrTest && window.hrTest.state.me")
    page.evaluate("""() => {
        const canvas=document.createElement('canvas');canvas.width=160;canvas.height=120;
        const context=canvas.getContext('2d');let frame=0;
        window.syntheticTimer=setInterval(()=>{context.fillStyle=frame++%2?'blue':'green';context.fillRect(0,0,160,120);},50);
        const audio=new AudioContext();const oscillator=audio.createOscillator();
        const output=audio.createMediaStreamDestination();oscillator.connect(output);oscillator.start();
        window.syntheticAudio=audio;
        const stream=canvas.captureStream(10);stream.addTrack(output.stream.getAudioTracks()[0]);
        const s=hrTest.state;s.mediaStream=stream;s.session={interview_id:'synthetic'};
        s.questions=[1,2,3,4].map(id=>({question_id:id,question:'Describe example '+id,section:'behavioral',answer_type:'video'}));
        s.answers=new Array(4);s.assessmentActive=true;s.examDeadline=performance.now()+600000;
        document.querySelector('#consent-check').checked=true;
        document.querySelector('#interview-panel').classList.remove('hidden');
        hrTest.renderQuestion();hrTest.startTimer();
    }""")
    assert "/mock-interview/synthetic/hr/start" not in events
    assert page.locator("#hr-answer-preview").is_visible()
    assert page.locator("#next-question").is_disabled()
    page.locator("#start-hr-recording").click()
    page.wait_for_function("() => hrTest.state.hr?.recorder?.state === 'recording'")
    page.wait_for_function("() => hrTest.state.hr.chunks.length > 0")
    assert page.locator("#repeat-hr-question").is_disabled()
    page.evaluate("window.firstRecorder=hrTest.state.hr.recorder")
    for question in range(4):
        page.wait_for_function("q=>hrTest.state.current===q && !hrTest.state.hr.transitioning", arg=question)
        assert page.evaluate("hrTest.state.hr.recorder === window.firstRecorder")
        page.evaluate("hrTest.state.hr.questionDeadline=performance.now()-1")
        if question < 3:
            page.wait_for_function("q=>hrTest.state.current===q+1", arg=question)
    page.locator("#analysis-panel").wait_for(state="visible")
    page.wait_for_function("() => hrTest.state.hr.submitted")
    assert page.locator("#result-panel").is_hidden()
    assert events.count("/mock-interview/synthetic/hr/start") == 1
    assert events.count("/mock-interview/synthetic/hr/submit") == 1
    assert len([e for e in events if e.endswith("/advance")]) == 4
    ready["value"] = True
    page.locator("#result-panel").wait_for(state="visible", timeout=30000)
    assert page.locator("#overall-score").inner_text() == "78"
    assert page.locator("#hr-video-report").is_visible()
    page.locator("#load-hr-recording").click()
    page.locator("#hr-result-video").wait_for(state="visible")
    assert page.locator("#hr-result-video").get_attribute("src").startswith("blob:")
    assert page.evaluate("hrTest.state.hr.recorder.state") == "inactive"
    page.evaluate("clearInterval(window.syntheticTimer);window.syntheticAudio.close()")
    page.close()


def test_google_sign_in_uses_selected_role_and_email_link_challenge(browser):
    page = browser.new_page()
    page.route("**/auth/google-config", lambda route: route.fulfill(json={
        "enabled": True, "client_id": "test.apps.googleusercontent.com", "nonce": "test-nonce"}))
    page.route("https://accounts.google.com/gsi/client", lambda route: route.fulfill(
        content_type="application/javascript", body="""
        window.google={accounts:{id:{initialize(config){window.googleConfig=config;},renderButton(area, options){window.googleButtonWidth=options.width;
          const button=document.createElement('button');button.textContent='Test Google sign-in';
          button.onclick=()=>window.googleConfig.callback({credential:'synthetic-google-token'});area.append(button);
        }}}};"""))
    calls = []

    def login(route):
        calls.append(route.request.post_data_json)
        route.fulfill(status=202, json={"message": "Check your email for a one-time code. No PlaceAI password is needed.",
                                      "email_link_required":True, "link_challenge":"synthetic-link-challenge-"+"x"*24})

    page.route("**/auth/google", login)
    page.goto(BASE_URL + '/sign-in?role=institution_admin', wait_until="domcontentloaded")
    page.get_by_text("Test Google sign-in", exact=True).wait_for(state="visible")
    page.evaluate("async () => { await document.fonts.ready; }")
    # Measure one layout frame: role selection can scroll the dialog and load
    # fonts between two separate browser calls, producing a false inversion.
    google_box, email_box = page.evaluate("""() => [
        document.querySelector('.google-sign-in button').getBoundingClientRect().toJSON(),
        document.querySelector('#role-login-form [name="email"]').getBoundingClientRect().toJSON()
    ]""")
    assert google_box["y"] < email_box["y"]
    for width in (390, 320, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.wait_for_function("() => googleButtonWidth <= document.querySelector('.google-sign-in').clientWidth")
        assert page.locator('#login-view [data-access-role]').count() == 4
        assert page.locator('#login-view [data-access-role="institution_admin"]').get_attribute("aria-selected") == "true"
        assert page.locator('#role-login-form').bounding_box()["width"] <= page.locator('#auth-overlay .auth-form-panel').bounding_box()["width"]
    page.get_by_text("Test Google sign-in", exact=True).click()
    page.get_by_role('button',name='Confirm email and sign in',exact=True).wait_for()
    assert calls[-1]["role"] == "institution_admin"
    assert page.evaluate("googleConfig.nonce") == "test-nonce"
    page.get_by_label('Code sent to your email',exact=True).fill('123456')
    page.get_by_role('button',name='Confirm email and sign in',exact=True).click()
    page.wait_for_function("() => document.querySelector('.google-sign-in input')?.value === ''")
    assert calls[-1]["link_code"] == "123456"
    assert 'password' not in calls[-1]
    page.close()


def test_audio_and_video_answers_share_the_interviewer_and_live_camera(browser):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    script = (ROOT / "app/static/mock-interview.js").read_text(encoding="utf-8")
    script = script.rsplit("})();", 1)[0] + (
        "window.callTest={state,renderSpokenAnswer,updateSpokenIndicator};})();"
    )
    page.route("**/static/mock-interview.js*", lambda route: route.fulfill(body=script, content_type="application/javascript"))
    page.goto(f"{BASE_URL}/mock-interview?preview=1", wait_until="domcontentloaded")
    page.wait_for_function("() => window.callTest")
    page.evaluate("""() => {
      const source=document.createElement('canvas');
      source.width=640; source.height=360;
      source.getContext('2d').fillRect(0,0,640,360);
      callTest.state.mediaStream=source.captureStream(2);
      callTest.state.assessmentActive=false;
      document.querySelector('#interview-panel').classList.remove('hidden');
    }""")
    for mode in ('audio', 'video'):
        page.evaluate("""mode => {
          const question={question_id:1,response_mode:mode,question:'Tell me about your project'};
          const {state,renderSpokenAnswer,updateSpokenIndicator}=callTest;
          state.questions=[question]; state.current=0;
          renderSpokenAnswer(question);
          state.narrationSpeaking=true; updateSpokenIndicator();
        }""", mode)
        interviewer = page.locator('.hr-interviewer')
        assert interviewer.is_visible()
        assert interviewer.get_attribute('data-phase') == 'speaking'
        candidate = page.locator('.interviewer-candidate')
        assert candidate.is_visible()
        assert interviewer.bounding_box()['x'] < candidate.bounding_box()['x']
        page.wait_for_function("document.querySelector('.hr-interviewer-avatar').naturalWidth > 0")
        assert page.locator('#hr-answer-preview').evaluate('video => video.muted && video.srcObject.getVideoTracks().length === 1')
        assert page.locator('.interviewer-candidate figcaption').inner_text().endswith(f'{mode.capitalize()} answer')
        page.evaluate("""() => {
          callTest.state.answerClip={questionId:1,recorder:{state:'recording'}};
          callTest.updateSpokenIndicator();
        }""")
        assert page.locator('.hr-interviewer').get_attribute('data-phase') == 'listening'
    page.close()
