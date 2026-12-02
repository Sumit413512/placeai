(() => {
  function initFeatureCarousel() {
    const root = document.querySelector('[data-feature-carousel]');
    if (!root || root.dataset.ready === '1') return;
    root.dataset.ready = '1';

    const slides = [...root.querySelectorAll('[data-feature-slide]')];
    const tabs = [...root.querySelectorAll('[data-feature-tab]')];
    const dots = [...root.querySelectorAll('[data-feature-dot]')];
    if (!slides.length) return;

    let active = 0;
    const show = index => {
      active = (index + slides.length) % slides.length;
      slides.forEach((slide, i) => {
        const on = i === active;
        slide.hidden = !on;
        slide.classList.toggle('is-active', on);
      });
      tabs.forEach((tab, i) => {
        const on = i === active;
        tab.classList.toggle('is-active', on);
        tab.setAttribute('aria-selected', on ? 'true' : 'false');
        tab.tabIndex = on ? 0 : -1;
      });
      dots.forEach((dot, i) => {
        const on = i === active;
        dot.classList.toggle('is-active', on);
        dot.setAttribute('aria-current', on ? 'true' : 'false');
      });
    };

    root.querySelector('[data-feature-prev]')?.addEventListener('click', () => show(active - 1));
    root.querySelector('[data-feature-next]')?.addEventListener('click', () => show(active + 1));
    tabs.forEach(tab => tab.addEventListener('click', () => show(Number(tab.dataset.featureTab))));
    dots.forEach(dot => dot.addEventListener('click', () => show(Number(dot.dataset.featureDot))));
    root.addEventListener('keydown', event => {
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        show(active - 1);
      }
      if (event.key === 'ArrowRight') {
        event.preventDefault();
        show(active + 1);
      }
    });

    let touchX = null;
    root.addEventListener('touchstart', event => {
      touchX = event.changedTouches?.[0]?.clientX ?? null;
    }, {passive:true});
    root.addEventListener('touchend', event => {
      if (touchX == null) return;
      const endX = event.changedTouches?.[0]?.clientX ?? touchX;
      const delta = endX - touchX;
      touchX = null;
      if (Math.abs(delta) < 45) return;
      show(active + (delta < 0 ? 1 : -1));
    }, {passive:true});

    show(0);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFeatureCarousel, {once:true});
  } else {
    initFeatureCarousel();
  }
})();