(() => {
  'use strict';
  let serial = 0;
  const banner = '/static/opportunity-workplace.webp';
  const downloadIcon = '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true" focusable="false"><path d="M5 20h14v-2H5v2zm14-11h-4V3H9v6H5l7 7 7-7z"/></svg>';
  function preparationCard() {
    return `<section class="panel opportunity-preparation" aria-labelledby="prep-title"><div><h2 id="prep-title">Prepare for this role</h2><p>See what to study, how to practise for each round, and which questions to rehearse.</p></div><button class="button" type="button" data-insights-download>${downloadIcon}<span>Get insights PDF</span></button><p class="prep-status" role="status" aria-live="polite"></p></section>`;
  }
  async function downloadInsights(ctx, job, button) {
    const status = button.parentElement.querySelector('.prep-status');
    button.disabled = true;
    status.textContent = 'Preparing your guide…';
    try {
      const endpoint = job.is_preview ? '/students/opportunity-demo/insights.pdf'
        : `/students/jobs/${encodeURIComponent(job.id)}/insights.pdf`;
      const response = await ctx.api(endpoint, {method: job.is_preview ? 'GET' : 'POST'});
      const file = await response.blob();
      if (!button.isConnected) return;
      if (file.type !== 'application/pdf' || !file.size) throw new Error('The guide could not be downloaded.');
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      const role = String(job.title).replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').slice(0, 65);
      link.href = url;
      link.download = `PlaceAI-${role || 'role'}-interview-prep.pdf`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      status.textContent = 'Your guide is ready.';
    } catch (error) {
      status.textContent = error.message || 'The guide could not be downloaded. Try again.';
    } finally {
      button.disabled = false;
    }
  }
  function skillGapCard(job) {
    if (job.is_preview || job.is_demo || !job.required_skills?.length) return '';
    return `<section class="panel opportunity-section opportunity-skill-gap" aria-labelledby="skill-gap-title">
      <div class="panel-head"><div><h2 id="skill-gap-title">Role skill evidence</h2>
        <p>Compare this role’s required skills with your profile and quoted resume evidence.</p></div>
        <button class="button button-secondary" type="button" data-skill-gap-review>Review skill evidence</button>
      </div>
      <p class="table-secondary" data-skill-gap-status role="status" aria-live="polite">This review is on demand and does not certify skills or predict a hiring outcome.</p>
      <div data-skill-gap-results hidden></div>
    </section>`;
  }
  function renderSkillGap(data, ctx) {
    const e = value => ctx.esc(String(value ?? ''));
    const labels = {
      documented: 'Documented in resume',
      partial: 'Mentioned; more detail needed',
      not_found: 'Not found in resume',
      not_reviewed: 'Resume not reviewed',
    };
    const items = (data.evidence_items || []).map(item => {
      const quotes = (item.evidence || []).map(row =>
        `<blockquote class="opportunity-skill-quote"><p>${e(row.quote)}</p><small>Page ${e(row.page)} · line ${e(row.line)}</small></blockquote>`
      ).join('');
      return `<article class="activity-item opportunity-skill-item">
        <div><strong>${e(item.skill)}</strong><span class="status-pill">${e(labels[item.status] || item.status)}</span>
          <p>${e(item.explanation)}</p>${quotes}
          <small>${e(item.practice_question)}</small>
        </div>
      </article>`;
    }).join('');
    const evidenceValue = data.resume_evidence_percentage == null
      ? 'Not reviewed' : `${e(data.resume_evidence_percentage)}%`;
    const profileValue = `${e(data.match_percentage)}%`;
    const assessment = data.assessment_summary || {};
    const assessmentText = assessment.completed_attempts
      ? `<section class="ai-box"><div class="ai-box-head"><span>MOCK INTERVIEW CONTEXT</span></div>
          <p>${e(assessment.completed_attempts)} completed attempt(s) · latest ${e(assessment.latest_score)}/100 · average ${e(assessment.average_score)}/100</p>
          <p>${e(assessment.note || 'Mock interview scores are preparation context only; they do not verify individual skills.')}</p></section>`
      : '';
    const suggestions = (data.learning_suggestions || []).map(item => {
      const url = website(item.url);
      const resource = url && url.startsWith('https://')
        ? `<a href="${e(url)}" target="_blank" rel="noopener noreferrer">${e(item.resource)}</a>`
        : e(item.resource);
      return `<li><strong>${e(item.skill)}:</strong> ${resource}</li>`;
    }).join('');
    const training = data.training_resource;
    const trainingUrl = training && website(training.url);
    const trainingCard = trainingUrl && trainingUrl.startsWith('https://')
      ? `<section class="opportunity-section"><h3>Optional training</h3><p>Enrollment is voluntary and does not change your application status.</p><a class="button button-secondary" href="${e(trainingUrl)}" target="_blank" rel="noopener noreferrer">${e(training.title)}</a></section>`
      : '';
    return `<div class="metric-grid">
      <article class="metric-card"><small>Profile + resume match</small><strong>${profileValue}</strong><span>A profile claim or supporting resume evidence is present.</span></article>
      <article class="metric-card"><small>Resume evidence coverage</small><strong>${evidenceValue}</strong><span>Documentary coverage only; not verified proficiency.</span></article>
      <article class="metric-card"><small>Resume status</small><strong>${data.resume_evidence_available ? 'Reviewed' : 'Not reviewed'}</strong><span>${data.resume_evidence_available ? 'Quoted page and line evidence is available.' : 'Upload a readable PDF to review evidence.'}</span></article>
    </div>
    <div class="note-box"><strong>How to read this review</strong>
      <p>“Documented” means a resume line describes using the skill. “Partial” means the skill is mentioned but applied experience is unclear. “Not found” means no supporting line was found in the resume, not that you lack the skill. Profile claims and interview scores remain separate evidence sources.</p>
    </div>
    <div class="activity-list">${items || '<p class="table-secondary">No required skills were published for this role.</p>'}</div>
    ${data.profile_only_skills?.length ? `<p class="table-secondary"><strong>Profile-only claims:</strong> ${data.profile_only_skills.map(e).join(', ')}. Add a truthful project or experience example to your resume where appropriate.</p>` : ''}
    ${data.not_reviewed_skills?.length ? `<p class="table-secondary"><strong>Not reviewed:</strong> ${data.not_reviewed_skills.map(e).join(', ')}. These are not treated as missing skills.</p>` : ''}
    ${assessmentText}
    ${trainingCard}
    ${suggestions ? `<section class="opportunity-section"><h3>Suggested practice resources</h3><ul>${suggestions}</ul><p class="table-secondary">Review each resource before using it. Suggestions are not endorsements or certification.</p></section>` : ''}
    <div class="row-actions"><button class="button button-secondary" type="button" data-skill-gap-download>Download PDF evidence report</button></div>`;
  }
  async function downloadSkillGap(ctx, job, button, panel) {
    const status = panel.querySelector('[data-skill-gap-status]');
    button.disabled = true;
    if (status) status.textContent = 'Preparing your evidence report…';
    try {
      const response = await ctx.api(`/ai/skill-gap/${encodeURIComponent(job.id)}/report.pdf`);
      const file = await response.blob();
      if (!button.isConnected) return;
      if (file.type !== 'application/pdf' || !file.size) {
        throw new Error('The skill evidence report could not be downloaded.');
      }
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      const role = String(job.title || 'role').replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').slice(0, 65);
      link.href = url;
      link.download = `PlaceAI-${role || 'role'}-skill-evidence.pdf`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      if (status) status.textContent = 'Your evidence report is ready.';
    } catch (error) {
      if (status) status.textContent = error.message || 'The report could not be downloaded. Try again.';
    } finally {
      if (button.isConnected) button.disabled = false;
    }
  }
  async function loadSkillGap(ctx, job, panel, button) {
    const status = panel.querySelector('[data-skill-gap-status]');
    const results = panel.querySelector('[data-skill-gap-results]');
    if (!status || !results || button.disabled) return;
    button.disabled = true;
    status.textContent = 'Reviewing the role against your profile and current resume…';
    results.hidden = true;
    try {
      const data = await ctx.api(`/ai/skill-gap/${encodeURIComponent(job.id)}`);
      if (!panel.isConnected) return;
      results.innerHTML = renderSkillGap(data, ctx);
      results.hidden = false;
      const downloadButton = results.querySelector('[data-skill-gap-download]');
      if (downloadButton) {
        downloadButton.addEventListener('click', () => downloadSkillGap(ctx, job, downloadButton, panel));
      }
      status.textContent = 'Review complete. Use the evidence to decide what to improve next.';
    } catch (error) {
      if (panel.isConnected) status.textContent = error.message || 'The skill review is unavailable right now.';
    } finally {
      if (button.isConnected) button.disabled = false;
    }
  }
  function demoCard() {
    return `<section class="panel opportunity-demo-card" aria-labelledby="opportunity-demo-title"><img src="/static/technova-demo.svg" alt="" width="64" height="64"><div><span class="section-kicker">Fictional demonstration</span><h2 id="opportunity-demo-title">Explore a TechNova opportunity</h2><p>Preview the role, registration and company layout. This is sample data, not a real vacancy.</p></div><button class="button button-secondary" data-action="preview-opportunity" type="button">View TechNova demo</button></section>`;
  }
  const website = value => {
    try { const url = new URL(value); return ['https:','http:'].includes(url.protocol) && !url.username && !url.password ? url.href : ''; }
    catch { return ''; }
  };
  function render(job, ctx) {
    const e = value => ctx.esc(String(value ?? ''));
    const paragraphs = value => String(value || '').split(/\n\s*\n/).filter(Boolean).map(text => `<p>${e(text).replace(/\n/g,'<br>')}</p>`).join('');
    const date = value => {
      if (!value || Number.isNaN(Date.parse(value))) return 'Not specified';
      const normalized = /(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + 'Z';
      return new Intl.DateTimeFormat('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'}).format(new Date(normalized)) + ' IST';
    };
    const company = job.company || {}, site = website(company.website), eligibility = job.eligibility;
    const logo = job.logo_url === '/static/technova-demo.svg' ? `<img src="${job.logo_url}" alt="TechNova fictional demo logo" width="80" height="80">` : `<span aria-hidden="true">${e((job.company_name || 'Company').split(/\s+/).map(word=>word[0]).slice(0,2).join('').toUpperCase())}</span>`;
    const reasons = [...(eligibility && !eligibility.eligible ? eligibility.reasons || [] : []), ...(job.policy && !job.policy.allowed ? job.policy.reasons || [] : [])];
    const readiness = job.application_readiness;
    if (readiness?.required && !readiness.agreement_ready) reasons.push('This partnership role is temporarily unavailable.');
    const missing = readiness?.required && !job.already_applied && readiness.agreement_ready ? readiness.missing || [] : [];
    const preparation = missing.length ? `<div class="opportunity-note">
        <p>Complete these items before applying: ${missing.map(e).join(', ')}.</p>
        <div class="row-actions">
          ${missing.some(item=>item!=='resume') ? '<button type="button" class="button button-secondary" data-view="profile">Complete profile</button>' : ''}
          ${missing.includes('resume') ? '<button type="button" class="button button-secondary" data-view="resume">Upload resume</button>' : ''}
        </div>
      </div>` : '';
    const apply = job.is_preview ? `<button class="button button-primary button-full" data-action="demo-opportunity-info" type="button">Preview demo application</button><p class="opportunity-note">Demonstration only. No application is sent.</p>` : `<button class="button button-primary button-full" type="button" ${job.can_apply ? `data-action="apply-job" data-id="${e(job.id)}"` : 'disabled'}>${job.already_applied ? 'Applied' : job.can_apply ? (job.is_demo ? 'Register for demo' : 'Apply now') : missing.length ? 'Application requirements pending' : 'Application unavailable'}</button>${reasons.length ? `<ul class="opportunity-note">${reasons.map(reason=>`<li>${e(reason)}</li>`).join('')}</ul>` : ''}${preparation}`;
    return `<article class="opportunity-detail"><header class="opportunity-hero"><img src="${banner}" alt="" width="2172" height="724" fetchpriority="high"><button class="opportunity-back" type="button" data-action="opportunity-list"><span aria-hidden="true">←</span> Opportunity list</button><span class="opportunity-image-label">Illustrative workplace</span></header><div class="opportunity-detail-grid"><div class="opportunity-main"><section class="panel opportunity-identity"><div class="opportunity-heading"><div class="opportunity-logo">${logo}</div><div><div class="opportunity-badges">${job.is_demo ? '<span class="opportunity-demo-badge">Fictional demo</span>' : ''}<span>${job.visibility === 'campus' ? 'Campus opportunity' : 'Public opportunity'}</span>${eligibility ? `<span>${eligibility.eligible ? 'Meets drive criteria' : 'Check eligibility'}</span>` : ''}</div><h1 tabindex="-1">${e(job.title)}</h1><p class="opportunity-company-name">${e(job.company_name || 'Company name not provided')}</p></div></div><dl class="opportunity-facts"><div><dt>Employment type</dt><dd>${e(job.job_type || 'Not provided')}</dd></div><div><dt>Location</dt><dd>${e(job.location || 'Not provided')}</dd></div><div><dt>Compensation / CTC</dt><dd>${e(job.salary_range || 'Not provided')}</dd></div>${job.experience_required ? `<div><dt>Experience</dt><dd>${e(job.experience_required)}</dd></div>` : ''}</dl></section><div class="opportunity-mobile-apply">${apply}</div>${preparationCard()}${skillGapCard(job)}${job.is_demo ? '<p class="opportunity-demo-notice" role="note">TechNova is a fictional PlaceAI demonstration. Company details, eligibility and compensation are illustrative, not an employment offer.</p>' : ''}<section class="panel opportunity-section"><h2>Role description</h2><div class="opportunity-description">${paragraphs(job.description || 'The recruiter has not provided a description.')}</div>${job.required_skills?.length ? `<h3>Required skills</h3><ul class="opportunity-skills-list">${job.required_skills.map(skill=>`<li>${e(skill)}</li>`).join('')}</ul>` : ''}${job.preferred_roles?.length ? `<h3>Preferred role interests</h3>${paragraphs(job.preferred_roles.join(', '))}` : ''}</section><section class="panel opportunity-section"><h2>Eligibility criteria</h2>${job.criteria?.length ? `<dl class="opportunity-criteria">${job.criteria.map(rule=>`<div><dt>${e(rule.label)}</dt><dd>${e(rule.value)}</dd></div>`).join('')}</dl>` : '<p>No additional academic criteria have been published. Your institution’s placement policies are checked when you apply.</p>'}${eligibility?.summary ? paragraphs(eligibility.summary) : ''}</section><section class="panel opportunity-section"><h2>Selection process</h2>${job.selection_process?.length ? `<ol class="opportunity-process">${job.selection_process.map(stage=>`<li>${e(stage)}</li>`).join('')}</ol>` : '<p>The recruiter or placement office has not published the selection stages yet.</p>'}</section></div><aside class="opportunity-sidebar" aria-label="Registration and organization details"><div class="panel opportunity-apply">${apply}</div><section class="panel opportunity-section"><h2>Registration schedule</h2>${job.is_preview ? '<p>Preview available anytime</p>' : `<dl class="opportunity-schedule"><div><dt>Published</dt><dd>${e(date(job.created_at))}</dd></div><div><dt>Closes</dt><dd>${e(date(job.deadline))}</dd></div></dl>`}${job.registration_notes ? `<details class="opportunity-registration"><summary>Registration details</summary>${paragraphs(job.registration_notes)}</details>` : ''}</section><section class="panel opportunity-section"><h2>About the organization</h2><h3>${e(company.name || job.company_name || 'Organization')}</h3>${company.about ? paragraphs(company.about) : ''}<dl class="opportunity-schedule">${company.industry ? `<div><dt>Industry</dt><dd>${e(company.industry)}</dd></div>` : ''}${company.size ? `<div><dt>Organization size</dt><dd>${e(company.size)}</dd></div>` : ''}${site ? `<div><dt>Website</dt><dd><a href="${e(site)}" target="_blank" rel="noopener noreferrer">${e(new URL(site).hostname)}<span class="sr-only"> (opens in new tab)</span></a></dd></div>` : ''}</dl></section><section class="panel opportunity-section"><h2>Contact</h2><p>${e(company.contact || 'Contact your placement office.')}</p></section></aside></div></article>`;
  }
  async function open(ctx, id, preview = false) {
    const version = ++serial;
    const panel = document.querySelector('#app-content');
    ctx.state.opportunityFilters = {search:document.querySelector('#job-search')?.value || '', type:document.querySelector('#job-type-filter')?.value || ''};
    ctx.setPage('Opportunity details','Student workspace'); ctx.setContextAction();
    panel.innerHTML = `<div data-opportunity-loading="${version}" class="panel" role="status">Loading opportunity…</div>`;
    const loading = panel.firstElementChild;
    try {
      const job = await ctx.api(preview ? '/students/opportunity-demo' : `/students/jobs/${encodeURIComponent(id)}`);
      if (version !== serial || ctx.state.view !== 'opportunities' || !panel.contains(loading)) return;
      panel.innerHTML = render(job, ctx);
      const insightsButton = panel.querySelector('[data-insights-download]');
      insightsButton.addEventListener('click', () => downloadInsights(ctx, job, insightsButton));
      const skillGapButton = panel.querySelector('[data-skill-gap-review]');
      if (skillGapButton) {
        skillGapButton.addEventListener('click', () => loadSkillGap(ctx, job, panel, skillGapButton));
      }
      panel.querySelector('h1')?.focus({preventScroll:true});
      window.scrollTo({top:0,behavior:'instant'});
    } catch (error) {
      if (version !== serial || ctx.state.view !== 'opportunities' || !panel.contains(loading)) return;
      panel.innerHTML = `<section class="panel"><h1>Opportunity unavailable</h1><p role="alert">${ctx.esc(error.message)}</p><button class="button button-secondary" data-action="opportunity-list">Back to opportunities</button></section>`;
    }
  }
  window.PlaceAIOpportunities = Object.freeze({open, demoCard, cancel:()=>{serial += 1;}});
})();
