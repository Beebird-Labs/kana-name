"""Validate a Wikidata SPARQL JSON export against scripts/inputs/wikidata-names.rq.

This importer never writes to dist/, supplement.json or name-policy.json. It
classifies each candidate into an audit file under reviews/ so that every new
name is approved by a human before it can enter the library.

Usage:
    python3 scripts/import_wikidata.py --source "/path/to/export.json"
"""
import argparse
import datetime
import json
import re
import unicodedata
from pathlib import Path

script_dir = Path(__file__).resolve().parent
base = script_dir / 'inputs'
reviews = script_dir.parent / 'reviews'

# Mirrors the exclusions in wikidata-names.rq. Kept here so a hand-edited or
# stale export cannot slip excluded origins through.
EXCLUDED_ORIGIN_IDS = {'Q5287', 'Q20923490'}
NAME_TYPES = {'given', 'surname'}
REQUIRED_FIELDS = ['item', 'englishName', 'katakana', 'nameType', 'originLang']
ITEM_URL = re.compile(r'^https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)$')
KATAKANA = re.compile(r'^[ァ-ヶヴ・ー]+$')
ROMAN = re.compile(r"[A-Za-zÀ-ž][A-Za-zÀ-ž '\-]*")
MAX_NAME_LENGTH = 40


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


def value_of(binding, field):
    cell = binding.get(field)
    if not cell or cell.get('type') not in ('uri', 'literal'):
        return None
    return cell.get('value')


