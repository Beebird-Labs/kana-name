import { cpSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
mkdirSync(resolve(root, 'docs'), { recursive: true });
cpSync(resolve(root, 'dist'), resolve(root, 'docs'), { recursive: true });
writeFileSync(resolve(root, 'docs/.nojekyll'), '');
console.log('Built docs/ for GitHub Pages.');
