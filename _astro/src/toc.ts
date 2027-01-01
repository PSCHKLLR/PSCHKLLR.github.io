type RouteWithToc = { toc?: { items: readonly unknown[] } };

// A page whose only table-of-contents entry is the title has no sections to
// list, so the outline stays hidden instead of offering a single link.
export function hideEmptyToc(route: RouteWithToc) {
  if (route.toc && route.toc.items.length === 1) route.toc = undefined;
}