def load_bindings(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    # A flat array lacks Wikidata item URLs, so its provenance cannot be checked.
    if not isinstance(data, dict) or 'results' not in data or 'bindings' not in data.get('results', {}):
        raise ValueError('Export must be SPARQL JSON with results.bindings; flat arrays lack item URLs')
    return data['results']['bindings']


def validate(binding):
    """Return (record, None) for a usable row, or (None, reason) for a rejected row."""
    for field in REQUIRED_FIELDS:
        if not value_of(binding, field):
            return None, f'missing-{field}'
    item = ITEM_URL.match(value_of(binding, 'item'))
    if not item:
        return None, 'bad-item-url'
    origin = ITEM_URL.match(value_of(binding, 'originLang'))
    if not origin:
        return None, 'bad-origin-url'
    if origin.group(1) in EXCLUDED_ORIGIN_IDS:
        return None, 'excluded-origin'
    name_type = value_of(binding, 'nameType')
    if name_type not in NAME_TYPES:
        return None, 'bad-name-type'
    name = value_of(binding, 'englishName')
    if not ROMAN.fullmatch(name) or len(name) > MAX_NAME_LENGTH:
        return None, 'bad-name'
    katakana = value_of(binding, 'katakana')
    if not KATAKANA.fullmatch(katakana):
        return None, 'bad-katakana'
    return {
        'name': name,
        'kana': katakana,
        'nameType': name_type,
        'item': item.group(1),
        'originLang': origin.group(1),
        'originLangLabel': value_of(binding, 'originLangLabel'),
    }, None


def classify(name, approved, excluded):
    """Exclusions win over everything, so an accent-insensitive match can never restore an excluded name."""
    key = norm(name)
    if key in excluded:
        return 'conflict-excluded', None
    if key in approved:
        canonical = approved[key]
        if name == canonical:
            return 'approved-existing', canonical
        # Accent or case differences under an approved name are alternate spellings, not new names.
        return 'spelling-variant', canonical
    return 'pending-review', None


def main():
    parser = argparse.ArgumentParser(description='Classify a Wikidata name export for origin review.')
    parser.add_argument('--source', type=Path, help='SPARQL JSON export from wikidata-names.rq.')
    parser.add_argument('--out', type=Path, default=None, help='Audit file to write.')
    parser.add_argument('--apply', action='store_true',
                        help='Write approved-name spellings to scripts/inputs/wikidata-import.json for update_names.py.')
    parser.add_argument('--merge-dist', action='store_true',
                        help='Merge scripts/inputs/wikidata-import.json into dist/names.json without rerunning JMnedict.')
    args = parser.parse_args()

    if args.merge_dist:
        added = merge_dist(script_dir.parent / 'dist' / 'names.json', base / 'wikidata-import.json',
                           base / 'name-policy.json', base / 'supplement.json')
        print(f'Merged {added} Wikidata spellings into dist/names.json')
        return
    if not args.source:
        parser.error('--source is required unless --merge-dist is given')

    policy = json.loads((base / 'name-policy.json').read_text(encoding='utf-8'))
    approved = {norm(n): n for n in policy['approvedNames']}
    excluded = {norm(n) for n in policy['excludedJapaneseNames']}

    rejected = {}
    records = []
    for binding in load_bindings(args.source):
        record, reason = validate(binding)
        if reason:
            rejected[reason] = rejected.get(reason, 0) + 1
        else:
            records.append(record)

    # Deduplicate by (name, kana, item) while keeping every origin label seen.
    merged = {}
    for r in records:
        key = (r['name'], r['kana'], r['item'])
        entry = merged.setdefault(key, {**r, 'originLangs': []})
        if r['originLang'] not in [o['id'] for o in entry['originLangs']]:
            entry['originLangs'].append({'id': r['originLang'], 'label': r['originLangLabel']})

    # Accent-insensitive collisions (for example Ko/Kō) must be reviewed, not merged.
    spellings = {}
    for entry in merged.values():
        spellings.setdefault(norm(entry['name']), set()).add(entry['name'])
    collisions = {k: sorted(v) for k, v in spellings.items() if len(v) > 1}

    audit = []
    for entry in sorted(merged.values(), key=lambda e: (norm(e['name']), e['kana'], e['item'])):
        status, canonical = classify(entry['name'], approved, excluded)
        row = {
            'name': entry['name'],
            'kana': entry['kana'],
            'nameType': entry['nameType'],
            'item': f"https://www.wikidata.org/entity/{entry['item']}",
            'originLanguages': entry['originLangs'],
            'status': status,
        }
        if canonical is not None and status == 'spelling-variant':
            row['canonicalName'] = canonical
        if norm(entry['name']) in collisions:
            row['collision'] = True
        audit.append(row)

    counts = {}
    for row in audit:
        counts[row['status']] = counts.get(row['status'], 0) + 1

    out = args.out or reviews / f"wikidata-import-{datetime.date.today().isoformat()}.json"
    out.parent.mkdir(exist_ok=True)
    summary = {
        'source': args.source.name,
        'rowsRejected': rejected,
        'rowsAccepted': len(records),
        'uniqueCandidates': len(audit),
        'statusCounts': counts,
        'collisions': collisions,
        'note': 'Audit only. Nothing is written to dist/, supplement.json or name-policy.json; approve names into name-policy.json after origin review.',
    }
    out.write_text(json.dumps({'summary': summary, 'rows': audit}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f'Audit written to {out}')

    if args.apply:
        write_supplement(audit)


def merge_dist(names_path, additions_path, policy_path, supplement_path=None):
    """Append reviewed Wikidata spellings to an existing names.json, with the same rules as update_names.py."""
    policy = json.loads(policy_path.read_text(encoding='utf-8'))
    approved = {norm(n) for n in policy['approvedNames']}
    excluded = {norm(n) for n in policy['excludedJapaneseNames']}
    names = json.loads(names_path.read_text(encoding='utf-8'))
    index = {norm(row['name']): row for row in names}
    added = 0
    # User-supplied spellings sort ahead of other sources, as in update_names.py.
    for add in (json.loads(supplement_path.read_text(encoding='utf-8')) if supplement_path else []):
        if add.get('source') != 'user':
            continue
        key = norm(add['name'])
        if key not in approved or key in excluded:
            raise ValueError('User spelling is not an approved name: ' + add['name'])
        row = index.get(key)
        if row is None:
            row = {'name': add['name'], 'languages': [], 'variants': []}
            names.append(row)
            index[key] = row
        if any(v['kana'] == add['kana'] for v in row['variants']):
            continue
        row['variants'].insert(0, {k: v for k, v in add.items() if k not in ('name', 'languages', 'usage')})
        added += 1
    for add in json.loads(additions_path.read_text(encoding='utf-8')):
        key = norm(add['name'])
        if key not in approved or key in excluded:
            raise ValueError('Wikidata spelling is not an approved name: ' + add['name'])
        row = index.get(key)
        if row is None:
            # Approved Wikidata-only names get a fresh row; they carry no language tag.
            row = {'name': add['name'], 'languages': [], 'variants': []}
            names.append(row)
            index[key] = row
        if any(v['kana'] == add['kana'] for v in row['variants']):
            continue
        if add.get('origins'):
            row['origins'] = sorted(set(row.get('origins', [])) | set(add['origins']))
        row['variants'].append({k: v for k, v in add.items() if k not in ('spellings', 'origins')})
        added += 1
    names.sort(key=lambda r: norm(r['name']))
    names_path.write_text(json.dumps(names, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    meta_path = names_path.parent / 'meta.json'
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
        meta['records'] = len(names)
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    return added


def write_supplement(audit):
    """Only approved names contribute spellings. Accent-only spellings add their kana, not an alias:
    the app's accent-insensitive search already matches them, and an identical alias would show an empty 'Also spelled' line."""
    policy = json.loads((base / 'name-policy.json').read_text(encoding='utf-8'))
    rejected = {(norm(r['name']), r['kana']) for r in policy.get('rejectedWikidataReadings', [])}
    additions = {}
    for row in audit:
        if row['status'] not in ('approved-existing', 'spelling-variant'):
            continue
        canonical = row.get('canonicalName', row['name'])
        key = (norm(canonical), row['kana'])
        if key in rejected:
            continue
        qid = row['item'].rsplit('/', 1)[1]
        add = additions.setdefault(key, {
            'name': canonical,
            'kana': row['kana'],
            'source': 'wikidata',
            'id': qid,
            'url': row['item'],
            'label': f'Wikidata · {qid}',
            'items': [],
            'spellings': [],
            'origins': [],
        })
        for origin in row.get('originLanguages', []):
            if origin.get('label') and origin['label'] not in add['origins']:
                add['origins'].append(origin['label'])
        if row['item'] not in add['items']:
            add['items'].append(row['item'])
        if row['name'] not in add['spellings']:
            add['spellings'].append(row['name'])
    ordered = sorted(additions.values(), key=lambda a: (norm(a['name']), a['kana'], a['id']))
    target = base / 'wikidata-import.json'
    target.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(ordered)} Wikidata spellings written to {target}')


if __name__ == '__main__':
    main()
