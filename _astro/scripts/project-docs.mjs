import { createHash } from 'node:crypto';
import { globSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { projectRegistry } from '../src/data/projects.ts';
import { projectSource } from '../src/data/project-metadata.ts';
import manifest from '../src/data/sync-manifest.json' with { type: 'json' };

export function checkSidebar(items, routes) {
  const remaining = new Set(routes);
  const groups = new Set();
  let previous;
  for (const { slug } of items.flatMap(item => item.items ?? item)) {
    if (!remaining.delete(slug)) throw new Error(`Duplicate or unknown sidebar route: ${slug}`);
    const project = slug.split('/')[1];
    if (project !== previous && groups.has(project)) throw new Error(`Split navigation: ${project}`);
    groups.add(project);
    previous = project;
  }
  if (remaining.size) throw new Error(`Missing sidebar routes: ${[...remaining].join(', ')}`);
}

const content = new URL('../src/content/docs/', import.meta.url);

// Check actual page bytes before adding attribution or project-specific formatting.
export function projectSidebar(items) {
  const pages = globSync('docs/**/*.{md,mdx}', { cwd: content });
  // The archive is a standalone destination outside the scoped project sidebar.
  const routes = pages.map(file => file.replaceAll('\\', '/').replace(/(\/index)?\.mdx?$/, ''))
    .filter(id => id !== 'docs/archive');
  if (new Set(routes).size !== routes.length) throw new Error('Duplicate documentation route');
  for (const { slug } of projectRegistry) {
    if (!routes.includes(`docs/${slug}`)) throw new Error(`Missing project overview: ${slug}`);
  }
  for (const [slug, snapshot] of Object.entries(manifest)) {
    if (!projectSource(slug)) throw new Error(`Unknown documentation project: ${slug}`);
    const pending = new Set(Object.keys(snapshot.files).filter(source => source.endsWith('.md')));
    if (!pending.size) throw new Error(`Missing documentation for ${slug}`);
    for (const [path, output] of Object.entries(snapshot.outputs)) {
      if (!path.endsWith('.md')) continue;
      if (!pending.delete(output.source)) throw new Error(`Unexpected page: ${path}`);
      const topic = path.split('/').at(-1).slice(0, -3);
      const id = `docs/${slug}/${topic}`;
      if (path !== `_astro/src/content/docs/${id}.md` || !routes.includes(id)
        || !projectSource(slug, topic)) throw new Error(`Invalid generated topic: ${path}`);
      const bytes = readFileSync(new URL(`${id}.md`, content));
      if (createHash('sha256').update(bytes).digest('hex') !== output.sha256) {
        throw new Error(`Edited generated topic: ${path}`);
      }
    }
    if (pending.size) throw new Error(`Incomplete documentation for ${slug}`);
  }
  checkSidebar(items, routes);
  return items;
}

// Imported fences permit a language only. Keep frame options in trusted site code.
export function frameProjectCode({ codeBlock }) {
  const path = codeBlock.parentDocument?.sourceFilePath;
  const folder = fileURLToPath(content);
  if (!path?.startsWith(folder)) return;
  const [, slug, name] = path.slice(folder.length).replaceAll('\\', '/').split('/');
  if (!name?.endsWith('.md') || !projectSource(slug, name.slice(0, -3))) return;
  codeBlock.props.frame = 'terminal';
  codeBlock.props.title = ['sh', 'shell', 'bash'].includes(codeBlock.language)
    ? 'Terminal' : codeBlock.language === 'dart' ? 'Dart' : codeBlock.language || 'Code';
}
