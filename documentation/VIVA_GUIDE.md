# Viva guide: what the teacher can ask each member

How to use this: each member reads **Part A** and their own section in **Part B**. Part C has the tricky
cross-questions that catch teams out. Answers are short on purpose. If you do not know something, say so and
explain how you would find out. That is better than guessing.

Numbers you may quote (from this project): 3,000 demo emails (1,500 + 1,500), 80/20 train/test split, 5-fold
cross-validation, 95 automated tests, 29 of 30 unseen hand-written emails correct (96.7%), final score =
70% model + 30% rules, phishing at risk score 50 or more.

---

# Part A: Questions for everyone

**1. What is phishing?**
Fraudulent messages that pretend to come from a trusted sender (a bank, a company, a colleague) to trick you into
giving away passwords, money or personal data, or into installing malware.

**2. Explain your project in one minute.**
A web app where you paste an email. A machine-learning model scores the wording, security rules check links,
requests for secrets and pressure tactics, and the two are combined into a 0 to 100 risk score. The email is shown
with the suspicious parts highlighted, each warning sign is explained, and the user is told what to do. It also keeps
a history, shows statistics, and teaches users to spot phishing.

**3. What is different from a normal spam filter?**
It explains its decision (highlighted phrases, named warning signs, model words), gives a risk score instead of
only a yes/no, and has an awareness part that teaches the user.

**4. What are the limitations?**
Text only (no attachments, headers or live mailbox); English-style emails; the demo dataset is synthetic so its
100% is not a real-world result; new scam wording can slip past; no detector catches everything.

**5. Which part did you build, and show it.**
Be ready to open your own files and run your own demo (see OWNERSHIP.md).

**6. What would you improve with more time?**
Real dataset and more models, reading full `.eml` files with SPF/DKIM headers, link reputation checks, a browser or
Gmail add-on, Hindi/Hinglish support, a "mark as wrong" button that feeds retraining.

**7. How do the four other members' parts connect to yours?**
Use the diagram in OWNERSHIP.md and the interfaces listed under each member's section.

---

# Part B: Questions per member

## Member 1: Machine Learning

**Q1. How does the model turn an email into something a computer can classify?**
The text is cleaned (links, amounts and numbers replaced with tokens, lowercased), then converted with TF-IDF over
single words and word pairs into a numeric vector. A classifier maps the vector to the probability of phishing.

**Q2. What is TF-IDF?**
Term frequency times inverse document frequency. A word scores high if it appears often in this email but in
few other emails, and low if it appears everywhere (like "the"). We use sublinear term frequency and ignore terms
seen in fewer than 2 emails.

**Q3. Why did you replace links, amounts and numbers with tokens?**
So the model learns "a link is present" or "an amount is mentioned" rather than memorising one URL or one number,
which would never appear again. It makes the model generalise.

**Q4. Why Naive Bayes and Logistic Regression?**
Both are fast, work well on text, and are linear, so we can read off which words pushed a decision. That powers the
explanation feature. Comparing two models also gives real evaluation material.

**Q5. How does Naive Bayes work?**
It applies Bayes' theorem and assumes words are independent given the class. It multiplies word probabilities per
class and picks the likelier class. The independence assumption is wrong for real language but works surprisingly well.

**Q6. How does Logistic Regression work?**
It learns one weight per feature, adds them up, and passes the sum through a sigmoid function to get a probability.
Positive weights point to phishing, negative weights to legitimate.

**Q7. How did you pick the model?**
Highest mean F1 across 5-fold cross-validation on the training split. The test split is used only for reporting, never for choosing.

**Q8. Both models scored 100%. Which one is in use and why?**
Naive Bayes, because the selection rule picks the first model when scores tie. We say plainly that on this data
the models are tied, so the comparison does not separate them. With a real dataset the scores will differ and
the choice will be meaningful.

**Q9. Your accuracy is 100%. Is that believable?**
No, and we do not claim it. The data is generated from templates, so training and test emails share the same
patterns. That is why we also test on 30 hand-written emails, where the whole system scores 96.7%. The dashboard
shows a "demo data" warning.

**Q10. Why is accuracy not enough?**
In the real world most email is legitimate, so a model that says "safe" every time looks accurate but catches no
phishing. Precision (of flagged emails, how many were phishing), recall (of real phishing, how many we caught) and F1
(their balance) tell the true story. Missing phishing (low recall) is usually the costlier mistake.

**Q11. What is cross-validation and why use it?**
Split the training data into 5 parts, train on 4 and test on 1, repeat 5 times, and average. It gives a steadier
estimate than one split and lets us choose a model without touching the test set.

**Q12. What is data leakage? Did you avoid it?**
Leakage is when information from the test data influences training. We avoided it by splitting first and putting the
vectorizer inside the pipeline, so TF-IDF is learned from training folds only.

