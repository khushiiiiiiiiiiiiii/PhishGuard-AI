# PhishGuard AI: architecture

## 1. Big picture

```
 Browser (Member 3)                     Flask server (Member 2)                      Models and rules
┌──────────────────────┐   POST /api/analyze   ┌──────────────────────────────┐
│ analyze.html         │ ─────────────────────>│ app.py                       │
│ analyze.js           │      {"text": ...}    │  1. rate limit  (M4)         │
│                      │                       │  2. validate    (M4)         │
│                      │                       │  3. analyzer.py              │──> ml_model/predict.py   (M1)
│                      │                       │       ├ ML probability       │      TF-IDF + classifier
│                      │                       │       └ rule score           │──> security/indicators.py (M4)
│ results.js draws the │<──────────────────────│  4. save to SQLite (database)│      12 text rules, sender, 9 link checks
│ stamp, meter, marks  │      JSON result      │  5. add security headers (M4)│
└──────────────────────┘                       └──────────────────────────────┘
```

## 2. The five parts

| Module | Folder | Responsibility |
|---|---|---|
| 1. Machine learning | `ml_model/`, `dataset/` | Learn phishing wording from data; give a probability and the words behind it |
| 2. Backend | `backend/`, `database/` | Connect everything, expose the API, store history, compute statistics |
| 3. Frontend | `frontend/` | Everything the user sees and clicks |
| 4. Security | `security/`, awareness page | Explainable rules, input safety, security headers, awareness content |
| 5. QA and integration | `testing/`, project docs | Proof that it all works, and holding the five parts together |

## 3. How one analysis works

1. **Validate** (`security/validators.py`): must be text, 15 to 20,000 characters, control characters removed.
2. **ML model** (`ml_model/`): the text is cleaned (links become `urltoken`, amounts `moneytoken`...), turned into
   TF-IDF features over single words and word pairs, and a classifier returns the probability of phishing.
   Because both classifiers are linear, each word's contribution is `TF-IDF value x learned weight`.
   The biggest contributors are returned as the explanation.
3. **Rules** (`security/indicators.py`): regular expressions and URL checks find specific warning signs. Each
   has a weight. They are combined as a noisy-OR: `score = 1 - (1-w1)(1-w2)...`, so one strong sign gives a
   high score, many weak signs add up, and the score never exceeds 1.
4. **Combine** (`backend/analyzer.py`): `risk = 100 x (0.7 x model probability + 0.3 x rule score)`.
   Verdict is **phishing at 50 or more**. Levels: 0-24 low, 25-49 moderate, 50-74 high, 75-100 critical.
5. **Explain**: the email is split into segments; rule matches and strong model words are marked so the
   frontend can highlight them. Advice is built from the verdict and the triggered rules' tips.
6. **Store** (`backend/database.py`): one row per analysis in SQLite, with the full result as JSON.

Why combine the two? The model catches wording it learned from data (even when no single rule fires); the rules
catch things a bag-of-words model cannot see (a look-alike domain, an IP-address link, a spoofed sender) and
give human-readable reasons. A scam that fools one often trips the other.

## 4. Database (`database/schema.sql`)

Table `analyses`: `id`, `created_at` (UTC), `preview`, `verdict`, `risk_score`, `risk_level`,
`ml_probability`, `rule_score`, `model_name`, `result_json`. Indexed by date and verdict. All SQL uses `?`
placeholders.

## 5. Security measures

| Threat | Defence | Where |
|---|---|---|
| Malicious or huge input | Type, length and control-character validation; 256 KB request cap | `validators.py`, `config.py` |
| SQL injection | Parameterised queries only; integer-only ID routes; whitelisted filter values | `database.py`, `app.py` |
| Cross-site scripting (a phishing email containing `<script>`) | Frontend never uses `innerHTML`; strict Content-Security-Policy (no inline scripts, same-origin only) | `common.js`, `headers.py` |
| Request flooding | 30 analyses per minute per client, returns 429 with `Retry-After` | `rate_limit.py` |
| Clickjacking, MIME sniffing, referrer leaks | `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` | `headers.py` |
| Leaking internals | Errors return a short message; details go to the log | `app.py` |
| Accidentally opening a dangerous link | Links in results are shown as plain text, not clickable | `results.js` |

Not covered (state this honestly): no user accounts or authentication, no HTTPS (use a reverse proxy in
production), and the rate limiter is in memory so it resets on restart. Flask's built-in server is for demos only.

## 6. Test strategy (Member 5)

| File | Count | Checks |
|---|---|---|
| `test_indicators.py` | rules and URLs | Every rule fires; safe URLs and safety warnings do not |
| `test_ml_model.py` | cleaning, model, accuracy | Output ranges, obvious cases, 80%+ on 30 unseen emails |
| `test_api.py` | pages and endpoints | Create / read / filter / paginate / delete, stats add up, assets served |
| `test_security.py` | abuse cases | Bad bodies, SQLi, XSS, oversized, headers, no inline code, rate limit |

Total: 95 automated tests (`pytest`). Plus the unseen-email evaluation and the browser smoke test.

## 7. Known limitations (use these in "Results discussion")

- Demo dataset is synthetic; real-world performance must be measured on a real dataset.
- Text-only: it does not read headers, attachments or render links; it never visits a link.
- English-style emails only; wording attacks (new scam themes) can slip past the model. The unseen test
  includes one such miss (a disconnection scam with no link).
- A legitimate email that uses scam vocabulary can be flagged (false positive). Both error types are shown in
  the dashboard's confusion matrix.

## 8. Future scope

Real dataset and larger model comparison (SVM, Random Forest, transformer embeddings); parse full `.eml`
files and headers (SPF/DKIM); check links against a reputation service; browser extension or Gmail
add-on; user accounts; multilingual support (Hindi, Hinglish); feedback button to retrain on corrections.
