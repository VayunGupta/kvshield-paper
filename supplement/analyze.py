"""Recompute saved serving and paired utility metrics. Standard library only.

    python3 analyze.py
    python3 analyze.py --plot  # optional: Matplotlib required

Does not run models or attacks. Outputs CSVs and, optionally, a clinical cost chart.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import statistics

HERE = Path(__file__).resolve().parent
LABELS = {'no_cache': 'No cache', 'kvcloak': 'KV-Cloak', 'isolation': 'Isolation',
          'boundary': 'Confidentiality boundary', 'safe_cam': 'Safe-CAM',
          'kvcloak_noop': 'KV-Cloak no-op', 'safe_cam_noop': 'Safe-CAM no-op', 'full': 'Combined', 'full_minus_safe_cam': 'Combined without Safe-CAM',
          'full_minus_kvcloak': 'Combined without KV-Cloak'}

def csv_write(name, rows):
    if not rows:
        return
    with (HERE / name).open('w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)

def load(name):
    return json.loads((HERE / 'data' / f'{name}.json').read_text())

def ci(values, rng, draws=4000):
    means = sorted(sum(rng.choice(values) for _ in values)/len(values) for _ in range(draws))
    return means[int(.025 * draws)], means[int(.975 * draws)]

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--plot', action='store_true'); args = ap.parse_args()
    for entry in json.loads((HERE / 'manifest.json').read_text()):
        assert hashlib.sha256((HERE / entry['file']).read_bytes()).hexdigest() == entry['sha256'], entry['file']
    perf = load('perf')['sections']['serving']
    rows = []
    for cell in perf['cells']:
        reps = cell['repetitions']
        for arm in reps[0]['arms']:
            if arm == 'none':
                continue
            row = {'users': cell['users'], 'reuse': cell['reuse_rate'], 'arm': arm, 'repetitions': len(reps)}
            for metric in ('ingest_latency_increase', 'chat_ttft_increase', 'throughput_change'):
                vals = [r['vs_none'][arm][metric] * 100 for r in reps]
                row.update({metric + '_pct': statistics.median(vals), metric + '_min': min(vals), metric + '_max': max(vals)})
            row['token_hit_rate'] = statistics.median(r['arms'][arm]['summary']['token_hit_rate'] for r in reps)
            rows.append(row)
    csv_write('clinical-performance.csv', rows)
    rng = random.Random(1); quality = []
    arms = load('quality')['sections']['serving']['cells'][0]['repetitions'][0]['arms']
    baseline = {(a['user'], a['turn']): a for a in arms['none']['answers']}
    for arm, data in arms.items():
        pairs = [(a, baseline[a['user'], a['turn']]) for a in data['answers']]
        deltas = [a['score']-b['score'] for a,b in pairs]
        reg = [int(a['score'] < .5) for a,b in pairs if b['score'] >= .5]
        low, high = ci(deltas, rng)
        reg_low, reg_high = ci(reg, rng)
        quality.append({'arm': arm, 'mean_f1': statistics.mean(a['score'] for a,b in pairs),
                        'delta_mean_f1': statistics.mean(deltas), 'delta_ci_low': low, 'delta_ci_high': high,
                        'regressions': sum(reg), 'baseline_qualified': len(reg), 'regression_rate': statistics.mean(reg),
                        'regression_ci_low': reg_low, 'regression_ci_high': reg_high})
    csv_write('clinical-utility.csv', quality)
    longbench = []
    for name in ('longbench', 'longbench_bigpool'):
        section = load(name)['sections']['serving']; rep = section['cells'][0]['repetitions'][0]
        base = rep['arms']['none']
        for arm, data in rep['arms'].items():
            bs, ds = base['summary'], data['summary']
            longbench.append({'run': name, 'pool_bytes': section['settings']['capacity_bytes'],
                'nominal_retention': section['settings']['retention'], 'arm': arm,
                'mean_f1': ds['answer_score_mean'], 'f1_retention': ds['answer_score_mean']/bs['answer_score_mean'],
                'ttft_increase_pct': (ds['chat_ttft_ms_median']/bs['chat_ttft_ms_median']-1)*100,
                'ingest_increase_pct': (ds['ingest_http_ms_mean']/bs['ingest_http_ms_mean']-1)*100,
                'regressions': sum(a['score']<.5 for a,b in zip(data['answers'],base['answers']) if b['score']>=.5),
                'token_hit_rate': ds['token_hit_rate']})
    csv_write('longbench-comparison.csv', longbench)
    if args.plot:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        selected = [r for r in rows if r['users']==8 and r['reuse']==.5]
        fig, ax = plt.subplots(figsize=(8,4.5), constrained_layout=True)
        values = [r['chat_ttft_increase_pct'] for r in selected]
        errors = [[v-r['chat_ttft_increase_min'] for r,v in zip(selected,values)],
                  [r['chat_ttft_increase_max']-v for r,v in zip(selected,values)]]
        ax.barh([LABELS.get(r['arm'],r['arm']) for r in selected], values, xerr=errors, capsize=2)
        ax.set_xlabel('TTFT increase vs no defense (%, median and min–max of three repetitions)'); ax.invert_yaxis()
        ax.set_title('Clinical workload: 3B model, L4, eight tenants, 50% document reuse')
        fig.savefig(HERE / 'clinical-ttft.pdf')
    print('Verified evidence hashes; wrote clinical-performance.csv, clinical-utility.csv, longbench-comparison.csv.')
    print('Bootstrap intervals resample notes (4,000 draws, seed 1); they do not measure run-to-run uncertainty.')

if __name__ == '__main__':
    main()
