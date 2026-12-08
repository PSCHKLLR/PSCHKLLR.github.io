import themeHead from './components/theme-head.html?raw';
import themeSelect from './components/theme-select.html?raw';

// The preview uses the live HTML as its content source until the Astro homepage is rebuilt.
export function stylePortfolio(document: string) {
  return document
    .replace(/ +<meta name="theme-color"[^>]*>\n/g, '')
    .replace(/ +<script src="script\.js\?v=\d+"><\/script>\n/, '')
    .replace('</head>', `${themeHead}<link rel="stylesheet" href="/portfolio.css" />\n</head>`)
    .replace(/<button\b[^>]*\bid="theme-toggle"[^>]*>[\s\S]*?<\/button>/, themeSelect);
}
