(function () {
  const root = document.documentElement;
  const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
  const [lightThemeColor, darkThemeColor] = document.querySelectorAll('meta[name="theme-color"]');
  const themeColors = { light: lightThemeColor.content, dark: darkThemeColor.content };
  let preference = null;

  try {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light' || savedTheme === 'dark') {
      preference = savedTheme;
    }
  } catch {
    // The system theme still works when storage is unavailable.
  }

  function applyTheme() {
    const theme = preference ?? (systemTheme.matches ? 'dark' : 'light');
    root.dataset.theme = theme;
    // The active browser tag is selected by OS preference, even after a manual override.
    lightThemeColor.content = themeColors[theme];
    darkThemeColor.content = themeColors[theme];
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

  applyTheme();

  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('theme-toggle');

    function updateToggle() {
      toggle.setAttribute('aria-checked', String(applyTheme() === 'dark'));
    }

    updateToggle();
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
      updateToggle();
      try {
        localStorage.setItem('theme', preference);
      } catch {
        // Keep the current preference for this page.
      }
    });

    systemTheme.addEventListener('change', updateToggle);
    document.getElementById('year').textContent = new Date().getFullYear();
    initSectionMenu();
  });
})();
