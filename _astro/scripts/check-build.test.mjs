import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

const repository = new URL('../../', import.meta.url);
const dist = new URL('../dist/', import.meta.url);

test('the standalone home and custom 404 preserve public content and metadata', async () => {
  for (const file of ['index.html', '404.html']) {
    const original = await readFile(new URL(file, repository), 'utf8');
    const built = await readFile(new URL(file, dist), 'utf8');
    assert.ok(built.includes('<link rel="stylesheet" href="/theme.css?v=8" />'), file);
    assert.equal(built.match(/src="\/?script\.js[^"]*"/g)?.length, 1, file);
    const protectedMarkup = original.matchAll(/<title>[^<]+<\/title>|<link rel="canonical"[^>]+>|<meta (?:property="og:[^"]+"|name="twitter:[^"]+")[^>]+>|id="(?:main|projects|about|skills|contact)"/g);
    for (const [markup] of protectedMarkup) assert.ok(built.includes(markup), markup);
  }
});

test('the documentation directory has Starlight chrome and links back to the portfolio', async () => {
  const docs = await readFile(new URL('docs/index.html', dist), 'utf8');
  assert.match(docs, /<h1[^>]*>Project directory<\/h1>/);
  assert.ok(docs.includes('popovertarget="starlight__sidebar"'), 'Starlight sidebar toggle');
  assert.ok(docs.includes('<link rel="stylesheet" href="/theme.css?v=8" />'));
  await readFile(new URL('pagefind/pagefind.js', dist));
});

test('all entry points use the same versioned icons', async () => {
  for (const root of [dist, repository]) {
    const files = ['index.html', '404.html'];
    if (root === dist) files.push('docs/index.html', 'docs/flutter_true_time/api/index.html');
    for (const file of files) {
      const html = await readFile(new URL(file, root), 'utf8');
      const icons = html.match(/<link [^>]*rel="(?:shortcut icon|icon|apple-touch-icon)"[^>]*>/g);
      assert.equal(icons.length, 3, file);
      for (const name of ['favicon.svg', 'favicon-32.png', 'apple-touch-icon.png']) {
        assert.ok(icons.some(tag => tag.includes(`${name}?v=3"`)), `${file} missing ${name}`);
      }
    }
  }
});

test('public assets retain their URLs and bytes', async () => {
  for (const asset of [
    'apple-touch-icon.png',
    'favicon-32.png',
    'favicon.svg',
    'fonts/OFL.txt',
    'fonts/space-grotesk-latin.woff2',
    'script.js',
    'social-preview.png',
    'style.css',
  ]) {
    const original = await readFile(new URL(asset, repository));
    const built = await readFile(new URL(asset, dist));
    assert.deepEqual(built, original, asset);
  }
});

test('shared styles and licensed fonts are present in the build', async () => {
  for (const asset of [
    'fonts/Geist-OFL.txt',
    'fonts/Geist-Variable.woff2',
    'fonts/GeistMono-Variable.woff2',
    'fonts/Geist-Latin.woff2',
    'fonts/GeistMono-Latin.woff2',
    'portfolio.css',
    'robots.txt',
    'theme.css',
  ]) {
    const source = await readFile(new URL(`../assets/${asset}`, import.meta.url));
    const built = await readFile(new URL(asset, dist));
    assert.deepEqual(built, source, asset);
  }
});

test('home and project overview read the same published snapshot', async () => {
  const snapshot = JSON.parse(await readFile(new URL('../src/data/pubdev-snapshot.json', import.meta.url), 'utf8'));
  const { grantedPoints: points, maxPoints: total, date } = snapshot;
  const downloads = new Intl.NumberFormat('en-US').format(snapshot.downloadCount30Days);
  const home = await readFile(new URL('index.html', dist), 'utf8');
  const overview = await readFile(new URL('docs/flutter_true_time/index.html', dist), 'utf8');
  assert.ok(home.includes(`<dd>${points}/${total}</dd>`));
  assert.ok(home.includes(`<dd>${downloads}</dd>`));
  assert.ok(overview.includes(`<dd>${points} / ${total}</dd>`));
  assert.ok(overview.includes(`<dd>${downloads}</dd>`));
  assert.ok(overview.includes(`datetime="${date}"`));
});

test('project registry enforces the shared public file contract', async () => {
  const { validateRegistry } = await import('../src/data/projects.ts');
  const cases = JSON.parse(await readFile(new URL('.github/portfolio/fixtures/registry.json', repository)));
  const { base, valid, invalid } = cases;
  for (const [name, patch] of Object.entries(valid)) {
    assert.doesNotThrow(() => validateRegistry([{ ...base, ...patch }]), name);
  }
  for (const [name, patch] of Object.entries(invalid)) {
    assert.throws(() => validateRegistry([{ ...base, ...patch }]), name);
  }
  assert.throws(() => validateRegistry([base, base]));
  delete base.repository;
  assert.throws(() => validateRegistry([base]));
  validateRegistry([{ ...base, syncStrategy: 'manual', syncEnabled: false, include: [] }]);
});

test('registry cards, links and pilot aliases survive the static build', async () => {
  const { projects, projectUrl } = await import('../src/data/projects.ts');
  const home = await readFile(new URL('index.html', dist), 'utf8');
  for (const project of projects) {
    for (const value of [project.title, project.description, project.status, projectUrl(project.slug)]) {
      assert.ok(home.includes(value), value);
    }
    const page = await readFile(new URL(`docs/${project.slug}/index.html`, dist), 'utf8');
    for (const url of [project.source, project.package].filter(Boolean)) {
      assert.ok((home + page).includes(`href="${url}"`), url);
    }
  }
  const [pilot] = JSON.parse(await readFile(new URL('../src/data/project-registry.json', import.meta.url)));
  for (const [source, fragments] of Object.entries({
    troubleshooting: ['while-disconnected', 'after-a-restart', 'retry-boot-verification', 'when-a-read-fails'],
    migration: ['300-release-notes', 'migrate-to-300', 'migrate-from-1x', 'migrate-from-the-trusted_time-package', 'release-history-and-sources'],
  })) {
    const route = pilot.routeMap[`docs/public/${source}.md`];
    const page = await readFile(new URL(`docs/${pilot.slug}/${route}/index.html`, dist), 'utf8');
    for (const id of fragments) assert.ok(page.includes(`id="${id}"`), id);
  }
});

test('installation requires agreement and statistics keep their existing reader', async () => {
  const { installVersion, projectMetadata } = await import('../src/data/project-metadata.ts');
  const { packageStats } = await import('../src/data/package-stats.ts');
  assert.equal(projectMetadata('flutter_true_time').statistics, packageStats);
  assert.equal(projectMetadata('other').statistics, null);
  assert.equal(installVersion(null), null);
  const facts = {
    release: { tag: 'v3.1.0', version: '3.1.0' },
    package: { version: '3.1.0', available: true },
    documented: { commit: 'a'.repeat(40), version: '3.1.0' },
  };
  assert.equal(installVersion(facts), '3.1.0');
  for (const version of [null, '3.0.0']) {
    assert.equal(installVersion({ ...facts, documented: { version } }), null);
    assert.equal(installVersion({ ...facts, release: { version } }), null);
    assert.equal(installVersion({ ...facts, package: { version, available: true } }), null);
  }
  assert.equal(installVersion({ ...facts, package: { version: '3.1.0', available: false } }), null);
});

test('App audit checks the full selection with a temporary metadata-only token', async () => {
  const { verifyInstallation } = await import('../../.github/portfolio/verify-app.mjs');
  const installation = {
    id: 42, account: { login: 'PSCHKLLR' }, app_slug: 'pschkllr-portfolio-stats',
    permissions: { contents: 'write', metadata: 'read' }, repository_selection: 'selected',
    suspended_at: null,
  };
  const calls = [];
  let total = 1;
  async function request(path, method, body, token) {
    calls.push(path);
    if (path.startsWith('/app/installations?')) return [installation];
    if (path === '/app/installations/42/access_tokens') {
      assert.equal(method, 'POST');
      assert.deepEqual(body, { permissions: { metadata: 'read' } });
      return { token: 'fixture', permissions: body.permissions };
    }
    assert.equal(token, 'fixture');
    if (path === '/installation/token') {
      assert.equal(method, 'DELETE');
      return;
    }
    assert.equal(path, '/installation/repositories?per_page=2');
    return { total_count: total, repositories: [{ full_name: 'PSCHKLLR/PSCHKLLR.github.io' }] };
  }
  await verifyInstallation(request);
  assert.equal(calls.at(-1), '/installation/token');
  total = 2;
  await assert.rejects(verifyInstallation(request));
  assert.equal(calls.filter(p => p === '/installation/token').length, 2);
  for (const installs of [
    [], [installation, installation], [{ ...installation, repository_selection: 'all' }],
    [{ ...installation, suspended_at: 'today' }],
    [{ ...installation, permissions: { contents: 'write', actions: 'write' } }],
    [{ ...installation, permissions: { contents: 'read' } }],
  ]) {
    await assert.rejects(verifyInstallation(async () => installs), /verification failed/);
  }
});
