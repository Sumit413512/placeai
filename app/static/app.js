(() => {
  'use strict';
  if (window.__PLACEAI_APP_CORE_LOADED__) return;
  window.__PLACEAI_APP_CORE_LOADED__ = true;

  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const esc = (v = '') => String(v ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
  function safeExternalWebUrl(value) {
    if (typeof value !== 'string' || value.length > 2000 || /[\u0000-\u001f\u007f]/.test(value)) return null;
    try {
      const url = new URL(value.trim());
      return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : null;
    } catch { return null; }
  }
  const apiErrors = window.PlaceAIApiErrors;
  const fmtDate = v => v ? new Intl.DateTimeFormat('en-IN', { day:'2-digit', month:'short', year:'numeric' }).format(new Date(v)) : '—';
  const initials = v => (String(v || 'User').trim().split(/\s+/).slice(0,2).map(x => x[0] || '').join('').replace(/[^A-Za-z0-9]/g,'').toUpperCase().slice(0,2) || 'U');
  const statusBadge = v => `<span class="status-badge status-${esc(v)}">${esc(v)}</span>`;
  const tags = values => `<div class="skill-tags">${(values || []).slice(0,5).map(x => `<span class="skill-tag">${esc(x)}</span>`).join('')}</div>`;

  const navIcons = {
    dashboard:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
    opportunities:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2"/></svg>',
    applications:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h10a2 2 0 0 1 2 2v14H8z"/><path d="M8 8H4v12h12M11 9h6M11 13h6M11 17h4"/></svg>',
    drives:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></svg>',
    resume:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v5h5M9 12h6M9 16h6"/></svg>',
    notifications:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></svg>',
    profile:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
    jobs:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 12h18"/></svg>',
    candidates:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2"/><path d="M3 20a6 6 0 0 1 12 0M14 20a5 5 0 0 1 7 0"/></svg>',
    analytics:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>',
    students:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m2 9 10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5M22 9v6"/></svg>',
    recruiters:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21V6l7-3v18M10 9h11v12M6 9h1M6 13h1M6 17h1M14 13h3M14 17h3"/></svg>',
    audit:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/></svg>',
    organizations:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21V7l9-4 9 4v14M8 10h2M14 10h2M8 14h2M14 14h2M9 21v-4h6v4"/></svg>',
    leads:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4zM4 9h16M8 13h8M8 17h5"/></svg>',
    interviews:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M17 8h4M19 6v4M16 14h5v6h-5z"/></svg>',
    offers:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h14v18H5zM8 7h8M8 11h8M8 15h5"/><path d="m15 18 2 2 4-4"/></svg>',
    readiness:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19V9M10 19V5M16 19v-7M22 19H2"/><path d="m4 7 5-3 6 4 5-4"/></svg>',
    documents:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6zM14 3v5h5M9 12h6M9 16h4"/></svg>',
    assistant:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5h14v11H9l-4 4z"/><path d="M9 9h.01M12 9h.01M15 9h.01"/></svg>',
    calendar:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18M7 14h3M14 14h3M7 18h3"/></svg>',
    announcements:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11v2l4 1 9 5V5L8 10zM8 14l1 6h3"/></svg>',
    incidents:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 3 20h18z"/><path d="M12 9v5M12 17h.01"/></svg>',
    approvals:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18H6zM9 8h6M9 12h3"/><path d="m13 16 2 2 4-4"/></svg>',
    pipeline:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="6" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="18" r="2"/><path d="m7 7 3.5 3.5M13.5 13.5 17 17"/></svg>',
    verification:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6z"/><path d="m8.5 12 2.2 2.2 4.8-5"/></svg>',
    communications:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H8l-4 4z"/><path d="M8 9h8M8 12h5"/></svg>',
    attention:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 17h.01"/></svg>',
    analytics2:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V11M10 20V4M16 20v-6M22 20H2"/><path d="m4 8 5-3 6 4 5-5"/></svg>',
    attendance:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h3v3h-3zM18 18h3v3h-3zM18 14h3v2h-3zM14 18h2v3h-2z"/></svg>',
    policies:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h14v18H5zM8 7h8M8 11h8M8 15h5"/><circle cx="17" cy="17" r="2"/></svg>',
    'custom-fields':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v14H4zM8 9h8M8 13h5"/><path d="M17 14v5M14.5 16.5h5"/></svg>',
    reports:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h14v18H5zM8 16v-4M12 16V8M16 16v-6"/></svg>'
  };
  navIcons['mock-interview'] = navIcons.interviews;
  navIcons.integrations = navIcons.verification;
  navIcons.registrations = navIcons.students;
  navIcons.engagement = navIcons.analytics;
  navIcons.billing = navIcons.offers;
  navIcons.roadmap = navIcons.readiness;
  navIcons['learning-hub'] = navIcons.documents;
  navIcons['study-tracker'] = navIcons.roadmap;
  navIcons['coding-lab'] = navIcons.documents;
  navIcons['virtual-company'] = navIcons.opportunities;
  navIcons['skill-passport'] = navIcons.verification;
  navIcons['builder-lab'] = navIcons.roadmap;
  navIcons['verified-jobs'] = navIcons.opportunities;
  navIcons['external-opportunities'] = navIcons.opportunities;
  navIcons['opportunity-review'] = navIcons.verification || navIcons.opportunities;
  navIcons['opportunity-sources'] = navIcons.verification || navIcons.opportunities;
  const navIcon = id => `<span class="nav-icon">${navIcons[id] || navIcons.dashboard}</span>`;

  const state = {
    token: '',
    me: null,
    view: 'dashboard',
    nav: [],
    contextAction: null,
    profile: null,
    studentAccess: null,
  };

  const studentViewPlugins = new Map();
  window.PlaceAIStudentViews = Object.freeze({
    register(id, renderer) {
      const key = String(id || '').trim();
      if (!key || typeof renderer !== 'function') return false;
      studentViewPlugins.set(key, renderer);
      return true;
    }
  });
  window.dispatchEvent(new CustomEvent('placeai:student-views-ready'));

  function telemetryId(storage, key) {
    try {
      let value = storage.getItem(key);
      if (!value || value.length < 16 || value.length > 128) {
        value = globalThis.crypto?.randomUUID?.() || `${Date.now().toString(36)}_${Math.random().toString(36).slice(2)}_${Math.random().toString(36).slice(2)}`;
        storage.setItem(key, value);
      }
      return value;
    } catch {
      return `${Date.now().toString(36)}_${Math.random().toString(36).slice(2)}_${Math.random().toString(36).slice(2)}`;
    }
  }

  let placeAISessionId = null;

  function trackPageView(path) {
    if(!window.PlaceAIPrivacy?.analyticsAllowed())return;
    let placeAIVisitorId;
    try{placeAIVisitorId=telemetryId(localStorage,'placeai_visitor_id');}catch{return;}
    placeAISessionId ||= globalThis.crypto?.randomUUID?.() || `${Date.now().toString(36)}_${Math.random().toString(36).slice(2)}_${Math.random().toString(36).slice(2)}`;
    let referrerHost = '';
    try { referrerHost = document.referrer ? new URL(document.referrer).hostname : ''; } catch {}
    const headers = {'Content-Type':'application/json'};
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    fetch('/telemetry/page-view', {
      method: 'POST',
      headers,
      credentials: 'include',
      keepalive: true,
      body: JSON.stringify({
        visitor_id: placeAIVisitorId,
        session_id: placeAISessionId,
        path: String(path || location.pathname || '/').split('?')[0].split('#')[0],
        referrer_host: referrerHost || null,
      }),
    }).catch(() => {});
  }

  window.addEventListener('placeai:privacy-changed',()=>{placeAISessionId=null;trackPageView(location.pathname);});

  function toast(title, message = '', type = 'success') {
    const node = document.createElement('div');
    node.className = `toast ${type}`;
    node.innerHTML = `<div><strong>${esc(title)}</strong>${message ? `<span>${esc(message)}</span>` : ''}</div>`;
    $('#toast-region').appendChild(node);
    setTimeout(() => node.remove(), 3800);
  }

  let navigationEpoch = 0;
  async function api(path, options = {}, retry = true) {
    const requestEpoch = navigationEpoch;
    const assertCurrentRead = () => {
      if ((options.method || 'GET').toUpperCase() === 'GET' && !path.startsWith('/auth/') && requestEpoch !== navigationEpoch) {
        throw new DOMException('The workspace view changed.', 'AbortError');
      }
    };
    const headers = new Headers(options.headers || {});
    if (state.token) headers.set('Authorization', `Bearer ${state.token}`);
    if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
    const response = await fetch(path, { ...options, headers, credentials: 'include' });
    assertCurrentRead();
    if (response.status === 401 && retry && path !== '/auth/refresh') {
      const refreshed = await refreshSession();
      assertCurrentRead();
      if (refreshed) return api(path, options, false);
    }
    if (response.status === 204) return null;
    const contentType = response.headers.get('content-type') || '';
    if (!response.ok) {
      const data = contentType.includes('application/json') ? await response.json().catch(() => ({})) : {};
      throw apiErrors.createError(data, response.status);
    }
    if (contentType.includes('application/json')) { const data = await response.json(); assertCurrentRead(); return data; }
    return response;
  }

  async function refreshSession() {
    try {
      const r = await fetch('/auth/refresh', { method:'POST', headers:{'Content-Type':'application/json'}, body:'{}', credentials:'include' });
      if (!r.ok) return false;
      const data = await r.json();
      state.token = data.access_token;
      return true;
    } catch { return false; }
  }

  const modalFocusableSelector = 'input:not([type="hidden"]):not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])';
  const modalOpeners = {auth: null, generic: null};
  const modalScrollLockOwners = new Set();
  const modalElement = kind => kind === 'generic' ? $('#generic-modal') : $('#auth-overlay');
  const modalIsVisible = element => element && !element.classList.contains('hidden');
  const modalFocusables = element => [...element.querySelectorAll(modalFocusableSelector)].filter(item => item.getClientRects().length && !item.disabled);
  const topmostModal = () => {
    const generic = $('#generic-modal');
    if (modalIsVisible(generic)) return generic;
    const auth = $('#auth-overlay');
    return modalIsVisible(auth) ? auth : null;
  };
  const focusModal = element => {
    requestAnimationFrame(() => {
      if (!modalIsVisible(element)) return;
      const target = modalFocusables(element).find(item => /^(INPUT|SELECT|TEXTAREA)$/.test(item.tagName)) || element.querySelector('[data-action="close-auth"], [data-action="close-generic-modal"], button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])') || element;
      if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
      target.focus?.({preventScroll: true});
    });
  };
  const syncModalState = () => {
    for (const kind of ['auth', 'generic']) {
      if (modalIsVisible(modalElement(kind))) modalScrollLockOwners.add(kind);
      else modalScrollLockOwners.delete(kind);
    }
    document.body.classList.toggle('modal-open', modalScrollLockOwners.size > 0);
  };
  const rememberModalOpener = (kind = 'auth', candidate = document.activeElement) => {
    const dialog = modalElement(kind);
    const opener = candidate || document.activeElement;
    if (!opener || opener === document.body || dialog?.contains(opener)) return;
    if (typeof opener.focus === 'function') modalOpeners[kind] = opener;
  };
  const restoreModalOpener = (kind = 'auth') => {
    const opener = modalOpeners[kind];
    modalOpeners[kind] = null;
    requestAnimationFrame(() => {
      if (opener && document.contains(opener) && opener.getClientRects().length && !opener.disabled) {
        opener.focus?.();
        return;
      }
      const visible = topmostModal();
      if (visible) { focusModal(visible); return; }
    });
  };
  const trapModalTab = event => {
    const dialog = topmostModal();
    if (!dialog) return;
    const items = modalFocusables(dialog);
    if (!items.length) { event.preventDefault(); return; }
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (event.shiftKey && (active === first || !dialog.contains(active))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (active === last || !dialog.contains(active))) {
      event.preventDefault();
      first.focus();
    }
  };
  window.PlaceAIModalState = {sync: syncModalState, focusAuth: () => focusModal($('#auth-overlay')), rememberOpener: rememberModalOpener, restore: restoreModalOpener};

  function showAuth(view = 'login') {
    rememberModalOpener('auth');
    $('#auth-overlay').setAttribute('aria-labelledby', view === 'signup' ? 'auth-create-title' : view === 'reset' ? 'auth-reset-title' : 'auth-title');
    $('#auth-overlay').classList.remove('hidden');
    ['login-view','signup-view','reset-view'].forEach(id => $("#" + id).classList.add('hidden'));
    $("#" + (view === 'signup' ? 'signup-view' : view === 'reset' ? 'reset-view' : 'login-view')).classList.remove('hidden');
    syncModalState();
    focusModal($('#auth-overlay'));
  }
  function closeAuth(restoreFocus = true) {
    $('#auth-overlay').classList.add('hidden');
    syncModalState();
    if (restoreFocus) restoreModalOpener('auth');
    else modalOpeners.auth = null;
  }
  let activeLearningVideoPreviewUrl = null;
  function releaseLearningVideoPreview() {
    if (activeLearningVideoPreviewUrl) URL.revokeObjectURL(activeLearningVideoPreviewUrl);
    activeLearningVideoPreviewUrl = null;
  }
  function openModal(html) {
    releaseLearningVideoPreview();
    rememberModalOpener('generic');
    const modal=$('#generic-modal');
    $('#generic-modal-content').innerHTML = html;
    const title = modal.querySelector('.generic-modal-content h1, .generic-modal-content h2, .generic-modal-content h3, .generic-modal-content h4, .generic-modal-content h5, .generic-modal-content h6');
    if (title) {
      title.id = 'generic-modal-title';
      modal.setAttribute('aria-labelledby', title.id);
      modal.removeAttribute('aria-label');
    } else {
      modal.removeAttribute('aria-labelledby');
      modal.setAttribute('aria-label', 'Dialog');
    }
    const cancel=$('#generic-modal-cancel');
    if(cancel) cancel.textContent = /<form\b/i.test(html) ? 'Cancel' : 'Close';
    modal.classList.remove('hidden');
    syncModalState();
    focusModal(modal);
  }
  function closeModal() {
    releaseLearningVideoPreview();
    const modal = $('#generic-modal');
    modal.classList.add('hidden');
    $('#generic-modal-content').innerHTML = '';
    modal.removeAttribute('aria-labelledby');
    modal.setAttribute('aria-label', 'Dialog');
    syncModalState();
    restoreModalOpener('generic');
  }

  const navByRole = {
    student: [
      ['Workspace','dashboard','Dashboard'],['Workspace','opportunities','Opportunities'],['Workspace','verified-jobs','Verified external jobs'],['Workspace','applications','Applications'],['Campus','drives','Placement drives'],['Campus','interviews','Interviews'],['Campus','offers','Offers'],['Campus','calendar','Placement calendar'],['Career','readiness','Readiness score'],['Career','roadmap','AI Career Roadmap'],['Career','learning-hub','Learning Hub'],['Career','study-tracker','Study tracker'],['Career','mock-interview','Mock interview coach'],['Career','resume','Resume & ATS match'],['Career','documents','Document vault'],['Career','assistant','AI placement assistant'],['Updates','announcements','Announcements'],['Updates','notifications','Notifications'],['Safety','incidents','Report an issue'],['Account','approvals','Profile approvals'],['Account','profile','Profile']
    ],
    recruiter: [
      ['Workspace','dashboard','Dashboard'],['Hiring','jobs','Jobs'],['Hiring','pipeline','Drive pipeline'],['Hiring','candidates','Candidates'],['Hiring','interviews','Interviews'],['Hiring','offers','Offers'],['Trust','verification','Company verification'],['Collaboration','communications','Placement office messages'],['Insights','analytics','Analytics'],['Insights','assistant','AI placement assistant'],['Updates','notifications','Notifications'],['Account','profile','Company profile']
    ],
    institution_admin: [
      ['Command centre','dashboard','Overview'],['Command centre','attention','Drive Rescue'],['Command centre','analytics2','Placement analytics'],['People','students','Students'],['People','documents','Student documents'],['People','approvals','Profile approvals'],['People','recruiters','Recruiters'],['Access','institution-access-requests','Access requests'],['Trust','verification','Company verification'],['Placements','external-opportunities','Verified opportunity pool'],['Placements','jobs','Campus jobs'],['Placements','drives','Placement drives'],['Placements','pipeline','Drive pipelines'],['Placements','applications','Applications'],['Placements','interviews','Interviews'],['Placements','offers','Offer management'],['Operations','attendance','QR attendance'],['Operations','calendar','Placement calendar'],['Operations','announcements','Announcements'],['Operations','communications','Recruiter communication'],['Governance','policies','Placement policies'],['Governance','custom-fields','Custom fields'],['Governance','incidents','Incident reports'],['Governance','reports','Reports'],['Updates','notifications','Notifications'],['Governance','audit','Audit log']
    ],
    platform_admin: [
      ['Platform','dashboard','Overview'],['Platform','organizations','Institutions'],['Operations','opportunity-sources','Source registry'],['Operations','opportunity-review','Opportunity verification'],['People','registrations','Registrations'],['Insights','engagement','Engagement'],['Operations','content-review','Content review'],['Operations','recovery','Processing recovery'],['Platform','integrations','Integrations'],['Access','leads','Access requests'],['Updates','notifications','Notifications']
    ]
  };

  function mountNav() {
    let items = navByRole[state.me.role] || [];
    if (state.me.role === 'student' && state.studentAccess?.student_kind === 'independent') {
      const allowed = new Set(['dashboard','opportunities','verified-jobs','applications','interviews','offers','readiness','roadmap','learning-hub','study-tracker','mock-interview','resume','documents','assistant','notifications','incidents','approvals','profile']);
      items = items.filter(([,id]) => allowed.has(id));
      items = [...items, ['Account','billing','Plan & billing']];
    }
    if (state.me.role === 'student' && state.codingLabEnabled) {
      items = items.flatMap(item => {
        if(item[1] !== 'learning-hub')return [item];
        const labs=[['Learning','learning-hub',item[2]],['Learning','coding-lab','Coding Lab']];
        if(state.virtualCompanyEnabled)labs.push(['Learning','virtual-company','Virtual Company']);
        labs.push(['Learning','builder-lab','Builder Lab']);
        return labs;
      });
    }
    if (state.me.role === 'student' && state.skillPassportEnabled) {
      items = items.flatMap(item => item[1] === 'readiness'
        ? [item, ['Career','skill-passport','Skill Passport']]
        : [item]);
    }
    state.nav = items;
    const canOpen = id => items.some(([,view]) => view === id);
    $('#announcements-button').hidden = !canOpen('announcements');
    $('#account-drawer [data-view="approvals"]')?.toggleAttribute('hidden', !canOpen('approvals'));
    const profileButton = $('#account-drawer [data-action="open-account-profile"]');
    if (profileButton) {
      if (canOpen('profile')) profileButton.dataset.view = 'profile';
      else delete profileButton.dataset.view;
    }
    $$('.topbar-actions .workspace-tool[data-view], #account-drawer [data-view], [data-issue-history]').forEach(button => {
      const selected = button.dataset.view === state.view;
      button.classList.toggle('active', selected);
      if (selected) button.setAttribute('aria-current','page');
      else button.removeAttribute('aria-current');
    });
    $('#workspace-issue-button')?.toggleAttribute('hidden', state.me.role !== 'student');
    let group = '';
    $('#app-nav').innerHTML = items.filter(([,id]) =>
      id !== 'announcements' && id !== 'notifications' && id !== 'profile' && id !== 'approvals'
      && !(id === 'incidents' && state.me.role === 'student')
    ).map(([g,id,label]) => {
      const heading = g !== group ? `<div class="nav-group-label">${esc(g)}</div>` : '';
      group = g;
      return `${heading}<button type="button" data-view="${id}" class="${state.view === id ? 'active' : ''}">${navIcon(id)}<span class="nav-label">${esc(label)}</span></button>`;
    }).join('');
  }

  function setContextAction(label = '', action = '') {
    const button = $('#context-action');
    state.contextAction = action || null;
    if (!label || !action) button.classList.add('hidden');
    else { button.classList.remove('hidden'); button.textContent = label; }
  }

  function setPage(title, eyebrow = 'Workspace') {
    $('#page-title').textContent = title;
    $('#page-eyebrow').textContent = eyebrow;
    // Account role belongs in the sidebar, not beside every page title.
    $('#page-eyebrow').hidden = /^(workspace|student workspace|recruiter workspace|institution workspace|placement office|platform control|platform operations)$/i.test(eyebrow);
    const active = state.nav.find(x => x[1] === state.view);
    if (active) {
      $$('#app-nav button').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
      const activeButton = $(`#app-nav button[data-view="${state.view}"]`);
      requestAnimationFrame(() => activeButton?.scrollIntoView({ block:'nearest', inline:'nearest' }));
    }
  }

  function pageHead(title, subtitle, actionLabel = '', action = '') {
    // Primary page actions live in the sticky top bar. Keep a hidden proxy in the
    // document so the top-bar action can dispatch through the existing handler
    // without rendering a duplicate button inside the page body.
    setContextAction(actionLabel, action);
    const proxy = actionLabel && action ? `<button class="hidden" type="button" data-action="${esc(action)}" aria-hidden="true" tabindex="-1"></button>` : '';
    return `<div class="page-head"><div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div></div>${proxy}`;
  }

  function emptyState(code, title, text, button = '', headingLevel = 3) {
    const heading = headingLevel === 2 ? 'h2' : 'h3';
    return `<div class="empty-state"><span>${esc(code)}</span><${heading}>${esc(title)}</${heading}><p>${esc(text)}</p>${button}</div>`;
  }

  async function updateNotificationBadge() {
    const button = $('#notifications-button');
    const dot = button?.querySelector('.notification-dot');
    if (!state.me || !dot) return;
    try {
      const data = await api('/enterprise/notifications');
      const count = data.unread || 0;
      dot.hidden = count === 0;
      if (count > 0) button.setAttribute('aria-description', `${count} unread notification${count === 1 ? '' : 's'}`);
      else button.removeAttribute('aria-description');
    } catch {
      // Keep the last known unread state until the next successful refresh.
    }
  }

  function refreshStudentNotificationBadge() {
    if (!document.hidden && state.me?.role === 'student' && state.token) void updateNotificationBadge();
  }

  document.addEventListener('visibilitychange', refreshStudentNotificationBadge);
  window.setInterval(refreshStudentNotificationBadge, 5 * 60 * 1000);

  function notificationTarget(link) {
    const candidate = String(link || '').trim().split(':', 1)[0];
    return (state.nav || []).some(item => item[1] === candidate) ? candidate : 'notifications';
  }

  async function renderNotifications() {
    setPage('Notifications','Workspace'); setContextAction();
    const data = await api('/enterprise/notifications');
    const items = data.items || [];
    $('#app-content').innerHTML = `${pageHead('Notification centre','Review placement updates, deadlines and approvals.')}
      <section class="notification-panel">
        <div class="notification-panel-head"><div><h2>${data.unread || 0} unread update${(data.unread||0)===1?'':'s'}</h2></div><div class="row-actions"><button class="row-button" data-action="notification-preferences">Preferences</button><button class="row-button primary" data-action="mark-notifications-read">Mark all read</button></div></div>
        <div class="notification-list">${items.length ? items.map(n=>`<article class="notification-item ${n.is_read ? '' : 'unread'}" data-notification-id="${n.id}"><span class="notification-type">${esc(n.category)}</span><div class="notification-copy"><strong>${esc(n.title)}</strong><p>${esc(n.message)}</p><span class="priority-label priority-${esc(n.priority)}">${esc(n.priority)}</span></div><div class="notification-end"><time datetime="${esc(n.created_at)}">${fmtDate(n.created_at)}</time>${n.link?`<button class="row-button" data-action="open-notification" data-id="${n.id}" data-value="${esc(n.link)}">Open</button>`:''}</div></article>`).join('') : emptyState('NT','No notifications','New placement events and actions will appear here automatically.')}</div>
      </section>`;
    await updateNotificationBadge();
  }

  const workspaceTourDescriptions = {
    dashboard: 'See your next actions and an overview of your placement and preparation activity.',
    profile: 'Add your academic and placement details. You can finish your profile when you’re ready.',
    'learning-hub': 'Open notes, watch video lessons and take the lesson quizzes.',
    'study-tracker': 'Set daily and weekly targets, check completed work and choose your next study activity.',
    'mock-interview': 'Practise role-specific questions and review feedback on your answers.',
    readiness: 'See how your assessment results contribute to your placement readiness.',
    roadmap: 'Build and save a preparation plan for the role you’re targeting.',
    resume: 'Prepare your resume and review AI suggestions.',
    documents: 'Manage the documents you use for placement.',
    assistant: 'Ask for help with placement preparation and your next steps.',
    opportunities: 'Explore roles, check requirements and apply.',
    applications: 'Follow your applications and their current status.',
    drives: 'Check campus placement drives and eligibility requirements.',
    interviews: 'Review scheduled interviews and related updates.',
    offers: 'Review offer terms and record your decision.',
    calendar: 'See upcoming drives, deadlines and interviews in one calendar.',
    announcements: 'Open official placement-office announcements from the top bar.',
    notifications: 'Find placement updates and, if enabled, your study recaps.',
    incidents: 'Raise a confidential placement concern using Report an issue.',
    approvals: 'Follow requests to verify changes to your academic profile.',
    billing: 'Manage your individual subscription and billing.',
  };
  let workspaceTour = null;
  const tourKey = id => `placeai.workspace-tour.v1.${id}`;

  function workspaceTourSeen() {
    try { return localStorage.getItem(tourKey(state.me.id)) === 'seen'; }
    catch { return false; }
  }

  function closeWorkspaceTour(markSeen = true, restoreFocus = true) {
    if (!workspaceTour) return;
    if (markSeen) {
      state.me.workspace_guide_pending = false;
      try { localStorage.setItem(tourKey(state.me.id), 'seen'); } catch {}
      api('/auth/workspace-guide', {method:'PUT'}).catch(() => {});
    }
    workspaceTour.card.remove();
    workspaceTour.target?.classList.remove('workspace-tour-target');
    workspaceTour = null;
    if (restoreFocus) {
      const active = $('#app-nav [data-view].active');
      (active?.getBoundingClientRect().width && active.getBoundingClientRect().left >= 0
        ? active : $('.sidebar-trigger'))?.focus({preventScroll:true});
    }
  }

  function renderWorkspaceTour() {
    const tour = workspaceTour;
    const step = tour.steps[tour.index];
    tour.step = step;
    tour.target?.classList.remove('workspace-tour-target');
    const button = state.view === step.view ? $('#app-content .page-head h1') :
      $(`.topbar-actions [data-view="${step.view}"]`) || $(`#app-nav [data-view="${step.view}"]`) ||
      (step.view === 'incidents' ? $('#workspace-issue-button') : null);
    const frame = button?.getBoundingClientRect();
    tour.target = frame?.width && frame.right > 0 && frame.left >= 0 && frame.top >= 0 && frame.bottom < innerHeight
      ? button : null;
    tour.target?.classList.add('workspace-tour-target');
    tour.card.innerHTML = `<div class="workspace-tour-step">${navIcon(step.view)} Step ${tour.index + 1} of ${tour.steps.length}</div><h2 id="workspace-tour-title">${esc(step.title)}</h2><p>${esc(step.description)}</p><div class="workspace-tour-actions"><button type="button" class="row-button" data-tour="skip">Skip tour</button><button type="button" class="row-button" data-tour="open">Open section</button><button type="button" class="row-button primary" data-tour="next">${tour.index + 1 === tour.steps.length ? 'Done' : 'Next'}</button></div>`;
    $('[data-tour="next"]', tour.card).focus({preventScroll:true});
  }

  function startWorkspaceTour() {
    if (state.me?.role !== 'student' || !state.me.workspace_guide_pending || workspaceTour) return;
    $('#workspace-issue-panel')?.toggleAttribute('hidden', true);
    $('#workspace-issue-button')?.setAttribute('aria-expanded','false');
    const steps = state.nav.map(([,view,title]) => ({ view, title, description:workspaceTourDescriptions[view] }));
    if (!steps.length) return;
    const card = document.createElement('section');
    card.className = 'workspace-tour-card';
    card.setAttribute('aria-labelledby','workspace-tour-title');
    workspaceTour = {card, steps, index: 0};
    document.body.append(card);
    card.addEventListener('keydown', event => {
      if (event.key === 'Escape') closeWorkspaceTour();
    });
    card.addEventListener('click', async event => {
      const action = event.target.closest('[data-tour]')?.dataset.tour;
      if (!workspaceTour || !action) return;
      const tour = workspaceTour;
      if (action === 'skip' || (action === 'next' && tour.index === tour.steps.length - 1)) return closeWorkspaceTour();
      if (action === 'open') {
        if (tour.step.view === 'mock-interview' && state.studentAccess?.premium_access) {
          window.open('/mock-interview', '_blank', 'noopener');
          return;
        }
        await navigate(tour.step.view);
        if (workspaceTour === tour) renderWorkspaceTour();
        return;
      }
      tour.index++;
      renderWorkspaceTour();
    });
    renderWorkspaceTour();
  }

  function issueForm(id) {
    return `<form id="${id}" class="form-stack"><label class="field-label">Category<select class="field-input" name="category"><option>suspicious recruiter</option><option>misleading CTC</option><option>payment demand</option><option>inappropriate interview behaviour</option><option>fake job</option><option>offer discrepancy</option></select></label><label class="field-label">Describe what happened<textarea class="field-input" name="description" rows="5" minlength="5" maxlength="10000" required></textarea></label><label class="check-label"><input type="checkbox" name="confidential" checked> Keep this confidential to authorized placement administrators</label><button class="button button-primary">Submit report</button></form>`;
  }

  function submitIssueReport(fields) {
    return api('/enterprise/incidents', {method:'POST', body:JSON.stringify({
      category:fields.get('category'), description:fields.get('description').trim(), confidential:fields.has('confidential')
    })});
  }

  function mountWorkspaceTools() {
    const announcements = $('#announcements-button');
    const notifications = $('#notifications-button');
    announcements.innerHTML = `${navIcon('announcements')}<span class="workspace-tool-label">Announcements</span>`;
    if (!$('.nav-icon', notifications)) notifications.insertAdjacentHTML('afterbegin',navIcon('notifications'));
    if (state.me.role !== 'student' || $('#workspace-issue-button')) return;
    const launcher = document.createElement('button');
    launcher.type = 'button';
    launcher.id = 'workspace-issue-button';
    launcher.setAttribute('aria-expanded','false');
    launcher.setAttribute('aria-controls','workspace-issue-panel');
    launcher.innerHTML = `${navIcon('incidents')} Report an issue`;
    const panel = document.createElement('section');
    panel.id = 'workspace-issue-panel';
    panel.hidden = true;
    panel.setAttribute('aria-labelledby','workspace-issue-title');
    panel.innerHTML = `<header><h2 id="workspace-issue-title">Report an issue</h2><button type="button" class="row-button" data-issue-minimize aria-label="Minimize issue report">−</button></header>${issueForm('workspace-issue-form')}<p class="workspace-issue-status" role="status"></p><button type="button" class="row-button" data-issue-history data-view="incidents">View my reports</button>`;
    document.body.append(launcher, panel);
    const setOpen = open => {
      panel.hidden = !open;
      launcher.setAttribute('aria-expanded', String(open));
      (open ? $('[data-issue-minimize]',panel) : launcher).focus();
    };
    launcher.onclick = () => {
      closeWorkspaceTour(false, false);
      setOpen(panel.hidden);
    };
    $('[data-issue-minimize]',panel).onclick = () => setOpen(false);
    $('[data-issue-history]',panel).onclick = () => setOpen(false);
    panel.addEventListener('keydown', event => { if (event.key === 'Escape') setOpen(false); });
    const form = $('#workspace-issue-form',panel);
    form.onsubmit = async event => {
      event.preventDefault();
      const button = $('button[type="submit"], button:not([type])',form);
      if (button.disabled) return;
      const fields = new FormData(form);
      const status = $('.workspace-issue-status',panel);
      if (fields.get('description').trim().length < 5) { status.textContent = 'Describe what happened in at least five characters.'; return; }
      button.disabled = true;
      status.textContent = 'Submitting report…';
      try {
        await submitIssueReport(fields);
        form.reset();
        status.textContent = 'Report submitted. You can follow its status in My reports.';
      } catch (error) {
        status.textContent = error.message || 'The report could not be submitted. Please try again.';
      } finally { button.disabled = false; }
    };
  }

  let bootWorkspaceCompleted = false;
  let bootWorkspaceInFlight = null;

  function bootWorkspace() {
    if (bootWorkspaceCompleted) return Promise.resolve(true);
    if (bootWorkspaceInFlight) return bootWorkspaceInFlight;
    const run = (async () => {
    try {
      state.me = await api('/auth/me');
    } catch {
      state.token=''; return false;
    }
    // An authenticated workspace must never retain a sign-in/signup layer.
    // The shell becomes visible before async workspace navigation finishes.
    // Keep account actions truly disabled until boot settles so callers cannot
    // open the account drawer during a partially restored workspace.
    closeAuth(false);
    const accountTrigger = $('.account-trigger');
    if (accountTrigger) {
      accountTrigger.disabled = true;
      accountTrigger.setAttribute('aria-busy','true');
    }
    $('#marketing-site').classList.add('hidden');
    $('#app-shell').classList.remove('hidden');
    const display = state.me.username || state.me.email;
    $('#sidebar-user-name').textContent = display;
    $('#sidebar-user-role').textContent = state.me.role.replaceAll('_',' ');
    $('#sidebar-avatar').textContent = initials(display);
    const accountAvatar = $('#account-avatar');
    if (accountAvatar) accountAvatar.textContent = initials(display);
    const accountName = $('#account-name');
    if (accountName) accountName.textContent = display;
    accountTrigger?.setAttribute('aria-label', `Account menu for ${display}`);
    $('#workspace-avatar').textContent = state.me.role === 'institution_admin' ? 'I' : state.me.role === 'recruiter' ? 'R' : state.me.role === 'platform_admin' ? 'P' : 'S';
    $('#workspace-kind').textContent = state.me.role === 'institution_admin' ? 'Institution Workspace' : state.me.role === 'recruiter' ? 'Recruiter Workspace' : state.me.role === 'platform_admin' ? 'Platform Control' : 'Student Workspace';
    // Keep the account name once, beside the sign-out action.
    $('#workspace-name').textContent = '';
    $('#workspace-name').hidden = true;
    if (state.me.role === 'student') {
      try { state.studentAccess = await api('/billing/status'); } catch { state.studentAccess = null; }
    }
    state.codingLabEnabled = false;
    state.virtualCompanyEnabled = false;
    state.skillPassportEnabled = false;
    state.labStorageMode = null;
    state.labLessonId = null;
    state.builderProjectId = null;
    if (state.me.role === 'student') {
      try {
        const labs = await api('/coding-lab/status');
        state.codingLabEnabled = labs.enabled === true; state.labStorageMode = labs.storage_mode;
        if(state.codingLabEnabled){
          try{const company=await api('/virtual-company/status');state.virtualCompanyEnabled=company.enabled===true;}
          catch{state.virtualCompanyEnabled=false;}
          try{const passport=await api('/skill-passport/status');state.skillPassportEnabled=passport.enabled===true;}
          catch{state.skillPassportEnabled=false;}
        }
      } catch { /* existing workspace remains available */ }
    }
    mountNav();
    await updateNotificationBadge();
    const workspaceLink = new URLSearchParams(location.search);
    const attendanceToken = workspaceLink.get('attendance_token');
    if(attendanceToken && state.me.role==='student'){
      try{const checked=await api(`/enterprise/attendance/check-in?token=${encodeURIComponent(attendanceToken)}`,{method:'POST'});toast('Attendance recorded',`${checked.session} · checked in successfully.`);const u=new URL(location.href);u.searchParams.delete('attendance_token');history.replaceState({},'',u.pathname+u.search);}
      catch(err){toast('Attendance check-in failed',err.message,'error');}
    }
    const opensVideoCourse = state.me.role === 'student' && workspaceLink.get('view') === 'learning-hub'
      && workspaceLink.has('course');
    mountWorkspaceTools();
    await navigate(opensVideoCourse ? 'learning-hub' : 'dashboard');
    if (!opensVideoCourse && state.me.role === 'student' && state.me.workspace_guide_pending) {
      if (workspaceTourSeen()) api('/auth/workspace-guide', {method:'PUT'}).catch(() => {});
      else startWorkspaceTour();
    }
    if (accountTrigger) {
      accountTrigger.disabled = false;
      accountTrigger.removeAttribute('aria-busy');
    }
    document.documentElement.dataset.placeaiWorkspaceReady = 'true';
    return true;
    })();
    bootWorkspaceInFlight = run;
    run.then(
      result => {
        if (bootWorkspaceInFlight === run) bootWorkspaceInFlight = null;
        if (result) bootWorkspaceCompleted = true;
      },
      () => { if (bootWorkspaceInFlight === run) bootWorkspaceInFlight = null; }
    );
    return run;
  }

  // Complete every provider through the same verified, memory-only session handoff.
  // Reloading here discarded the provider result and hid restoration failures.
  window.PlaceAIAuth = Object.freeze({
    async completeSignIn(session) {
      if (!session?.access_token) throw new Error('Sign-in was not completed. Please try again.');
      // Retire the old form before slow workspace reads. In particular, skipping
      // optional MFA must not expose the credentials dialog again underneath it.
      closeAuth(false);
      if (bootWorkspaceInFlight) await bootWorkspaceInFlight.catch(() => false);
      state.token = session.access_token;
      bootWorkspaceCompleted = false;
      if (!await bootWorkspace()) {
        showAuth('login');
        throw new Error('Your session could not be opened. Please try signing in again.');
      }
      closeAuth(false);
    }
  });

  async function navigate(view) {
    if (workspaceTour && view !== workspaceTour.step?.view) closeWorkspaceTour(true, false);
    const epoch = ++navigationEpoch;
    const premiumViews = new Set(['readiness','mock-interview','resume','documents','assistant']);
    if (state.me?.role === 'student' && state.studentAccess?.student_kind === 'independent' && premiumViews.has(view) && !state.studentAccess.premium_access) {
      view = 'billing';
    }
    if (view === 'mock-interview') { window.location.assign('/mock-interview'); return; }
    window.PlaceAIWorkspaceHistory?.remember(view);
    state.view = view;
    if (state.me) trackPageView(`/workspace/${state.me.role}/${view}`);
    mountNav();
    $('#app-content').innerHTML = `<div class="loading-state"><span class="loader"></span><p>Loading workspace…</p></div>`;
    try {
      if (view === 'notifications') { await renderNotifications(); return; }
      if (state.me.role === 'student') await renderStudent(view);
      else if (state.me.role === 'recruiter') await renderRecruiter(view);
      else if (state.me.role === 'institution_admin') await renderInstitution(view);
      else if (state.me.role === 'platform_admin') await renderPlatform(view);
    } catch (e) {
      if (epoch !== navigationEpoch) return;
      $('#app-content').innerHTML = pageHead('Something needs attention', e.message) + emptyState('!', 'Unable to load this view', e.message, `<button class="button button-secondary" data-action="reload-view">Try again</button>`);
      setContextAction();
    }
  }

  const requirementRow = (item, index) => `<div class="evidence-requirement-row">
    <label>Requirement<input data-requirement-label aria-label="Requirement ${index}" value="${esc(item.label || '')}" minlength="2" maxlength="100" required></label>
    <label>Importance<select data-requirement-priority aria-label="Importance for requirement ${index}"><option value="required" ${item.priority === 'preferred' ? '' : 'selected'}>Required</option><option value="preferred" ${item.priority === 'preferred' ? 'selected' : ''}>Preferred</option></select></label>
    <button type="button" class="row-button" data-remove-requirement aria-label="Remove requirement ${index}">Remove</button>
  </div>`;
  const evidenceQuote = q => `<blockquote><p>${esc(q.quote)}</p><cite>Resume · page ${q.page}, extracted line ${q.line}</cite></blockquote>`;
  const atsStates = {documented:'Evidence found', partial:'Mention only', not_found:'No evidence found'};

  const passportEvidenceStatus = {
    independent_or_simulated:'Related assessed or simulated evidence',
    student_recorded_project:'Student-recorded project evidence',
    no_supportable_placeai_evidence:'No supportable PlaceAI evidence yet'
  };
  const passportEvidenceClass = {
    independently_assessed:'Independent assessment',
    simulated_workplace:'Simulated workplace',
    project_contribution:'Builder contribution'
  };

  function passportAlignmentMarkup(alignment) {
    if (!alignment || !Array.isArray(alignment.requirements) || !alignment.requirements.length) return '';
    const rows = alignment.requirements.map(item => {
      const evidence = Array.isArray(item.evidence) ? item.evidence : [];
      const cards = evidence.length ? evidence.map(record => {
        const matched = Array.isArray(record.matched_terms) && record.matched_terms.length
          ? ` · matched: ${record.matched_terms.map(esc).join(', ')}`
          : '';
        return `<li><strong>${esc(passportEvidenceClass[record.evidence_class] || record.evidence_class)}</strong><span>${esc(record.title || 'PlaceAI evidence')}${matched}</span><small>${esc(record.limitation || '')}</small></li>`;
      }).join('') : '<li class="resume-passport-empty">No currently supportable PlaceAI evidence is mapped to this requirement.</li>';
      return `<article class="resume-passport-row" data-passport-status="${esc(item.status)}">
        <header><div><strong>${esc(item.label)}</strong><small>${esc(item.priority)}</small></div><span class="resume-passport-status ${esc(item.status)}">${esc(passportEvidenceStatus[item.status] || item.status)}</span></header>
        <p>${esc(item.note || '')}</p>
        <ul>${cards}</ul>
      </article>`;
    }).join('');
    return `<section id="resume-passport-alignment" class="resume-passport-alignment" aria-labelledby="resume-passport-title">
      <div class="resume-passport-head"><div><span>Private PlaceAI evidence</span><h2 id="resume-passport-title">PlaceAI evidence alignment</h2><p>Related evidence is shown separately from your PDF review. It does not change ATS score, revised-PDF score or hiring status.</p></div><button type="button" class="button button-secondary" data-view="skill-passport">Open Skill Passport</button></div>
      <div class="resume-passport-summary"><strong>${alignment.stronger_evidence_requirement_count || 0}</strong><span>requirement(s) with assessed or simulated evidence</span><strong>${alignment.student_recorded_requirement_count || 0}</strong><span>with student-recorded project evidence</span></div>
      <div class="resume-passport-grid">${rows}</div>
      <p class="resume-passport-note">${esc(alignment.note || 'PlaceAI evidence alignment is separate from ATS/document scoring.')}</p>
    </section>`;
  }

  function atsResultMarkup(review) {
    if (!review || review.role_score == null) return '';
    const requirements = [...review.requirements].sort((a, b) => b.weight * (1 - b.credit) - a.weight * (1 - a.credit));
    return `<section class="evidence-review" aria-labelledby="resume-ats-result">
      <div class="panel-head"><div><h2 id="resume-ats-result" tabindex="-1">ATS match for ${esc(review.target_role)}</h2><p>PlaceAI estimates how well your PDF documents the requirements you selected.</p></div><strong class="ats-score">${review.role_score}<small> / 100</small></strong></div>
      <h3>What to improve next</h3><ul>${requirements.filter(item => item.credit < 1).slice(0, 6).map(item =>
        `<li><strong>${esc(item.label)}</strong> · ${item.credit ? 'Add a real project or work example showing how you used it.' : 'Add it only if you have relevant experience you can describe.'}</li>`
      ).join('') || '<li>Your resume shows applied evidence for every selected requirement.</li>'}</ul>
      <details><summary>See the scoring and resume quotes</summary>
        <p>Required items count twice as much as preferred items. Applied evidence earns full credit and a mention earns half. No evidence earns zero. Employers may use different criteria.</p>
        <div class="evidence-checks">${requirements.map(item => `<article><header><h3>${esc(item.label)}</h3><span class="evidence-status ${esc(item.status)}">${atsStates[item.status]}</span></header>
          <small>${esc(item.priority)} · ${item.credit * item.weight} / ${item.weight} points</small>${item.evidence.map(evidenceQuote).join('')}<p>${esc(item.explanation)}</p></article>`).join('')}</div>
      </details>
      <details><summary>PDF and formatting suggestions</summary>
        <p>${review.pages} page(s) · ${review.word_count} readable words</p>
        <ul>${review.checks.filter(item => item.status === 'review').map(item => `<li>${esc(item.suggestion)}</li>`).join('') || '<li>The document checks found no suggested fixes.</li>'}</ul>
      </details>
      <button type="button" class="button button-primary" data-ats-draft>Improve and export PDF</button>
      <p data-ats-draft-status role="status"></p><div data-ats-editor></div>
    </section>`;
  }

  const downloadResumeDraft = encoded => {
    const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
    const url = URL.createObjectURL(new Blob([bytes], {type:'application/pdf'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'tailored-resume.pdf';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };

  async function openResumeDraft(host, button) {
    const status = $('[data-ats-draft-status]', host);
    const editor = $('[data-ats-editor]', host);
    button.disabled = true;
    status.textContent = 'Reading your resume…';
    try {
      const draft = await api('/students/resume/draft');
      if (!editor.isConnected) return;
      status.textContent = '';
      editor.innerHTML = `<form class="form-stack ats-draft">
        <label>Resume draft<textarea name="text" rows="12" maxlength="50000" required></textarea></label>
        <p>${draft.prioritized ? 'PlaceAI moved relevant skills you already listed to the front of your skills list.' : 'This draft starts with the text extracted from your resume.'} Use the suggestions above to edit it. The revised PDF uses a single column, clear section headings and readable type.</p>
        <label class="ats-confirm"><input type="checkbox" required> I checked that the draft reflects my actual experience.</label>
        <div class="row-actions"><button class="button button-primary" type="submit">Check the revised PDF</button><button class="button button-secondary" type="button" data-ats-download hidden>Download revised PDF</button></div>
        <p role="status"></p><div data-ats-draft-gaps></div>
      </form>`;
      const form = $('form', editor), output = $('[role="status"]', form), gaps = $('[data-ats-draft-gaps]', form);
      const download = $('[data-ats-download]', form), check = $('button[type="submit"]', form);
      form.elements.text.value = draft.text;
      form.elements.text.focus();
      form.oninput = () => { download.hidden = true; gaps.replaceChildren(); output.textContent = ''; };
      form.onsubmit = async event => {
        event.preventDefault();
        download.hidden = true;
        gaps.replaceChildren();
        const submittedText = form.elements.text.value;
        check.disabled = true;
        output.textContent = 'Building and checking your PDF…';
        try {
          const result = await api('/students/resume/draft', {method:'POST', body:JSON.stringify({
            text: submittedText, content_hash:draft.content_hash, target_hash:draft.target_hash, confirmed:true
          })});
          if (!form.isConnected || form.elements.text.value !== submittedText || !form.querySelector('[type="checkbox"]').checked) return;
          output.textContent = `Original ${result.original_score}/100 · Revised PDF ${result.draft_score}/100`;
          const missing = result.requirements.filter(item => item.credit < 1);
          const pages = Number(result.pages);
          const verified = pages > 0 ? `<p>Text verified from the exported PDF · ${pages} ${pages === 1 ? 'page' : 'pages'}</p>` : '';
          gaps.innerHTML = verified + (missing.length ? `<p>Still needs evidence: ${missing.map(item => esc(item.label)).join(', ')}.</p>` : '');
          download.onclick = () => downloadResumeDraft(result.pdf);
          download.hidden = false;
        } catch (error) { output.textContent = error.message; }
        finally { check.disabled = false; }
      };
    } catch (error) { status.textContent = error.message; }
    finally { button.disabled = false; }
  }

  async function renderResumeWorkspace() {
    let [resume, data] = await Promise.all([
      api('/students/resume').catch(error => { if (error.status !== 404) throw error; return null; }),
      api('/students/resume/evidence?include_preparation=false')
    ]);
    const target = data.target || {}, limit = data.upload_limit_bytes || 4 * 1024 * 1024;
    const rows = target.requirements?.length ? target.requirements : [{label:'',priority:'required'}];
    $('#app-content').innerHTML = `<div id="resume-workspace"><div class="page-head resume-readiness-head"><div><h1>Resume & ATS match</h1><p>Check your resume against a target job and improve it using evidence from your PDF.</p></div></div>
      <section class="form-panel"><div class="panel-head"><div><h2>Your resume</h2><p>Text-based PDF up to ${limit / (1024 * 1024)} MB</p></div></div>
        <div class="resume-card"><div><span class="resume-icon">PDF</span><div><strong id="ats-resume-name">${esc(resume?.original_filename || 'No resume uploaded')}</strong></div></div>
          <div class="row-actions"><button type="button" class="button button-primary" id="ats-upload">${resume ? 'Replace PDF' : 'Upload PDF'}</button>
          <input id="resume-file" type="file" accept=".pdf,application/pdf" hidden></div></div>
        <p id="ats-upload-status" role="status"></p>
        <button type="button" class="row-button" id="ats-original" ${resume ? '' : 'hidden'}>Download original PDF</button>
      </section>
      <div id="resume-evidence-panel">
        <section class="evidence-target"><h2>Target job</h2><form id="resume-target-form" class="form-stack">
          <label>Target role<input name="role" value="${esc(target.role || '')}" maxlength="160" minlength="2" required placeholder="e.g. Graduate data analyst"></label>
          <label>Job description (optional)<textarea name="description" maxlength="12000" rows="4" placeholder="Paste the skills and responsibilities from the posting"></textarea></label>
          <button type="button" class="row-button" id="ats-suggest">Find requirements in the posting</button>
          <label>Role template<select id="evidence-preset"><option value="">Choose a template or enter your own</option>${Object.keys(data.presets || {}).map(name => `<option>${esc(name)}</option>`).join('')}</select></label>
          <p>Review the list and add any job-specific requirements the suggestions missed.</p>
          <div id="evidence-requirements" aria-label="Role requirements">${rows.map((item,i) => requirementRow(item,i+1)).join('')}</div>
          <button type="button" class="row-button" id="add-evidence-requirement">Add requirement</button>
          <button type="submit" class="button button-primary" id="ats-check" ${resume ? '' : 'disabled'}>Check ATS match</button>
          <p id="ats-check-status" role="status">${resume ? '' : 'Upload a PDF to check your match.'}</p>
        </form></section>
        <div id="ats-result">${atsResultMarkup(data.alignment?.current ? data.review : null)}${passportAlignmentMarkup(data.passport_alignment)}</div>
      </div></div>`;
    const host = $('#resume-workspace');
    const form = $('#resume-target-form', host), inputs = $('#evidence-requirements', host), result = $('#ats-result', host);
    const check = $('#ats-check', host), upload = $('#ats-upload', host), picker = $('#resume-file', host);
    const formStatus = $('#ats-check-status', host), uploadStatus = $('#ats-upload-status', host);
    const original = $('#ats-original', host);
    const readRows = () => $$('.evidence-requirement-row', inputs).map(row => ({
      label:row.querySelector('[data-requirement-label]').value.trim(), priority:row.querySelector('[data-requirement-priority]').value
    }));
    const setRows = items => { inputs.innerHTML = items.map((item,i) => requirementRow(item,i+1)).join(''); };
    const clearResult = () => { result.replaceChildren(); };
    result.onclick = event => {
      const button = event.target.closest('[data-ats-draft]');
      if (button) void openResumeDraft(result, button);
    };
    upload.onclick = () => picker.click();
    original.onclick = async () => {
      try { await downloadAuthorized('/students/resume/download', resume.original_filename); }
      catch (error) { uploadStatus.textContent = error.message; }
    };
    picker.onchange = async () => {
      const file = picker.files[0];
      picker.value = '';
      if (!file) return;
      if (!file.name.toLowerCase().endsWith('.pdf') || file.size > limit) {
        uploadStatus.textContent = `Choose a PDF up to ${limit / (1024 * 1024)} MB.`;
        return;
      }
      upload.disabled = check.disabled = original.disabled = true;
      uploadStatus.textContent = 'Uploading and checking PDF text…';
      try {
        const body = new FormData();
        body.append('file', file);
        resume = await api('/students/resume', {method:'POST',body});
        if (!host.isConnected) return;
        $('#ats-resume-name', host).textContent = resume.original_filename;
        upload.textContent = 'Replace PDF';
        original.hidden = false;
        uploadStatus.textContent = 'Resume uploaded. Select your target and check the match.';
        formStatus.textContent = '';
        clearResult();
      } catch (error) { uploadStatus.textContent = error.message; }
      finally { upload.disabled = original.disabled = false; check.disabled = !resume; }
    };
    $('#evidence-preset', host).onchange = event => {
      const name = event.target.value;
      if (!name) return;
      if (!form.elements.role.value.trim()) form.elements.role.value = name;
      setRows(data.presets[name].map(label => ({label,priority:'required'})));
      clearResult();
    };
    $('#ats-suggest', host).onclick = async event => {
      const button = event.currentTarget, description = form.elements.description.value.trim();
      if (description.length < 20) { formStatus.textContent = 'Paste at least 20 characters from the job description.'; return; }
      button.disabled = check.disabled = true;
      formStatus.textContent = 'Looking for recognizable skills in the posting…';
      try {
        const response = await api('/students/resume/requirements', {method:'POST', body:JSON.stringify({description})});
        if (!form.isConnected) return;
        const existing = readRows().filter(item => item.label), known = new Set(existing.map(item => item.label.toLowerCase()));
        const added = response.requirements.filter(label => !known.has(label.toLowerCase())).slice(0, 30 - existing.length);
        if (added.length) {
          setRows([...existing, ...added.map(label => ({label, priority:'required'}))]);
          clearResult();
        }
        formStatus.textContent = added.length ? 'Review the suggested requirements and mark any that are preferred.' : 'No new recognized skills. You can add requirements manually.';
      } catch (error) { formStatus.textContent = error.message; }
      finally { button.disabled = false; check.disabled = !resume || upload.disabled; }
    };
    $('#add-evidence-requirement', host).onclick = () => {
      const count = inputs.children.length;
      if (count >= 30) { formStatus.textContent = 'Use up to 30 requirements.'; return; }
      inputs.insertAdjacentHTML('beforeend', requirementRow({},count+1));
      inputs.lastElementChild.querySelector('input').focus();
      clearResult();
    };
    inputs.onclick = event => {
      const button = event.target.closest('[data-remove-requirement]');
      if (!button) return;
      button.closest('.evidence-requirement-row').remove();
      setRows(readRows());
      clearResult();
    };
    form.oninput = event => {
      if (!event.target.matches('[name="description"]')) clearResult();
    };
    form.onsubmit = async event => {
      event.preventDefault();
      if (!resume || upload.disabled) return;
      const requirements = readRows();
      if (!requirements.length) { formStatus.textContent = 'Add at least one role requirement.'; return; }
      const role = form.elements.role.value.trim();
      const fields = [...form.elements].filter(field => !field.disabled);
      fields.forEach(field => { field.disabled = true; });
      upload.disabled = true;
      formStatus.textContent = 'Checking your resume…';
      try {
        const review = await api('/students/resume/evidence', {method:'POST',body:JSON.stringify({role,requirements})});
        if (!form.isConnected) return;
        result.innerHTML = atsResultMarkup(review) + passportAlignmentMarkup(review.passport_alignment);
        formStatus.textContent = '';
        $('#resume-ats-result', result)?.focus();
      } catch (error) { formStatus.textContent = error.message; }
      finally { fields.forEach(field => { field.disabled = false; }); upload.disabled = false; }
    };
  }

  async function viewVaultFile(id,filename){
    const popup=window.open('about:blank','_blank');
    if(!popup)throw new Error('Allow a new tab to view the document, or use Download.');
    popup.opener=null;
    try{
      const response=await authorizedFile(`/enterprise/documents/${encodeURIComponent(id)}/download`);
      if(!response.ok)throw new Error('Document is unavailable or access was withdrawn.');
      const blob=await response.blob(),url=URL.createObjectURL(blob),doc=popup.document;
      doc.title='Document preview · PlaceAI';
      doc.body.style.cssText='margin:0;padding:32px;background:#f7f4f7;color:#302b34;font:18px/1.6 Calibri,Arial,sans-serif';
      const card=doc.createElement('main');card.style.cssText='max-width:640px;margin:10vh auto;background:white;border:1px solid #ded6df;border-radius:12px;padding:28px';
      const heading=doc.createElement('h1');heading.textContent=filename||'Your document is ready';heading.style.cssText='font-size:28px;margin:0 0 16px;overflow-wrap:anywhere';
      const copy=doc.createElement('p');copy.textContent='Opening your browser’s document viewer. If your browser downloads PDFs instead, open the downloaded file or use the button below.';
      const download=doc.createElement('a');download.href=url;download.textContent='Download document';
      download.download=filename||'PlaceAI-document'+({'application/pdf':'.pdf','image/png':'.png','image/jpeg':'.jpg'}[blob.type]||'');
      download.dataset.placeaiDocumentDownload='true';download.style.cssText='display:inline-block;padding:12px 20px;background:#68495f;color:white;text-decoration:none;border-radius:8px';
      card.append(heading,copy,download);doc.body.replaceChildren(card);
      // Some browsers download PDFs without committing a new document. Keep a useful fallback.
      popup.location.replace(url);
      const created=Date.now(),cleanup=setInterval(()=>{
        if(popup.closed||Date.now()-created>30*60*1000){URL.revokeObjectURL(url);clearInterval(cleanup);}
      },5000);
    }catch(err){popup.close();throw err;}
  }
  const vaultTypeOptions='<option value="marksheet">Marksheet</option><option value="certification">Certification</option><option value="transcript">Transcript</option><option value="photo">Photograph</option><option value="identity">Optional identity document</option><option value="internship_letter">Internship letter</option><option value="offer_letter">Offer letter</option>';
  function vaultDocumentCard(d,context,staff=false){return `<article class="vault-document"><header><div><h3>${esc(d.label||d.filename)}</h3><p>${esc(d.document_type.replaceAll('_',' '))} · ${d.semester?'Semester '+d.semester:'General document'} · ${fmtDate(d.uploaded_at)}</p></div><span>${d.shared_at?'Submitted':'Private'}</span></header><div class="row-actions"><button class="row-button" data-action="view-vault-document" data-id="${esc(d.id)}" data-filename="${esc(d.filename)}">View</button><button class="row-button" data-action="download-vault-document" data-id="${esc(d.id)}" data-filename="${esc(d.filename)}">Download</button></div>${staff?'':d.shared_at?`<p>Submitted to ${esc(d.shared_organization_name||'your institution')}.</p><button class="row-button" data-vault-withdraw="${esc(d.id)}">Withdraw submission</button>`:`<details><summary>Semester and label</summary><form data-vault-metadata="${esc(d.id)}" class="form-stack"><label>Semester<input type="number" min="1" max="20" name="semester" value="${d.semester||''}"></label><label>Label<input name="label" maxlength="160" value="${esc(d.label||'')}"></label><button class="row-button">Save details</button></form></details>${context.organization_id?`<form data-vault-submit="${esc(d.id)}"><label class="check-label"><input type="checkbox" name="consent" required> I agree to submit this document to ${esc(context.organization_name)} for placement administration.</label><button class="row-button primary">Submit to institution</button></form>`:'<p>Link your institution through the authorised access process to submit documents.</p>'}`}<p role="status"></p></article>`;}
  async function renderAcademicVault(staff=false,filters={}){
    setPage(staff?'Student documents':'Document vault','Academic records');setContextAction();
    const params=new URLSearchParams(Object.entries(filters).filter(([,v])=>v!==''&&v!=null));
    const [docs,context]=staff?[await api('/enterprise/documents/institution?'+params),{}]:await Promise.all([api('/enterprise/documents'),api('/enterprise/documents/context')]);
    if(state.view!=='documents')return;
    $('#app-content').innerHTML=`${pageHead(staff?'Student document records':'Student document vault',staff?'Course and current semester come from each student’s profile. Only explicitly submitted documents are available.':'Keep documents private, organise them by semester and choose what to submit.')}<div id="academic-vault">${staff?`<form id="vault-filter-form" class="inline-form panel"><label>Current semester<input name="semester" type="number" min="1" max="20" value="${esc(filters.semester||'')}"></label><label>Course<input name="course" maxlength="120" value="${esc(filters.course||'')}"></label><button class="button button-primary">Filter records</button></form><p>${docs.total} student(s)</p>${docs.students.map(s=>`<details class="panel vault-student"><summary>${esc(s.name)} · ${esc(s.course||'Course not set')} · Semester ${s.semester||'not set'} <span>(${s.documents.length} submitted)</span></summary><p>${esc(s.enrollment_number||'Enrollment not set')} · ${esc(s.branch||'Branch not set')} · ${esc(s.academic_year||'Academic year not set')}</p><h2>Submitted documents</h2>${s.documents.map(d=>vaultDocumentCard(d,{},true)).join('')||'<p>No documents submitted.</p>'}</details>`).join('')||emptyState('DV','No student records','No students match these filters.')}<div class="row-actions">${docs.offset>0?'<button class="row-button" data-vault-page="'+Math.max(0,docs.offset-docs.limit)+'">Previous page</button>':''}${docs.offset+docs.limit<docs.total?'<button class="row-button" data-vault-page="'+(docs.offset+docs.limit)+'">Next page</button>':''}</div>`:`<section class="panel"><p>${esc(context.course||'Course not set')} · Current semester ${context.semester||'not set'}. <button class="row-button" data-view="profile">Update profile</button></p><p>Institution: ${esc(context.organization_name||'Not linked')}. Uploads stay private until you submit each document.</p><form id="private-vault-upload" class="inline-form"><label>Document type<select name="document_type">${vaultTypeOptions}</select></label><label>Document semester<input name="semester" type="number" min="1" max="20" placeholder="1–20; optional for general records"></label><label>Label<input name="label" maxlength="160" placeholder="E.g. Semester 4 marksheet"></label><label class="file-picker">Choose file<input id="student-document-file" type="file" accept=".pdf,.png,.jpg,.jpeg" required></label><button class="button button-primary">Upload document</button></form><p role="status"></p></section>${docs.length?`<h2>Your documents</h2><div class="vault-document-grid">${docs.map(d=>vaultDocumentCard(d,context)).join('')}</div>`:emptyState('DV','Vault is empty','Upload marksheets, certificates, transcripts or other placement documents.','',2)}<p>Withdrawing stops future staff access. It cannot recall copies already downloaded by your institution.</p>`}</div>`;
    const root=$('#academic-vault');
    root.onsubmit=async e=>{const f=e.target;e.preventDefault();const b=f.querySelector('button'),status=f.querySelector('[role=status]')||f.parentElement.querySelector('[role=status]');b.disabled=true;try{const data=Object.fromEntries(new FormData(f));if(f.id==='vault-filter-form'){await renderAcademicVault(true,data);return;}if(f.id==='private-vault-upload'){const file=$('#student-document-file').files[0];if(!file)throw new Error('Choose a file.');const body=new FormData();body.append('file',file);const query=new URLSearchParams({document_type:data.document_type,label:data.label||''});if(data.semester)query.set('semester',data.semester);await api('/enterprise/documents?'+query,{method:'POST',body});toast('Document uploaded','It is private until you choose to submit it.');}else if(f.dataset.vaultSubmit){await api(`/enterprise/documents/${f.dataset.vaultSubmit}/submit`,{method:'POST',body:JSON.stringify({consent:new FormData(f).has('consent'),organization_id:context.organization_id})});toast('Document submitted');}else if(f.dataset.vaultMetadata){await api(`/enterprise/documents/${f.dataset.vaultMetadata}/metadata`,{method:'PATCH',body:JSON.stringify({semester:data.semester?Number(data.semester):null,label:data.label})});toast('Details saved');}await renderAcademicVault(staff,filters);}catch(err){if(status)status.textContent=err.message;else toast('Could not save',err.message);}finally{b.disabled=false;}};
    root.onclick=async e=>{const b=e.target.closest('[data-vault-withdraw],[data-vault-page]');if(!b)return;b.disabled=true;try{if(b.dataset.vaultPage){await renderAcademicVault(true,{...filters,offset:b.dataset.vaultPage});return;}await api(`/enterprise/documents/${b.dataset.vaultWithdraw}/submission`,{method:'DELETE'});toast('Submission withdrawn');await renderAcademicVault(false);}catch(err){toast('Could not update',err.message);}finally{b.disabled=false;}};
  }


  // Preview-only student view. No changes to existing learning content or routes.
  async function renderCodingLab() {
    setPage('Coding Lab','Interactive programming'); setContextAction();
    const [data, progress] = await Promise.all([api('/coding-lab/lessons'), api('/coding-lab/progress')]);
    if (state.view !== 'coding-lab') return;
    const root = document.createElement('section');
    root.className = 'lab-workspace';
    root.innerHTML = '<div class="panel-head lab-head"><div><h2>Python fundamentals</h2><p>Predict, execute, inspect and fix.</p></div><span>Early access · deterministic restricted runtime</span></div>'+
      '<p data-lab-storage class="lab-note"></p><p data-lab-recommendation class="lab-recommendation"></p><nav data-lab-path class="lab-path" aria-label="Coding Lab learning missions"></nav><button type="button" data-lab-return class="button button-secondary" hidden>Return to project</button>'+
      '<div class="lab-grid"><aside class="panel lab-sidebar"><h3>Learning path</h3><label>Concept <select data-lab-lesson></select></label><label>Explanation <select data-lab-language><option value="explanation">English</option><option value="hinglish">Hinglish</option></select></label><p data-lab-progress aria-live="polite"></p><section data-lab-verification class="lab-verification" hidden><strong>Independent verification</strong><p data-lab-verification-copy></p><button type="button" class="button button-secondary" data-lab-action="verify-start">Verify independently</button></section></aside>'+
      '<section class="panel lab-editor"><div class="lab-editor-head"><div><h3 data-lab-title></h3><p data-lab-mode-copy class="lab-note"></p></div><button type="button" class="button button-secondary" data-lab-action="focus" aria-pressed="false">Focus editor</button></div><p data-lab-explanation></p><p data-lab-challenge hidden></p>'+
      '<section data-lab-assessment class="lab-assessment-panel" hidden><div class="lab-assessment-head"><div><span class="lab-assessment-badge">Independent assessment</span><h4 data-lab-assessment-title></h4></div><button type="button" class="button button-secondary" data-lab-action="verify-exit">Pause verification</button></div><p data-lab-assessment-prompt></p><p data-lab-assessment-policy class="lab-note"></p></section>'+
      '<div class="lab-mode-switcher" data-lab-mode-switcher role="group" aria-label="Learning mode"><button type="button" data-lab-mode="example" aria-pressed="true">Learn</button><button type="button" data-lab-mode="debug" aria-pressed="false">Debug</button><button type="button" data-lab-mode="practice" aria-pressed="false">Challenge</button></div>'+
      '<label>Code editor <textarea data-lab-code rows="10" maxlength="1500" spellcheck="false" style="width:100%;font-family:monospace"></textarea></label>'+
      '<label data-lab-predict-block>Predict the example output <input type="number" min="-1000000" max="1000000" step="1" data-lab-prediction></label>'+
      '<div class="row-actions lab-context-actions"><button type="button" class="button button-secondary" data-lab-action="predict">Check prediction</button><button type="button" class="button button-primary" data-lab-action="run">Run code</button><button type="button" class="button button-secondary" data-lab-action="submit" hidden>Check solution</button><button type="button" class="button button-secondary" data-lab-action="hint" hidden>Get hint</button><button type="button" class="button button-primary" data-lab-action="assessment-submit" hidden>Submit verification</button></div>'+
      '<p data-lab-status role="status" aria-live="polite"></p></section>'+
      '<section class="panel lab-trace"><h3>Execution visualizer</h3><div class="row-actions"><button type="button" class="button button-secondary" data-lab-action="prev" disabled>Previous</button><button type="button" class="button button-secondary" data-lab-action="next" disabled>Next step</button><button type="button" class="button button-secondary" data-lab-action="play" disabled>Play trace</button></div>'+
      '<p data-lab-step aria-live="polite">Run code to inspect the trace.</p><pre data-lab-line style="white-space:pre-wrap"></pre><h4>Call stack</h4><pre data-lab-stack style="white-space:pre-wrap">Global scope</pre><h4>Variables before → after</h4><pre data-lab-vars style="white-space:pre-wrap"></pre><h4>Output at this step</h4><pre data-lab-output style="white-space:pre-wrap"></pre><h4>Final output</h4><pre data-lab-final style="white-space:pre-wrap"></pre></section></div>';
    document.querySelector('#app-content').replaceChildren(root);
    const q = selector => root.querySelector(selector);
    const selector = q('[data-lab-lesson]'), code = q('[data-lab-code]'), status = q('[data-lab-status]');
    let lesson = data.lessons[0], trace = [], position = 0, executed = '', busy = false, hintLevel = 0, playTimer = null, mode = 'example', assessmentMode = false, assessmentAttempt = null;
    let evidence = progress.concepts;
    q('[data-lab-storage]').textContent = (state.labStorageMode==='temporary' ? 'Temporary preview storage; records may disappear. ' : '')+'Practice evidence only. Trace values are interpreter state, not physical memory.';
    const back=q('[data-lab-return]');back.hidden=!state.builderProjectId;back.onclick=()=>navigate('builder-lab');
    function showProgress(){
      const p=evidence[lesson.id];
      q('[data-lab-progress]').textContent=p ? 'Practice: '+p.correct_predictions+'/'+p.predictions+' predictions correct · '+p.passed_challenges+'/'+p.challenges+' unique challenges passed · '+p.hints_used+' hint levels used · '+p.practice_status.replaceAll('_',' ') : '';
      const next=data.lessons.find(item=>item.id===progress.recommended_lesson_id);
      q('[data-lab-recommendation]').textContent=next?'Recommended next: '+next.title+'. '+progress.recommendation_reason:progress.recommendation_reason;
      const path=q('[data-lab-path]');path.replaceChildren(...data.lessons.map((item,index)=>{
        const button=document.createElement('button'), itemProgress=evidence[item.id];
        button.type='button';button.className='lab-mission '+(item.id===lesson.id?'is-current ':'')+'is-'+(itemProgress?.practice_status||'not_started');
        button.dataset.labLessonButton=item.id;button.setAttribute('aria-current',item.id===lesson.id?'step':'false');button.disabled=assessmentMode;
        button.innerHTML='<span class="lab-mission-number">'+String(index+1).padStart(2,'0')+'</span><span><strong></strong><small></small></span>';
        button.querySelector('strong').textContent=item.title;button.querySelector('small').textContent=(itemProgress?.practice_status||'not_started').replaceAll('_',' ');
        button.onclick=()=>{if(assessmentMode)return;selector.value=item.id;load();};return button;
      }));
      const verification=p?.independent_assessment, card=q('[data-lab-verification]'), verify=q('[data-lab-action="verify-start"]'), copy=q('[data-lab-verification-copy]');
      card.hidden=!verification?.available;
      if(verification?.available){
        const ready=p.practice_status==='demonstrated';
        verify.disabled=!ready||assessmentMode;
        if(assessmentAttempt?.state==='started'&&assessmentAttempt.concept_id===lesson.id&&!assessmentMode){
          copy.textContent='Independent verification is paused. Resume it to continue; PlaceAI hints remain disabled until the attempt is submitted.';
          verify.textContent='Resume verification';
        }else if(verification.passed){
          copy.textContent='Version '+verification.latest_passed_version+' passed. This is concept-specific evidence, not broad Python mastery.';
          verify.textContent='Try another verification';
        }else if(ready){
          copy.textContent='Practice evidence is ready. Verify this concept without PlaceAI hints or reference solutions.';
          verify.textContent='Verify independently';
        }else{
          copy.textContent='Complete the required practice evidence to unlock independent verification.';
          verify.textContent='Verify independently';
        }
      }
    }
    for (const item of data.lessons) selector.add(new Option(item.title,item.id));
    if(state.labLessonId&&data.lessons.some(l=>l.id===state.labLessonId)){selector.value=state.labLessonId;state.labLessonId=null;}
    function step() {
      const current = trace[position];
      const tracePanel=q('.lab-trace');tracePanel.classList.remove('is-stepping');
      if(current)requestAnimationFrame(()=>tracePanel.classList.add('is-stepping'));
      q('[data-lab-action="prev"]').disabled = !current || position === 0;
      q('[data-lab-action="next"]').disabled = !current || position >= trace.length - 1;
      q('[data-lab-step]').textContent = current ? 'Step '+(position+1)+' of '+trace.length+' · line '+current.line+' · '+current.event : 'Run code to inspect the trace.';
      q('[data-lab-line]').textContent = current ? executed.split('\n')[current.line-1] || '' : '';
      q('[data-lab-stack]').textContent = current && current.stack?.length ? current.stack.map((frame,index)=>String(index+1)+'. '+frame.name+'('+Object.entries(frame.locals).map(([name,value])=>name+'='+value).join(', ')+')').join('\n') : 'Global scope';
      q('[data-lab-vars]').textContent = current ? Object.keys({...current.before,...current.variables}).map(k=>k+': '+(current.before[k] ?? '—')+' → '+(current.variables[k] ?? '—')).join('\n') : '';
      q('[data-lab-output]').textContent = current ? current.output.join('\n') : '';
    }
    function reset() {clearInterval(playTimer);trace=[];position=0;executed='';q('[data-lab-action="play"]').disabled=true;q('[data-lab-final]').textContent='';step();}
    function explain(){q('[data-lab-explanation]').textContent=lesson[q('[data-lab-language]').value];}
    function activateAssessment(attempt,recovered=false){
      assessmentMode=true;assessmentAttempt=attempt;hintLevel=0;
      const task=attempt.task;
      q('[data-lab-assessment]').hidden=false;
      q('[data-lab-assessment-title]').textContent=task.title+' · version '+attempt.assessment_version;
      q('[data-lab-assessment-prompt]').textContent=task.prompt;
      q('[data-lab-assessment-policy]').textContent=task.assistance_policy;
      q('[data-lab-action="verify-exit"]').textContent=attempt.state==='submitted'?'Return to practice':'Pause verification';
      q('[data-lab-mode-switcher]').hidden=true;
      q('[data-lab-explanation]').hidden=true;
      q('[data-lab-challenge]').hidden=true;
      q('[data-lab-predict-block]').hidden=true;
      q('[data-lab-action="predict"]').hidden=true;
      q('[data-lab-action="submit"]').hidden=true;
      q('[data-lab-action="hint"]').hidden=true;
      q('[data-lab-action="assessment-submit"]').hidden=attempt.state==='submitted';
      q('[data-lab-path]').hidden=true;
      q('[data-lab-recommendation]').hidden=true;
      selector.disabled=true;q('[data-lab-language]').disabled=true;
      q('[data-lab-mode-copy]').textContent='Independent verification · PlaceAI answer assistance is disabled.';
      code.value=task.starter;status.textContent=recovered?'Active independent assessment resumed. Your previous draft is not stored by PlaceAI.':'Independent assessment started. Run your code as needed, then submit once for verification.';
      reset();showProgress();
    }
    function exitAssessment(){
      const paused=assessmentAttempt?.state==='started';
      assessmentMode=false;if(!paused)assessmentAttempt=null;
      q('[data-lab-assessment]').hidden=true;
      q('[data-lab-action="assessment-submit"]').hidden=true;
      q('[data-lab-path]').hidden=false;
      q('[data-lab-recommendation]').hidden=false;
      q('[data-lab-mode-switcher]').hidden=false;
      q('[data-lab-explanation]').hidden=false;
      selector.disabled=false;q('[data-lab-language]').disabled=false;
      setMode('example');showProgress();
      status.textContent=paused?'Independent verification paused. Resume it before using PlaceAI hints for this concept.':'';
    }
    async function enterAssessment(){
      const p=evidence[lesson.id];
      if(!p?.independent_assessment?.available)throw new Error('Independent verification is not available for this concept yet.');
      if(p.practice_status!=='demonstrated')throw new Error('Complete the required practice evidence first.');
      const active=await api('/coding-lab/assessments/active/'+encodeURIComponent(lesson.id));
      let attempt=active.attempt;
      if(!attempt)attempt=await api('/coding-lab/assessments/'+encodeURIComponent(lesson.id)+'/start',{method:'POST',body:JSON.stringify({request_id:crypto.randomUUID()})});
      if(!root.isConnected||state.view!=='coding-lab')return;
      activateAssessment(attempt,Boolean(active.attempt));
    }
    async function resumeActiveAssessment(){
      const current=lesson.id,p=evidence[current];
      if(assessmentMode||p?.practice_status!=='demonstrated'||!p?.independent_assessment?.available)return;
      try{
        const active=await api('/coding-lab/assessments/active/'+encodeURIComponent(current));
        if(active.attempt&&root.isConnected&&state.view==='coding-lab'&&lesson.id===current&&!assessmentMode)activateAssessment(active.attempt,true);
      }catch{/* resume is optional; normal practice remains available */}
    }
    function setMode(nextMode, loadCode=true) {
      if(assessmentMode)return;
      mode=nextMode;
      hintLevel=0;
      for(const item of root.querySelectorAll('[data-lab-mode]')) item.setAttribute('aria-pressed',String(item.dataset.labMode===mode));
      q('[data-lab-predict-block]').hidden=mode!=='example';
      q('[data-lab-action="predict"]').hidden=mode!=='example';
      q('[data-lab-action="submit"]').hidden=mode!=='practice';
      q('[data-lab-action="hint"]').hidden=mode==='example'||(assessmentAttempt?.state==='started'&&assessmentAttempt.concept_id===lesson.id);
      q('[data-lab-challenge]').hidden=mode!=='practice';
      q('[data-lab-mode-copy]').textContent=mode==='example'
        ? 'Predict first, run the example, then inspect how each step changes state.'
        : mode==='debug'
          ? 'Repair the deliberate mistake. Run often and use graduated hints only when needed.'
          : 'Solve the task yourself, run your code, then use the server check when you are ready.';
      if(loadCode){
        code.value=lesson[mode==='practice'?'starter':mode];
        status.textContent='';
        reset();
      }
    }
    function load() {
      lesson=data.lessons.find(item=>item.id===selector.value)||data.lessons[0];
      q('[data-lab-title]').textContent=lesson.title;
      q('[data-lab-challenge]').textContent=lesson.challenge;
      q('[data-lab-prediction]').value=''; status.textContent=''; explain(); setMode('example'); showProgress();void resumeActiveAssessment();
    }
    selector.onchange=load; q('[data-lab-language]').onchange=explain;
    code.oninput=reset; load();
    root.onclick=async event=>{
      const modeButton=event.target.closest('[data-lab-mode]');
      if(modeButton){
        if(!busy)setMode(modeButton.dataset.labMode);
        return;
      }
      const button=event.target.closest('[data-lab-action]');
      if(!button||busy)return;
      const action=button.dataset.labAction;
      if(action==='verify-exit'){exitAssessment();return;}
      if(action==='verify-start'){
        busy=true;button.disabled=true;status.textContent='Opening independent verification…';
        try{await enterAssessment();}catch(error){if(root.isConnected)status.textContent=error.message||'Unable to start verification.';}
        finally{busy=false;if(root.isConnected&&!assessmentMode)button.disabled=false;}
        return;
      }
      if(assessmentMode&&['hint','predict','submit'].includes(action))return;
      if(action==='prev'||action==='next'){position+=action==='prev'?-1:1;step();return;}
      if(action==='focus'){
        const focused=root.classList.toggle('lab-focus');button.setAttribute('aria-pressed',String(focused));button.textContent=focused?'Show learning panels':'Focus editor';return;
      }
      if(action==='play'){
        clearInterval(playTimer);position=0;step();button.disabled=true;
        playTimer=setInterval(()=>{if(position>=trace.length-1){clearInterval(playTimer);button.disabled=false;return;}position+=1;step();},650);
        return;
      }
      const submitted=code.value;
      let body={source:submitted,request_id:crypto.randomUUID()}, path='/coding-lab/run';
      if(action==='hint'){
        hintLevel=Math.min(5,hintLevel+1);path='/coding-lab/lessons/'+encodeURIComponent(lesson.id)+'/hint';body={level:hintLevel,request_id:crypto.randomUUID()};
      }
      if(action==='predict'){
        const input=q('[data-lab-prediction]');
        if(input.value.trim()===''||!input.checkValidity()){status.textContent='Enter a whole-number prediction.';return;}
        path='/coding-lab/lessons/'+encodeURIComponent(lesson.id)+'/predict';body={value:Number(input.value),request_id:crypto.randomUUID()};
      }else if(action==='submit'){path='/coding-lab/lessons/'+encodeURIComponent(lesson.id)+'/submit';}
      else if(action==='assessment-submit'){
        if(!assessmentMode||!assessmentAttempt)return;
        path='/coding-lab/assessments/attempt/'+encodeURIComponent(assessmentAttempt.id)+'/submit';body={source:submitted};
      }
      busy=true;button.disabled=true;selector.disabled=true;code.disabled=true;status.textContent=action==='assessment-submit'?'Submitting independent evidence…':'Checking…';
      if(action!=='predict'&&action!=='assessment-submit')reset();
      try{
        const result=await api(path,{method:'POST',body:JSON.stringify(body)});
        if(!root.isConnected||state.view!=='coding-lab')return;
        if(action==='predict'||action==='submit'||action==='hint'||action==='assessment-submit'){try{const updated=await api('/coding-lab/progress');evidence=updated.concepts;progress.recommended_lesson_id=updated.recommended_lesson_id;progress.recommendation_reason=updated.recommendation_reason;showProgress();}catch{/* original action succeeded; refresh history on next visit */}}
        if(action==='hint'){status.textContent='Hint '+result.level+'/5: '+result.guidance;return;}
        if(action==='predict'){status.textContent=(result.correct?'Correct. ':'Not quite. ')+'Actual example output: '+result.actual;return;}
        if(action==='assessment-submit'){
          assessmentAttempt=result.attempt;q('[data-lab-action="assessment-submit"]').hidden=true;
          q('[data-lab-action="verify-exit"]').textContent='Return to practice';
          status.textContent=result.result.feedback+' '+result.result.scope;
          return;
        }
        trace=result.trace;executed=submitted;position=0;step();q('[data-lab-action="play"]').disabled=trace.length<2;
        q('[data-lab-final]').textContent=result.output.join('\n')||'(no output)';
        status.textContent=result.feedback||'Execution completed.';
      }catch(error){if(root.isConnected)status.textContent=error.message||'Unable to run. Try again.';}
      finally{busy=false;button.disabled=false;selector.disabled=assessmentMode;code.disabled=false;}
    };
  }


  // Clearly simulated professional experience. Server state drives every transition.
  async function renderVirtualCompany() {
    setPage('Virtual Company','Professional simulation');setContextAction();
    const [scenario,activeResponse,latestResponse]=await Promise.all([
      api('/virtual-company/scenario'),
      api('/virtual-company/active'),
      api('/virtual-company/latest')
    ]);
    if(state.view!=='virtual-company')return;
    const root=document.createElement('section');root.className='lab-workspace virtual-company-workspace';
    root.innerHTML='<div class="panel-head"><div><span class="vc-simulated-badge">Simulated workplace</span><h2>Ship an engineering ticket in simulation</h2><p>Work through a realistic software workflow: reproduce a bug, patch it, respond to review and prove the final behavior.</p></div></div>'+
      '<p data-vc-storage role="note"></p><div data-vc-stages class="vc-stage-strip" aria-label="Simulation progress"></div>'+
      '<p data-vc-status role="status" aria-live="polite"></p><div data-vc-main></div>';
    document.querySelector('#app-content').replaceChildren(root);
    const q=s=>root.querySelector(s),main=q('[data-vc-main]'),status=q('[data-vc-status]'),stageStrip=q('[data-vc-stages]');
    q('[data-vc-storage]').textContent=state.labStorageMode==='temporary'
      ? 'Preview storage is temporary. This environment is for product verification, not durable student records.'
      : 'Private PlaceAI simulation workspace. This is not employment or an employer-issued experience record.';
    const stageOrder=['onboarding','investigating','fixing','review','completed'];
    const stageLabels={onboarding:'Onboard',investigating:'Reproduce',fixing:'Fix',review:'Review',completed:'Complete'};
    let busy=false,startRequestId=crypto.randomUUID();

    function paintStages(session){
      const current=session?stageOrder.indexOf(session.state):0;
      const completed=session?.state==='completed';
      stageStrip.replaceChildren(...stageOrder.map((stage,index)=>{
        const done=Boolean(session)&&(index<current||(completed&&index===current));
        const item=document.createElement('span');item.className='vc-stage'+(done?' is-done':'')+(index===current?' is-current':'');
        item.textContent=stageLabels[stage];item.setAttribute('aria-label',(index+1)+' of '+stageOrder.length+': '+stageLabels[stage]);if(index===current)item.setAttribute('aria-current','step');return item;
      }));
    }
    function roleSummary(s){
      return '<div class="vc-summary-grid"><div><small>Simulated company</small><strong>'+esc(s.company)+'</strong></div><div><small>Role</small><strong>'+esc(s.role)+'</strong></div><div><small>Project</small><strong>'+esc(s.project)+'</strong></div><div><small>Ticket</small><strong>'+esc(s.ticket_id)+'</strong></div></div>';
    }
    async function work(fn){
      if(busy)return;busy=true;
      for(const button of root.querySelectorAll('[data-vc-action]'))button.disabled=true;
      try{await fn();}
      catch(error){if(root.isConnected)status.textContent=error.message||'Unable to complete this simulation action.';}
      finally{
        busy=false;
        if(root.isConnected)for(const button of root.querySelectorAll('[data-vc-action]'))button.disabled=false;
      }
    }
    function renderEmpty(){
      paintStages(null);
      main.innerHTML='<article class="panel vc-start-card">'+roleSummary(scenario)+
        '<h3>'+esc(scenario.title)+'</h3><p>'+esc(scenario.onboarding)+'</p><p class="lab-note">'+esc(scenario.architecture)+'</p>'+
        '<button type="button" class="button button-primary" data-vc-action="start">Start simulated role</button></article>';
      q('[data-vc-action="start"]').onclick=()=>work(async()=>{
        status.textContent='Creating your private simulation workspace…';
        const session=await api('/virtual-company/sessions',{method:'POST',body:JSON.stringify({request_id:startRequestId,scenario_id:scenario.id})});
        startRequestId=crypto.randomUUID();status.textContent='Workspace ready.';renderSession(session);
      });
    }
    function historyMarkup(session){
      const items=(session.history||[]).slice(-6).map(item=>'<li><strong>'+esc(item.event_type.replaceAll('_',' '))+'</strong><span>'+esc(item.outcome.replaceAll('_',' '))+'</span></li>').join('');
      return items?'<ol class="vc-history">'+items+'</ol>':'';
    }
    function renderSession(session){
      paintStages(session);
      const common='<div class="panel vc-context"><span class="vc-simulated-badge">Simulation · '+esc(session.scenario.company)+'</span>'+roleSummary(session.scenario)+'</div>';
      if(session.state==='onboarding'){
        main.innerHTML=common+'<article class="panel"><h3>1. Team onboarding</h3><p>'+esc(session.scenario.onboarding)+'</p><h4>Architecture note</h4><p>'+esc(session.scenario.architecture)+'</p><p class="lab-note">Read the context before joining the sprint. The next action is server-recorded.</p><button type="button" class="button button-primary" data-vc-action="onboard">Join sprint</button></article>';
        let requestId=crypto.randomUUID();
        q('[data-vc-action="onboard"]').onclick=()=>work(async()=>{
          status.textContent='Joining the simulated sprint…';
          const updated=await api('/virtual-company/sessions/'+encodeURIComponent(session.id)+'/onboarding',{method:'POST',body:JSON.stringify({request_id:requestId})});
          status.textContent='Onboarding complete. Reproduce the ticket defect next.';renderSession(updated);
        });return;
      }
      if(session.state==='investigating'){
        main.innerHTML=common+'<article class="panel"><h3>2. Reproduce '+esc(session.scenario.ticket_id)+'</h3><p>'+esc(session.scenario.ticket)+'</p><pre class="vc-code-preview"><code></code></pre><div class="vc-output" data-vc-output>Expected requirement: 25 × 3 = 75. Reproduce the existing code before changing it.</div><button type="button" class="button button-primary" data-vc-action="reproduce">Reproduce bug</button></article>';
        q('.vc-code-preview code').textContent=session.workspace_source;
        let requestId=crypto.randomUUID();
        q('[data-vc-action="reproduce"]').onclick=()=>work(async()=>{
          status.textContent='Running the existing implementation…';
          const response=await api('/virtual-company/sessions/'+encodeURIComponent(session.id)+'/reproduce',{method:'POST',body:JSON.stringify({request_id:requestId})});
          status.textContent='Bug reproduced: actual '+response.result.actual+', required '+response.result.required+'.';
          renderSession(response.session);
        });return;
      }
      if(session.state==='fixing'||session.state==='review'){
        const reviewing=session.state==='review';
        main.innerHTML=common+'<article class="panel vc-ticket-panel"><div class="vc-ticket-head"><div><span class="lab-assessment-badge">'+(reviewing?'Code review':'Engineering task')+'</span><h3>'+(reviewing?'Respond to review':'3. Fix '+esc(session.scenario.ticket_id))+'</h3></div><span class="vc-attempts">Patch attempts: '+session.attempt_count+'</span></div>'+
          (reviewing?'<div class="vc-review"><strong>Senior review request</strong><p data-vc-review></p></div>':'<p>'+esc(session.scenario.ticket)+'</p>')+
          '<label>Project code <textarea data-vc-code rows="12" maxlength="1100" spellcheck="false"></textarea></label>'+
          '<div class="row-actions"><button type="button" class="button button-secondary" data-vc-action="run">Run workspace</button><button type="button" class="button button-primary" data-vc-action="submit">'+(reviewing?'Submit review patch':'Submit patch')+'</button></div>'+
          '<div class="vc-output" data-vc-output>Run the workspace to inspect behavior. Hidden checks are evaluated only when you submit.</div></article>';
        const editor=q('[data-vc-code]'),output=q('[data-vc-output]');editor.value=session.workspace_source;
        if(reviewing)q('[data-vc-review]').textContent=session.review_request;
        let runId=crypto.randomUUID(),submitId=crypto.randomUUID();
        editor.oninput=()=>{runId=crypto.randomUUID();submitId=crypto.randomUUID();};
        q('[data-vc-action="run"]').onclick=()=>work(async()=>{
          status.textContent='Executing your workspace…';
          const response=await api('/virtual-company/sessions/'+encodeURIComponent(session.id)+'/run',{method:'POST',body:JSON.stringify({request_id:runId,source:editor.value})});
          const values=response.result.output||[];
          output.textContent=values.length?'Execution output: '+values.join(', '):'Execution completed with no printed output.';
          status.textContent='Workspace saved and executed.';runId=crypto.randomUUID();
        });
        q('[data-vc-action="submit"]').onclick=()=>work(async()=>{
          status.textContent=reviewing?'Running final review checks…':'Running ticket checks…';
          const response=await api('/virtual-company/sessions/'+encodeURIComponent(session.id)+'/submit',{method:'POST',body:JSON.stringify({request_id:submitId,source:editor.value})});
          submitId=crypto.randomUUID();
          status.textContent=response.result.feedback||'Patch evaluated.';
          renderSession(response.session);
        });return;
      }
      if(session.state==='completed'){
        const evidence=session.evidence||{};
        main.innerHTML=common+'<article class="panel vc-complete"><span class="lab-assessment-badge">Ticket complete</span><h3>'+esc(session.scenario.ticket_id)+' shipped in simulation</h3><p>'+esc(evidence.claim||'Simulated workplace practice complete.')+'</p>'+
          '<div class="vc-summary-grid"><div><small>Scenario version</small><strong>'+esc(evidence.scenario_version||'—')+'</strong></div><div><small>Patch attempts</small><strong>'+session.attempt_count+'</strong></div><div><small>Completed</small><strong>'+esc(fmtDate(evidence.completed_at))+'</strong></div><div><small>Evidence type</small><strong>Simulated workplace</strong></div></div>'+
          '<h4>Recorded activity</h4>'+historyMarkup(session)+'<button type="button" class="button button-primary" data-vc-action="restart">Start another simulation run</button></article>';
        q('[data-vc-action="restart"]').onclick=()=>work(async()=>{
          status.textContent='Creating a new simulation run…';
          const next=await api('/virtual-company/sessions',{method:'POST',body:JSON.stringify({request_id:crypto.randomUUID(),scenario_id:scenario.id})});
          status.textContent='New simulation run ready.';renderSession(next);
        });return;
      }
      main.innerHTML='<article class="panel"><h3>Simulation state unavailable</h3><p>Refresh this workspace. No state has been fabricated.</p></article>';
    }
    const session=activeResponse.session||latestResponse.session;
    if(session)renderSession(session);else renderEmpty();
  }


  function passportSourceRows(item) {
    const source=item.source||{};
    const rows=[];
    const add=(label,value)=>{
      if(value===null||value===undefined||value==='')return;
      rows.push('<div><dt>'+esc(label)+'</dt><dd>'+esc(value)+'</dd></div>');
    };
    add('Concept',source.concept_title||source.concept_id);
    add('Assessment version',source.assessment_version);
    add('Evaluator',source.evaluator_version);
    add('Scenario version',source.scenario_version);
    add('Ticket',source.ticket_id);
    add('Project',source.project_title);
    add('Unique practice submissions',source.unique_successful_submissions);
    add('Submitted',source.submitted_at?fmtDate(source.submitted_at):null);
    add('Completed',source.completed_at?fmtDate(source.completed_at):null);
    add('Observed',source.last_observed_at?fmtDate(source.last_observed_at):null);
    add('Task created',source.task_created_at?fmtDate(source.task_created_at):null);
    if(source.submission_digest)add('Submission fingerprint',source.submission_digest.slice(0,12)+'…');
    if(source.initial_patch_digest)add('Initial patch fingerprint',source.initial_patch_digest.slice(0,12)+'…');
    if(source.final_patch_digest)add('Final patch fingerprint',source.final_patch_digest.slice(0,12)+'…');
    if(source.source_status==='unavailable')add('Historical source','Definition unavailable');
    if(source.source_status==='provenance_mismatch')add('Historical source','Provenance mismatch');
    return rows.length?'<dl class="passport-provenance">'+rows.join('')+'</dl>':'<p class="lab-note">No additional system provenance is recorded for this evidence class.</p>';
  }

  async function renderSkillPassport() {
    setPage('Skill Passport','Private evidence workspace');setContextAction();
    const data=await api('/skill-passport');
    if(state.view!=='skill-passport')return;
    const root=document.createElement('section');root.className='passport-workspace';
    root.innerHTML='<div class="panel-head passport-head"><div><span class="passport-private">Private · not a score</span><h2>Your evidence, with its source attached</h2><p>See what PlaceAI can support from records you actually produced. Self-reported, practice, assessment, simulation and project evidence stay separate.</p></div></div>'+
      '<div data-passport-counts class="passport-class-grid" aria-label="Evidence class counts"></div>'+
      '<section class="panel passport-next"><div><span class="lab-assessment-badge">Next evidence</span><h3>Strengthen what you can prove</h3><p>Recommendations only use evidence paths PlaceAI currently implements.</p></div><div data-passport-recommendations class="passport-recommendations"></div></section>'+
      '<div data-passport-sections class="passport-sections"></div>'+
      '<section class="panel passport-limitations"><h3>What this passport does not claim</h3><ul data-passport-limitations></ul></section>';
    document.querySelector('#app-content').replaceChildren(root);
    const q=s=>root.querySelector(s);
    const classById=new Map(data.evidence_classes.map(item=>[item.id,item]));
    q('[data-passport-counts]').replaceChildren(...data.evidence_classes.map(item=>{
      const card=document.createElement('article');card.className='passport-class-card';
      card.dataset.passportCount=item.id;
      card.innerHTML='<small></small><strong></strong><span></span>';
      card.querySelector('small').textContent=item.label;
      const supported=Number(data.counts[item.id]||0), records=Number(data.record_counts?.[item.id]??supported);
      card.querySelector('strong').textContent=String(supported);
      card.querySelector('span').textContent=records>supported
        ? item.meaning+' '+String(records-supported)+' historical record'+(records-supported===1?'':'s')+' need provenance review.'
        : item.meaning;
      return card;
    }));
    const recommendations=q('[data-passport-recommendations]');
    recommendations.replaceChildren(...data.recommendations.map(item=>{
      const card=document.createElement('article');card.className='passport-recommendation';
      const text=document.createElement('div');text.innerHTML='<strong></strong><p></p>';
      text.querySelector('strong').textContent=item.title;text.querySelector('p').textContent=item.description;
      card.append(text);
      if(item.target_view){
        const button=document.createElement('button');button.type='button';button.className='button button-secondary';button.textContent='Open next step';
        button.onclick=()=>{
          if(item.concept_id)state.labLessonId=item.concept_id;
          navigate(item.target_view);
        };
        card.append(button);
      }
      return card;
    }));
    const sectionHost=q('[data-passport-sections]');
    for(const classInfo of data.evidence_classes){
      const items=data.items.filter(item=>item.evidence_class===classInfo.id);
      const section=document.createElement('section');section.className='panel passport-evidence-section';section.dataset.passportClass=classInfo.id;
      const intro=document.createElement('div');intro.className='passport-section-head';
      intro.innerHTML='<div><h3></h3><p></p></div><span class="passport-verification"></span>';
      intro.querySelector('h3').textContent=classInfo.label;
      intro.querySelector('p').textContent=classInfo.meaning;
      intro.querySelector('.passport-verification').textContent=classInfo.verification.replaceAll('_',' ');
      section.append(intro);
      const list=document.createElement('div');list.className='passport-evidence-list';
      if(!items.length){
        const empty=document.createElement('p');empty.className='lab-note';empty.textContent='No evidence in this class yet.';list.append(empty);
      }else{
        for(const item of items){
          const article=document.createElement('article');article.className='passport-evidence-item';
          const sourceStatus=item.source?.source_status;
          if(sourceStatus&&sourceStatus!=='available')article.classList.add('is-source-warning');
          const head=document.createElement('div');head.className='passport-evidence-head';
          const body=document.createElement('div');body.innerHTML='<strong></strong><p></p>';
          body.querySelector('strong').textContent=item.title;body.querySelector('p').textContent=item.claim;
          head.append(body);
          if(sourceStatus==='unavailable'||sourceStatus==='provenance_mismatch'){
            const warning=document.createElement('span');warning.className='passport-source-warning';
            warning.textContent=sourceStatus==='unavailable'?'Historical source unavailable':'Historical provenance mismatch';
            head.append(warning);
          }
          article.append(head);
          const details=document.createElement('details');details.className='passport-details';
          details.innerHTML='<summary>Evidence provenance</summary>'+passportSourceRows(item)+'<ul class="passport-item-limits"></ul>';
          const limits=details.querySelector('.passport-item-limits');
          for(const limitation of item.limitations||[]){const li=document.createElement('li');li.textContent=limitation;limits.append(li);}
          article.append(details);list.append(article);
        }
      }
      section.append(list);sectionHost.append(section);
    }
    const limitationList=q('[data-passport-limitations]');
    for(const limitation of data.limitations){const li=document.createElement('li');li.textContent=limitation;limitationList.append(li);}
  }


  // Private founder/product foundation. Student-authored evidence; no fabricated demand or collaborators.
  async function renderBuilderLab() {
    setPage('Builder Lab','Founder and product workspace');setContextAction();
    const data=await api('/builder-lab/projects');
    const lessons=(await api('/coding-lab/lessons')).lessons;
    if(state.view!=='builder-lab')return;
    const root=document.createElement('section');root.className='lab-workspace builder-workspace';
    root.innerHTML='<div class="panel-head"><div><h2>Build from evidence, not assumptions</h2><p>Frame the problem, record what you actually learn, then plan and build.</p></div></div>'+
      '<p data-builder-storage role="note"></p><p role="note">Private project workspace. Validation records are student-authored and are not independent market proof. Do not enter participant names, contact details or other sensitive information. Teams, reviews and pilots are not enabled yet.</p><div class="lab-builder-loop" aria-label="Builder Lab working loop"><span>Define</span><span>Validate</span><span>Learn</span><span>Build</span><span>Prove</span></div>'+
      '<form data-builder-create><label>Project name <input name="title" minlength="3" maxlength="120" required></label><label>Problem to solve <textarea name="problem" minlength="10" maxlength="2000" rows="3" required></textarea></label><button class="button button-primary">Create project</button></form>'+
      '<p data-builder-status role="status" aria-live="polite"></p><h3>Your projects</h3><div data-builder-list class="activity-list"></div><div data-builder-detail></div>';
    document.querySelector('#app-content').replaceChildren(root);
    const q=s=>root.querySelector(s), list=q('[data-builder-list]'), detail=q('[data-builder-detail]'), status=q('[data-builder-status]');
    q('[data-builder-storage]').textContent=state.labStorageMode==='temporary'?'Temporary preview storage; projects may disappear.':'';
    let selected=null, busy=false;
    function listProjects(items) {
      list.replaceChildren();
      for(const project of items){
        const b=document.createElement('button');b.type='button';b.className='button button-secondary';b.textContent=project.title;
        b.onclick=()=>work(()=>open(project.id));list.append(b);
      }
      if(!items.length)list.textContent='No projects yet.';
    }
    async function work(fn){
      if(busy)return;busy=true;status.textContent='Working…';
      try{await fn();if(root.isConnected)status.textContent='Saved.';}
      catch(e){if(root.isConnected)status.textContent=e.message||'Could not complete the request.';}
      finally{busy=false;}
    }
    async function open(id){
      const project=await api('/builder-lab/projects/'+encodeURIComponent(id));
      if(!root.isConnected||state.view!=='builder-lab')return;
      selected=id;state.builderProjectId=id;
      detail.innerHTML='<div class="panel"><h3 data-project-title></h3><p data-project-problem></p><div data-builder-journey class="lab-builder-journey" aria-label="Project evidence journey"></div><div data-project-evidence class="lab-evidence"></div>'+
        '<div class="builder-foundation-grid"><section class="builder-stage-panel"><h4>Problem discovery</h4><p data-builder-discovery-current></p><form data-builder-discovery><label>Target customer segment <input name="customer_segment" minlength="3" maxlength="240" required></label><label>Current alternative or workaround <textarea name="current_alternative" minlength="3" maxlength="1200" rows="2" required></textarea></label><label>Riskiest assumption <textarea name="riskiest_assumption" minlength="5" maxlength="1200" rows="2" required></textarea></label><label>Observable success signal <textarea name="success_signal" minlength="5" maxlength="1200" rows="2" required></textarea></label><button class="button button-primary">Save discovery revision</button></form></section>'+
        '<section class="builder-stage-panel"><h4>Validation evidence</h4><p data-builder-validation-state class="lab-evidence"></p><p class="builder-evidence-note">Record only evidence you actually gathered. Use participant type, not a person&rsquo;s name or contact details.</p><form data-builder-validation><label>Method <select name="method" required><option value="interview">Interview</option><option value="observation">Observation</option><option value="survey">Survey response</option><option value="usability_test">Usability test</option></select></label><label>Participant type <select name="participant_type" required><option value="student">Student</option><option value="faculty">Faculty</option><option value="professional">Professional</option><option value="business_owner">Business owner</option><option value="other">Other</option></select></label><label>Date observed <input name="observed_on" type="date" required></label><label>What did you observe? <textarea name="finding" minlength="5" maxlength="1600" rows="3" required></textarea></label><label>Effect on the assumption <select name="outcome" required><option value="supports">Supports it</option><option value="mixed">Mixed signal</option><option value="challenges">Challenges it</option></select></label><button class="button button-primary">Add validation evidence</button></form><div data-builder-validation-list class="builder-validation-records"></div></section></div>'+
        '<section class="builder-mvp-panel"><div class="builder-mvp-head"><div><h4>MVP product brief</h4><p>Turn the current assumption into the smallest testable build plan.</p></div><span data-builder-mvp-badge class="builder-mvp-badge"></span></div><p data-builder-mvp-state class="lab-evidence" role="status" aria-live="polite"></p><p class="builder-evidence-note">This is student-authored planning evidence, not proof of market demand, product-market fit, mentor approval or investor approval.</p>'+
        '<div data-builder-mvp-current class="builder-mvp-current"></div><form data-builder-mvp><label>Intended user outcome <textarea name="user_outcome" minlength="5" maxlength="1200" rows="2" required></textarea></label><label>Value proposition <textarea name="value_proposition" minlength="5" maxlength="1200" rows="2" required></textarea></label><label>Must-have MVP scope <textarea name="must_haves" rows="4" required placeholder="One item per line · 1–7 items"></textarea></label><label>Explicit non-goals <textarea name="non_goals" rows="3" placeholder="One item per line · up to 7 items"></textarea></label><label>Observable success measure <textarea name="success_measure" minlength="5" maxlength="1200" rows="2" required></textarea></label><label>Build constraints <textarea name="constraints" rows="3" placeholder="One item per line · up to 7 items"></textarea></label><button class="button button-primary">Save MVP brief revision</button></form>'+
        '<div data-builder-mvp-history class="builder-mvp-history"></div></section>'+
        '<section class="builder-planning-panel"><div class="builder-planning-head"><div><h4>Requirements & engineering decisions</h4><p>Translate the current MVP brief into testable requirements and explicit trade-offs before coding.</p></div><span data-builder-planning-badge class="builder-mvp-badge"></span></div><p data-builder-planning-state class="lab-evidence" role="status" aria-live="polite"></p><p class="builder-evidence-note">These are student-authored planning records. PlaceAI does not claim the architecture is optimal, scalable, secure or mentor-approved.</p>'+
        '<div class="builder-planning-grid"><section><h5>Product requirements</h5><div data-builder-requirement-current class="builder-planning-records"></div><form data-builder-requirement><label>MVP must-have <select name="source_must_have" required><option value="">Select current MVP scope</option></select></label><label>Requirement title <input name="title" minlength="3" maxlength="160" required></label><label>Description <textarea name="description" minlength="5" maxlength="1600" rows="3" required></textarea></label><label>Acceptance criteria <textarea name="acceptance_criteria" rows="4" required placeholder="One observable criterion per line · 1–7 items"></textarea></label><label>Priority <select name="priority" required><option value="must">Must</option><option value="should">Should</option><option value="could">Could</option></select></label><button class="button button-primary">Save requirement revision</button><button class="button button-secondary" type="button" data-builder-requirement-cancel hidden>Cancel revision</button></form><div data-builder-requirement-history class="builder-planning-history"></div></section>'+
        '<section><h5>Architecture / data / API / security decisions</h5><div data-builder-decision-current class="builder-planning-records"></div><form data-builder-decision><label>Decision type <select name="decision_type" required><option value="architecture">Architecture</option><option value="data">Data</option><option value="api">API</option><option value="security">Security</option></select></label><label>Decision <textarea name="decision" minlength="5" maxlength="1600" rows="3" required></textarea></label><label>Why this choice? <textarea name="rationale" minlength="5" maxlength="1600" rows="3" required></textarea></label><label>Alternatives considered <textarea name="alternatives" rows="3" required placeholder="One alternative per line · 1–7 items"></textarea></label><label>Risks / trade-offs <textarea name="risks" rows="3" required placeholder="One risk per line · 1–7 items"></textarea></label><fieldset><legend>Requirements supported</legend><div data-builder-decision-requirements class="builder-requirement-checks"></div></fieldset><button class="button button-primary">Save decision revision</button><button class="button button-secondary" type="button" data-builder-decision-cancel hidden>Cancel revision</button></form><div data-builder-decision-history class="builder-planning-history"></div></section></div></section>'+
        '<section class="builder-engineering-evidence"><div class="builder-planning-head"><div><h4>Build evidence</h4><p>Attach repository, review, test, deployment, security or documentation references to the project.</p></div><span class="builder-mvp-badge">Student-recorded only</span></div><p class="builder-evidence-note">PlaceAI stores these links as your evidence trail but does not verify the external repository, test result, deployment or review in this slice.</p><div data-builder-engineering-evidence-list class="builder-planning-records"></div><form data-builder-engineering-evidence><label>Evidence type <select name="artifact_type" required><option value="repository">Repository / code</option><option value="pull_request">Pull request / review</option><option value="test_run">Test run</option><option value="deployment">Deployment</option><option value="security_review">Security review</option><option value="documentation">Documentation</option></select></label><label>Title <input name="title" minlength="3" maxlength="160" required></label><label>HTTPS reference <input name="reference_url" type="url" inputmode="url" pattern="https://.*" maxlength="1000" required placeholder="https://..."></label><label>What this evidence shows <textarea name="summary" minlength="5" maxlength="1600" rows="3" required></textarea></label><label>Related task <select name="task_id"><option value="">No task linked</option></select></label><label>Current requirement <select name="requirement_revision_id"><option value="">No requirement linked</option></select></label><button class="button button-primary">Add engineering evidence</button></form></section>'+
        '<h4>Tasks</h4><div data-task-list></div><form data-builder-task><label>Task name <input name="title" minlength="2" maxlength="160" required></label><label>Related Coding Lab concept <select name="concept"><option value="">No concept selected</option></select></label><label>Product requirement <select name="requirement_revision_id"><option value="">No requirement linked</option></select></label><button class="button button-primary">Add task</button></form></div>';
      q('[data-project-title]').textContent=project.title;q('[data-project-problem]').textContent=project.problem;
      const evidence=project.evidence;
      q('[data-project-evidence]').textContent='Project evidence snapshot: '+evidence.tasks_completed+'/'+evidence.tasks_total+' tasks completed · '+evidence.practiced_concepts.length+'/'+evidence.linked_concepts.length+' linked concepts passed practice checks · '+evidence.independently_assessed_concepts.length+' independently assessed. Task activity and student-recorded validation are not employment experience or broad mastery.';
      const discovery=project.discovery||{}, discoveryCurrent=discovery.current||null;
      const validation=project.validation||{}, validationSummary=validation.summary||{record_count:0,message:'No validation state available.',next_action:''};
      const mvp=project.mvp_brief||{state:'discovery_required',revision_count:0,can_create:false,current:null,latest:null,history:[],message:'Record discovery first.',next_action:''};
      const planning=project.engineering_planning||{state:'planning_blocked_by_mvp',can_edit:false,requirements:{current:[],history:[]},architecture_decisions:{current:[],history:[]},message:'Planning unavailable.',next_action:''};
      const currentRequirements=planning.requirements?.current||[];
      const currentDecisions=planning.architecture_decisions?.current||[];
      const engineeringEvidence=project.engineering_evidence||{items:[],counts:{},record_count:0,verified_count:0,basis:'No engineering evidence available.'};
      const engineeringEvidenceItems=Array.isArray(engineeringEvidence.items)?engineeringEvidence.items:[];
      const stages=[['Idea captured',true],['Customer framed',!!discoveryCurrent],['Evidence recorded',(validationSummary.record_count||0)>0],['MVP brief current',mvp.state==='brief_current'],['Requirements ready',currentRequirements.length>0],['Decision recorded',currentDecisions.length>0],['Tasks planned',evidence.tasks_total>0],['Build evidence',engineeringEvidenceItems.length>0],['Learning linked',evidence.linked_concepts.length>0],['Practice verified',evidence.practiced_concepts.length>0],['Independent evidence',evidence.independently_assessed_concepts.length>0],['Work completed',evidence.tasks_completed>0]];
      q('[data-builder-journey]').replaceChildren(...stages.map(([label,active])=>{const item=document.createElement('span');item.className='lab-journey-chip'+(active?' is-active':'');item.textContent=label;return item;}));

      const discoveryCurrentEl=q('[data-builder-discovery-current]');
      const discoveryForm=q('[data-builder-discovery]');
      if(discoveryCurrent){
        discoveryCurrentEl.textContent='Current decision: '+discoveryCurrent.customer_segment+' · assumption: '+discoveryCurrent.riskiest_assumption+' · success signal: '+discoveryCurrent.success_signal+'. Revision '+String(discovery.revision_count||1)+'.';
        discoveryForm.elements.customer_segment.value=discoveryCurrent.customer_segment;
        discoveryForm.elements.current_alternative.value=discoveryCurrent.current_alternative;
        discoveryForm.elements.riskiest_assumption.value=discoveryCurrent.riskiest_assumption;
        discoveryForm.elements.success_signal.value=discoveryCurrent.success_signal;
      } else {
        discoveryCurrentEl.textContent='No discovery brief yet. Start with who has the problem and what must be true before you build more.';
      }
      let discoveryRequestId=crypto.randomUUID();
      discoveryForm.oninput=()=>{discoveryRequestId=crypto.randomUUID();};
      discoveryForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        await api('/builder-lab/projects/'+encodeURIComponent(id)+'/discovery',{method:'POST',body:JSON.stringify({
          request_id:discoveryRequestId,
          customer_segment:discoveryForm.elements.customer_segment.value,
          current_alternative:discoveryForm.elements.current_alternative.value,
          riskiest_assumption:discoveryForm.elements.riskiest_assumption.value,
          success_signal:discoveryForm.elements.success_signal.value
        })});
        await open(id);
      });};

      q('[data-builder-validation-state]').textContent=validationSummary.message+' Next: '+validationSummary.next_action;
      const validationList=q('[data-builder-validation-list]');
      const validationRecords=Array.isArray(validation.records)?validation.records:[];
      for(const record of validationRecords){
        const item=document.createElement('article');item.className='builder-validation-record';
        const meta=document.createElement('strong');
        meta.textContent=record.method.replaceAll('_',' ')+' · '+record.participant_type.replaceAll('_',' ')+' · '+record.observed_on+' · '+record.outcome;
        const tested=document.createElement('small');
        tested.textContent='Tested assumption: '+(record.tested_assumption||'Historical assumption unavailable');
        const finding=document.createElement('p');finding.textContent=record.finding;
        item.append(meta,tested,finding);validationList.append(item);
      }
      if(!validationRecords.length)validationList.textContent='No validation evidence recorded yet.';
      const validationForm=q('[data-builder-validation]');
      let validationRequestId=crypto.randomUUID();
      validationForm.oninput=()=>{validationRequestId=crypto.randomUUID();};
      validationForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        await api('/builder-lab/projects/'+encodeURIComponent(id)+'/validation-records',{method:'POST',body:JSON.stringify({
          request_id:validationRequestId,
          method:validationForm.elements.method.value,
          participant_type:validationForm.elements.participant_type.value,
          observed_on:validationForm.elements.observed_on.value,
          finding:validationForm.elements.finding.value,
          outcome:validationForm.elements.outcome.value
        })});
        await open(id);
      });};

      const mvpState=q('[data-builder-mvp-state]');
      const mvpBadge=q('[data-builder-mvp-badge]');
      const mvpCurrent=q('[data-builder-mvp-current]');
      const mvpForm=q('[data-builder-mvp]');
      const mvpHistory=q('[data-builder-mvp-history]');
      const mvpStateLabels={
        discovery_required:'Discovery required',
        validation_required:'Validation required',
        brief_needed:'Brief needed',
        brief_current:'Current',
        brief_review_after_new_evidence:'New evidence',
        brief_stale_after_discovery_change:'Review needed'
      };
      mvpBadge.textContent=mvpStateLabels[mvp.state]||'Planning';
      mvpBadge.dataset.state=mvp.state;
      mvpState.textContent=mvp.message+' Next: '+mvp.next_action;
      mvpForm.hidden=!mvp.can_create;
      const renderBriefSummary=(host,brief,label)=>{
        if(!brief)return;
        const item=document.createElement('article');item.className='builder-mvp-history-item';
        const title=document.createElement('strong');title.textContent=label;
        const source=document.createElement('small');source.textContent='Based on assumption: '+(brief.source_assumption||'Historical assumption unavailable');
        const outcome=document.createElement('p');outcome.textContent='User outcome: '+brief.user_outcome;
        const scope=document.createElement('small');scope.textContent='Must-haves: '+(brief.must_haves||[]).join(' · ');
        item.append(title,source,outcome,scope);host.append(item);
      };
      const editableBrief=mvp.current||mvp.latest;
      if(mvp.current)renderBriefSummary(mvpCurrent,mvp.current,'Current MVP brief');
      else if(mvp.latest)renderBriefSummary(mvpCurrent,mvp.latest,'Latest historical MVP brief · review before reuse');
      else mvpCurrent.textContent='No MVP brief recorded yet.';
      if(editableBrief){
        mvpForm.elements.user_outcome.value=editableBrief.user_outcome||'';
        mvpForm.elements.value_proposition.value=editableBrief.value_proposition||'';
        mvpForm.elements.must_haves.value=(editableBrief.must_haves||[]).join('\n');
        mvpForm.elements.non_goals.value=(editableBrief.non_goals||[]).join('\n');
        mvpForm.elements.success_measure.value=editableBrief.success_measure||'';
        mvpForm.elements.constraints.value=(editableBrief.constraints||[]).join('\n');
      }
      const briefHistory=(Array.isArray(mvp.history)?mvp.history:[]).filter(
        brief=>!mvp.latest||mvp.current||brief.id!==mvp.latest.id
      );
      if(briefHistory.length){
        const heading=document.createElement('h5');heading.textContent='Earlier brief history';mvpHistory.append(heading);
        for(const brief of briefHistory)renderBriefSummary(mvpHistory,brief,'Historical MVP brief');
      }else{
        mvpHistory.textContent='No earlier MVP brief revisions.';
      }
      const splitBriefLines=value=>String(value||'').split('\n').map(item=>item.trim()).filter(Boolean);
      let mvpRequestId=crypto.randomUUID();
      mvpForm.oninput=()=>{mvpRequestId=crypto.randomUUID();};
      mvpForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        await api('/builder-lab/projects/'+encodeURIComponent(id)+'/mvp-briefs',{method:'POST',body:JSON.stringify({
          request_id:mvpRequestId,
          user_outcome:mvpForm.elements.user_outcome.value,
          value_proposition:mvpForm.elements.value_proposition.value,
          must_haves:splitBriefLines(mvpForm.elements.must_haves.value),
          non_goals:splitBriefLines(mvpForm.elements.non_goals.value),
          success_measure:mvpForm.elements.success_measure.value,
          constraints:splitBriefLines(mvpForm.elements.constraints.value)
        })});
        await open(id);
      });};

      const planningState=q('[data-builder-planning-state]');
      const planningBadge=q('[data-builder-planning-badge]');
      const planningLabels={
        planning_blocked_by_mvp:'MVP review required',
        planning_stale_after_mvp_change:'Planning stale',
        requirements_needed:'Requirements needed',
        architecture_needed:'Decision needed',
        planning_current:'Current'
      };
      planningBadge.textContent=planningLabels[planning.state]||'Planning';
      planningBadge.dataset.state=planning.state;
      planningState.textContent=planning.message+' Next: '+planning.next_action;

      const reqCurrent=q('[data-builder-requirement-current]');
      const reqHistory=q('[data-builder-requirement-history]');
      const reqForm=q('[data-builder-requirement]');
      const reqCancel=q('[data-builder-requirement-cancel]');
      for(const item of mvp.current?.must_haves||[]){
        reqForm.elements.source_must_have.add(new Option(item,item));
      }
      let requirementKey=null;
      const renderRequirement=(host,item,label,editable=false)=>{
        const card=document.createElement('article');card.className='builder-planning-card';
        const title=document.createElement('strong');title.textContent=label+' · '+item.requirement_key+' · '+item.priority;
        const source=document.createElement('small');source.textContent='MVP must-have: '+item.source_must_have;
        const name=document.createElement('p');name.textContent=item.title;
        const description=document.createElement('p');description.textContent=item.description;
        const criteria=document.createElement('ul');
        for(const value of item.acceptance_criteria||[]){const li=document.createElement('li');li.textContent=value;criteria.append(li);}
        card.append(title,source,name,description,criteria);
        if(editable){
          const revise=document.createElement('button');revise.type='button';revise.className='button button-secondary';revise.textContent='Revise requirement';
          revise.onclick=()=>{
            requirementKey=item.requirement_key;
            reqForm.elements.source_must_have.value=item.source_must_have;
            reqForm.elements.title.value=item.title;
            reqForm.elements.description.value=item.description;
            reqForm.elements.acceptance_criteria.value=(item.acceptance_criteria||[]).join('\n');
            reqForm.elements.priority.value=item.priority;
            reqCancel.hidden=false;
            reqForm.scrollIntoView({block:'nearest'});
          };
          card.append(revise);
        }
        host.append(card);
      };
      for(const item of currentRequirements)renderRequirement(reqCurrent,item,'Current requirement',planning.can_edit);
      if(!currentRequirements.length)reqCurrent.textContent='No current requirements yet.';
      const requirementHistory=planning.requirements?.history||[];
      if(requirementHistory.length){
        const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent='Earlier requirement revisions';details.append(summary);
        for(const item of requirementHistory)renderRequirement(details,item,'Historical requirement',planning.can_edit);reqHistory.append(details);
      }else reqHistory.textContent='No earlier requirement revisions.';
      reqForm.hidden=!planning.can_edit;
      reqCancel.onclick=()=>{requirementKey=null;reqForm.reset();reqCancel.hidden=true;};
      let requirementRequestId=crypto.randomUUID();
      reqForm.oninput=()=>{requirementRequestId=crypto.randomUUID();};
      reqForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        const body={
          request_id:requirementRequestId,
          source_must_have:reqForm.elements.source_must_have.value,
          title:reqForm.elements.title.value,
          description:reqForm.elements.description.value,
          acceptance_criteria:splitBriefLines(reqForm.elements.acceptance_criteria.value),
          priority:reqForm.elements.priority.value
        };
        const path=requirementKey
          ?'/builder-lab/projects/'+encodeURIComponent(id)+'/requirements/'+encodeURIComponent(requirementKey)+'/revisions'
          :'/builder-lab/projects/'+encodeURIComponent(id)+'/requirements';
        await api(path,{method:'POST',body:JSON.stringify(body)});
        await open(id);
      });};

      const decisionCurrent=q('[data-builder-decision-current]');
      const decisionHistory=q('[data-builder-decision-history]');
      const decisionForm=q('[data-builder-decision]');
      const decisionCancel=q('[data-builder-decision-cancel]');
      const requirementChecks=q('[data-builder-decision-requirements]');
      let decisionKey=null;
      const renderRequirementChecks=selected=>{
        requirementChecks.replaceChildren();
        const selectedSet=new Set(selected||[]);
        for(const item of currentRequirements){
          const label=document.createElement('label');label.className='builder-requirement-check';
          const check=document.createElement('input');check.type='checkbox';check.value=item.id;check.checked=selectedSet.has(item.id);
          label.append(check,document.createTextNode(' '+item.requirement_key+' · '+item.title));requirementChecks.append(label);
        }
        if(!currentRequirements.length)requirementChecks.textContent='Create a current requirement first.';
      };
      renderRequirementChecks([]);
      const renderDecision=(host,item,label,editable=false)=>{
        const card=document.createElement('article');card.className='builder-planning-card';
        const title=document.createElement('strong');title.textContent=label+' · '+item.decision_key+' · '+item.decision_type;
        const decision=document.createElement('p');decision.textContent=item.decision;
        const rationale=document.createElement('p');rationale.textContent='Rationale: '+item.rationale;
        const refs=document.createElement('small');refs.textContent='Requirements: '+(item.requirements||[]).map(value=>value.requirement_key).join(' · ');
        const tradeoffs=document.createElement('small');tradeoffs.textContent='Alternatives: '+(item.alternatives||[]).join(' · ')+' | Risks: '+(item.risks||[]).join(' · ');
        card.append(title,decision,rationale,refs,tradeoffs);
        if(editable){
          const revise=document.createElement('button');revise.type='button';revise.className='button button-secondary';revise.textContent='Revise decision';
          revise.onclick=()=>{
            decisionKey=item.decision_key;
            decisionForm.elements.decision_type.value=item.decision_type;
            decisionForm.elements.decision.value=item.decision;
            decisionForm.elements.rationale.value=item.rationale;
            decisionForm.elements.alternatives.value=(item.alternatives||[]).join('\n');
            decisionForm.elements.risks.value=(item.risks||[]).join('\n');
            renderRequirementChecks((item.requirements||[]).map(value=>value.id));
            decisionCancel.hidden=false;
            decisionForm.scrollIntoView({block:'nearest'});
          };
          card.append(revise);
        }
        host.append(card);
      };
      for(const item of currentDecisions)renderDecision(decisionCurrent,item,'Current decision',planning.can_edit);
      if(!currentDecisions.length)decisionCurrent.textContent='No current engineering decisions yet.';
      const decisionHistoryRows=planning.architecture_decisions?.history||[];
      if(decisionHistoryRows.length){
        const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent='Earlier decision revisions';details.append(summary);
        for(const item of decisionHistoryRows)renderDecision(details,item,'Historical decision',planning.can_edit&&currentRequirements.length>0);decisionHistory.append(details);
      }else decisionHistory.textContent='No earlier decision revisions.';
      decisionForm.hidden=!planning.can_edit||!currentRequirements.length;
      decisionCancel.onclick=()=>{decisionKey=null;decisionForm.reset();renderRequirementChecks([]);decisionCancel.hidden=true;};
      let decisionRequestId=crypto.randomUUID();
      decisionForm.oninput=()=>{decisionRequestId=crypto.randomUUID();};
      decisionForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        const requirement_revision_ids=[...requirementChecks.querySelectorAll('input:checked')].map(item=>item.value);
        const body={
          request_id:decisionRequestId,
          decision_type:decisionForm.elements.decision_type.value,
          decision:decisionForm.elements.decision.value,
          rationale:decisionForm.elements.rationale.value,
          alternatives:splitBriefLines(decisionForm.elements.alternatives.value),
          risks:splitBriefLines(decisionForm.elements.risks.value),
          requirement_revision_ids
        };
        const path=decisionKey
          ?'/builder-lab/projects/'+encodeURIComponent(id)+'/architecture-decisions/'+encodeURIComponent(decisionKey)+'/revisions'
          :'/builder-lab/projects/'+encodeURIComponent(id)+'/architecture-decisions';
        await api(path,{method:'POST',body:JSON.stringify(body)});
        await open(id);
      });};

      const engineeringEvidenceList=q('[data-builder-engineering-evidence-list]');
      for(const item of engineeringEvidenceItems){
        const card=document.createElement('article');card.className='builder-planning-card';
        const title=document.createElement('strong');title.textContent=item.artifact_type.replaceAll('_',' ')+' · '+item.title;
        const verification=document.createElement('small');verification.textContent='Verification: student-recorded · PlaceAI has not independently verified this external reference.';
        const summary=document.createElement('p');summary.textContent=item.summary;
        const trace=document.createElement('small');
        const traceParts=[];
        if(item.task_title)traceParts.push('Task: '+item.task_title);
        if(item.requirement_title)traceParts.push('Requirement: '+item.requirement_key+' · '+item.requirement_title);
        trace.textContent=traceParts.join(' | ');
        const link=document.createElement('a');link.href=item.reference_url;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Open HTTPS reference';
        card.append(title,verification,summary);
        if(traceParts.length)card.append(trace);
        card.append(link);engineeringEvidenceList.append(card);
      }
      if(!engineeringEvidenceItems.length)engineeringEvidenceList.textContent='No repository, test, deployment or documentation evidence recorded yet.';
      const engineeringEvidenceForm=q('[data-builder-engineering-evidence]');
      for(const task of project.tasks)engineeringEvidenceForm.elements.task_id.add(new Option(task.title,task.id));
      for(const item of currentRequirements)engineeringEvidenceForm.elements.requirement_revision_id.add(new Option(item.requirement_key+' · '+item.title,item.id));
      let engineeringEvidenceRequestId=crypto.randomUUID();
      engineeringEvidenceForm.oninput=()=>{engineeringEvidenceRequestId=crypto.randomUUID();};
      engineeringEvidenceForm.onsubmit=e=>{e.preventDefault();work(async()=>{
        await api('/builder-lab/projects/'+encodeURIComponent(id)+'/engineering-artifacts',{method:'POST',body:JSON.stringify({
          request_id:engineeringEvidenceRequestId,
          artifact_type:engineeringEvidenceForm.elements.artifact_type.value,
          title:engineeringEvidenceForm.elements.title.value,
          reference_url:engineeringEvidenceForm.elements.reference_url.value,
          summary:engineeringEvidenceForm.elements.summary.value,
          task_id:engineeringEvidenceForm.elements.task_id.value||null,
          requirement_revision_id:engineeringEvidenceForm.elements.requirement_revision_id.value||null
        })});
        await open(id);
      });};

      const form=q('[data-builder-task]');
      for(const lesson of lessons)form.elements.concept.add(new Option(lesson.title,lesson.id));
      for(const item of currentRequirements)form.elements.requirement_revision_id.add(new Option(item.requirement_key+' · '+item.title,item.id));
      const taskList=q('[data-task-list]');
      for(const task of project.tasks){
        const item=document.createElement('div');item.className='activity-item';const label=document.createElement('label');
        const check=document.createElement('input');check.type='checkbox';check.checked=task.completed;
        label.append(check,document.createTextNode(' '+task.title));item.append(label);
        check.onchange=()=>{const completed=check.checked;if(busy){check.checked=!completed;return;}check.disabled=true;work(async()=>{
          try{await api('/builder-lab/projects/'+encodeURIComponent(id)+'/tasks/'+encodeURIComponent(task.id),{method:'PATCH',body:JSON.stringify({completed})});await open(id);}
          catch(e){check.checked=!completed;throw e;}finally{check.disabled=false;}
        });};
        if(task.concept_id){
          const learn=document.createElement('button');learn.type='button';learn.className='button button-secondary';learn.textContent='Learn: '+task.concept_title;
          learn.onclick=()=>{state.labLessonId=task.concept_id;state.builderProjectId=id;navigate('coding-lab');};item.append(learn);
        }
        if(task.requirement_title){
          const trace=document.createElement('small');trace.className='builder-task-requirement';trace.textContent='Requirement: '+task.requirement_key+' · '+task.requirement_title;item.append(trace);
        }
        taskList.append(item);
      }
      if(!project.tasks.length)taskList.textContent='No tasks yet. Add your first milestone or engineering task.';
      let requestId=crypto.randomUUID();
      form.oninput=()=>{requestId=crypto.randomUUID();};
      form.onsubmit=e=>{e.preventDefault();work(async()=>{
        await api('/builder-lab/projects/'+encodeURIComponent(selected)+'/tasks',{method:'POST',body:JSON.stringify({request_id:requestId,title:form.elements.title.value,concept_id:form.elements.concept.value||null,requirement_revision_id:form.elements.requirement_revision_id.value||null})});
        await open(selected);
      });};
    }
    listProjects(data.items);
    const create=q('[data-builder-create]');let createId=crypto.randomUUID();
    create.oninput=()=>{createId=crypto.randomUUID();};
    create.onsubmit=e=>{e.preventDefault();work(async()=>{
      const project=await api('/builder-lab/projects',{method:'POST',body:JSON.stringify({request_id:createId,title:create.elements.title.value,problem:create.elements.problem.value})});
      create.reset();createId=crypto.randomUUID();listProjects((await api('/builder-lab/projects')).items);await open(project.id);
    });};
    if(state.builderProjectId&&data.items.some(p=>p.id===state.builderProjectId))await open(state.builderProjectId);
  }


  async function renderStudent(view) {
    if(view==='builder-lab'&&state.codingLabEnabled)return renderBuilderLab();
    if(view==='virtual-company'&&state.virtualCompanyEnabled)return renderVirtualCompany();
    if(view==='skill-passport'&&state.skillPassportEnabled)return renderSkillPassport();
    if (view === 'coding-lab' && state.codingLabEnabled) return renderCodingLab();
    const plugin = studentViewPlugins.get(view);
    if (plugin) {
      await plugin({ api, state, esc, toast, setPage, setContextAction, pageHead, emptyState, fmtDate, navigate });
      return;
    }
    if (view === 'billing') {
      setPage('Plan & billing','Independent student'); setContextAction();
      const access = state.studentAccess || await api('/billing/status');
      const plans = await api('/billing/plans');
      const trialHours = access.trial_remaining_seconds ? Math.ceil(access.trial_remaining_seconds / 3600) : 0;
      const plan = plans.plans?.[0];
      $('#app-content').innerHTML = `${pageHead('Independent student access','University-linked students are institution-sponsored. Independent students receive a 3-day preparation trial, then need a paid plan for premium preparation tools.')}
        <div class="metric-grid">
          <article class="metric-card"><small>Account type</small><strong>${access.student_kind === 'university' ? 'University' : 'Independent'}</strong><span>${access.student_kind === 'university' ? 'Institution-sponsored access' : 'Public opportunities only; no campus opportunities'}</span></article>
          <article class="metric-card"><small>Access</small><strong>${esc(access.access_mode.replaceAll('_',' '))}</strong><span>${access.access_mode === 'trial' ? `${trialHours} trial hours remaining` : access.premium_access ? 'Preparation tools unlocked' : 'Premium preparation tools locked'}</span></article>
          <article class="metric-card"><small>Plan</small><strong>${plan ? `₹${plan.price_inr}/month` : 'Sponsored'}</strong><span>${plan ? '3-day free trial for independent students' : 'No student payment required'}</span></article>
        </div>
        ${plan ? `<div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">PlaceAI Independent Student</span><span class="table-secondary">Public recruiter opportunities + premium preparation tools. Campus/university opportunities remain unavailable without a valid institution code.</span></div></div><div class="ai-box"><div class="ai-box-head"><span>PREMIUM PREPARATION</span></div><p>${plan.includes.map(esc).join(' · ')}</p></div><p class="form-intro">Online checkout is not available yet. Your current plan access remains unchanged; payment options will appear here when available.</p></div>` : ''}
      `;
      return;
    }
    if (['interviews','offers','readiness','documents','assistant','calendar','announcements','incidents','approvals'].includes(view)) return renderStudentEnterprise(view);
    if (view === 'dashboard') {
      setPage('Dashboard','Student workspace'); setContextAction();
      const [d, apps, jobs, actionData] = await Promise.all([api('/students/dashboard'), api('/students/applications'), api('/students/jobs'), api('/intelligence/student/actions')]);
      const recentApps = apps.slice(0,4);
      const completion = d.profile_completion || 0;
      const nextActions = actionData.actions || [];
      $('#app-content').innerHTML = `${pageHead('Your placement overview','Applications, preparation and your next steps in one place.')}
        ${nextActions.length ? `<section class="panel"><div class="panel-head"><div><h2>Your next steps</h2><p>Focus on what needs your attention.</p></div><button data-view="readiness">View readiness evidence</button></div><div class="activity-list">${nextActions.map((item,index)=>`<div class="activity-item"><span class="activity-icon">${String(index+1).padStart(2,'0')}</span><div><strong>${esc(item.title)}</strong><small>${esc(item.description)}${item.due_at ? ' · Due '+fmtDateTime(item.due_at) : ''}</small></div><div class="row-actions"><button class="row-button primary" data-view="${esc(item.view)}">Open</button></div></div>`).join('')}</div></section>` : ''}
        <div class="metric-grid"><article class="metric-card"><small>Profile completion</small><strong>${completion}%</strong><span class="${completion === 100 ? 'metric-good':''}">${completion === 100 ? 'Required profile items complete' : 'Complete the required items to unlock readiness'}</span></article><article class="metric-card"><small>Total applications</small><strong>${d.applications}</strong><span>${d.active_applications} currently active</span></article><article class="metric-card"><small>Mock interviews</small><strong>${d.interviews_completed}</strong><span>${d.average_interview_score ? d.average_interview_score+'% average score' : 'No scored interviews yet'}</span></article><article class="metric-card"><small>Open opportunities</small><strong>${jobs.length}</strong><span>${d.verified ? 'Institution verified profile' : 'Profile verification pending'}</span></article></div>
        <div class="dashboard-grid"><section class="panel"><div class="panel-head"><div><h2>Recent applications</h2><p>Latest movement in your job pipeline</p></div><button data-view="applications">View all</button></div>${recentApps.length ? `<div class="activity-list">${recentApps.map(a => `<div class="activity-item"><span class="activity-icon">${initials(a.company_name)}</span><div><strong>${esc(a.job_title)}</strong><small>${esc(a.company_name || 'Company')} · Applied ${fmtDate(a.applied_at)}</small></div>${statusBadge(a.status)}</div>`).join('')}</div>` : emptyState('AP','No applications yet','Browse opportunities and start building your placement pipeline.')}</section>
        <section class="panel"><div class="panel-head"><div><h2>Readiness evidence</h2><p>${completion === 100 ? "See the evidence behind your score." : "Finish your required profile items to unlock your score."}</p></div><button data-view="readiness">View readiness</button></div><div class="progress-stack"><div class="progress-item"><span>Profile completeness</span><b>${completion}%</b><div class="progress-bar"><i style="--p:${Math.max(2,completion)}%"></i></div></div><div class="progress-item"><span>Resume uploaded</span><b>${d.has_resume ? '100%' : '0%'}</b><div class="progress-bar"><i style="--p:${d.has_resume ? 100 : 2}%"></i></div></div><div class="progress-item"><span>Institution verification</span><b>${d.verified ? '100%' : 'Pending'}</b><div class="progress-bar"><i style="--p:${d.verified ? 100 : 25}%"></i></div></div></div></section></div>`;
    } else if (view === 'opportunities') {
      setPage('Opportunities','Student workspace');
      const [jobs,apps] = await Promise.all([api('/students/jobs'),api('/students/applications')]); state.appliedJobIds=new Set(apps.map(a=>a.job_id));
      $('#app-content').innerHTML = `${pageHead('Open opportunities','Public and institution-approved jobs available to your profile.')}
      <div class="data-panel opportunities-panel"><div class="data-toolbar opportunities-toolbar"><input id="job-search" class="search-box" type="search" autocomplete="off" aria-label="Search opportunities" placeholder="Search role, company, skill or location"><select id="job-type-filter" class="filter-select" aria-label="Filter opportunities by job type"><option value="">All job types</option><option>Full-time</option><option>Internship</option><option>Part-time</option></select><span class="spacer"></span><span id="job-result-count" class="table-secondary opportunity-count">${jobs.length} ${jobs.length===1?'opportunity':'opportunities'}</span></div><div class="table-wrap">${jobs.length ? `<table class="data-table opportunities-table"><colgroup><col class="col-role"><col class="col-company"><col class="col-skills"><col class="col-type"><col class="col-deadline"><col class="col-action"></colgroup><thead><tr><th>Role</th><th>Company</th><th>Skills</th><th>Type</th><th>Deadline</th><th class="action-heading">Action</th></tr></thead><tbody id="jobs-body">${jobs.map(jobRowStudent).join('')}</tbody></table>` : emptyState('JB','No open opportunities','Your institution or recruiters have not published matching jobs yet.','',2)}</div></div>`;
      state.lastJobs = jobs;
      $('#app-content').insertAdjacentHTML('beforeend',window.PlaceAIOpportunities?.demoCard() || '');
      if(state.opportunityFilters){ $('#job-search').value=state.opportunityFilters.search; $('#job-type-filter').value=state.opportunityFilters.type; filterStudentJobs(); }
    } else if (view === 'verified-jobs') {
      setPage('Verified external jobs','Student workspace'); setContextAction();
      const jobs=await api('/opportunity-intelligence/student');
      $('#app-content').innerHTML=`${pageHead('Verified external jobs','Fresh roles reviewed by PlaceAI and published by your placement office.')}
        <div class="note-box"><strong>Zero-fee safety rule</strong><p>Never pay registration, training, security-deposit or application fees. PlaceAI verification reduces risk but cannot guarantee an employer's future conduct; report anything suspicious immediately.</p></div>
        <div class="verified-opportunity-grid">${jobs.length?jobs.map(verifiedOpportunityCard).join(''):emptyState('VJ','No matching verified jobs','Your placement office has not published a fresh external opportunity matching your degree, branch and study year.')}</div>`;
    } else if (view === 'applications') {
      setPage('Applications','Student workspace');
      const apps = await api('/students/applications');
      $('#app-content').innerHTML = `${pageHead('Application pipeline','Track every application from submission through final outcome.')}${apps.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Role</th><th>Company</th><th>Applied</th><th>AI match</th><th>Status</th></tr></thead><tbody>${apps.map(a => `<tr><td><span class="table-primary">${esc(a.job_title)}</span><span class="table-secondary">${esc(a.job_type || '')}</span></td><td>${esc(a.company_name || '—')}</td><td>${fmtDate(a.applied_at)}</td><td>${a.ai_match_score != null ? `${Math.round(a.ai_match_score)} / 100` : 'Not scored'}</td><td>${statusBadge(a.status)}</td></tr>`).join('')}</tbody></table></div></div>` : emptyState('AP','No applications yet','Applications you submit will appear here with recruiter status updates.',`<button class="button button-primary" data-view="opportunities">Browse jobs</button>`)}`;
    } else if (view === 'drives') {
      setPage('Placement drives','Campus placements');
      const drives = await api('/students/drives');
      $('#app-content').innerHTML = `${pageHead('Campus placement drives','Institution-approved hiring events for your batch.')}${drives.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Drive</th><th>Company / role</th><th>Criteria</th><th>Event date</th><th>Status</th><th></th></tr></thead><tbody>${drives.map(d => `<tr><td><span class="table-primary">${esc(d.title)}</span><span class="table-secondary">Registration ${d.registration_deadline ? `until ${fmtDate(d.registration_deadline)}` : 'open'}</span></td><td>${esc(d.company_name || '—')}<span class="table-secondary">${esc(d.job_title || '')}</span></td><td>CGPA ${d.min_cgpa ?? 'Any'}<span class="table-secondary">${esc((d.allowed_branches || []).join(', ') || 'All branches')}</span></td><td>${fmtDate(d.event_date)}</td><td>${statusBadge(d.status)}</td><td><button class="row-button primary" data-action="check-eligibility" data-id="${d.id}">Check eligibility</button></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('DR','No open campus drives','Your placement office has not opened a placement drive right now.')}`;
    } else if (view === 'resume') {
      setPage('Resume & ATS match','Career intelligence'); setContextAction();
      await renderResumeWorkspace();
    } else if (view === 'profile') {
      setPage('Profile','Student account'); setContextAction();
      const p = await api('/students/profile'); state.profile = p;
      const defs = await api('/enterprise/custom-fields').catch(()=>[]);
      const customValues = p.id ? await api(`/enterprise/custom-fields/values/${p.id}`).catch(()=>({})) : {};
      state.customFieldDefs = defs;
      $('#app-content').innerHTML = `${pageHead('Student profile','Keep academic, contact and institution-specific information accurate for eligibility checks.')}
      <form id="student-profile-form" class="form-panel"><div class="profile-section-head"><div><h2>Identity & contact</h2><p>Complete your name, college, degree, branch, graduation year, CGPA, phone and skills, then upload a resume to unlock your readiness score.</p></div>${p.is_verified?statusBadge('approved'):statusBadge('pending')}</div><div class="profile-grid">${inputField('Full name','full_name',p.full_name)}${inputField('College','college',p.college)}${inputField('Degree / course','degree',p.degree)}${inputField('Current semester','current_semester',p.current_semester,'number','1','20','1')}${inputField('Enrollment number','enrollment_number',p.enrollment_number)}${inputField('Academic year','academic_year',p.academic_year)}${inputField('Branch','branch',p.branch)}${inputField('Graduation year','graduation_year',p.graduation_year,'number')}${inputField('CGPA','cgpa',p.cgpa,'number','0.0','10','0.01')}${inputField('10th percentage','tenth_percentage',p.tenth_percentage,'number','0','100','0.01')}${inputField('12th percentage','twelfth_percentage',p.twelfth_percentage,'number','0','100','0.01')}${inputField('Diploma percentage','diploma_percentage',p.diploma_percentage,'number','0','100','0.01')}${inputField('Active backlogs','active_backlogs',p.active_backlogs,'number','0','100','1')}${inputField('Historical backlogs','historical_backlogs',p.historical_backlogs,'number','0','100','1')}${inputField('Academic gap (months)','academic_gap_months',p.academic_gap_months,'number','0','240','1')}${inputField('Work authorization','work_authorization',p.work_authorization)}${inputField('Target role','target_role',p.target_role)}<label class="field-label full">Skills <span class="field-help">Comma separated</span><input class="field-input" name="skills" value="${esc((p.skills || []).join(', '))}"></label><label class="field-label full">Certifications <span class="field-help">Comma separated</span><input class="field-input" name="certifications" value="${esc((p.certifications || []).join(', '))}"></label><label class="field-label full">Desired roles<input class="field-input" name="desired_roles" value="${esc((p.desired_roles || []).join(', '))}"></label>${inputField('Phone','phone',p.phone)}${inputField('LinkedIn URL','linkedin_url',p.linkedin_url,'url')}${inputField('GitHub URL','github_url',p.github_url,'url')}${inputField('Portfolio URL','portfolio_url',p.portfolio_url,'url')}<label class="field-label full">Professional bio<textarea class="field-input" rows="4" name="bio">${esc(p.bio || '')}</textarea></label></div>${defs.length?`<div class="custom-profile-section"><div class="profile-section-head"><div><h2>Institution-specific information</h2><p>Fields configured by your placement office.</p></div></div><div class="profile-grid">${defs.filter(d=>d.entity_type==='student').map(d=>customFieldControl(d,customValues[d.field_key]||'')).join('')}</div></div>`:''}<div class="note-box"><strong>Institution-verified academic data</strong><p>Changes to degree, branch, graduation year, CGPA, school percentages, backlogs or academic gaps are submitted to your placement office for approval instead of silently replacing verified records.</p></div><div class="form-footer"><button class="button button-primary" type="submit">Save profile</button></div></form>`;
    }
  }

  function jobRowStudent(j) {
    const skillHtml=(j.required_skills||[]).length?tags(j.required_skills):'<span class="table-secondary">No skills specified</span>';
    return `<tr><td class="opportunity-role"><span class="table-primary">${esc(j.title)}</span><span class="table-secondary">${esc(j.location || 'Location flexible')}</span></td><td class="opportunity-company"><span class="table-primary normal-weight">${esc(j.company_name || '—')}</span>${j.target_organization_name ? `<span class="table-secondary">Campus · ${esc(j.target_organization_name)}</span>`:''}</td><td class="opportunity-skills">${skillHtml}</td><td class="opportunity-type">${esc(j.job_type || '—')}</td><td class="opportunity-deadline">${fmtDate(j.deadline)}</td><td class="opportunity-action"><div class="row-actions"><button class="row-button" type="button" data-action="view-job" data-id="${esc(j.id)}">View details</button>${state.appliedJobIds?.has(j.id)?`<button class="row-button" type="button" disabled>Applied</button>`:`<button class="row-button primary" data-action="apply-job" data-id="${j.id}">Apply</button>`}</div></td></tr>`;
  }

  function verifiedOpportunityCard(job){
    const apply=safeExternalWebUrl(job.apply_url);
    const match=job.match||{};
    return `<article class="panel verified-opportunity-card"><div class="verified-opportunity-top"><div><span class="section-kicker">${esc(job.verification_label||'PlaceAI reviewed')}</span><h2>${esc(job.title)}</h2><p class="table-primary normal-weight">${esc(job.company_name)}</p></div><span class="match-score">${Math.round(match.match_score||0)}% match</span></div><div class="opportunity-badges"><span>${esc(job.employment_type||'Opportunity')}</span><span>${esc(job.location||job.work_mode||'Location not stated')}</span><span>${Number(job.freshness_days||0)}d old</span></div><p>${esc(String(job.description||'').slice(0,280))}${String(job.description||'').length>280?'...':''}</p>${(match.matched_skills||[]).length?`<div>${tags(match.matched_skills)}</div>`:''}<dl class="opportunity-schedule"><div><dt>Evidence score</dt><dd>${job.verification_score}/100</dd></div><div><dt>Applicants</dt><dd>${job.applicant_count??'Not disclosed'}</dd></div></dl><p class="table-secondary">${esc(job.verification_disclaimer||'')}</p><div class="row-actions">${apply?`<a class="row-button primary" href="${esc(apply)}" target="_blank" rel="noopener noreferrer">Apply on verified source</a>`:'<button class="row-button" disabled>Application link unavailable</button>'}<button class="row-button danger" data-action="report-external-job" data-id="${esc(job.id)}">Report concern</button></div></article>`;
  }

  function filterStudentJobs(){
    if(!state.lastJobs || !$('#jobs-body')) return;
    const term=($('#job-search')?.value||'').trim().toLowerCase();
    const type=($('#job-type-filter')?.value||'').trim().toLowerCase();
    const filtered=state.lastJobs.filter(j=>{
      const haystack=[j.title,j.company_name,j.description,j.location,j.job_type,j.salary_range,j.experience_required,...(j.required_skills||[]),...(j.preferred_roles||[]),j.target_organization_name].filter(Boolean).join(' ').toLowerCase();
      return (!term || haystack.includes(term)) && (!type || String(j.job_type||'').toLowerCase()===type);
    });
    $('#jobs-body').innerHTML=filtered.length?filtered.map(jobRowStudent).join(''):`<tr><td colspan="6"><div class="table-empty-state"><strong>No matching opportunities</strong><span>Try a different search term or job type.</span></div></td></tr>`;
    const count=$('#job-result-count');
    if(count) count.textContent=`${filtered.length} ${filtered.length===1?'opportunity':'opportunities'}`;
  }

  async function renderRecruiter(view) {
    if (['pipeline','interviews','offers','verification','communications','assistant'].includes(view)) return renderRecruiterEnterprise(view);
    if (view === 'dashboard') {
      setPage('Dashboard','Recruiter workspace'); setContextAction('Post job','open-job-form');
      const [d,jobs] = await Promise.all([api('/recruiters/dashboard'),api('/jobs/my/listings')]);
      $('#app-content').innerHTML = `${pageHead('Hiring overview',d.verified ? 'Your recruiter account is verified and ready for controlled campus hiring.' : 'Your recruiter account is awaiting verification.','Post a job','open-job-form')}
      <div class="metric-grid"><article class="metric-card"><small>Active jobs</small><strong>${d.active_jobs}</strong><span>${jobs.length} total listings</span></article><article class="metric-card"><small>Applications</small><strong>${d.applications}</strong><span>Across your hiring pipeline</span></article><article class="metric-card"><small>Interview stage</small><strong>${d.interviews}</strong><span>${d.shortlisted} shortlisted</span></article><article class="metric-card"><small>Offers / hires</small><strong>${d.offers} / ${d.hired}</strong><span class="${d.hired ? 'metric-good':''}">Tracked final outcomes</span></article></div>
      <div class="dashboard-grid"><section class="panel"><div class="panel-head"><div><h2>Recent job listings</h2><p>Approval and application activity</p></div><button data-view="jobs">Manage jobs</button></div>${jobs.length ? `<div class="activity-list">${jobs.slice(0,5).map(j => `<div class="activity-item"><span class="activity-icon">${initials(j.company_name)}</span><div><strong>${esc(j.title)}</strong><small>${esc(j.company_name || '')} · ${j.application_count} applications</small></div>${statusBadge(j.approval_status)}</div>`).join('')}</div>` : emptyState('JB','No job listings','Create your first verified opportunity.')}</section><section class="panel"><div class="panel-head"><div><h2>Candidate access</h2><p>Relevant profiles for your hiring workflow</p></div></div><div class="ai-box"><div class="ai-box-head"><span>APPLICATION-BASED ACCESS</span></div><p>You can view only candidates who have applied to your jobs. This keeps student profiles private and your candidate list relevant.</p></div></section></div>`;
    } else if (view === 'jobs') {
      setPage('Jobs','Recruiter workspace'); setContextAction('Post job','open-job-form');
      const jobs = await api('/jobs/my/listings'); state.lastJobs = jobs;
      $('#app-content').innerHTML = `${pageHead('Job listings','Create public jobs or institution-targeted campus opportunities.','Post a job','open-job-form')}${jobs.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Role</th><th>Visibility</th><th>Approval</th><th>Applications</th><th>Deadline</th><th></th></tr></thead><tbody>${jobs.map(j => `<tr><td><span class="table-primary">${esc(j.title)}</span><span class="table-secondary">${esc(j.company_name || '')} · ${esc(j.location || '')}</span></td><td>${j.visibility === 'campus' ? `Campus<span class="table-secondary">${esc(j.target_organization_name || 'Target institution')}</span>` : 'Public'}</td><td>${statusBadge(j.approval_status)}</td><td>${j.application_count}</td><td>${fmtDate(j.deadline)}</td><td><div class="row-actions"><button class="row-button primary" data-action="view-applicants" data-id="${j.id}">Applicants</button><button class="row-button danger" data-action="delete-job" data-id="${j.id}">Delete</button></div></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('JB','No jobs yet','Post a public role or target a specific institution for campus hiring.',`<button class="button button-primary" data-action="open-job-form">Post first job</button>`)}`;
    } else if (view === 'candidates') {
      setPage('Candidates','Recruiter workspace'); setContextAction();
      const students = await api('/recruiters/students/search');
      $('#app-content').innerHTML = `${pageHead('Candidate pipeline','Only candidates available under your deployment privacy policy are shown.')}${students.length ? `<div class="data-panel"><div class="data-toolbar"><input id="candidate-search" class="search-box" placeholder="Filter by name, college or skill"><span class="spacer"></span><span class="table-secondary">${students.length} accessible candidates</span></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Candidate</th><th>Education</th><th>CGPA</th><th>Skills</th><th></th></tr></thead><tbody id="candidate-body">${students.map(candidateRow).join('')}</tbody></table></div></div>` : emptyState('CD','No candidates in your pipeline','Candidates appear after they apply to one of your jobs. This is an intentional privacy control.')}`; state.lastCandidates=students;
    } else if (view === 'analytics') {
      setPage('Analytics','Recruiter insights'); setContextAction();
      const [a,e] = await Promise.all([api('/recruiters/analytics'),api('/enterprise/analytics/recruiter')]);
      const skillRows = e.skill_availability || (a.top_skills || []).map(x=>({skill:x.skill,candidates:x.count,coverage:a.total_applications?Math.round(x.count/a.total_applications*100):0}));
      const campuses = e.campus_comparison || [];
      $('#app-content').innerHTML = `${pageHead('Recruiter analytics','Pipeline conversion, capability supply and authorized campus-level hiring intelligence.')}
      <div class="metric-grid">${enterpriseMetric('Applications',e.applications,'Across your active and historical roles')}${enterpriseMetric('Qualified signals',e.qualified_candidates,'AI score ≥ 70; human review required')}${enterpriseMetric('Interview conversion',`${e.interview_conversion}%`,`${e.interviews} scheduled interview records`)}${enterpriseMetric('Offer conversion',`${e.offer_conversion}%`,`${e.offers} formal offers recorded`)}</div>
      ${featurePanel('Applicant capability snapshot','Ranked skill availability across candidates already inside your authorized pipeline.',skillRows.length?`<div class="skill-intelligence-grid">${skillRows.slice(0,8).map((item,i)=>{const coverage=Math.min(100,Math.round(item.coverage||0));const blocks=Math.max(1,Math.ceil(coverage/20));return `<article class="skill-intel-card"><div class="skill-intel-rank">${String(i+1).padStart(2,'0')}</div><div class="skill-intel-body"><strong>${esc(item.skill)}</strong><span>${item.candidates} candidate${item.candidates===1?'':'s'} · ${coverage}% pipeline coverage</span><div class="signal-meter" aria-label="${coverage}% pipeline coverage">${[1,2,3,4,5].map(n=>`<i class="${n<=blocks?'on':''}"></i>`).join('')}</div></div><b>${coverage}%</b></article>`}).join('')}</div>`:emptyState('SK','Not enough data','Capability intelligence will appear after candidates enter your pipeline.'))}
      ${featurePanel('Pipeline distribution','Current movement across recruiter-controlled stages.',Object.keys(e.pipeline||{}).length?`<div class="pipeline-summary-grid">${Object.entries(e.pipeline).map(([stage,count])=>`<article><span>${esc(stage.replaceAll('-',' '))}</span><strong>${count}</strong></article>`).join('')}</div>`:emptyState('PL','No stage activity','Move candidates through a drive pipeline to populate conversion intelligence.'))}
      ${featurePanel('Campus comparison','Visible only for campuses represented in your authorized applicant pipeline.',campuses.length?`<div class="campus-comparison-grid">${campuses.map(c=>`<article><div><strong>${esc(c.campus)}</strong><span>${c.applications} applications</span></div><dl><div><dt>Interview conversion</dt><dd>${c.interview_conversion}%</dd></div><div><dt>Offer conversion</dt><dd>${c.offer_conversion}%</dd></div></dl></article>`).join('')}</div>`:emptyState('CP','Single-campus or no campus data','Cross-campus comparison appears only when your own applicant pipeline contains multiple authorized campuses.'))}`;
    } else if (view === 'profile') {
      setPage('Company profile','Recruiter account'); setContextAction();
      const [p,trust] = await Promise.all([api('/recruiters/profile'),api('/recruiters/company-trust')]);
      $('#app-content').innerHTML = `${pageHead('Recruiter profile','Maintain accurate company evidence and contact information for institution review.')}
      <div class="profile-trust-layout"><form id="recruiter-profile-form" class="form-panel"><div class="profile-grid">${inputField('Full name','full_name',p.full_name)}${inputField('Designation','designation',p.designation)}${inputField('Company name','company_name',p.company_name)}${inputField('Industry','industry',p.industry)}${inputField('Company website','company_website',p.company_website,'url')}${inputField('LinkedIn URL','linkedin_url',p.linkedin_url,'url')}${inputField('Phone','phone',p.phone)}<div class="field-label">Verification status<div>${p.is_verified ? statusBadge('approved') : statusBadge('pending')}</div></div></div><div class="form-footer"><button class="button button-primary">Save company profile</button></div></form>${trustCard(trust)}</div>`;
    }
  }


  function trustCard(trust, compact = false) {
    const safe = trust || {score:0,level:'high_risk',label:'Not reviewed',checks:[],disclaimer:''};
    return `<section class="trust-card ${compact ? 'compact' : ''}"><div class="trust-score-wrap"><div class="trust-score trust-${esc(safe.level)}"><strong>${safe.score}</strong><span>/100</span></div><div><small>COMPANY TRUST REVIEW</small><h3>${esc(safe.label)}</h3><p>Evidence-based screening for placement teams.</p></div></div><div class="trust-check-list">${(safe.checks||[]).map(c=>`<div class="trust-check"><span class="trust-state trust-state-${esc(c.status)}">${c.status==='verified'?'✓':c.status==='partial'?'~':'!'}</span><div><strong>${esc(c.label)}</strong><small>${esc(c.detail)}</small></div><b>${c.earned}/${c.weight}</b></div>`).join('')}</div><p class="trust-disclaimer">${esc(safe.disclaimer)}</p></section>`;
  }

  async function openCompanyTrustReview(recruiterId) {
    const path = state.me?.role === 'institution_admin' ? `/institutions/recruiters/${recruiterId}/trust-review` : '/recruiters/company-trust';
    const trust = await api(path);
    openModal(`<span class="section-kicker">Company due diligence</span><h2>Company trust review</h2><p class="form-intro">Use this as an evidence checklist before allowing a recruiter or job into a campus pipeline.</p>${trustCard(trust,true)}<button class="button button-primary button-full" data-action="close-generic-modal">Done</button>`);
  }

  function candidateRow(s){return `<tr><td><span class="table-primary">${esc(s.full_name || 'Unnamed candidate')}</span><span class="table-secondary">${esc(s.college || '—')}</span></td><td>${esc(s.degree || '—')}<span class="table-secondary">${esc(s.branch || '')} · ${s.graduation_year || '—'}</span></td><td>${s.cgpa ?? '—'}</td><td>${tags(s.skills)}</td><td><button class="row-button primary" data-action="view-candidate" data-id="${s.id}">Open profile</button></td></tr>`}

  async function renderInstitution(view) {
    if(view==='documents')return renderAcademicVault(true);
    if(view==='external-opportunities'){
      setPage('Verified opportunity pool','Institution workspace'); setContextAction();
      const rows=await api('/opportunity-intelligence/institution/pool');
      $('#app-content').innerHTML=`${pageHead('Verified opportunity pool','Review PlaceAI-approved external jobs before publishing them to eligible students.')}
        <div class="note-box"><strong>Institution publishing gate</strong><p>Only publish roles suitable for your programmes. Degree, branch and study-year targeting remains enforced before students can see a listing.</p></div>
        ${rows.length?`<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Role</th><th>Company</th><th>Freshness</th><th>Verification</th><th>Status</th><th></th></tr></thead><tbody>${rows.map(j=>`<tr><td><span class="table-primary">${esc(j.title)}</span><span class="table-secondary">${esc(j.employment_type||'')}</span></td><td>${esc(j.company_name)}<span class="table-secondary">${esc(j.location||j.work_mode||'')}</span></td><td>${j.freshness_days} days</td><td>${j.verification_score}/100<span class="table-secondary">Risk ${j.risk_score}/100</span></td><td>${statusBadge(j.institution_published?'published':'approved')}</td><td><button class="row-button ${j.institution_published?'danger':'primary'}" data-action="${j.institution_published?'unpublish-external-job':'publish-external-job'}" data-id="${esc(j.id)}">${j.institution_published?'Unpublish':'Publish'}</button></td></tr>`).join('')}</tbody></table></div></div>`:emptyState('VO','No approved external roles','PlaceAI Platform Admin has not approved any current external opportunities.')}`;
    } else if (view === 'institution-access-requests') {
      setPage('Access requests','Institution access'); setContextAction();
      const rows = await api('/institutions/access-requests');
      const manualStatuses = ['new', 'under_review', 'approved', 'rejected'];
      const statusControl = row => row.status === 'provisioned'
        ? `<span class="status-badge status-approved">provisioned</span><span class="table-secondary">Account already provisioned</span>`
        : `<select class="form-control" data-institution-access-status data-id="${esc(row.id)}" data-current-status="${esc(row.status)}" aria-label="Access request status for ${esc(row.full_name)}">${manualStatuses.map(status => `<option value="${status}" ${status === row.status ? 'selected' : ''}>${status.replaceAll('_',' ')}</option>`).join('')}</select>`;
      $('#app-content').innerHTML = `${pageHead('Recruiter access requests','Review recruiter workspace requests linked only to your institution. Platform and Institution Admin requests remain under Platform Admin control.')}${rows.length ? `<div class="data-panel"><div class="data-toolbar"><span class="table-secondary">${rows.length} institution-scoped request${rows.length === 1 ? '' : 's'}</span></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Requester</th><th>Organization</th><th>Context</th><th>Received</th><th>Status / action</th></tr></thead><tbody>${rows.map(row => `<tr><td><span class="table-primary">${esc(row.full_name)}</span><span class="table-secondary">${esc(row.work_email)}</span>${row.phone ? `<span class="table-secondary">${esc(row.phone)}</span>` : ''}</td><td>${esc(row.organization_name || '—')}</td><td>${esc(row.message || 'No access context provided.')}</td><td>${fmtDate(row.created_at)}</td><td>${statusControl(row)}</td></tr>`).join('')}</tbody></table></div></div>` : emptyState('AR','No recruiter access requests','Recruiter requests linked to this institution will appear here for placement-office review.')}`;
      return;
    }
    if (['attention','analytics2','approvals','verification','pipeline','interviews','offers','attendance','calendar','announcements','communications','policies','custom-fields','incidents','reports'].includes(view)) return renderInstitutionEnterprise(view);
    if (view === 'dashboard') {
      setPage('Overview','Placement command centre'); setContextAction('Add student','open-student-form');
      await api('/intelligence/institution/actions/sync',{method:'POST'});
      const [d,rescue] = await Promise.all([api('/institutions/dashboard'),api('/intelligence/institution/actions')]);
      $('#workspace-name').textContent = d.organization.name;
      $('#workspace-name').title = d.organization.name;
      $('#workspace-avatar').textContent = initials(d.organization.name);
      const rm=rescue.summary||{};
      $('#app-content').innerHTML = `${pageHead(`${d.organization.name} placement office`,'Your command centre starts with what needs action now, then the supporting placement metrics.','Add student','open-student-form')}
      <div class="metric-grid"><article class="metric-card"><small>Open rescue actions</small><strong>${rm.open_actions||0}</strong><span class="${rm.high_priority?'':'metric-good'}">${rm.high_priority||0} high priority</span></article><article class="metric-card"><small>Due within 24h</small><strong>${rm.due_within_24h||0}</strong><span>${rm.rescue_drives||0} drives need intervention</span></article><article class="metric-card"><small>Applications</small><strong>${d.total_applications}</strong><span>${d.offers} offers recorded</span></article><article class="metric-card"><small>Placement rate</small><strong>${d.placement_rate}%</strong><span class="${d.hires ? 'metric-good':''}">${d.hires} hires recorded</span></article></div>
      <div class="dashboard-grid"><section class="panel"><div class="panel-head"><div><h2>What needs attention today</h2><p>Objective placement exceptions detected from current workflow data.</p></div><button data-view="attention">Open Drive Rescue</button></div>${rescue.actions?.length?`<div class="activity-list">${rescue.actions.slice(0,6).map((x,index)=>`<div class="activity-item"><span class="activity-icon">${String(index+1).padStart(2,'0')}</span><div><strong>${esc(x.title)}</strong><small>${esc(x.student_name||'Student')} · ${esc(x.drive_title||x.description||'Placement action')}</small></div>${statusBadge(x.priority)}</div>`).join('')}</div>`:emptyState('OK','No rescue actions','No current placement exceptions require follow-up.')}</section><section class="panel"><div class="panel-head"><div><h2>Placement health</h2><p>Core institutional operating context</p></div><button data-view="analytics2">Open analytics</button></div><div class="progress-stack"><div class="progress-item"><span>Students verified</span><b>${d.verified_students}/${d.total_students}</b><div class="progress-bar"><i style="--p:${d.total_students?Math.max(2,Math.round(d.verified_students/d.total_students*100)):2}%"></i></div></div><div class="progress-item"><span>Open placement drives</span><b>${d.open_drives}</b></div><div class="progress-item"><span>Active campus jobs</span><b>${d.active_jobs}</b></div><div class="ai-box"><div class="ai-box-head"><span>INSTITUTION CODE</span><strong>${esc(d.organization.slug)}</strong></div><p>Student self-registration remains subject to placement-team verification.</p></div></div></section></div>`;
    } else if (view === 'students') {
      setPage('Students','Institution records'); setContextAction('Add student','open-student-form');
      const students = await api('/institutions/students'); state.lastStudents=students;
      $('#app-content').innerHTML = `${pageHead('Student records','Verify academic profiles used for campus eligibility.','Add student','open-student-form')}${students.length ? `<div class="data-panel"><div class="data-toolbar"><input id="institution-student-search" class="search-box" placeholder="Search name, branch, skill"><span class="spacer"></span><a class="row-button" href="/static/student-import-template.csv" download="placeai-student-import-template.csv">CSV template</a><label class="row-button primary">Import CSV<input id="student-csv-file" type="file" accept=".csv,text/csv" hidden></label><button class="row-button" data-action="export-students">Export CSV</button></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Student</th><th>Program</th><th>Batch</th><th>CGPA</th><th>Skills</th><th>Verified</th><th></th></tr></thead><tbody id="institution-student-body">${students.map(institutionStudentRow).join('')}</tbody></table></div></div>` : emptyState('ST','No student records','Add your first student or import a CSV batch using the provided template.',`<div class="row-actions"><button class="button button-primary" data-action="open-student-form">Add student</button><label class="button button-secondary">Import CSV<input id="student-csv-file" type="file" accept=".csv,text/csv" hidden></label></div>`)}`;
    } else if (view === 'recruiters') {
      setPage('Recruiters','Institution access'); setContextAction('Provision recruiter','open-recruiter-form');
      const recruiters = await api('/institutions/recruiters');
      $('#app-content').innerHTML = `${pageHead('Recruiter partners','Recruiters linked to campus opportunities for your institution.','Provision recruiter','open-recruiter-form')}${recruiters.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Recruiter</th><th>Company</th><th>Industry</th><th>Verification</th><th>Evidence</th></tr></thead><tbody>${recruiters.map(r => `<tr><td><span class="table-primary">${esc(r.full_name || 'Recruiter')}</span><span class="table-secondary">${esc(r.designation || '')}</span></td><td>${esc(r.company_name || '—')}</td><td>${esc(r.industry || '—')}</td><td>${r.is_verified ? statusBadge('approved') : statusBadge('pending')}</td><td><button class="row-button" data-action="company-trust-review" data-id="${r.id}">Trust review</button></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('RC','No campus recruiters yet','Provision a recruiter account, then they can publish a campus job targeted to your institution.')}`;
    } else if (view === 'jobs') {
      setPage('Campus jobs','Placement approvals'); setContextAction();
      const jobs = await api('/institutions/jobs'); state.lastInstitutionJobs=jobs;
      $('#app-content').innerHTML = `${pageHead('Campus job approvals','Review recruiter-created opportunities before they are exposed to students.')}${jobs.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Role</th><th>Company</th><th>Skills</th><th>Approval</th><th>Applications</th><th></th></tr></thead><tbody>${jobs.map(j => `<tr><td><span class="table-primary">${esc(j.title)}</span><span class="table-secondary">${esc(j.location || '')} · ${esc(j.job_type || '')}</span></td><td>${esc(j.company_name || '—')}</td><td>${tags(j.required_skills)}</td><td>${statusBadge(j.approval_status)}</td><td>${j.application_count}</td><td><div class="row-actions">${j.approval_status === 'pending' ? `<button class="row-button primary" data-action="approve-job" data-id="${j.id}">Approve</button><button class="row-button" data-action="reject-job" data-id="${j.id}">Reject</button>` : j.approval_status === 'approved' ? `<button class="row-button primary" data-action="open-drive-form" data-id="${j.id}">Create drive</button>`:''}</div></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('JB','No campus jobs awaiting your team','Campus jobs appear after a verified recruiter targets your institution code.')}`;
    } else if (view === 'drives') {
      setPage('Placement drives','Campus operations'); setContextAction();
      const drives = await api('/institutions/drives');
      $('#app-content').innerHTML = `${pageHead('Placement drives','Configure and monitor eligibility-controlled campus hiring events.')}${drives.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Drive</th><th>Company / role</th><th>Eligibility</th><th>Eligible students</th><th>Event</th><th>Status</th></tr></thead><tbody>${drives.map(d => `<tr><td><span class="table-primary">${esc(d.title)}</span><span class="table-secondary">Created ${fmtDate(d.created_at)}</span></td><td>${esc(d.company_name || '—')}<span class="table-secondary">${esc(d.job_title || '')}</span></td><td>CGPA ${d.min_cgpa ?? 'Any'}<span class="table-secondary">${esc((d.allowed_branches || []).join(', ') || 'All branches')} · ${esc((d.allowed_graduation_years || []).join(', ') || 'All batches')}</span></td><td>${d.eligible_students}</td><td>${fmtDate(d.event_date)}</td><td>${statusBadge(d.status)}</td></tr>`).join('')}</tbody></table></div></div>` : emptyState('DR','No placement drives','Approve a campus job first, then create a placement drive from that job.')}`;
    } else if (view === 'applications') {
      setPage('Applications','Institution outcomes'); setContextAction();
      const apps = await api('/institutions/applications');
      $('#app-content').innerHTML = `${pageHead('Campus application outcomes','Institution-level visibility into recruiter-managed application stages.')}${apps.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Student</th><th>Role</th><th>Company</th><th>Applied</th><th>AI match</th><th>Status</th></tr></thead><tbody>${apps.map(a => `<tr><td><span class="table-primary">${esc(a.student?.full_name || 'Student')}</span><span class="table-secondary">${esc(a.student?.college || '')}</span></td><td>${esc(a.job_title || '—')}</td><td>${esc(a.company_name || '—')}</td><td>${fmtDate(a.applied_at)}</td><td>${a.ai_match_score != null ? Math.round(a.ai_match_score) : '—'}</td><td>${statusBadge(a.status)}</td></tr>`).join('')}</tbody></table></div></div>` : emptyState('AP','No campus applications yet','Applications will populate after an approved drive opens and eligible students apply.')}`;
    } else if (view === 'audit') {
      setPage('Audit log','Governance'); setContextAction();
      const events = await api('/institutions/audit');
      $('#app-content').innerHTML = `${pageHead('Institution audit log','Recent security and placement workflow events scoped to this institution.')}${events.length ? `<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead><tbody>${events.map(ev => `<tr><td>${fmtDate(ev.created_at)}<span class="table-secondary">${new Date(ev.created_at).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'})}</span></td><td>${esc(ev.actor_email || 'System')}</td><td><span class="table-primary">${esc(ev.action.replaceAll('.',' › '))}</span></td><td>${esc(ev.entity_type || '—')}</td><td><span class="table-secondary">${esc(Object.entries(ev.metadata || {}).map(([k,v]) => `${k}: ${v}`).join(' · ') || '—')}</span></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('AU','No audit events yet','Critical placement and account actions will be recorded here.')}`;
    }
  }

  function institutionStudentRow(s){return `<tr><td><span class="table-primary">${esc(s.full_name || 'Unnamed student')}</span><span class="table-secondary">${esc(s.college || '')}</span></td><td>${esc(s.degree || '—')}<span class="table-secondary">${esc(s.branch || '')} · Semester ${s.current_semester||'not set'}</span></td><td>${s.graduation_year || '—'}</td><td>${s.cgpa ?? '—'}</td><td>${tags(s.skills)}</td><td>${s.is_verified ? statusBadge('approved') : statusBadge('pending')}</td><td><button class="row-button ${s.is_verified ? '' : 'primary'}" data-action="toggle-student-verify" data-id="${s.id}" data-value="${s.is_verified ? 'false':'true'}">${s.is_verified ? 'Unverify':'Verify'}</button></td></tr>`}


  function platformRegistrationDetailHtml(d) {
    const p=d.profile||{}, a=d.activity||{};
    const value=v=>v===null||v===undefined||v===''?'—':Array.isArray(v)?(v.length?v.map(esc).join(', '):'—'):typeof v==='boolean'?(v?'Yes':'No'):esc(v);
    const row=(label,v)=>`<tr><th>${esc(label)}</th><td>${value(v)}</td></tr>`;
    let profileRows='';
    if(p.profile_type==='student'){
      profileRows=[
        ['College',p.college],['Phone',p.phone],['Degree',p.degree],['Branch',p.branch],['Graduation year',p.graduation_year],['CGPA',p.cgpa],
        ['Skills',p.skills],['Desired roles',p.desired_roles],['Placement status',p.placement_status],['Placement opt-in',p.placement_opt_in],
        ['Profile verified',p.is_verified],['10th %',p.tenth_percentage],['12th %',p.twelfth_percentage],['Active backlogs',p.active_backlogs],
        ['Historical backlogs',p.historical_backlogs],['LinkedIn',p.linkedin_url],['GitHub',p.github_url],['Portfolio',p.portfolio_url]
      ].map(([k,v])=>row(k,v)).join('');
    }else if(p.profile_type==='recruiter'){
      profileRows=[
        ['Company',p.company_name],['Designation',p.designation],['Phone',p.phone],['Industry',p.industry],['Website',p.company_website],
        ['LinkedIn',p.linkedin_url],['Verified',p.is_verified],['Verification status',p.verification_status],
        ['Verification confidence',p.verification_confidence!=null?`${p.verification_confidence}%`:null],['Official email domain',p.official_email_domain]
      ].map(([k,v])=>row(k,v)).join('');
    }else{
      profileRows=[
        ['Institution',p.organization_name],['Institution code',p.organization_slug],['Domain',p.domain],['Website',p.website],
        ['City',p.city],['State',p.state],['Country',p.country],['Institution active',p.organization_active]
      ].map(([k,v])=>row(k,v)).join('');
    }
    const activityRows=[
      ['Active sessions',a.active_sessions],['Mock interview attempts',a.mock_interview_attempts],['Mock interviews evaluated',a.mock_interviews_evaluated],
      ['Last mock interview',a.last_mock_interview_at?fmtDateTime(a.last_mock_interview_at):null],['Last mock score',a.last_mock_score],
      ['Applications',a.applications],['Resume uploaded',a.resume_uploaded],['Resume AI parsed',a.resume_parsed],
      ['Resume uploaded at',a.resume_uploaded_at?fmtDateTime(a.resume_uploaded_at):null],['Jobs created',a.jobs_created]
    ].map(([k,v])=>row(k,v)).join('');
    return `<span class="section-kicker">Platform registration</span><h2>${esc(d.name||d.email)}</h2><p class="form-intro">${esc(d.role.replaceAll('_',' '))} · ${esc(d.email)}</p>
      <div class="data-panel"><div class="table-wrap"><table class="data-table"><tbody>
      ${row('Username',d.username)}${row('Organization / company',d.organization)}${row('Registered',fmtDateTime(d.registered_at))}
      ${row('Last login',d.last_login_at?fmtDateTime(d.last_login_at):'Never')}${row('Account active',d.is_active)}${row('Email verified',d.email_verified)}
      </tbody></table></div></div>
      <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Profile details</span><span class="table-secondary">Role-specific account information stored by PlaceAI.</span></div></div><div class="table-wrap"><table class="data-table"><tbody>${profileRows||row('Profile','No additional profile record')}</tbody></table></div></div>
      <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Activity</span><span class="table-secondary">Operational usage linked to this account.</span></div></div><div class="table-wrap"><table class="data-table"><tbody>${activityRows}</tbody></table></div></div>
      <div class="ai-box"><div class="ai-box-head"><span>SECURITY BOUNDARY</span></div><p>${esc(d.security_note||'Authentication secrets are not exposed.')}</p></div>`;
  }


  async function renderPlatform(view) {
    if(view==='opportunity-sources'){
      setPage('Source registry & intake','Platform control'); setContextAction();
      const sources=await api('/opportunity-intelligence/admin/sources');
      const approved=sources.filter(s=>s.permission_status==='approved');
      const active=approved.filter(s=>s.is_active);
      const sourceActions=s=>{
        const buttons=[];
        if(s.permission_status==='pending') buttons.push(`<button class="row-button primary" data-action="approve-opportunity-source" data-id="${esc(s.id)}">Approve</button>`);
        if(s.permission_status==='approved') buttons.push(`<button class="row-button" data-action="toggle-opportunity-source" data-id="${esc(s.id)}" data-value="${s.is_active?'false':'true'}">${s.is_active?'Pause':'Activate'}</button>`);
        if(s.permission_status!=='blocked') buttons.push(`<button class="row-button danger" data-action="block-opportunity-source" data-id="${esc(s.id)}">Block</button>`);
        return buttons.length?buttons.join(' '):'<span class="table-secondary">Blocked</span>';
      };
      const sourceOptions=active.map(s=>`<option value="${esc(s.id)}">${esc(s.name)} · ${esc(s.ingestion_mode.replaceAll('_',' '))}</option>`).join('');
      $('#app-content').innerHTML=`${pageHead('Source registry & intake','Onboard only sources PlaceAI is permitted to use, then submit fresh listings into the verification queue.')}
        <div class="metric-grid">
          <article class="metric-card"><small>Registered sources</small><strong>${sources.length}</strong><span>Governed external source records</span></article>
          <article class="metric-card"><small>Approved</small><strong>${approved.length}</strong><span>Permission reviewed</span></article>
          <article class="metric-card"><small>Active intake</small><strong>${active.length}</strong><span>Can submit listings now</span></article>
        </div>
        <div class="dashboard-grid opportunity-source-operations">
          <form id="opportunity-source-form" class="form-panel">
            <div class="panel-head"><div><h2>Add source</h2><p>New sources start pending and inactive until a Platform Admin approves them.</p></div></div>
            <div class="profile-grid">
              <label class="field-label full">Source name<input class="field-input" name="name" required maxlength="160" placeholder="Official careers feed or partner name"></label>
              <label class="field-label">Source type<select class="field-input" name="source_type" required><option value="employer">Employer</option><option value="government">Government</option><option value="partner">Partner</option><option value="institution">Institution</option><option value="social">Social / job board</option></select></label>
              <label class="field-label">Ingestion mode<select class="field-input" name="ingestion_mode" required><option value="manual">Human submitted</option><option value="approved_feed">Approved feed</option><option value="partner_api">Partner API</option><option value="rss">RSS / public feed</option></select></label>
              <label class="field-label full">Base URL<input class="field-input" name="base_url" type="url" required placeholder="https://careers.example.com"></label>
              <label class="field-label">Trust tier<input class="field-input" name="trust_tier" type="number" min="1" max="5" value="1" required></label>
            </div>
            <div class="note-box"><strong>Permission boundary</strong><p>Do not add password bots or scraping. LinkedIn, Naukri and other commercial/social sources require an approved partner/API route or human-submitted listing.</p></div>
            <div class="form-footer"><button class="button button-primary" type="submit">Register source</button></div>
          </form>
          <form id="opportunity-ingest-form" class="form-panel">
            <div class="panel-head"><div><h2>Submit listing for verification</h2><p>Listings never reach students directly. Automated checks run first, then Platform Admin review.</p></div></div>
            ${active.length?`<div class="profile-grid">
              <label class="field-label full">Approved active source<select class="field-input" name="source_id" required><option value="">Choose source</option>${sourceOptions}</select></label>
              <label class="field-label">Collection method<select class="field-input" name="collection_method" required><option value="human_submitted">Human submitted</option><option value="approved_feed">Approved feed</option><option value="partner_api">Partner API</option></select></label>
              <label class="field-label">External listing ID<input class="field-input" name="external_id" required maxlength="240"></label>
              <label class="field-label full">Canonical listing URL<input class="field-input" name="canonical_url" type="url" required></label>
              <label class="field-label full">Application URL<input class="field-input" name="apply_url" type="url" required></label>
              <label class="field-label">Company<input class="field-input" name="company_name" required maxlength="250"></label>
              <label class="field-label">Company domain<input class="field-input" name="company_domain" placeholder="company.example"></label>
              <label class="field-label full">Official company / careers URL<input class="field-input" name="official_company_url" type="url"></label>
              <label class="field-label full"><span><input name="official_careers_match" type="checkbox"> Official careers source independently confirmed</span></label>
              <label class="field-label full">Role title<input class="field-input" name="title" required maxlength="240"></label>
              <label class="field-label full">Description<textarea class="field-input" name="description" rows="5" required minlength="20" maxlength="30000"></textarea></label>
              <label class="field-label full">Requirements<textarea class="field-input" name="requirements" rows="3" maxlength="12000"></textarea></label>
              <label class="field-label">Location<input class="field-input" name="location" maxlength="240"></label>
              <label class="field-label">Work mode<input class="field-input" name="work_mode" placeholder="Remote / Hybrid / On-site"></label>
              <label class="field-label">Employment type<input class="field-input" name="employment_type" placeholder="Internship / Full-time"></label>
              <label class="field-label">Salary / stipend<input class="field-input" name="salary_range" maxlength="160"></label>
              <label class="field-label">Experience<input class="field-input" name="experience_required" maxlength="160"></label>
              <label class="field-label full">Required skills <span class="field-help">Comma separated</span><input class="field-input" name="required_skills" placeholder="Java, SQL, Git"></label>
              <label class="field-label">Eligible degrees <span class="field-help">Comma separated</span><input class="field-input" name="eligible_degrees" placeholder="B.Tech, B.E."></label>
              <label class="field-label">Eligible branches <span class="field-help">Comma separated</span><input class="field-input" name="eligible_branches" placeholder="Computer Science, IT"></label>
              <label class="field-label">Eligible study years <span class="field-help">1–5</span><input class="field-input" name="eligible_years" placeholder="3, 4"></label>
              <label class="field-label">Posted at<input class="field-input" name="posted_at" type="datetime-local" required></label>
              <label class="field-label">Expires at <span class="field-help">optional</span><input class="field-input" name="expires_at" type="datetime-local"></label>
              <label class="field-label">Applicant count <span class="field-help">optional</span><input class="field-input" name="applicant_count" type="number" min="0"></label>
            </div><div class="form-footer"><button class="button button-primary" type="submit">Run checks &amp; add to review queue</button></div>`:emptyState('SRC','Activate an approved source first','Register a source, approve its permission, then activate it before importing listings.')}
          </form>
        </div>
        <section class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Governed source registry</span><span class="table-secondary">Credentials are never stored here. Source state changes are audited.</span></div></div>
          <div class="table-wrap"><table class="data-table"><thead><tr><th>Source</th><th>Type / mode</th><th>Permission</th><th>Trust</th><th>Last intake</th><th>Actions</th></tr></thead><tbody>
          ${sources.length?sources.map(s=>`<tr><td><span class="table-primary">${esc(s.name)}</span><span class="table-secondary">${esc(s.base_url)}</span></td><td>${esc(s.source_type)}<span class="table-secondary">${esc(s.ingestion_mode.replaceAll('_',' '))}</span></td><td>${statusBadge(s.permission_status)}<span class="table-secondary">${s.is_active?'Active':'Paused'}</span></td><td>${s.trust_tier}/5</td><td>${s.last_synced_at?fmtDateTime(s.last_synced_at):'No listings yet'}</td><td><div class="row-actions">${sourceActions(s)}</div></td></tr>`).join(''):`<tr><td colspan="6">${emptyState('SRC','No sources registered','Add a governed source to start the verified-opportunity intake workflow.')}</td></tr>`}</tbody></table></div>
        </section>`;
    } else if(view==='opportunity-review'){
      setPage('Opportunity verification','Platform control'); setContextAction();
      const rows=await api('/opportunity-intelligence/admin/queue');
      $('#app-content').innerHTML=`${pageHead('Opportunity verification','Every external job is screened before institutions can publish it.')}
        <div class="metric-grid"><article class="metric-card"><small>Needs review</small><strong>${rows.filter(x=>x.review_status==='needs_review').length}</strong><span>Human decision required</span></article><article class="metric-card"><small>Auto rejected</small><strong>${rows.filter(x=>x.review_status==='auto_rejected').length}</strong><span>Hard safety rules blocked these</span></article><article class="metric-card"><small>Approved</small><strong>${rows.filter(x=>x.review_status==='approved').length}</strong><span>Available to institutions</span></article></div>
        ${rows.length?`<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Role / source</th><th>Company</th><th>Freshness</th><th>Risk</th><th>Review</th><th></th></tr></thead><tbody>${rows.map(j=>`<tr><td><span class="table-primary">${esc(j.title)}</span><span class="table-secondary">${esc(j.external_id)}</span></td><td>${esc(j.company_name)}<span class="table-secondary">${esc(j.company_domain||'Domain not confirmed')}</span></td><td>${j.freshness_days} days</td><td><strong>${j.risk_score}/100</strong><span class="table-secondary">Evidence ${j.verification_score}/100</span></td><td>${statusBadge(j.review_status)}</td><td><div class="row-actions">${j.review_status==='needs_review'?`<button class="row-button primary" data-action="approve-external-job" data-id="${esc(j.id)}">Approve</button><button class="row-button danger" data-action="reject-external-job" data-id="${esc(j.id)}">Reject</button>`:'<span class="table-secondary">Decision recorded</span>'}</div></td></tr>`).join('')}</tbody></table></div></div>`:emptyState('RV','Review queue is empty','No external opportunities have been ingested yet.')}`;
    } else if (view === 'dashboard') {
      setPage('Overview','Platform control'); setContextAction('Add institution','open-org-form');
      const o=await api('/platform/overview');
      $('#app-content').innerHTML = `${pageHead('Platform overview','Tenant and controlled-access operating metrics.','Add institution','open-org-form')}<div class="metric-grid"><article class="metric-card"><small>Institutions</small><strong>${o.organizations}</strong><span>Active platform tenants</span></article><article class="metric-card"><small>Students</small><strong>${o.students}</strong><span>Registered student users</span></article><article class="metric-card"><small>Recruiters</small><strong>${o.recruiters}</strong><span>Controlled recruiter accounts</span></article><article class="metric-card"><small>Active jobs</small><strong>${o.active_jobs}</strong><span>${o.applications} applications recorded</span></article><article class="metric-card"><small>Access requests</small><strong>${o.access_requests}</strong><span>Privileged workspace requests awaiting review</span></article></div>`;
    } else if (view === 'content-review') {
      setPage('Learning content review','Platform control'); setContextAction();
      const data=await api('/platform/learning-content-review');
      const typeLabel={notes:'Notes',course:'Course plan',lesson:'Video lesson'};
      $('#app-content').innerHTML=`${pageHead('Learning content review','Preview AI-generated notes and videos before they become available to students. Approved topics are reused for later requests.')}
        <div class="metric-grid"><article class="metric-card"><small>Awaiting review</small><strong>${data.pending_count||0}</strong><span>Generated items needing a human decision</span></article><article class="metric-card"><small>Generating videos</small><strong>${data.preparing_count||0}</strong><span>Not yet ready for a human check</span></article><article class="metric-card"><small>Total open</small><strong>${data.items.length}</strong><span>Includes requested changes</span></article></div>
        ${data.items.length?`<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Content</th><th>Type</th><th>Generation</th><th>Review</th><th>Updated</th><th>Actions</th></tr></thead><tbody>${data.items.map(item=>`<tr><td><span class="table-primary">${esc(item.title)}</span><span class="table-secondary">${esc(item.parent_title||item.id)}</span>${item.kind==='course'? `<span class="table-secondary">${item.checked_count||0} / ${item.planned_count||0} passed video checks${item.author_waiting_count?' · '+item.author_waiting_count+' waiting on AI capacity':''}</span>`:''}</td><td>${esc(typeLabel[item.kind]||item.kind)}</td><td>${statusBadge(item.kind==='course'?item.preparation_stage:item.generation_status)}</td><td>${statusBadge(item.editorial_status)}</td><td>${fmtDateTime(item.updated_at)}</td><td><div class="row-actions"><button class="row-button" data-action="preview-learning-content" data-kind="${item.kind}" data-id="${item.id}">${item.kind==='course'?(item.review_ready?'Review full course':'View preparation progress'):'Preview'}</button><button class="row-button primary" data-action="review-learning-content" data-kind="${item.kind}" data-id="${item.id}" data-value="approved" ${item.kind==='course'&&!item.review_ready?'disabled title="Videos and quality checks must finish before approval"':''}>${item.kind==='course'?'Approve full course':'Approve'}</button><button class="row-button" data-action="review-learning-content" data-kind="${item.kind}" data-id="${item.id}" data-value="changes_requested">Request changes</button></div></td></tr>`).join('')}</tbody></table></div></div>`:emptyState('OK','Review queue is clear','No generated learning content is waiting for a decision.')}`;
    } else if (view === 'recovery') {
      setPage('Processing recovery','Platform control'); setContextAction();
      const data=await api('/platform/processing-recovery');
      const sections=[['courses','Video courses'],['notes','Learning notebooks'],['assessments','Assessment analysis']];
      $('#app-content').innerHTML=pageHead('Processing recovery','Repair failed work without replacing submitted answers or passed lessons. Requests are audited and budgeted.')+sections.map(([kind,title])=>`<section class="panel"><div class="panel-head"><h2>${title}</h2></div>${data[kind].length?`<div class="activity-list">${data[kind].map(item=>`<div class="activity-item"><span class="activity-icon" aria-hidden="true">↻</span><div><strong>${esc(item.title||'Saved assessment')}</strong><small>Reference: ${esc(item.id)}</small><p>${kind==='courses'?`${item.failed} failed · ${item.unreviewed} awaiting review · ${item.missing} not scheduled`:esc(item.error_code||'Needs attention')}</p></div><div class="row-actions"><button type="button" class="row-button primary" data-action="recover-processing" data-id="${esc(item.id)}" data-kind="${kind}">Request repair</button></div></div>`).join('')}</div>`:emptyState('OK','No repairs needed','No failed work in this category.')}</section>`).join('');
    } else if (view === 'organizations') {
      setPage('Institutions','Platform control'); setContextAction('Add institution','open-org-form');
      const orgs=await api('/platform/organizations'); state.orgs=orgs;
      $('#app-content').innerHTML=`${pageHead('Institutions','Create and manage institution tenants.','Add institution','open-org-form')}${orgs.length?`<div class="data-panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Institution</th><th>Code</th><th>Location</th><th>Status</th><th></th></tr></thead><tbody>${orgs.map(o=>`<tr><td><span class="table-primary">${esc(o.name)}</span><span class="table-secondary">${esc(o.website||o.domain||'')}</span></td><td><span class="skill-tag">${esc(o.slug)}</span></td><td>${esc([o.city,o.state].filter(Boolean).join(', ')||'—')}</td><td>${o.is_active?statusBadge('approved'):statusBadge('rejected')}</td><td><button class="row-button primary" data-action="open-admin-form" data-id="${o.slug}">Create TPO admin</button></td></tr>`).join('')}</tbody></table></div></div>`:emptyState('IN','No institutions yet','Create the first institution tenant and provision its placement administrator.')}`;
    } else if (view === 'leads') {
      setPage('Access requests','Platform control'); setContextAction();
      const rows = await api('/platform/access-requests');
      const manualStatuses = ['new', 'under_review', 'approved', 'rejected'];
      const actionCell = row => {
        if (row.status === 'provisioned') {
          const resend = row.requested_role === 'recruiter'
            ? `<button class="row-button primary" data-action="platform-provision-recruiter" data-id="${esc(row.id)}" data-email="${esc(row.work_email)}" data-resend="true">Resend password setup link</button>`
            : '';
          return `<span class="status-badge status-approved">provisioned</span>${resend ? `<div class="row-actions access-action-row">${resend}</div>` : ''}`;
        }
        const select = `<select class="form-control" data-platform-access-status data-id="${esc(row.id)}" data-current-status="${esc(row.status)}" aria-label="Access request status for ${esc(row.full_name)}">${manualStatuses.map(status => `<option value="${status}" ${status === row.status ? 'selected' : ''}>${status.replaceAll('_',' ')}</option>`).join('')}</select>`;
        const provision = row.requested_role === 'recruiter' && row.status === 'approved'
          ? `<button class="row-button primary" data-action="platform-provision-recruiter" data-id="${esc(row.id)}" data-email="${esc(row.work_email)}">Provision recruiter</button>`
          : '';
        return `${select}${provision ? `<div class="row-actions access-action-row">${provision}</div>` : ''}`;
      };
      $('#app-content').innerHTML = `${pageHead('Access requests','Privileged workspace access requests stored in the production database.')}${rows.length ? `<div class="data-panel"><div class="data-toolbar"><span class="table-secondary">${rows.length} request${rows.length === 1 ? '' : 's'}</span></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Requester</th><th>Role</th><th>Organization</th><th>Context</th><th>Received</th><th>Status / action</th></tr></thead><tbody>${rows.map(r => `<tr><td><span class="table-primary">${esc(r.full_name)}</span><span class="table-secondary">${esc(r.work_email)}${r.phone ? ` · ${esc(r.phone)}` : ''}</span></td><td>${esc(r.requested_role.replaceAll('_',' '))}</td><td>${esc(r.organization_name || '—')}</td><td>${esc(r.message || 'No access context provided.')}</td><td>${fmtDate(r.created_at)}</td><td>${actionCell(r)}</td></tr>`).join('')}</tbody></table></div></div>` : emptyState('AR','No access requests','Privileged workspace requests will appear here when submitted.')}`;
    } else if (view === 'registrations') {
      setPage('Registrations','Platform control'); setContextAction();
      const role=state.platformRegistrationRole||'';
      const data=await api(`/platform/registrations?limit=200${role?`&role=${encodeURIComponent(role)}`:''}`);
      const s=data.summary||{};
      const roleOptions=[['','All roles'],['student','Students'],['recruiter','Recruiters'],['institution_admin','Institution admins'],['platform_admin','Platform admins']];
      $('#app-content').innerHTML=`${pageHead('Registrations & accounts','Platform-admin-only directory of registered PlaceAI accounts, login status and role-specific activity.')}
        <div class="metric-grid">
          <article class="metric-card"><small>All accounts</small><strong>${s.all_accounts||0}</strong><span>Registered PlaceAI users</span></article>
          <article class="metric-card"><small>Students</small><strong>${s.students||0}</strong><span>Student accounts</span></article>
          <article class="metric-card"><small>Recruiters</small><strong>${s.recruiters||0}</strong><span>Recruiter accounts</span></article>
          <article class="metric-card"><small>Institution admins</small><strong>${s.institution_admins||0}</strong><span>Placement-office administrators</span></article>
        </div>
        <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Registered users</span><span class="table-secondary">Showing ${data.items.length} of ${data.total} records. Passwords and authentication secrets are never exposed.</span></div><label class="table-secondary">Role <select class="form-control" id="platform-registration-role">${roleOptions.map(([v,l])=>`<option value="${v}" ${v===role?'selected':''}>${l}</option>`).join('')}</select></label></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Person / account</th><th>Role</th><th>Organization</th><th>Registered</th><th>Last login</th><th>Usage</th><th>Status</th><th></th></tr></thead><tbody>
        ${data.items.map(r=>{const a=r.activity||{};const usage=r.role==='student'?`${a.mock_interview_attempts||0} mock · ${a.applications||0} applications · ${a.resume_uploaded?'resume uploaded':'no resume'}`:r.role==='recruiter'?`${a.jobs_created||0} jobs · ${a.active_sessions||0} active sessions`:`${a.active_sessions||0} active sessions`;return `<tr><td><span class="table-primary">${esc(r.name||r.username||r.email)}</span><span class="table-secondary">${esc(r.email)} · @${esc(r.username)}</span></td><td>${esc(r.role.replaceAll('_',' '))}</td><td>${esc(r.organization||'—')}</td><td>${fmtDate(r.registered_at)}</td><td>${r.last_login_at?fmtDateTime(r.last_login_at):'Never'}</td><td>${esc(usage)}</td><td>${r.is_active?statusBadge('approved'):statusBadge('rejected')}</td><td><button class="row-button primary" data-action="view-platform-registration" data-id="${esc(r.id)}">View details</button></td></tr>`;}).join('')}
        </tbody></table></div></div>`;
    } else if (view === 'engagement') {
      setPage('Engagement','Platform control'); setContextAction();
      const days=Number(state.platformEngagementDays||30);
      const e=await api(`/platform/engagement?days=${days}`), s=e.summary||{};
      const periods=[7,30,90];
      $('#app-content').innerHTML=`${pageHead('Visitors & engagement','Privacy-safe first-party usage analytics for PlaceAI. No IP addresses, fingerprints, passwords or full referrer URLs are collected.')}
        <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Period</span><span class="table-secondary">Tracking started ${e.tracking_since?fmtDateTime(e.tracking_since):'with this release'}.</span></div><div>${periods.map(n=>`<button class="row-button ${days===n?'primary':''}" data-action="platform-engagement-period" data-id="${n}">${n} days</button>`).join(' ')}</div></div></div>
        <div class="metric-grid">
          <article class="metric-card"><small>Page views</small><strong>${s.page_views||0}</strong><span>Recorded page views</span></article>
          <article class="metric-card"><small>Unique visitors</small><strong>${s.unique_visitors||0}</strong><span>Anonymous random visitor IDs, hashed server-side</span></article>
          <article class="metric-card"><small>Signed-in users seen</small><strong>${s.signed_in_users_seen||0}</strong><span>Authenticated users with tracked views</span></article>
          <article class="metric-card"><small>New registrations</small><strong>${s.registrations||0}</strong><span>Accounts created in this period</span></article>
          <article class="metric-card"><small>Mock interviews</small><strong>${s.mock_interviews||0}</strong><span>Student practice sessions created</span></article>
          <article class="metric-card"><small>Applications</small><strong>${s.applications||0}</strong><span>Applications submitted</span></article>
        </div>
        <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Most visited pages</span><span class="table-secondary">${esc(e.note||'')}</span></div></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Page / workspace view</th><th>Views</th><th>Unique visitors</th></tr></thead><tbody>${e.top_pages.length?e.top_pages.map(x=>`<tr><td><span class="table-primary">${esc(x.path)}</span></td><td>${x.views}</td><td>${x.visitors}</td></tr>`).join(''):'<tr><td colspan="3">No page-view telemetry recorded yet.</td></tr>'}</tbody></table></div></div>
        <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Daily traffic</span><span class="table-secondary">Views and unique visitors by day.</span></div></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Date</th><th>Views</th><th>Visitors</th></tr></thead><tbody>${e.daily.length?e.daily.map(x=>`<tr><td>${esc(x.date)}</td><td>${x.views}</td><td>${x.visitors}</td></tr>`).join(''):'<tr><td colspan="3">No traffic recorded in this period.</td></tr>'}</tbody></table></div></div>
        <div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Active registered users</span><span class="table-secondary">Accounts whose latest successful login falls inside this period.</span></div></div><div class="table-wrap"><table class="data-table"><tbody><tr><th>Students</th><td>${s.students_active||0}</td><th>Recruiters</th><td>${s.recruiters_active||0}</td></tr><tr><th>Institution admins</th><td>${s.institution_admins_active||0}</td><th>Resumes uploaded</th><td>${s.resumes_uploaded||0}</td></tr></tbody></table></div></div>`;
    } else if (view === 'integrations') {
      setPage('Integrations','Platform control'); setContextAction();
      const [summary, reset] = await Promise.all([api('/platform/integrations/status'), api('/platform/integrations/password-reset-email')]);
      const resetLabel = String(reset.status || 'unknown').replaceAll('_',' ');
      const safeBool = value => value ? statusBadge('approved') : statusBadge('pending');
      $('#app-content').innerHTML = `${pageHead('Integrations','Production integration readiness and privacy-safe delivery telemetry.')}<div class="metric-grid"><article class="metric-card"><small>Database</small><strong>${summary.database ? 'Connected' : 'Not ready'}</strong><span>Persistent production data</span></article><article class="metric-card"><small>Brevo SMTP</small><strong>${summary.brevo_smtp ? 'Configured' : 'Not ready'}</strong><span>Transactional email transport</span></article><article class="metric-card"><small>Password reset email</small><strong>${esc(resetLabel)}</strong><span>${reset.successes_24h} successful / ${reset.failures_24h} failed in 24h</span></article><article class="metric-card"><small>Gemini</small><strong>${summary.gemini ? 'Configured' : 'Not configured'}</strong><span>AI provider readiness</span></article></div><div class="data-panel"><div class="data-toolbar"><div><span class="table-primary">Password recovery delivery health</span><span class="table-secondary">Aggregate operational telemetry only. Recipient addresses, reset tokens and SMTP secrets are never displayed or stored in this telemetry.</span></div></div><div class="table-wrap"><table class="data-table"><tbody><tr><th>SMTP transport</th><td>${safeBool(reset.smtp_transport_configured)}</td><th>TLS</th><td>${safeBool(reset.tls_enabled)}</td></tr><tr><th>SMTP authentication</th><td>${reset.smtp_authentication_enabled ? safeBool(reset.smtp_authentication_configured) : 'Not required by transport'}</td><th>HTTPS reset links</th><td>${safeBool(reset.base_url_https)}</td></tr><tr><th>Attempts (24h)</th><td>${reset.attempts_24h}</td><th>Not configured (24h)</th><td>${reset.not_configured_24h}</td></tr><tr><th>Last success</th><td>${reset.last_success_at ? fmtDate(reset.last_success_at) : 'None recorded'}</td><th>Last failure</th><td>${reset.last_failure_at ? fmtDate(reset.last_failure_at) : 'None recorded'}</td></tr></tbody></table></div></div>`;

    }
  }

  function inputField(label,name,value,type='text',min='',max='',step='') { return `<label class="field-label">${esc(label)}<input class="field-input" type="${type}" name="${name}" value="${esc(value ?? '')}" ${min!==''?`min="${min}"`:''} ${max!==''?`max="${max}"`:''} ${step!==''?`step="${step}"`:''}></label>`; }
  function customFieldControl(def,value=''){ const name=`custom__${def.field_key}`; const req=def.required?'required':''; if(def.field_type==='select') return `<label class="field-label">${esc(def.label)}${def.required?' *':''}<select class="field-input" name="${esc(name)}" ${req}><option value="">Select…</option>${(def.options||[]).map(x=>`<option value="${esc(x)}" ${String(value)===String(x)?'selected':''}>${esc(x)}</option>`).join('')}</select></label>`; if(def.field_type==='boolean') return `<label class="field-label custom-boolean"><span>${esc(def.label)}${def.required?' *':''}</span><select class="field-input" name="${esc(name)}" ${req}><option value="">Select…</option><option value="Yes" ${String(value).toLowerCase()==='yes'?'selected':''}>Yes</option><option value="No" ${String(value).toLowerCase()==='no'?'selected':''}>No</option></select></label>`; return `<label class="field-label">${esc(def.label)}${def.required?' *':''}<input class="field-input" type="${def.field_type==='number'?'number':'text'}" name="${esc(name)}" value="${esc(value ?? '')}" ${req}></label>`; }

  function openJobForm() {
    openModal(`<span class="section-kicker">Recruiter workflow</span><h2>Post a job</h2><p class="form-intro">Public jobs are immediately visible. Campus jobs require the target institution to approve them.</p><form id="job-form" class="form-stack"><label>Role title<input name="title" required minlength="3"></label><label>Job description<textarea name="description" rows="5" required minlength="20"></textarea></label><div class="form-two"><label>Location<input name="location"></label><label>Job type<select name="job_type"><option>Full-time</option><option>Internship</option><option>Part-time</option></select></label></div><div class="form-two"><label>Salary range<input name="salary_range" placeholder="e.g. ₹7–9 LPA"></label><label>Experience required<input name="experience_required" placeholder="e.g. Fresher / 0–1 years"></label></div><label>Required skills<input name="required_skills" placeholder="Python, SQL, FastAPI"></label><label>Preferred roles<input name="preferred_roles" placeholder="Backend Developer, Software Engineer"></label><div class="form-two"><label>Visibility<select name="visibility" id="job-visibility"><option value="public">Public</option><option value="campus">Campus only</option></select></label><label>Target institution code<input name="target_organization_slug" id="target-org" placeholder="Required for campus jobs"></label></div><label>Application deadline<input name="deadline" type="datetime-local"></label><button class="button button-primary button-full">Publish job</button></form>`);
  }

  function openStudentForm() { openModal(`<span class="section-kicker">Institution records</span><h2>Add student</h2><p class="form-intro">Create an institution-linked student account with a temporary password.</p><form id="institution-student-form" class="form-stack"><div class="form-two"><label>Full name<input name="full_name" required></label><label>Username<input name="username" required></label></div><label>Email<input name="email" type="email" required></label><label>Temporary password<input name="temporary_password" type="password" minlength="12" required></label><div class="form-two"><label>Degree<input name="degree"></label><label>Branch<input name="branch"></label></div><div class="form-two"><label>Graduation year<input name="graduation_year" type="number"></label><label>CGPA<input name="cgpa" type="number" min="0" max="10" step="0.01"></label></div><button class="button button-primary button-full">Create student account</button></form>`); }
  function openRecruiterForm() { openModal(`<span class="section-kicker">Controlled recruiter access</span><h2>Provision recruiter</h2><p class="form-intro">Recruiter accounts created by the placement office are verified immediately.</p><form id="institution-recruiter-form" class="form-stack"><div class="form-two"><label>Full name<input name="full_name"></label><label>Company<input name="company_name" required></label></div><div class="form-two"><label>Username<input name="username" required></label><label>Email<input name="email" type="email" required></label></div><label>Temporary password<input name="temporary_password" type="password" minlength="12" required></label><button class="button button-primary button-full">Provision verified recruiter</button></form>`); }
  function openDriveForm(jobId) { const job=(state.lastInstitutionJobs||[]).find(x=>x.id===jobId); openModal(`<span class="section-kicker">Placement operation</span><h2>Create placement drive</h2><p class="form-intro">${esc(job?.company_name||'Recruiter')} · ${esc(job?.title||'Campus job')}</p><form id="drive-form" class="form-stack enterprise-form"><input type="hidden" name="job_id" value="${jobId}"><label>Drive title<input name="title" required value="${esc(job?.company_name||'')} ${esc(job?.title||'')} Drive"></label><div class="form-two"><label>Minimum CGPA<input name="min_cgpa" type="number" min="0" max="10" step="0.01"></label><label>Status<select name="status"><option value="open">Open</option><option value="draft">Draft</option></select></label></div><div class="form-three"><label>10th minimum %<input name="min_tenth_percentage" type="number" min="0" max="100" step="0.01"></label><label>12th minimum %<input name="min_twelfth_percentage" type="number" min="0" max="100" step="0.01"></label><label>Diploma minimum %<input name="min_diploma_percentage" type="number" min="0" max="100" step="0.01"></label></div><div class="form-three"><label>Max active backlogs<input name="max_active_backlogs" type="number" min="0"></label><label>Max historical backlogs<input name="max_historical_backlogs" type="number" min="0"></label><label>Max academic gap (months)<input name="max_academic_gap_months" type="number" min="0"></label></div><label>Eligible graduation years<input name="allowed_graduation_years" placeholder="2026, 2027"></label><label>Eligible branches<input name="allowed_branches" placeholder="Computer Science, IT, ECE"></label><label>Required skills<input name="required_skills" placeholder="Python, SQL, Java"></label><label>Required certifications<input name="required_certifications" placeholder="AWS Cloud Practitioner, NPTEL Java"></label><label>Required documents<input name="required_documents" placeholder="resume, marksheet, transcript"></label><div class="form-two"><label>Work authorization requirement<input name="work_authorization_required" placeholder="e.g. India"></label><label class="check-label enterprise-checkbox"><input type="checkbox" name="allow_placed_students" checked> Allow already-placed students</label></div><div class="form-two"><label>Registration deadline<input name="registration_deadline" type="datetime-local"></label><label>Event date<input name="event_date" type="datetime-local"></label></div><label>Custom eligibility rules <span class="optional">JSON, optional</span><textarea name="custom_eligibility_rules" rows="3" placeholder='{"max_offers": 1}'></textarea></label><label>Notes<textarea name="notes" rows="3"></textarea></label><div class="note-box"><strong>Explainable eligibility</strong><p>Students will see exactly which rule they meet or fail. A standard 8-stage placement pipeline is created automatically.</p></div><button class="button button-primary button-full">Create placement drive</button></form>`); }
  function openOrgForm(){openModal(`<span class="section-kicker">Platform administration</span><h2>Create institution</h2><form id="org-form" class="form-stack"><label>Institution name<input name="name" required></label><label>Institution code / slug<input name="slug" required placeholder="e.g. campus-main"></label><div class="form-two"><label>City<input name="city"></label><label>State<input name="state"></label></div><label>Website<input name="website" type="url"></label><button class="button button-primary button-full">Create institution</button></form>`)}
  function openAdminForm(slug){openModal(`<span class="section-kicker">Platform administration</span><h2>Create TPO administrator</h2><p class="form-intro">Institution code: ${esc(slug)}</p><form id="admin-form" class="form-stack"><input type="hidden" name="organization_slug" value="${esc(slug)}"><div class="form-two"><label>Full name<input name="full_name"></label><label>Username<input name="username" required></label></div><label>Email<input name="email" type="email" required></label><label>Temporary password<input name="temporary_password" type="password" minlength="12" required></label><button class="button button-primary button-full">Create institution admin</button></form>`)}

  async function viewApplicants(jobId){ const apps=await api(`/jobs/${jobId}/applicants`); const job=(state.lastJobs||[]).find(x=>x.id===jobId); openModal(`<span class="section-kicker">Candidate pipeline</span><h2>${esc(job?.title||'Job applicants')}</h2><p class="form-intro">${apps.length} applicant${apps.length===1?'':'s'}. AI ranking is an optional review aid; final placement decisions remain human-controlled.</p>${apps.length?`<div class="candidate-pipeline-list">${apps.map(a=>`<article class="candidate-pipeline-card"><div class="candidate-identity"><span class="candidate-avatar">${initials(a.student?.full_name||'Student')}</span><div><strong>${esc(a.student?.full_name||'Student')}</strong><small>${esc((a.student?.skills||[]).slice(0,4).join(' · ')||'Skills not listed')}</small></div></div><div class="candidate-facts"><div><span>CGPA</span><strong>${a.student?.cgpa??'—'}</strong></div><div><span>AI match</span><strong>${a.ai_match_score!=null?Math.round(a.ai_match_score):'—'}</strong>${a.ai_match_reasoning?`<button class="reason-link" type="button" data-action="show-ai-reason" data-reason="${esc(a.ai_match_reasoning)}">View reasoning</button>`:''}</div><div><span>Current status</span>${statusBadge(a.status)}</div></div><div class="candidate-stage-action"><label>Move candidate<select class="filter-select application-status-select" data-job="${jobId}" data-id="${a.id}"><option value="">Select next status…</option><option>shortlisted</option><option>interview</option><option>offered</option><option>hired</option><option>rejected</option></select></label></div></article>`).join('')}</div><div class="form-footer candidate-pipeline-footer"><span>Ranking scores should be reviewed together with resume, eligibility and interview evidence.</span><button class="button button-secondary" data-action="rank-candidates" data-id="${jobId}">Run AI-assisted ranking</button></div>`:emptyState('AP','No applicants yet','Applications will appear here when students submit.')}`); }

  async function viewCandidate(id){ const s=await api(`/recruiters/students/${id}`); openModal(`<span class="section-kicker">Candidate profile</span><h2>${esc(s.full_name||'Candidate')}</h2><p class="form-intro">${esc(s.degree||'')} ${s.branch?`· ${esc(s.branch)}`:''} ${s.cgpa!=null?`· CGPA ${s.cgpa}`:''}</p><div class="ai-box"><div class="ai-box-head"><span>SKILLS</span>${s.is_verified?statusBadge('approved'):statusBadge('pending')}</div>${tags(s.skills)}</div>${s.ai_summary?`<div class="ai-box"><div class="ai-box-head"><span>AI-ASSISTED SUMMARY</span></div><p>${esc(s.ai_summary)}</p></div>`:''}<div class="form-footer"><button class="button button-secondary" data-action="download-candidate-resume" data-id="${id}">Open resume</button></div>`); }


  async function loadLearningVideoPreview(id, button) {
    const video=[...document.querySelectorAll('#generic-modal-content video[data-learning-video-preview]')]
      .find(element => element.dataset.learningVideoPreview === id);
    if (!video) return;
    if (button) button.disabled = true;
    try {
      // Native video tags cannot attach the platform admin Bearer token.
      // Fetch the authorized private media one bounded byte-range at a time.
      const pieces = [];
      const url = '/platform/learning-content-review/lesson/' + encodeURIComponent(id) + '/media';
      let offset=0, total=null;
      do {
        if (!video.isConnected || $('#generic-modal').classList.contains('hidden')) return;
        const response=await api(url,{headers:{Range:'bytes='+offset+'-'+(offset+1048575)}});
        if (response.status!==206) throw new Error('The server did not return seekable video media.');
        const match=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(response.headers.get('Content-Range')||'');
        if (!match || Number(match[1])!==offset) throw new Error('The video response has an invalid byte range.');
        const end=Number(match[2]), length=Number(match[3]);
        if (length<1 || length>12*1024*1024 || (total!==null && total!==length) || end<offset)
          throw new Error('The video exceeds preview limits or changed during transfer.');
        total=length;
        const part=await response.blob();
        if (part.size!==end-offset+1) throw new Error('The video transfer was incomplete.');
        pieces.push(part);
        offset=end+1;
      } while (offset<total);
      if (!video.isConnected || $('#generic-modal').classList.contains('hidden')) return;
      const objectUrl=URL.createObjectURL(new Blob(pieces,{type:'video/mp4'}));
      for (const other of document.querySelectorAll('#generic-modal-content video[data-learning-video-preview]')) {
        other.pause();
        other.removeAttribute('src');
        other.load();
      }
      releaseLearningVideoPreview();
      activeLearningVideoPreviewUrl=objectUrl;
      video.src=objectUrl;
      video.load();
      video.play().catch(()=>{}); // Autoplay policies may require pressing Play.
      if (button) button.textContent='Reload video';
    } catch (error) {
      toast('Video preview unavailable',error.message||'Try again after signing in.','error');
    } finally {
      if (button && button.isConnected) button.disabled=false;
    }
  }

  async function previewLearningContent(kind,id){
    const item=await api(`/platform/learning-content-review/${encodeURIComponent(kind)}/${encodeURIComponent(id)}`);
    const payload=kind==='notes'?{plan:item.plan,chapters:item.chapters,sources:item.sources}:kind==='course'?{plan:item.plan,sources:item.sources}:item.content;
    const media=kind==='lesson'&&item.media_available?`<video controls preload="none" data-learning-video-preview="${esc(id)}" aria-label="Preview lesson video" style="width:100%;border-radius:14px;background:#07111f"></video><button type="button" class="button button-secondary" data-action="load-learning-video-preview" data-id="${esc(id)}">Load and play video</button>`:'';
    const checkedCount=kind==='course'?item.lessons.filter(lesson=>lesson.generation_status==='ready'&&lesson.media_available&&['content_review','media_review','audiovisual_review'].every(key=>lesson.content?.[key]?.passed===true)).length:0;
    const canApprove=kind!=='course'||(item.planned_count>0&&item.lessons.length===item.planned_count&&checkedCount===item.planned_count);
    const lessons=kind==='course'?`<section class="course-review-package"><div class="panel-head"><div><h3>Complete course package</h3><p>${checkedCount} of ${item.planned_count||item.lessons.length} videos have passed all automated checks. ${canApprove?'Automatic review complete. Final human publication approval is required.':'Unfinished videos show whether authoring, provider quota, rendering or independent review is still pending.'} Review actual media before approval.</p></div></div>${item.lessons.map((lesson,index)=>{const checks=lesson.content||{};const passed=lesson.generation_status==='ready'&&['content_review','media_review','audiovisual_review'].every(key=>checks[key]?.passed===true);const qualityStage=passed?'Automated checks passed · Human approval needed':lesson.generation_status==='failed'?'Repair required':lesson.media_available?'Independent video review pending':checks.content_review?.passed?'Narration and rendering pending':lesson.generation_status==='retrying'?'Provider capacity / generation retry':'Generating lesson';return `<article class="course-review-lesson"><header><div><small>Lesson ${index+1}</small><h4>${esc(lesson.title)}</h4></div><span class="status-badge status-${passed?'approved':'pending'}">${esc(qualityStage)}</span></header>${lesson.media_available?`<video controls preload="none" data-learning-video-preview="${esc(lesson.id)}" aria-label="Preview ${esc(lesson.title)}"></video><button type="button" class="row-button" data-action="load-learning-video-preview" data-id="${esc(lesson.id)}">Load and play video</button>`:'<p>Video media is not ready.</p>'}<p>${esc(checks.objective||'Review the lesson script, media and automated reports.')}</p><div class="row-actions"><button class="row-button" data-action="regenerate-learning-video" data-id="${esc(lesson.id)}" data-title="${esc(lesson.title)}">Regenerate this video</button></div></article>`;}).join('')}</section>`:'';
    openModal(`<span class="section-kicker">Human publication review</span><h2>${esc(item.title)}</h2><p class="form-intro">${esc((item.parent_title?item.parent_title+' · ':'')+item.editorial_status.replaceAll('_',' '))}</p>${media}${lessons}<details class="ai-box"><summary>Generated plan and source record</summary><pre style="white-space:pre-wrap;max-height:48vh;overflow:auto">${esc(JSON.stringify(payload,null,2))}</pre></details><div class="form-footer"><button class="button button-secondary" data-action="close-generic-modal">Close</button><button class="button button-secondary" data-action="review-learning-content" data-kind="${kind}" data-id="${id}" data-value="changes_requested">Request changes</button><button class="button button-primary" data-action="review-learning-content" data-kind="${kind}" data-id="${id}" data-value="approved" ${!canApprove?'disabled title="All planned videos and independent checks must finish first"':''}>${kind==='course'?'Approve complete course':'Approve'}</button></div>`);
  }

  function setAccountDrawerOpen(open, restoreFocus = false) {
    const drawer = $('#account-drawer');
    const trigger = $('.account-trigger');
    if (!drawer || drawer.classList.contains('hidden') === !open) return;
    if (!open && restoreFocus) trigger?.focus();
    drawer.classList.toggle('hidden', !open);
    drawer.setAttribute('aria-hidden', String(!open));
    trigger?.setAttribute('aria-expanded', String(open));
  }

  document.addEventListener('click', async e => {
    const authOpen=e.target.closest('[data-open-auth]'); if(authOpen){showAuth(authOpen.dataset.openAuth);return;}
    const insideAccountMenu = e.target.closest('.account-menu');
    if (e.isTrusted && !insideAccountMenu) setAccountDrawerOpen(false);
    const view=e.target.closest('[data-view]'); if(view && state.me){
      if (insideAccountMenu) {
        if (!state.nav.some(([, id]) => id === view.dataset.view)) return;
        // A synthetic click restores the saved workspace view without dismissing the menu.
        if (e.isTrusted) setAccountDrawerOpen(false, true);
      }
      await navigate(view.dataset.view);
      if (window.matchMedia('(max-width: 760px)').matches) { $('.app-sidebar')?.classList.remove('open'); $('#sidebar-backdrop')?.classList.remove('open'); document.body.classList.remove('sidebar-open'); }
      return;
    }
    const action=e.target.closest('[data-action]');
    if(!action) return;
    const a=action.dataset.action,id=action.dataset.id;
    try{
      if(a==='close-auth')closeAuth();
      else if(a==='show-student-signup')showAuth('signup');
      else if(a==='show-login')showAuth('login');
      else if(a==='forgot-password')showAuth('reset');
      else if(a==='close-generic-modal')closeModal();
      else if(a==='toggle-password'){const input=action.parentElement.querySelector('input');input.type=input.type==='password'?'text':'password';action.textContent=input.type==='password'?'Show':'Hide';}
      else if(a==='toggle-sidebar'){const sidebar=$('.app-sidebar');const open=!sidebar.classList.contains('open');sidebar.classList.toggle('open',open);$('#sidebar-backdrop')?.classList.toggle('open',open);document.body.classList.toggle('sidebar-open',open);}
      else if(a==='toggle-account-drawer'){
        if (bootWorkspaceInFlight) await bootWorkspaceInFlight.catch(() => false);
        const drawer=$('#account-drawer');
        setAccountDrawerOpen(Boolean(drawer?.classList.contains('hidden')));
      }
      else if(a==='open-account-profile'){
        setAccountDrawerOpen(false, true);
        openModal(`<span class="section-kicker">Account profile</span><h2>${esc(state.me.username||state.me.email||'PlaceAI member')}</h2><div class="account-profile-summary"><p><strong>Email</strong><span>${esc(state.me.email||'Not available')}</span></p><p><strong>Workspace role</strong><span>${esc(state.me.role.replaceAll('_',' '))}</span></p></div><p class="form-intro">Workspace permissions are controlled by your approved role. Contact your administrator if these details need to change.</p>`);
      }
      else if(a==='logout'){await fetch('/auth/logout',{method:'POST',credentials:'include'});state.token='';location.href='/';}
      else if(a==='reload-view')navigate(state.view);
      else if(a==='open-notifications')navigate('notifications');
      else if(a==='open-job-form')openJobForm();
      else if(a==='open-student-form')openStudentForm();
      else if(a==='open-recruiter-form')openRecruiterForm();
      else if(a==='open-drive-form')openDriveForm(id);
      else if(a==='open-org-form')openOrgForm();
      else if(a==='open-admin-form')openAdminForm(id);
      else if(a==='view-platform-registration'){const d=await api(`/platform/registrations/${encodeURIComponent(id)}`);openModal(platformRegistrationDetailHtml(d));}
      else if(a==='preview-learning-content'){await previewLearningContent(action.dataset.kind,id);}
      else if(a==='load-learning-video-preview'){await loadLearningVideoPreview(id,action);}
      else if(a==='review-learning-content'){const decision=action.dataset.value;const notes=decision==='changes_requested'?window.prompt('Describe the exact changes required:',''):'';if(decision==='changes_requested'&&!notes?.trim())return;await api(`/platform/learning-content-review/${encodeURIComponent(action.dataset.kind)}/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({decision,notes:notes||''})});closeModal();toast(decision==='approved'?'Content approved':'Changes requested');await navigate('content-review');}
      else if(a==='regenerate-learning-video'){const notes=window.prompt(`What must be corrected in ${action.dataset.title||'this video'}?`,'');if(!notes?.trim())return;action.disabled=true;const result=await api(`/platform/learning-content-review/lesson/${encodeURIComponent(id)}/regenerate`,{method:'POST',body:JSON.stringify({notes})});closeModal();toast('Corrected regeneration queued',result.message);await navigate('content-review');}
      else if(a==='platform-engagement-period'){state.platformEngagementDays=Number(id)||30;await navigate('engagement');}
      else if(a==='platform-provision-recruiter'){
        const email=String(action.dataset.email||'').trim();
        const resend=action.dataset.resend==='true';
        const prompt=resend?`Send a new one-time password setup link to ${email}?`:`Provision this Recruiter account and send a one-time password setup link to ${email}?`;
        if(!window.confirm(prompt))return;
        action.disabled=true;
        const original=action.textContent;
        action.textContent=resend?'Sending setup link…':'Provisioning recruiter…';
        try{
          const result=await api(`/platform/access-requests/${encodeURIComponent(id)}/provision-recruiter`,{method:'POST'});
          toast(result.setup_email_sent?'Recruiter account ready':'Setup email not delivered',result.message||'Recruiter provisioning completed.',result.setup_email_sent?'success':'error');
          await navigate('leads');
        }catch(error){
          action.disabled=false;
          action.textContent=original;
          throw error;
        }
      }

      else if(a==='approve-opportunity-source'){
        await api(`/opportunity-intelligence/admin/sources/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({permission_status:'approved'})});
        toast('Source approved','The source can now be activated for intake.');await navigate('opportunity-sources');
      }
      else if(a==='toggle-opportunity-source'){
        const active=action.dataset.value==='true';
        await api(`/opportunity-intelligence/admin/sources/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({is_active:active})});
        toast(active?'Source activated':'Source paused',active?'Listings can now be submitted from this source.':'New intake from this source is paused.');await navigate('opportunity-sources');
      }
      else if(a==='block-opportunity-source'){
        if(!window.confirm('Block this source and stop new intake? Existing reviewed listings are not silently deleted.'))return;
        await api(`/opportunity-intelligence/admin/sources/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({permission_status:'blocked',is_active:false})});
        toast('Source blocked','New intake from this source is disabled.');await navigate('opportunity-sources');
      }
      else if(a==='approve-external-job'||a==='reject-external-job'){
        const decision=a==='approve-external-job'?'approved':'rejected';
        const note=window.prompt(`Review note for ${decision} decision (optional)`)||'';
        await api(`/opportunity-intelligence/admin/${encodeURIComponent(id)}/review`,{method:'PATCH',body:JSON.stringify({decision,note})});
        toast('Review saved',`Opportunity ${decision}.`);await navigate('opportunity-review');
      }
      else if(a==='publish-external-job'){
        await api(`/opportunity-intelligence/institution/${encodeURIComponent(id)}/publish`,{method:'POST',body:JSON.stringify({eligible_degrees:[],eligible_branches:[],eligible_years:[]})});
        toast('Opportunity published','Eligible students can now see this external job.');await navigate('external-opportunities');
      }
      else if(a==='unpublish-external-job'){
        await api(`/opportunity-intelligence/institution/${encodeURIComponent(id)}/publish`,{method:'DELETE'});
        toast('Opportunity unpublished','Students can no longer see this job.');await navigate('external-opportunities');
      }
      else if(a==='report-external-job'){
        const details=window.prompt('What looks unsafe or incorrect?')||'';if(!details)return;
        await api(`/opportunity-intelligence/student/${encodeURIComponent(id)}/report`,{method:'POST',body:JSON.stringify({reason:'other',details})});
        toast('Concern reported','PlaceAI will re-check this opportunity.');
      }
      else if(a==='view-applicants')await viewApplicants(id);
      else if(a==='view-candidate')await viewCandidate(id);
      else if(a==='view-job'||a==='preview-opportunity'){await window.PlaceAIOpportunities.open({api,state,esc,setPage,setContextAction,navigate},id,a==='preview-opportunity');}
      else if(a==='opportunity-list'){window.PlaceAIOpportunities?.cancel();await navigate('opportunities');const heading=$('#app-content h1');if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true});}}
      else if(a==='demo-opportunity-info'){openModal('<h2>Fictional demo application</h2><p>This preview demonstrates the opportunity layout. No application will be created or sent to an employer. You can explore interview practice from Mock interview coach.</p>');}
      else if(a==='apply-job'){openModal(`<span class="section-kicker">Application</span><h2>Submit application</h2><p class="form-intro">Add a concise cover note or submit without one.</p><form id="apply-form" class="form-stack"><input type="hidden" name="job_id" value="${id}"><label>Cover note <span class="optional">optional</span><textarea name="cover_note" rows="5" placeholder="Why are you interested in this role?"></textarea></label><button class="button button-primary button-full">Submit application</button></form>`);}
      else if(a==='recover-processing'){const button=action;button.disabled=true;try{const result=await api(`/platform/processing-recovery/${encodeURIComponent(button.dataset.kind)}/${encodeURIComponent(id)}/retry`,{method:'POST'});toast('Recovery requested',result.message);await navigate('recovery');}finally{if(button.isConnected)button.disabled=false;}}
      else if(a==='check-eligibility'){const r=await api(`/students/drives/${id}/eligibility`);openModal(`<span class="section-kicker">Eligibility check</span><h2>${r.eligible?'You are eligible':'Not currently eligible'}</h2><p class="form-intro">${r.eligible?'Your current academic profile satisfies this drive’s configured criteria.':'Your profile does not satisfy every configured criterion.'}</p>${r.reasons?.length?`<div class="ai-box"><div class="ai-box-head"><span>REASONS</span></div><p>${r.reasons.map(esc).join('<br>')}</p></div>`:''}<button class="button button-primary button-full" data-action="close-generic-modal">Done</button>`);}
      else if(a==='generate-summary'){await api('/ai/generate-summary',{method:'POST'});toast('Summary generated','AI output should be reviewed for accuracy.');navigate('resume');}
      else if(a==='delete-job'){if(confirm('Delete this job permanently?')){await api(`/jobs/${id}`,{method:'DELETE'});toast('Job deleted');navigate('jobs');}}
      else if(a==='approve-job'||a==='reject-job'){const val=a==='approve-job'?'approved':'rejected';await api(`/institutions/jobs/${id}/approval`,{method:'PATCH',body:JSON.stringify({approval_status:val})});toast(`Job ${val}`);navigate('jobs');}
      else if(a==='toggle-student-verify'){await api(`/institutions/students/${id}/verification`,{method:'PATCH',body:JSON.stringify({is_verified:action.dataset.value==='true'})});toast('Verification updated');navigate('students');}
      else if(a==='rank-candidates'){const result=await api(`/ai/rank-candidates/${id}`,{method:'POST'});toast('AI ranking complete',`${result.ranked_candidates?.length||0} applicants scored. Review AI reasoning before making any hiring decision.`);await viewApplicants(id);}
      else if(a==='company-trust-review'){await openCompanyTrustReview(id);}
      else if(a==='placement-action-start'){await api(`/intelligence/institution/actions/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({status:'in_progress'})});toast('Action assigned','You now own this placement follow-up.');navigate('attention');}
      else if(a==='placement-action-resolve'){const note=window.prompt('Resolution note (optional)')||'';await api(`/intelligence/institution/actions/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({status:'resolved',resolution_note:note})});toast('Action resolved','The resolution is now part of the placement action history.');navigate('attention');}
      else if(a==='show-ai-reason'){openModal(`<span class="section-kicker">AI match explanation</span><h2>Why this score?</h2><p class="form-intro">${esc(action.dataset.reason||'No reasoning is available yet.')}</p><div class="ai-box"><div class="ai-box-head"><span>HUMAN REVIEW REQUIRED</span></div><p>AI ranking is decision support only. Recruiters should review the candidate's actual resume, interview evidence and role requirements before making a hiring decision.</p></div><button class="button button-primary button-full" data-action="close-generic-modal">Done</button>`);}
      else if(a==='export-students'){const r=await fetch('/institutions/export/students.csv',{headers:{Authorization:`Bearer ${state.token}`}});if(!r.ok)throw new Error('Could not export student records');const blob=await r.blob();const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='placeai-students.csv';document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);}
      else if(a==='download-candidate-resume'){const r=await fetch(`/recruiters/students/${id}/resume`,{headers:{Authorization:`Bearer ${state.token}`}});if(!r.ok)throw new Error('Candidate resume is not available');const blob=await r.blob();const url=URL.createObjectURL(blob);window.open(url,'_blank','noopener');setTimeout(()=>URL.revokeObjectURL(url),60000);}
    }catch(err){toast('Action failed',err.message,'error');}
  });

  $('#context-action').addEventListener('click',()=>{if(!state.contextAction)return;document.querySelector(`[data-action="${state.contextAction}"]`)?.click() || ({'open-job-form':openJobForm,'open-student-form':openStudentForm,'open-recruiter-form':openRecruiterForm,'open-org-form':openOrgForm}[state.contextAction]?.());});

  document.addEventListener('change',async e=>{
    try{
      if(e.target.id==='job-type-filter'){filterStudentJobs();return;}
      if(e.target.matches?.('[data-platform-access-status]')){
        const select=e.target,previous=select.dataset.currentStatus||select.value,next=select.value,id=select.dataset.id;
        if(!id||next===previous)return;
        select.disabled=true;
        try{
          const result=await api(`/platform/access-requests/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({status:next,review_note:null})});
          select.dataset.currentStatus=result.status;
          select.value=result.status;
          toast('Access request updated',`Status changed to ${String(result.status).replaceAll('_',' ')}.`);
          await navigate('leads');
        }catch(error){
          select.value=previous;
          select.disabled=false;
          throw error;
        }
        return;
      }
      if(e.target.matches?.('[data-institution-access-status]')){
        const select=e.target,previous=select.dataset.currentStatus||select.value,next=select.value,id=select.dataset.id;
        if(!id||next===previous)return;
        select.disabled=true;
        try{
          const result=await api(`/institutions/access-requests/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify({status:next,review_note:null})});
          select.dataset.currentStatus=result.status;
          select.value=result.status;
          toast('Access request updated',`Status changed to ${String(result.status).replaceAll('_',' ')}.`);
          await navigate('institution-access-requests');
        }catch(error){
          select.value=previous;
          select.disabled=false;
          throw error;
        }
        return;
      }
      if(e.target.id==='platform-registration-role'){state.platformRegistrationRole=e.target.value||'';await navigate('registrations');return;}
      if(e.target.id==='student-csv-file'&&e.target.files[0]){const form=new FormData();form.append('file',e.target.files[0]);const result=await api('/institutions/import/students.csv',{method:'POST',body:form});toast('CSV import complete',`${result.created} created · ${result.failed} failed`);if(result.errors?.length){openModal(`<span class="section-kicker">CSV import report</span><h2>${result.created} students created</h2><p class="form-intro">${result.failed} rows could not be imported.</p><div class="ai-box"><div class="ai-box-head"><span>ROW ERRORS</span></div><p>${result.errors.map(x=>`Row ${x.row}: ${esc(x.error)}`).join('<br>')}</p></div><button class="button button-primary button-full" data-action="close-generic-modal">Done</button>`);}await navigate('students');}
      if(e.target.classList.contains('application-status-select')&&e.target.value){await api(`/jobs/${e.target.dataset.job}/applicants/${e.target.dataset.id}/status`,{method:'PATCH',body:JSON.stringify({status:e.target.value})});toast('Application stage updated');await viewApplicants(e.target.dataset.job);}
    }catch(err){toast('Update failed',err.message,'error');}
  });

  document.addEventListener('input',e=>{
    if(e.target.id==='job-search') filterStudentJobs();
    if(e.target.id==='candidate-search'&&state.lastCandidates){const term=e.target.value.toLowerCase();$('#candidate-body').innerHTML=state.lastCandidates.filter(s=>`${s.full_name||''} ${s.college||''} ${(s.skills||[]).join(' ')}`.toLowerCase().includes(term)).map(candidateRow).join('');}
    if(e.target.id==='institution-student-search'&&state.lastStudents){const term=e.target.value.toLowerCase();$('#institution-student-body').innerHTML=state.lastStudents.filter(s=>`${s.full_name||''} ${s.branch||''} ${(s.skills||[]).join(' ')}`.toLowerCase().includes(term)).map(institutionStudentRow).join('');}
  });

  document.addEventListener('submit',async e=>{
    const f=e.target; e.preventDefault(); const fd=new FormData(f); const obj=Object.fromEntries(fd.entries());
    try{

      if(f.id==='opportunity-source-form'){
        const payload={name:String(obj.name||'').trim(),source_type:obj.source_type,base_url:obj.base_url,ingestion_mode:obj.ingestion_mode,permission_status:'pending',trust_tier:Number(obj.trust_tier||1),is_active:false};
        await api('/opportunity-intelligence/admin/sources',{method:'POST',body:JSON.stringify(payload)});
        toast('Source registered','Approve and activate it before importing listings.');await navigate('opportunity-sources');
      }
      else if(f.id==='opportunity-ingest-form'){
        const list=v=>String(v||'').split(',').map(x=>x.trim()).filter(Boolean);
        const years=list(obj.eligible_years).map(Number).filter(x=>Number.isInteger(x)&&x>=1&&x<=5);
        const applicantCount=String(obj.applicant_count||'').trim()===''?null:Number(obj.applicant_count);
        const payload={
          source_id:obj.source_id,external_id:String(obj.external_id||'').trim(),canonical_url:obj.canonical_url,apply_url:obj.apply_url,
          company_name:String(obj.company_name||'').trim(),company_domain:String(obj.company_domain||'').trim()||null,
          official_company_url:String(obj.official_company_url||'').trim()||null,official_careers_match:fd.has('official_careers_match'),
          collection_method:obj.collection_method,title:String(obj.title||'').trim(),description:String(obj.description||'').trim(),
          requirements:String(obj.requirements||'').trim(),apply_instructions:'Apply only through the verified application URL.',
          location:String(obj.location||'').trim()||null,work_mode:String(obj.work_mode||'').trim()||null,
          employment_type:String(obj.employment_type||'').trim()||null,salary_range:String(obj.salary_range||'').trim()||null,
          experience_required:String(obj.experience_required||'').trim()||null,required_skills:list(obj.required_skills),
          eligible_degrees:list(obj.eligible_degrees),eligible_branches:list(obj.eligible_branches),eligible_years:years,
          applicant_count:Number.isFinite(applicantCount)?applicantCount:null,posted_at:new Date(obj.posted_at).toISOString(),
          expires_at:obj.expires_at?new Date(obj.expires_at).toISOString():null,source_status:'open',evidence:{submitted_via:'platform_admin_ui'}
        };
        const result=await api('/opportunity-intelligence/admin/ingest',{method:'POST',body:JSON.stringify(payload)});
        toast(result.review_status==='auto_rejected'?'Listing blocked by safety checks':'Listing added to review queue',result.review_status==='auto_rejected'?'Review the risk flags before attempting any correction.':'A Platform Admin review decision is still required.',result.review_status==='auto_rejected'?'error':'success');
        await navigate('opportunity-review');
      }
      else if(f.id==='login-form'){const data=await api('/auth/login-json',{method:'POST',body:JSON.stringify({email:obj.email,password:obj.password})},false);state.token=data.access_token;closeAuth();await bootWorkspace();toast('Signed in');}
      else if(f.id==='signup-form'){const data={username:obj.username,email:obj.email,password:obj.password,role:'student',organization_slug:obj.organization_slug||null};const registration=await api('/auth/signup',{method:'POST',body:JSON.stringify(data)},false);if(registration.verification_required){f.reset();window.PlaceAIVerification.showPending(obj.email,registration.message);return;}const login=await api('/auth/login-json',{method:'POST',body:JSON.stringify({email:obj.email,password:obj.password})},false);state.token=login.access_token;closeAuth();await bootWorkspace();if(obj.full_name)await api('/students/profile',{method:'PUT',body:JSON.stringify({full_name:obj.full_name})});toast('Student account created');}
      else if(f.id==='forgot-form'){await api('/auth/forgot-password',{method:'POST',body:JSON.stringify({email:obj.email})},false);toast('Request accepted','If the account exists, reset instructions will be sent.');showAuth('login');}
      else if(f.id==='student-profile-form'){const num=(v)=>v!==''&&v!=null?Number(v):null;const customValues={};for(const [k,v] of Object.entries(obj)){if(k.startsWith('custom__')){customValues[k.slice(8)]=String(v??'');delete obj[k];}}const data={...obj,skills:String(obj.skills||'').split(',').map(x=>x.trim()).filter(Boolean),certifications:String(obj.certifications||'').split(',').map(x=>x.trim()).filter(Boolean),desired_roles:String(obj.desired_roles||'').split(',').map(x=>x.trim()).filter(Boolean),graduation_year:num(obj.graduation_year),current_semester:num(obj.current_semester),cgpa:num(obj.cgpa),tenth_percentage:num(obj.tenth_percentage),twelfth_percentage:num(obj.twelfth_percentage),diploma_percentage:num(obj.diploma_percentage),active_backlogs:num(obj.active_backlogs),historical_backlogs:num(obj.historical_backlogs),academic_gap_months:num(obj.academic_gap_months)};await api('/students/profile',{method:'PUT',body:JSON.stringify(data)});if(state.profile?.id&&Object.keys(customValues).length)await api(`/enterprise/custom-fields/values/${state.profile.id}`,{method:'PUT',body:JSON.stringify({values:customValues})});toast('Profile saved','Verified academic changes may appear under Profile approvals until your placement office reviews them.');navigate('profile');}
      else if(f.id==='recruiter-profile-form'){await api('/recruiters/profile',{method:'PUT',body:JSON.stringify(obj)});toast('Company profile saved');navigate('profile');}
      else if(f.id==='job-form'){const data={...obj,required_skills:obj.required_skills.split(',').map(x=>x.trim()).filter(Boolean),preferred_roles:obj.preferred_roles.split(',').map(x=>x.trim()).filter(Boolean),deadline:obj.deadline?new Date(obj.deadline).toISOString():null,target_organization_slug:obj.visibility==='campus'?(obj.target_organization_slug||null):null};await api('/jobs',{method:'POST',body:JSON.stringify(data)});closeModal();toast(data.visibility==='campus'?'Campus job submitted':'Job published',data.visibility==='campus'?'The institution must approve it before students can access it.':'The job is live.');navigate('jobs');}
      else if(f.id==='institution-student-form'){const data={...obj,graduation_year:obj.graduation_year?Number(obj.graduation_year):null,cgpa:obj.cgpa?Number(obj.cgpa):null};await api('/institutions/students',{method:'POST',body:JSON.stringify(data)});closeModal();toast('Student account created');navigate('students');}
      else if(f.id==='institution-recruiter-form'){await api('/institutions/recruiters',{method:'POST',body:JSON.stringify(obj)});closeModal();toast('Verified recruiter provisioned');navigate('recruiters');}
      else if(f.id==='drive-form'){const n=v=>v!==''&&v!=null?Number(v):null;let custom={};if(String(obj.custom_eligibility_rules||'').trim()){try{custom=JSON.parse(obj.custom_eligibility_rules)}catch(_){throw new Error('Custom eligibility rules must be valid JSON.')}}const data={...obj,min_cgpa:n(obj.min_cgpa),min_tenth_percentage:n(obj.min_tenth_percentage),min_twelfth_percentage:n(obj.min_twelfth_percentage),min_diploma_percentage:n(obj.min_diploma_percentage),max_active_backlogs:n(obj.max_active_backlogs),max_historical_backlogs:n(obj.max_historical_backlogs),max_academic_gap_months:n(obj.max_academic_gap_months),allow_placed_students:fd.has('allow_placed_students'),allowed_graduation_years:String(obj.allowed_graduation_years||'').split(',').map(x=>Number(x.trim())).filter(Boolean),allowed_branches:String(obj.allowed_branches||'').split(',').map(x=>x.trim()).filter(Boolean),required_skills:String(obj.required_skills||'').split(',').map(x=>x.trim()).filter(Boolean),required_certifications:String(obj.required_certifications||'').split(',').map(x=>x.trim()).filter(Boolean),required_documents:String(obj.required_documents||'').split(',').map(x=>x.trim()).filter(Boolean),custom_eligibility_rules:custom,registration_deadline:obj.registration_deadline?new Date(obj.registration_deadline).toISOString():null,event_date:obj.event_date?new Date(obj.event_date).toISOString():null};await api('/institutions/drives',{method:'POST',body:JSON.stringify(data)});closeModal();toast('Placement drive created','Advanced eligibility and the default multi-round pipeline are ready.');navigate('drives');}
      else if(f.id==='org-form'){await api('/platform/organizations',{method:'POST',body:JSON.stringify({...obj,country:'India',primary_color:'#5B5BD6'})});closeModal();toast('Institution created');navigate('organizations');}
      else if(f.id==='admin-form'){await api('/platform/institution-admins',{method:'POST',body:JSON.stringify(obj)});closeModal();toast('TPO administrator created');navigate('organizations');}
      else if(f.id==='apply-form'){await api(`/students/jobs/${obj.job_id}/apply`,{method:'POST',body:JSON.stringify({cover_note:obj.cover_note||null})});closeModal();toast('Application submitted');navigate('applications');}
    }catch(err){apiErrors.applyToForm(f,err);toast('Could not complete request',err.message,'error');}
  });


  // ─────────────────────────────────────────────────────────────
  // PlaceAI Enterprise Feature Suite v3.0
  // ─────────────────────────────────────────────────────────────
  const fmtDateTime = v => v ? new Intl.DateTimeFormat('en-IN',{day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'}).format(new Date(v)) : '—';
  const toDateTimeLocal = v => { if(!v) return ''; const d=new Date(v); const z=n=>String(n).padStart(2,'0'); return `${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}T${z(d.getHours())}:${z(d.getMinutes())}`; };
  const scoreTone = n => n >= 80 ? 'good' : n >= 60 ? 'warn' : 'risk';
  const enterpriseNavAliases = {readiness:'analytics',interviews:'drives',offers:'applications',documents:'resume',assistant:'resume',calendar:'drives',announcements:'notifications',incidents:'audit',approvals:'students',pipeline:'applications',verification:'audit',communications:'recruiters',attention:'analytics',analytics2:'analytics',attendance:'drives',policies:'audit','custom-fields':'students',reports:'analytics'};
  Object.entries(enterpriseNavAliases).forEach(([k,v])=>{ if(!navIcons[k]) navIcons[k]=navIcons[v] || navIcons.dashboard; });

  function enterpriseMetric(label,value,detail='',tone='') { return `<article class="metric-card enterprise-metric ${tone}"><small>${esc(label)}</small><strong>${esc(value)}</strong><span>${esc(detail)}</span></article>`; }
  function featurePanel(title,subtitle,body,extra='') { return `<section class="panel enterprise-panel"><div class="panel-head"><div><h2>${esc(title)}</h2><p>${esc(subtitle)}</p></div>${extra}</div>${body}</section>`; }
  function enterpriseTable(headers,rows){return `<div class="data-panel"><div class="table-wrap enterprise-table-wrap"><table class="data-table enterprise-table"><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div></div>`;}
  function timeline(events){return events.length?`<div class="timeline-list">${events.map(e=>`<article class="timeline-item"><span class="timeline-dot"></span><div><small>${esc((e.type||'event').replaceAll('_',' '))}</small><strong>${esc(e.title)}</strong><p>${fmtDateTime(e.at)}</p></div></article>`).join('')}</div>`:emptyState('CL','No calendar events','Upcoming drives, interviews, deadlines and joining dates will appear here.');}

  async function renderStudentEnterprise(view){
    setContextAction();
    if(view==='readiness'){
      setPage('Readiness evidence','Career intelligence'); const r=await api('/intelligence/student/readiness');
      if (r.score == null) {
        const missing = r.profile_completion?.missing || [];
        const profileFields = missing.filter(field => field !== 'resume');
        $('#app-content').innerHTML = `${pageHead('Readiness evidence','Your score is available when all required profile items are complete.')}<section class="panel readiness-unlock"><div class="panel-head"><div><h2>Complete your placement profile</h2><p>${r.profile_completion?.percent ?? 0}% complete. Optional fields do not count toward completion.</p></div></div>${missing.length ? `<ul>${missing.map(field => `<li>${esc(field)}</li>`).join('')}</ul>` : ''}<div class="row-actions">${profileFields.length || !missing.length ? '<button class="button button-primary" data-view="profile">Complete profile</button>' : ''}${missing.includes('resume') ? `<button class="button ${profileFields.length ? 'button-secondary' : 'button-primary'}" data-view="resume">Upload resume</button>` : ''}</div></section>`;
        return;
      }
      $('#app-content').innerHTML=`${pageHead('Evidence-Based Readiness','A transparent view of the evidence behind your preparation. This does not predict or guarantee employment.')}<div class="readiness-hero"><div class="readiness-score ${scoreTone(r.score)}"><strong>${r.score}</strong><span>/100</span></div><div><h2>${esc(r.readiness_band||'Readiness evidence')}</h2><p>${esc(r.disclaimer)}</p><p class="muted-copy">${r.evidence_summary?.high_confidence_sources||0} of ${r.evidence_summary?.total_sources||0} evidence sources currently have high confidence.</p></div></div><div class="readiness-components">${(r.evidence||[]).map(c=>`<article class="readiness-component"><header><strong>${esc(c.label)}</strong> <span>${c.key==='role_alignment'&&r.role_alignment?.score==null?'Not reviewed':c.key==='resume'&&!r.resume_review_available?'Not reviewed':c.score+' / 100'}</span></header><div class="professional-meter"><i style="width:${c.score}%"></i></div><small>${esc(c.confidence)} confidence · ${esc(c.source)}</small><p>${esc(c.evidence)}</p></article>`).join('')}</div>${featurePanel('Next best action','The highest-value improvement PlaceAI can justify from the evidence it currently has.',`<div class="ai-box"><div class="ai-box-head"><span>Evidence → action</span></div><p>${esc(r.next_best_action?.title||'Review your placement evidence.')}</p><button class="button button-primary" data-view="${esc(r.next_best_action?.view||'dashboard')}">Open next action</button></div>`)}`;
    } else if(view==='interviews'){
      setPage('Interviews','Placement schedule'); const items=await api('/enterprise/interviews');
      $('#app-content').innerHTML=`${pageHead('Interview & assessment schedule','Your confirmed interview rounds, slots and instructions.')}${items.length?`<div class="card-grid">${items.map(i=>`<article class="operation-card"><div class="operation-card-top"><span class="status-pill">${esc(i.status)}</span><small>${fmtDateTime(i.scheduled_at)}</small></div><h3>${esc(i.round_name)}</h3><p>${esc(i.company_name||'Company')} · ${esc(i.job_title||'Role')}</p><dl><div><dt>Mode</dt><dd>${esc(i.mode)}</dd></div><div><dt>Venue / link</dt><dd>${safeExternalWebUrl(i.meeting_url)?`<a href="${esc(safeExternalWebUrl(i.meeting_url))}" target="_blank" rel="noopener">Join meeting</a>`:esc(i.venue||'To be confirmed')}</dd></div><div><dt>Interviewer</dt><dd>${esc(i.interviewer||'To be assigned')}</dd></div><div><dt>Attendance</dt><dd>${esc(i.attendance_status)}</dd></div></dl>${i.instructions?`<div class="note-box">${esc(i.instructions)}</div>`:''}</article>`).join('')}</div>`:emptyState('IV','No interviews scheduled','When a recruiter or placement team schedules a round, it will appear here.')}`;
    } else if(view==='offers'){
      setPage('Offers','Placement outcomes'); const offers=await api('/enterprise/offers');
      $('#app-content').innerHTML=`${pageHead('Offer centre','Review offer terms and record your acceptance or decline decision.')}${offers.length?`<div class="card-grid">${offers.map(o=>`<article class="operation-card"><div class="operation-card-top">${statusBadge(o.status)}<small>${fmtDate(o.created_at)}</small></div><h3>${esc(o.role)}</h3><p>${esc(o.company_name)} · ${esc(o.location||'Location pending')}</p><div class="offer-number">${o.ctc_lpa!=null?`${o.ctc_lpa} LPA`:'CTC not recorded'}</div><dl><div><dt>Joining</dt><dd>${fmtDate(o.joining_date)}</dd></div><div><dt>PPO</dt><dd>${esc(o.ppo_status||'—')}</dd></div></dl>${o.has_offer_letter?`<div class="row-actions"><button class="row-button" data-action="download-offer-letter" data-id="${o.id}">Download offer letter</button></div>`:''}${o.status==='issued'?`<div class="row-actions"><button class="row-button primary" data-action="student-offer-decision" data-id="${o.id}" data-value="accepted">Accept</button><button class="row-button" data-action="student-offer-decision" data-id="${o.id}" data-value="declined">Decline</button></div>`:''}</article>`).join('')}</div>`:emptyState('OF','No offers yet','Formal offers created through your application pipeline will appear here.')}`;
    } else if(view==='documents'){
      return renderAcademicVault(false);
    } else if(view==='assistant'){
      setPage('AI placement assistant','Role-aware intelligence');
      $('#app-content').innerHTML=`${pageHead('AI Placement Assistant','Ask questions using only your authorized PlaceAI context.')}<div class="assistant-layout"><section class="assistant-card"><div id="assistant-transcript" class="assistant-transcript"><div class="assistant-message system"><strong>PlaceAI Assistant</strong><p>Ask about eligible drives, application status, upcoming interviews, resume preparation or your next actions.</p></div></div><form id="assistant-form" class="assistant-input"><textarea name="message" rows="3" placeholder="Which drives am I eligible for, and what should I prepare next?" required></textarea><button class="button button-primary">Ask PlaceAI</button></form></section><aside class="panel prompt-library"><h2>Useful questions</h2>${['Which drives am I eligible for?','Why am I not eligible for a drive?','Which roles match my skills?','When is my next interview?','What should I improve before my next application?'].map(q=>`<button data-action="assistant-suggestion" data-value="${esc(q)}">${esc(q)}</button>`).join('')}</aside></div>`;
    } else if(view==='calendar'){
      setPage('Placement calendar','Campus'); const events=await api('/enterprise/calendar'); $('#app-content').innerHTML=`${pageHead('Placement calendar','Registration deadlines, drives, interviews, announcements and joining dates in one timeline.')}${featurePanel('Upcoming placement events',`${events.length} scheduled item${events.length===1?'':'s'}.`,timeline(events))}`;
    } else if(view==='announcements'){
      setPage('Announcements','Updates'); const rows=await api('/enterprise/announcements'); $('#app-content').innerHTML=`${pageHead('Placement announcements','Official communication from your placement office.')}${rows.length?`<div class="announcement-list">${rows.map(a=>`<article class="announcement-card"><div><span class="priority-label priority-${esc(a.priority)}">${esc(a.priority)}</span><small>${fmtDate(a.created_at)}</small></div><h3>${esc(a.title)}</h3><p>${esc(a.body)}</p></article>`).join('')}</div>`:emptyState('AN','No announcements','Institution announcements targeted to your batch will appear here.')}`;
    } else if(view==='incidents'){
      setPage('Report an issue','Placement safety'); const rows=await api('/enterprise/incidents'); $('#app-content').innerHTML=`${pageHead('Confidential incident reporting','Report suspicious recruiters, payment demands, misleading job information or offer discrepancies.')}<div class="two-panel"><div class="form-panel"><h2>New confidential report</h2>${issueForm('incident-form')}</div>${featurePanel('Your reports','Status is visible only to you and authorized institution staff.',rows.length?`<div class="activity-list">${rows.map(x=>`<div class="activity-item"><span class="activity-icon">!</span><div><strong>${esc(x.category)}</strong><small>${esc(x.description.slice(0,100))}</small></div>${statusBadge(x.status)}</div>`).join('')}</div>`:emptyState('IR','No reports submitted','Your submitted incident reports will appear here.'))}</div>`;
    } else if(view==='approvals'){
      setPage('Profile approvals','Account'); const rows=await api('/enterprise/profile-change-requests'); $('#app-content').innerHTML=`${pageHead('Profile approval requests','Academic changes that require institution verification are tracked here.')}${rows.length?enterpriseTable(['Field','Current','Requested','Status','Requested'],rows.map(r=>`<tr><td>${esc(r.field_name.replaceAll('_',' '))}</td><td>${esc(r.old_value||'—')}</td><td>${esc(r.new_value||'—')}</td><td>${statusBadge(r.status)}</td><td>${fmtDate(r.created_at)}</td></tr>`).join('')):emptyState('PA','No profile changes pending','Changes to verified academic fields will appear here for review.')}`;
    }
  }

  async function collectRecruiterApplications(){ const jobs=await api('/jobs/my/listings'); const groups=await Promise.all(jobs.map(j=>api(`/jobs/${j.id}/applicants`).catch(()=>[]))); return {jobs,apps:groups.flat()}; }

  async function renderRecruiterEnterprise(view){
    setContextAction();
    if(view==='verification'){
      setPage('Company verification','Trust & compliance'); const [v,p]=await Promise.all([api('/enterprise/company-verification'),api('/recruiters/profile')]); const a=v.assessment;
      $('#app-content').innerHTML=`${pageHead('Company Verification Centre','Build a transparent evidence file for placement-office review.')}<div class="verification-hero"><div class="verification-status verification-${esc(a.level)}"><small>VERIFICATION STATUS</small><strong>${esc(a.verification_status)}</strong><span>Confidence ${a.confidence}%</span></div><div><h2>${esc(v.company.company_name||'Company profile')}</h2><p>${esc(a.disclaimer)}</p>${a.risk_flags?.length?`<div class="risk-flags">${a.risk_flags.map(x=>`<span>${esc(x)}</span>`).join('')}</div>`:''}</div></div><div class="profile-trust-layout"><form id="verification-profile-form" class="form-panel"><h2>Company evidence</h2><div class="profile-grid">${inputField('Company name','company_name',p.company_name)}${inputField('Recruiter name','full_name',p.full_name)}${inputField('Designation','designation',p.designation)}${inputField('CIN','cin',p.cin)}${inputField('GSTIN','gstin',p.gstin)}${inputField('Official website','company_website',p.company_website,'url')}${inputField('Official email domain','official_email_domain',p.official_email_domain)}${inputField('LinkedIn / company presence','linkedin_url',p.linkedin_url,'url')}<label class="field-label full">Company address<textarea class="field-input" name="company_address" rows="3">${esc(p.company_address||'')}</textarea></label><label class="field-label full">Past college relationships <span class="field-help">Comma separated</span><input class="field-input" name="past_college_relationships" value="${esc((p.past_college_relationships||[]).join(', '))}"></label>${inputField('Previous successful placements','previous_successful_placements',p.previous_successful_placements,'number','0')}</div><div class="form-footer"><button class="button button-primary">Save evidence</button></div></form><section class="trust-card"><div class="panel-head"><div><h2>Verification checks</h2><p>Independent evidence signals—not a legal certification.</p></div></div><div class="trust-check-list">${a.checks.map(c=>`<div class="trust-check"><span class="trust-state trust-state-${esc(c.status)}">${c.status==='verified'?'✓':c.status==='partial'?'~':'!'}</span><div><strong>${esc(c.label)}</strong><small>${esc(c.detail)}</small></div><b>${c.earned}/${c.weight}</b></div>`).join('')}</div><form id="authorization-letter-form" class="upload-strip"><label>Recruitment authorization letter (PDF)<input id="authorization-letter-file" type="file" accept="application/pdf"></label><button class="row-button primary">Upload evidence</button></form></section></div>`;
    } else if(view==='pipeline'){
      setPage('Drive pipeline','Hiring operations'); const drives=await api('/enterprise/drives'); $('#app-content').innerHTML=`${pageHead('Advanced placement pipelines','Review institution-defined screening and interview stages. Structural changes are placement-office controlled.')}${drives.length?`<div class="card-grid">${drives.map(d=>`<article class="operation-card"><div class="operation-card-top">${statusBadge(d.status)}<small>${fmtDate(d.event_date)}</small></div><h3>${esc(d.title)}</h3><p>${esc(d.company_name||'')} · ${esc(d.job_title||'')}</p><button class="button button-secondary button-full" data-action="view-pipeline" data-id="${d.id}">Open pipeline</button></article>`).join('')}</div>`:emptyState('PL','No campus pipelines','Pipelines are created with institution placement drives.')}`;
    } else if(view==='interviews'){
      setPage('Interviews','Hiring operations'); const [items,data]=await Promise.all([api('/enterprise/interviews'),collectRecruiterApplications()]); state.recruiterInterviews=items; $('#app-content').innerHTML=`${pageHead('Interview & assessment scheduler','Schedule rounds, slots, meeting links, attendance and results.','Schedule interview','open-interview-form')}<button class="hidden" data-action="open-interview-form"></button>${items.length?enterpriseTable(['Candidate','Role / round','Schedule','Mode','Attendance','Result','Actions'],items.map(i=>`<tr><td>${esc(i.student_name||'Candidate')}</td><td><span class="table-primary">${esc(i.round_name)}</span><span class="table-secondary">${esc(i.job_title||'')}</span></td><td>${fmtDateTime(i.scheduled_at)}</td><td>${esc(i.mode)}</td><td>${esc(i.attendance_status)}</td><td>${esc(i.result||'—')}</td><td><div class="row-actions compact"><button class="row-button" data-action="manage-interview" data-id="${i.id}">Manage</button><button class="row-button" data-action="evaluate-interview" data-id="${i.id}">Evaluation</button></div></td></tr>`).join('')):emptyState('IV','No interviews scheduled','Schedule a round for an applicant from your pipeline.')}<div id="recruiter-app-cache" data-apps="${esc(JSON.stringify(data.apps.map(a=>({id:a.id,name:a.student?.full_name,role:a.job_title}))))}"></div>`;
    } else if(view==='offers'){
      setPage('Offers','Hiring outcomes'); const [offers,data]=await Promise.all([api('/enterprise/offers'),collectRecruiterApplications()]); state.recruiterOffers=offers; $('#app-content').innerHTML=`${pageHead('Offer management','Issue offers, record compensation structure and track joining outcomes.','Create offer','open-offer-form')}<button class="hidden" data-action="open-offer-form"></button>${offers.length?enterpriseTable(['Candidate','Role','CTC','Status','Joining','Offer letter','Actions'],offers.map(o=>`<tr><td>${esc(o.student_name||'Candidate')}</td><td><span class="table-primary">${esc(o.role)}</span><span class="table-secondary">${esc(o.company_name)}</span></td><td>${o.ctc_lpa!=null?`${o.ctc_lpa} LPA`:'—'}</td><td>${statusBadge(o.status)}</td><td>${fmtDate(o.joining_date)}</td><td>${o.has_offer_letter?`<button class="row-button" data-action="download-offer-letter" data-id="${o.id}">Download</button>`:'Not uploaded'}</td><td><div class="row-actions compact"><select class="filter-select offer-status-select" data-id="${o.id}"><option value="">Update…</option><option value="issued">Issued</option><option value="withdrawn">Withdrawn</option><option value="joining_confirmed">Joining confirmed</option><option value="joined">Joined</option></select><button class="row-button" data-action="upload-offer-letter" data-id="${o.id}">${o.has_offer_letter?'Replace':'Upload'} letter</button></div></td></tr>`).join('')):emptyState('OF','No offers created','Create an offer from an applicant record.')}<div id="recruiter-offer-app-cache" data-apps="${esc(JSON.stringify(data.apps.map(a=>({id:a.id,name:a.student?.full_name,role:a.job_title}))))}"></div>`;
    } else if(view==='communications'){
      setPage('Placement office messages','Collaboration'); const threads=await api('/enterprise/communications'); $('#app-content').innerHTML=`${pageHead('Recruiter communication hub','Keep campus hiring discussions and context inside the institutional workflow.','New thread','open-thread-form')}<button class="hidden" data-action="open-thread-form"></button>${threads.length?`<div class="thread-list">${threads.map(t=>`<button class="thread-card" data-action="open-thread" data-id="${t.id}"><strong>${esc(t.subject)}</strong><span>${t.message_count} messages · ${esc(t.status)}</span></button>`).join('')}</div>`:emptyState('CM','No conversation threads','Start a placement-office thread for a drive or hiring discussion.')}`;
    } else if(view==='assistant'){
      setPage('AI placement assistant','Hiring intelligence'); $('#app-content').innerHTML=`${pageHead('AI Placement Assistant','Ask pipeline questions using only candidates and jobs you are authorized to access.')}<div class="assistant-layout"><section class="assistant-card"><div id="assistant-transcript" class="assistant-transcript"><div class="assistant-message system"><strong>PlaceAI Assistant</strong><p>Try: Show candidates with Python + FastAPI and CGPA above 8.</p></div></div><form id="assistant-form" class="assistant-input"><textarea name="message" rows="3" placeholder="Show candidates with Python + FastAPI and CGPA above 8" required></textarea><button class="button button-primary">Ask PlaceAI</button></form></section></div>`;
    }
  }

  async function renderInstitutionEnterprise(view){
    setContextAction();
    if(view==='attention'){
      setPage('Drive Rescue','Command centre'); await api('/intelligence/institution/actions/sync',{method:'POST'}); const a=await api('/intelligence/institution/actions'); const m=a.summary||{}; $('#app-content').innerHTML=`${pageHead('Drive Rescue','Detect placement exceptions, assign human action, resolve them and retain outcome evidence.')}<div class="metric-grid">${enterpriseMetric('Open actions',m.open_actions||0,'Current placement exceptions',m.open_actions?'medium':'good')}${enterpriseMetric('High priority',m.high_priority||0,'Needs prompt human review',m.high_priority?'high':'good')}${enterpriseMetric('Due within 24h',m.due_within_24h||0,'Deadline-sensitive actions',m.due_within_24h?'high':'good')}${enterpriseMetric('In progress',m.in_progress||0,'Actions with an owner')}${enterpriseMetric('Resolved · 30d',m.resolved_last_30_days||0,'Closed-loop outcomes','good')}${enterpriseMetric('Rescue drives',m.rescue_drives||0,'Drives with active exceptions')}</div>${featurePanel('Drive rescue queues','Drives with unresolved actions.',a.rescue_drives?.length?`<div class="card-grid">${a.rescue_drives.map(d=>`<article class="operation-card"><div class="operation-card-top"><span class="status-pill">${d.open_actions} open</span><small>${d.deadline?'Deadline '+fmtDateTime(d.deadline):'No deadline'}</small></div><h3>${esc(d.drive_title)}</h3><p>${esc(d.company_name||'Company')} · ${esc(d.job_title||'Role')}</p><button class="button button-secondary button-full" data-view="drives">Open drive</button></article>`).join('')}</div>`:emptyState('DR','No active rescue queues','No current drive exceptions require action.'))}${a.actions?.length?enterpriseTable(['Priority','Student / drive','Action','Due','Status',''],a.actions.map(x=>`<tr><td>${statusBadge(x.priority)}</td><td><span class="table-primary">${esc(x.student_name||'Student')}</span><span class="table-secondary">${esc(x.drive_title||x.student_branch||'Institution action')}</span></td><td><span class="table-primary">${esc(x.title)}</span><span class="table-secondary">${esc(x.description||'')}</span></td><td>${x.due_at?fmtDateTime(x.due_at):'—'}</td><td>${statusBadge(x.status)}</td><td><div class="row-actions compact">${x.status==='open'?`<button class="row-button primary" data-action="placement-action-start" data-id="${x.id}">Take ownership</button>`:''}<button class="row-button" data-action="placement-action-resolve" data-id="${x.id}">Resolve</button></div></td></tr>`).join('')):emptyState('OK','No unresolved placement actions','Drive Rescue will materialize objective exceptions as placement activity begins.')}<p class="trust-disclaimer">${esc(a.disclaimer||'')}</p>`;
    } else if(view==='analytics2'){
      setPage('Placement analytics','Executive intelligence'); const a=await api('/enterprise/analytics/institution');
      $('#app-content').innerHTML=`${pageHead('Placement Analytics 2.0','Executive outcomes, conversion, placement velocity and unplaced-student segmentation.')}
      <div class="metric-grid">${enterpriseMetric('Placement rate',`${a.placement_rate}%`,`${a.unique_students_placed} unique students placed`,'good')}${enterpriseMetric('Median CTC',a.median_ctc!=null?`${a.median_ctc} LPA`:'—','Accepted offers')}${enterpriseMetric('Average CTC',a.average_ctc!=null?`${a.average_ctc} LPA`:'—','Accepted offers')}${enterpriseMetric('Highest CTC',a.highest_ctc!=null?`${a.highest_ctc} LPA`:'—','Recorded accepted offers')}${enterpriseMetric('Offers generated',a.offers_generated,`${a.offer_acceptance_rate}% acceptance`)}${enterpriseMetric('Application → offer',`${a.application_to_offer_conversion}%`,`${a.company_participation} participating companies`)}${enterpriseMetric('Internship → PPO',`${a.internship_ppo_conversion}%`,`${a.ppo_confirmed} confirmed PPO outcome${a.ppo_confirmed===1?'':'s'}`)}${enterpriseMetric('Unplaced students',a.unplaced_students,'Actionable segments below')}</div>
      <div class="analytics-split">
        ${featurePanel('Department outcomes','Placement rate by department.',a.department_breakdown.length?`<div class="department-grid">${a.department_breakdown.map(x=>`<article class="department-card"><header><strong>${esc(x.department)}</strong><b>${x.placement_rate}%</b></header><span>${x.placed}/${x.students} placed</span><div class="professional-meter"><i style="width:${x.placement_rate}%"></i></div></article>`).join('')}</div>`:emptyState('AN','No outcome data','Department analytics will populate as offers and joining outcomes are recorded.'))}
        ${featurePanel('Unplaced student segmentation','Operational segments for placement-office follow-up.',a.unplaced_segmentation?.length?`<div class="segmentation-list">${a.unplaced_segmentation.map(x=>`<article><span>${esc(x.segment)}</span><strong>${x.count}</strong></article>`).join('')}</div>`:emptyState('US','No segmentation yet','Student placement activity will populate this view.'))}
      </div>
      ${featurePanel('Monthly placement trend','Accepted and joining-confirmed offers recorded over time.',a.monthly_placement_trend?.length?`<div class="trend-strip">${a.monthly_placement_trend.map(x=>`<article><small>${esc(x.month)}</small><strong>${x.placements}</strong><span>placements</span></article>`).join('')}</div>`:emptyState('TR','No monthly trend yet','Accepted offer outcomes will create a placement trend.'))}
      ${featurePanel('Drive conversion','Application-to-offer and offer-acceptance performance for each campus drive.',a.drive_conversion?.length?enterpriseTable(['Drive','Applications','Offers','Accepted','Application → offer','Offer acceptance'],a.drive_conversion.map(x=>`<tr><td><span class="table-primary">${esc(x.drive)}</span></td><td>${x.applications}</td><td>${x.offers}</td><td>${x.accepted}</td><td>${x.application_to_offer}%</td><td>${x.offer_acceptance}%</td></tr>`).join('')):emptyState('DR','No drive conversion yet','Drive funnels will appear as applications and offers are recorded.'))}
      ${featurePanel('Top company participation','Application volume across participating employers.',a.top_companies.length?`<div class="rank-list">${a.top_companies.map((x,i)=>`<div class="rank-item"><span>${String(i+1).padStart(2,'0')}</span><div><strong>${esc(x.company)}</strong><small>Authorized campus applicant activity</small></div><b>${x.applications} applications</b></div>`).join('')}</div>`:emptyState('CP','No company participation yet','Employer activity will appear after campus applications begin.'))}`;
    } else if(view==='approvals'){
      setPage('Profile approvals','Student governance'); const rows=await api('/enterprise/profile-change-requests'); $('#app-content').innerHTML=`${pageHead('Student profile approvals','Review sensitive academic changes before they affect eligibility.')} ${rows.length?enterpriseTable(['Student','Field','Current','Requested','Status',''],rows.map(r=>`<tr><td>${esc(r.student_name||'Student')}</td><td>${esc(r.field_name.replaceAll('_',' '))}</td><td>${esc(r.old_value||'—')}</td><td>${esc(r.new_value||'—')}</td><td>${statusBadge(r.status)}</td><td>${r.status==='pending'?`<div class="row-actions"><button class="row-button primary" data-action="review-profile-change" data-id="${r.id}" data-value="approved">Approve</button><button class="row-button" data-action="review-profile-change" data-id="${r.id}" data-value="rejected">Reject</button></div>`:''}</td></tr>`).join('')):emptyState('PA','No changes awaiting review','Sensitive student profile changes will appear here.')}`;
    } else if(view==='verification'){
      setPage('Company verification','Trust'); const recruiters=await api('/institutions/recruiters'); const assessments=await Promise.all(recruiters.map(r=>api(`/enterprise/institution/company-verification/${r.id}`).catch(()=>null))); $('#app-content').innerHTML=`${pageHead('Company Verification Centre','Evidence review across recruiters linked to your institution.')} ${recruiters.length?`<div class="verification-grid">${recruiters.map((r,i)=>{const a=assessments[i]?.assessment;return `<article class="verification-company-card"><div class="operation-card-top"><span class="status-pill">${esc(a?.verification_status||'Not reviewed')}</span><strong>${a?.confidence??0}%</strong></div><h3>${esc(r.company_name||'Company')}</h3><p>${esc(r.full_name||'Recruiter')} · ${esc(r.designation||'')}</p><div class="evidence-mini"><span>CIN <b>${r.cin?'Recorded':'Missing'}</b></span><span>GSTIN <b>${r.gstin?'Recorded':'Missing'}</b></span><span>Institution <b>${r.is_verified?'Verified':'Pending'}</b></span></div><button class="button button-secondary button-full" data-action="company-trust-review" data-id="${r.id}">Open evidence review</button></article>`}).join('')}</div>`:emptyState('CV','No recruiter companies','Provision or connect recruiters to begin company verification.')}`;
    } else if(view==='pipeline'){
      setPage('Drive pipelines','Placement operations'); const drives=await api('/enterprise/drives'); $('#app-content').innerHTML=`${pageHead('Advanced placement drive pipelines','Create role-specific screening, assessment and interview stages.')} ${drives.length?`<div class="card-grid">${drives.map(d=>`<article class="operation-card"><div class="operation-card-top">${statusBadge(d.status)}<small>${fmtDate(d.event_date)}</small></div><h3>${esc(d.title)}</h3><p>${esc(d.company_name||'')} · ${esc(d.job_title||'')}</p><button class="button button-secondary button-full" data-action="view-pipeline" data-id="${d.id}">Configure pipeline</button></article>`).join('')}</div>`:emptyState('PL','No placement drives','Create a placement drive first; a professional default pipeline is installed automatically.')}`;
    } else if(view==='interviews'){
      setPage('Interviews','Placement operations'); const [items,apps]=await Promise.all([api('/enterprise/interviews'),api('/institutions/applications')]); state.enterpriseApps=apps; state.enterpriseInterviews=items; $('#app-content').innerHTML=`${pageHead('Interview & assessment scheduler','Coordinate slots, modes, venues, attendance and human evaluation.','Schedule interview','open-interview-form')}<button class="hidden" data-action="open-interview-form"></button>${items.length?enterpriseTable(['Student','Round / role','Schedule','Mode','Attendance','Result','Actions'],items.map(i=>`<tr><td>${esc(i.student_name||'Student')}</td><td><span class="table-primary">${esc(i.round_name)}</span><span class="table-secondary">${esc(i.job_title||'')}</span></td><td>${fmtDateTime(i.scheduled_at)}</td><td>${esc(i.mode)}</td><td>${esc(i.attendance_status)}</td><td>${esc(i.result||'—')}</td><td><div class="row-actions compact"><button class="row-button" data-action="manage-interview" data-id="${i.id}">Manage</button><button class="row-button" data-action="evaluate-interview" data-id="${i.id}">Evaluation</button></div></td></tr>`).join('')):emptyState('IV','No interviews scheduled','Schedule a round for any campus applicant.')}`;
    } else if(view==='offers'){
      setPage('Offer management','Placement outcomes'); const [offers,apps]=await Promise.all([api('/enterprise/offers'),api('/institutions/applications')]); state.enterpriseApps=apps; state.enterpriseOffers=offers; $('#app-content').innerHTML=`${pageHead('Offer management','Record CTC structure, offer lifecycle, PPO status and joining outcomes.','Create offer','open-offer-form')}<button class="hidden" data-action="open-offer-form"></button>${offers.length?enterpriseTable(['Student','Company / role','CTC','Status','Joining','Offer letter','Actions'],offers.map(o=>`<tr><td>${esc(o.student_name||'Student')}</td><td><span class="table-primary">${esc(o.company_name)}</span><span class="table-secondary">${esc(o.role)}</span></td><td>${o.ctc_lpa!=null?`${o.ctc_lpa} LPA`:'—'}</td><td>${statusBadge(o.status)}</td><td>${fmtDate(o.joining_date)}</td><td>${o.has_offer_letter?`<button class="row-button" data-action="download-offer-letter" data-id="${o.id}">Download</button>`:'Not uploaded'}</td><td><div class="row-actions compact"><select class="filter-select offer-status-select" data-id="${o.id}"><option value="">Update…</option><option value="issued">Issued</option><option value="withdrawn">Withdrawn</option><option value="joining_confirmed">Joining confirmed</option><option value="joined">Joined</option></select><button class="row-button" data-action="upload-offer-letter" data-id="${o.id}">${o.has_offer_letter?'Replace':'Upload'} letter</button></div></td></tr>`).join('')):emptyState('OF','No offers recorded','Create a formal offer against a campus application.')}`;
    } else if(view==='attendance'){
      setPage('QR attendance','Placement operations'); const sessions=await api('/enterprise/attendance/sessions'); $('#app-content').innerHTML=`${pageHead('Placement drive QR attendance','Create check-in sessions for talks, tests, interviews, workshops and physical drives.','New attendance session','open-attendance-form')}<button class="hidden" data-action="open-attendance-form"></button>${sessions.length?`<div class="card-grid">${sessions.map(s=>`<article class="operation-card"><div class="operation-card-top">${s.is_active?statusBadge('approved'):statusBadge('closed')}<strong>${s.checkins} check-ins</strong></div><h3>${esc(s.title)}</h3><p>${esc(s.session_type.replaceAll('_',' '))} · ${fmtDateTime(s.starts_at)}</p><button class="button button-secondary button-full" data-action="show-attendance-qr" data-id="${s.id}">Show QR</button></article>`).join('')}</div>`:emptyState('QR','No attendance sessions','Create a QR session for an upcoming placement activity.')}`;
    } else if(view==='calendar'){
      setPage('Placement calendar','Operations'); const events=await api('/enterprise/calendar'); $('#app-content').innerHTML=`${pageHead('Placement calendar','One operational timeline for deadlines, drives, interviews and joining dates.')}${featurePanel('Institution calendar',`${events.length} scheduled event${events.length===1?'':'s'}.`,timeline(events))}`;
    } else if(view==='announcements'){
      setPage('Announcements','Student communication'); const rows=await api('/enterprise/announcements'); $('#app-content').innerHTML=`${pageHead('Announcement Centre','Target official placement communication by batch, branch or selected students.','Create announcement','open-announcement-form')}<button class="hidden" data-action="open-announcement-form"></button>${rows.length?`<div class="announcement-list">${rows.map(a=>`<article class="announcement-card"><div><span class="priority-label priority-${esc(a.priority)}">${esc(a.priority)}</span><small>${fmtDate(a.created_at)}</small></div><h3>${esc(a.title)}</h3><p>${esc(a.body)}</p><small>Audience: ${esc(a.audience_type.replaceAll('_',' '))}</small></article>`).join('')}</div>`:emptyState('AN','No announcements','Create an institution placement announcement.')}`;
    } else if(view==='communications'){
      setPage('Recruiter communication','Operations'); const [threads,recruiters]=await Promise.all([api('/enterprise/communications'),api('/institutions/recruiters')]); state.enterpriseRecruiters=recruiters; $('#app-content').innerHTML=`${pageHead('Recruiter Communication Hub','Keep company discussions, documents and decisions attached to the campus workflow.','New thread','open-thread-form')}<button class="hidden" data-action="open-thread-form"></button>${threads.length?`<div class="thread-list">${threads.map(t=>`<button class="thread-card" data-action="open-thread" data-id="${t.id}"><strong>${esc(t.subject)}</strong><span>${t.message_count} messages · ${esc(t.status)}</span></button>`).join('')}</div>`:emptyState('CM','No recruiter threads','Start a thread with a recruiter partner.')}`;
    } else if(view==='policies'){
      setPage('Placement policies','Governance'); const rows=await api('/enterprise/policies'); $('#app-content').innerHTML=`${pageHead('Placement Policy Engine','Configure institution rules that are evaluated before students apply.','Create policy','open-policy-form')}${rows.length?`<div class="policy-grid">${rows.map(p=>`<article class="operation-card policy-card"><div class="operation-card-top"><div>${p.is_active?statusBadge('approved'):statusBadge('closed')}<span class="policy-key">${esc(p.policy_key)}</span></div><span class="policy-state-copy">${p.is_active?'Active policy':'Inactive policy'}</span></div><h3>${esc(p.name)}</h3><p>${esc(p.description||'Institution placement policy')}</p><div class="policy-rule-grid">${policyRuleCards(p.rules||{})}</div></article>`).join('')}</div>`:emptyState('PO','No placement policies','Create rules such as maximum offers, block-if-placed or internship exceptions.')}`;
    } else if(view==='custom-fields'){
      setPage('Custom fields','Governance'); const rows=await api('/enterprise/custom-fields'); $('#app-content').innerHTML=`${pageHead('Institution custom fields','Collect institution-specific student data without changing the application schema.','Add custom field','open-custom-field-form')}<button class="hidden" data-action="open-custom-field-form"></button>${rows.length?enterpriseTable(['Field','Key','Type','Required','Options'],rows.map(x=>`<tr><td>${esc(x.label)}</td><td><code>${esc(x.field_key)}</code></td><td>${esc(x.field_type)}</td><td>${x.required?'Yes':'No'}</td><td>${esc((x.options||[]).join(', ')||'—')}</td></tr>`).join('')):emptyState('CF','No custom fields','Add fields such as SAP ID, registration number, hosteller status or minor specialization.')}`;
    } else if(view==='incidents'){
      setPage('Incident reports','Governance'); const rows=await api('/enterprise/incidents'); $('#app-content').innerHTML=`${pageHead('Student incident reports','Confidential review queue for recruiter, job, interview and offer concerns.')}${rows.length?enterpriseTable(['Category','Report','Status','Submitted',''],rows.map(x=>`<tr><td>${esc(x.category)}</td><td>${esc(x.description.slice(0,180))}</td><td>${statusBadge(x.status)}</td><td>${fmtDate(x.created_at)}</td><td><select class="filter-select incident-status-select" data-id="${x.id}"><option value="">Update…</option><option value="investigating">Investigating</option><option value="substantiated">Substantiated</option><option value="resolved">Resolved</option><option value="dismissed">Dismissed</option></select></td></tr>`).join('')):emptyState('IR','No incident reports','Student safety and integrity reports will appear here.')}`;
    } else if(view==='reports'){
      setPage('Reports','Institution reporting'); const reportTypes=[['placement-report','Placement Report'],['department-placement','Department Placement Report'],['company-participation','Company Participation Report'],['unplaced-students','Unplaced Student Report'],['offer-register','Offer Register'],['internship-report','Internship Report'],['recruiter-activity','Recruiter Activity Report']]; $('#app-content').innerHTML=`${pageHead('Institution reports','One-click operational exports for placement review, management and compliance.')}${window.PlaceAIArrayReadiness?.cataloguePanel() || ''}${window.PlaceAIArrayReadiness?.panel(true) || ''}<div class="report-grid">${reportTypes.map(([key,label])=>`<article class="report-card"><span>REPORT</span><h3>${esc(label)}</h3><p>Export the current institution data snapshot.</p><div class="row-actions"><button class="row-button" data-action="download-report" data-id="${key}" data-value="pdf">PDF</button><button class="row-button" data-action="download-report" data-id="${key}" data-value="xlsx">XLSX</button><button class="row-button" data-action="download-report" data-id="${key}" data-value="csv">CSV</button></div></article>`).join('')}</div>`;
      window.PlaceAIArrayReadiness?.mountInstitution($('#app-content [data-readiness-catalogue]'), api, esc);
      window.PlaceAIArrayReadiness?.mountInstitution($('#app-content [data-array-panel]'), api, esc);
    }
  }

  function openInterviewForm(){
    const apps=state.enterpriseApps || (()=>{try{return JSON.parse($('#recruiter-app-cache')?.dataset.apps||'[]')}catch{return[]}})();
    openModal(`<span class="section-kicker">Interview scheduler</span><h2>Schedule interview / assessment</h2><form id="enterprise-interview-form" class="form-stack"><label>Applicant<select name="application_id" required><option value="">Select applicant…</option>${apps.map(a=>`<option value="${a.id}">${esc(a.name||'Candidate')} · ${esc(a.job_title||a.role||'Role')}</option>`).join('')}</select></label><div class="form-two"><label>Round<input name="round_name" required placeholder="Technical Round 1"></label><label>Date & time<input name="scheduled_at" type="datetime-local" required></label></div><div class="form-two"><label>Mode<select name="mode"><option value="online">Online</option><option value="onsite">On-site</option><option value="hybrid">Hybrid</option></select></label><label>Interviewer<input name="interviewer"></label></div><label>Venue<input name="venue"></label><label>Meeting link<input name="meeting_url" type="url"></label><label>Instructions<textarea name="instructions" rows="3"></textarea></label><button class="button button-primary button-full">Schedule interview</button></form>`);
  }
  function openOfferForm(){
    const apps=state.enterpriseApps || (()=>{try{return JSON.parse($('#recruiter-offer-app-cache')?.dataset.apps||'[]')}catch{return[]}})();
    openModal(`<span class="section-kicker">Offer management</span><h2>Create formal offer</h2><form id="enterprise-offer-form" class="form-stack"><label>Applicant<select name="application_id" required><option value="">Select applicant…</option>${apps.map(a=>`<option value="${a.id}">${esc(a.student?.full_name||a.name||'Candidate')} · ${esc(a.job_title||a.role||'Role')}</option>`).join('')}</select></label><div class="form-two"><label>CTC (LPA)<input name="ctc_lpa" type="number" min="0" step="0.01"></label><label>Fixed pay (LPA)<input name="fixed_pay_lpa" type="number" min="0" step="0.01"></label></div><div class="form-two"><label>Variable pay (LPA)<input name="variable_pay_lpa" type="number" min="0" step="0.01"></label><label>Location<input name="location"></label></div><label>Joining date<input name="joining_date" type="date"></label><label>Bond / service agreement<textarea name="bond_terms" rows="2"></textarea></label><div class="form-two"><label>Internship stipend<input name="internship_stipend" type="number" min="0"></label><label>PPO status<input name="ppo_status" placeholder="Not applicable / Eligible / Confirmed"></label></div><button class="button button-primary button-full">Create offer</button></form>`);
  }
  function openAttendanceForm(){openModal(`<span class="section-kicker">QR attendance</span><h2>Create attendance session</h2><form id="attendance-session-form" class="form-stack"><label>Session title<input name="title" required placeholder="Acme pre-placement talk"></label><label>Session type<select name="session_type"><option value="placement_drive">Placement drive</option><option value="pre_placement_talk">Pre-placement talk</option><option value="assessment">Assessment</option><option value="interview">Interview</option><option value="workshop">Workshop</option></select></label><div class="form-two"><label>Starts at<input name="starts_at" type="datetime-local"></label><label>Closes at<input name="closes_at" type="datetime-local"></label></div><button class="button button-primary button-full">Create QR session</button></form>`);}
  function openAnnouncementForm(){openModal(`<span class="section-kicker">Announcement centre</span><h2>Create announcement</h2><form id="announcement-form" class="form-stack"><label>Title<input name="title" required></label><label>Message<textarea name="body" rows="5" required></textarea></label><div class="form-two"><label>Audience<select name="audience_type"><option value="all_students">All students</option><option value="branch">Branch</option><option value="batch">Graduation batch</option><option value="eligible_students">Eligible students for a drive</option><option value="drive_participants">Specific drive participants</option></select></label><label>Priority<select name="priority"><option value="normal">Normal</option><option value="high">High</option><option value="urgent">Urgent</option></select></label></div><label>Audience values <span class="field-help">Branches/years, or a drive ID for eligible/participant audiences</span><input name="audience_values"></label><button class="button button-primary button-full">Publish announcement</button></form>`);}
  function policyRuleLabel(key) {
    const labels = {
      max_offers_per_student: 'Maximum active offers',
      min_next_offer_lpa: 'Minimum next offer',
      placed_salary_floor_multiplier: 'Required salary improvement',
      dream_company_min_ctc_lpa: 'Dream-company threshold',
      block_if_placed: 'Block already placed students',
      internship_offers_do_not_block: 'Internships do not consume offer limit',
      dream_company_exception: 'Dream-company exception'
    };
    return labels[key] || key.replaceAll('_',' ').replace(/\b\w/g, c => c.toUpperCase());
  }

  function policyRuleValue(key, value) {
    if (typeof value === 'boolean') return value ? 'Enabled' : 'Disabled';
    if (key === 'max_offers_per_student') return `${value} offer${Number(value) === 1 ? '' : 's'}`;
    if (key === 'min_next_offer_lpa' || key === 'dream_company_min_ctc_lpa') return `₹${value} LPA`;
    if (key === 'placed_salary_floor_multiplier') return `${value}× current offer`;
    if (Array.isArray(value)) return value.join(', ');
    if (value && typeof value === 'object') return 'Configured';
    return String(value ?? '—');
  }

  function policyRuleCards(rules) {
    const entries = Object.entries(rules || {});
    if (!entries.length) return '<div class="policy-rule-empty">No rules configured.</div>';
    return entries.map(([key,value]) => `<div class="policy-rule"><span>${esc(policyRuleLabel(key))}</span><strong>${esc(policyRuleValue(key,value))}</strong></div>`).join('');
  }

  function openPolicyForm(){openModal(`<span class="section-kicker">Policy engine</span><h2>Create placement policy</h2><p class="form-intro">Configure transparent participation rules. PlaceAI will explain any restriction to the student instead of silently blocking an application.</p><form id="policy-form" class="form-stack"><label>Policy name<input name="name" required placeholder="Offer participation policy"></label><label>Policy key<input name="policy_key" required placeholder="offer-participation"></label><label>Description<textarea name="description" rows="3"></textarea></label><div class="form-two"><label>Maximum active offers<input name="max_offers_per_student" type="number" min="0"></label><label>Minimum next offer (LPA)<input name="min_next_offer_lpa" type="number" min="0" step="0.1" placeholder="e.g. 10"></label></div><div class="form-two"><label>Placed salary improvement multiplier<input name="placed_salary_floor_multiplier" type="number" min="1" step="0.05" placeholder="e.g. 1.25"></label><label>Dream-company threshold (LPA)<input name="dream_company_min_ctc_lpa" type="number" min="0" step="0.1" placeholder="e.g. 12"></label></div><label class="check-label"><input name="block_if_placed" type="checkbox"> Block already placed students unless an exception applies</label><label class="check-label"><input name="internship_offers_do_not_block" type="checkbox"> Internship opportunities do not consume placement-offer limits</label><label class="check-label"><input name="dream_company_exception" type="checkbox"> Allow dream-company exception at/above the configured threshold</label><button class="button button-primary button-full">Save policy</button></form>`);}
  function openCustomFieldForm(){openModal(`<span class="section-kicker">Custom institution data</span><h2>Add custom student field</h2><form id="custom-field-form" class="form-stack"><label>Field label<input name="label" required placeholder="University Registration No."></label><label>Field key<input name="field_key" required placeholder="university_registration_no"></label><div class="form-two"><label>Field type<select name="field_type"><option value="text">Text</option><option value="number">Number</option><option value="select">Select</option><option value="boolean">Yes / No</option></select></label><label class="check-label"><input type="checkbox" name="required"> Required</label></div><label>Options <span class="field-help">Comma separated for select fields</span><input name="options"></label><button class="button button-primary button-full">Add custom field</button></form>`);}
  function openThreadForm(){ const recruiters=state.enterpriseRecruiters||[]; openModal(`<span class="section-kicker">Recruiter communication</span><h2>Start discussion thread</h2><form id="thread-form" class="form-stack">${state.me.role==='institution_admin'?`<label>Recruiter<select name="recruiter_profile_id"><option value="">Select recruiter…</option>${recruiters.map(r=>`<option value="${r.id}">${esc(r.company_name||'Company')} · ${esc(r.full_name||'Recruiter')}</option>`).join('')}</select></label>`:''}<label>Subject<input name="subject" required placeholder="2027 campus drive coordination"></label><button class="button button-primary button-full">Create thread</button></form>`); }
  async function openThread(id){const msgs=await api(`/enterprise/communications/${id}/messages`);openModal(`<span class="section-kicker">Placement communication</span><h2>Conversation</h2><p class="form-intro">Keep recruiter and placement-office decisions, instructions and supporting documents in one auditable thread.</p><div class="message-thread">${msgs.length?msgs.map(m=>`<article class="message-bubble ${m.sender_user_id===state.me.id?'own':''}"><strong>${esc(m.sender_email)}</strong><p>${esc(m.message)}</p>${m.has_attachment?`<button class="attachment-chip" data-action="download-thread-attachment" data-id="${m.id}" data-value="${id}">${navIcon('documents')}<span>${esc(m.attachment_filename||'Attachment')}</span><small>${m.attachment_size?`${Math.max(1,Math.round(m.attachment_size/1024))} KB`:''}</small></button>`:''}<small>${fmtDateTime(m.created_at)}</small></article>`).join(''):'<p>No messages yet.</p>'}</div><div class="communication-compose"><form id="thread-message-form" class="form-stack"><input type="hidden" name="thread_id" value="${id}"><label>Message<textarea name="message" rows="3" required placeholder="Add an instruction, decision or update…"></textarea></label><button class="button button-primary button-full">Send message</button></form><form id="thread-attachment-form" class="form-stack attachment-form"><input type="hidden" name="thread_id" value="${id}"><label>Supporting document<input id="thread-attachment-file" type="file" accept=".pdf,.docx,.xlsx,.csv,.txt,.png,.jpg,.jpeg" required></label><label>Document note<input name="message" maxlength="500" placeholder="e.g. Assessment schedule and candidate instructions"></label><button class="button button-secondary button-full">Attach document</button></form></div>`);}
  async function openPipeline(id){
    const stages=await api(`/enterprise/drives/${id}/pipeline`);
    const canEdit=state.me?.role==='institution_admin';
    const stageList=stages.length
      ? `<div class="pipeline-stage-list">${stages.map((s,i)=>`<div class="pipeline-stage"><span>${String(i+1).padStart(2,'0')}</span><div><strong>${esc(s.name)}</strong><small>${esc(s.stage_type)}</small></div>${s.is_terminal?'<b>Final</b>':''}</div>`).join('')}</div>`
      : emptyState('PL','No pipeline stages','The placement office has not configured stages for this drive yet.');
    const controls=canEdit
      ? `<form id="pipeline-stage-form" class="form-stack"><input type="hidden" name="drive_id" value="${id}"><div class="form-two"><label>New stage name<input name="name" required></label><label>Stage type<select name="stage_type"><option value="screening">Screening</option><option value="assessment">Assessment</option><option value="interview">Interview</option><option value="offer">Offer</option><option value="custom">Custom</option></select></label></div><button class="button button-secondary button-full">Add stage</button></form>`
      : `<div class="note-box"><strong>Institution-controlled pipeline</strong><p>Pipeline structure is controlled by the institution placement office. Recruiters can review stages and move authorized applicants, but cannot alter the institution-owned stage design.</p></div>`;
    openModal(`<span class="section-kicker">Drive pipeline</span><h2>Screening & interview stages</h2>${stageList}${controls}`);
  }
  function openEvaluation(id){openModal(`<span class="section-kicker">Human interview assessment</span><h2>Structured evaluation</h2><form id="interview-evaluation-form" class="form-stack"><input type="hidden" name="interview_id" value="${id}"><div class="form-two"><label>Technical knowledge /10<input name="technical_knowledge" type="number" min="0" max="10"></label><label>Communication /10<input name="communication" type="number" min="0" max="10"></label></div><div class="form-two"><label>Problem solving /10<input name="problem_solving" type="number" min="0" max="10"></label><label>Role fit /10<input name="role_fit" type="number" min="0" max="10"></label></div><label>Recommendation<select name="recommendation"><option value="Proceed">Proceed</option><option value="Hold">Hold</option><option value="Reject">Reject</option></select></label><label>Human notes<textarea name="notes" rows="4"></textarea></label><button class="button button-primary button-full">Save human evaluation</button></form>`);}
  function openInterviewManage(id){ const rows=[...(state.recruiterInterviews||[]),...(state.enterpriseInterviews||[])]; const i=rows.find(x=>x.id===id); if(!i){toast('Interview unavailable','Refresh the interview workspace and try again.','error');return;} openModal(`<span class="section-kicker">Interview operations</span><h2>Manage ${esc(i.round_name)}</h2><p class="form-intro">Reschedule the slot, update attendance, or record the round result. Human evaluation remains separate.</p><form id="interview-manage-form" class="form-stack"><input type="hidden" name="interview_id" value="${esc(i.id)}"><div class="form-two"><label>Date & time<input name="scheduled_at" type="datetime-local" value="${esc(toDateTimeLocal(i.scheduled_at))}" required></label><label>Mode<select name="mode"><option value="online" ${i.mode==='online'?'selected':''}>Online</option><option value="offline" ${i.mode==='offline'?'selected':''}>On campus / offline</option><option value="hybrid" ${i.mode==='hybrid'?'selected':''}>Hybrid</option></select></label></div><div class="form-two"><label>Venue<input name="venue" value="${esc(i.venue||'')}"></label><label>Meeting URL<input name="meeting_url" type="url" value="${esc(i.meeting_url||'')}"></label></div><div class="form-two"><label>Interviewer<input name="interviewer" value="${esc(i.interviewer||'')}"></label><label>Student slot<input name="student_slot" value="${esc(i.student_slot||'')}"></label></div><div class="form-three"><label>Status<select name="status"><option value="scheduled" ${i.status==='scheduled'?'selected':''}>Scheduled</option><option value="rescheduled" ${i.status==='rescheduled'?'selected':''}>Rescheduled</option><option value="completed" ${i.status==='completed'?'selected':''}>Completed</option><option value="cancelled" ${i.status==='cancelled'?'selected':''}>Cancelled</option></select></label><label>Attendance<select name="attendance_status"><option value="pending" ${i.attendance_status==='pending'?'selected':''}>Pending</option><option value="present" ${i.attendance_status==='present'?'selected':''}>Present</option><option value="absent" ${i.attendance_status==='absent'?'selected':''}>Absent</option></select></label><label>Result<select name="result"><option value="pending" ${i.result==='pending'?'selected':''}>Pending</option><option value="proceed" ${i.result==='proceed'?'selected':''}>Proceed</option><option value="hold" ${i.result==='hold'?'selected':''}>Hold</option><option value="reject" ${i.result==='reject'?'selected':''}>Reject</option><option value="passed" ${i.result==='passed'?'selected':''}>Passed</option><option value="failed" ${i.result==='failed'?'selected':''}>Failed</option></select></label></div><label>Instructions<textarea name="instructions" rows="4">${esc(i.instructions||'')}</textarea></label><button class="button button-primary button-full">Save interview update</button></form>`); }
  function openOfferLetterForm(id){openModal(`<span class="section-kicker">Offer document</span><h2>Upload offer letter</h2><p class="form-intro">Attach the formal PDF so the authorized student, recruiter and placement team can access the same controlled document.</p><form id="offer-letter-form" class="form-stack"><input type="hidden" name="offer_id" value="${esc(id)}"><label>Offer letter PDF<input id="offer-letter-file" type="file" accept="application/pdf,.pdf" required></label><small class="field-help">PDF only · maximum 8 MB</small><button class="button button-primary button-full">Upload offer letter</button></form>`); }

  async function openNotificationPreferences(){const p=await api('/enterprise/notification-preferences');openModal(`<span class="section-kicker">Notifications</span><h2>Notification preferences</h2><form id="notification-preferences-form" class="form-stack"><label class="toggle-row"><span><strong>In-app notifications</strong><small>Placement events inside PlaceAI</small></span><input type="checkbox" name="in_app" ${p.in_app?'checked':''}></label><div class="note-box"><strong>External delivery</strong><p>Email and other external alerts are not available yet. In-app notifications remain active.</p></div><button class="button button-primary button-full">Save preferences</button></form>`);}

  async function authorizedFile(path){
    if(!state.token)await refreshSession();
    const request=()=>fetch(path,{headers:{Authorization:`Bearer ${state.token}`},credentials:'include'});
    let response=await request();
    if(response.status===401&&await refreshSession())response=await request();
    return response;
  }
  async function downloadAuthorized(path,filename){const r=await authorizedFile(path);if(!r.ok){let d='Download failed';try{d=(await r.json()).detail||d}catch{}throw new Error(d)}const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename||'placeai-export';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);}

  // Enterprise action handlers are intentionally separate from the legacy handler so the
  // original working flows remain untouched.
  document.addEventListener('click',async e=>{
    const el=e.target.closest('[data-action]');if(!el)return;const a=el.dataset.action,id=el.dataset.id,val=el.dataset.value;
    try{
      if(a==='mark-notifications-read'){await api('/enterprise/notifications/read-all',{method:'POST'});toast('Notifications marked as read');await renderNotifications();}
      else if(a==='open-notification'){await api(`/enterprise/notifications/${id}/read`,{method:'PATCH'});await updateNotificationBadge();await navigate(notificationTarget(val));}
      else if(a==='notification-preferences')await openNotificationPreferences();
      else if(a==='assistant-suggestion'){const input=$('#assistant-form textarea');if(input){input.value=val;input.focus();}}
      else if(a==='view-pipeline')await openPipeline(id);
      else if(a==='open-interview-form')openInterviewForm();
      else if(a==='manage-interview')openInterviewManage(id);
      else if(a==='evaluate-interview')openEvaluation(id);
      else if(a==='upload-offer-letter')openOfferLetterForm(id);
      else if(a==='download-offer-letter'){try{await downloadAuthorized(`/enterprise/offers/${id}/letter`,'PlaceAI-offer-letter.pdf')}catch(err){toast('Offer letter unavailable',err.message,'error')}}
      else if(a==='open-offer-form')openOfferForm();
      else if(a==='student-offer-decision'){await api(`/enterprise/offers/${id}`,{method:'PATCH',body:JSON.stringify({status:val})});toast('Offer decision saved');navigate('offers');}
      else if(a==='open-attendance-form')openAttendanceForm();
      else if(a==='show-attendance-qr'){
        openModal(`<span class="section-kicker">QR attendance</span><h2>Student check-in QR</h2><p class="form-intro">Students scan this while signed in to PlaceAI. The QR uses the same host that opened this workspace, so it also works from a phone when the site is reachable there.</p><div class="qr-frame" id="attendance-qr-frame"><div class="qr-loading"><span class="loader"></span><span>Generating secure QR…</span></div></div><p class="form-intro qr-help">Keep this dialog open during check-in. Students must use an account linked to this institution.</p>`);
        const r=await fetch(`/enterprise/attendance/sessions/${id}/qr`,{headers:{Authorization:`Bearer ${state.token}`}});
        const frame=$('#attendance-qr-frame');
        if(!r.ok){let detail='Could not generate the QR code.';try{detail=(await r.json()).detail||detail}catch{}if(frame)frame.innerHTML=`<div class="qr-error"><strong>QR unavailable</strong><span>${esc(detail)}</span></div>`;throw new Error(detail);}
        const blob=await r.blob();
        const u=URL.createObjectURL(blob);
        if(frame)frame.innerHTML=`<img src="${u}" alt="Student attendance check-in QR code">`;
        setTimeout(()=>URL.revokeObjectURL(u),60000);
      }
      else if(a==='open-announcement-form')openAnnouncementForm();
      else if(a==='open-policy-form')openPolicyForm();
      else if(a==='open-custom-field-form')openCustomFieldForm();
      else if(a==='open-thread-form')openThreadForm();
      else if(a==='open-thread')await openThread(id);
      else if(a==='download-thread-attachment')await downloadAuthorized(`/enterprise/communications/${val}/messages/${id}/attachment`,'placeai-attachment');
      else if(a==='download-report')await downloadAuthorized(`/enterprise/reports/${id}.${val}`,`${id}.${val}`);
      else if(a==='view-vault-document'){await viewVaultFile(id,el.dataset.filename);}
      else if(a==='download-vault-document')await downloadAuthorized(`/enterprise/documents/${id}/download`,el.dataset.filename||'student-document');
      else if(a==='review-profile-change'){await api(`/enterprise/profile-change-requests/${id}`,{method:'PATCH',body:JSON.stringify({status:val})});toast(`Change ${val}`);navigate('approvals');}
    }catch(err){toast('Action failed',err.message,'error');}
  });

  document.addEventListener('change',async e=>{
    try{
      if(e.target.classList.contains('offer-status-select')&&e.target.value){await api(`/enterprise/offers/${e.target.dataset.id}`,{method:'PATCH',body:JSON.stringify({status:e.target.value})});toast('Offer status updated');navigate('offers');}
      else if(e.target.classList.contains('incident-status-select')&&e.target.value){await api(`/enterprise/incidents/${e.target.dataset.id}`,{method:'PATCH',body:JSON.stringify({status:e.target.value})});toast('Incident status updated');navigate('incidents');}
    }catch(err){toast('Update failed',err.message,'error');}
  });

  document.addEventListener('submit',async e=>{
    const f=e.target;if(!['assistant-form','document-upload-form','verification-profile-form','authorization-letter-form','enterprise-interview-form','enterprise-offer-form','attendance-session-form','announcement-form','policy-form','custom-field-form','thread-form','thread-message-form','thread-attachment-form','pipeline-stage-form','interview-evaluation-form','incident-form','notification-preferences-form'].includes(f.id))return;
    e.preventDefault();const fd=new FormData(f);const o=Object.fromEntries(fd.entries());
    try{
      if(f.id==='assistant-form'){const transcript=$('#assistant-transcript');transcript.insertAdjacentHTML('beforeend',`<div class="assistant-message user"><strong>You</strong><p>${esc(o.message)}</p></div><div class="assistant-message system pending"><strong>PlaceAI Assistant</strong><p>Reviewing your authorized placement context…</p></div>`);const r=await api('/ai/assistant',{method:'POST',body:JSON.stringify({message:o.message})});transcript.querySelector('.pending')?.remove();transcript.insertAdjacentHTML('beforeend',`<div class="assistant-message system"><strong>PlaceAI Assistant</strong><p>${esc(r.answer)}</p><small>${esc(r.guardrail)}</small></div>`);f.reset();transcript.scrollTop=transcript.scrollHeight;}
      else if(f.id==='document-upload-form'){const file=$('#student-document-file')?.files[0];if(!file)throw new Error('Choose a document first');const body=new FormData();body.append('file',file);await api(`/enterprise/documents?document_type=${encodeURIComponent(o.document_type)}&visibility=${encodeURIComponent(o.visibility)}`,{method:'POST',body});toast('Document uploaded');navigate('documents');}
      else if(f.id==='verification-profile-form'){const data={...o,past_college_relationships:String(o.past_college_relationships||'').split(',').map(x=>x.trim()).filter(Boolean),previous_successful_placements:o.previous_successful_placements?Number(o.previous_successful_placements):0};await api('/recruiters/profile',{method:'PUT',body:JSON.stringify(data)});toast('Company evidence saved');navigate('verification');}
      else if(f.id==='authorization-letter-form'){const file=$('#authorization-letter-file')?.files[0];if(!file)throw new Error('Choose the authorization letter PDF');const body=new FormData();body.append('file',file);await api('/enterprise/company-verification/authorization-letter',{method:'POST',body});toast('Authorization evidence uploaded');navigate('verification');}
      else if(f.id==='enterprise-interview-form'){const data={...o,scheduled_at:new Date(o.scheduled_at).toISOString()};await api('/enterprise/interviews',{method:'POST',body:JSON.stringify(data)});closeModal();toast('Interview scheduled');navigate('interviews');}
      else if(f.id==='interview-manage-form'){const data={scheduled_at:new Date(o.scheduled_at).toISOString(),mode:o.mode,venue:o.venue||null,meeting_url:o.meeting_url||null,interviewer:o.interviewer||null,student_slot:o.student_slot||null,instructions:o.instructions||null,status:o.status,attendance_status:o.attendance_status,result:o.result};await api(`/enterprise/interviews/${o.interview_id}`,{method:'PATCH',body:JSON.stringify(data)});closeModal();toast('Interview updated');navigate('interviews');}
      else if(f.id==='offer-letter-form'){const file=$('#offer-letter-file')?.files[0];if(!file)throw new Error('Choose the offer-letter PDF');const body=new FormData();body.append('file',file);await api(`/enterprise/offers/${o.offer_id}/letter`,{method:'POST',body});closeModal();toast('Offer letter uploaded');navigate('offers');}
      else if(f.id==='enterprise-offer-form'){const data={...o,ctc_lpa:o.ctc_lpa?Number(o.ctc_lpa):null,fixed_pay_lpa:o.fixed_pay_lpa?Number(o.fixed_pay_lpa):null,variable_pay_lpa:o.variable_pay_lpa?Number(o.variable_pay_lpa):null,internship_stipend:o.internship_stipend?Number(o.internship_stipend):null,joining_date:o.joining_date?new Date(o.joining_date).toISOString():null};await api('/enterprise/offers',{method:'POST',body:JSON.stringify(data)});closeModal();toast('Offer created');navigate('offers');}
      else if(f.id==='attendance-session-form'){const data={...o,starts_at:o.starts_at?new Date(o.starts_at).toISOString():null,closes_at:o.closes_at?new Date(o.closes_at).toISOString():null};await api('/enterprise/attendance/sessions',{method:'POST',body:JSON.stringify(data)});closeModal();toast('Attendance session created');navigate('attendance');}
      else if(f.id==='announcement-form'){const vals=String(o.audience_values||'').split(',').map(x=>x.trim()).filter(Boolean);const audience_value=o.audience_type==='branch'?{branches:vals}:o.audience_type==='batch'?{graduation_years:vals.map(Number).filter(Boolean)}:{};await api('/enterprise/announcements',{method:'POST',body:JSON.stringify({title:o.title,body:o.body,audience_type:o.audience_type,audience_value,priority:o.priority})});closeModal();toast('Announcement published');navigate('announcements');}
      else if(f.id==='policy-form'){const rules={};if(o.max_offers_per_student)rules.max_offers_per_student=Number(o.max_offers_per_student);if(o.min_next_offer_lpa)rules.min_next_offer_lpa=Number(o.min_next_offer_lpa);if(o.placed_salary_floor_multiplier)rules.placed_salary_floor_multiplier=Number(o.placed_salary_floor_multiplier);if(o.dream_company_min_ctc_lpa)rules.dream_company_min_ctc_lpa=Number(o.dream_company_min_ctc_lpa);if(fd.has('block_if_placed'))rules.block_if_placed=true;if(fd.has('internship_offers_do_not_block'))rules.internship_offers_do_not_block=true;if(fd.has('dream_company_exception'))rules.dream_company_exception=true;await api('/enterprise/policies',{method:'POST',body:JSON.stringify({policy_key:o.policy_key,name:o.name,description:o.description||null,rules,is_active:true})});closeModal();toast('Placement policy created');navigate('policies');}
      else if(f.id==='custom-field-form'){await api('/enterprise/custom-fields',{method:'POST',body:JSON.stringify({label:o.label,field_key:o.field_key,field_type:o.field_type,required:fd.has('required'),options:String(o.options||'').split(',').map(x=>x.trim()).filter(Boolean),entity_type:'student'})});closeModal();toast('Custom field added');navigate('custom-fields');}
      else if(f.id==='thread-form'){await api('/enterprise/communications',{method:'POST',body:JSON.stringify({recruiter_profile_id:o.recruiter_profile_id||null,subject:o.subject})});closeModal();toast('Discussion thread created');navigate('communications');}
      else if(f.id==='thread-message-form'){await api(`/enterprise/communications/${o.thread_id}/messages`,{method:'POST',body:JSON.stringify({message:o.message})});toast('Message sent');await openThread(o.thread_id);}
      else if(f.id==='thread-attachment-form'){const file=$('#thread-attachment-file')?.files[0];if(!file)throw new Error('Choose a document first');const body=new FormData();body.append('file',file);const note=String(o.message||'').trim();await api(`/enterprise/communications/${o.thread_id}/attachments?message=${encodeURIComponent(note||'Shared a placement document.')}`,{method:'POST',body});toast('Document attached');await openThread(o.thread_id);}
      else if(f.id==='pipeline-stage-form'){await api(`/enterprise/drives/${o.drive_id}/pipeline`,{method:'POST',body:JSON.stringify({name:o.name,stage_type:o.stage_type})});toast('Pipeline stage added');await openPipeline(o.drive_id);}
      else if(f.id==='interview-evaluation-form'){const data={technical_knowledge:o.technical_knowledge?Number(o.technical_knowledge):null,communication:o.communication?Number(o.communication):null,problem_solving:o.problem_solving?Number(o.problem_solving):null,role_fit:o.role_fit?Number(o.role_fit):null,recommendation:o.recommendation,notes:o.notes};await api(`/enterprise/interviews/${o.interview_id}/evaluation`,{method:'PUT',body:JSON.stringify(data)});closeModal();toast('Human evaluation saved');navigate('interviews');}
      else if(f.id==='incident-form'){await submitIssueReport(fd);toast('Incident report submitted');navigate('incidents');}
      else if(f.id==='notification-preferences-form'){await api('/enterprise/notification-preferences',{method:'PUT',body:JSON.stringify({in_app:fd.has('in_app'),email:fd.has('email'),whatsapp:fd.has('whatsapp'),sms:fd.has('sms'),high_priority_only_external:fd.has('high_priority_only_external')})});closeModal();toast('Notification preferences saved');}
    }catch(err){apiErrors.applyToForm(f,err);toast('Could not complete request',err.message,'error');}
  });

  // Ctrl/Cmd + K command palette for fast role-scoped navigation.
  function commandPaletteCopy(){
    const role=state.me?.role;
    if(role==='student')return {placeholder:'Search opportunities, applications, interviews…',hint:'Search your opportunities, applications, interviews and placement activity.'};
    if(role==='recruiter')return {placeholder:'Search jobs, candidates, interviews…',hint:'Search your jobs, authorized candidates, interviews and hiring activity.'};
    if(role==='institution_admin')return {placeholder:'Search students, recruiters, jobs, drives…',hint:'Search authorized students, recruiters, campus jobs and placement drives.'};
    if(role==='platform_admin')return {placeholder:'Search institutions, registrations, access requests…',hint:'Search platform records available to your admin workspace.'};
    return {placeholder:'Search PlaceAI…',hint:'Search the records available in your workspace.'};
  }
  function renderCommandHint(){
    const copy=commandPaletteCopy();
    const input=$('#command-search');
    if(input)input.placeholder=copy.placeholder;
    const results=$('#command-results');
    if(results)results.innerHTML=`<div class="command-hint">${esc(copy.hint)}</div>`;
  }
  function openCommandPalette(){ const p=$('#command-palette');if(!p)return;p.classList.remove('hidden');const input=$('#command-search');input.value='';renderCommandHint();setTimeout(()=>input.focus(),20); }
  function closeCommandPalette(){ $('#command-palette')?.classList.add('hidden'); }
  document.addEventListener('keydown',e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openCommandPalette();}
    if(e.key==='Tab') trapModalTab(e);
    if(e.key==='Escape'){
      if(!$('#command-palette')?.classList.contains('hidden')) closeCommandPalette();
      else if(!$('#generic-modal')?.classList.contains('hidden')) closeModal();
      else if(!$('#auth-overlay')?.classList.contains('hidden')) closeAuth();
      else setAccountDrawerOpen(false, true);
    }
  });
  document.addEventListener('click',e=>{if(e.target.closest('[data-action="open-command-palette"]'))openCommandPalette();if(e.target.closest('[data-action="close-command-palette"]'))closeCommandPalette();const hit=e.target.closest('[data-command-view]');if(hit){closeCommandPalette();navigate(hit.dataset.commandView);}});
  let commandTimer=null;document.addEventListener('input',e=>{if(e.target.id!=='command-search')return;clearTimeout(commandTimer);commandTimer=setTimeout(async()=>{const q=e.target.value.trim();if(!q){renderCommandHint();return;}try{const rows=await api(`/enterprise/search?q=${encodeURIComponent(q)}`);$('#command-results').innerHTML=rows.length?rows.map(x=>`<button class="command-result" data-command-view="${esc(x.view)}"><span class="command-result-icon">${esc((x.type||'?').slice(0,2).toUpperCase())}</span><span><strong>${esc(x.title)}</strong><small>${esc(x.subtitle||'')}</small></span><em>${esc(x.type||'record')}</em></button>`).join(''):'<div class="command-hint">No matching workspace records.</div>';}catch(err){$('#command-results').innerHTML=`<div class="command-hint">${esc(err.message)}</div>`;}},180);});


  async function handleResetToken(){const params=new URLSearchParams(location.search);const token=params.get('reset_token');if(!token)return false;const cleanUrl=new URL(location.href);cleanUrl.searchParams.delete('reset_token');history.replaceState({},'',cleanUrl.pathname+cleanUrl.search);showAuth('login');openModal(`<span class="section-kicker">Account recovery</span><h2>Set a new password</h2><form id="reset-password-form" class="form-stack"><input type="hidden" name="token" value="${esc(token)}"><label>New password<input type="password" name="new_password" minlength="12" required></label><button class="button button-primary button-full">Reset password</button></form>`);const form=$('#reset-password-form');form.addEventListener('submit',async e=>{e.preventDefault();const fd=new FormData(form);try{await api('/auth/reset-password',{method:'POST',body:JSON.stringify(Object.fromEntries(fd.entries()))},false);closeModal();history.replaceState({},'',location.pathname);toast('Password reset','You can now sign in with the new password.');showAuth('login');}catch(err){apiErrors.applyToForm(form,err);toast('Reset failed',err.message,'error')}});return true;}

  (async()=>{trackPageView(location.pathname);await handleResetToken();await bootWorkspace();})();
})();
