"""Offline regression checks for scripts/import_wikidata.py using a fixture export."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMPORTER = ROOT / 'scripts/import_wikidata.py'


def binding(item, name, kana, name_type='given', origin='Q1', label='Arabic'):
    row = {
        'item': {'type': 'uri', 'value': f'http://www.wikidata.org/entity/{item}'},
        'englishName': {'type': 'literal', 'value': name, 'xml:lang': 'en'},
        'katakana': {'type': 'literal', 'value': kana, 'xml:lang': 'ja'},
        'nameType': {'type': 'literal', 'value': name_type},
        'originLang': {'type': 'uri', 'value': f'http://www.wikidata.org/entity/{origin}'},
        'originLangLabel': {'type': 'literal', 'value': label, 'xml:lang': 'en'},
    }
    return row


def export(bindings):
    return {'head': {'vars': []}, 'results': {'bindings': bindings}, 'meta': {}}


with tempfile.TemporaryDirectory(prefix='kana-wikidata-') as directory:
    root = Path(directory)

    def run(payload, *, raw=None):
        source = root / 'export.json'
        source.write_text(raw if raw is not None else json.dumps(payload), encoding='utf-8')
        out = root / 'audit.json'
        result = subprocess.run(
            [sys.executable, '-I', str(IMPORTER), '--source', str(source), '--out', str(out)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise AssertionError(result.stderr)
        return json.loads(out.read_text(encoding='utf-8')), result

    # A flat array cannot prove item provenance, so it must be refused outright.
    flat = [binding('Q10', 'Aya', 'アヤ')]
    (root / 'flat.json').write_text(json.dumps(flat), encoding='utf-8')
    failed = subprocess.run(
        [sys.executable, '-I', str(IMPORTER), '--source', str(root / 'flat.json'), '--out', str(root / 'x.json')],
        capture_output=True, text=True,
    )
    assert failed.returncode != 0 and 'flat arrays' in failed.stderr

    audit, _ = run(export([
        binding('Q10', 'Unreviewed', 'アンリビュー'),                       # pending review
        binding('Q11', 'Yoshiko', 'ヨシコ', origin='Q2'),                  # excluded Japanese-only
        binding('Q12', 'Naomi', 'ナオミ', origin='Q3'),                    # approved, shared-use
        binding('Q13', 'Smith', 'スミス', name_type='surname', origin='Q4'),  # surname, approved
        binding('Q13', 'Smith', 'スミス', name_type='surname', origin='Q4'),  # exact duplicate
        binding('Q12', 'Naomi', 'ナオミ', origin='Q5'),                    # same item, second origin
        binding('Q16', 'Unsure', 'アンシュア', origin='Q5287'),            # Japan origin excluded
        binding('Q17', 'Place', 'プレース', name_type='place'),            # wrong name type
        binding('Q18', '3Lower', 'ローワー'),                              # not a Roman name
        binding('Q19', 'Kana', 'カナ', origin='Q20923490'),                # excluded origin
        binding('Q20', 'Badkana', 'Badkana'),                              # non-katakana reading
        binding('Q21', 'Ko', 'コ', origin='Q6'),                           # excluded; collides with Kō
        binding('Q22', 'Kō', 'コー', origin='Q6'),                         # accent match must not restore Ko
        binding('Q40', 'Náomi', 'ナオミ', origin='Q8'),                    # accent under approved Naomi
    ]))
    rows = {(r['name'], r['item']): r for r in audit['rows']}
    summary = audit['summary']

    assert summary['rowsRejected'] == {
        'excluded-origin': 2, 'bad-name-type': 1, 'bad-name': 1, 'bad-katakana': 1,
    }, summary['rowsRejected']
    assert rows[('Yoshiko', 'https://www.wikidata.org/entity/Q11')]['status'] == 'conflict-excluded'
    assert 'Kana' not in {r['name'] for r in audit['rows']}
    assert rows[('Unreviewed', 'https://www.wikidata.org/entity/Q10')]['status'] == 'pending-review'
    assert rows[('Naomi', 'https://www.wikidata.org/entity/Q12')]['status'] == 'approved-existing'
    smith = [r for r in audit['rows'] if r['name'] == 'Smith']
    assert len(smith) == 1 and smith[0]['status'] == 'approved-existing'
    naomi = rows[('Naomi', 'https://www.wikidata.org/entity/Q12')]
    # Accent differences under an approved name are alternate spellings of it.
    accented = rows[('Náomi', 'https://www.wikidata.org/entity/Q40')]
    assert accented['status'] == 'spelling-variant' and accented['canonicalName'] == 'Naomi'
    assert summary['collisions']['naomi'] == ['Naomi', 'Náomi']
    # Exclusions win over accent matches: Ko and Kō are both held out.
    assert summary['collisions']['ko'] == ['Ko', 'Kō']
    assert rows[('Ko', 'https://www.wikidata.org/entity/Q21')]['status'] == 'conflict-excluded'
    assert rows[('Kō', 'https://www.wikidata.org/entity/Q22')]['status'] == 'conflict-excluded'
    # Excluded Japanese-only names stay excluded even when Wikidata returns a row.
    audit_excluded, _ = run(export([binding('Q30', 'Yume', 'ユメ', origin='Q7')]))
    assert audit_excluded['rows'][0]['status'] == 'conflict-excluded'
    # Every candidate carries its item and every origin it was seen with.
    assert {o['id'] for o in naomi['originLanguages']} == {'Q3', 'Q5'}

# The merge step must only attach reviewed spellings to approved names, never to excluded ones.
sys_path = str(IMPORTER.parent)
if sys_path not in sys.path:
    sys.path.insert(0, sys_path)
import import_wikidata as importer  # noqa: E402

policy_path = ROOT / 'scripts/inputs/name-policy.json'
policy = json.loads(policy_path.read_text(encoding='utf-8'))
with tempfile.TemporaryDirectory(prefix='kana-wikidata-merge-') as directory:
    root = Path(directory)
    names_file = root / 'names.json'
    names_file.write_text(json.dumps([{
        'name': 'Naomi', 'languages': ['en'], 'variants': [{'kana': 'ナオミ', 'source': 'tuttle'}],
    }]), encoding='utf-8')
    additions = root / 'additions.json'

    additions.write_text(json.dumps([{'name': 'Naomi', 'kana': 'ナオミ', 'source': 'wikidata', 'id': 'Q12',
                                      'url': 'https://www.wikidata.org/entity/Q12', 'spellings': ['Naomi']}]),
                         encoding='utf-8')
    assert importer.merge_dist(names_file, additions, policy_path) == 0  # already present, no duplicate
    additions.write_text(json.dumps([{'name': 'Naomi', 'kana': 'ナオミー', 'source': 'wikidata', 'id': 'Q13',
                                      'url': 'https://www.wikidata.org/entity/Q13', 'spellings': ['Naomi']}]),
                         encoding='utf-8')
    assert importer.merge_dist(names_file, additions, policy_path) == 1
    merged = json.loads(names_file.read_text(encoding='utf-8'))[0]['variants']
    # Tuttle stays first; the Wikidata spelling is appended after it.
    assert merged[0]['source'] == 'tuttle' and merged[1]['source'] == 'wikidata' and 'spellings' not in merged[1]

    for bad in ['Yume', 'UnknownFixtureName']:
        additions.write_text(json.dumps([{'name': bad, 'kana': 'ユメ', 'source': 'wikidata', 'id': 'Q99'}]),
                             encoding='utf-8')
        try:
            importer.merge_dist(names_file, additions, policy_path)
        except ValueError:
            pass
        else:
            raise AssertionError(f'{bad} must not receive a Wikidata spelling')

# Shipped data: every Wikidata spelling belongs to an approved, non-excluded name.
shipped = json.loads((ROOT / 'dist/names.json').read_text(encoding='utf-8'))
approved = {importer.norm(n) for n in policy['approvedNames']}
excluded = {importer.norm(n) for n in policy['excludedJapaneseNames']}
for row in shipped:
    key = importer.norm(row['name'])
    if any(v['source'] == 'wikidata' for v in row['variants']):
        assert key in approved and key not in excluded, row['name']
        assert row['variants'][0]['source'] == 'tuttle' or not any(v['source'] == 'tuttle' for v in row['variants'])

# Rejected Wikidata readings never reach the shipped data; user spellings lead.
abe = next(row for row in shipped if row['name'] == 'Abe')
assert abe['variants'][0]['kana'] == 'アーブ' and abe['variants'][0]['source'] == 'user'
assert not any(v['kana'] == 'アベ' for v in abe['variants'])

print('Passed Wikidata import validation, provenance, exclusion, collision, merge, and rejected-reading checks.')
