import { frameProjectCode, projectSidebar } from './scripts/project-docs.mjs';
import starlight from '@astrojs/starlight';
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://pschkllr.github.io',
  output: 'static',
  trailingSlash: 'always',
  prefetch: false,
  integrations: [
    starlight({
      title: 'Project documentation',
      favicon: '/favicon.svg?v=3',
      head: [
        { tag: 'link', attrs: { rel: 'icon', type: 'image/png', sizes: '32x32', href: '/favicon-32.png?v=3' } },
        { tag: 'link', attrs: { rel: 'apple-touch-icon', sizes: '180x180', href: '/apple-touch-icon.png?v=3' } },
      ],
      disable404Route: true,
      customCss: ['./src/styles/docs.css'],
      expressiveCode: {
        themes: ['github-dark'],
        plugins: [{
          name: 'Focusable code blocks',
          hooks: {
            preprocessMetadata: frameProjectCode,
            postprocessRenderedBlockGroup({ renderedGroupContents }) {
              for (const { renderedBlockAst } of renderedGroupContents) {
                const pre = renderedBlockAst.tagName === 'pre' ? renderedBlockAst
                  : renderedBlockAst.children.find((node) => node.type === 'element' && node.tagName === 'pre');
                if (pre) pre.properties.tabIndex = 0;
              }
            },
          },
        }],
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
      sidebar: projectSidebar([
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
          items: [
            { slug: 'docs/flutter_true_time/architecture' },
            { slug: 'docs/flutter_true_time/configuration' },
            { slug: 'docs/flutter_true_time/offline-and-errors' },
          ],
        },
        {
          label: 'Reference',
          items: [
            { slug: 'docs/flutter_true_time/api' },
            { slug: 'docs/flutter_true_time/examples' },
            { slug: 'docs/flutter_true_time/changelog' },
            { slug: 'docs/flutter_true_time/statistics' },
          ],
        },
        {
          label: 'Getting started',
          items: [
            { label: 'Introduction', slug: 'docs/secure_scramble_keypad' },
            { slug: 'docs/secure_scramble_keypad/installation' },
            { slug: 'docs/secure_scramble_keypad/quick-start' },
            { slug: 'docs/secure_scramble_keypad/platform-support' },
          ],
        },
        {
          label: 'Core concepts',
          items: [
            { label: 'Architecture', slug: 'docs/secure_scramble_keypad/technical-overview' },
            { slug: 'docs/secure_scramble_keypad/configuration' },
            { slug: 'docs/secure_scramble_keypad/customization' },
            { slug: 'docs/secure_scramble_keypad/security-and-privacy' },
            { slug: 'docs/secure_scramble_keypad/lifecycle-and-errors' },
          ],
        },
        {
          label: 'Reference',
          items: [
            { slug: 'docs/secure_scramble_keypad/api' },
            { slug: 'docs/secure_scramble_keypad/examples' },
            { slug: 'docs/secure_scramble_keypad/changelog' },
            { slug: 'docs/secure_scramble_keypad/statistics' },
          ],
        },
        { label: 'Live Note Editor', slug: 'docs/live_note_editor' },
        { label: 'Interactive Sparkline', slug: 'docs/interactive_sparkline_chart' },
        { label: 'KinConnect', slug: 'docs/kinconnect' },
      ]),
    }),
  ],
});
