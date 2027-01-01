import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { projects, projectUrl } from './data/projects';
import { hideEmptyToc } from './toc';

export const onRequest = defineRouteMiddleware(({ locals }) => {
  const route = locals.starlightRoute;
  hideEmptyToc(route);
  const [, slug] = route.id.split('/');
  const project = projects.find((item) => item.slug === slug);

  if (!project) {
    route.sidebar = route.sidebar.filter((entry) =>
      entry.type === 'link' && (entry.href === '/docs/' || entry.isCurrent),
    );
    route.pagination = { prev: undefined, next: undefined };
    return;
  }

  const prefix = projectUrl(slug);
  route.sidebar = route.sidebar.flatMap<(typeof route.sidebar)[number]>((entry) => {
    if (entry.type === 'link') return entry.href.startsWith(prefix) ? [entry] : [];
    const entries = entry.entries.filter((item) => item.type === 'link' && item.href.startsWith(prefix));
    return entries.length ? [{ ...entry, entries }] : [];
  });
  if (project.slug === 'flutter_true_time') {
    const title = route.head.find((entry) => entry.tag === 'title');
    if (title) title.content = `${route.entry.data.title} | ${project.title}`;
  }

  const { prev, next } = route.pagination;
  route.pagination = {
    prev: prev?.href.startsWith(prefix) ? prev : undefined,
    next: next?.href.startsWith(prefix) ? next : undefined,
  };
});
