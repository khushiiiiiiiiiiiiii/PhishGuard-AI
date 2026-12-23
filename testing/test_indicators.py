"""Tests for the rule-based phishing indicators.

Owner: Member 5 (QA, Testing & Integration Lead)
"""
import pytest

from security import indicators


def ids(text):
    return {f["id"] for f in indicators.scan(text)["findings"]}


def test_clean_email_has_no_findings():
    result = indicators.scan("Hi team, the sprint review is on Friday at 3 PM in Room 204. See you there.")
    assert result["findings"] == [] and result["rule_score"] == 0.0


@pytest.mark.parametrize("text,expected", [
    ("Act now! Your account expires today.", "urgency"),
    ("Your account has been suspended due to unusual activity.", "threat"),
    ("Congratulations! You have won a lottery.", "prize"),
    ("A processing fee of ₹499 must be paid.", "payment_request"),
    ("Please buy 5 gift cards and send me the codes.", "gift_cards"),
    ("Please confirm your password and OTP to continue.", "credentials"),
    ("Dear Customer, welcome to our service.", "generic_greeting"),
    ("Open the attachment and enable macros to view it.", "attachment_lure"),
    ("Please keep this confidential and do not tell anyone.", "secrecy"),
    ("Your PC is infected with a virus, call our technician.", "tech_support"),
    ("Work from home and earn ₹3000 daily.", "job_scam"),
    ("Hello\u200b there \u200bfriend this is a normal looking line", "hidden_chars"),
    ("WIN NOW!!! THIS IS A VERY IMPORTANT OFFER FOR YOU TODAY", "shouting"),
])
def test_text_rules_fire(text, expected):
    assert expected in ids(text)


@pytest.mark.parametrize("text", [
    "Do not share this OTP with anyone.",
    "Bank staff will never ask you to share your password.",
    "We will never ask you to confirm your PIN by email.",
])
def test_safety_warnings_are_not_treated_as_credential_requests(text):
    assert "credentials" not in ids(text)


@pytest.mark.parametrize("url,flag", [
    ("http://192.168.44.12/login", "ip_host"),
    ("https://bit.ly/3xYzHd1", "shortener"),
    ("https://secure-login.xyz/verify", "bad_tld"),
    ("https://paypa1-secure.com/confirm", "brand_spoof"),
    ("https://hdfcbank-update.top/login", "brand_spoof"),
    ("https://sbi-secure-verify.xyz/login", "brand_spoof"),
    ("https://xn--pypal-4ve.com/login", "punycode"),
    ("https://a.b.c.d.example.com/x", "deep_subdomain"),
    ("https://my-secure-bank-login.com/x", "hyphens"),
    ("https://google.com@evil.example/login", "at_sign"),
    ("http://example.com/page", "insecure"),
])
def test_suspicious_urls_are_flagged(url, flag):
    assert flag in indicators.analyze_url(url)["flags"]


@pytest.mark.parametrize("url", [
    "https://www.paypal.com/signin", "https://www.amazon.in/gp/your-account", "https://github.com/team/repo",
    "https://zoom.us/j/9876543210", "https://accounts.google.com/signin", "https://www.sbi.co.in/web/personal-banking",
    "https://pineapple-recipes.com/cake",
])
def test_legitimate_urls_are_not_flagged_as_spoofs(url):
    flags = indicators.analyze_url(url)["flags"]
    assert "brand_spoof" not in flags and "ip_host" not in flags


def test_sender_display_name_mismatch():
    text = 'From: "SBI Customer Care" <alert@random-mail-service.xyz>\n\nHello'
    assert "sender_mismatch" in ids(text)
    ok = 'From: "SBI Alerts" <alerts@sbi.co.in>\n\nHello'
    assert "sender_mismatch" not in ids(ok)


def test_rule_score_combines_like_noisy_or():
    result = indicators.scan("Act now! Your account has been suspended.")
    weights = [f["weight"] for f in result["findings"]]
    expected = 1.0
    for w in weights:
        expected *= 1 - w
    assert result["rule_score"] == pytest.approx(1 - expected, abs=0.001)
    assert 0 < result["rule_score"] < 1


def test_every_match_points_inside_the_text():
    text = "Dear Customer, act now: your account is suspended. Verify at http://paypa1-login.top/x"
    for f in indicators.scan(text)["findings"]:
        for m in f["matches"]:
            assert text[m["start"]:m["end"]][:80] == m["text"]
