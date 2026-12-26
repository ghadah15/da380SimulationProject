"""Simulation model of the outpatient ticket queues (the model of the M3 notebook, packaged for the app)."""
import collections, pickle
from pathlib import Path
import numpy as np, pandas as pd, simpy

_HERE = Path(__file__).parent
_I = pickle.load(open(_HERE / 'm3_inputs.pkl', 'rb'))
RATE, EXPECTED_VISITS, TYPES = _I['RATE'], _I['EXPECTED_VISITS'], _I['TYPES']
P_TYPE, P_BALK, P_ROUTE = _I['P_TYPE'], _I['P_BALK'], _I['P_ROUTE']
SV1 = {k: v.astype(float) for k, v in _I['SV1'].items()}; SV2 = _I['SV2'].astype(float)
PAT, GAPS, OUT_RATE, DAY_SIGMA = _I['PAT'], _I['GAPS'], _I['OUT_RATE'], _I['DAY_SIGMA']

BREAK_HOURS, BREAK_FRAC, EXPRESS_FRAC, QUICK, HORIZON = (11, 13), 0.25, 0.2, 120.0, 36 * 3600
DEC = list(range(6, 17))                       # hours that the manager can change in the app
CUMR = np.cumsum(P_ROUTE, axis=1)

def nhpp_times(rate, r, step=900, horizon=86400):
    lam_max = rate.max()
    if lam_max <= 0: return np.array([])
    m = int(lam_max * horizon * 1.25) + 200
    cand = np.cumsum(r.exponential(1 / lam_max, m)); cand = cand[cand < horizon]
    return cand[r.random(len(cand)) < rate[(cand // step).astype(int)] / lam_max]

def gen_day(seed, demand=1.0):
    r = np.random.default_rng(seed)
    day_factor = r.lognormal(-0.5 * DAY_SIGMA ** 2, DAY_SIGMA)
    arr = nhpp_times(RATE * demand * day_factor, r); n = len(arr)
    typ = r.choice(3, size=n, p=P_TYPE); balk = r.random(n) < P_BALK[typ]
    route = np.minimum((r.random(n)[:, None] > CUMR[typ]).sum(1), 2)
    s1 = np.empty(n)
    for k in range(3):
        m_ = typ == k; s1[m_] = r.choice(SV1[TYPES[k]], int(m_.sum()))
    s2 = r.choice(SV2, n)
    pat1 = PAT[1] * r.weibull(PAT[0], n); pat2 = PAT[1] * r.weibull(PAT[0], n)
    rr = np.random.default_rng(seed + 10 ** 7); k = rr.poisson(OUT_RATE * 6 * 3600)
    o_start = np.sort(8 * 3600 + rr.random(k) * 6 * 3600); o_dur = rr.choice(GAPS, k) if k else np.array([])
    return dict(arr=arr, typ=typ, balk=balk, route=route, s1=s1, s2=s2, pat1=pat1, pat2=pat2, o_start=o_start, o_dur=o_dur)

class Stage:
    """FIFO queue with a time-varying number of servers, breaks, an optional express lane and outages."""
    def __init__(self, env, n_by_hour, ex_by_hour=None, breaks=True):
        self.env, self.n, self.ex, self.breaks = env, n_by_hour, ex_by_hour, breaks
        self.q = collections.deque(); self.busy = [0, 0]; self.blocked = False
        self.last = 0.0; self.busy_area = collections.defaultdict(float); self.cap_area = collections.defaultdict(float)
        self._set_cap(0.0); env.process(self._clock())
    def _set_cap(self, now):
        h = int(now // 3600) % 24; n = int(self.n[h])
        if self.breaks and BREAK_HOURS[0] <= h < BREAK_HOURS[1]: n = max(1, n - int(round(BREAK_FRAC * n)))
        e = 0 if self.ex is None else max(0, min(int(self.ex[h]), n - 1))
        self.cap = [n - e, e]; self.cap_total = n
    def _acc(self):
        dt = self.env.now - self.last
        if dt > 0:
            h = int(self.last // 3600); self.busy_area[h] += (self.busy[0] + self.busy[1]) * dt; self.cap_area[h] += self.cap_total * dt
        self.last = self.env.now
    def _clock(self):
        while True:
            yield self.env.timeout(3600 - self.env.now % 3600)
            self._acc(); self._set_cap(self.env.now); self._dispatch()
    def _dispatch(self):
        self._acc()
        if self.blocked: return
        q = self.q
        while q:
            if self.cap[0] - self.busy[0] > 0:
                e = q.popleft(); e[2] = 0; self.busy[0] += 1; e[0].succeed()
            elif self.cap[1] - self.busy[1] > 0:
                for i, e in enumerate(q):
                    if e[1]:
                        del q[i]; e[2] = 1; self.busy[1] += 1; e[0].succeed(); break
                else: break
            else: break
    def use(self, svc, quick, patience):
        t0 = self.env.now; entry = [self.env.event(), quick, 0]
        self.q.append(entry); self._dispatch(); ev = entry[0]
        if not ev.triggered:
            yield ev | self.env.timeout(patience)
            if not ev.triggered:
                try: self.q.remove(entry)
                except ValueError: pass
                return self.env.now - t0, True
        else:
            yield ev
        wait = self.env.now - t0
        yield self.env.timeout(svc)
        self._acc(); self.busy[entry[2]] -= 1; self._dispatch()
        return wait, False

def outage_proc(env, stages, starts, durs):
    for s, d in zip(starts, durs):
        yield env.timeout(max(0.0, s - env.now))
        for st in stages: st.blocked = True
        yield env.timeout(d)
        for st in stages: st.blocked = False; st._dispatch()

def make_plan(n1, n2, express=False):
    n1 = np.asarray(n1, int).copy(); n2 = np.asarray(n2, int).copy()
    ex = np.maximum(1, np.round(EXPRESS_FRAC * n1)).astype(int) if express else None
    return {'n1': n1, 'n2': n2, 'ex': ex}

def plan_cost(p, w1=2.0, w2=4.0): return w1 * p['n1'].sum() + w2 * p['n2'].sum()

def run_day(seed, plan, demand=1.0, breaks=True, outages=True, w1=2.0, w2=4.0):
    g = gen_day(seed, demand); n = len(g['arr']); env = simpy.Environment()
    st1 = Stage(env, plan['n1'], plan.get('ex'), breaks); st2 = Stage(env, plan['n2'], None, breaks)
    if outages and len(g['o_start']): env.process(outage_proc(env, [st1, st2], g['o_start'], g['o_dur']))
    W1 = np.zeros(n); W2 = np.zeros(n); LEFT = np.zeros(n, bool); DONE = np.zeros(n, bool)
    def visit(i):
        rt = g['route'][i]; left = False
        if rt <= 1: W1[i], left = yield from st1.use(g['s1'][i], g['s1'][i] <= QUICK, g['pat1'][i])
        if (not left) and rt >= 1: W2[i], left = yield from st2.use(g['s2'][i], False, g['pat2'][i])
        LEFT[i] = left; DONE[i] = True
    def driver():
        for i in range(n):
            if g['balk'][i]: continue
            yield env.timeout(g['arr'][i] - env.now); env.process(visit(i))
    env.process(driver()); env.run(until=HORIZON); st1._acc(); st2._acc()
    inside = ~g['balk']; unfinished = inside & ~DONE
    elapsed = np.where(unfinished, HORIZON - g['arr'], 0.0); served = inside & ~LEFT; W = W1 + W2 + elapsed
    u = lambda st: sum(st.busy_area[h] for h in range(7, 15)) / max(1e-9, sum(st.cap_area[h] for h in range(7, 15)))
    return {'visits': n, 'served': int(served.sum()), 'balked': int(g['balk'].sum()), 'reneged': int((LEFT & inside).sum()),
            'meanW': float(W[served].mean()) if served.any() else 0.0,
            'SL_served': float((W[served] <= 300).mean() * 100) if served.any() else 100.0,
            'pct_leaving': float((g['balk'].sum() + (LEFT & inside).sum()) / max(n, 1) * 100),
            'util1': u(st1), 'util2': u(st2), 'cost': plan_cost(plan, w1, w2)}

def simulate(n1, n2, express=False, demand=1.0, days=60, seed0=90000, w1=2.0, w2=4.0):
    plan = make_plan(n1, n2, express)
    return pd.DataFrame([run_day(seed0 + i, plan, demand=demand, w1=w1, w2=w2) for i in range(days)])

RAW_FEAT = ['s1_early'] + [f's1_h{h}' for h in range(9, 14)] + ['s1_late', 's2_total']

def add_ratios(d):
    """The service level depends mainly on staff per unit of demand, so every staff feature is also given divided by demand."""
    d = d.copy()
    for c in RAW_FEAT: d[c + '_pd'] = d[c] / d['demand']
    return d

def metamodel_row(n1, n2, demand, express):
    n1 = np.asarray(n1, float); n2 = np.asarray(n2, float)
    row = {'s1_early': n1[6:9].sum()}; row.update({f's1_h{h}': n1[h] for h in range(9, 14)})
    row.update({'s1_late': n1[14:17].sum(), 's2_total': n2[6:17].sum(), 'demand': float(demand), 'express': int(bool(express))})
    return add_ratios(pd.DataFrame([row]))

METAMODEL_FEAT = [c + '_pd' for c in RAW_FEAT] + ['demand', 'express']

def train_metamodels(d, feat=None):
    """Monotone gradient boosting on staff-per-demand features: more staff never lowers the service level and never raises the wait."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    d = add_ratios(d) if 's1_early_pd' not in d.columns else d
    feat = feat or METAMODEL_FEAT
    mono = np.array([1 if c.endswith('_pd') else (-1 if c == 'demand' else 0) for c in feat])
    kw = dict(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=6, random_state=380)
    return {'SL': HistGradientBoostingRegressor(monotonic_cst=list(mono), **kw).fit(d[feat], d['SL']),
            'meanW': HistGradientBoostingRegressor(monotonic_cst=list(-mono), **kw).fit(d[feat], d['meanW'])}, feat
