(() => {
  'use strict';
  if (window.__PLACEAI_PRODUCTION_BOOTSTRAP__) return;
  window.__PLACEAI_PRODUCTION_BOOTSTRAP__ = true;

  const styles = [
    '/static/api-errors.css',
    '/static/access-portal.css?v=20261202-sidebar-art',
    '/static/ui-fixes.css',
    '/static/account-security.css?v=20261202-authenticator-button',
    '/static/workspace-experience.css',
    '/static/workspace-topnav.css?v=20261202-blue-surfaces',
    '/static/labs.css?v=20261205-independent-assessment2',
    '/static/logo-palette-lock.css?v=20261202-sidebar-art'
  ];
  for (const href of styles) {
    if (document.querySelector(`link[href="${href}"]`)) continue;
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    document.head.appendChild(link);
  }

  // Keep the logo palette as the final cascade layer even when legacy feature
  // styles live later in the body or workspace styles are injected dynamically.
  const paletteHref = '/static/logo-palette-lock.css?v=20261202-sidebar-art';
  const paletteLink = document.querySelector(`link[href="${paletteHref}"]`);
  if (paletteLink && document.body) document.body.appendChild(paletteLink);

  const scripts = [
    '/static/workspace-runtime.js?v=20261124-workspace-guide1',
    '/static/api-errors.js',
    '/static/auth-protection.js?v=20261202-authenticator-button',
    '/static/access-portal.js?v=20261202-login-art',
    '/static/ui-state-fixes.js?v=20261202-account-routing',
    '/static/account-security.js',
    '/static/provisioning-password-fix.js',
    '/static/release-ux-fixes.js',
    '/static/integration-readiness.js',
    '/static/ai-readiness.js',
    '/static/workspace-experience.js?v=20261123-student-guidance1',
    '/static/legal-links.js?v=20261202-account-routing',
    '/static/career-roadmap.js?v=20261123-student-guidance1',
    '/static/app-core.js?v=20261205-independent-assessment2'
  ];

  const loadNext = (index) => {
    if (index >= scripts.length) return;
    const candidateSrc = new URL(scripts[index], document.baseURI).href;
    // Cache-version queries identify releases, not distinct executable modules.
    // The Python shell may already have scheduled another version of this asset.
    const candidateUrl = new URL(candidateSrc);
    const existing = [...document.scripts].find(script => {
      if (!script.src) return false;
      const url = new URL(script.src, document.baseURI);
      return url.origin === candidateUrl.origin && url.pathname === candidateUrl.pathname;
    });
    if (existing) {
      const state = existing.dataset.placeaiLoaderState;
      const parsedBeforeLoader = document.readyState !== 'loading' && !existing.async && existing !== document.currentScript;
      const alreadySettled = state === 'loaded' || state === 'error' || existing.readyState === 'complete' || (!state && (document.readyState === 'complete' || parsedBeforeLoader));
      if (alreadySettled) {
        loadNext(index + 1);
        return;
      }
      const settle = () => {
        existing.removeEventListener('load', settle);
        existing.removeEventListener('error', settle);
        loadNext(index + 1);
      };
      existing.addEventListener('load', settle, {once: true});
      existing.addEventListener('error', settle, {once: true});
      if (existing.readyState === 'complete') settle();
      return;
    }
    const script = document.createElement('script');
    script.src = scripts[index];
    script.async = false;
    script.dataset.placeaiLoaderState = 'loading';
    script.onload = () => {
      script.dataset.placeaiLoaderState = 'loaded';
      loadNext(index + 1);
    };
    script.onerror = () => {
      script.dataset.placeaiLoaderState = 'error';
      console.error(`PlaceAI production asset failed to load: ${scripts[index]}`);
      loadNext(index + 1);
    };
    document.head.appendChild(script);
  };

  loadNext(0);
})();
