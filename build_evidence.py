"""Extract saved evidence for the STALA draft; does not run model experiments."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
os.environ.setdefault('MPLCONFIGDIR', '/tmp/kvshield-paper-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def read(path):
    return json.loads(path.read_text())


def write_csv(path, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def profiles():
    paths = sorted((ROOT / 'results/final/profile-t4').glob('*.json'))
    paths += sorted((ROOT / 'results/final/defense-profile-l4').rglob('*.json'))
    rows = []
    for path in paths:
        report = read(path)
        section = report.get('sections', {}).get('serving')
        if section is None and report.get('experiment') == 'defense-profile-serving':
            section = report
        if not section or 'cells' not in section:
            continue
        for cell in section['cells']:
            reps = cell['repetitions']
            for arm in reps[0]['arms']:
                row = dict(source=str(path.relative_to(ROOT)), users=cell['users'],
                           tokens=cell['doc_tokens_target'], reuse=cell['reuse_rate'],
                           arm=arm, repetitions=len(reps))
                for key in ['ingest_http_ms_mean', 'chat_ttft_ms_median', 'throughput_rps',
                            'pool_bytes', 'session_bytes', 'token_hit_rate', 'answer_accuracy']:
                    vals = [r['arms'][arm]['summary'][key] for r in reps]
                    row[key] = statistics.median(vals)
                for key in ['ingest_latency_increase', 'chat_ttft_increase', 'throughput_change',
                            'pool_bytes_change', 'accuracy_drop_points']:
                    vals = [r['vs_none'].get(arm, {}).get(key) for r in reps]
                    if all(v is not None for v in vals):
                        row[key] = statistics.median(vals)
                        row[key + '_min'] = min(vals)
                        row[key + '_max'] = max(vals)
                rows.append(row)
    write_csv(HERE / 'generated/profiles.csv', rows)
    return rows


def plot(rows):
    plt.rcParams.update({'font.family': 'serif', 'font.size': 10, 'pdf.fonttype': 42})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.1), constrained_layout=True)
    chosen = [
        ('light4', 'isolation', 'Isolation'),
        ('light4', 'boundary', 'Boundary'),
        ('light4', 'kvcloak', 'KV-Cloak'),
        ('light4', 'no_cache', 'No cache'),
        ('b320a', 'safe_cam_filter', '320 + filter'),
        ('b64a', 'safe_cam', 'Budget 64'),
    ]
    selected = [next(r for r in rows if f'profile-t4-{part}-' in r['source'] and
                     r['arm'] == arm and r['users'] == 4 and r['reuse'] == .5 and r['tokens'] == 256)
                for part, arm, _ in chosen]
    y = list(range(len(selected)))
    vals = [r['chat_ttft_increase'] * 100 for r in selected]
    low = [(r['chat_ttft_increase'] - r['chat_ttft_increase_min']) * 100 for r in selected]
    high = [(r['chat_ttft_increase_max'] - r['chat_ttft_increase']) * 100 for r in selected]
    axes[0].barh(y, vals, color='#476783', xerr=[low, high], capsize=2)
    axes[0].set_yticks(y, [v[2] for v in chosen])
    axes[0].invert_yaxis()
    axes[0].set_xlabel('Change in chat TTFT (%)')
    axes[0].set_title('(a) T4 serving; paired repetitions')
    sweep = read(ROOT / 'results/final/hijackkv-8b/modal-hijackkv-q7/latency_sweep.json')
    random = [r for r in sweep if r['method'] == 'random']
    axes[1].plot([r['ratio'] for r in random],
                 [r['timing']['ms']['ttft']['median'] for r in random], '-o', color='#476783', markersize=4)
    base = statistics.median([r['timing']['ms']['no_reuse_ttft']['median'] for r in random])
    axes[1].axhline(base, color='#333333', linestyle='--', label='No reuse')
    axes[1].set(xlabel='Fraction of reused chunk recomputed', ylabel='Median TTFT (ms)',
                title='(b) 8B saved-cache microbenchmark')
    axes[1].legend(frameon=False)
    for ax in axes:
        ax.spines[['top', 'right']].set_visible(False)
        ax.grid(axis='x' if ax == axes[0] else 'y', color='#dddddd', linewidth=.5)
        ax.set_axisbelow(True)
    fig.savefig(HERE / 'figures/paired-cost.pdf')
    fig.savefig(HERE / 'figures/paired-cost.png', dpi=180)
    plt.close(fig)


def main():
    global ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-root', type=Path, default=HERE.parent,
                        help='Course repository containing results/ and src/; defaults to the paper directory parent.')
    args = parser.parse_args()
    ROOT = args.results_root.resolve()
    if not (ROOT / 'results/final').is_dir():
        parser.error('Results are in the course repository. Pass --results-root /path/to/project-KV-Shield. '
                     'Overleaf compilation does not require this script.')
    (HERE / 'generated').mkdir(exist_ok=True)
    (HERE / 'figures').mkdir(exist_ok=True)
    rows = profiles()
    plot(rows)
    checks = read(ROOT / 'results/final/validation/validation-combined-20261207.json')
    write_csv(HERE / 'generated/validation-checks.csv', [
        {k: c[k] for k in ['group', 'attack', 'defense', 'status', 'evidence']} for c in checks['checks']])
    # Include final measurements and auxiliary evidence explicitly discussed in the draft.
    paths = list((ROOT / 'results/final').rglob('*.json'))
    paths += list((ROOT / 'results/final').rglob('*.csv'))
    for pattern in ['safe-cam-w2-*.json', 'drop-leak-probe-*.json',
                    'vreparo-diagnostic-llama32-values-chat64-*.json']:
        paths += list((ROOT / 'results/archive').glob(pattern))
    paths += [ROOT / 'src/kvshield' / n for n in [
        'shield.py', 'defenses.py', 'compression.py', 'confidentiality.py',
        'document_cache.py', 'kv_reconstruction.py', 'cacheprune.py', 'taxdoc.py']]
    entries = [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
               for p in sorted(set(paths))]
    manifest = {'snapshot_date': '2026-12-07', 'validation_totals': checks['totals'],
                'method': 'Saved artifact analysis only; no GPU experiments rerun for the manuscript.',
                'note': 'Inventory includes raw final artifacts as well as derived summaries; entries are not independent experiments.',
                'sources': entries}
    (HERE / 'evidence-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Extracted {len(rows)} profile rows and {len(checks["checks"])} validation checks; hashed {len(entries)} sources.')


if __name__ == '__main__':
    main()
