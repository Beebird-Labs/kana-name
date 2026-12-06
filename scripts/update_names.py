import json,re,unicodedata
from pathlib import Path
script_dir=Path(__file__).resolve().parent
base=script_dir/'inputs'
out=script_dir.parent/'dist'
# The library is built only from reviewed inputs: supplement sources, approved Wikidata spellings and
# the locale lists. No dictionary download or remote service is used.
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
policy=json.loads((base/'name-policy.json').read_text())
approved={norm(n) for n in policy['approvedNames']}
excluded={norm(n) for n in policy['excludedJapaneseNames']}
shared={norm(n) for n in policy['sharedOriginNames']}
if approved & excluded or not shared <= approved:
 raise ValueError('Name policy has conflicting exclusions or unapproved shared-origin names')
langs={}
for locale in ['en','es','pt_BR']:
 langs[locale]={norm(x):x for x in re.findall(r"^\s*['\"](.+?)['\"],?\s*$",(base/(locale+'-first.ts')).read_text(),re.M)}
langs['pt_BR'].update({norm(x):x for x in ['José','Joana','Antônio','António','Luís','Luis','Rita','Rosa','Manuela','Manuel','Margarida','Francisca','Francisco','Teresa','Inês','Duarte','Joaquim','Fábio','Fabiano','Márcio','Marcelo','Marcela','Leandro','Leonardo','Cristiano','Maurício','Mauro','Ricardo','Ronaldo','Cláudio','Cláudia','Mônica','Sônia','Sérgio','Sandra','Renata','Renato','Patrícia','Roberta','Roberto','Regina','Luciana','Luciano','Vera','Valéria','Valter','Walter','André','Anderson','Adriano','Adriana','Afonso','Álvaro','Alberto','Alfredo','Artur','Arthur','Augusto','Bárbara','Bianca','Caetano','Cássia','Celso','César','Cíntia','Conceição','Danilo','Denise','Débora','Diana','Edson','Elaine','Eliane','Emília','Fátima','Flávia','Flávio','Gilberto','Henrique','Hugo','Ítalo','Ivan','Ivone','Jaime','Jair','Jéssica','Jorge','Josué','Juliano','Juliana','Karen','Kelly','Lourenço','Lúcia','Lucia','Lúcio','Luisa','Luísa','Marcos','Marta','Mário','Mario','Miriam','Natália','Nélson','Otávio','Osvaldo','Raquel','Raul','Rogério','Rubens','Rui','Rute','Sílvia','Silvia','Silvio','Sílvío','Tânia','Telma','Vânia','Vicente','Vítor','Vitória','Viviane','William','Wilson']})
rows={}
for add in json.loads((base/'supplement.json').read_text()):
 if norm(add['name']) not in approved or norm(add['name']) in excluded:
  raise ValueError('Review supplement name origin in name-policy.json first: '+add['name'])
 row=rows.setdefault(norm(add['name']),{'name':add['name'],'languages':[],'variants':[]})
 row['languages']=list(dict.fromkeys(row['languages']+add['languages']))
 if add.get('usage'):row['usage']=add['usage']
 variant={k:v for k,v in add.items() if k not in ['name','languages','usage']}
 if add['source']=='japanese-with-anime':
  # Supplementary alternatives never displace established preferred spellings.
  if not any(v['kana']==variant['kana'] for v in row['variants']):row['variants'].append(variant)
 else:row['variants'].insert(0,variant)
# Wikidata spellings attach only to approved, non-excluded names and append after existing sources.
wikidata_path=base/'wikidata-import.json'
for add in (json.loads(wikidata_path.read_text()) if wikidata_path.exists() else []):
 if norm(add['name']) not in approved or norm(add['name']) in excluded:
  raise ValueError('Wikidata spelling is not an approved name: '+add['name'])
 row=rows.setdefault(norm(add['name']),{'name':add['name'],'languages':[],'variants':[]})
 if add.get('origins'):row['origins']=sorted(set(row.get('origins',[]))|set(add['origins']))
 if not any(v['kana']==add['kana'] for v in row['variants']):
  row['variants'].append({k:v for k,v in add.items() if k not in ('spellings','origins')})
# Language filters come from the reviewed locale lists for every record.
for row in rows.values():
 row['languages']=list(dict.fromkeys(row['languages']+[l for l in langs if norm(row['name']) in langs[l]]))
# Preserve user-supplied spelling aliases across dictionary refreshes.
for name,aliases in json.loads((base/'aliases.json').read_text()).items():
 if norm(name) in rows:rows[norm(name)]['aliases']=aliases
# Select an attested familiar form for the initial preview; all alternatives remain available.
for name,kana in [('Maria','マリア'),('Lucas','ルーカス'),('Gabriel','ゲイブリエル')]:
 if norm(name) in rows:rows[norm(name)]['variants'].sort(key=lambda v:v['kana']!=kana)
# User-selected Tuttle spellings take priority over the initial preview choices.
for row in rows.values():row['variants'].sort(key=lambda v:v['source']!='tuttle')
# Records without any reading cannot be shown, so they are not published.
data=sorted((r for r in rows.values() if r['variants']),key=lambda r:norm(r['name']))
(out/'names.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
meta={'records':len(data),'languageCounts':{l:sum(l in r['languages'] for r in data) for l in langs},'dictionaryDate':'2026-12-05','dataLicense':'Wikidata data is CC0 1.0; other supplementary sources are cited per spelling'}
(out/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print(meta)
