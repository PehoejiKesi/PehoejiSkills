"""Generate plates and shaping results for an AI font reviewer."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/poj-guidelines.json'

FEATURE_TAGS = (
    ['smcp', 'c2sc', 'salt', 'swsh', 'titl', 'fina']
    + [f'ss{i:02d}' for i in range(1, 21)]
)
FEATURE_SAMPLE = 'o͘h O̍͘ Ŏ͘ ji̍t Mi̍h-kiāⁿ m̍ ḿ m̄ ṳ Ṳ O̤̍ Ṳ̍ piⁿ tīⁿ saⁿ-koan'
COMBINING_MARKS = ('\u0300', '\u0301', '\u0302', '\u0304', '\u0306', '\u030b', '\u030d', '\u0324', '\u0358')
MONO_DOT_CLUSTERS = ('o͘', 'O͘', 'ó͘', 'ò͘', 'ô͘', 'ō͘', 'ŏ͘', 'o̍͘', 'Ó͘', 'Ō͘', 'O̍͘')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_sfnt(font_path):
    """Read SFNT table presence and GSUB feature tags using stdlib only."""
    raw = font_path.read_bytes()
    info = {'tables': {'gpos': False, 'colr': False, 'svg': False}, 'features': []}
    if len(raw) < 12:
        return info
    sfnt_ver, num_tables = struct.unpack_from('>4sH', raw, 0)
    if sfnt_ver not in (b'\x00\x01\x00\x00', b'OTTO', b'true'):
        return info
    tables = {}
    for i in range(num_tables):
        off = 12 + i * 16
        if off + 16 > len(raw):
            break
        tag, _, tbl_off, tbl_len = struct.unpack_from('>4sIII', raw, off)
        tables[tag.decode('latin1')] = (tbl_off, tbl_len)
    info['tables']['gpos'] = 'GPOS' in tables
    info['tables']['colr'] = 'COLR' in tables
    info['tables']['svg'] = 'SVG ' in tables
    if 'GSUB' in tables:
        gsub_off, gsub_len = tables['GSUB']
        if gsub_off + 10 <= len(raw) and gsub_len >= 10:
            _, _, _, feat_rel = struct.unpack_from('>HHHH', raw, gsub_off)
            feat_off = gsub_off + feat_rel
            if feat_off + 2 <= len(raw):
                (feat_count,) = struct.unpack_from('>H', raw, feat_off)
                found = set()
                for i in range(feat_count):
                    rec = feat_off + 2 + i * 6
                    if rec + 4 > len(raw):
                        break
                    tag = raw[rec:rec + 4].decode('latin1')
                    found.add(tag)
                info['features'] = [t for t in FEATURE_TAGS if t in found]
    return info


def hb_shape_lines(font, lines, features=None):
    cmd = ['hb-shape', str(font), '-O', 'json', '--no-glyph-names', '--text-file=/dev/stdin']
    if features:
        cmd.insert(2, '--features=' + features)
    run = subprocess.run(cmd, input='\n'.join(lines), capture_output=True, text=True, check=True, timeout=30)
    out = run.stdout.splitlines()
    if len(out) != len(lines):
        raise ValueError('HarfBuzz did not return all requested rows')
    return [json.loads(line) for line in out]


def detect_mark_gids(font):
    shaped = hb_shape_lines(font, list(COMBINING_MARKS))
    gids = set()
    for glyphs in shaped:
        if len(glyphs) == 1 and glyphs[0]['g'] != 0:
            gids.add(glyphs[0]['g'])
    return gids


def zero_offset_marks(glyphs, mark_gids):
    hits = []
    for idx, g in enumerate(glyphs):
        if g['g'] in mark_gids and g['dx'] == 0 and g['dy'] == 0:
            if idx > 0 and glyphs[idx - 1]['ax'] > 0:
                hits.append(g['cl'])
    return hits


def detect_monospace(font):
    ascii_chars = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!-')
    shaped = hb_shape_lines(font, ascii_chars)
    widths = {sum(g['ax'] for g in row) for row in shaped if row and row[0]['g'] != 0}
    if len(widths) != 1:
        return None
    cell = next(iter(widths))
    if cell <= 0:
        return None
    check_items = list(MONO_DOT_CLUSTERS) + ['ⁿ']
    check_shaped = hb_shape_lines(font, check_items)
    mismatches = {}
    for ch, glyphs in zip(check_items, check_shaped):
        w = sum(g['ax'] for g in glyphs)
        if w != cell:
            mismatches[ch] = w
    return {'cell_width': cell, 'mismatches': mismatches}


def stack_pngs(paths, out_path):
    try:
        from PIL import Image
    except ImportError:
        return False
    imgs = [Image.open(p) for p in paths]
    w = max(im.width for im in imgs)
    h = sum(im.height for im in imgs) + 4 * (len(imgs) - 1)
    canvas = Image.new('RGB', (w, h), (255, 255, 255))
    y = 0
    for im in imgs:
        canvas.paste(im.convert('RGB'), (0, y))
        y += im.height + 4
    canvas.save(out_path)
    return True


def evidence(font, original, dest):
    data = json.loads(DATA.read_text())
    samples = {g['id']: g['samples'] for g in data['groups']}
    samples['words'] = [s['text'] for row in data['matrix'] for s in row['samples']]
    images = []
    rows = {}

    sfnt = inspect_sfnt(font)
    mark_gids = detect_mark_gids(font)
    mono = detect_monospace(font)

    def plate(name, face, size, lines, features=None):
        path = dest / (name + '.png')
        cmd = ['hb-view', str(face), '--font-size=' + str(size), '--line-space=5',
               '--text-file=/dev/stdin', '-o', str(path)]
        if features:
            cmd.insert(2, '--features=' + features)
        subprocess.run(cmd, input='\n'.join(lines), text=True, check=True, timeout=30, capture_output=True)
        images.append(path)
        rows[path.name] = lines

    study = [
        'i j ë   o o͘ o͘h ó͘h   O O͘ Ó͘ Ō͘',
        'l í ī   i̍ A̍ U̍ M̍ N̍g O̍͘   n ⁿ piⁿ',
        'tīⁿ íⁿ îⁿ i̍ⁿ éⁿ óⁿ o͘ⁿ   saⁿ-koan',
        'o̤ kó̤ kŏ̤ Ŏ̤ O̤̍   ṳ Ṳ Ṳ̍ ṳ̂iⁿ tiān-chṳ́-gia̍p',
    ]
    if mono:
        study.extend(['abcd|efgh', 'o͘ō͘ô͘ⁿ|O͘Ō͘Ô͘h'])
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
        plate('reading-' + str(i // 16 + 1), font, 23, lines[i:i + 16])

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
    shaped = hb_shape_lines(font, [v for _, _, v in inputs])

    failures = {}
    warnings = {}
    first_width = {}
    first_offsets = {}
    for (text, form, _), glyphs in zip(inputs, shaped):
        width = sum(g['ax'] for g in glyphs)
        offsets = [(g['g'], g['dx'], g['dy'], g['ax']) for g in glyphs]
        reason = []
        warn = []
        if any(g['g'] == 0 for g in glyphs):
            reason.append('missing glyph')
        if width != first_width.setdefault(text, width):
            reason.append('advance differs')
        elif offsets != first_offsets.setdefault(text, offsets):
            warn.append('glyph/offset differs across normalization')
        if zero_offset_marks(glyphs, mark_gids):
            warn.append('zero-offset combining mark (verify attachment visually)')
        if reason:
            failures.setdefault(text, {})[form] = reason
        if warn:
            warnings.setdefault(text, {})[form] = warn

    if mono and mono['mismatches']:
        dot_bad = {k: v for k, v in mono['mismatches'].items() if k != 'ⁿ'}
        if dot_bad:
            failures.setdefault('o͘ O͘', {})['monospace'] = [
                f"cell width {mono['cell_width']} broken: " + ', '.join(f'{k}={v}' for k, v in dot_bad.items())
            ]
        if 'ⁿ' in mono['mismatches']:
            failures.setdefault('piⁿ', {})['monospace'] = [
                f"cell width {mono['cell_width']} broken: ⁿ={mono['mismatches']['ⁿ']}"
            ]

    plate('normalization', font, 38, [v for s in ['Hō͘-sòaⁿ', 'kó̤', 'ṳ̂iⁿ', 'Mi̍h-kiāⁿ'] for v in typed[s].values()])

    # Feature audit plate + signals for supported user-facing OpenType features (excluding `case`)
    feature_signals = {}
    if sfnt['features']:
        feat_rows = ['default: ' + FEATURE_SAMPLE]
        feat_tags = [None] + sfnt['features']
        for tag in sfnt['features']:
            feat_rows.append(f'{tag}: ' + FEATURE_SAMPLE)
            f_glyphs = hb_shape_lines(font, [FEATURE_SAMPLE], features=tag)[0]
            sig = []
            if any(g['g'] == 0 for g in f_glyphs):
                sig.append('missing glyph')
            if zero_offset_marks(f_glyphs, mark_gids):
                sig.append('zero-offset combining mark (verify attachment visually)')
            if sig:
                feature_signals[tag] = sig
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            part_paths = []
            for idx, (tag, row_text) in enumerate(zip(feat_tags, feat_rows)):
                p = tmp_dir / f'f{idx}.png'
                cmd = ['hb-view', str(font), '--font-size=32', '--margin=12',
                       '--background=ffffff', '--foreground=000000',
                       '--text-file=/dev/stdin', '-o', str(p)]
                if tag:
                    cmd.insert(2, '--features=' + tag)
                subprocess.run(cmd, input=row_text, text=True, check=True, timeout=30, capture_output=True)
                part_paths.append(p)
            feat_png = dest / 'features.png'
            if stack_pngs(part_paths, feat_png):
                images.append(feat_png)
                rows[feat_png.name] = feat_rows
            else:
                for tag, row_text in zip(sfnt['features'], feat_rows[1:]):
                    plate(f'feature-{tag}', font, 32, [row_text], features=tag)

    meta = dict(
        candidate_path=str(font.resolve()),
        font=font.name,
        sha256=digest(font),
        original=original.name if original else None,
        instance='default',
        renderer='HarfBuzz',
        tables=sfnt['tables'],
        features=sfnt['features'],
        monospace=mono,
        groups=samples,
        failures=failures,
        warnings=warnings,
        feature_signals=feature_signals,
        guidelines={g['id']: g['check'][0] for g in data['groups']},
        normalization_rows=[(s, f) for s in ['Hō͘-sòaⁿ', 'kó̤', 'ṳ̂iⁿ', 'Mi̍h-kiāⁿ'] for f in typed[s]],
        images=[p.name for p in images],
    )
    meta.update(
        rows=rows,
        original_sha256=digest(original) if original else None,
        titles={g['id']: g['title'][0] for g in data['groups']},
        image_hashes={p.name: digest(p) for p in images},
    )
    (dest / 'evidence.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    return meta, images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--original', type=Path, help='Matching original file or directory tree')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    folder = args.input.is_dir()
    candidates = sorted(args.input.rglob('*')) if folder else [args.input]
    candidates = [p for p in candidates if p.is_file() and p.suffix.lower() in {'.otf', '.ttf'}]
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
        parser.exit(1, '\n'.join(failures) + '\n')


if __name__ == '__main__':
    main()
