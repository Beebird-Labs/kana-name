import urllib.request
import argparse
import gzip,xml.etree.ElementTree as E,json,re,unicodedata,collections
from pathlib import Path
script_dir=Path(__file__).resolve().parent
base=script_dir/'inputs'
out=script_dir.parent/'dist'
# Refresh the source snapshot on every run; no remote service is used by the app.
cache=script_dir/'.cache'
cache.mkdir(exist_ok=True)
parser=argparse.ArgumentParser(description='Refresh reviewed non-Japanese/shared-origin name spellings.')
parser.add_argument('--source',type=Path,help='Use an existing JMnedict .xml.gz snapshot without downloading.')
args=parser.parse_args()
if args.source:
 (cache/'jmnedict.gz').write_bytes(args.source.read_bytes())
else:
 with urllib.request.urlopen('https://www.edrdg.org/pub/Nihongo/JMnedict.xml.gz',timeout=120) as response:
  (cache/'jmnedict.gz').write_bytes(response.read())
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
policy=json.loads((base/'name-policy.json').read_text())
approved={norm(n) for n in policy['approvedNames']}
excluded={norm(n) for n in policy['excludedJapaneseNames']}
shared={norm(n) for n in policy['sharedOriginNames']}
if approved & excluded or not shared <= approved:
 raise ValueError('Name policy has conflicting exclusions or unapproved shared-origin names')
pending=set()
langs={}
for locale in ['en','es','pt_BR']:
 langs[locale]={norm(x):x for x in re.findall(r"^\s*['\"](.+?)['\"],?\s*$",(base/(locale+'-first.ts')).read_text(),re.M)}
langs['pt_BR'].update({norm(x):x for x in ['José','Joana','Antônio','António','Luís','Luis','Rita','Rosa','Manuela','Manuel','Margarida','Francisca','Francisco','Teresa','Inês','Duarte','Joaquim','Fábio','Fabiano','Márcio','Marcelo','Marcela','Leandro','Leonardo','Cristiano','Maurício','Mauro','Ricardo','Ronaldo','Cláudio','Cláudia','Mônica','Sônia','Sérgio','Sandra','Renata','Renato','Patrícia','Roberta','Roberto','Regina','Luciana','Luciano','Vera','Valéria','Valter','Walter','André','Anderson','Adriano','Adriana','Afonso','Álvaro','Alberto','Alfredo','Artur','Arthur','Augusto','Bárbara','Bianca','Caetano','Cássia','Celso','César','Cíntia','Conceição','Danilo','Denise','Débora','Diana','Edson','Elaine','Eliane','Emília','Fátima','Flávia','Flávio','Gilberto','Henrique','Hugo','Ítalo','Ivan','Ivone','Jaime','Jair','Jéssica','Jorge','Josué','Juliano','Juliana','Karen','Kelly','Lourenço','Lúcia','Lucia','Lúcio','Luisa','Luísa','Marcos','Marta','Mário','Mario','Miriam','Natália','Nélson','Otávio','Osvaldo','Raquel','Raul','Rogério','Rubens','Rui','Rute','Sílvia','Silvia','Silvio','Sílvío','Tânia','Telma','Vânia','Vicente','Vítor','Vitória','Viviane','William','Wilson']})
root=E.fromstring(gzip.open(cache/'jmnedict.gz','rt').read())
rows={}
for e in root.findall('entry'):
 kana=list(dict.fromkeys(x.text for x in e.findall('r_ele/reb')+e.findall('k_ele/keb') if re.fullmatch('[ァ-ヺー・]+',x.text)))
 if not kana:continue
 for t in e.findall('trans'):
  types=[x.text for x in t.findall('name_type')]
  isgiven=any('given name' in x for x in types)
  issurname=any('surname' in x for x in types)
  unclassified='unclassified name' in types
  if not (isgiven or issurname or unclassified):continue
  for x in t.findall('trans_det'):
   name=x.text
   if not re.fullmatch(r"[A-Za-zÀ-ž][A-Za-zÀ-ž '\-]*",name) or len(name)>40:continue
   # Katakana and locale-list membership do not establish foreign origin.
   # Keep reviewed shared-origin names; never auto-admit new dictionary names.
   if norm(name) in excluded:continue
   if norm(name) not in approved:
    pending.add(name)
    continue
   ls=[l for l in langs if norm(name) in langs[l]]
   if not (isgiven or issurname) and not ls:continue
   displays=set([name]+[langs[l][norm(name)] for l in ls])
   for display in displays:
    key=norm(display)
    row=rows.setdefault(key,{'name':display,'languages':[],'variants':[]})
    row['languages']=list(dict.fromkeys(row['languages']+ls))
    for k in kana:
     v={'kana':k,'source':'jmnedict','id':e.findtext('ent_seq')}
     if v not in row['variants']:row['variants'].append(v)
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
 if not any(v['kana']==add['kana'] for v in row['variants']):
  row['variants'].append({k:v for k,v in add.items() if k!='spellings'})
# Preserve user-supplied spelling aliases across dictionary refreshes.
for name,aliases in json.loads((base/'aliases.json').read_text()).items():
 if norm(name) in rows:rows[norm(name)]['aliases']=aliases
# Select an attested familiar form for the initial preview; all alternatives remain available.
for name,kana in [('Maria','マリア'),('Lucas','ルーカス'),('Gabriel','ゲイブリエル')]:
 if norm(name) in rows:rows[norm(name)]['variants'].sort(key=lambda v:v['kana']!=kana)
# User-selected Tuttle spellings take priority over the initial preview choices.
for row in rows.values():row['variants'].sort(key=lambda v:v['source']!='tuttle')
# Include a source spelling in every record rather than fabricating language-specific readings.
data=sorted(rows.values(),key=lambda r:norm(r['name']))
(out/'names.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
meta={'records':len(data),'languageCounts':{l:sum(l in r['languages'] for r in data) for l in langs},'dictionaryDate':re.search(r'JMnedict created: ([^\n]+)',gzip.open(cache/'jmnedict.gz','rt').read()).group(1).replace(' -->','') if 'JMnedict created:' in gzip.open(cache/'jmnedict.gz','rt').read() else 'Downloaded December 5, 2026','dataLicense':'CC BY-SA 4.0'}
(out/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print(meta)
(cache/'pending-name-review.json').write_text(json.dumps(sorted(pending,key=norm),ensure_ascii=False,indent=2)+'\n')
print(f'{len(pending)} unreviewed names withheld; see scripts/.cache/pending-name-review.json')
