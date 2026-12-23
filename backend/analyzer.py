"""Combine the ML model (Member 1) with the rule-based indicators (Member 4).

Owner: Member 2 (Backend Developer)

Final risk score (0-100) = 70% model probability + 30% rule score.
Verdict  = "phishing" if risk score >= 50, otherwise "legitimate".
"""
import re

from security import indicators

from . import config

FRIENDLY = {"urltoken": "[link]", "moneytoken": "[amount]", "emailtoken": "[email]", "numtoken": "[number]", "exclaim": "!"}
GENERAL_ADVICE = {
    "phishing": [
        "Do not click any links or open attachments in this email.",
        "Do not reply, and never share passwords, OTPs or card details.",
        "Report it as phishing in your email app, then delete it.",
        "If you already clicked or replied, change your passwords and call your bank using the number on your card.",
    ],
    "legitimate": [
        "No strong phishing signs were found, but no tool is perfect.",
        "If the email asks for money, a login or personal details, confirm through the official website or app, not through its links.",
    ],
}


def risk_level(score):
    for threshold, name in config.LEVELS:
        if score >= threshold:
            return name
    return "low"


def _friendly(term):
    return " ".join(FRIENDLY.get(w, w) for w in term.split())


def _locatable(term):
    return not any(w in FRIENDLY for w in term.split())


def _model_spans(text, terms):
    spans = []
    for t in terms:
        if t["weight"] < 0.25 or not _locatable(t["term"]):
            continue
        pattern = r"\b" + r"[^a-z0-9]+".join(re.escape(w) for w in t["term"].split()) + r"\b"
        for m in list(re.finditer(pattern, text, re.I))[:3]:
            spans.append((m.start(), m.end(), "Word the model links to phishing"))
    return spans


def _segments(text, rule_findings, model_spans):
    """Split the email into pieces, marking which pieces are flagged and why."""
    candidates = []
    for f in rule_findings:
        for m in f["matches"]:
            candidates.append((m["start"], m["end"], f["name"], 0))
    candidates += [(s, e, why, 1) for s, e, why in model_spans]
    candidates.sort(key=lambda c: (c[0], c[3], -(c[1] - c[0])))
    chosen, last_end = [], 0
    for s, e, why, kind in candidates:
        if s >= last_end and e > s:
            chosen.append((s, e, why, kind))
            last_end = e
    segments, pos = [], 0
    for s, e, why, kind in chosen:
        if s > pos:
            segments.append({"text": text[pos:s], "flag": None, "reason": None})
        segments.append({"text": text[s:e], "flag": "rule" if kind == 0 else "model", "reason": why})
        pos = e
    if pos < len(text):
        segments.append({"text": text[pos:], "flag": None, "reason": None})
    return segments


def analyze_email(text, model):
    ml = model.predict(text)
    scan = indicators.scan(text)
    p, rules = ml["probability"], scan["rule_score"]

    score = round(100 * (config.WEIGHT_MODEL * p + config.WEIGHT_RULES * rules))
    verdict = "phishing" if score >= config.PHISHING_THRESHOLD else "legitimate"
    findings = scan["findings"]

    model_spans = _model_spans(text, ml["terms_phishing"]) if p >= 0.5 else []
    n = len(findings)
    if verdict == "phishing":
        summary = (f"This email shows {n} warning sign{'s' if n != 1 else ''} and the model rates it "
                   f"{round(p * 100)}% likely to be phishing.")
    else:
        summary = (f"No strong phishing signals. The model rates it {round(p * 100)}% likely to be phishing"
                   + (f", with {n} minor warning sign{'s' if n != 1 else ''} to be aware of." if n else "."))

    advice = list(GENERAL_ADVICE[verdict])
    for f in findings[:4]:
        if f["tip"] not in advice:
            advice.append(f["tip"])

    return {
        "verdict": verdict,
        "label": "Likely phishing" if verdict == "phishing" else "Looks legitimate",
        "summary": summary,
        "risk_score": score,
        "risk_level": risk_level(score),
        "ml_probability": round(p, 4),
        "rule_score": rules,
        "model_name": model.name,
        "indicators": [{k: f[k] for k in ("id", "name", "severity", "weight", "explanation", "tip")}
                       | {"matches": [m["text"] for m in f["matches"]]} for f in findings],
        "urls": scan["urls"],
        "top_terms": {
            "phishing": [{"term": _friendly(t["term"]), "weight": t["weight"]} for t in ml["terms_phishing"]],
            "legitimate": [{"term": _friendly(t["term"]), "weight": t["weight"]} for t in ml["terms_legitimate"]],
        },
        "segments": _segments(text, findings, model_spans),
        "advice": advice,
        "word_count": len(text.split()),
    }
