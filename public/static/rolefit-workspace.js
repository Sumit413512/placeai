function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function button(text, primary = false) {
  const el = node('button', text, primary ? 'button button-primary' : 'button button-secondary');
  el.type = 'button';
  return el;
}
function field(text, control) {
  const el = node('label');
  el.append(node('span', text), control);
  return el;
}
function option(text, value) {
  const el = node('option', text);
  el.value = value;
  return el;
}
async function optional(api, path) {
  try { return await api(path); }
  catch (e) { if (e.status === 404) return null; throw e; }
}
function body(method, value) {
  return {method, body: JSON.stringify(value)};
}
function hasTimeRemaining(deadline) {
  if (!deadline) return true;
  // Job timestamps without offsets use UTC on the server.
  const value = /(?:Z|[+-]\d{2}:\d{2})$/i.test(deadline) ? deadline : `${deadline}Z`;
  return Date.parse(value) > Date.now();
}
const evidenceLabels = {
  independently_assessed: 'Independent assessment', simulated_workplace: 'Simulated workplace',
  practice_observed: 'Observed practice', project_contribution: 'Student-recorded project',
  self_reported: 'Self-reported skill'
};

export async function mountRecruiterRoleFit({root, api, isCurrent}) {
  if (!document.getElementById('rolefit-styles')) {
    const style = node('link');
    style.id = 'rolefit-styles'; style.rel = 'stylesheet'; style.href = '/static/rolefit-workspace.css?v=2';
    document.head.append(style);
  }
  const main = node('section', undefined, 'rolefit-workspace');
  const status = node('p', 'Loading your roles…', 'rolefit-status');
  status.setAttribute('role', 'status');
  main.append(node('span', 'PlaceAI · Recruiter workspace', 'rolefit-eyebrow'), node('h1', 'Hiring Intelligence'),
    node('p', 'Review role-specific evidence from candidates who chose to share. You decide who to shortlist; RoleFit never rejects an applicant.'), status);
  root.replaceChildren(main);
  const alive = () => main.isConnected && isCurrent();
  const report = (message, error = false) => {
    if (!alive()) return;
    status.textContent = message;
    status.classList.toggle('rolefit-error', error);
  };
  const jobs = (await api('/recruiters/rolefit/jobs')).filter(j => (
    j.approval_status === 'approved' && j.is_active !== false && hasTimeRemaining(j.deadline)
  ));
  if (!alive()) return;
  if (!jobs.length) return report('No active approved roles. Check your job approvals or post a role.');
  const role = node('select');
  role.append(...jobs.map(j => option(j.title, j.id)));
  const picker = node('section', undefined, 'rolefit-card');
  picker.append(node('h2', '1. Choose a role'), field('Approved job', role));
  const criteriaPanel = node('section', undefined, 'rolefit-card');
  const reviewPanel = node('section', undefined, 'rolefit-card');
  main.append(picker, criteriaPanel, reviewPanel);
  let generation = 0;

  async function loadRole() {
    const epoch = ++generation;
    const valid = () => alive() && epoch === generation;
    const path = `/recruiters/rolefit/jobs/${encodeURIComponent(role.value)}`;
    criteriaPanel.replaceChildren();
    reviewPanel.replaceChildren();
    report('Loading criteria…');
    let confirmed = await optional(api, `${path}/blueprints/latest`);
    if (!valid()) return;
    const plan = confirmed || await api(`${path}/suggested-blueprint`);
    if (!valid()) return;
    const form = node('form', undefined, 'rolefit-form');
    const rows = node('div');
    const add = button('Add skill');
    const save = button('Confirm criteria', true); save.type = 'submit';
    const run = button('Review matching candidates', true);
    const statusNote = node('p', undefined, 'rolefit-muted');
    const results = node('div', undefined, 'rolefit-results');
    let busy = false, dirty = false;
    let lastBody, submitId, runId, runRevision;
    function refresh() {
      add.disabled = busy || rows.children.length >= 20;
      save.disabled = busy;
      run.disabled = busy || dirty || !confirmed;
      role.disabled = busy;
      statusNote.textContent = dirty ? 'Confirm your changes before reviewing candidates.'
        : confirmed ? `Confirmed version ${confirmed.revision_number}` : 'No confirmed criteria yet.';
    }
    const formCriteria = () => [...rows.children].map(group => ({
      label: group.querySelector('[name=skill]').value.trim(),
      importance: group.querySelector('[name=importance]').value,
      weight: Number(group.querySelector('[name=weight]').value)
    }));
    const markDirty = () => { dirty = true; refresh(); };
    function row(entry = {}) {
      if (rows.children.length >= 20) return;
      const group = node('div', undefined, 'rolefit-criterion');
      const name = node('input'); name.name = 'skill'; name.required = true; name.maxLength = 120; name.value = entry.label || '';
      const kind = node('select'); kind.name = 'importance';
      kind.append(option('Required', 'required'), option('Preferred', 'preferred')); kind.value = entry.importance || 'required';
      const weight = node('input'); weight.name = 'weight'; weight.type = 'number';
      weight.required = true; weight.min = '1'; weight.max = '20'; weight.step = '1'; weight.value = entry.weight || 5;
      const remove = button('Remove');
      remove.addEventListener('click', () => {
        if (!busy && rows.children.length > 1) { group.remove(); dirty = true; refresh(); }
      });
      for (const control of [name, kind, weight]) {
        control.addEventListener('input', markDirty);
        control.addEventListener('change', markDirty);
      }
      group.append(field('Technical skill', name), field('Importance', kind), field('Weight', weight), remove);
      rows.append(group);
    }
    (plan.criteria || []).forEach(row);
    if (!rows.children.length) row();
    add.addEventListener('click', () => { row(); dirty = true; refresh(); });
    form.append(rows, add, save, statusNote);
    criteriaPanel.append(node('h2', '2. Confirm role criteria'),
      node('p', 'Choose technical skills and weights. Higher weights matter more, but no skill automatically rejects a candidate.'), form);
    reviewPanel.append(node('h2', '3. Review and shortlist'), run, results);
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (busy) return;
      const criteria = formCriteria();
      const key = JSON.stringify(criteria);
      if (lastBody !== key) { submitId = crypto.randomUUID(); lastBody = key; }
      busy = true; refresh();
      try {
        const data = await api(`${path}/blueprints`, body('POST', {criteria, request_id: submitId}));
        if (!valid()) return;
        confirmed = data; dirty = false;
        results.replaceChildren();
        report('Criteria confirmed. Candidates can choose to share for this version.');
      } catch (e) { if (valid()) report(e.message, true); }
      finally { if (valid()) { busy = false; refresh(); } }
    });

    function render(data) {
      results.replaceChildren();
      if (!data.candidates?.length) {
        results.append(node('p', 'No eligible candidates are currently sharing evidence for this role.'));
        return;
      }
      for (const candidate of data.candidates) {
        const card = node('article', undefined, 'rolefit-candidate');
        card.append(node('h3', candidate.full_name), node('p', candidate.rolefit_score > 0
          ? `${candidate.rolefit_score} / 100 overall evidence support` : 'Not enough matching evidence', 'rolefit-score'),
        node('p', candidate.all_required_met
          ? 'All required criteria have independent PlaceAI evidence.'
          : `${candidate.required_evidence_score ?? 0} / 100 required-evidence support. Review the gaps; this is not an automatic rejection.`,
        'rolefit-muted'));
        const why = node('details'); const evidence = node('ul');
        why.append(node('summary', 'Why this result?'), evidence);
        for (const item of candidate.criteria || []) {
          const li = node('li');
          const meaning = item.matched ? evidenceLabels[item.evidence_class] || 'Matching evidence' : 'Unknown — no supporting evidence shared';
          li.append(node('strong', `${item.label}: ${meaning}`), node('p', item.limitation));
          const proofs = item.evidence_proofs?.length
            ? item.evidence_proofs
            : (item.evidence_titles || []).map(title => ({title, verification: item.verification}));
          if (proofs.length) {
            const proof = node('ul');
            for (const source of proofs) {
              proof.append(node('li', `${source.title} — ${source.verification || 'source recorded by PlaceAI'}`));
            }
            li.append(proof);
          }
          evidence.append(li);
        }
        const choice = button('');
        const update = () => {
          choice.textContent = candidate.shortlisted ? 'Remove from shortlist' : 'Add to shortlist';
          choice.setAttribute('aria-pressed', String(candidate.shortlisted));
        };
        update();
        choice.addEventListener('click', async () => {
          choice.disabled = true;
          try {
            const action = `/recruiters/rolefit/runs/${encodeURIComponent(data.id)}/candidates/${encodeURIComponent(candidate.student_id)}/shortlist`;
            const state = await api(action, body('PUT', {shortlisted: !candidate.shortlisted}));
            if (!valid() || !card.isConnected) return;
            candidate.shortlisted = state.shortlisted; update();
            report(candidate.shortlisted ? 'Added to this run’s shortlist.' : 'Removed from this run’s shortlist.');
          } catch (e) { if (valid()) { if (e.status === 404) card.remove(); report(e.message, true); } }
          finally { choice.disabled = false; }
        });
        card.append(why, choice); results.append(card);
      }
    }
    run.addEventListener('click', async () => {
      if (busy || dirty || !confirmed) return;
      const canonical = (confirmed.criteria || []).map(({ label, importance, weight }) => ({ label, importance, weight }));
      if (JSON.stringify(formCriteria()) !== JSON.stringify(canonical)) { markDirty(); return; }
      if (!runId || runRevision !== confirmed.id) { runId = crypto.randomUUID(); runRevision = confirmed.id; }
      busy = true; refresh(); results.replaceChildren();
      try {
        const data = await api(`${path}/runs`, body('POST', {request_id: runId, role_revision_id: confirmed.id}));
        if (!valid()) return;
        runId = null; render(data); report('Review the evidence and choose whom to shortlist.');
      } catch (e) { if (valid()) report(e.message, true); }
      finally { if (valid()) { busy = false; refresh(); } }
    });
    refresh();
    const latest = confirmed ? await optional(api, `${path}/runs/latest`) : null;
    if (!valid()) return;
    if (latest && latest.role_revision?.id === confirmed?.id) render(latest);
    report('Review the criteria, then check consenting candidates.');
  }

  role.addEventListener('change', () => loadRole().catch(e => report(e.message, true)));
  await loadRole();
}


