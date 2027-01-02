"""What-if tool for the manager of an outpatient clinic (DA 380 Campus Queue Lab, M4)."""
import json
from pathlib import Path
import numpy as np, pandas as pd, streamlit as st
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import model

HERE = Path(__file__).parent
PLANS = json.load(open(HERE / 'm3_plans.json'))
HOURS = model.DEC
TARGET = 80.0

st.set_page_config(page_title='Clinic staffing what-if', layout='wide')

@st.cache_resource
def metamodels():
    return model.train_metamodels(pd.read_csv(HERE / 'm4_metamodel_data.csv'))
REPORT = json.load(open(HERE / 'm4_metamodel_report.json'))['report']

@st.cache_data(show_spinner=False)
def run_sim(n1, n2, express, demand, days, w1, w2):
    return model.simulate(list(n1), list(n2), express, demand, days, 90000, w1, w2)

def full_plan(base, edited):
    n1 = list(base['n1']); n2 = list(base['n2'])
    for h in HOURS: n1[h] = int(edited.loc[h, 'Stage 1 staff']); n2[h] = int(edited.loc[h, 'Stage 2 staff'])
    return n1, n2

def cost_of(n1, n2, w1, w2): return w1 * sum(n1) + w2 * sum(n2)

MM, FEATS = metamodels()
def predict(n1, n2, demand, express):
    X = model.metamodel_row(n1, n2, demand, express)[FEATS]
    return float(np.clip(MM['SL'].predict(X)[0], 0, 100)), float(max(0.0, MM['meanW'].predict(X)[0]))

st.title('Outpatient clinic: staffing what-if tool')
st.caption('Monday to Thursday, one hospital branch. Choose the number of staff per hour and the demand level; the tool shows the cost and the expected waiting.')

with st.sidebar:
    st.header('Settings')
    demand = st.select_slider('Demand level', options=[1.0, 1.1, 1.2, 1.3, 1.4], value=1.0, format_func=lambda x: f'{(x - 1) * 100:+.0f}%')
    preset = st.radio('Start from', ['Recommended plan', 'Current plan (model of today)'])
    express = st.checkbox('Express lane (20% of stage-1 staff serve only short services)', value=False)
    st.subheader('Staff cost per hour (JOD)')
    w1 = st.number_input('Stage 1 staff', min_value=0.0, value=2.0, step=0.5)
    w2 = st.number_input('Stage 2 staff', min_value=0.0, value=4.0, step=0.5)
    st.caption('The wages are assumptions of the team: the data has no salaries.')
    days = st.select_slider('Days for "Run simulation"', options=[30, 60, 100, 300], value=100, help='Use 300 days for a reliable verdict: the daily service level varies a lot.')

REC, CUR = PLANS['recommended'], PLANS['current']
base = REC if preset.startswith('Recommended') else CUR
start = pd.DataFrame({'Stage 1 staff': [base['n1'][h] for h in HOURS], 'Stage 2 staff': [base['n2'][h] for h in HOURS]}, index=pd.Index(HOURS, name='Hour'))

left, right = st.columns([1, 1.25])
with left:
    st.subheader('Staff on duty per hour')
    st.caption('Edit the numbers. Hours outside 06:00 to 16:00 keep one person per stage.')
    edited = st.data_editor(start, key=f'ed_{preset}', width='stretch',
                            column_config={'Stage 1 staff': st.column_config.NumberColumn(min_value=1, max_value=80, step=1),
                                           'Stage 2 staff': st.column_config.NumberColumn(min_value=1, max_value=20, step=1)})
n1, n2 = full_plan(base, edited)
sl_p, w_p = predict(n1, n2, demand, express)
cost = cost_of(n1, n2, w1, w2); rec_cost = cost_of(REC['n1'], REC['n2'], w1, w2)

with right:
    st.subheader('Quick estimate (metamodel)')
    c1, c2, c3 = st.columns(3)
    c1.metric('Cost per day', f'{cost:,.0f} JOD', f'{cost - rec_cost:+,.0f} vs recommended plan', delta_color='inverse')
    c2.metric('Predicted service level', f'{sl_p:.0f}%', f'{sl_p - TARGET:+.0f} vs target 80%')
    c3.metric('Predicted mean wait', f'{w_p / 60:.0f} min')
    if sl_p >= TARGET: st.success('The quick estimate is at or above the 80% target. Confirm it with "Run simulation" (300 days): the estimate can be off by about 3 to 5 points.')
    elif sl_p >= TARGET - 10: st.warning('The quick estimate is a little below the target. Add staff in the busy hours (09:00 to 13:00) at stage 1, or check with "Run simulation".')
    else: st.error('The plan is unlikely to reach the target. Add staff in the busy hours (09:00 to 13:00) at stage 1.')
    refs = pd.DataFrame({'Plan': ['Current (model)', 'Recommended', 'Your plan'],
                         'Cost (JOD/day)': [cost_of(CUR['n1'], CUR['n2'], w1, w2), rev := cost_of(REC['n1'], REC['n2'], w1, w2), cost],
                         'Predicted service level (%)': [predict(CUR['n1'], CUR['n2'], demand, False)[0], predict(REC['n1'], REC['n2'], demand, REC['express'])[0], sl_p]}).round(0)
    st.dataframe(refs.set_index('Plan'), width='stretch')

