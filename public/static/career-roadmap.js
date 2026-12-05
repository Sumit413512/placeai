(() => {
  'use strict';

  let workspace = null;

  const root = () => document.querySelector('#app-content');
  const splitList = value => String(value || '').split(',').map(item => item.trim()).filter(Boolean);

  function roadmapFailureMessage(error) {
    const code = String(error?.code || '');
    if ([
      'CURRENT_MARKET_PROVIDER_BUSY',
      'CURRENT_MARKET_PROVIDER_QUOTA',
      'CURRENT_MARKET_FALLBACK_BUSY',
      'CURRENT_MARKET_FALLBACK_QUOTA',
      'CURRENT_MARKET_GATEWAY_BUSY',
      'CURRENT_MARKET_GATEWAY_BUDGET'
    ].includes(code) || Number(error?.status) === 429) {
      return 'Current-market research providers are temporarily at capacity. Please try again shortly.';
    }
    if ([
      'CURRENT_MARKET_PROVIDER_TIMEOUT',
      'CURRENT_MARKET_PROVIDER_NETWORK',
      'CURRENT_MARKET_GATEWAY_TIMEOUT',
      'CURRENT_MARKET_GATEWAY_NETWORK'
    ].includes(code)) {
      return 'Current-market research could not connect reliably. Please try again in a moment.';
    }
    if ([
      'CURRENT_MARKET_PROVIDER_AUTH',
      'CURRENT_MARKET_PROVIDER_REJECTED',
      'CURRENT_MARKET_EMPTY_RESPONSE',
      'CURRENT_MARKET_SOURCES_MISSING',
      'CURRENT_MARKET_RESPONSE_INVALID',
      'CURRENT_MARKET_RESPONSE_INCOMPLETE',
      'CURRENT_MARKET_SEARCH_UNAVAILABLE',
      'CURRENT_MARKET_FALLBACK_UNAVAILABLE',
      'CURRENT_MARKET_GATEWAY_AUTH',
      'CURRENT_MARKET_GATEWAY_REJECTED',
      'CURRENT_MARKET_GATEWAY_UNAVAILABLE'
    ].includes(code)) {
      return 'Current-market research could not complete right now. Your roadmap was not generated from stale assumptions. Please try again shortly.';
    }
    if (code === 'DATABASE_UNAVAILABLE') {
      return 'PlaceAI could not save your roadmap right now. Please try again shortly.';
    }
    return error?.message || 'PlaceAI could not complete the roadmap request. Please try again.';
  }
  const safeUrl = value => {
    try {
      const url = new URL(String(value || ''));
      return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : '';
    } catch {
      return '';
    }
  };

  function listHtml(items, esc) {
    const values = Array.isArray(items) ? items.filter(Boolean) : [];
    if (!values.length) return '';
    return '<ul class="check-list">' + values.map(item => '<li>' + esc(item) + '</li>').join('') + '</ul>';
  }

  function sourceHtml(source, esc) {
    const url = safeUrl(source && source.url);
    if (!url) return '';
    const title = esc((source && source.title) || url);
    return '<a class="operation-card" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer"><h3>' + title + '</h3><p>' + esc(url) + '</p></a>';
  }

  function supportingSection(title, items, esc) {
    const list = listHtml(items, esc);
    return list ? '<section class="roadmap-support-section"><h2>' + esc(title) + '</h2>' + list + '</section>' : '';
  }

  // Print only the roadmap, starting with its simple one-page visual cover.
  let printExpandedNotes = [];
  window.addEventListener('beforeprint', () => {
    if (!root()?.querySelector('.roadmap-print-cover')) return;
    document.body.classList.add('roadmap-printing');
    printExpandedNotes = [...root().querySelectorAll('.roadmap-market-notes:not([open]), .roadmap-research-notes:not([open]), .roadmap-evidence:not([open])')];
    printExpandedNotes.forEach(details => { details.open = true; });
  });
  window.addEventListener('afterprint', () => {
    printExpandedNotes.forEach(details => { details.open = false; });
    printExpandedNotes = [];
    document.body.classList.remove('roadmap-printing');
  });

  function phaseHtml(phase, esc) {
    const skills = Array.isArray(phase.skills) ? phase.skills : [];
    const projects = Array.isArray(phase.projects) ? phase.projects : [];
    return '<article class="panel">' +
      '<div class="panel-head"><div><span class="section-kicker">Phase ' + esc(phase.phase || '') + '</span><h2>' + esc(phase.name || 'Learning phase') + '</h2></div><span class="status-badge status-approved">' + esc(phase.days || 0) + ' days</span></div>' +
      '<div class="two-panel">' +
        '<div><h3>Outcomes</h3>' + listHtml(phase.outcomes, esc) + '<h3>Practice pattern</h3>' + listHtml(phase.practice, esc) + '</div>' +
        '<div><h3>Skills to learn</h3><div class="activity-list">' + (skills.length ? skills.map(skill =>
          '<div class="activity-item"><span class="activity-icon">SK</span><div><strong>' + esc(skill.name || '') + '</strong><small>' + esc(skill.level || 'working') + (skill.why ? ' · ' + esc(skill.why) : '') + '</small></div></div>'
        ).join('') : '<p class="muted-copy">No skills listed.</p>') + '</div></div>' +
      '</div>' +
      (projects.length ? '<div class="card-grid">' + projects.map(project =>
        '<article class="operation-card"><div class="operation-card-top"><span class="status-pill">PROJECT</span></div><h3>' + esc(project.title || 'Portfolio project') + '</h3><p>' + esc(project.scope || '') + '</p><strong>Deliverables</strong>' + listHtml(project.deliverables, esc) + (project.portfolio_proof ? '<div class="note-box"><strong>Portfolio proof</strong><p>' + esc(project.portfolio_proof) + '</p></div>' : '') + '</article>'
      ).join('') + '</div>' : '') +
      (phase.milestone ? '<div class="note-box"><strong>Completion milestone</strong><p>' + esc(phase.milestone) + '</p></div>' : '') +
    '</article>';
  }

  function builderForm(esc, latest) {
    const input = latest && latest.input ? latest.input : {};
    const join = values => Array.isArray(values) ? values.join(', ') : '';
    return '<section class="form-panel roadmap-builder">' +
      '<div class="panel-head"><div><h2>Build your career roadmap</h2><p>Choose a target role and weekly study time. You can add more detail for a more tailored plan.</p></div></div>' +
      '<form id="career-roadmap-form" class="form-stack">' +
        '<div class="roadmap-form-section">' +
          '<div class="form-two">' +
            '<label>Target roles<input name="target_roles" required maxlength="800" placeholder="Data Engineer, ML Engineer" value="' + esc(join(input.target_roles)) + '"></label>' +
            '<label>Hours per week<input name="hours_per_week" type="number" min="1" max="80" value="' + esc(input.hours_per_week || 10) + '"></label>' +
            '<label>Current level<select name="experience_level"><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label>' +
            '<label>Target job market<input name="market_region" required maxlength="120" value="' + esc(input.market_region || 'India') + '"></label>' +
          '</div>' +
          '<label>Skills you already know<input name="current_skills" maxlength="2000" placeholder="Python, SQL, React" value="' + esc(join(input.current_skills)) + '"></label>' +
        '</div>' +
        '<details class="roadmap-extra-options"><summary>More options</summary><div class="form-stack">' +
          '<div class="form-two">' +
            '<label>Fields or domains<input name="target_fields" maxlength="800" placeholder="AI, Data, Cloud" value="' + esc(join(input.target_fields)) + '"></label>' +
            '<label>What interests you most?<input name="interests" maxlength="1000" placeholder="Building data products, automation, analytics" value="' + esc(join(input.interests)) + '"></label>' +
            '<label>Preferred timeline (days)<input name="desired_timeline_days" type="number" min="14" max="730" value="' + esc(input.desired_timeline_days || '') + '" placeholder="120"></label>' +
            '<label>Learning style<input name="learning_style" maxlength="500" value="' + esc(input.learning_style || '') + '" placeholder="Project-first, visual, structured"></label>' +
          '</div>' +
          '<label>Goals or constraints<textarea name="goals_constraints" rows="3" maxlength="2000" placeholder="Placement deadline, college schedule, weak areas, internship target...">' + esc(input.goals_constraints || '') + '</textarea></label>' +
        '</div></details>' +
        '<div class="roadmap-builder-footer"><p><strong>Market-aware by default.</strong> Your roadmap uses fresh evidence for the selected region and can be regenerated whenever your target changes.</p>' +
        '<button class="button button-primary" type="submit">' + (latest ? 'Update my roadmap' : 'Build my roadmap') + '</button></div>' +
      '</form>' +
    '</section>';
  }

  function normalizeSkill(value) {
    return String(value || '').trim().toLowerCase().replace(/[^a-z0-9+#.]+/g, ' ');
  }

  const evidenceClassLabel = {
    independently_assessed:'Independent assessment',
    simulated_workplace:'Simulated workplace',
    project_contribution:'Builder contribution'
  };

  function evidenceStartingPointHtml(data, esc) {
    const input = data?.input || {};
    const reported = Array.isArray(input.current_skills) ? input.current_skills.filter(Boolean) : [];
    const snapshot = data?.evidence_snapshot;
    if (!snapshot || typeof snapshot !== 'object') {
      return '<section class="roadmap-starting-evidence panel" aria-label="PlaceAI evidence starting point">' +
        '<div class="roadmap-starting-evidence-head"><div><span class="roadmap-eyebrow">YOUR STARTING POINT</span><h2>PlaceAI evidence snapshot</h2></div></div>' +
        '<p>This saved roadmap does not contain a generation-time PlaceAI evidence snapshot. Your original roadmap and market sources remain unchanged.</p></section>';
    }
    const tags = new Set((Array.isArray(snapshot.supportable_tags) ? snapshot.supportable_tags : []).map(normalizeSkill));
    const records = Array.isArray(snapshot.records) ? snapshot.records : [];
    const reportedBacked = reported.filter(skill => tags.has(normalizeSkill(skill)));
    const reportedOnly = reported.filter(skill => !tags.has(normalizeSkill(skill)));
    const chips = values => values.length
      ? '<div class="roadmap-evidence-chips">' + values.map(value => '<span>' + esc(value) + '</span>').join('') + '</div>'
      : '<p class="muted-copy">None recorded for this category.</p>';
    const recordList = records.length
      ? '<ul class="roadmap-evidence-records">' + records.map(record =>
          '<li><strong>' + esc(evidenceClassLabel[record.evidence_class] || record.evidence_class || 'PlaceAI evidence') + '</strong>' +
          '<span>' + esc(record.title || 'Evidence record') + '</span>' +
          '<small>' + esc(record.limitation || '') + '</small></li>'
        ).join('') + '</ul>'
      : '<p class="muted-copy">No supportable PlaceAI evidence was available when this roadmap was generated.</p>';
    return '<section class="roadmap-starting-evidence panel" aria-label="PlaceAI evidence starting point">' +
      '<div class="roadmap-starting-evidence-head"><div><span class="roadmap-eyebrow">YOUR STARTING POINT</span><h2>Your PlaceAI evidence starting point</h2><p>Reported skills remain your input. Evidence-backed means PlaceAI has narrow related evidence, not broad mastery or hiring readiness.</p></div><button type="button" class="button button-secondary" data-view="skill-passport">Open Skill Passport</button></div>' +
      '<div class="roadmap-starting-grid">' +
        '<div><strong>Reported + related evidence</strong>' + chips(reportedBacked) + '<small>Use these skills for deepen, transfer and application work.</small></div>' +
        '<div><strong>Reported only — validate next</strong>' + chips(reportedOnly) + '<small>Keep these as self-reported until you create reviewable evidence.</small></div>' +
      '</div>' +
      recordList +
      '<p class="roadmap-starting-note">No score is generated. Simulation is not employment, and Builder contributions remain student-recorded.</p>' +
    '</section>';
  }

  function roadmapHtml(data, esc, fmtDate) {
    if (!data) return '';
    const roadmap = data.roadmap || {};
    const market = data.market_snapshot || {};
    const input = data.input || {};
    const pattern = roadmap.learning_pattern || {};
    const phases = Array.isArray(roadmap.phases) ? roadmap.phases : [];
    const sources = Array.isArray(data.sources) ? data.sources : [];
    const targets = Array.isArray(market.target_roles) && market.target_roles.length ? market.target_roles : (Array.isArray(input.target_roles) ? input.target_roles : []);
    const target = targets[0] || data.title || 'Your target role';
    const region = market.region || data.market_region || input.market_region || 'India';
    const hasEvidenceSnapshot = Boolean(data.evidence_snapshot && typeof data.evidence_snapshot === 'object');
    const snapshot = hasEvidenceSnapshot ? data.evidence_snapshot : {};
    const legacyReportedSkills = new Set((Array.isArray(input.current_skills) ? input.current_skills : []).map(normalizeSkill));
    const supportableSkills = hasEvidenceSnapshot
      ? new Set((Array.isArray(snapshot.supportable_tags) ? snapshot.supportable_tags : []).map(normalizeSkill))
      : legacyReportedSkills;
    const priorityGaps = (Array.isArray(market.in_demand_skills) ? market.in_demand_skills : [])
      .filter(skill => !supportableSkills.has(normalizeSkill(skill))).slice(0, 6);
    const firstPhase = phases[0] || {};
    const marketSignals = Array.isArray(market.demand_signals) ? market.demand_signals.slice(0, 5) : [];
    const marketNotes = Array.isArray(market.market_notes) ? market.market_notes.slice(0, 4) : [];
    const stat = (label, value, suffix) => '<div class="roadmap-cover-stat"><small>' + esc(label) + '</small><strong>' + esc(value) + '</strong><span>' + esc(suffix) + '</span></div>';
    const phaseChart = phases.length ? phases.map((phase, index) =>
      '<li class="roadmap-journey-node roadmap-journey-tone-' + (index % 4) + '"><span class="roadmap-journey-number">' +
      esc(String(index + 1).padStart(2, '0')) + '</span><div><strong>' + esc(phase.name || 'Learning phase') +
      '</strong><small>' + esc(phase.days || 0) + ' days</small></div></li>'
    ).join('') : '<li class="roadmap-journey-empty">Your learning phases will appear here when your roadmap is ready.</li>';

    // One compact cover comes first on screen and occupies PDF page one.
    const cover = '<section class="roadmap-print-cover" aria-label="Career roadmap at a glance">' +
      '<div class="roadmap-cover-brand"><img src="/static/placeai-logo.webp" alt="PlaceAI" width="116" height="40"><span>' + esc(region) + ' · ' + esc(fmtDate(data.created_at)) + '</span></div>' +
      '<div class="roadmap-cover-title"><span class="roadmap-eyebrow">YOUR PATH AT A GLANCE</span><h2>Your Career Roadmap</h2><p>Target role: <strong>' + esc(target) + '</strong></p></div>' +
      '<div class="roadmap-cover-stats">' +
        stat('Estimated duration', data.estimated_days || '—', 'days') +
        stat('Study commitment', data.weekly_hours || '—', 'hours / week') +
        stat('Learning milestones', phases.length, 'ordered phases') +
      '</div>' +
      '<div class="roadmap-journey-heading"><h3>Your journey, step by step</h3><span>Start → Learn → Build → Prepare</span></div>' +
      '<ol class="roadmap-journey-map roadmap-journey-count-' + Math.min(12, phases.length) + '" aria-label="Roadmap overview">' + phaseChart + '</ol>' +
      '<div class="roadmap-cover-bottom">' +
        '<div class="roadmap-first-step"><span class="roadmap-eyebrow">START HERE</span><strong>' + esc(firstPhase.name || 'Choose your first milestone') + '</strong>' +
          '<p>' + esc(firstPhase.milestone || 'Complete the first phase before moving to the next.') + '</p></div>' +
        '<div class="roadmap-cover-skills"><span class="roadmap-eyebrow">SKILLS TO PRIORITIZE</span><div class="roadmap-cover-chips">' +
          (priorityGaps.length ? priorityGaps.map(skill => '<span>' + esc(skill) + '</span>').join('') : '<span>Follow the project milestones</span>') +
        '</div></div>' +
      '</div>' +
      '<div class="roadmap-cover-footer"><span>PlaceAI · Your personal learning plan</span><span>Detailed phase-by-phase guide follows →</span></div>' +
    '</section>';

    const learningRhythm = '<div class="roadmap-rhythm-grid">' +
      '<div><small>Learning style</small><strong>' + esc(pattern.recommended_style || 'Structured, project-based learning') + '</strong></div>' +
      '<div><small>Weekly cycle</small><span>' + esc(pattern.weekly_cycle || 'Learn, practise, build and review.') + '</span></div>' +
      '<div><small>Daily session</small><span>' + esc(pattern.daily_session || 'Study in focused blocks, then practise.') + '</span></div>' +
      '<div><small>Revision</small><span>' + esc(pattern.revision_strategy || 'Review weak skills as you progress.') + '</span></div>' +
    '</div>';

    return cover +
      '<section class="roadmap-detail-report" aria-label="Detailed career roadmap">' +
        '<header class="roadmap-detail-intro"><span class="roadmap-eyebrow">PHASE-BY-PHASE PLAN</span><h2>Follow your plan, one step at a time</h2><p>For each phase, learn the key skills, build something practical and check the milestone before moving on.</p></header>' +
        '<div class="roadmap-phase-stack">' + phases.map(phase => phaseHtml(phase, esc)).join('') + '</div>' +
        '<details class="roadmap-research-notes panel"><summary><span><strong>Study rhythm and market insights</strong><small>Optional context behind your plan</small></span><span aria-hidden="true">+</span></summary>' +
          '<div class="roadmap-research-body"><h3>Your recommended learning rhythm</h3>' + learningRhythm +
            (marketSignals.length ? '<h3>Market signals</h3>' + listHtml(marketSignals, esc) : '') +
            (marketNotes.length ? '<details class="roadmap-market-notes"><summary>Research notes and limitations</summary>' + listHtml(marketNotes, esc) + '</details>' : '') +
          '</div>' +
        '</details>' +
        '<div class="roadmap-support-grid">' +
          supportingSection('Portfolio plan', roadmap.portfolio_plan, esc) +
          supportingSection('Interview preparation', roadmap.interview_preparation, esc) +
          supportingSection('Advanced next steps', roadmap.advanced_next_steps, esc) +
        '</div>' +
        ((data.disclaimer || roadmap.disclaimer) ? '<p class="roadmap-disclaimer">' + esc(data.disclaimer || roadmap.disclaimer) + '</p>' : '') +
        '<details class="roadmap-evidence panel"><summary><span><strong>Market evidence used</strong><small>Explore the sources behind this roadmap</small></span><span aria-hidden="true">+</span></summary>' +
          '<div class="card-grid roadmap-source-grid">' + (sources.length ? sources.map(source => sourceHtml(source, esc)).join('') : '<p class="muted-copy">No source links are available for this saved roadmap.</p>') + '</div>' +
        '</details>' +
      '</section>';
  }

  async function render(context) {
    workspace = context;
    const { api, esc, setPage, setContextAction, pageHead, fmtDate } = context;
    setPage('AI Career Roadmap', 'Career intelligence');
    setContextAction();

    const status = await api('/roadmap/status');
    const photo = '<section class="roadmap-photo-hero" aria-labelledby="roadmap-hero-title"><div class="roadmap-photo-copy"><span class="roadmap-hero-kicker">MAKE YOUR NEXT MOVE</span><h1 id="roadmap-hero-title">Your Career Roadmap</h1><div class="roadmap-hero-steps"><span>Plan</span><span>Learn</span><span>Build</span></div></div></section>';
    if (!status.allowed) {
      root().innerHTML = photo +
      '<div class="metric-grid">' +
        '<article class="metric-card"><small>Roadmap-only unlock</small><strong>₹' + esc(status.price_inr || 20) + '</strong><span>one-time feature access</span></article>' +
        '<article class="metric-card"><small>Free trial</small><strong>Not included</strong><span>The 3-day free trial cannot generate Career Roadmaps</span></article>' +
        '<article class="metric-card"><small>PlaceAI Premium</small><strong>Included</strong><span>Active paid individual plan</span></article>' +
        '<article class="metric-card"><small>University students</small><strong>Included</strong><span>Institution-sponsored access</span></article>' +
      '</div>' +
      '<section class="panel"><div class="panel-head"><div><h2>Unlock Career Roadmap</h2><p>' + esc(status.message || '') + '</p></div></div>' +
        '<div class="two-panel"><div class="ai-box"><div class="ai-box-head"><span>₹20 ONE-TIME</span></div><p>Unlock only Career Roadmap on this student account. This does not unlock other PlaceAI Premium features.</p>' +
        (status.checkout_enabled ? '<button class="button button-primary" data-action="roadmap-checkout">Unlock for ₹20</button>' : '<button class="button button-primary" disabled aria-disabled="true">₹20 checkout awaiting payment gateway activation</button>') +
        '</div><div class="ai-box"><div class="ai-box-head"><span>PLACEAI PREMIUM</span></div><p>Career Roadmap is included with an active PlaceAI Premium student plan.</p><button class="button button-secondary" data-view="billing">View plan & billing</button></div></div>' +
        '<div class="note-box"><strong>Choose the access that fits you.</strong><p>University-sponsored and paid student access include Career Roadmap. The free trial does not include roadmap generation.</p></div>' +
      '</section>';
      return;
    }

    let latest = null;
    if (status.latest_available) latest = await api('/roadmap/latest');
    const page = photo;
    const editor = builderForm(esc, latest);

    if (latest) {
      root().innerHTML = page +
        '<section class="roadmap-plan-toolbar" aria-label="Saved roadmap actions">' +
          '<div class="roadmap-plan-toolbar-copy"><span class="section-kicker">YOUR SAVED PLAN</span><small>Updated ' + esc(fmtDate(latest.created_at)) + '</small></div>' +
          '<div class="roadmap-plan-toolbar-actions"><button class="button button-primary" type="button" data-study-roadmap="' + esc(latest.id) + '">Track this roadmap</button><button class="button button-secondary" type="button" data-action="roadmap-adjust">Adjust roadmap</button><button class="button button-secondary" type="button" data-action="roadmap-print">Print / save PDF</button></div>' +
        '</section>' +
        evidenceStartingPointHtml(latest, esc) +
        roadmapHtml(latest, esc, fmtDate) +
        '<details class="roadmap-adjust-panel panel"><summary><span><strong>Adjust roadmap inputs</strong><small>Change your target, starting point or weekly pace, then rebuild with current market evidence.</small></span><span aria-hidden="true">+</span></summary><div class="roadmap-adjust-body">' + editor + '</div></details>';
    } else {
      root().innerHTML = page + editor;
    }

    const extraOptions = root().querySelector('.roadmap-extra-options');
    extraOptions?.addEventListener('invalid', () => { extraOptions.open = true; }, true);
    const level = root().querySelector('#career-roadmap-form select[name="experience_level"]');
    if (level && latest && latest.input && latest.input.experience_level) level.value = latest.input.experience_level;
  }

  function register() {
    if (!window.PlaceAIStudentViews || typeof window.PlaceAIStudentViews.register !== 'function') return false;
    window.PlaceAIStudentViews.register('roadmap', render);
    return true;
  }

  if (!register()) {
    window.addEventListener('placeai:student-views-ready', register, { once: true });
  }

  document.addEventListener('click', event => { const button = event.target.closest('[data-study-roadmap]'); if (button && workspace) { window.PlaceAIStudy?.selectResource('roadmap', button.dataset.studyRoadmap); workspace.navigate('study-tracker'); } });

  document.addEventListener('submit', async event => {
    const form = event.target;
    if (!form || form.id !== 'career-roadmap-form') return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!workspace) return;

    const { api, toast, navigate } = workspace;
    const data = Object.fromEntries(new FormData(form).entries());
    const submit = form.querySelector('button[type="submit"]');
    const original = submit ? submit.textContent : '';
    if (submit) {
      submit.disabled = true;
      submit.textContent = 'Researching current market and building roadmap…';
    }

    const payload = {
      interests: splitList(data.interests),
      target_roles: splitList(data.target_roles),
      target_fields: splitList(data.target_fields),
      current_skills: splitList(data.current_skills),
      experience_level: data.experience_level || 'beginner',
      market_region: data.market_region || 'India',
      hours_per_week: Number(data.hours_per_week || 10),
      desired_timeline_days: data.desired_timeline_days ? Number(data.desired_timeline_days) : null,
      learning_style: data.learning_style || null,
      goals_constraints: data.goals_constraints || null
    };

    try {
      await api('/roadmap/generate', { method: 'POST', body: JSON.stringify(payload) });
      toast('Career roadmap created', 'Your current-market roadmap is ready and saved to your account.');
      await navigate('roadmap');
    } catch (error) {
      toast('Roadmap generation failed', roadmapFailureMessage(error), 'error');
      if (submit) {
        submit.disabled = false;
        submit.textContent = original;
      }
    }
  });

  document.addEventListener('click', async event => {
    const actionButton = event.target.closest?.('[data-action]');
    const action = actionButton?.dataset.action || '';
    if (!action || !workspace) return;

    if (action === 'roadmap-adjust') {
      event.preventDefault();
      const panel = root()?.querySelector('.roadmap-adjust-panel');
      if (!panel) return;
      panel.open = true;
      requestAnimationFrame(() => {
        panel.scrollIntoView({ behavior:'smooth', block:'start' });
        panel.querySelector('input[name="target_roles"]')?.focus({ preventScroll:true });
      });
      return;
    }

    if (action === 'roadmap-print') {
      event.preventDefault();
      window.print();
      return;
    }

    if (action !== 'roadmap-checkout') return;
    try {
      await workspace.api('/billing/roadmap-checkout', { method: 'POST' });
    } catch (error) {
      workspace.toast('Roadmap checkout unavailable', error.message, 'error');
    }
  });
})();