**Q13. How do you explain a single prediction?**
For a linear model, each word's contribution is its TF-IDF value in this email times the model's weight for that word.
We return the biggest contributors toward phishing and toward legitimate.

**Q14. What is overfitting? Could your model be overfitting?**
Learning the training data too well, including noise, so it fails on new data. With synthetic data it can look perfect
while still failing on real emails. We reduce the risk with cross-validation, a held-out test set and an unseen hand-written set.

**Q15. How would you improve the model?**
A larger real dataset, character n-grams for obfuscated words, more models (SVM, Random Forest), probability
calibration, and embeddings from a language model.

**Q16 (tricky). Naive Bayes gives probabilities very close to 0 or 1. Is that a problem?**
Yes. Naive Bayes is known to be over-confident, so "100%" does not mean it is certain. That is one reason the final
score blends in the rule score, and a reason to calibrate probabilities in future work.

## Member 2: Backend

**Q1. What happens when the user presses Analyze?**
The browser sends JSON to `POST /api/analyze`. The server checks the rate limit, validates the text, runs the model
and the rules, combines them into a score, saves the result in SQLite, and returns it as JSON. The page then draws it.

**Q2. How is the final risk score calculated?**
`risk = 100 x (0.7 x model probability + 0.3 x rule score)`, rounded. 50 or more means phishing. Levels: 0-24 low,
25-49 moderate, 50-74 high, 75-100 critical. The weights and thresholds are in `backend/config.py`.

**Q3. Why combine a model and rules?**
The model catches wording learned from data. The rules catch things a word-based model cannot see (a look-alike
domain, an IP-address link, a spoofed sender) and give human-readable reasons. A scam that fools one often trips the other.

**Q4. Why Flask?**
It is small, easy to learn, and lets us write the API and pages in plain Python. For a project of this size a bigger
framework would add complexity without benefit.

**Q5. What is `create_app` and why use it?**
An application factory: a function that builds and configures the app. It lets tests create a fresh app with a
temporary database, so tests never touch real data.

**Q6. Why load the model only once?**
Loading takes time. It is loaded when the server starts and reused for every request.

**Q7. Why SQLite? What would you change for many users?**
It needs no installation and stores everything in one file, which is perfect for a single-user demo. For many
simultaneous users we would move to PostgreSQL or MySQL.

**Q8. Show your database design.**
One table, `analyses`: id, created time (UTC), preview text, verdict, risk score and level, model probability, rule score,
model name, and the full result as JSON. Indexes on date and verdict speed up history and statistics.

**Q9. Why store the full result as JSON?**
So an old analysis reopens exactly as it looked when it was made, even if the rules or model change later.

**Q10. How do you prevent SQL injection?**
Every query uses `?` placeholders, so user text is always data and never part of the SQL command. Record IDs are
integer-only routes and the verdict filter is checked against a fixed list. There is a test that tries `DROP TABLE`.

**Q11. What do the HTTP status codes mean in your API?**
201 created (analysis saved), 200 OK, 400 bad input, 404 not found, 405 wrong method, 413 request too large,
429 too many requests (with `Retry-After`), 500 server error (generic message, details go to the log).

**Q12. How does the dashboard get its numbers?**
`/api/stats` runs SQL aggregates (COUNT, SUM, AVG, GROUP BY). The browser sends its timezone offset so "per day" counts
use the user's local days, and empty days are filled in with zero.

**Q13. Is this ready for production?**
No. Flask's built-in server is for development. In production we would use a proper server (Gunicorn or Waitress)
behind HTTPS, add authentication, and use a real database.

**Q14 (tricky). What if two requests arrive at the same time?**
Each database call opens its own connection and commits or rolls back, and SQLite serialises writes. For heavy
concurrency we would use a server database.

## Member 3: Frontend

**Q1. Walk me through the pages.**
Home (what it does, with a marked-up example), Analyze (paste and sample buttons), Result (verdict stamp, risk meter,
highlighted email, warning signs, links, model words, advice), Dashboard, History, and Stay safe (owned by Member 4).

**Q2. What is your design idea?**
The email is treated like a specimen under inspection: highlighter marks on suspicious phrases, a rubber-stamp
verdict, and a four-zone risk meter. Everything else is quiet: ink on pale paper with thin rules, so the findings stand out.

**Q3. Why no framework (React) and no CDN?**
The app is small, so plain HTML, CSS and JavaScript are enough. No external files means it works offline and
satisfies our strict Content-Security-Policy, which only allows resources from our own server.

**Q4. How do pages get their data?**
The server sends the page shell. JavaScript calls the JSON API with `fetch` and builds the content on the page.

