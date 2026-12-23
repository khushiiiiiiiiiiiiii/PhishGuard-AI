# PhishGuard AI

**AI-Powered Phishing Email Detection and Cybersecurity Awareness System** (Minor Project-II)

Paste an email, and PhishGuard AI tells you whether it looks like phishing, gives a 0-100 risk score,
highlights the exact phrases and links that triggered the result, explains each warning sign in plain
language, and tells you what to do next. It also keeps a history, shows usage statistics, and has an
awareness section with a "Spot the phish" quiz.

Who built which file (5 team members): see **[OWNERSHIP.md](OWNERSHIP.md)**. Likely teacher questions: **[documentation/VIVA_GUIDE.md](documentation/VIVA_GUIDE.md)**. How it works inside: see
**[documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md)**.

---

## 1. How to run it (first time)

You need **Python 3.10 or newer**. Check with `python --version` (on Mac/Linux it may be `python3`).

Open a terminal **inside the `PhishGuard-AI` folder**, then:

```bash
# 1. (recommended) create an isolated environment
python -m venv venv

# 2. activate it
#    Windows (PowerShell):   venv\Scripts\Activate.ps1
#    Windows (cmd):          venv\Scripts\activate.bat
#    Mac / Linux:            source venv/bin/activate

# 3. install the libraries
pip install -r requirements.txt

# 4. start the app
python run.py
```

Open **http://127.0.0.1:5000** in your browser. Stop the app with `Ctrl+C`.

The trained model and a demo dataset are already included, so it works immediately. If the model file
is missing or was made with a different scikit-learn version, the app retrains it automatically
(10-20 seconds).

### Windows PowerShell says "running scripts is disabled"?
Run `Set-ExecutionPolicy -Scope Process Bypass` once in that window, then activate again. Or just skip the
virtual environment and run `pip install -r requirements.txt` directly.

### Port 5000 already in use? (common on Mac)
`python run.py --port 8000` then open http://127.0.0.1:8000

---

## 2. Things to try in the demo

1. **Analyze** page -> click **Bank phishing** -> **Analyze email**. You get the red PHISHING stamp, a
   98/100 risk score, the email with highlighted phrases, and eight explained warning signs.
2. Click **Genuine OTP message** -> analyze. It is judged legitimate even though it contains "OTP",
   because the sentence says *do not share*. (This is a deliberately hard case.)
3. **Dashboard** -> totals, charts, model comparison table and confusion matrix.
4. **History** -> open or delete past analyses, filter by verdict.
5. **Stay safe** -> read the warning signs and take the 6-question quiz.

---

## 3. Commands cheat sheet

| What | Command |
|---|---|
| Run the website | `python run.py` |
| Run all automated tests (95) | `pytest` |
| Retrain the model | `python -m ml_model.train` |
| Regenerate the synthetic demo dataset | `python -m ml_model.generate_dataset` |
| Train on your own real dataset | `python -m ml_model.train --dataset path/to/file.csv --text-col "Email Text" --label-col "Email Type"` |
| Evaluate on the 30 hand-written unseen emails | `python -m testing.run_unseen_evaluation` |
| Browser smoke test + screenshots (optional, needs Playwright) | `python run.py` in one terminal, then `python -m testing.ui_smoke_test --shots` in another |

---

## 4. IMPORTANT: be honest about the dataset

The included `dataset/emails.csv` is **synthetic** (generated from templates by
`ml_model/generate_dataset.py`) so the project runs anywhere without downloads. Because the training and
test emails come from the same templates, the model scores **100%** on its own test split. **That number is
not a real-world result** and the dashboard says so.

For your final report and evaluation:

1. Download a real public phishing-email dataset (for example the "Phishing Email Dataset" on Kaggle or
   the Nazario / SpamAssassin corpora). It needs one text column and one label column.
2. Train on it: `python -m ml_model.train --dataset yourfile.csv --text-col "..." --label-col "..."`
   (label values such as `1/0`, `Phishing Email/Safe Email`, `spam/ham` are recognised).
3. Report the *real* accuracy, precision, recall, F1 and confusion matrix, and discuss false positives and
   false negatives.

The honest check that already exists: `python -m testing.run_unseen_evaluation` scores the full system on
30 emails written by hand (different wording). Current result: **29 of 30 correct (96.7%)**, with one
missed scam (an electricity-disconnection message that asks you to phone a number instead of clicking a link). See
`testing/reports/unseen_evaluation.md`. Thirty emails is a small sample, so treat it as a rough indication.

**Limits to state in your viva:** it analyses text you paste (no live mailbox connection), it was trained
on English-style emails, and no detector catches every phishing attack.

---

## 5. Folder structure

```
PhishGuard-AI/
├── run.py                  start the app
├── requirements.txt        libraries to install
├── ml_model/               Member 1: dataset generator, preprocessing, training, prediction
│   └── artifacts/          the saved model + its metrics (created by training)
├── dataset/                Member 1: emails.csv
├── backend/                Member 2: Flask app, API, analyzer, database code
├── database/               Member 2: schema.sql (phishguard.db is created on first run)
├── frontend/               Member 3: pages, CSS, JavaScript (awareness page: Member 4)
├── security/               Member 4: rule-based indicators, validation, rate limit, headers
├── testing/                Member 5: 95 automated tests, unseen emails, reports, screenshots
└── documentation/          shared: architecture and viva guide (add your PDFs/PPTs here)
```

---

## 6. API reference (for the backend demo)

| Method and path | Purpose |
|---|---|
| `POST /api/analyze` | Body `{"text": "..."}`. Returns verdict, score, indicators, links, highlighted segments, advice. Saves to history. |
| `GET /api/history?limit=&offset=&verdict=` | List past analyses (newest first) |
| `GET /api/history/<id>` | One full saved result |
| `DELETE /api/history/<id>` and `DELETE /api/history` | Delete one / all |
| `GET /api/stats?tz=` | Dashboard numbers |
| `GET /api/model-info` | Training metrics for both models |
| `GET /api/health` | Is the server up |

Try it from a terminal:

```bash
curl -X POST http://127.0.0.1:5000/api/analyze -H "Content-Type: application/json" \
     -d '{"text":"Dear Customer, your account is suspended. Verify your password at http://sbi-verify.xyz/login"}'
```

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: flask` (or sklearn, pandas) | The environment is not active or libraries are not installed. Run `pip install -r requirements.txt` |
| `python` is not recognised | Try `python3`, or `py` on Windows |
| Page shows old design after you edit CSS/JS | Hard refresh with `Ctrl+Shift+R` |
| Want a clean history | Stop the app and delete `database/phishguard.db`, or use "Delete all history" |
| Tests fail after you edit rules | Run `pytest -x` to see the first failure. Tests describe the expected behaviour |
