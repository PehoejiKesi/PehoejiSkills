"""Generate plates and shaping results for an AI font reviewer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/poj-guidelines.json'



def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evidence(font, original, dest):
    data = json.loads(DATA.read_text())
    samples = {g['id']: g['samples'] for g in data['groups']}
    samples['words'] = [s['text'] for row in data['matrix'] for s in row['samples']]
    images = []
    rows = {}

    def plate(name, face, size, lines):
        path = dest / (name + '.png')
        subprocess.run(['hb-view', str(face), '--font-size=' + str(size), '--line-space=5',
                        '--text-file=/dev/stdin', '-o', str(path)], input='\n'.join(lines),
                       text=True, check=True, timeout=30, capture_output=True)
        images.append(path)
        rows[path.name] = lines

    study = ['i j ë   o o͘ o͘h ó͘h   O O͘ Ó͘ Ō͘', 'l í ī   i̍ A̍ M̍   n ⁿ piⁿ',
             'o̤ kó̤   ṳ ṳ̂iⁿ tiān-chṳ́-gia̍p']
    plate('candidate-detail', font, 70, study)
    if original:
        plate('original-donors', original, 70, ['i j ë   o O', 'l í ī   i A M   n'])
    lines = ['   '.join(row['samples'][i]['text'] for i in range(len(row['samples'])))
             for row in data['matrix']]
    for group, strings in samples.items():
        if group != 'words':
            lines.extend(strings)
    # Keep sheets legible at image-model resolution and include connected reading-size rows.
    for i in range(0, len(lines), 16):
        plate('reading-' + str(i // 16 + 1), font, 23, lines[i:i+16])
    typed = {}
    for texts in samples.values():
        for text in texts:
            nfd = unicodedata.normalize('NFD', text)
            forms = {'NFC': unicodedata.normalize('NFC', text), 'NFD': nfd}
            reverse = re.sub('([\u0300-\u030d])\u0358', '\u0358\\1', nfd)
            if reverse != nfd:
                forms['dot-first'] = reverse
            typed[text] = forms
    inputs = [(text, form, value) for text, forms in typed.items() for form, value in forms.items()]
    run = subprocess.run(['hb-shape', str(font), '-O', 'json', '--no-glyph-names','--text-file=/dev/stdin'],
                         input='\n'.join(v for _, _, v in inputs), capture_output=True,
                         text=True, check=True, timeout=30)
    failures = {}
    first = {}
    shaped = run.stdout.splitlines()
    if len(shaped) != len(inputs):
        raise ValueError('HarfBuzz did not return all requested rows')
    for (text, form, _), line in zip(inputs, shaped):
        glyphs = json.loads(line)
        width = sum(g['ax'] for g in glyphs)
        reason = []
        if any(g['g'] == 0 for g in glyphs):
            reason.append('missing glyph')
        if width != first.setdefault(text, width):
            reason.append('advance differs')
        if reason:
            failures.setdefault(text, {})[form] = reason
    plate('normalization',font,38,[v for s in ['Hō͘-sòaⁿ','kó̤','ṳ̂iⁿ','Mi̍h-kiāⁿ'] for v in typed[s].values()])
    meta = dict(font=font.name,sha256=digest(font),original=original.name if original else None,
                instance='default', renderer='HarfBuzz', groups=samples, failures=failures,
                guidelines={g['id']:g['check'][0] for g in data['groups']},
                normalization_rows=[(s,f) for s in ['Hō͘-sòaⁿ','kó̤','ṳ̂iⁿ','Mi̍h-kiāⁿ'] for f in typed[s]],
                images=[p.name for p in images])
    meta.update(rows=rows, original_sha256=digest(original) if original else None,
                titles={g['id']:g['title'][0] for g in data['groups']},
                image_hashes={p.name:digest(p) for p in images})
    (dest/'evidence.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    return meta, images



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--original', type=Path, help='Matching original file or directory tree')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    folder = args.input.is_dir()
    candidates = sorted(args.input.rglob('*')) if folder else [args.input]
    candidates = [p for p in candidates if p.is_file() and p.suffix.lower() in {'.otf','.ttf'}]
    if not candidates:
        parser.error('No TTF or OTF files found.')
    if folder and args.original and not args.original.is_dir():
        parser.error('For a folder input, supply an original directory with matching relative paths.')
    failures = []
    for font in candidates:
        relative = font.relative_to(args.input) if folder else Path(font.name)
        original = args.original
        if original and original.is_dir():
            original = original / relative
        dest = args.out / relative
        dest.mkdir(parents=True, exist_ok=True)
        try:
            evidence(font, original, dest)
            print(dest / 'evidence.json')
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            failures.append(f'{relative}: {error}')
    if failures:
        parser.exit(1, '\n'.join(failures)+'\n')


if __name__ == '__main__':
    main()