**Q5. How do you stop a malicious email from running code in your page?**
We never use `innerHTML`. All text is added with `textContent`, so `<script>` inside an email appears as plain text.
The CSP also blocks inline scripts. There is a test for this and the Analyze page shows the email as text only.

**Q6. Why are links in the results not clickable?**
So nobody accidentally opens a dangerous link while analysing it. They are shown as plain text.

**Q7. How is the highlighting done?**
The server splits the email into segments and marks which ones matched a rule or a strong model word. The page wraps
flagged segments in `<mark>` tags with a tooltip explaining why.

**Q8. How did you make it responsive?**
CSS grid and flexible layouts with breakpoints at 900 px and 640 px. We checked every page at phone width and
confirmed there is no sideways scrolling.

**Q9. Accessibility?**
A skip link, visible keyboard focus, semantic landmarks, ARIA labels on charts and the risk meter, text labels
alongside colours (colour is never the only signal), and reduced-motion support.

**Q10. How are the charts drawn without a chart library?**
They are built from HTML and CSS elements whose widths and heights come from the data. They also have text labels and
hover titles.

**Q11. What validation happens in the browser, and is it enough?**
The browser checks length before sending, for a quick message. It is only a convenience. The real validation is on the
server, because a browser check can be bypassed.

**Q12. What bug did testing find in your code?**
Lists of elements were printed as `[object HTMLSpanElement]` in the link table and the dashboard word chips. The helper
function did not accept lists. It was fixed in `common.js` and Member 5's browser test now checks for it.

**Q13. What does the print button do?**
It opens the browser print dialog. A print stylesheet hides navigation and buttons so the result prints as a clean report.

## Member 4: Cybersecurity Analyst

**Q1. What warning signs does your rule engine look for?**
Urgency, threats of account loss, prize lures, requests for fees, gift cards, requests for passwords or OTPs or
card details, pressure to click, attachment lures, secrecy, fake tech support, job scams, generic greetings, hidden
characters, shouting, a sender name that does not match its address, and nine link checks.

**Q2. What are the link checks?**
Raw IP address, URL shortener, suspicious domain ending (.xyz, .top...), `@` trick, too many subdomains, hyphen stuffing,
look-alike characters (punycode), a known brand name on a domain that is not the brand's real one, and not using https.

**Q3. How do you detect a look-alike domain like `paypa1-secure.com`?**
We map common digit swaps back to letters (1 to l, 0 to o...), split the domain into words, and check whether a brand
name appears while the domain is not on that brand's official list. `www.paypal.com` passes; `paypa1-secure.com` is flagged.

**Q4. How do you combine many rules into one score?**
A noisy-OR: `score = 1 - (1 - w1)(1 - w2)...`. One strong sign gives a high score, many weak signs add up, and the score
can never exceed 1.

**Q5. How did you avoid flagging "Do not share your OTP with anyone"?**
The credential rule ignores matches that follow a negation like "do not" or "never". We have tests for exactly these
safety-warning sentences.

**Q6. Why not use only rules, or only machine learning?**
Rules are explainable but brittle (new wording bypasses them). ML generalises from examples but cannot reason about a
domain name. Using both is stronger and lets us explain results.

**Q7. What can an attacker do against your app and how do you defend?**
Send huge or malformed input (validation and a 256 KB limit), try SQL injection (parameterised queries), try to run
script through a pasted email (no `innerHTML`, strict CSP), flood requests (rate limit 30 per minute), embed the site in a
hidden frame (X-Frame-Options), and trick the browser about file types (nosniff).

**Q8. What is a Content-Security-Policy?**
A response header that tells the browser which sources it may load scripts, styles and images from. Ours allows only
our own server, so even injected script would be refused.

**Q9. What is XSS and SQL injection?**
XSS: getting a victim's browser to run an attacker's script. SQL injection: getting a database to run attacker-supplied
SQL through user input. Defences are escaping or text-only output, and parameterised queries.

**Q10. What types of phishing exist?**
Spear phishing (targeted at one person), whaling (executives), smishing (SMS), vishing (voice calls), clone phishing
(a copy of a real email with a bad link), and business email compromise (impersonating a boss to move money).

**Q11. How could a real system catch more?**
Check SPF, DKIM and DMARC email authentication, use link-reputation services, inspect attachments in a sandbox, and
learn from user reports.

**Q12. What security does your own app lack?**
User accounts and authentication, HTTPS (needs a reverse proxy), and a persistent rate limiter (ours is in memory and
resets on restart). We list these openly in ARCHITECTURE.md.

**Q13. Tell me about the awareness page.**
Seven warning signs with examples, a five-point "before you click" checklist, recovery steps if you already clicked,
and a six-question quiz with explanations, including legitimate emails so users learn that links are not always bad.