export async function mountStudentRoleFit({root, api, isCurrent}) {
  if (!document.getElementById('rolefit-styles')) {
    const style = node('link');
    style.id = 'rolefit-styles'; style.rel = 'stylesheet'; style.href = '/static/rolefit-workspace.css?v=2';
    document.head.append(style);
  }
  const view = node('section', undefined, 'rolefit-workspace');
  const status = node('p', 'Loading your choices…', 'rolefit-status');
  status.setAttribute('role', 'status');
  const picks = node('section', undefined, 'rolefit-card');
  const choices = node('section', undefined, 'rolefit-card');
  view.append(node('span', 'PlaceAI · Student workspace', 'rolefit-eyebrow'), node('h1', 'Hiring evidence sharing'),
    node('p', 'Choose whether to share relevant skills and practice evidence with each recruiter. This is separate from your application.'), status, picks, choices);
  root.replaceChildren(view);
  let generation = 0;
  const alive = () => view.isConnected && isCurrent();
  function report(message, error = false) {
    if (!alive()) return;
    status.textContent = message;
    status.classList.toggle('rolefit-error', error);
  }
  const path = id => `/students/rolefit/revisions/${encodeURIComponent(id)}/sharing`;
  const expiry = value => value ? new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : '';

  async function refresh(message, selected = '') {
    const current = ++generation;
    const payload = await api('/students/rolefit/choices');
    if (!alive() || current !== generation) return;
    picks.replaceChildren(node('h2', 'Review a sharing request'));
    choices.replaceChildren(node('h2', 'Sharing you can withdraw'));
    const available = payload.available || [];
    const outstanding = payload.outstanding || [];
    report(message || 'Nothing is shared unless you choose to share it.');
    if (payload.has_more) choices.append(node('p', 'Showing recent choices first. Refresh after withdrawing a choice.'));
    if (!outstanding.length) choices.append(node('p', 'No unexpired sharing choices.'));
    for (const grant of outstanding) {
      const item = node('article', undefined, 'rolefit-candidate');
      const withdraw = button('Stop sharing');
      withdraw.setAttribute('aria-label', `Stop sharing for ${grant.role_title} at ${grant.company}`);
      withdraw.addEventListener('click', async () => {
        withdraw.disabled = true;
        try {
          await api(path(grant.role_revision_id), {method: 'DELETE'});
          if (alive()) await refresh('Sharing stopped. This recruiter can no longer see your RoleFit results for that request.');
        } catch (e) { report(e.message, true); withdraw.disabled = false; }
      });
      item.append(node('h3', grant.role_title), node('p', grant.company),
        node('p', `Permission expires ${expiry(grant.expires_at_utc)}.`), withdraw);
      choices.append(item);
    }
    if (!available.length) {
      picks.append(node('p', 'No approved roles currently have a sharing request available to you.'));
      return;
    }
    const selector = node('select');
    selector.append(option('Choose a role', ''), ...available.map(item =>
      option(`${item.role_title} · ${item.company}`, item.role_revision_id)));
    const notice = node('div', undefined, 'rolefit-form');
    picks.append(field('Role and company', selector), notice);
    let disclosure = 0;
    async function show(id) {
      const epoch = ++disclosure;
      notice.replaceChildren();
      if (!id) return;
      const data = await api(path(id));
      if (!alive() || current !== generation || epoch !== disclosure) return;
      if (!data || data.role_revision_id !== id) return;
      const list = node('ul');
      for (const item of data.shared || []) list.append(node('li', item));
      notice.append(node('h3', `${data.role_title} at ${data.recipient_company}`),
        node('p', data.purpose), list, node('p', data.choice));
      if (data.sharing) {
        notice.append(node('p', `You are sharing until ${expiry(data.sharing_expires_at_utc)}. You can stop below.`));
        return;
      }
      notice.append(node('p', `If you share, this permission ends by ${expiry(data.proposed_expires_at_utc)}.`));
      const confirm = node('input'); confirm.type = 'checkbox';
      const grant = button('Share evidence for this role', true);
      grant.disabled = true;
      confirm.addEventListener('change', () => { grant.disabled = !confirm.checked; });
      grant.addEventListener('click', async () => {
        if (!confirm.checked) return;
        grant.disabled = true; selector.disabled = true; confirm.disabled = true;
        try {
          await api(path(id), body('PUT', {confirmation: true, policy_version: data.policy_version}));
          if (alive()) await refresh('Evidence sharing is on for this role.', id);
        } catch (e) {
          report(e.message, true);
          selector.disabled = false; confirm.disabled = false; grant.disabled = !confirm.checked;
        }
      });
      notice.append(field('I choose to share the listed evidence with this recruiter for this role.', confirm), grant);
    }
    selector.addEventListener('change', () => show(selector.value).catch(e => report(e.message, true)));
    if (available.some(item => item.role_revision_id === selected)) {
      selector.value = selected;
      await show(selected);
    }
  }
  await refresh();
}
