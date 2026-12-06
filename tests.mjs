import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fromRomaji,toRomaji,breakdown,guessName,normalize,nameParts} from './dist/kana.js';
const examples=[['kurisutofa:','クリストファー'],['e-ma','エマ'],['joan','ジョアン'],['sha-rotto','シャロット'],['anna','アンナ'],["shin'ya",'シンヤ'],['matcha','マッチャ'],['ti','ティ'],['di','ディ'],['dji','ヂ'],['fa fi fe fo','ファフィフェフォ'],['nn','ン'],['kya kyu kyo','キャキュキョ'],['xa xtsu','ァッ'],['wo','ヲ'],['who','ウォ'],['mā','マー']];
for(const [r,k] of examples)assert.equal(fromRomaji(r).kana,k,r);
assert.ok(fromRomaji('chr!s').error);assert.equal(fromRomaji('chr!s').kana,'');
assert.equal(toRomaji('クリストファー'),'kurisutofā');assert.equal(toRomaji('アンナ'),'anna');assert.equal(toRomaji('シンヤ'),"shin'ya");assert.equal(toRomaji('マッチャ'),'matcha');assert.equal(breakdown('シャーロット').length,5);
// Read the documented small-vowel variant as cha; keep full-sized ア separate.
assert.equal(toRomaji('クリスチァン'),'kurisuchan');
assert.equal(toRomaji('クリスチャン'),'kurisuchan');
assert.equal(toRomaji('クリスチアン'),'kurisuchian');
assert.deepEqual(breakdown('チァ'),[{kana:'チァ',romaji:'cha'}]);
assert.equal(normalize('João'),'joao');assert.equal(normalize('JOSÉ'),'jose');
// Multi-part names: given, middle, and family names split on spaces and hyphens.
assert.deepEqual(nameParts('Mary Jane Smith'),['Mary','Jane','Smith']);assert.deepEqual(nameParts('  Anne-Marie  '),['Anne','Marie']);assert.deepEqual(nameParts('   '),[]);assert.deepEqual(nameParts('Jean Pierre Dupont'),['Jean','Pierre','Dupont']);
assert.equal(guessName('Mary Jane Smith','en').kana.split('・').length,3);assert.equal(guessName('Mary Jane','en').kana,guessName('Mary','en').kana+'・'+guessName('Jane','en').kana);assert.ok(guessName('Mary J2','en').error);
assert.ok(guessName('').error);assert.ok(guessName('A<script>').error);assert.equal(guessName('Peña','es').kana,'ペニャ');assert.equal(guessName('Fernanda','pt_BR').kana,'フェルナンダ');assert.notEqual(guessName('Josa','es').kana,guessName('Josa','pt_BR').kana);
const names=JSON.parse(readFileSync('./dist/names.json'));const meta=JSON.parse(readFileSync('./dist/meta.json'));
assert.equal(names.length,meta.records);assert.ok(names.length>3000);const keys=new Set();
for(const n of names){assert.ok(!keys.has(normalize(n.name)));keys.add(normalize(n.name));assert.ok(n.variants.length);for(const v of n.variants){assert.match(v.kana,/^[ァ-ヺー・]+$/);assert.ok(v.source);assert.ok(v.id||v.url)}for(const l of n.languages)assert.ok(['en','es','pt_BR'].includes(l))}
for(const l of ['en','es','pt_BR'])assert.equal(meta.languageCounts[l],names.filter(n=>n.languages.includes(l)).length);
for(const [name,k] of [['Emma','エマ'],['Christopher','クリストファー'],['José','ホセ'],['João','ジョアン'],['Matheus','マテウス']])assert.ok(names.find(n=>normalize(n.name)===normalize(name))?.variants.some(v=>v.kana===k));
// Preserve the user's Tuttle preference, including names with older dictionary alternatives.
for(const [name,k] of [['Anna','アナ'],['Gabriel','ガブリエル'],['Jared','ジェレッド'],['Alexandria','アレクサンドリア'],['Tucker','タカー']]){
 const row=names.find(n=>normalize(n.name)===normalize(name));assert.equal(row?.variants[0].kana,k,name);assert.equal(row.variants[0].source,'tuttle',name);
}
assert.deepEqual(names.find(n=>n.name==='Jared').aliases,['Jarred','Jarod']);
const renaut=names.find(n=>n.name==='Renaut');
assert.equal(renaut?.variants[0].kana,'レノー');
assert.equal(renaut.variants[0].source,'user');
assert.equal(renaut.usage,'South African');
assert.deepEqual(renaut.languages,[]);
assert.deepEqual(renaut.aliases,['Renaud','Renault']);
const aliases=JSON.parse(readFileSync('./scripts/inputs/aliases.json'));
assert.deepEqual(aliases.Jared,['Jarred','Jarod']);
assert.deepEqual(renaut.aliases,aliases.Renaut);
const custom=JSON.parse(readFileSync('./scripts/inputs/supplement.json')).find(n=>n.name==='Renaut');
assert.equal(custom.kana,renaut.variants[0].kana);
assert.equal(custom.usage,renaut.usage);
assert.equal(custom.source,'user');
assert.equal(names.filter(n=>['Renaut','Renaud','Renault'].includes(n.name)).length,1);
const policy=JSON.parse(readFileSync('./scripts/inputs/name-policy.json'));
const approved=new Set(policy.approvedNames.map(normalize));
const excluded=new Set(policy.excludedJapaneseNames.map(normalize));
// Shared-origin names stay approved and never excluded. A name with no remaining reading is withheld until a source supplies one.
for(const name of policy.sharedOriginNames)assert.ok(policy.approvedNames.map(normalize).includes(normalize(name)),`Shared-origin name not approved: ${name}`);
for(const name of excluded)assert.ok(!keys.has(name),`Reintroduced Japanese-only name: ${name}`);
for(const name of keys)assert.ok(approved.has(name),`Unreviewed library name: ${name}`);
for(const name of ['Yume','Taiyo','Yoshiko','Akiko','Haruka'])assert.ok(excluded.has(normalize(name)));
for(const [name,kana] of [['Smith','スミス'],['Jones','ジョーンズ'],['Pereira','ペレイラ'],['Mori','モリ']]){
 assert.ok(names.find(n=>n.name===name)?.variants.some(v=>v.kana===kana&&v.source==='japanese-with-anime'&&v.url.startsWith('https://names.japanesewithanime.com/')));
}
for(const row of names)if(row.variants.some(v=>v.source==='tuttle'))assert.equal(row.variants[0].source,'tuttle',row.name);
execFileSync('python3',['scripts/test_name_policy.py'],{stdio:'inherit'});
execFileSync('python3',['scripts/test_import_wikidata.py'],{stdio:'inherit'});
console.log(`Passed romaji, pronunciation rules, and source integrity checks for ${names.length} name records.`);
