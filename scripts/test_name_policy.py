"""Exercise the dictionary build offline in an isolated fixture tree."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent

with tempfile.TemporaryDirectory(prefix='kana-name-policy-') as directory:
    root = Path(directory)
    (root / 'dist').mkdir()
    (root / 'scripts').mkdir()
    shutil.copytree(ROOT / 'scripts/inputs', root / 'scripts/inputs')
    shutil.copy(ROOT / 'scripts/update_names.py', root / 'scripts/update_names.py')
    command = [sys.executable, '-I', str(root / 'scripts/update_names.py')]
    subprocess.run(command, check=True, capture_output=True, text=True)
    rows = json.loads((root / 'dist/names.json').read_text())
    names = {row['name'] for row in rows}
    policy = json.loads((ROOT / 'scripts/inputs/name-policy.json').read_text())
    excluded = set(policy['excludedJapaneseNames'])
    # Japanese-only names never reach the build, whatever locale tag or reading they carry.
    assert not names & excluded, sorted(names & excluded)[:10]
    # Only approved names are published, and every published name has a reading.
    approved = set(policy['approvedNames'])
    assert names <= approved, sorted(names - approved)[:10]
    assert all(row['variants'] for row in rows)
    # Unreviewed supplement names are refused.
    supplement = root / 'scripts/inputs/supplement.json'
    original = json.loads((ROOT / 'scripts/inputs/supplement.json').read_text())
    supplement.write_text(json.dumps(original + [{
        'name': 'UnreviewedFixture', 'languages': ['en'], 'kana': 'フィクスチャ', 'source': 'user', 'id': 'test',
    }]))
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0 and 'Review supplement name origin' in result.stderr
    # Japanese-only names listed as supplements are refused too.
    supplement.write_text(json.dumps(original + [{
        'name': sorted(excluded)[0], 'languages': ['en'], 'kana': 'ユメ', 'source': 'user', 'id': 'test',
    }]))
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0
print('Passed offline dictionary build, exclusion, and approval checks.')
