"""Train and compare two classifiers, then save the better one.

Owner: Member 1 (Machine Learning Developer)

Pipeline : raw email text -> clean_text -> TF-IDF (1-2 word n-grams) -> classifier
Models   : Multinomial Naive Bayes  vs  Logistic Regression
Selection: highest mean F1 in 5-fold cross-validation on the TRAINING split.
Reporting: accuracy / precision / recall / F1 / confusion matrix on a held-out
           20% TEST split that the model never saw during training.

Usage:
    python -m ml_model.train
    python -m ml_model.train --dataset path/to/real_dataset.csv --text-col "Email Text" --label-col "Email Type"
"""
import argparse
import json
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from .paths import ARTIFACT_DIR, DATASET_PATH, METRICS_PATH, MODEL_PATH
from .preprocess import clean_text

RANDOM_STATE = 42
TEXT_CANDIDATES = ["text", "email text", "email_text", "body", "message", "content", "email"]
LABEL_CANDIDATES = ["label", "email type", "class", "category", "target", "spam"]
POSITIVE = {"1", "phishing", "phishing email", "phish", "spam", "malicious", "true", "yes"}
NEGATIVE = {"0", "legitimate", "legit", "safe email", "safe", "ham", "benign", "false", "no", "not spam"}


def _find_column(columns, explicit, candidates, what):
    lowered = {c.lower().strip(): c for c in columns}
    if explicit:
        if explicit not in columns:
            sys.exit(f"Column '{explicit}' not found. Available columns: {list(columns)}")
        return explicit
    for cand in candidates:
        if cand in lowered:
            return lowered[cand]
    sys.exit(f"Could not detect the {what} column. Use --text-col / --label-col. Available: {list(columns)}")


def load_dataset(path, text_col=None, label_col=None):
    """Load a CSV and return a DataFrame with columns text (str) and label (0/1)."""
    df = pd.read_csv(path)
    tcol = _find_column(df.columns, text_col, TEXT_CANDIDATES, "text")
    lcol = _find_column(df.columns, label_col, LABEL_CANDIDATES, "label")

    def to_label(value):
        v = str(value).strip().lower()
        if v in POSITIVE:
            return 1
        if v in NEGATIVE:
            return 0
        return None

    out = pd.DataFrame({"text": df[tcol].astype(str), "label": df[lcol].map(to_label)})
    before = len(out)
    out = out.dropna(subset=["label"])
    out = out[out["text"].str.strip().str.len() > 10].drop_duplicates(subset="text")
    out["label"] = out["label"].astype(int)
    if len(out) < before:
        print(f"Dropped {before - len(out)} rows (unknown label, too short or duplicate).")
    return out.reset_index(drop=True)


def build_pipelines():
    def vec():
        return TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    return {
        "Naive Bayes": Pipeline([("tfidf", vec()), ("clf", MultinomialNB(alpha=0.1))]),
        "Logistic Regression": Pipeline([("tfidf", vec()), ("clf", LogisticRegression(C=5.0, max_iter=1000, random_state=RANDOM_STATE))]),
    }


def feature_weights(pipeline):
    """Per-feature weight pointing toward 'phishing' (positive) or 'legitimate' (negative)."""
    clf = pipeline.named_steps["clf"]
    if hasattr(clf, "coef_"):
        return clf.coef_[0]
    return clf.feature_log_prob_[1] - clf.feature_log_prob_[0]


def evaluate(pipeline, X_test, y_test):
    pred = pipeline.predict(X_test)
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "precision": round(float(precision_score(y_test, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, pred, zero_division=0)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def main(dataset=None, text_col=None, label_col=None):
    dataset = dataset or DATASET_PATH
    if not dataset.exists():
        print("No dataset found - generating the synthetic demo dataset first.")
        from .generate_dataset import main as generate
        generate()
    is_demo = dataset == DATASET_PATH and "category" in pd.read_csv(dataset, nrows=1).columns

    df = load_dataset(dataset, text_col, label_col)
    print(f"Loaded {len(df)} emails  (phishing: {int(df.label.sum())}, legitimate: {int((df.label == 0).sum())})")

    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.2, stratify=df["label"], random_state=RANDOM_STATE)

    results, fitted = {}, {}
    for name, pipe in build_pipelines().items():
        cv = cross_val_score(pipe, X_train, y_train, cv=5, scoring="f1")
        pipe.fit(X_train, y_train)
        metrics = evaluate(pipe, X_test, y_test)
        metrics["cv_f1_mean"] = round(float(cv.mean()), 4)
        metrics["cv_f1_std"] = round(float(cv.std()), 4)
        results[name], fitted[name] = metrics, pipe
        print(f"{name:20s} test acc={metrics['accuracy']:.3f}  P={metrics['precision']:.3f}  "
              f"R={metrics['recall']:.3f}  F1={metrics['f1']:.3f}  CV-F1={metrics['cv_f1_mean']:.3f}")

    best = max(results, key=lambda n: results[n]["cv_f1_mean"])
    pipe = fitted[best]
    print(f"Selected model (best cross-validated F1): {best}")

    names = pipe.named_steps["tfidf"].get_feature_names_out()
    w = feature_weights(pipe)
    order = np.argsort(w)
    top_phish = [{"term": str(names[i]), "weight": round(float(w[i]), 3)} for i in order[::-1][:15]]
    top_legit = [{"term": str(names[i]), "weight": round(float(w[i]), 3)} for i in order[:15]]

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipe, "name": best}, MODEL_PATH)
    report = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "selected_model": best,
        "selection_rule": "highest mean F1 in 5-fold cross-validation on the training split",
        "dataset": {
            "path": str(dataset.name), "rows": int(len(df)),
            "phishing": int(df.label.sum()), "legitimate": int((df.label == 0).sum()),
            "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
            "synthetic": bool(is_demo),
            "note": ("Synthetic template-based demo data - scores are optimistic. Replace with a real dataset for the final report."
                     if is_demo else "Custom dataset supplied by the team."),
        },
        "models": results,
        "top_terms": {"phishing": top_phish, "legitimate": top_legit},
    }
    METRICS_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved model   -> {MODEL_PATH}\nSaved metrics -> {METRICS_PATH}")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", type=lambda p: __import__("pathlib").Path(p), default=None)
    ap.add_argument("--text-col")
    ap.add_argument("--label-col")
    a = ap.parse_args()
    main(a.dataset, a.text_col, a.label_col)
