"""Tests for the ML module and the end-to-end prediction quality.

Owner: Member 5 (QA, Testing & Integration Lead)
(These test Member 1's module, written independently by the tester.)
"""
import json
from pathlib import Path

import pytest

from backend.analyzer import analyze_email
from ml_model.preprocess import clean_text

from .conftest import LEGIT_EMAIL, PHISHING_EMAIL

SAMPLES = json.loads((Path(__file__).parent / "unseen_samples.json").read_text(encoding="utf-8"))


def test_clean_text_replaces_urls_money_and_numbers():
    out = clean_text("Pay ₹500 now at http://evil.xyz/login or call 12345!")
    assert "urltoken" in out and "moneytoken" in out and "numtoken" in out and "exclaim" in out
    assert "evil" not in out and "500" not in out


def test_clean_text_handles_bad_input():
    assert clean_text(None) == ""
    assert clean_text("") == ""


def test_clean_text_does_not_treat_users_as_money():
    # regression: "users 5" must not be read as "rs 5"
    assert "moneytoken" not in clean_text("We have 5 users and rs.x")


def test_probability_is_between_0_and_1(model):
    for text in (PHISHING_EMAIL, LEGIT_EMAIL, "hello world this is a test"):
        p = model.predict(text)["probability"]
        assert 0.0 <= p <= 1.0


def test_model_separates_obvious_examples(model):
    assert model.predict(PHISHING_EMAIL)["probability"] > 0.9
    assert model.predict(LEGIT_EMAIL)["probability"] < 0.2


def test_model_returns_explanation_terms(model):
    out = model.predict(PHISHING_EMAIL)
    assert out["terms_phishing"], "expected words pushing toward phishing"
    assert all(0 <= t["weight"] <= 1 for t in out["terms_phishing"])


def test_pipeline_accuracy_on_unseen_hand_written_emails(model):
    """The honest check: emails written by hand, never used for training."""
    wrong = []
    for s in SAMPLES:
        verdict = analyze_email(s["text"], model)["verdict"]
        if (verdict == "phishing") != bool(s["label"]):
            wrong.append(s["note"])
    accuracy = 1 - len(wrong) / len(SAMPLES)
    print(f"\nUnseen accuracy: {accuracy:.1%}  ({len(SAMPLES) - len(wrong)}/{len(SAMPLES)}). Wrong: {wrong}")
    assert accuracy >= 0.80, f"accuracy {accuracy:.1%} is below the 80% target; wrong: {wrong}"


def test_no_false_alarm_on_legitimate_unseen_emails(model):
    false_alarms = [s["note"] for s in SAMPLES if s["label"] == 0 and analyze_email(s["text"], model)["verdict"] == "phishing"]
    assert len(false_alarms) <= 1, f"too many false alarms: {false_alarms}"


@pytest.mark.parametrize("score,level", [(0, "low"), (24, "low"), (25, "moderate"), (49, "moderate"), (50, "high"), (74, "high"), (75, "critical"), (100, "critical")])
def test_risk_level_boundaries(score, level):
    from backend.analyzer import risk_level
    assert risk_level(score) == level
