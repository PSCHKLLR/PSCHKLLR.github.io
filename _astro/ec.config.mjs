import { frameProjectCode } from './scripts/project-docs.mjs';

// Share the same hooks between Markdown fences and Starlight’s Code component.
export default {
  plugins: [{
    name: 'Focusable code blocks',
    hooks: {
      preprocessMetadata: frameProjectCode,
      postprocessRenderedBlockGroup({ renderedGroupContents }) {
        for (const { renderedBlockAst } of renderedGroupContents) {
          const pre = renderedBlockAst.tagName === 'pre' ? renderedBlockAst
            : renderedBlockAst.children.find((node) => node.type === 'element' && node.tagName === 'pre');
          if (pre) pre.properties.tabIndex = 0;
        }
      },
    },
  }],
};
