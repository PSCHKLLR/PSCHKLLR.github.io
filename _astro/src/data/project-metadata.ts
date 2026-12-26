import manifest from './sync-manifest.json' with { type: 'json' };
import { projectRegistry } from './projects.ts';
import snapshots from './project-metadata.json' with { type: 'json' };
import { statsByProject } from './package-stats.ts';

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

const stable = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const metadata: Readonly<Record<string, ProjectMetadata>> = snapshots;

export function installVersion(facts: ProjectMetadata | null) {
  const version = facts?.documented?.version;
  if (!version || !facts?.package?.available || !stable.test(version)) return null;
  if (!facts.documented || !/^[0-9a-f]{40}$/.test(facts.documented.commit)) return null;
  if (facts.release?.version !== version || facts.package.version !== version) return null;
  return [version, 'v' + version].includes(facts.release.tag) ? version : null;
}

export function projectMetadata(slug: string) {
  const facts = Object.hasOwn(metadata, slug) ? metadata[slug] : null;
  return {
    facts,
    installVersion: installVersion(facts),
    statistics: statsByProject.get(slug) ?? null,
  };
}

type Snapshot = {
  repository: string;
  commit: string;
  version: string | null;
  // JSON imports infer string. resolveSource checks it against the validated registry.
  strategy: string;
  ref: string;
  files: Record<string, string>;
  outputs: Record<string, { owner: string; source: string; sha256: string }>;
};

const snapshotsBySlug: Readonly<Record<string, Snapshot>> = manifest;

// The manifest describes the last accepted files, even when polling is paused.
// A release or package response alone can never claim a local page.
export function projectSource(slug: string, topic?: string) {
  const project = projectRegistry.find(item => item.slug === slug);
  if (!project || !Object.hasOwn(snapshotsBySlug, slug)) return null;
  return resolveSource(project, topic, snapshotsBySlug[slug], projectMetadata(slug).facts);
}

export function resolveSource(
  project: typeof projectRegistry[number],
  topic: string | undefined,
  snapshot: Snapshot | null,
  facts: ProjectMetadata | null,
) {
  if (!snapshot) return null;
  const { slug } = project;
  const { repository, commit, version, strategy, ref } = snapshot;
  if (!project.repository || repository !== project.repository || !/^[a-f0-9]{40}$/.test(commit)
    || project.syncStrategy === 'manual' || strategy !== project.syncStrategy
    || (strategy === 'default-branch' ? version !== null
      : !version || !stable.test(version) || ![version, 'v' + version].includes(ref))) {
    throw new Error(`Invalid documentation revision for ${slug}`);
  }
  const output = topic ? snapshot.outputs[`_astro/src/content/docs/docs/${slug}/${topic}.md`] : null;
  if (topic && !output) return null;
  if (output) {
    const { source } = output;
    if (output.owner !== slug || !project.include.includes(source) || !source.endsWith('.md')
      || (project.routeMap?.[source] ?? source.slice(project.docsPath.length + 1, -3)) !== topic
      || !/^[a-f0-9]{64}$/.test(snapshot.files[source])) {
      throw new Error(`Invalid documentation owner or route for ${slug}/${topic}`);
    }
  }
  const root = `https://github.com/${repository}`;
  const sameProject = facts?.repository === repository;
  const pkg = sameProject && project.pubPackage && facts.package?.name === project.pubPackage
    ? facts.package : null;
  const published = pkg?.available && pkg.version && stable.test(pkg.version) ? pkg.version : null;
  const verified = published && published === version && facts?.documented?.commit === commit
    ? installVersion(facts) : null;
  const release = sameProject && facts.release && stable.test(facts.release.version)
    && [facts.release.version, 'v' + facts.release.version].includes(facts.release.tag)
    ? facts.release.version : null;
  return {
    url: output ? `${root}/blob/${commit}/${output.source}` : `${root}/tree/${commit}`,
    commit, version, published, release, installVersion: verified, packageName: project.pubPackage,
    stars: sameProject ? facts.stars : null,
    forks: sameProject ? facts.forks : null,
    license: sameProject ? facts.license : null,
    platforms: pkg?.platforms ?? null,
  };
}
