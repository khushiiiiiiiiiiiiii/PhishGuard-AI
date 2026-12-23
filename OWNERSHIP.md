# Who owns which file (5 members)

Every file has exactly one owner, and the owner's number is written in the file's header comment
(`Owner: Member N`). Each member can demonstrate their own part independently.

Replace the blanks with your real names:

| | Role | Name |
|---|---|---|
| Member 1 | Machine Learning Developer | ______________ |
| Member 2 | Backend Developer | ______________ |
| Member 3 | Frontend Developer and UI Designer | ______________ |
| Member 4 | Cybersecurity Analyst (rules, input safety, awareness content) | ______________ |
| Member 5 | QA, Testing and Integration Lead | ______________ |

How the five parts fit together:

```
Member 3 (screens) --JSON API--> Member 2 (server) --> Member 1 (ML model)
                                        |          \-> Member 4 (security rules, validation, headers)
                                        v
                                     SQLite
Member 5 tests all of it from the outside and holds the project together.
```

Quick workload guide: Member 1 about 660 lines, Member 2 about 440, Member 3 about 1,030 (mostly
presentation), Member 4 about 480 (small but conceptually dense), Member 5 about 590 plus the project
documents.

---

## Member 1: Machine Learning Developer ("the brain")

| File | What it does |
|---|---|
| `ml_model/generate_dataset.py` | Builds the 3,000-email synthetic demo dataset (1,500 phishing + 1,500 legitimate), including hard cases |
| `ml_model/preprocess.py` | Cleans email text: links, amounts and numbers become tokens so the model learns patterns |
| `ml_model/train.py` | TF-IDF features, trains Naive Bayes and Logistic Regression, 5-fold cross-validation, picks the best, saves model and metrics |
| `ml_model/predict.py` | Loads the model; returns the phishing probability and the words that pushed the score |
| `ml_model/paths.py` | File locations for the ML module |
| `ml_model/__init__.py` | Makes the folder a Python package |
| `ml_model/artifacts/model.joblib` | The saved trained model (generated) |
| `ml_model/artifacts/metrics.json` | Accuracy, precision, recall, F1, confusion matrix, top words (generated) |
| `dataset/emails.csv` | Training data (generated; replace with a real dataset for the final report) |

**Interface you promise to others:** `load_model().predict(text)` returns
`{probability, terms_phishing, terms_legitimate}`.
**Demo:** run `python -m ml_model.train`, show the two-model comparison, then one prediction with its explanation words.
**Report section:** Dataset and preprocessing, model development, model comparison and metrics.

## Member 2: Backend Developer ("makes the system function")

| File | What it does |
|---|---|
| `backend/app.py` | Flask application: page routes, the JSON API, error handling, wiring in Member 4's checks |
| `backend/analyzer.py` | Combines the model probability with the rule score into the 0-100 risk score, verdict, summary, advice and highlight segments |
| `backend/database.py` | All SQLite code: save, list, fetch, delete, dashboard statistics (parameterised queries) |
| `backend/config.py` | Settings: database path, request size limit, rate limit, score weights, thresholds |
| `backend/__init__.py` | Makes the folder a Python package |
| `database/schema.sql` | The `analyses` table and its indexes |
| `run.py` | Starts the web server |

