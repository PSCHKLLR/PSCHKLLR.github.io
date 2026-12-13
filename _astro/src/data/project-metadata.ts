import snapshots from './project-metadata.json' with { type: 'json' };
import { packageStats } from './package-stats.ts';

export type ProjectMetadata = {
  repository: string;
  stars: number | null;
  forks: number | null;
  license: string | null;
  release: { tag: string; version: string; publishedAt: string } | null;
  package: {
    name: string;
    available: boolean;
    version: string | null;
    platforms: string[] | null;
  } | null;
  documented: { version: string | null; commit: string } | null;
};

const metadata: Readonly<Record<string, ProjectMetadata>> = snapshots;

export function installVersion(facts: ProjectMetadata | null) {
  const version = facts?.documented?.version;
  if (!version || !facts?.package?.available || !/^[0-9]+\.[0-9]+\.[0-9]+$/.test(version)) return null;
  if (!facts.documented || !/^[0-9a-f]{40}$/.test(facts.documented.commit)) return null;
  if (facts.release?.version !== version || facts.package.version !== version) return null;
  return [version, 'v' + version].includes(facts.release.tag) ? version : null;
}

export function projectMetadata(slug: string) {
  const facts = Object.hasOwn(metadata, slug) ? metadata[slug] : null;
  return {
    facts,
    installVersion: installVersion(facts),
    statistics: slug === 'flutter_true_time' ? packageStats : null,
  };
}
