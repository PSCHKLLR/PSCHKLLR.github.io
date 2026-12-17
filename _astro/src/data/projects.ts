import { Ajv } from 'ajv';
import registry from './project-registry.json' with { type: 'json' };
import schema from './project-registry.schema.json' with { type: 'json' };

type Card = Readonly<{
  slug: string;
  title: string;
  description: string;
  status: string;
  icon: 'clock' | 'shield' | 'document' | 'chart' | 'heart';
  source?: string;
  package?: string;
}>;

type Project = Omit<Card, 'source' | 'package'> & {
  repository?: string;
  pubPackage?: string;
  syncEnabled: boolean;
  syncStrategy: 'manual' | 'default-branch' | 'latest-release';
  docsPath: 'docs/public';
  include: string[];
  exclude: string[];
  routeMap?: Record<string, string>;
  assetMap?: Record<string, string>;
};

const ajv = new Ajv();
const valid = ajv.compile<Project[]>(schema);

export function validateRegistry(records: unknown): Project[] {
  if (!valid(records)) throw new Error(ajv.errorsText(valid.errors));
  const slugs = new Set<string>();
  for (const project of records) {
    const { slug, include, exclude, routeMap = {}, assetMap = {} } = project;
    if (slugs.has(slug)) throw new Error(`Duplicate project: ${slug}`);
    slugs.add(slug);
    const mapped = [...Object.keys(routeMap), ...Object.keys(assetMap)];
    if (mapped.some(file => !include.includes(file)) || include.some(file => exclude.includes(file))) {
      throw new Error(`${slug}: inconsistent file selection`);
    }
    const destinations = new Set<string>();
    for (const file of include) {
      const topic = file.endsWith('.md');
      const target = topic
        ? routeMap[file] ?? (file.includes('/') ? file.slice(project.docsPath.length + 1, -3) : undefined)
        : assetMap[file];
      if (!topic && target && !target.endsWith(file.slice(file.lastIndexOf('.')))) {
        throw new Error(`${slug}: changed asset type`);
      }
      if (!target || ['index', 'statistics'].includes(target) || destinations.has(target)) {
        throw new Error(`${slug}: missing, reserved or duplicate destination for ${file}`);
      }
      destinations.add(target);
    }
  }
  return records;
}

export const projectRegistry = validateRegistry(registry);

export const projects: readonly Card[] = projectRegistry.map(
  ({ slug, title, description, status, icon, repository, pubPackage }) => ({
    slug, title, description, status, icon,
    ...(repository && { source: `https://github.com/${repository}` }),
    ...(pubPackage && { package: `https://pub.dev/packages/${pubPackage}` }),
  }),
);

export const projectUrl = (slug: string) => `/docs/${slug}/`;
