"""Text cleaning used before the text is turned into numbers (TF-IDF).

Owner: Member 1 (Machine Learning Developer)

The idea: the model should learn from *patterns* ("click <link>", "verify your
<money>") and not memorise one specific URL, amount or phone number. So we
replace those with generic tokens.
"""
import re

URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Currency symbol followed by a number, or rs/inr/usd followed by a number.
MONEY_RE = re.compile(
    r"(?:[₹$€£]\s?\d[\d,]*(?:\.\d+)?)|(?<![a-z])(?:rs\.?|inr|usd)\s?\d[\d,]*(?:\.\d+)?",
    re.I,
)
NUM_RE = re.compile(r"\b\d+\b")
ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u2060\ufeff]")
NON_WORD_RE = re.compile(r"[^a-z\s]")
SPACES_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Return a normalised version of an email for the model."""
    if not isinstance(text, str):
        return ""
    t = ZERO_WIDTH_RE.sub("", text).lower()
    t = URL_RE.sub(" urltoken ", t)
    t = EMAIL_RE.sub(" emailtoken ", t)
    t = MONEY_RE.sub(" moneytoken ", t)
    t = NUM_RE.sub(" numtoken ", t)
    t = t.replace("!", " exclaim ")
    t = NON_WORD_RE.sub(" ", t)
    return SPACES_RE.sub(" ", t).strip()
