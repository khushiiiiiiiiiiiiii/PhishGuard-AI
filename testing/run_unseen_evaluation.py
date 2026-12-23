"""Evaluate the FULL pipeline on hand-written emails the model never trained on.

Owner: Member 5 (QA, Testing & Integration Lead)

Why this matters: the training data is synthetic, so its test score is
optimistic. These 30 emails were written by hand in different wording, so the
result here is a more honest (though small) estimate of real-world behaviour.

Usage:  python -m testing.run_unseen_evaluation
Output: testing/reports/unseen_evaluation.json and .md  (attach to your report)
"""
import json
from datetime import datetime
from pathlib import Path

from backend.analyzer import analyze_email
from ml_model.predict import load_model

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "unseen_samples.json"
REPORT_DIR = HERE / "reports"


def evaluate():
    model = load_model()
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    rows = []
    for s in samples:
        r = analyze_email(s["text"], model)
        predicted = 1 if r["verdict"] == "phishing" else 0
        rows.append({
            "expected": s["label"], "predicted": predicted, "correct": predicted == s["label"],
            "risk_score": r["risk_score"], "ml_probability": r["ml_probability"], "rule_score": r["rule_score"],
            "note": s["note"], "preview": s["text"][:70].replace("\n", " "),
        })
    tp = sum(1 for r in rows if r["expected"] == 1 and r["predicted"] == 1)
    tn = sum(1 for r in rows if r["expected"] == 0 and r["predicted"] == 0)
    fp = sum(1 for r in rows if r["expected"] == 0 and r["predicted"] == 1)
    fn = sum(1 for r in rows if r["expected"] == 1 and r["predicted"] == 0)
    total = len(rows)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    summary = {
        "model": model.name, "samples": total, "accuracy": round((tp + tn) / total, 3),
        "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }
    return summary, rows


def write_reports(summary, rows):
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "unseen_evaluation.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")
    cm = summary["confusion_matrix"]
    lines = [
        "# Unseen-email evaluation", "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M}. Model: **{summary['model']}**. "
        f"{summary['samples']} hand-written emails that were not used for training.", "",
        f"| Accuracy | Precision | Recall | F1 |", "|---|---|---|---|",
        f"| {summary['accuracy']} | {summary['precision']} | {summary['recall']} | {summary['f1']} |", "",
        "| | Predicted legitimate | Predicted phishing |", "|---|---|---|",
        f"| **Actually legitimate** | {cm['tn']} | {cm['fp']} (false alarms) |",
        f"| **Actually phishing** | {cm['fn']} (missed) | {cm['tp']} |", "",
        "## Every email", "", "| Result | Expected | Risk | Model | Rules | Note |", "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {'OK' if r['correct'] else '**WRONG**'} | {'phishing' if r['expected'] else 'legitimate'} | "
                     f"{r['risk_score']} | {r['ml_probability']:.2f} | {r['rule_score']:.2f} | {r['note']} |")
    (REPORT_DIR / "unseen_evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    summary, rows = evaluate()
    write_reports(summary, rows)
    print(json.dumps(summary, indent=2))
    for r in rows:
        if not r["correct"]:
            print("WRONG:", r["note"], "| expected", r["expected"], "| risk", r["risk_score"], "| p", r["ml_probability"], "| rules", r["rule_score"])
