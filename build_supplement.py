"""Prepare offline evidence for anonymous supplemental submission; no model execution.

Run from this repository: python3 build_supplement.py --results-root /path/to/project-KV-Shield
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

HERE = Path(__file__).resolve().parent

def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()
                if k not in {'detail', 'context_id', 'upstream_commit', 'id'}}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str):
        for marker in ('/Users/', '/home/', '/private/', '/tmp/'):
            if marker in value:
                return '[local path omitted]'
    return value

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results-root', type=Path, default=HERE.parent)
    args = ap.parse_args()
    root = args.results_root.resolve()
    out = HERE / 'supplement'
    (out / 'data').mkdir(exist_ok=True)
    manifest = []
    for name in ('calibration', 'select', 'quality', 'perf', 'longbench', 'longbench_bigpool', 'security'):
        source = root / f'results/final/stala-l4/{name}.json'
        payload = json.loads(source.read_text())
        target = out / f'data/{name}.json'
        target.write_text(json.dumps(clean(payload), separators=(',', ':')) + '\n')
        manifest.append({'file': str(target.relative_to(out)),
                         'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                         'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    files = {'clinical_subset.json': 'data/clinical/clinical_subset.json',
             'multifieldqa_en_subset.json': 'data/longbench/multifieldqa_en_subset.json',
             'validation.json': 'results/final/validation/validation-combined-20261207.json'}
    for name, rel in files.items():
        source = root / rel
        target = out / 'data' / name
        target.write_text(json.dumps(clean(json.loads(source.read_text())), separators=(',', ':')) + '\n')
        manifest.append({'file': str(target.relative_to(out)),
                         'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                         'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    source = root / 'results/final/stala-l4/review-sample-claude.csv'
    target = out / 'data/review-sample-claude.csv'
    shutil.copyfile(source, target)
    manifest.append({'file': str(target.relative_to(out)), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    # Include the paper's standalone figure recipe and its saved inputs.
    figure_files = ('build_clinical_figures.py', 'figures/clinical-overhead.pdf',
                    'figures/clinical-calibration.pdf', 'figures/clinical-paired-f1.pdf',
                    'build_serving_figures.py', 'generated/tax-serving-figures.csv',
                    'generated/tax-serving-figures.json', 'figures/pa-latency-multipliers.pdf',
                    'figures/pa-memory.pdf')
    for rel in figure_files:
        source = HERE / rel
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        manifest.append({'file': rel, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    # Summarize existing calibrated timing controls without exposing raw traces.
    timing_rows = []
    for name in ('serving-cache-naive-l4-20261207.json',
                 'serving-cache-kvcloak-document-l4-20261207.json',
                 'serving-cache-kvcloak-chat-l4-20261207.json'):
        source = root / 'results/final/serving-l4' / name
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        for route in json.loads(source.read_text())['routes']:
            for comparison in route['comparisons']:
                for policy, summary in comparison['summary'].items():
                    timing_rows.append({'source': name, 'source_sha256': digest,
                                        'endpoint': route['route'], 'objective': comparison['objective'],
                                        'policy': policy, **summary})
    target = out / 'timing-controls.csv'
    with target.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(timing_rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(timing_rows)
    manifest.append({'file': 'timing-controls.csv',
                     'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    archive = HERE / 'kvdoom-analysis-supplement.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(out.rglob('*')):
            if path.is_file() and not {'__pycache__', 'build'} & set(path.relative_to(out).parts):
                data = path.read_bytes()
                for marker in (b'Vayun', b'vayun', b'/Users/', b'/home/', b'/private/', b'Columbia', b'git@github.com'):
                    if marker in data:
                        raise ValueError(f'Anonymity marker {marker!r} in {path.relative_to(out)}')
                info = zipfile.ZipInfo('kvdoom-analysis-supplement/' + str(path.relative_to(out)), (2026, 12, 10, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, data)
    print(f'Prepared {archive.name}; {len(manifest)} evidence files, no models run.')

if __name__ == '__main__':
    main()
