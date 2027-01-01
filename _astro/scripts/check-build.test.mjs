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

test('profile and search metadata separate the portfolio role from employment', async () => {
  for (const root of [dist, repository]) {
    const html = await readFile(new URL('index.html', root), 'utf8');
    const role = 'Mobile &amp; SDK Developer';
    assert.ok(html.includes(`<title>Muhammad Ridwan | ${role}</title>`));
    assert.ok(html.split('<body>')[1].includes(role));
    assert.ok(html.split('<body>')[1].includes('Junior Mobile App Developer'));
    const profile = JSON.parse(html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1]);
    assert.equal(profile.mainEntity.jobTitle, 'Junior Mobile App Developer');
    assert.ok(profile.mainEntity.description.includes('Mobile & SDK Developer'));
  }
});

test('the directory keeps existing fragments and groups all project guides by category', async () => {
  const { projects, projectUrl } = await import('../src/data/projects.ts');
  const html = await readFile(new URL('docs/index.html', dist), 'utf8');
  for (const id of ['published-packages', 'projects-in-development']) {
    assert.ok(html.includes(`id="${id}"`), id);
  }
  const sections = html.split('<h2 ');
  for (const { category, slug } of projects) {
    const section = sections.find(part => part.split('</h2>')[0].includes(category.replaceAll('&', '&amp;')));
    assert.ok(section?.includes(`href="${projectUrl(slug)}"`), slug);
  }
});

test('the documentation directory has Starlight chrome and links back to the portfolio', async () => {
  const docs = await readFile(new URL('docs/index.html', dist), 'utf8');
  assert.match(docs, /<h1[^>]*>Project directory<\/h1>/);
  assert.equal(docs.match(/<h1\b/g)?.length, 1);
  assert.doesNotMatch(docs, /data-has-sidebar|data-has-toc|aria-current="page"/);
  assert.match(docs, /<summary[^>]*>\s*Switch project\s*<\/summary>/);
  assert.match(docs, /href="\/docs\/archive\/">Earlier projects/);
  assert.match(docs, /href="\/">Back to the portfolio/);
  assert.ok(docs.includes('href="/docs/flutter_true_time/quick-start/"'));
  assert.ok(docs.includes('<link rel="stylesheet" href="/theme.css?v=8" />'));
  await readFile(new URL('pagefind/pagefind.js', dist));
});

