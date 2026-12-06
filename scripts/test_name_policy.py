"""Exercise the actual dictionary importer offline in an isolated fixture tree."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent

with tempfile.TemporaryDirectory(prefix='kana-name-policy-') as directory:
    root = Path(directory)
    (root / 'dist').mkdir()
    (root / 'scripts').mkdir()
    shutil.copytree(ROOT / 'scripts/inputs', root / 'scripts/inputs')
    shutil.copy(ROOT / 'scripts/update_names.py', root / 'scripts/update_names.py')
    # Yoshiko appears in the English locale list. Neither that tag nor a
    # katakana reading may bypass the exclusion. Unknown names stay withheld.
    examples = [
        ('Yume', 'ユメ'), ('Taiyo', 'タイヨ'), ('Yoshiko', 'ヨシコ'),
        ('Naomi', 'ナオミ'), ('Ken', 'ケン'), ('Mari', 'マリ'), ('Yuri', 'ユリ'),
        ('Airi', 'アイリ'), ('Chika', 'チカ'), ('Kairi', 'カイリ'),
        ('UnreviewedFixture', 'フィクスチャ'), ('UnreviewedLocale', 'フィクスチャ'),
    ]
    locale = root / 'scripts/inputs/en-first.ts'
    with locale.open('a') as stream:
        stream.write("\n'UnreviewedLocale',\n")
    entries = ''.join(
        f'<entry><ent_seq>{i}</ent_seq><r_ele><reb>{kana}</reb></r_ele>'
        f'<trans><name_type>given name</name_type><trans_det>{escape(name)}</trans_det>'
        '</trans></entry>' for i, (name, kana) in enumerate(examples)
    )
    entries += ''.join(
        f'<entry><ent_seq>{100+i}</ent_seq><r_ele><reb>{kana}</reb></r_ele>'
        f'<trans><name_type>{kind}</name_type><trans_det>{name}</trans_det>'
        '</trans></entry>' for i, (name, kana, kind) in enumerate([
            ('Smith', 'スミース', 'surname'),
            ('Kiyoko', 'キヨコ', 'surname'),
            ('UnreviewedSurname', 'フィクスチャ', 'surname'),
            ('Smith', 'プレース', 'place name'),
            ('Anna', 'アンナー', 'given name'),
        ])
    )
    snapshot = root / 'fixture.xml.gz'
    snapshot.write_bytes(gzip.compress(
        ('<JMnedict><!-- JMnedict created: 2026-12-05 -->' + entries + '</JMnedict>').encode()
    ))
    command = [sys.executable, str(root / 'scripts/update_names.py'), '--source', str(snapshot)]
    subprocess.run(command, check=True, capture_output=True, text=True)
    rows = json.loads((root / 'dist/names.json').read_text())
    names = {row['name'] for row in rows}
    assert not names & {'Yume', 'Taiyo', 'Yoshiko', 'Kiyoko', 'UnreviewedSurname', 'UnreviewedFixture', 'UnreviewedLocale'}
    assert {'Naomi', 'Ken', 'Mari', 'Yuri', 'Airi', 'Chika', 'Kairi', 'Renaut'} <= names
    pending = json.loads((root / 'scripts/.cache/pending-name-review.json').read_text())
    assert set(pending) == {'UnreviewedFixture', 'UnreviewedLocale', 'UnreviewedSurname'}
    smith = next(row for row in rows if row['name'] == 'Smith')
    assert any(v['kana'] == 'スミース' and v['source'] == 'jmnedict' for v in smith['variants'])
    assert not any(v['kana'] == 'プレース' for v in smith['variants'])
    assert next(row for row in rows if row['name'] == 'Anna')['variants'][0]['source'] == 'tuttle'
    meta = json.loads((root / 'dist/meta.json').read_text())
    assert meta['records'] == len(rows)
    for language, count in meta['languageCounts'].items():
        assert count == sum(language in row['languages'] for row in rows)
    for name in ['Yume', 'UnreviewedFixture']:
        supplement = root / 'scripts/inputs/supplement.json'
        original = json.loads((ROOT / 'scripts/inputs/supplement.json').read_text())
        supplement.write_text(json.dumps(original + [{
            'name': name, 'languages': ['en'], 'kana': 'ユメ', 'source': 'user', 'id': 'test',
        }]))
        result = subprocess.run(command, capture_output=True, text=True)
        assert result.returncode != 0 and 'Review supplement name origin' in result.stderr
print('Passed offline importer exclusion, shared-origin, locale, and supplement regression checks.')