**Interface you promise to others:** the JSON API in README section 6 (Member 3's pages depend on it).
**Demo:** `curl` a request to `POST /api/analyze`, show the JSON, then the saved row in `database/phishguard.db`, then `GET /api/history`.
**Report section:** System architecture, API design, database design, how the final score is calculated.

## Member 3: Frontend Developer and UI Designer ("makes it usable and attractive")

| File | What it does |
|---|---|
| `frontend/templates/base.html` | Shared page frame: header, navigation, footer |
| `frontend/templates/index.html` | Home page with the marked-up example email |
| `frontend/templates/analyze.html` | Email input page with sample buttons |
| `frontend/templates/result.html` | Page for one saved result |
| `frontend/templates/dashboard.html` | Dashboard page shell |
| `frontend/templates/history.html` | History page shell |
| `frontend/templates/error.html` | 404 / 500 page |
| `frontend/static/css/style.css` | The whole design: colours, type, stamp, risk meter, charts, responsive layout, print styles |
| `frontend/static/js/common.js` | Safe DOM helpers and API calls (never uses `innerHTML`) |
| `frontend/static/js/results.js` | Draws a full result: stamp, meter, highlighted email, findings, links, model words, advice |
| `frontend/static/js/analyze.js` | Analyze page behaviour: validation, sample emails, character counter |
| `frontend/static/js/result-page.js` | Loads one saved result |
| `frontend/static/js/dashboard.js` | Dashboard charts (plain HTML/CSS), model table, confusion matrix |
| `frontend/static/js/history.js` | History table, filter, pagination, delete |
| `frontend/static/img/favicon.svg` | Browser tab icon |

**Interface you depend on:** the JSON from Member 2's API.
**Demo:** the full user journey: home, analyze, result, dashboard, history. Show it at phone width too.
**Report section:** UI design, user journey, screenshots, accessibility and responsiveness.

## Member 4: Cybersecurity Analyst

| File | What it does |
|---|---|
| `security/indicators.py` | The explainable rule engine: 12 text rules, credential-request detection (ignores "do not share your OTP"), shouting, sender-spoof check, 9 link checks (look-alike brand domains, IP links, shorteners, bad endings...) |
| `security/validators.py` | Input validation: type, length 15 to 20,000, control characters, safe query-parameter ranges |
| `security/rate_limit.py` | Sliding-window limiter: 30 analyses per minute per client |
| `security/headers.py` | Content-Security-Policy and other security headers on every response |
| `security/__init__.py` | Makes the folder a Python package |
| `frontend/templates/awareness.html` | Awareness page: seven warning signs, pre-click checklist, "if you already clicked" steps |
| `frontend/static/js/awareness.js` | The six-question "Spot the phish" quiz and its explanations |

(The awareness page uses Member 3's layout and styles. Member 4 owns its content.)

**Interface you promise to others:** `scan(text)` returns `{findings, urls, rule_score}`; `validate_email_text(text)` raises `ValidationError` on bad input.
**Demo:** paste one email, show which rules fire and why; then show a blocked bad request, the security headers, and the rate limit returning 429.
**Report section:** Threat model, phishing indicators, security measures, awareness content.

## Member 5: QA, Testing and Integration Lead

| File | What it does |
|---|---|
| `testing/test_indicators.py` | Tests every rule and link check, including false-positive guards |
| `testing/test_ml_model.py` | Tests text cleaning, model output, and accuracy on unseen emails |
| `testing/test_api.py` | Functional tests for every page and API endpoint |
| `testing/test_security.py` | Security tests: bad input, SQL injection, XSS, oversized requests, headers, rate limiting |
| `testing/conftest.py` | Shared test setup (temporary database per test) |
| `testing/unseen_samples.json` | 30 hand-written emails (15 phishing, 15 legitimate) never used for training |
| `testing/run_unseen_evaluation.py` | Scores the full system on those 30 emails and writes the report |
| `testing/ui_smoke_test.py` | Opens every page in a real browser, checks for errors, saves screenshots |
| `testing/reports/unseen_evaluation.md` and `.json` | Evidence: results on the unseen emails (generated) |
| `testing/reports/screenshots/*.png` | Evidence: screenshots of every page on desktop and phone (generated) |
| `testing/__init__.py`, `pytest.ini` | Test configuration |
| `requirements.txt`, `.gitignore` | Project setup and repository hygiene |
| `README.md`, `OWNERSHIP.md` | Run instructions and this ownership map |
| `documentation/ARCHITECTURE.md`, `documentation/VIVA_GUIDE.md` | Architecture notes and viva preparation |

**You also own:** the shared GitHub repository, merging the four other members' work, and the final report layout.
**Demo:** run `pytest` (95 tests pass), run `python -m testing.run_unseen_evaluation`, open the screenshots, explain the bug the browser test caught.
**Report section:** Test strategy, results and testing, results discussion, limitations.

---

## Shared items (everyone)

- `documentation/` also holds the university documents: `proposal.pdf`, `design_document.pdf`,
  `midterm_ppt.pptx`, `final_ppt.pptx`, `final_report.pdf`. Each member writes **their own section** and presents
  **their own slides**. Member 5 assembles the final files.
- **Git practice (proves individual contribution):** each member commits only their own files with clear messages,
  for example `ml: add logistic regression comparison`. Prefixes: `ml:`, `backend:`, `frontend:`, `security:`, `qa:`.
- If you change something that touches another member's interface (an API field, a function's return value),
  tell that member first, then update the tests.
