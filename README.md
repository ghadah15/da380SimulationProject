# DA 380 clinic staffing what-if tool (M4)

Streamlit app for the manager of an outpatient clinic. The manager chooses the number of staff per hour and the demand level and sees the expected cost, service level and waiting time. The numbers come from a simulation model of one hospital branch (M3).

## Files
| File | What it is |
| --- | --- |
| `app.py` | The Streamlit app |
| `model.py` | The simulation model (SimPy) used by the app |
| `m3_inputs.pkl` | Inputs of the model: arrival rates, route probabilities, observed service times, patience, outages |
| `m3_plans.json` | The current plan (model of today) and the recommended plan of M3 |
| `m4_metamodel_data.csv`, `m4_metamodel_report.json` | Simulated plans used for the quick estimate and its accuracy |
| `build_app_metamodel.py` | Rebuilds the two metamodel files (takes about 15 minutes) |
| `requirements.txt` | Python packages |

The raw hospital data is **not** in this repository. `m3_inputs.pkl` contains only durations and rates, no patient information.

## Run on your computer
```
pip install -r requirements.txt
streamlit run app.py
```


## About the numbers
The wages (2 JOD per hour for stage 1 and 4 JOD for stage 2) are assumptions. The quick estimate is a statistical model of the simulation and can be off by a few points; the button **Run simulation** gives the more reliable answer. See the M3 notebook for the limits of the model.
