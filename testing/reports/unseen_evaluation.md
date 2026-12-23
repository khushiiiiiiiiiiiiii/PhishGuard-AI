# Unseen-email evaluation

Generated 2026-12-23 21:39. Model: **Logistic Regression**. 30 hand-written emails that were not used for training.

| Accuracy | Precision | Recall | F1 |
|---|---|---|---|
| 0.867 | 0.923 | 0.8 | 0.857 |

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| **Actually legitimate** | 14 | 1 (false alarms) |
| **Actually phishing** | 3 (missed) | 12 |

## Every email

| Result | Expected | Risk | Model | Rules | Note |
|---|---|---|---|---|---|
| **WRONG** | phishing | 48 | 0.36 | 0.75 | billing-update lure with look-alike link |
| OK | phishing | 71 | 0.68 | 0.78 | bank PAN update with shortened link |
| OK | phishing | 88 | 0.89 | 0.86 | fake Microsoft sign-in alert |
| OK | phishing | 89 | 0.99 | 0.66 | free-phone survey scam |
| OK | phishing | 50 | 0.50 | 0.48 | boss gift-card fraud, no link |
| OK | phishing | 53 | 0.49 | 0.61 | customs-fee parcel scam |
| **WRONG** | phishing | 30 | 0.28 | 0.36 | utility disconnection scam, no link |
| OK | phishing | 73 | 0.74 | 0.72 | scholarship credential harvest |
| **WRONG** | phishing | 47 | 0.45 | 0.50 | subtle shared-file lure |
| OK | phishing | 91 | 0.95 | 0.82 | PayPal card verification, digit-swap domain |
| OK | phishing | 78 | 0.88 | 0.55 | advance-fee inheritance scam |
| OK | phishing | 77 | 0.88 | 0.51 | job scam with deposit |
| OK | phishing | 78 | 0.84 | 0.65 | mailbox-full with IP-address link |
| OK | phishing | 83 | 0.87 | 0.73 | tax refund card harvest |
| OK | phishing | 53 | 0.42 | 0.78 | social-media appeal lure |
| OK | legitimate | 11 | 0.16 | 0.00 | lab viva reminder |
| OK | legitimate | 24 | 0.35 | 0.00 | genuine OTP message |
| OK | legitimate | 47 | 0.68 | 0.00 | order shipped with official link |
| OK | legitimate | 34 | 0.48 | 0.00 | friend lunch plan |
| OK | legitimate | 1 | 0.01 | 0.00 | meeting notes |
| **WRONG** | legitimate | 58 | 0.83 | 0.00 | genuine new-login alert |
| OK | legitimate | 33 | 0.39 | 0.18 | urgent room change |
| OK | legitimate | 37 | 0.52 | 0.00 | internship application received |
| OK | legitimate | 12 | 0.17 | 0.00 | dev staging notice with GitHub link |
| OK | legitimate | 21 | 0.29 | 0.00 | genuine electricity bill notice |
| OK | legitimate | 16 | 0.23 | 0.00 | course completion certificate |
| OK | legitimate | 19 | 0.27 | 0.00 | newsletter |
| OK | legitimate | 15 | 0.22 | 0.00 | library due-date reminder |
| OK | legitimate | 24 | 0.34 | 0.00 | family message |
| OK | legitimate | 20 | 0.28 | 0.00 | Zoom invite |
