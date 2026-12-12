"""Build selectable reading specimens from the audited face and the paired source text."""
import base64
from html import escape
import json
from pathlib import Path
import subprocess
import unicodedata

DATA = Path(__file__).resolve().parents[1] / 'data'
MARKS = {2: '\u0301', 3: '\u0300', 5: '\u0302', 7: '\u0304', 8: '\u030d', 9: '\u0306'}


def marked_rows(matrix):
    for row in matrix:
        base = unicodedata.normalize('NFD', row['base'])
        for case in (base, base.upper()):
            forms = []
            for sample in row['samples']:
                mark = MARKS.get(sample['tone'])
                if mark:
                    forms.append(unicodedata.normalize('NFC', case[0] + mark + case[1:]))
            yield ' '.join(forms)


def demo_sections(font):
    data = json.loads((DATA / 'demo.json').read_text())
    matrix = json.loads((DATA / 'poj-guidelines.json').read_text())['matrix']
    text = []

    def specimen(value, lang='nan-Latn'):
        text.append(value)
        return f'<p class="specimen" lang="{lang}">{escape(value)}</p>'

    inventory = ''.join(f'<h3>{escape(label)}</h3>' + specimen(' '.join(items))
                        for label, items in data['inventory'].items())
    tones = ''.join(specimen(value) for value in marked_rows(matrix))
    words = specimen(' '.join(data['words']))
    article = data['article']
    versions = []
    for key, label, lang in [('poj', 'POJ / Pe̍h-ōe-jī', 'nan-Latn'),
                             ('hanlo', 'Han-Lo / 漢羅', 'nan-Hant')]:
        versions.append(f'<article><h3>{label}</h3>{specimen(article[key], lang)}</article>')
    sections = (
        '<section id="inventory"><h2>POJ consonants and finals</h2>'
        '<p>Initials and finals follow the SiangSiangTuiTui inventory. Syllabic nasals and coastal vowels follow below.</p>'
        + inventory + f'<a href="{escape(data["source"])}">SiangSiangTuiTui symbol sets</a></section>'
        '<section id="tones"><h2>Letters with tone marks</h2><p>Lowercase and uppercase pairs, using the tones attested in the skill’s word matrix. Tone 9 uses the POJ breve.</p>'
        + tones + '</section><section id="spacing"><h2>Word spacing</h2>' + words + '</section>'
        '<section id="article"><h2>Sample text in POJ and Han-Lo</h2>'
        + f'<p>{escape(article["source"])}</p><h3>Sample text copyright</h3><p>{escape(article["notice"])} '
        + f'<a href="{escape(article["copyright_url"])}">Original copyright notice</a></p>'
        '<p>The browser uses the audited face where available and system fallback for missing characters, including Han characters.</p>'
        + ''.join(versions) + '</section>')
    corpus = '\n'.join(text)
    characters = set(corpus + unicodedata.normalize('NFD', corpus))
    unicodes = ','.join(f'{ord(c):X}' for c in sorted(characters))
    subset = subprocess.run(['hb-subset', str(font), '--unicodes=' + unicodes, '--layout-features=*', '-o', '-'],
                            check=True, capture_output=True, timeout=60).stdout
    if subset[:4] not in (b'OTTO', b'\x00\x01\x00\x00'):
        raise ValueError('Invalid specimen font subset')
    mime = 'font/otf' if subset.startswith(b'OTTO') else 'font/ttf'
    return sections, f'data:{mime};base64,' + base64.b64encode(subset).decode('ascii')
