"""Shared test fixtures.

Owner: Member 5 (QA, Testing & Integration Lead)
Every test uses a throw-away database, so your real history is never touched.
"""
import pytest

from backend.app import create_app
from ml_model.predict import load_model

PHISHING_EMAIL = (
    'From: "SBI Customer Care" <alert@sbi-secure-verify.xyz>\nSubject: Account suspended\n\n'
    "Dear Customer, your account has been temporarily suspended. Verify within 24 hours or it will be "
    "permanently closed. Confirm your password and OTP at http://sbi-secure-verify.xyz/login"
)
LEGIT_EMAIL = (
    "Hi all, quick reminder that the DBMS lab viva is on Thursday at 10 AM in Lab 2. "
    "Please carry your records. Prof. Mehta"
)


@pytest.fixture(scope="session")
def model():
    return load_model()


@pytest.fixture()
def app(tmp_path):
    return create_app({"TESTING": True, "DB_PATH": str(tmp_path / "test.db"), "RATE_LIMIT_MAX": 1000})


@pytest.fixture()
def client(app):
    return app.test_client()