st.subheader('Staff at stage 1 by hour')
st.line_chart(pd.DataFrame({'Current': [CUR['n1'][h] for h in HOURS], 'Recommended': [REC['n1'][h] for h in HOURS], 'Your plan': [n1[h] for h in HOURS]}, index=HOURS))

st.subheader('Check with the simulation')
if st.button('Run simulation', type='primary'):
    with st.spinner('Simulating...'):
        res = run_sim(tuple(n1), tuple(n2), express, demand, days, w1, w2)
    m = res.SL_served.mean(); h = 1.98 * res.SL_served.std(ddof=1) / np.sqrt(len(res))
    lo = m - h
    if lo >= TARGET: st.success(f'Target met: the average service level is {m:.1f}% and even the lower end of the 95% interval ({lo:.1f}%) is above 80%.')
    elif m >= TARGET: st.warning(f'The average service level ({m:.1f}%) is above 80%, but the lower end of the interval ({lo:.1f}%) is not. Run 300 days for a firmer answer, or add a little staff.')
    else: st.error(f'Target not met: the average service level is {m:.1f}%, below 80%.')
    a, b, c, d = st.columns(4)
    a.metric('Service level (mean)', f'{m:.1f}%', f'95% CI {m - h:.1f} to {m + h:.1f}', delta_color='off')
    b.metric('Days that reach 80%', f'{(res.SL_served >= TARGET).mean() * 100:.0f}%')
    c.metric('Mean total wait', f'{res.meanW.mean() / 60:.1f} min')
    d.metric('Visits leaving unserved', f'{res.pct_leaving.mean():.1f}%')
    e, f_ = st.columns(2)
    e.metric('Utilisation stage 1 (07-15)', f'{res.util1.mean() * 100:.0f}%'); f_.metric('Utilisation stage 2 (07-15)', f'{res.util2.mean() * 100:.0f}%')
    fig, ax = plt.subplots(figsize=(6, 2.8)); ax.hist(res.SL_served, bins=15, color='#4C72B0'); ax.axvline(TARGET, color='r', ls='--', label='target 80%')
    ax.set_xlabel('service level of one day (%)'); ax.set_ylabel('days'); ax.legend(); st.pyplot(fig)
    st.caption(f'{days} simulated Mondays to Thursdays with the same random days for every plan. The daily service level varies a lot in the model (more than in the real clinic, where staff are moved to the queue), so judge a plan by the mean and its interval.')

with st.expander('Cost by hour'):
    st.dataframe(pd.DataFrame({'Stage 1 staff': [n1[h] for h in range(24)], 'Stage 2 staff': [n2[h] for h in range(24)],
                               'Cost (JOD)': [w1 * n1[h] + w2 * n2[h] for h in range(24)]}, index=pd.Index(range(24), name='Hour')), width='stretch')
with st.expander('About the model and its limits'):
    st.markdown("""
- **Data:** about 475,000 tickets of one hospital branch (April 2022 to March 2023), cleaned in M2. Visits can use two stages (first ticket, then a second ticket).
- **Model:** a simulation of one day with arrivals that change by 15 minutes, three patient types, visits that never get served, patience, a 30-minute break per server between 11:00 and 13:00, and system outages found in the data.
- **Quick estimate:** a gradient-boosting model (more staff can never lower the service level) trained on __NTR__ simulated plans, each simulated on the same 60 random days. On __NTE__ plans it had not seen: service level R² = __R2S__, average error __MAES__ points; mean wait R² = __R2W__, average error __MAEW__ min. Use the simulation button to confirm.
- **Limits:** one pooled queue per stage (the real clinic has many services); the model has larger day-to-day swings than the real clinic; wages, breaks and the express lane are assumptions; the recommended plan is a local optimum found by a heuristic search.
""".replace("__NTR__", str(REPORT["SL"]["n_train"])).replace("__NTE__", str(REPORT["SL"]["n_test"])).replace("__R2S__", str(REPORT["SL"]["R2_unseen"])).replace("__MAES__", str(REPORT["SL"]["MAE_unseen"])).replace("__R2W__", str(REPORT["meanW"]["R2_unseen"])).replace("__MAEW__", str(round(REPORT["meanW"]["MAE_unseen"] / 60))))
