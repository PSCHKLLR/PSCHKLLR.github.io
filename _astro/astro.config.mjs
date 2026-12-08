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
      sidebar: [{ label: 'Project directory', link: '/docs/' }],
    }),
  ],
});
