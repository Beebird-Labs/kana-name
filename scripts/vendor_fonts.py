"""Refresh the locally bundled Google Fonts katakana subsets (requires internet)."""
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEST = Path(__file__).resolve().parent.parent / 'dist' / 'fonts'
FONTS = [('Dela Gothic One', 'delagothicone', 'dela-gothic-one', 400),
         ('Rampart One', 'rampartone', 'rampart-one', 400),
         ('Mochiy Pop P One', 'mochiypoppone', 'mochiy-pop-p-one', 400),
         ('Noto Sans JP', 'notosansjp', 'noto-sans-jp-900', 900)]
# The name library and builder emit full-width katakana, including small kana,
# the long-vowel mark and separator. Include the entire block for future names.
TEXT = ''.join(chr(code) for code in range(0x30A0, 0x3100))
USER_AGENT = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
              'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

def download(url):
    with urlopen(Request(url, headers={'User-Agent': USER_AGENT}), timeout=30) as response:
        return response.read()

DEST.mkdir(parents=True, exist_ok=True)
for family, source, filename, weight in FONTS:
    css = download('https://fonts.googleapis.com/css2?' + urlencode({'family': f'{family}:wght@{weight}', 'text': TEXT})).decode()
    if f'font-weight: {weight};' not in css:
        raise RuntimeError(f'Wrong weight returned for {family}')
    match = re.search(r'src: url\((https://fonts\.gstatic\.com/[^)]+)\) format\(\'woff2\'\)', css)
    if not match:
        raise RuntimeError(f'No WOFF2 subset returned for {family}')
    font = download(match[1])
    if font[:4] != b'wOF2':
        raise RuntimeError(f'Invalid WOFF2 data for {family}')
    license_text = download(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{source}/OFL.txt')
    (DEST / f'{filename}.woff2').write_bytes(font)
    (DEST / f'{filename}-OFL.txt').write_text('\n'.join(line.rstrip() for line in license_text.decode().splitlines()) + '\n')
    print(f'{family}: {len(font):,} bytes')
