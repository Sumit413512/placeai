(() => {
  'use strict';

  const originalFetch = window.fetch.bind(window);
  const inflight = new Map();
  const shortCache = new Map();
  const CACHE_MS = 1200;
  const CACHEABLE = new Set([
    '/ai/status',
    '/students/profile',
    '/students/resume',
    '/enterprise/notifications',
    '/enterprise/student-campus-status'
  ]);
  let refreshPromise = null;
  let latestResume = null;

  function requestParts(input, init = {}) {
    const request = input instanceof Request ? input : null;
    const rawUrl = request ? request.url : String(input || '');
    const url = new URL(rawUrl, location.origin);
    const method = String(init.method || request?.method || 'GET').toUpperCase();
    const headers = new Headers(init.headers || request?.headers || {});
    const auth = headers.get('authorization') || '';
    return { url, method, auth };
  }

  function keyFor(parts) {
    return `${parts.method}:${parts.url.pathname}${parts.url.search}:${parts.auth}`;
  }

  function rememberResume(response, pathname) {
    if (pathname !== '/students/resume' || !response.ok) return;
    response.clone().json().then(data => {
      latestResume = data;
      enhanceResumeSkills();
    }).catch(() => {});
  }

  window.fetch = async function placeAIFetch(input, init = {}) {
    const parts = requestParts(input, init);
    const key = keyFor(parts);

    if (parts.url.pathname === '/auth/refresh') {
      if (refreshPromise) return (await refreshPromise).clone();
      refreshPromise = originalFetch(input, init)
        .then(response => response)
        .finally(() => { setTimeout(() => { refreshPromise = null; }, 0); });
      return (await refreshPromise).clone();
    }

    const cacheable = parts.method === 'GET' && CACHEABLE.has(parts.url.pathname);
    if (cacheable) {
      const cached = shortCache.get(key);
      if (cached && Date.now() - cached.at < CACHE_MS) return cached.response.clone();
      if (inflight.has(key)) return (await inflight.get(key)).clone();
      const promise = originalFetch(input, init).then(response => {
        if (response.ok) shortCache.set(key, { at: Date.now(), response: response.clone() });
        rememberResume(response, parts.url.pathname);
        return response;
      }).finally(() => inflight.delete(key));
      inflight.set(key, promise);
      return (await promise).clone();
    }

    const response = await originalFetch(input, init);
    rememberResume(response, parts.url.pathname);
    return response;
  };

  function enhanceResumeSkills() {
    const skills = latestResume?.ai_parsed_data?.skills;
    if (!Array.isArray(skills) || !skills.length) return;
    const boxes = [...document.querySelectorAll('.ai-box')];
    const parsedBox = boxes.find(box => {
      const header = box.querySelector('.ai-box-head span');
      return header && /PARSED R[ÉE]SUM[ÉE] DATA/i.test(header.textContent || '');
    });
    if (!parsedBox) return;
    const container = parsedBox.querySelector('.skill-tags');
    if (!container || container.dataset.allSkills === 'true') return;
    container.textContent = '';
    for (const skill of skills) {
      const value = String(skill || '').trim();
      if (!value) continue;
      const chip = document.createElement('span');
      chip.className = 'skill-tag';
      chip.textContent = value;
      container.appendChild(chip);
    }
    container.dataset.allSkills = 'true';
  }

  function setEarlyAccountDrawerOpen(open) {
    const drawer = document.querySelector('#account-drawer');
    const backdrop = document.querySelector('#account-drawer-backdrop');
    const trigger = document.querySelector('.account-trigger');
    drawer?.classList.toggle('hidden', !open);
    backdrop?.classList.toggle('hidden', !open);
    drawer?.setAttribute('aria-hidden', open ? 'false' : 'true');
    trigger?.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  document.addEventListener('click', event => {
    if (window.__PLACEAI_APP_CORE_INTERACTIONS_READY__) return;
    const action = event.target.closest?.('[data-action]');
    if (!action) return;
    const name = action.dataset.action;
    if (name === 'toggle-account-drawer') {
      const drawer = document.querySelector('#account-drawer');
      setEarlyAccountDrawerOpen(Boolean(drawer?.classList.contains('hidden')));
      return;
    }
    if (name === 'close-account-drawer') {
      setEarlyAccountDrawerOpen(false);
      return;
    }
    if (name === 'logout' && !document.querySelector('#account-drawer')?.classList.contains('hidden')) {
      event.preventDefault();
      window.fetch('/auth/logout', {method:'POST', credentials:'include'})
        .finally(() => { location.href = '/'; });
    }
  });

  function loadScriptOnce(src, datasetKey) {
    if ([...document.scripts].some(script => script.src === new URL(src, document.baseURI).href)) return;
    const script = document.createElement('script');
    script.src = src;
    script.async = false;
    script.dataset[datasetKey] = '';
    document.head.appendChild(script);
  }

  function loadInstitutionAccessWorkspace() {
    loadScriptOnce('/static/institution-access.js', 'placeaiInstitutionAccess');
  }

  function loadSiteRefresh() {
    loadScriptOnce('/static/site-refresh.js', 'placeaiSiteRefresh');
  }

  const observer = new MutationObserver(() => enhanceResumeSkills());
  observer.observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', enhanceResumeSkills, { once: true });
  loadSiteRefresh();
})();
