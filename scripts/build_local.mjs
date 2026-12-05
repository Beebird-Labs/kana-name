import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = name => readFileSync(resolve(root, name), 'utf8');
const inlineJSON = name => JSON.stringify(JSON.parse(read(name))).replace(/</g, '\\u003c');
// Bundle webfonts and their licences so the single HTML file stays offline.
const styles = read('dist/styles.css').replace(/url\("(fonts\/[^"/]+\.woff2)"\)/g,
  (_, name) => `url("data:font/woff2;base64,${readFileSync(resolve(root, 'dist', name)).toString('base64')}")`);
const fontLicences = ['dela-gothic-one', 'rampart-one', 'mochiy-pop-p-one', 'noto-sans-jp-900'].map(name =>
  `<script type="text/plain" data-font-licence="${name}">${read(`dist/fonts/${name}-OFL.txt`).replace(/</g, '&lt;')}</script>`).join('\n');
let app = read('dist/app.js').replace(/^import .*?;\s*/m, '');
const loading = "const responses=await Promise.all([fetch('names.json'),fetch('meta.json')]);if(responses.some(r=>!r.ok))throw Error('Fetch failed');[names,meta]=await Promise.all(responses.map(r=>r.json()));";
if (!app.includes(loading)) throw new Error('The library loader changed. Update the standalone bundler.');
app = app.replace(loading, '[names,meta]=[LOCAL_NAMES,LOCAL_META];');
const kana = read('dist/kana.js').replace(/^export /gm, '');
const script = `(() => {\nconst LOCAL_NAMES=${inlineJSON('dist/names.json')};\nconst LOCAL_META=${inlineJSON('dist/meta.json')};\n${kana}\n${app}\nconst download=document.querySelector('a[download]');\ndownload.href=URL.createObjectURL(new Blob([JSON.stringify(LOCAL_NAMES,null,2)],{type:'application/json'}));\ndownload.download='names.json';\n})();`;
if (/<\/script/i.test(script)) throw new Error('Unsafe script closing tag in bundled content.');
let html = read('dist/index.html')
  .replace('href="./"', 'href="#"')
  .replace('<link rel="stylesheet" href="styles.css">', () => `<style>\n${styles}\n</style>\n${fontLicences}`)
  .replace('<script type="module" src="app.js"></script>', '')
  .replace('</body>', () => `<script>\n${script}\n</script>\n</body>`);
writeFileSync(resolve(root, 'Kana Name.html'), html);
console.log('Built Kana Name.html — open it directly in your browser.');