**Q14 (tricky). Your rules have false positives. Give an example.**
A genuine message that says "urgent" and "within 24 hours" matches the urgency rule. That rule is weighted low (0.18) and
alone does not push an email over the phishing threshold; it needs other signs.

## Member 5: QA, Testing and Integration

**Q1. How did you test the project?**
Four layers: unit tests (rules, text cleaning), functional tests (every page and API endpoint), security tests (abuse
cases), and an unseen-data evaluation plus a real-browser smoke test. 95 automated tests run with `pytest`.

**Q2. How do the tests avoid touching real data?**
Each test creates its own app with a temporary database, so history is never affected.

**Q3. What is the unseen evaluation?**
30 hand-written emails (15 phishing, 15 legitimate) in different wording from the training templates. The whole system gets
29 right: 14 of 15 phishing caught, 15 of 15 legitimate passed. Precision 100%, recall 93.3%.

**Q4. Which email did it miss and why?**
A fake electricity-disconnection notice that gave a phone number instead of a link. Only two mild rules fired (urgency and
threat, rule score 0.36) and the model scored it near 0% because it had never seen that scam theme, so the final risk was 11.
It shows why we do not claim to catch everything.

**Q5. What is precision and recall in that result?**
Precision 100%: every email flagged really was phishing (no false alarms). Recall 93.3%: we caught 14 of 15 real phishing
emails (one missed). The confusion matrix is 15 true negatives, 0 false positives, 1 false negative, 14 true positives.

**Q6. Which is worse here, a false positive or a false negative?**
A false negative (missed phishing) can cost money or credentials. A false positive wastes time and erodes trust.
For a security tool we lean towards catching more, while keeping false alarms low enough that users keep trusting it.

**Q7. What security tests did you write?**
Bad or missing request bodies, wrong types, too-short and too-long input, control characters, SQL injection text,
XSS payloads, non-integer IDs, oversized requests (413), security headers present, no inline scripts or styles, and the
rate limit (429 with Retry-After).

**Q8. What bug did you find?**
The browser smoke test found lists of elements rendering as `[object HTMLSpanElement]`. All server tests passed because
the problem was only visible in a real browser. It was fixed and the test now checks every page for broken text.

**Q9. Why test in a browser if you already have 95 tests?**
The Python tests check the server's data, not what the user sees. Some bugs only appear when JavaScript draws the page.

**Q10. Do the tests prove the software is correct?**
No. Tests show the checked cases work; they cannot prove nothing else is wrong. Thirty unseen emails is also a small
sample, so 96.7% is a rough indication, not a guarantee.

**Q11. What is the difference between unit, integration and system testing?**
Unit: one function in isolation. Integration: parts working together (API calling analyzer, model and database). System:
the whole app as a user would use it (browser test).

**Q12. How do you manage integration across five people?**
Agreed interfaces (listed in OWNERSHIP.md), a shared Git repository where each member commits only their own files,
and `pytest` as the gatekeeper: nothing is merged if tests fail.

**Q13. What is regression testing?**
Re-running tests after a change to make sure nothing that used to work has broken. The `[object ...]` check is a
regression test for the bug we found.

**Q14. What would you add to testing next?**
Code-coverage measurement, a larger unseen set from a real dataset, load testing for the rate limiter, and automatic
tests in GitHub Actions on every push.

---

# Part C: Cross-questions that can be asked to anyone

**"Your accuracy is 100%. Why should I believe your project works?"**
We do not rely on that number. It comes from synthetic data and is labelled as such. The honest evidence is 96.7% on
30 hand-written unseen emails, with the one miss explained, plus a plan to train on a real dataset.

**"Did you just use ready-made AI?"**
No. We built the text pipeline, trained and compared two classifiers with scikit-learn, wrote our own rule engine,
combined them with our own scoring, and built the server and interface ourselves. The libraries provide the algorithms.

**"What happens if I paste a very long email, or something that is not an email?"**
More than 20,000 characters, or fewer than 15, is rejected with a clear message. Any other text is analysed;
non-email text will simply score low.

**"Is my data safe?"**
Everything stays on the local machine in an SQLite file. Nothing is sent to another service. History can be deleted
from the History page. The app has no login, so anyone with access to the machine can see the history.

**"Why should a company use this and not Gmail's filter?"**
We are not replacing mail filters. Our value is the explanation and the teaching: showing the user exactly why
something is suspicious.

**"Can it detect AI-written phishing?"**
It looks at wording patterns and links, not at who wrote it. Well-written phishing with a clean link is harder for us,
and we list this as a limitation.

**"Show me one thing that is wrong or could fail in your system."**
Pick something true and say it plainly, for example the missed disconnection scam, the synthetic training data, or
over-confident Naive Bayes probabilities. Examiners respect honest limits.
