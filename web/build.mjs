import { build } from 'esbuild';
import { copyFileSync } from 'node:fs';
for (const [from, to] of [
  ['@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2', 'dm-sans.woff2'],
  ['@fontsource/barlow-condensed/files/barlow-condensed-latin-600-normal.woff2', 'barlow-condensed.woff2'],
  ['@fontsource-variable/dm-sans/LICENSE', 'LICENSE-dm-sans.txt'],
  ['@fontsource/barlow-condensed/LICENSE', 'LICENSE-barlow-condensed.txt'],
  ['react/LICENSE', 'LICENSE-react.txt'],
  ['react-dom/LICENSE', 'LICENSE-react-dom.txt'],
  ['lucide-react/LICENSE', 'LICENSE-lucide.txt'],
])
  copyFileSync('node_modules/' + from, 'static/' + to);
await build({
  entryPoints: ['src/app.tsx'],
  outfile: 'static/studio.js',
  bundle: true,
  minify: true,
  target: 'es2021',
  legalComments: 'eof',
  define: { 'process.env.NODE_ENV': '"production"' },
});
