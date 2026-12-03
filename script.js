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
  });
})();
