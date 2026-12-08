import { cp, mkdir } from 'node:fs/promises';

const repository = new URL('../../', import.meta.url);
const publicAssets = new URL('../public/', import.meta.url);
const assets = [
  'apple-touch-icon.png',
  'favicon-32.png',
  'favicon.svg',
  'fonts',
  'script.js',
  'social-preview.png',
  'style.css',
];

await mkdir(publicAssets, { recursive: true });
await Promise.all(
  assets.map((asset) =>
    cp(new URL(asset, repository), new URL(asset, publicAssets), { recursive: true }),
  ),
);

await cp(new URL('../assets/', import.meta.url), publicAssets, { recursive: true });
