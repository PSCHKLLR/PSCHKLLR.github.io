(function () {
  const root = document.documentElement;
  const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
  const themeColors = Array.from(document.querySelectorAll('meta[name="theme-color"]'));
  const colors = themeColors.map((meta) => meta.content);
  let preference;

  function readPreference() {
    try {
      const value = localStorage.getItem('theme') ?? localStorage.getItem('starlight-theme');
      return value === 'light' || value === 'dark' ? value : 'system';
    } catch {
      return 'system';
    }
  }

  function applyTheme() {
    const theme = preference === 'system' ? (systemTheme.matches ? 'dark' : 'light') : preference;
    root.dataset.theme = theme;
    // The browser chooses the active tag from the OS scheme even for a manual override.
    themeColors.forEach((meta) => { meta.content = colors[theme === 'dark' ? 1 : 0]; });
    return theme;
  }

  function initSectionMenu() {
    const menu = document.getElementById('section-menu');
    const header = menu.closest('header');
    const sections = Array.from(menu.querySelectorAll('a[href^="#"]'), (link) => ({
      link,
      section: document.getElementById(link.hash.slice(1)),
    })).filter(({ section }) => section);
    let current;
    let nextFrame = null;
    let fragmentNavigation = true;
    let clampedSection;

    function updateCurrentSection() {
      nextFrame = null;
      const stickyBottom = getComputedStyle(header).position === 'sticky'
        ? header.getBoundingClientRect().bottom
        : 0;
      const anchorOffset = parseFloat(getComputedStyle(root).scrollPaddingTop) || 0;
      const sectionLine = Math.max(stickyBottom, anchorOffset) + 1;
      const atEnd = window.scrollY > 0 &&
        root.scrollHeight - window.scrollY - window.innerHeight <= 2;

      if (!atEnd) {
        clampedSection = undefined;
      } else if (fragmentNavigation) {
        // Different fragment links can land at the same position near the bottom.
        clampedSection = sections.find(({ link, section }) => {
          if (link.hash !== window.location.hash) return false;
          const top = section.getBoundingClientRect().top;
          return top >= stickyBottom - 1 && top < window.innerHeight;
        });
      }
      fragmentNavigation = false;

      const next = atEnd
        ? (clampedSection ?? sections.at(-1))?.link
        : sections.findLast(({ section }) => section.getBoundingClientRect().top <= sectionLine)?.link;
      if (next === current) return;
      current?.removeAttribute('aria-current');
      next?.setAttribute('aria-current', 'location');
      current = next;
    }

    function scheduleUpdate() {
      if (nextFrame === null) nextFrame = window.requestAnimationFrame(updateCurrentSection);
    }

    function scheduleFragmentUpdate() {
      fragmentNavigation = true;
      scheduleUpdate();
    }

    window.addEventListener('scroll', scheduleUpdate, { passive: true });
    window.addEventListener('resize', scheduleUpdate);
    window.addEventListener('hashchange', scheduleFragmentUpdate);
    window.addEventListener('popstate', scheduleFragmentUpdate);
    window.addEventListener('pageshow', (event) => {
      if (event.persisted) scheduleUpdate();
      else scheduleFragmentUpdate();
    });
    menu.addEventListener('click', (event) => {
      if (event.button !== 0 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const link = event.target.closest('a[href^="#"]');
      if (link && link.hash === window.location.hash) scheduleFragmentUpdate();
    });
    scheduleUpdate();
  }

  preference = readPreference();
  applyTheme();

  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('theme-toggle');
    const selectors = document.querySelectorAll('[data-theme-select]');

    function updateControls() {
      const theme = applyTheme();
      toggle?.setAttribute('aria-checked', String(theme === 'dark'));
      selectors.forEach((select) => { select.value = preference; });
    }

    function setPreference(value) {
      preference = value;
      try {
        localStorage.removeItem('starlight-theme');
        if (value === 'system') localStorage.removeItem('theme');
        else localStorage.setItem('theme', value);
      } catch {
        // Keep the current preference for this page.
      }
      updateControls();
    }

    updateControls();
    if (toggle) {
      toggle.hidden = false;
      toggle.addEventListener('click', () => {
        setPreference(root.dataset.theme === 'dark' ? 'light' : 'dark');
      });
    }
    selectors.forEach((select) => {
      select.closest('label').hidden = false;
      select.addEventListener('change', () => setPreference(select.value));
    });

    function syncPreference() {
      preference = readPreference();
      updateControls();
    }

    systemTheme.addEventListener('change', updateControls);
    window.addEventListener('storage', (event) => {
      if (event.key === 'theme' || event.key === 'starlight-theme' || event.key === null) syncPreference();
    });
    window.addEventListener('pageshow', (event) => {
      if (event.persisted) syncPreference();
    });

    const year = document.getElementById('year');
    if (year) year.textContent = new Date().getFullYear();
    if (document.getElementById('section-menu')) initSectionMenu();
  });
})();
