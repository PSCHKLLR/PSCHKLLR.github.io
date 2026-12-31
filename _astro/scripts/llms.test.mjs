import assert from 'node:assert/strict';
import { existsSync, globSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { pathToFileURL } from 'node:url';
import remarkGfm from 'remark-gfm';
import remarkParse from 'remark-parse';
import { unified } from 'unified';
import { visit } from 'unist-util-visit';
import { projectRegistry, validateRegistry } from '../src/data/projects.ts';
import { article, documentedVersion, generate, publishedSDKs } from './llms.mjs';

const dist = new URL('../dist/', import.meta.url);
const read = path => readFileSync(new URL('.' + path, dist), 'utf8');
const origin = 'https://pschkllr.github.io';
const parser = unified().use(remarkParse).use(remarkGfm);

test('the build contains exactly the reproducible public indexes and companions', () => {
  const outputs = generate();
  const paths = globSync(['**/llms.txt', 'docs/**/index.md'], { cwd: dist });
  assert.deepEqual(paths.map(path => '/' + path.replaceAll('\\', '/')).sort(), [...outputs.keys()].sort());
  for (const [path, text] of outputs) assert.equal(read(path), text, path);
  const root = read('/llms.txt');
  assert.match(root, /\n## Portfolio\n/);
  assert.match(root, /\n## SDK documentation\n/);
  for (const project of publishedSDKs(projectRegistry)) {
    const base = `/docs/${project.slug}/`;
    assert.ok(root.includes(`(${origin}${base}llms.txt)`));
    const guide = read(base + 'llms.txt');
    assert.ok(guide.startsWith('# ' + project.title + '\n'));
    const topics = {
      'Getting started': ['installation', 'quick-start', 'platform-support'],
      'Usage and limitations': ['examples', 'offline-and-errors', 'security-and-privacy'],
      Reference: ['api', 'changelog', 'migration'],
    };
    for (const [heading, names] of Object.entries(topics)) {
      for (const topic of names) {
        if (!existsSync(new URL(`.${base}${topic}/index.html`, dist))) continue;
        assert.ok(guide.includes(`\n## ${heading}\n`));
        assert.ok(guide.includes(`(${origin}${base}${topic}/index.md)`), topic);
      }
    }
    const version = read(base + 'installation/index.md').match(/pub add \w+:([\d.]+)/)[1];
    assert.ok(guide.includes(`https://pub.dev/packages/${project.pubPackage}/versions/${version})`));
    assert.ok(guide.includes(`https://github.com/${project.repository}`));
  }
});

test('indexes have unique descriptive links and every internal URL and fragment resolves', () => {
  for (const [path, text] of generate()) {
    const isIndex = path.endsWith('llms.txt');
    const urls = new Set();
    if (isIndex) {
      assert.match(text, /^# [^\n]+\n\n> [^\n]+\n\n## /);
      assert.match(text, /\n## Optional\n/);
      for (const line of text.trim().split('\n').slice(4).filter(Boolean)) {
        assert.match(line, /^(## .+|- \[.+\]\(https:\/\/[^\s)]+\): .+)$/);
      }
    } else {
      assert.ok(text.includes(`[Canonical documentation](${origin}${path.slice(0, -8)})`));
      assert.doesNotMatch(text, /<div class=|^---$|^\x60{3}\w+ .*title=/m);
    }
    visit(parser.parse(text), node => {
      if (!('url' in node)) return;
      const url = new URL(node.url);
      assert.equal(url.protocol, 'https:');
      if (isIndex) assert.ok(!urls.has(url.href), url.href);
      urls.add(url.href);
      if (url.origin !== origin) {
        if (isIndex) assert.ok(['github.com', 'pub.dev'].includes(url.host), url.href);
        return;
      }
      const target = read(url.pathname.endsWith('/') ? url.pathname + 'index.html' : url.pathname);
      if (url.hash) assert.ok(target.includes(`id="${decodeURIComponent(url.hash.slice(1))}"`), url.href);
    });
    assert.ok(urls.size, path);
  }
});

const header = '---\ntitle: Setup\ndescription: Install the SDK.\n---\n';
const pin = 'flutter pub add future_sdk:1.0.0';
const sdk = { ...projectRegistry[0], slug: 'future_sdk', title: 'Future SDK', pubPackage: 'future_sdk',
  repository: 'PSCHKLLR/future_sdk', syncStrategy: 'manual', syncEnabled: false, include: [], routeMap: {} };

test('new published SDKs and edits appear automatically without exporting unrelated files', t => {
  const dir = mkdtempSync(join(tmpdir(), 'llms-'));
  t.after(() => rmSync(dir, { recursive: true }));
  mkdirSync(join(dir, sdk.slug));
  const put = (topic, body) => writeFileSync(join(dir, sdk.slug, topic), header + body);
  put('installation.md', '\n```sh\n' + pin + '\n```\n');
  for (const file of ['internal.md', 'draft.md', 'notes.md', 'index.mdx', 'statistics.mdx']) {
    put(file, 'excluded');
  }
  const projects = validateRegistry([sdk, { ...sdk, slug: 'private_sdk', status: 'Private' },
    { ...sdk, slug: 'draft_sdk', status: 'Draft' }, { ...sdk, slug: 'unstable', syncStrategy: 'default-branch' }]);
  const build = () => generate(projects, pathToFileURL(dir + '/'));
  const before = build();
  assert.match(before.get('/llms.txt'), /future_sdk\/llms.txt/);
  assert.doesNotMatch([...before.values()].join(''), /excluded|private_sdk|draft_sdk|unstable/);
  assert.equal(before.size, 3);
  put('installation.md', '\n```sh\n' + pin + '\n```\n\nNew instructions.\n');
  assert.match(build().get('/docs/future_sdk/installation/index.md'), /New instructions/);
  put('changelog.md', '[Other release](https://pub.dev/packages/future_sdk/versions/2.0.0)');
  assert.throws(build, /Changelog/);
});

test('companion conversion keeps code and limitations but rejects hidden or non-public material', () => {
  const url = origin + '/docs/future_sdk/api/';
  const code = 'print("[test](/fake/)");';
  const body = '\n```dart title="Dart"\n' + code + '\n```\n\nSee [limits](../limitations/).';
  const { text } = article(header + body, url);
  assert.ok(text.includes(code));
  assert.ok(text.includes('[limits](' + origin + '/docs/future_sdk/limitations/)'));
  for (const bad of ['<!-- internal -->', 'Internal only', 'Unreleased', 'secret=123456789', '[x](javascript:bad)']) {
    assert.throws(() => article(header + bad, url));
  }
  assert.throws(() => article(header.replace('title:', 'draft: true\ntitle:') + body, url));
});

test('only matching stable install pins and verified snapshots supply release links', () => {
  const source = { version: '1.0.0', installVersion: '1.0.0' };
  assert.equal(documentedVersion(sdk, pin, source), '1.0.0');
  for (const bad of ['', pin + '-rc.1', pin.replace('future_sdk', 'other'), pin + '\n' + pin.replace('1.', '2.')]) {
    assert.throws(() => documentedVersion(sdk, bad, null), /stale/);
  }
  assert.throws(() => documentedVersion(sdk, pin, { ...source, installVersion: null }), /stale/);
  assert.throws(() => documentedVersion(sdk, pin, { ...source, version: '2.0.0' }), /stale/);
  assert.throws(() => documentedVersion(sdk, pin, null, { documented: source }), /stale/);
});
