import { lstatSync, readFileSync, writeFileSync } from 'node:fs';
import { parseFrontmatter } from '@astrojs/markdown-remark';
import remarkGfm from 'remark-gfm';
import remarkParse from 'remark-parse';
import remarkStringify from 'remark-stringify';
import { unified } from 'unified';
import { visit } from 'unist-util-visit';
import { projectRegistry, projectUrl } from '../src/data/projects.ts';
import { projectMetadata, projectSource } from '../src/data/project-metadata.ts';

const dist = new URL('../dist/', import.meta.url);
const docs = new URL('../src/content/docs/docs/', import.meta.url);
const markdown = unified().use(remarkParse).use(remarkGfm, { tablePipeAlign: false })
  .use(remarkStringify, { bullet: '-', fences: true });

// Only export reviewed article types. In particular, never copy MDX or walk the repository.
const sections = {
  'Getting started': ['installation', 'quick-start', 'platform-support'],
  'Usage and limitations': ['configuration', 'customization', 'examples', 'offline-and-errors',
    'lifecycle-and-errors', 'security-and-privacy', 'limitations', 'troubleshooting'],
  Reference: ['api', 'architecture', 'technical-overview', 'migration', 'changelog'],
};

// Defense in depth for reviewed inputs. Source review still owns disclosure decisions.
const excluded = [
  /\b(?:unreleased|internal[- ]only|do not publish)\b/i,
  /-----BEGIN [\w ]*PRIVATE KEY-----/,
  /\b(?:github_pat_|gh[pousr]_)\w{20,}/,
  /\b(?:api[_-]?key|password|secret|token)\s*[:=]\s*["']?\S{8,}/i,
];

function publicText(value) {
  if (typeof value !== 'string' || !value.trim() || /[\r\n<>]/.test(value)
    || excluded.some(pattern => pattern.test(value))) {
    throw new Error('Expected one line of public text');
  }
  return value.replace(/[\\[\]`*_]/g, '\\$&');
}

function link(title, url, description) {
  return `- [${publicText(title)}](${url}): ${publicText(description)}`;
}

function index(title, summary, groups) {
  const parts = [`# ${publicText(title)}`, `> ${publicText(summary)}`];
  for (const [name, links] of Object.entries(groups)) {
    if (links.length) parts.push(`## ${name}`, links.join('\n'));
  }
  return parts.join('\n\n') + '\n';
}

export function article(raw, canonical) {
  const { frontmatter, content } = parseFrontmatter(raw);
  const { title, description } = frontmatter;
  if (Object.keys(frontmatter).some(key => !['title', 'description'].includes(key))
    || excluded.some(pattern => pattern.test(raw))) {
    throw new Error(`Unexpected or non-public content at ${canonical}`);
  }

  const tree = markdown.parse(content);
  // Starlight uses these wrappers to style tables. Preserve tables and code as Markdown.
  tree.children = tree.children.filter(node => node.type !== 'html'
    || !/^<div class="reference-pairs( type-renames)?">$|^<\/div>$/.test(node.value));
  visit(tree, node => {
    if (node.type === 'html' || (node.type === 'heading' && node.depth === 1)) {
      throw new Error(`Unexpected markup at ${canonical}`);
    }
    if (node.type === 'code') node.meta = null;
    if ('url' in node) {
      const url = new URL(node.url, canonical);
      if (url.protocol !== 'https:' || url.username || url.password) {
        throw new Error(`Unsafe link at ${canonical}`);
      }
      node.url = url.href;
    }
  });
  const body = markdown.stringify(tree);
  const text = `# ${publicText(title)}\n\n[Canonical documentation](${canonical})\n\n${body}`;
  return { title, description, text };
}

export function documentedVersion(project, installation, source, facts) {
  const pins = [...installation.matchAll(/^(?:dart|flutter) pub add ([\w]+):([^\s]+)$/gm)];
  const version = pins[0]?.[2];
  if (!version || !/^\d+\.\d+\.\d+$/.test(version)
    || pins.some(([, name, pin]) => name !== project.pubPackage || pin !== version)
    || (source && (source.version !== version || source.installVersion !== version))
    || (!source && facts?.documented)) {
    throw new Error(`Missing or stale documented release for ${project.slug}`);
  }
  return version;
}

export function publishedSDKs(registry) {
  return registry.filter(project => project.category === 'SDKs & Libraries'
    && project.status === 'Published' && project.syncStrategy !== 'default-branch');
}

export function generate(registry = projectRegistry, content = docs) {
  const home = readFileSync(new URL('index.html', dist), 'utf8');
  const profile = JSON.parse(home.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1]).mainEntity;
  const origin = profile.url;
  const outputs = new Map();
  // Only link public portfolio overviews for work in progress. Never infer a repository or release.
  const previews = registry.filter(project => project.status === 'In development')
    .map(project => link(project.title, new URL(projectUrl(project.slug), origin), project.description));
  const guides = [];
  const sources = [];
  for (const project of publishedSDKs(registry)) {
    const { slug, title, description, repository, pubPackage } = project;
    const base = new URL(projectUrl(slug), origin);
    const source = projectSource(slug);
    const groups = {};
    for (const [name, topics] of Object.entries(sections)) {
      groups[name] = [];
      for (const topic of topics) {
        const file = new URL(`${slug}/${topic}.md`, content);
        const entry = lstatSync(file, { throwIfNoEntry: false });
        if (!entry) continue;
        if (!entry.isFile()) throw new Error(`Expected a regular article: ${slug}/${topic}`);
        const route = new URL(topic + '/', base);
        const { title, description, text } = article(readFileSync(file, 'utf8'), route);
        const companion = new URL('index.md', route);
        outputs.set(companion.pathname, text);
        groups[name].push(link(title, companion, description));
      }
    }
    const installation = outputs.get(base.pathname + 'installation/index.md') ?? '';
    const version = documentedVersion(project, installation, source, projectMetadata(slug).facts);
    const github = source?.url ?? `https://github.com/${repository}`;
    const packageUrl = `https://pub.dev/packages/${pubPackage}/versions/${version}`;
    const changelog = outputs.get(base.pathname + 'changelog/index.md');
    if (changelog && !changelog.includes(`(${packageUrl})`)) {
      throw new Error(`Changelog does not confirm the documented release for ${slug}`);
    }
    groups.Optional = [
      link('Guide overview', base, 'Read the documentation in a browser.'),
      link('Package on pub.dev', packageUrl, `Published package for the documented version ${version}.`),
      link('Source on GitHub', github, source ? 'Revision used for this guide.' : 'Public project repository.'),
    ];
    const path = base.pathname + 'llms.txt';
    outputs.set(path, index(title, `${description} This guide covers version ${version}.`, groups));
    guides.push(link(title, new URL(path, origin), description));
    sources.push(link(title, github, 'Source code on GitHub.'));
  }
  outputs.set('/llms.txt', index(profile.name, profile.description, {
    Portfolio: [
      link('Professional profile', origin, 'Experience, skills and contact details.'),
      link('Project directory', new URL('/docs/', origin), 'Public SDKs and projects in development.'),
    ],
    'SDK documentation': guides,
    'Projects in development': previews,
    Optional: sources,
  }));
  return outputs;
}

if (import.meta.main) {
  for (const [path, text] of generate()) {
    // Write only alongside existing built pages. Astro cleans dist on each build.
    writeFileSync(new URL('.' + path, dist), text, { flag: 'wx' });
  }
}
