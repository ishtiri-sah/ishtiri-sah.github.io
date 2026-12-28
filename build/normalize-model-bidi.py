"""Apply display-only bidi isolation to explicitly approved pages; audit is read-only."""
from argparse import ArgumentParser
from pathlib import Path
from model_bidi import isolate_html

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / 'build/data/model-bidi-pages.txt'


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('--audit', action='store_true')
    args = ap.parse_args()
    paths = (sorted(ROOT.glob('*.html')) + sorted((ROOT / 'prices').rglob('*.html')) if args.audit
             else [ROOT / line for line in MANIFEST.read_text().splitlines() if line and not line.startswith('#')])
    changed = 0
    for path in paths:
        if not path.exists():
            continue
        source = path.read_text(encoding='utf-8')
        updated = isolate_html(source)
        if source == updated:
            continue
        changed += 1
        if args.audit:
            print(path.relative_to(ROOT))
        else:
            path.write_text(updated, encoding='utf-8')
    print(f'{len(paths)} pages checked; {changed} '+('candidates' if args.audit else 'pages normalized'))


if __name__ == '__main__':
    main()
