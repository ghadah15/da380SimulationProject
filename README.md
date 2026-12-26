# DA 380 Campus Queue Lab: clinic staffing what-if tool (M4)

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

## Put it online (Streamlit Community Cloud, free)
1. Put these files in a GitHub repository (see below).
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app**, choose the repository, the branch `main` and the main file `app.py`, then **Deploy**.

## GitHub for beginners (no command line needed)
1. Create an account at https://github.com and click **New repository**. Name it, for example, `da380-queue-lab`, choose **Public** or **Private**, and tick **Add a README file**.
2. **Add the team:** in the repository open **Settings > Collaborators > Add people** and add every member by their GitHub user name. They accept the invitation by e-mail.
3. **Upload files:** open the repository, click **Add file > Upload files**, drag the files in, write a short message (for example "Add the app files") and click **Commit changes**. Every upload is one *commit*.
4. **Every member makes at least one commit** from their own account: for example one member uploads the M3 notebook, one the M2 notebook, one the report, one the slides. The commit history is part of the M3 mark.
5. Keep file names without spaces. Do not upload the 228 MB raw data file (GitHub refuses files above 100 MB).

## About the numbers
The wages (2 JOD per hour for stage 1 and 4 JOD for stage 2) are assumptions. The quick estimate is a statistical model of the simulation and can be off by a few points; the button **Run simulation** gives the more reliable answer. See the M3 notebook for the limits of the model.