test('Earlier projects follows the active projects and has its own current sidebar entry', async () => {
  const { projects, projectUrl } = await import('../src/data/projects.ts');
  const routes = ['', 'flutter_true_time/api/', ...projects.map(({ slug }) => slug + '/'), 'archive/'];
  for (const route of routes) {
    const page = await readFile(new URL(`docs/${route}index.html`, dist), 'utf8');
    const selector = page.match(/<details class="project-selector">[\s\S]*?<\/details>/)?.[0];
    assert.ok(selector, route);
    const links = [...selector.matchAll(/<a href="([^"]+)"/g)].map(match => match[1]);
    assert.deepEqual(links, [
      ...(route ? ['/docs/'] : []), ...projects.map(({ slug }) => projectUrl(slug)), '/docs/archive/',
    ], route);
    if (route === 'archive/') {
      assert.match(selector, /aria-label="Select project: Earlier projects">Earlier projects/);
      assert.match(selector, /href="\/docs\/archive\/" aria-current="true">Earlier projects/);
      assert.match(page, /href="\/docs\/archive\/" aria-current="page"/);
      assert.doesNotMatch(page, /rel="(?:prev|next)"/);
    }
  }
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

test('each published card shares its own dated snapshot with its guide', async () => {
  const { projectMetadata } = await import('../src/data/project-metadata.ts');
  const { projects } = await import('../src/data/projects.ts');
  const home = await readFile(new URL('index.html', dist), 'utf8');
  const ids = Array.from(home.matchAll(/\sid="([^"]+)"/g), match => match[1]);
  assert.equal(new Set(ids).size, ids.length, 'Homepage IDs must be unique');
  const cards = home.match(/<article\b[^>]*>[\s\S]*?<\/article>/g);
  for (const { slug, status } of projects) {
    if (status !== 'Published') continue;
    const { statistics: stats } = projectMetadata(slug);
    assert.ok(stats, `Missing verified snapshot for ${slug}`);
    const matches = cards.filter(card => card.includes(`id="${slug}"`));
    assert.equal(matches.length, 1, slug);
    const [card] = matches;
    assert.ok(card.includes(`<dd>${stats.score}/${stats.maxScore}</dd>`), slug);
    assert.ok(card.includes(`<dd>${stats.downloads}</dd>`), slug);
    assert.ok(card.includes(`aria-label="pub.dev snapshot, ${stats.dateLabel}"`), slug);
    const overview = await readFile(new URL(`docs/${slug}/index.html`, dist), 'utf8');
    assert.ok(overview.includes(`<dd>${stats.score} / ${stats.maxScore}</dd>`), slug);
    assert.ok(overview.includes(`<dd>${stats.downloads}</dd>`), slug);
    assert.ok(overview.includes(`datetime="${stats.date}"`), slug);
  }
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

test('publication status groups cards in registry order, including new packages', async () => {
  const { groupProjects, projects } = await import('../src/data/projects.ts');
  const [first, second] = projects.filter(item => item.status === 'Published');
  const [editor, chart] = projects.filter(item => item.status !== 'Published');
  const third = { ...first, slug: 'third' };
  const groups = groupProjects([editor, second, chart, third, first]);
  assert.deepEqual(groups.published, [second, third, first]);
  assert.deepEqual(groups.standard, [editor, chart]);
  assert.deepEqual(groupProjects([first]), { published: [first], standard: [] });
  assert.deepEqual(groupProjects([editor]), { published: [], standard: [editor] });
});

test('published entries need a technology line and both public destinations', async () => {
  const { validateRegistry, projects, projectRegistry } = await import('../src/data/projects.ts');
  const published = projectRegistry.find(item => item.slug === 'secure_scramble_keypad');
  for (const key of ['technologyLine', 'repository', 'pubPackage']) {
    const incomplete = { ...published };
    delete incomplete[key];
    assert.throws(() => validateRegistry([incomplete]), /secure_scramble_keypad/, key);
  }
  assert.equal(projects.find(item => item.slug === published.slug).technologyLine, 'Flutter · Android · iOS');
});

test('published cards and the fallback identify both released projects', async () => {
  const home = await readFile(new URL('index.html', dist), 'utf8');
  const fallback = await readFile(new URL('index.html', repository), 'utf8');
  for (const html of [home, fallback]) {
    assert.match(html, /id="featured-title">Flutter True Time<\/h3>/);
    const cards = html.match(/<article\b[^>]*>[\s\S]*?<\/article>/g);
    for (const marker of ['id="featured-title"', 'secure_scramble_keypad']) {
      const card = cards.find(item => item.includes(marker));
      assert.ok(card?.includes('published">Published<'), marker);
      assert.ok(!card.includes('In progress'), marker);
    }
  }
  assert.ok(home.includes('aria-label="Flutter True Time source on GitHub"'));
  assert.ok(fallback.includes('Read the Flutter True Time case study'));
});

test('Flutter True Time display names keep technical identifiers and legacy links intact', async () => {
  const { projectRegistry } = await import('../src/data/projects.ts');
  const project = projectRegistry.find(item => item.slug === 'flutter_true_time');
  assert.equal(project.title, 'Flutter True Time');
  assert.equal(project.pubPackage, 'flutter_true_time');
  assert.equal(project.repository, 'PSCHKLLR/flutter_true_time');
  const directory = await readFile(new URL('docs/index.html', dist), 'utf8');
  assert.match(directory, /href="\/docs\/flutter_true_time\/"[^>]*>Flutter True Time<\/a>/);
  const overview = await readFile(new URL('docs/flutter_true_time/index.html', dist), 'utf8');
  assert.ok(overview.includes('id="why-flutter_true_time"'));
  assert.ok(overview.includes('href="#why-flutter-true-time"'));
  assert.ok(overview.includes('Why Flutter True Time?'));
});

test('Flutter True Time titles identify the guide and article breadcrumbs lead to its introduction', async () => {
  const { glob } = await import('node:fs/promises');
  const guide = new URL('docs/flutter_true_time/', dist);
  let count = 0;
  for await (const file of glob('**/index.html', { cwd: guide })) {
    const page = await readFile(new URL(file, guide), 'utf8');
    const heading = page.match(/<h1[^>]*>([^<]+)<\/h1>/)?.[1];
    assert.ok(heading && !heading.includes('Flutter True Time'), file);
    assert.ok(page.includes(`<title>${heading} | Flutter True Time</title>`), file);
    const trail = page.match(/<nav class="docs-breadcrumbs"[^>]*>(.*?)<\/nav>/s)?.[1];
    assert.ok(trail?.includes('href="/docs/"'), file);
    const parents = trail.match(/href="\/docs\/flutter_true_time\/"[^>]*>Flutter True Time<\/a>/g) ?? [];
    assert.equal(parents.length, file === 'index.html' ? 0 : 1, file);
    count++;
  }
  assert.ok(count >= 11);
});

test('registry cards, links and pilot aliases survive the static build', async () => {
  const { projects, projectRegistry, projectUrl } = await import('../src/data/projects.ts');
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
  const { projectSource } = await import('../src/data/project-metadata.ts');
  const pilot = projectRegistry.find(item => item.slug === 'flutter_true_time');
  const headings = {
    installation: ['install-the-package', 'check-compatibility'],
    'quick-start': ['read-the-clock-on-a-native-platform'],
    'platform-support': ['declared-platforms', 'platform-differences', 'browser-configuration'],
    architecture: ['synchronization', 'reading-time', 'clock-limits'],
    configuration: ['read-policy', 'sources-and-storage'],
    'offline-and-errors': ['while-disconnected', 'after-a-restart', 'retry-boot-verification', 'when-a-read-fails'],
    api: ['retry-boot-verification'],
    examples: ['native-setup', 'web-setup'],
    changelog: ['300-release-notes', 'migrate-to-300', 'migrate-from-1x', 'migrate-from-the-trusted_time-package', 'release-history-and-sources'],
    statistics: ['published-snapshot', 'sources'],
  };
  assert.equal(pilot.routeMap['docs/public/troubleshooting.md'], 'offline-and-errors');
  assert.equal(pilot.routeMap['docs/public/migration.md'], 'changelog');
  for (const [topic, fragments] of Object.entries(headings)) {
    const path = `docs/${pilot.slug}/${topic}/`;
    const page = await readFile(new URL(path + 'index.html', dist), 'utf8');
    for (const id of fragments) assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(page.includes(`href="https://pschkllr.github.io/${path}"`), path);
    assert.match(page, /<meta name="description" content="[^"]+"/);
    assert.match(page, /<meta property="og:description" content="[^"]+"/);
    assert.ok(page.includes('aria-label="Breadcrumb"'));
    assert.ok(page.includes('aria-label="Select project: Flutter True Time"'), path);
    assert.doesNotMatch(page, /<(?:title>|meta (?:name|property)="(?:og:)?(?:title|description)" content=")[^<"]*flutter_true_time/);
    const source = projectSource(pilot.slug, topic);
    assert.equal(page.includes('class="docs-source"'), Boolean(source));
    if (source) assert.ok(page.includes(`href="${source.url}"`));
  }
});

test('Flutter True Time introduction copies the documented install pin and links to SDK requirements', async () => {
  const base = new URL('docs/flutter_true_time/', dist);
  const intro = await readFile(new URL('index.html', base), 'utf8');
  const installation = await readFile(new URL('installation/index.html', base), 'utf8');
  const pin = installation.match(/data-code="(flutter pub add flutter_true_time:(\d+\.\d+\.\d+))"/);
  assert.ok(pin, 'Expected one documented release in the installation command');
  assert.ok(intro.includes(`data-code="${pin[1]}"`), 'Introduction must copy the installation command');
  assert.ok(intro.includes(`href="/docs/flutter_true_time/changelog/">${pin[2]} release notes</a>`));
  assert.ok(intro.includes('href="/docs/flutter_true_time/installation/#install-the-package"'));
  assert.ok(installation.includes('id="install-the-package"'));
});

test('installation requires agreement and statistics keep their existing reader', async () => {
  const { installVersion, projectMetadata } = await import('../src/data/project-metadata.ts');
  const { packageStats, formatStats } = await import('../src/data/package-stats.ts');
  const snapshot = JSON.parse(await readFile(new URL('../src/data/pubdev-snapshot.json', import.meta.url)));
  assert.deepEqual(packageStats, formatStats(snapshot, 6));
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

test('only owned topics get a pinned source and verified install version', async () => {
  const { resolveSource } = await import('../src/data/project-metadata.ts');
  const { projectRegistry } = await import('../src/data/projects.ts');
  const pilot = projectRegistry.find(item => item.slug === 'flutter_true_time');
  const project = { ...pilot, syncStrategy: 'latest-release' };
  const { slug, repository } = project;
  const commit = 'a'.repeat(40);
  const version = '3.1.1';
  const source = 'docs/public/migration.md';
  const output = `_astro/src/content/docs/docs/${slug}/changelog.md`;
  const snapshot = {
    repository, commit, version, strategy: 'latest-release', ref: 'v3.1.1',
    files: { [source]: '1'.repeat(64) },
    outputs: { [output]: { owner: slug, source, sha256: '2'.repeat(64) } },
  };
  const facts = {
    repository, documented: { version, commit }, release: { version, tag: 'v3.1.1' },
    package: { name: project.pubPackage, version, available: true },
  };
  const read = (entry, data, topic = 'changelog') => resolveSource(project, topic, entry, data);
  assert.equal(read(null, facts), null);
  assert.equal(read(snapshot, facts, 'statistics'), null);
  assert.equal(read(snapshot, facts, 'installation'), null);
  const verified = read(snapshot, facts);
  assert.equal(verified.url, `https://github.com/${repository}/blob/${commit}/${source}`);
  assert.equal(verified.installVersion, version);
  assert.equal(read(snapshot, null).published, null);
  assert.equal(read(snapshot, null).installVersion, null);
  const lag = read(snapshot, { ...facts, package: { ...facts.package, version: '3.1.2' } });
  assert.equal(lag.published, '3.1.2');
  assert.equal(lag.installVersion, null);
  assert.equal(read(snapshot, { ...facts, documented: { version, commit: 'f'.repeat(40) } }).installVersion, null);
  const branch = resolveSource(
    { ...project, syncStrategy: 'default-branch' }, 'changelog',
    { ...snapshot, strategy: 'default-branch', version: null, ref: 'trunk' }, facts,
  );
  assert.equal(branch.version, null);
  assert.equal(branch.installVersion, null);
  assert.equal(branch.url, verified.url);
  for (const change of [
    { repository: 'other/repo' }, { commit: 'main' },
    { strategy: 'unknown' }, { strategy: 'default-branch' }, { strategy: 'manual' },
    { outputs: { [output]: { ...snapshot.outputs[output], owner: 'other' } } },
  ]) assert.throws(() => read({ ...snapshot, ...change }, facts));
});

test('sidebar covers the inventory once and keeps projects together', async () => {
  const { checkSidebar } = await import('./project-docs.mjs');
  const ids = ['docs', 'docs/package', 'docs/package/install', 'docs/demo'];
  const links = ids.map(slug => ({ slug }));
  assert.doesNotThrow(() => checkSidebar([{ items: links }], ids));
  assert.throws(() => checkSidebar(links.slice(1), ids));
  assert.throws(() => checkSidebar([...links, links[1]], ids));
  assert.throws(() => checkSidebar([...links, { slug: 'docs/extra' }], ids));
  assert.throws(() => checkSidebar([links[0], links[1], links[3], links[2]], ids));
});

test('Keypad statistics distinguish unavailable downloads from zero and use their own source', async () => {
  const { projectMetadata } = await import('../src/data/project-metadata.ts');
  const { formatStats } = await import('../src/data/package-stats.ts');
  const snapshot = JSON.parse(await readFile(new URL('../src/data/pubdev-keypad-snapshot.json', import.meta.url)));
  const stats = projectMetadata('secure_scramble_keypad').statistics;
  assert.deepEqual(stats, formatStats(snapshot, 2));
  assert.equal(formatStats({ ...snapshot, downloadCount30Days: null }, 2).downloads, 'Unavailable');
  assert.equal(formatStats({ ...snapshot, downloadCount30Days: 0 }, 2).downloads, '0');
  for (const value of [undefined, -2, false, '12']) {
    assert.throws(() => formatStats({ ...snapshot, downloadCount30Days: value }, 2));
  }
  for (const topic of ['', 'statistics/']) {
    const html = await readFile(new URL(`docs/secure_scramble_keypad/${topic}index.html`, dist), 'utf8');
    assert.ok(html.includes(`<dd>${stats.score} / ${stats.maxScore}</dd>`));
    assert.ok(html.includes(`<dd>${stats.downloads}</dd>`));
    assert.ok(html.includes(`datetime="${stats.date}"`));
    assert.ok(html.includes('href="https://pub.dev/packages/secure_scramble_keypad/score"'));
    assert.ok(!html.includes('href="https://pub.dev/packages/flutter_true_time/score"'));
  }
});

test('all Keypad routes have unique summaries, scoped pagination and stable anchors', async () => {
  const topics = [
    '', 'installation/', 'quick-start/', 'platform-support/', 'technical-overview/',
    'configuration/', 'customization/', 'security-and-privacy/', 'lifecycle-and-errors/',
    'api/', 'examples/', 'changelog/', 'statistics/',
  ];
  const paths = topics.map(topic => `/docs/secure_scramble_keypad/${topic}`);
  const summaries = new Set();
  for (const [i, path] of paths.entries()) {
    const html = await readFile(new URL(`.${path}index.html`, dist), 'utf8');
    assert.ok(html.includes(`<link rel="canonical" href="https://pschkllr.github.io${path}"`), path);
    const summary = html.match(/<meta name="description" content="([^"]+)"/)?.[1];
    assert.ok(summary && !summaries.has(summary), path);
    summaries.add(summary);
    assert.ok(html.includes(`<meta property="og:description" content="${summary}"`), path);
    assert.ok(html.includes(`href="${path}" aria-current="page"`), path);
    assert.equal(html.match(/<a href="([^"]+)" rel="prev"/)?.[1], paths[i - 1], path);
    assert.equal(html.match(/<a href="([^"]+)" rel="next"/)?.[1], paths[i + 1], path);
    if (!i) {
      for (const anchor of ['overview', 'native-integration', 'project-scope-and-verification']) {
        assert.ok(html.includes(`id="${anchor}"`), anchor);
      }
    }
  }
});

test('API reference groups methods with stable anchors and linked guides', async () => {
  const api = await readFile(new URL('docs/flutter_true_time/api/index.html', dist), 'utf8');
  const groups = ['initialization-and-readiness', 'reading-time', 'synchronization', 'disposal'];
  for (const id of groups) assert.ok(api.includes(`id="${id}"`), id);
  for (const [name, selector] of [
    ['desktop', /<starlight-toc[\s\S]*?<\/starlight-toc>/],
    ['mobile', /<mobile-starlight-toc[\s\S]*?<\/mobile-starlight-toc>/],
  ]) {
    const toc = api.match(selector)?.[0];
    assert.ok(toc, name);
    for (const id of [...groups, 'retry-boot-verification']) {
      assert.ok(toc.includes(`href="#${id}"`), `${name}: ${id}`);
    }
  }
  for (const page of ['architecture', 'offline-and-errors']) {
    const html = await readFile(new URL(`docs/flutter_true_time/${page}/index.html`, dist), 'utf8');
    const links = [...html.matchAll(/href="\/docs\/flutter_true_time\/api\/(#[^"]+)"/g)];
    assert.ok(links.length > 0, page);
    for (const [, hash] of links) assert.ok(api.includes(`id="${hash.slice(1)}"`), `${page}: ${hash}`);
  }
  assert.ok(api.includes('href="https://pub.dev/documentation/flutter_true_time/3.0.0/"'));
  assert.ok(api.includes('href="https://github.com/PSCHKLLR/flutter_true_time/blob/v3.0.0/lib/src/facade.dart"'));
});

test('a page with no sections keeps its table of contents hidden', async () => {
  const { hideEmptyToc } = await import('../src/toc.ts');
  const empty = { toc: { items: [{ slug: '_top' }] } };
  hideEmptyToc(empty);
  assert.equal(empty.toc, undefined);
  const full = { toc: { items: [{ slug: '_top' }, { slug: 'reading-time' }] } };
  hideEmptyToc(full);
  assert.ok(full.toc);
  const disabled = { toc: undefined };
  hideEmptyToc(disabled);
  assert.equal(disabled.toc, undefined);
});
