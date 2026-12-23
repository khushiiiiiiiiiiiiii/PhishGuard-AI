"""Input validation for every value that comes from the browser.

Owner: Member 4 (Cybersecurity Analyst)

Rule of thumb: never trust input. Check type, size and content before it
reaches the model or the database.
"""
import re

MIN_LENGTH = 15
MAX_LENGTH = 20_000
# Control characters except tab (\t), newline (\n) and carriage return (\r)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
VERDICTS = {"phishing", "legitimate"}


class ValidationError(ValueError):
    """Raised when user input is rejected. The message is safe to show to the user."""


def validate_email_text(value):
    if not isinstance(value, str):
        raise ValidationError("Email text must be sent as a string.")
    cleaned = CONTROL_RE.sub("", value).strip()
    if len(cleaned) < MIN_LENGTH:
        raise ValidationError(f"Paste at least {MIN_LENGTH} characters of email text.")
    if len(cleaned) > MAX_LENGTH:
        raise ValidationError(f"The email is too long. The limit is {MAX_LENGTH:,} characters.")
    return cleaned


def _int_arg(args, name, default, low, high):
    raw = args.get(name)
    if raw in (None, ""):
        return default
    try:
        number = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"'{name}' must be a whole number.")
    return max(low, min(high, number))


def parse_history_args(args):
    """Return (limit, offset, verdict) from request.args, clamped to safe ranges."""
    limit = _int_arg(args, "limit", 20, 1, 100)
    offset = _int_arg(args, "offset", 0, 0, 1_000_000)
    verdict = args.get("verdict") or None
    if verdict is not None and verdict not in VERDICTS:
        raise ValidationError("'verdict' must be 'phishing' or 'legitimate'.")
    return limit, offset, verdict


def parse_tz_offset(args):
    """Browser timezone offset in minutes (JavaScript getTimezoneOffset)."""
    return _int_arg(args, "tz", 0, -840, 840)
