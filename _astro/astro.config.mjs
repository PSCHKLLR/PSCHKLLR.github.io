import starlight from '@astrojs/starlight';
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://pschkllr.github.io',
  output: 'static',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Project documentation',
      favicon: '/favicon.svg',
      disable404Route: true,
      customCss: ['./src/styles/docs.css'],
      expressiveCode: {
        themes: ['github-dark'],
        styleOverrides: {
          codeBackground: '#18181b',
          borderColor: '#27272a',
          frames: {
            frameBoxShadowCssValue: 'none',
            terminalBackground: '#18181b',
            terminalTitlebarBackground: '#18181b',
            terminalTitlebarBorderBottomColor: '#18181b',
            terminalTitlebarDotsOpacity: '0',
          },
        },
      },
      components: {
        ThemeProvider: './src/components/ThemeProvider.astro',
        ThemeSelect: './src/components/ThemeSelect.astro',
        Header: './src/components/docs/Header.astro',
        Sidebar: './src/components/docs/Sidebar.astro',
        PageTitle: './src/components/docs/PageTitle.astro',
        Pagination: './src/components/docs/Pagination.astro',
      },
      routeMiddleware: './src/route-docs.ts',
      sidebar: [
        { label: 'Project directory', slug: 'docs' },
        {
          label: 'Getting started',
          items: [
            { label: 'Introduction', slug: 'docs/flutter_true_time' },
            { label: 'Installation', slug: 'docs/flutter_true_time/installation' },
            { label: 'Quick start', slug: 'docs/flutter_true_time/quick-start' },
            { label: 'Platform support', slug: 'docs/flutter_true_time/platform-support' },
          ],
        },
        {
          label: 'Core concepts',
          items: [{ label: 'Architecture', slug: 'docs/flutter_true_time/architecture' }],
        },
        {
          label: 'Reference',
          items: [{ label: 'Package statistics', slug: 'docs/flutter_true_time/statistics' }],
        },
        { label: 'Secure Scramble Keypad', slug: 'docs/secure_scramble_keypad' },
        { label: 'Live Note Editor', slug: 'docs/live_note_editor' },
        { label: 'Interactive Sparkline', slug: 'docs/interactive_sparkline_chart' },
        { label: 'KinConnect', slug: 'docs/kinconnect' },
      ],
    }),
  ],
});
