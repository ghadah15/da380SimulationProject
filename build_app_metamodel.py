"""Builds the quick-estimate model of the app: simulates 320 plans near realistic choices, all on the SAME 60 random days
(common random numbers), and fits monotone gradient boosting models. Usage: python build_app_metamodel.py [part]  (part = 1, 2, 3...: n plans each; then run without argument)"""
import sys, json, numpy as np, pandas as pd
from pathlib import Path
import model
HERE = Path(__file__).parent; SEEDS = list(range(95000, 95060)); REC = json.load(open(HERE / 'm3_plans.json'))['recommended']

def build(part, n_plans=80):
    r = np.random.default_rng(380 + part); rows = []
    for j in range(n_plans):
        m1, m2 = r.uniform(0.75, 1.3), r.uniform(0.6, 1.5); dem = float(r.choice([1.0, 1.1, 1.2, 1.3, 1.4])); ex = bool(r.random() < 0.5)
        n1 = np.array(REC['n1'], float); n2 = np.array(REC['n2'], float)
        for h in model.DEC:
            n1[h] = max(1, round(REC['n1'][h] * m1 * np.exp(r.normal(0, 0.10)))); n2[h] = max(1, round(REC['n2'][h] * m2 * np.exp(r.normal(0, 0.15))))
        p = model.make_plan(n1.astype(int), n2.astype(int), ex)
        rs = [model.run_day(s, p, demand=dem) for s in SEEDS]
        row = model.metamodel_row(n1, n2, dem, ex); row.update(SL=np.mean([x['SL_served'] for x in rs]), meanW=np.mean([x['meanW'] for x in rs])); rows.append(row)
    pd.DataFrame(rows).to_csv(HERE / f'm4_metamodel_part{part}.csv', index=False)

def fit_and_report():
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import r2_score, mean_absolute_error
    d = pd.concat([pd.read_csv(HERE / f'm4_metamodel_part{k}.csv') for k in range(1, 9) if (HERE / f'm4_metamodel_part{k}.csv').exists()], ignore_index=True)
    d.to_csv(HERE / 'm4_metamodel_data.csv', index=False)
    tr, te = train_test_split(d, test_size=0.25, random_state=380); models, feat = model.train_metamodels(tr); rep = {}
    te_ = model.add_ratios(te); mid = (te.SL > 30) & (te.SL < 95)
    for tg in ('SL', 'meanW'):
        p = models[tg].predict(te_[feat]); sel = mid if tg == 'SL' else slice(None)
        rep[tg] = {'R2_unseen': round(r2_score(te[tg], p), 3), 'MAE_unseen': round(mean_absolute_error(te[tg], p), 1),
                   'MAE_unseen_mid_range': round(mean_absolute_error(te[tg][sel], p[sel]), 1), 'n_train': len(tr), 'n_test': len(te)}
    full, _ = model.train_metamodels(d); spots = {}                       # spot checks against a fresh 100-day simulation
    for name, (pl, dem, ex) in {'recommended plan': (REC, 1.0, False), 'recommended plan, +20% demand': (REC, 1.2, False),
                                'current plan': (json.load(open(HERE / 'm3_plans.json'))['current'], 1.0, False)}.items():
        sim = model.simulate(pl['n1'], pl['n2'], ex, dem, days=100, seed0=97000); X = model.metamodel_row(pl['n1'], pl['n2'], dem, ex)[feat]
        spots[name] = {'metamodel_SL': round(float(full['SL'].predict(X)[0]), 1), 'simulated_SL_100_days': round(float(sim.SL_served.mean()), 1)}
    json.dump({'features': feat, 'report': rep, 'spot_checks': spots}, open(HERE / 'm4_metamodel_report.json', 'w'), indent=1); print(json.dumps({'report': rep, 'spot_checks': spots}, indent=1))

if __name__ == '__main__':
    if len(sys.argv) > 1: build(int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 80)
    else: fit_and_report()
