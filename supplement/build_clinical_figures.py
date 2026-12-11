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
labels = ['No cache', 'KV-Cloak', 'KV-Cloak no-op', 'Safe-CAM', 'Safe-CAM no-op', 'Combined']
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
fig.savefig(OUT / 'clinical-overhead.pdf', metadata={'Author': 'Anonymous', 'CreationDate': None, 'ModDate': None})
plt.close(fig)

selection = json.loads((DATA / 'data/select.json').read_text())
table = selection['table']; rule = selection['rule']
x = [100*r['ratio'] for r in table]
fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.1), sharex=True, layout='constrained')
for ax, key, title, threshold in [
    (axes[0], 'f1_retention', 'Mean F1 retention', rule['min_f1_retention']),
    (axes[1], 'regression_rate', 'Answer regressions', rule['max_regression'])]:
    ax.plot(x, [100*r[key] for r in table], 'o-', color='#24679a', markersize=4)
    ax.axhline(100*threshold, linestyle='--', color='#555555', linewidth=1)
    ax.set_title(title, fontsize=9)
    ax.set_xticks(x, ['25', '50', '75', '100'])
    ax.set_ylim(-4, 112)
    ax.set_yticks([0, 30, 60, 90])
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.grid(axis='y', color='.9'); ax.set_axisbelow(True)
fig.supxlabel('Nominal token retention (%)', fontsize=9)
fig.savefig(OUT / 'clinical-calibration.pdf', metadata={'Author': 'Anonymous', 'CreationDate': None, 'ModDate': None})
plt.close(fig)
print('Built two clinical figures from saved performance and calibration evidence.')
