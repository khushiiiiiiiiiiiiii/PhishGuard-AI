"""Security and input-validation tests.

Owner: Member 5 (QA, Testing & Integration Lead)
"""
import pytest

from backend.app import create_app
from security.rate_limit import RateLimiter
from security.validators import MAX_LENGTH, ValidationError, parse_history_args, validate_email_text

from .conftest import PHISHING_EMAIL


# ------------------------------------------------------------- validators
def test_validator_accepts_normal_text_and_strips_whitespace():
    assert validate_email_text("   Hello this is a normal email.   ") == "Hello this is a normal email."


@pytest.mark.parametrize("bad", [None, 123, ["a"], {"a": 1}, True])
def test_validator_rejects_non_strings(bad):
    with pytest.raises(ValidationError):
        validate_email_text(bad)


@pytest.mark.parametrize("bad", ["", "   ", "short", "\n\n\n\n"])
def test_validator_rejects_empty_or_too_short(bad):
    with pytest.raises(ValidationError):
        validate_email_text(bad)


def test_validator_rejects_too_long():
    with pytest.raises(ValidationError):
        validate_email_text("a" * (MAX_LENGTH + 1))


def test_validator_removes_null_bytes_and_control_characters():
    cleaned = validate_email_text("Hello\x00 world\x07 this is long enough\ttext\nline2")
    assert "\x00" not in cleaned and "\x07" not in cleaned and "\t" in cleaned and "\n" in cleaned


def test_history_args_are_clamped():
    assert parse_history_args({"limit": "9999"})[0] == 100
    assert parse_history_args({"limit": "-5"})[0] == 1
    assert parse_history_args({"offset": "-5"})[1] == 0
    with pytest.raises(ValidationError):
        parse_history_args({"limit": "abc"})
    with pytest.raises(ValidationError):
        parse_history_args({"verdict": "maybe"})


# --------------------------------------------------------------- API abuse
def test_rejects_missing_or_wrong_body(client):
    assert client.post("/api/analyze").status_code == 400
    assert client.post("/api/analyze", data="not json", content_type="application/json").status_code == 400
    assert client.post("/api/analyze", json=["a list"]).status_code == 400
    assert client.post("/api/analyze", json={}).status_code == 400
    assert client.post("/api/analyze", json={"text": 12345}).status_code == 400
    assert client.post("/api/analyze", json={"text": "tiny"}).status_code == 400


def test_error_responses_are_json_and_do_not_leak_internals(client):
    r = client.post("/api/analyze", json={"text": "tiny"})
    assert r.is_json and "Traceback" not in r.get_data(as_text=True)
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and r.is_json
    r = client.get("/api/analyze")
    assert r.status_code == 405 and r.is_json


def test_oversized_request_is_rejected(client):
    r = client.post("/api/analyze", json={"text": "a" * 400_000})
    assert r.status_code == 413


def test_sql_injection_text_is_stored_as_plain_text_and_tables_survive(client):
    payload = "Hello'); DROP TABLE analyses;-- please verify your account password now at http://x.top"
    assert client.post("/api/analyze", json={"text": payload}).status_code == 201
    assert client.get("/api/history").get_json()["total"] == 1
    assert client.get("/api/history?verdict=phishing' OR '1'='1").status_code == 400
    assert client.get("/api/history/1%20OR%201=1").status_code == 404


def test_non_integer_ids_are_not_routed(client):
    for path in ("/api/history/abc", "/api/history/1;DROP", "/result/abc"):
        assert client.get(path).status_code == 404


def test_xss_payload_is_returned_as_json_data_not_html(client):
    payload = '<script>alert("xss")</script> Dear Customer, verify your password at http://evil.top/login <img src=x onerror=alert(1)>'
    created = client.post("/api/analyze", json={"text": payload})
    assert created.status_code == 201 and created.mimetype == "application/json"
    # The server-rendered page for that result must not contain the raw payload.
    page = client.get(f"/result/{created.get_json()['id']}")
    assert b"<script>alert" not in page.data and b"onerror=alert" not in page.data
    history_page = client.get("/history")
    assert b"<script>alert" not in history_page.data


def test_security_headers_on_pages_and_api(client):
    for path in ("/", "/api/health"):
        h = client.get(path).headers
        assert "default-src 'self'" in h["Content-Security-Policy"]
        assert "script-src 'self'" in h["Content-Security-Policy"] and "unsafe-inline" not in h["Content-Security-Policy"]
        assert h["X-Content-Type-Options"] == "nosniff"
        assert h["X-Frame-Options"] == "DENY"
        assert h["Referrer-Policy"] == "no-referrer"
    assert client.get("/api/health").headers["Cache-Control"] == "no-store"


def test_pages_use_no_inline_scripts_or_styles(client):
    """The CSP blocks inline code, so templates must not rely on it."""
    for path in ("/", "/analyze", "/dashboard", "/history", "/awareness"):
        html = client.get(path).get_data(as_text=True).lower()
        assert "<style" not in html and " style=" not in html and "onclick=" not in html, path
        assert html.count("<script") == html.count("<script src="), path


def test_rate_limit_returns_429_with_retry_after(tmp_path):
    app = create_app({"TESTING": True, "DB_PATH": str(tmp_path / "rl.db"), "RATE_LIMIT_MAX": 3, "RATE_LIMIT_WINDOW": 60})
    c = app.test_client()
    codes = [c.post("/api/analyze", json={"text": PHISHING_EMAIL}).status_code for _ in range(5)]
    assert codes == [201, 201, 201, 429, 429]
    blocked = c.post("/api/analyze", json={"text": PHISHING_EMAIL})
    assert int(blocked.headers["Retry-After"]) >= 1 and blocked.is_json


def test_rate_limiter_unit_window_resets(monkeypatch):
    import security.rate_limit as rl
    now = [1000.0]
    monkeypatch.setattr(rl.time, "monotonic", lambda: now[0])
    limiter = RateLimiter(max_requests=2, window_seconds=10)
    assert limiter.check("a")[0] and limiter.check("a")[0] and not limiter.check("a")[0]
    assert limiter.check("b")[0]               # other clients unaffected
    now[0] += 11
    assert limiter.check("a")[0]               # window slid past the old hits
