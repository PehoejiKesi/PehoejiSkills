"""Compile an AI's saved review and verified evidence into one offline HTML file."""
from demo import demo_sections
import subprocess
import argparse
import base64
import hashlib
from html import escape
import json
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile

TEMPLATE = Path(__file__).resolve().parents[1] / 'templates/report.html'
LABELS = {'pass':'Pass', 'issue':'Issue', 'inconclusive':'Inconclusive'}


def required(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Expected non-empty review text')
    return escape(text)


def prompt_block(index, text):
    return (f'<details><summary>Repair prompt</summary><pre id="prompt-{index}">{escape(text)}</pre>'
            f'<button data-prompt="prompt-{index}">Copy prompt</button></details>')


def render(evidence_path, review_path, font=None):
    raw = evidence_path.read_bytes()
    meta = json.loads(raw)
    review = json.loads(review_path.read_text())
    if review['evidence_sha256'] != hashlib.sha256(raw).hexdigest():
        raise ValueError('Review and evidence fingerprints differ')
    checks = review['checks']
    if set(checks) != set(meta['groups']):
        raise ValueError('Supply a verdict and observation for every guideline')
    issue_groups = {g for f in review['findings'] for g in f['groups']}
    if issue_groups != {g for g,c in checks.items() if c['status'] == 'issue'}:
        raise ValueError('Every issue guideline must have an associated finding')
    cards = []
    for group, samples in meta['groups'].items():
        check = checks[group]
        state = check['status']
        if state != 'issue' and any(s in meta['failures'] for s in samples):
            raise ValueError('A shaping failure requires an issue verdict for ' + group)
        cards.append(f'<article><strong class="{state}">{LABELS[state]}</strong><h3>{escape(meta["titles"][group])}</h3>'
                     f'<p>{required(check["observation"])}</p></article>')
    mandatory = [c['status'] for g,c in checks.items() if g != 'kpl']
    verdict = next((s for s in ('issue','inconclusive') if s in mandatory),'pass')
    plates = []
    for num,name in enumerate(meta['images'],1):
        if Path(name).name != name or not name.endswith('.png'):
            raise ValueError('Invalid specimen filename')
        data = (evidence_path.parent/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != meta['image_hashes'][name]:
            raise ValueError('Specimen changed since preparation: ' + name)
        caption = escape(name[:-4].replace('-',' ').capitalize())
        rows = meta['rows'][name]
        if name == 'normalization.png':
            rows = [f'{form} · {s}' for s,form in meta['normalization_rows']]
        listing = ''.join('<li>'+escape(row)+'</li>' for row in rows)
        plates.append(f'<figure id="plate-{num}"><figcaption>{num}. {caption}</figcaption>'
                      f'<img alt="{caption}" src="data:image/png;base64,{base64.b64encode(data).decode()}">'
                      f'<details><summary>Specimen text in row order</summary><ol>{listing}</ol></details></figure>')
    findings, prompts = [], []
    for num,item in enumerate(review['findings'],1):
        sample = item['sample']
        if not any(sample in meta['groups'][g] for g in item['groups']):
            raise ValueError('Finding sample must be an exact specimen in an affected guideline')
        location = meta['images'].index(item['image'])+1
        codes = ' '.join(f'U+{ord(c):04X}' for c in sample)
        for field in ('observation','fix','retest'):
            required(item[field])
        prompt = (f"Repair {meta['font']} ({meta['instance']}, SHA-256 {meta['sha256']}).\n"
                  f"Specimen: {sample} ({codes})\n{item['observation']}\n"
                  f"{item['fix']}\nAcceptance test: {item['retest']}")
        prompts.append(prompt)
        findings.append(f'<article><h3>{escape(sample)}</h3><code>{codes}</code><p>{escape(item["observation"])}</p>'
                        f'<p>{escape(item["fix"])}</p><p>{escape(item["retest"])}</p>'
                        f'<a href="#plate-{location}">See specimen {location}</a>{prompt_block(num,prompt)}</article>')
    failed = [escape(s)+' · '+escape('; '.join(f'{f}: {", ".join(reasons)}' for f,reasons in forms.items()))
              for s,forms in meta['failures'].items()]
    sections = dict(font=escape(meta['font']), summary=required(review['summary']), sha=escape(meta['sha256']),
                    verdict=verdict,label=LABELS[verdict],instance=escape(meta['instance']),renderer=escape(meta['renderer']),
                    original=escape('Original: '+meta['original'] if meta['original'] else 'Original face unavailable'),
                    checks=''.join(cards), plates=''.join(plates), limitations=required(review['limitations']),
                    failures='<details><summary>Shaping failures</summary><ul><li>'+'</li><li>'.join(failed)+'</li></ul></details>' if failed else '',
                    findings='<section><h2>Findings</h2>'+''.join(findings)+'</section>' if findings else '',
                    combined='<section><h2>Combined repair prompt</h2>'+prompt_block('all','\n\n'.join(prompts))+'</section>' if prompts else '')
    candidate = font or meta.get('candidate_path')
    if not candidate or not Path(candidate).is_file():
        raise ValueError('Supply the audited TTF or OTF with --font to build the reading specimens')
    if hashlib.sha256(Path(candidate).read_bytes()).hexdigest() != meta['sha256']:
        raise ValueError('Specimen font differs from reviewed font')
    sections['demo'], sections['demo_font'] = demo_sections(candidate)
    return Template(TEMPLATE.read_text()).substitute(sections)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence',type=Path)
    parser.add_argument('review',type=Path)
    parser.add_argument('--font', type=Path, help='Audited face for older or relocated evidence')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    try:
        html = render(args.evidence,args.review,args.font)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with NamedTemporaryFile(mode='w', encoding='utf-8',dir=args.out.parent,delete=False) as f:
            f.write(html)
        Path(f.name).replace(args.out)
    except (KeyError,IndexError,TypeError,ValueError,OSError,subprocess.SubprocessError) as error:
        parser.exit(1,f'Cannot build report: {error}\n')
