# DA 380 Campus Queue Lab: M4 submission (decision app, brief, report, presentation, reflection)

**Team:** Ghadah Turman, Sara Ibrahim, Mesk Al-Rashdan, Lamis Abulbdeh

## Files
| File | What it is |
| --- | --- |
| `app/` | The Streamlit what-if tool (`app.py`, `model.py`, data files, `requirements.txt`) |
| `M4_Recommendation_Brief.docx` / `.pdf` | Two-page recommendation for the facility manager |
| `M4_Technical_Report.docx` / `.pdf` | Technical report (8 pages, limit is 15) |
| `M4_Presentation.pptx` | 16 slides for 20 minutes; speaker notes say who presents what (change the names as you decide) |
| `M4_Reflection_and_Peer_Evaluation_TEMPLATE.docx` | Each member fills in her reflection and the peer evaluation |
| `M4_Individual_Questions_Practice.docx` | 29 practice questions with short answers for the individual oral questions |
| `Member_Notes_TEMPLATE.txt` | 3–5 lines per member |

## Run the app
```
cd app
pip install -r requirements.txt
streamlit run app.py
```
To put it online: upload the content of `app/` to a GitHub repository, then go to https://share.streamlit.io, sign in with GitHub, choose **Create app**, pick the repository and `app.py`. The README inside `app/` has the GitHub steps in detail.

## Goal check in the app
Sidebar: Start from **Recommended plan**, demand **+0%**, express lane off. Set **Days for "Run simulation" = 300** and press **Run simulation**: a green message says "Target met" (average about 83%, lower end of the interval about 80.6%).

## Before you submit (checklist)
- [ ] Replace the placeholders in the report: date, the face-validation paragraph (section 5), the AI-tools confirmation and the member contributions (section 12). Do the same for the date in the brief.
- [ ] Read the report and the brief completely; every member must be able to explain every part. Use the practice questions.
- [ ] Decide who presents which slides (every member must present a part) and rehearse 20 minutes; prepare a screenshot of the app in case the live demo fails.
- [ ] Each member fills in the reflection and peer-evaluation form and her 3–5 lines.
- [ ] Put the app on GitHub (every member commits from her own account) and write the link in the report.
- [ ] Rename the ZIP to `Team<number>_M4.zip` and upload it before 23:59 of the due date.

**GitHub repository link:** ______________________
