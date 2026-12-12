"""Plot main-text clinical findings from saved evidence; no model execution."""
import csv
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(HERE / 'build' / 'matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

# The same script runs in the paper checkout and the offline supplement.
DATA = HERE / 'supplement' if (HERE / 'supplement').is_dir() else HERE
OUT = HERE / 'figures'
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
                     'pdf.fonttype': 42, 'axes.spines.top': False,
                     'axes.spines.right': False})
with (DATA / 'clinical-performance.csv').open() as f:
    rows = {r['arm']: r for r in csv.DictReader(f)
            if r['users'] == '8' and r['reuse'] == '0.5'}
arms = ['no_cache', 'kvcloak', 'kvcloak_noop', 'safe_cam', 'safe_cam_noop', 'full']
labels = ['No cache', 'KV-Cloak', 'KV-Cloak no-op', 'Safe-CAM', 'Safe-CAM no-op', 'Combined serving\nconfiguration']
fig, ax = plt.subplots(figsize=(3.5, 2.5), layout='constrained')
for i, arm in enumerate(arms):
    row = rows[arm]
    mid, low, high = [float(row[k]) for k in
                     ['chat_ttft_increase_pct', 'chat_ttft_increase_min', 'chat_ttft_increase_max']]
    color = '#555555' if 'noop' in arm else '#24679a'
    ax.errorbar(mid, i, xerr=[[mid-low], [high-mid]], fmt='o', color=color,
                capsize=3, markersize=4, linewidth=1.2)
ax.set_yticks(range(len(arms)), labels)
ax.invert_yaxis()
ax.set_xlim(0, 850)
ax.set_xticks([0, 200, 400, 600, 800])
ax.xaxis.set_major_formatter(PercentFormatter(100))
ax.set_xlabel('TTFT increase vs no defense')
ax.grid(axis='x', color='.9'); ax.set_axisbelow(True)
ax.spines[['top', 'right']].set_visible(True)
fig.savefig(OUT / 'clinical-overhead.pdf', metadata={'Author': 'Anonymous', 'CreationDate': None, 'ModDate': None})
plt.close(fig)

selection = json.loads((DATA / 'data/select.json').read_text())
table = selection['table']; rule = selection['rule']
x = [100*r['ratio'] for r in table]
fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.1), sharex=True, layout='constrained')
for ax, key, title, threshold in [
    (axes[0], 'f1_retention', 'Mean F1 retention', rule['min_f1_retention']),
    (axes[1], 'regression_rate', 'Answer-quality\nregressions', rule['max_regression'])]:
    ax.plot(x, [100*r[key] for r in table], 'o-', color='#24679a', markersize=4)
    ax.axhline(100*threshold, linestyle='--', color='#555555', linewidth=1)
    ax.set_title(title, fontsize=9)
    ax.set_xticks(x, ['25', '50', '75', '100'])
    ax.set_ylim(-4, 112)
    ax.set_yticks([0, 30, 60, 90])
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.grid(axis='y', color='.9'); ax.set_axisbelow(True)
fig.supxlabel('Token retention target (%)', fontsize=9)
fig.savefig(OUT / 'clinical-calibration.pdf', metadata={'Author': 'Anonymous', 'CreationDate': None, 'ModDate': None})
plt.close(fig)
# Match held-out answers by identity, rather than relying on saved row order.
quality = json.loads((DATA / 'data/quality.json').read_text())
held_out = quality['sections']['serving']['cells'][0]['repetitions'][0]['arms']
baseline = {(a['user'], a['turn']): a['score'] for a in held_out['none']['answers']}
assert len(baseline) == 45
fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.85), sharex=True, sharey=True)
fig.subplots_adjust(left=.14, right=.98, bottom=.17, top=.75, wspace=.23)
for ax, arm, title, expected in zip(axes, ['safe_cam', 'full'],
                                  ['Safe-CAM', 'Combined serving\nconfiguration'], [(8, 6), (3, 4)]):
    answers = held_out[arm]['answers']
    assert len(answers) == 45
    assert {(a['user'], a['turn']) for a in answers} == set(baseline)
    pairs = [(baseline[a['user'], a['turn']], a['score']) for a in answers]
    groups = [([(b, d) for b, d in pairs if b >= .5 and d < .5],
               'v', '#b43c32', 'Below threshold'),
              ([(b, d) for b, d in pairs if b < .5 and d >= .5],
               '^', '#24679a', 'Above threshold'),
              ([(b, d) for b, d in pairs if (b >= .5) == (d >= .5)],
               'o', '#777777', 'No crossing')]
    assert (len(groups[0][0]), len(groups[1][0])) == expected
    assert sum(b >= .5 for b, d in pairs) == 28
    ax.plot([0, 1], [0, 1], color='.65', linewidth=.8, zorder=0)
    ax.axhline(.5, color='.45', linestyle='--', linewidth=.7, zorder=0)
    ax.axvline(.5, color='.45', linestyle='--', linewidth=.7, zorder=0)
    for points, marker, color, label in reversed(groups):
        ax.scatter([b for b, d in points], [d for b, d in points],
                   s=12 if marker == 'o' else 22, marker=marker, color=color,
                   alpha=.45 if marker == 'o' else .9, linewidths=.25,
                   edgecolors='white', label=label)
    ax.set_title(f'{title}\n{len(groups[0][0])} of 28 fall below\nF1 0.5', fontsize=8.5, pad=7)
    ax.set_xlim(-.04, 1.04); ax.set_ylim(-.04, 1.04)
    ax.set_xticks([0, .5, 1], ['0', '0.5', '1'])
    ax.set_yticks([0, .5, 1], ['0', '0.5', '1'])
    ax.set_aspect('equal')
    ax.spines[['top', 'right']].set_visible(True)
axes[0].set_ylabel('Answer F1 with defense', labelpad=3)
fig.supxlabel('Answer F1 without defense', fontsize=9, y=.035)
fig.savefig(OUT / 'clinical-paired-f1.pdf',
            metadata={'Author': 'Anonymous', 'CreationDate': None, 'ModDate': None})
plt.close(fig)
print('Built three clinical figures from saved performance, calibration, and held-out evidence.')
