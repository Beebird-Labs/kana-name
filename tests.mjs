import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fromRomaji,toRomaji,breakdown,guessName,normalize} from './dist/kana.js';
const examples=[['kurisutofa:','クリストファー'],['e-ma','エマ'],['joan','ジョアン'],['sha-rotto','シャロット'],['anna','アンナ'],["shin'ya",'シンヤ'],['matcha','マッチャ'],['ti','ティ'],['di','ディ'],['dji','ヂ'],['fa fi fe fo','ファフィフェフォ'],['nn','ン'],['kya kyu kyo','キャキュキョ'],['xa xtsu','ァッ'],['wo','ヲ'],['who','ウォ'],['mā','マー']];
for(const [r,k] of examples)assert.equal(fromRomaji(r).kana,k,r);
assert.ok(fromRomaji('chr!s').error);assert.equal(fromRomaji('chr!s').kana,'');
assert.equal(toRomaji('クリストファー'),'kurisutofā');assert.equal(toRomaji('アンナ'),'anna');assert.equal(toRomaji('シンヤ'),"shin'ya");assert.equal(toRomaji('マッチャ'),'matcha');assert.equal(breakdown('シャーロット').length,5);
assert.equal(normalize('João'),'joao');assert.equal(normalize('JOSÉ'),'jose');
assert.ok(guessName('').error);assert.ok(guessName('A<script>').error);assert.equal(guessName('Peña','es').kana,'ペニャ');assert.equal(guessName('Fernanda','pt_BR').kana,'フェルナンダ');assert.notEqual(guessName('Josa','es').kana,guessName('Josa','pt_BR').kana);
const names=JSON.parse(readFileSync('./dist/names.json'));const meta=JSON.parse(readFileSync('./dist/meta.json'));
assert.equal(names.length,meta.records);assert.ok(names.length>4000);const keys=new Set();
for(const n of names){assert.ok(!keys.has(normalize(n.name)));keys.add(normalize(n.name));assert.ok(n.variants.length);for(const v of n.variants){assert.match(v.kana,/^[ァ-ヺー・]+$/);assert.ok(v.source);assert.ok(v.id||v.url)}for(const l of n.languages)assert.ok(['en','es','pt_BR'].includes(l))}
for(const l of ['en','es','pt_BR'])assert.equal(meta.languageCounts[l],names.filter(n=>n.languages.includes(l)).length);
for(const [name,k] of [['Emma','エマ'],['Christopher','クリストファー'],['José','ホセ'],['João','ジョアン'],['Matheus','マテウス']])assert.ok(names.find(n=>normalize(n.name)===normalize(name))?.variants.some(v=>v.kana===k));
console.log(`Passed romaji, pronunciation rules, and source integrity checks for ${names.length} name records.`);
