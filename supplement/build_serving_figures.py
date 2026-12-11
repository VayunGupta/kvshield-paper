"""Build paper serving figures from saved measurements; no models are executed.

Run without arguments to use the committed CSV. To refresh that CSV from the
course checkout, pass --results-root /path/to/project-KV-Shield.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(HERE / 'build' / 'matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

DATA = HERE / 'generated/tax-serving-figures.csv'
ARMS = ('none', 'no_cache', 'kvcloak', 'isolation', 'boundary', 'safe_cam', 'full',
        'full_minus_kvcloak', 'full_minus_isolation', 'full_minus_safe_cam', 'full_minus_boundary')
LABELS = {'none': 'No defense', 'no_cache': 'No cache', 'kvcloak': 'KV-Cloak',
          'isolation': 'Isolation (salting)', 'boundary': 'Confidentiality boundary',
          'safe_cam': 'Safe-CAM', 'full': 'Combined', 'full_minus_kvcloak': 'Combined without KV-Cloak',
          'full_minus_isolation': 'Combined without isolation',
          'full_minus_safe_cam': 'Combined without Safe-CAM', 'full_minus_boundary': 'Combined without boundary'}


def extract(root):
    source = root / 'results/final/defense-profile-l4/defense-profile-20261207.json'
    report = json.loads(source.read_text())['sections']['serving']
    cells = [c for c in report['cells'] if c['users'] == 4 and c['doc_tokens_target'] == 256 and c['reuse_rate'] == .5]
    assert len(cells) == 1
    rows = []
    for rep_index, rep in enumerate(cells[0]['repetitions']):
        base = rep['arms']['none']['summary']
        for name in ARMS:
            s = rep['arms'][name]['summary']
            row = {'arm': name, 'rep': rep_index, 'seed': rep['seed'],
                   'actual_tokens_mean': statistics.mean(rep['doc_tokens_actual']),
                   'ingest_ratio': s['ingest_http_ms_mean'] / base['ingest_http_ms_mean'],
                   'ttft_ratio': s['chat_ttft_ms_median'] / base['chat_ttft_ms_median'],
                   'pool_bytes': s['pool_bytes'], 'session_bytes': s['session_bytes'],
                   'peak_cuda_bytes': s['peak_cuda_bytes']}
            if name != 'none':
                for plotted, metric in [('ingest_ratio', 'ingest_latency_increase'), ('ttft_ratio', 'chat_ttft_increase')]:
                    assert abs(row[plotted] - (1 + rep['vs_none'][name][metric])) < 1e-10
            rows.append(row)
    DATA.parent.mkdir(exist_ok=True)
    with DATA.open('w', newline='') as h:
        writer = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    provenance = {'source': str(source.relative_to(root)), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                  'users': 4, 'reuse_rate': .5, 'target_tokens': 256, 'repetitions': len(cells[0]['repetitions']),
                  'latency_ratio': 'within-repetition defended latency / no-defense latency; 1x is baseline',
                  'memory_units': 'decimal MB and GB'}
    DATA.with_suffix('.json').write_text(json.dumps(provenance, indent=2) + '\n')


def style(ax, title):
    ax.set_title(title, fontsize=13, loc='left', pad=12)
    ax.spines[['top', 'right']].set_visible(False)
    ax.spines[['left', 'bottom']].set_color('#aaaaaa')
    ax.set_axisbelow(True)
    ax.grid(axis='x', color='#dddddd', linewidth=.6)
    ax.tick_params(axis='both', length=0, pad=7)


def save(fig, name):
    for ext in ['pdf', 'png']:
        fig.savefig(HERE / f'figures/{name}.{ext}', dpi=220, facecolor='white', metadata={'Creator': 'Matplotlib'})
    plt.close(fig)


def charts(rows):
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12, 'pdf.fonttype': 42})
    data = {arm: [r for r in rows if r['arm'] == arm] for arm in ARMS}
    assert all(len(rs) == 3 for rs in data.values())
    names = ARMS[1:]
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.4), sharey=True)
    fig.subplots_adjust(left=.31, right=.97, bottom=.13, top=.87, wspace=.20)
    for ax, key, title in zip(axes, ['ingest_ratio', 'ttft_ratio'], ['Document ingest', 'Chat TTFT']):
        for y, arm in enumerate(names):
            vals = [float(r[key]) for r in data[arm]]
            assert min(vals) > 0
            med = statistics.median(vals)
            ax.errorbar(med, y, xerr=[[med-min(vals)], [max(vals)-med]], fmt='o',
                        color='#2267a6', markersize=6, linewidth=1.4, capsize=3)
            # Numeric annotations retain visibility of differences close to baseline.
            ax.annotate(f'{med:.2f}×' if med < 10 else f'{med:.1f}×', (med,y),
                        xytext=(6, 4), textcoords='offset points', va='bottom', fontsize=10.5)
        ax.set_xscale('log'); ax.set_xlim(.65, 125)
        ax.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100]))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p: f'{v:g}×'))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.axvline(1, color='#555555', linewidth=1, linestyle='--')
        ax.set_xlabel('Latency / no-defense latency', labelpad=10)
        style(ax, title)
    axes[0].set_yticks(range(len(names)), [LABELS[a] for a in names])
    axes[0].set_ylim(len(names)-.5, -.5)
    fig.suptitle('Four users · document reuse 0.5 · median and min–max of three repetitions', fontsize=11, y=.98)
    save(fig, 'pa-latency-multipliers')

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 5.3), sharey=True)
    fig.subplots_adjust(left=.29, right=.99, bottom=.13, top=.89, wspace=.23)
    for ax, key, scale, title, unit in zip(axes, ['pool_bytes', 'session_bytes', 'peak_cuda_bytes'],
               [1e6, 1e6, 1e9], ['Shared KV pool', 'Session KV copies', 'Peak GPU allocation'], ['MB', 'MB', 'GB']):
        values = [statistics.median(float(r[key]) for r in data[a])/scale for a in ARMS]
        ax.barh(range(len(ARMS)), values, color='#2267a6', height=.58)
        ax.set_xlabel(f'{unit} (median)', labelpad=10)
        style(ax, title)
    axes[0].set_yticks(range(len(ARMS)), [LABELS[a] for a in ARMS])
    axes[0].set_ylim(len(ARMS)-.5, -.5)
    save(fig, 'pa-memory')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-root', type=Path)
    args = parser.parse_args()
    if args.results_root:
        extract(args.results_root.resolve())
    with DATA.open() as h:
        rows = list(csv.DictReader(h))
    charts(rows)
    print('Built vector latency and memory figures from 33 saved arm/repetition records.')

if __name__ == '__main__':
    main()
