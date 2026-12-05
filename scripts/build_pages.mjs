import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
rmSync(resolve(root, 'docs'), { recursive: true, force: true });
mkdirSync(resolve(root, 'docs'), { recursive: true });
cpSync(resolve(root, 'dist'), resolve(root, 'docs'), { recursive: true });
// Each release must load matching HTML, styles and modules, even when the
// browser still has the previous release's assets cached.
const read = name => readFileSync(resolve(root, 'docs', name), 'utf8');
const write = (name, content) => writeFileSync(resolve(root, 'docs', name), content);
const version = name => createHash('sha256').update(read(name)).digest('hex').slice(0, 12);
write('app.js', read('app.js')
  .replace("from './kana.js'", `from './kana.js?v=${version('kana.js')}'`)
  .replace("fetch('names.json')", `fetch('names.json?v=${version('names.json')}')`)
  .replace("fetch('meta.json')", `fetch('meta.json?v=${version('meta.json')}')`));
write('index.html', read('index.html')
  .replace('href="styles.css"', `href="styles.css?v=${version('styles.css')}"`)
  .replace('src="app.js"', `src="app.js?v=${version('app.js')}"`));
writeFileSync(resolve(root, 'docs/.nojekyll'), '');
console.log('Built docs/ for GitHub Pages.');
