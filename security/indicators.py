"""Rule-based phishing indicators (the explainable half of PhishGuard AI).

Owner: Member 4 (Cybersecurity Analyst)

The ML model gives a probability. These rules look for specific, human-readable
warning signs and say WHY an email looks suspicious. Each rule has a weight
(how strong a warning sign it is). Triggered weights are combined with a
"noisy-OR":

    rule_score = 1 - (1 - w1) * (1 - w2) * ... * (1 - wn)

so one strong sign gives a high score, many weak signs add up, and the score
never exceeds 1.0.
"""
import math
import re
from urllib.parse import urlparse

URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.I)
IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rebrand.ly", "shorturl.at", "ow.ly", "tiny.cc", "rb.gy"}
SUSPICIOUS_TLDS = {"xyz", "top", "click", "tk", "ml", "ga", "cf", "gq", "work", "support", "loan", "icu", "buzz", "rest", "cam", "cc", "online", "site", "info"}
# keyword -> official domains. Used to catch look-alike domains.
BRANDS = {
    "paypal": ("paypal.com",), "amazon": ("amazon.com", "amazon.in"), "google": ("google.com", "gmail.com", "googlemail.com"),
    "microsoft": ("microsoft.com", "outlook.com", "office.com", "live.com"), "apple": ("apple.com", "icloud.com"),
    "netflix": ("netflix.com",), "hdfc": ("hdfcbank.com",), "hdfcbank": ("hdfcbank.com",), "icici": ("icicibank.com",),
    "icicibank": ("icicibank.com",), "sbi": ("sbi.co.in", "onlinesbi.sbi", "sbi.bank.in"), "onlinesbi": ("onlinesbi.sbi", "sbi.co.in"),
    "axis": ("axisbank.com",), "axisbank": ("axisbank.com",), "paytm": ("paytm.com",), "phonepe": ("phonepe.com",),
    "facebook": ("facebook.com", "fb.com"), "instagram": ("instagram.com",), "flipkart": ("flipkart.com",),
    "whatsapp": ("whatsapp.com",), "airtel": ("airtel.in", "airtel.com"), "jio": ("jio.com",),
}
LOOKALIKE_DIGITS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a"})

# ---------------------------------------------------------------- text rules
RULES = [
    dict(id="urgency", name="Urgent or time-pressure language", weight=0.18,
         pattern=r"\b(?:urgent(?:ly)?|immediately|right away|act now|asap|as soon as you see this|within \d+ ?(?:hours?|hrs?|minutes?|mins?)|expires? (?:today|soon|tonight)|final (?:notice|warning|reminder)|last warning|time[- ]sensitive|valid for \d+ hours? only|today only|ends in \d+ hours?)\b",
         explanation="Scammers rush you so you act before you think.",
         tip="Slow down. Real organisations rarely demand action within hours."),
    dict(id="threat", name="Threat of account loss or penalty", weight=0.22,
         pattern=r"\b(?:suspended|suspension|blocked|frozen|deactivated|terminated|disconnected|permanently (?:closed|closure|deleted|disabled)|legal action|arrest(?:ed)?|penalty|account (?:will be|has been) (?:closed|locked|limited)|limited access|locked out|will be deleted|barred)\b",
         explanation="The message threatens to take something away to push you into acting.",
         tip="Check your account by typing the official website address yourself, not through this email."),
    dict(id="prize", name="Prize, reward or lottery lure", weight=0.30,
         pattern=r"\b(?:congratulations\s*!|you(?:'ve| have)? (?:been selected|won)|lucky (?:winner|draw|user)|lottery|jackpot|claim your (?:prize|reward|gift)|free (?:iphone|gift)|inheritance)\b",
         explanation="Unexpected prizes are a classic bait. You cannot win a contest you never entered.",
         tip="Ignore unexpected prize messages. Never pay a fee to receive a prize."),
    dict(id="payment_request", name="Request for a fee, deposit or transfer", weight=0.35,
         pattern=r"\b(?:(?:processing|registration|customs|clearance|handling|shipping|legal|release|refundable)\s+(?:fees?|deposit|charges?)|pay(?:ing)? (?:a |the |just |only )?(?:small |nominal )?(?:fee|deposit|charge)|pay (?:just |only )?(?:₹|rs\.?|\$)\s?\d[\d,]*|wire transfer|western union|customs duty)\b",
         explanation="Legitimate prizes, jobs and refunds do not ask you to pay first.",
         tip="Never send money to receive money. Contact the organisation through its official number."),
    dict(id="gift_cards", name="Gift card request", weight=0.35,
         pattern=r"\b(?:gift ?cards?|itunes cards?|google play cards?|(?:amazon|steam) vouchers?)\b",
         explanation="Gift cards are untraceable, so scammers love them. No genuine boss or company asks staff to buy them by email.",
         tip="Verify the request by phone or in person with the real sender."),
    dict(id="click_prompt", name="Pushes you to click a link", weight=0.15,
         pattern=r"\b(?:click (?:here|the link|below|on the link|this link)|tap (?:here|the link)|follow (?:this|the) link|(?:log ?in|sign in|login|verify|update|confirm|pay) (?:now|here|below|using the link|at the link))\b",
         explanation="The email wants you to leave it and visit a page it controls.",
         tip="Hover over links before clicking, or open the official site yourself."),
    dict(id="attachment_lure", name="Attachment lure", weight=0.20,
         pattern=r"\b(?:open the attach(?:ed|ment)|enable (?:macros|content|editing)|download the attached|see (?:the )?attached (?:invoice|document|file)|attached invoice)\b",
         explanation="Unexpected attachments can carry malware or lead to fake login pages.",
         tip="Do not open unexpected attachments. Confirm with the sender first."),
    dict(id="secrecy", name="Asks you to keep it secret", weight=0.20,
         pattern=r"\b(?:keep (?:this )?(?:confidential|secret)|do(?: not|n't) (?:tell|mention|discuss)[^.!?\n]{0,20}(?:anyone|anybody)|between us)\b",
         explanation="Secrecy stops you from checking with someone who would spot the scam.",
         tip="Talk to a colleague, teacher or family member before acting."),
    dict(id="tech_support", name="Fake technical-support warning", weight=0.25,
         pattern=r"\b(?:infected with|malware detected|virus detected|call (?:our )?(?:certified )?(?:technician|support)|remote access|anydesk|teamviewer)\b",
         explanation="Real security software does not tell you to phone a stranger or install remote-control tools.",
         tip="Close the message. Never give a stranger remote access to your computer."),
    dict(id="job_scam", name="Too-good-to-be-true job offer", weight=0.25,
         pattern=r"\b(?:work from home|earn (?:up to )?(?:₹|rs\.?|\$)?\s?\d[\d,]*\s*(?:per|a|/|daily|weekly)|no experience (?:is )?(?:needed|required))\b",
         explanation="High pay for no experience, plus an upfront fee, is a common job scam.",
         tip="Research the company independently. Real employers never charge to hire you."),
    dict(id="generic_greeting", name="Generic greeting", weight=0.12,
         pattern=r"\A\s*(?:subject:[^\n]*\n+\s*)?(?:dear (?:customer|user|member|client|account holder|valued [a-z]+|sir(?:/| or )madam|winner|friend|taxpayer|candidate)\b|hello user\b|attention account holder\b)",
         explanation="Messages from your real bank or provider usually use your name.",
         tip="Be wary of messages that do not address you personally."),
    dict(id="hidden_chars", name="Hidden invisible characters", weight=0.25,
         pattern=r"[\u200b-\u200f\u2060\ufeff]",
         explanation="Invisible characters are sometimes inserted to slip past spam filters.",
         tip="Treat the message with extra suspicion."),
]
for _r in RULES:
    _r["re"] = re.compile(_r["pattern"], re.I)

CRED_RE = re.compile(
    r"\b(?:enter|provide|send|share|confirm|verify|update|submit|re-?enter|reply with|give us|input|log ?in with|sign in with)\b"
    r"[^.!?\n]{0,50}?\b(?:passwords?|otp|pin|cvv|card (?:number|details)|(?:debit|credit) card|bank (?:details|account(?: number)?)|"
    r"account number|aadhaar|pan (?:card|details|number)|your pan|ssn|login (?:details|credentials|id)|credentials|net ?banking|ifsc)\b", re.I)
NEGATION_RE = re.compile(r"(?:do not|don't|never|won't|will not|should not|shouldn't)\W+(?:\w+\W+){0,4}$", re.I)
FROM_RE = re.compile(r"^from:\s*\"?([^<\"\n]*?)\"?\s*<?([\w.+-]+@([\w.-]+\.[a-z]{2,}))>?\s*$", re.I | re.M)

EXTRA = {
    "credentials": dict(name="Asks for passwords, OTP, card or bank details", weight=0.45,
                        explanation="No genuine bank or service asks you to type secrets into an email reply or a link.",
                        tip="Never share passwords, OTPs, PINs or card numbers. Banks never ask for them by email."),
    "shouting": dict(name="Shouting: capitals or repeated exclamation marks", weight=0.10,
                     explanation="Excessive capitals and exclamation marks are used to create panic or excitement.",
                     tip="Professional organisations rarely write like this."),
    "sender_mismatch": dict(name="Sender name does not match sender address", weight=0.40,
                            explanation="The display name claims to be a known organisation but the address belongs to someone else.",
                            tip="Check the full sender address, not just the display name."),
}
URL_FLAGS = {
    "ip_host": ("Link uses a raw IP address", 0.50, "Real organisations use their own domain names, not numbers."),
    "shortener": ("Shortened link hides the real destination", 0.30, "Use a link expander, or avoid the link."),
    "bad_tld": ("Link uses a domain ending often abused by scammers", 0.30, "Cheap or free domain endings are common on phishing sites."),
    "at_sign": ("Link contains '@' to disguise the real address", 0.40, "Everything before the '@' is ignored by the browser."),
    "deep_subdomain": ("Link has an unusually long chain of subdomains", 0.20, "Attackers pile on subdomains to make a fake look official."),
    "hyphens": ("Link domain is stuffed with hyphens", 0.20, "Names like 'secure-bank-login' are typical of fake sites."),
    "punycode": ("Link uses look-alike international characters", 0.40, "Some letters can be swapped for near-identical foreign ones."),
    "brand_spoof": ("Link imitates a known brand but is not its real domain", 0.50, "Compare the domain with the organisation's official website."),
    "insecure": ("Link is not encrypted (http://)", 0.10, "Never enter personal data on a page that is not https."),
}


def _severity(weight):
    return "high" if weight >= 0.40 else "medium" if weight >= 0.22 else "low"


def _tokens(host):
    return [t for t in re.split(r"[.\-_]", host.translate(LOOKALIKE_DIGITS)) if t]


def _is_official(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)


def brand_spoof(host):
    """Return the brand a host pretends to be, or None."""
    toks = _tokens(host)
    for kw, domains in BRANDS.items():
        if _is_official(host, domains):
            continue
        for tok in toks:
            if tok == kw or (len(kw) >= 5 and tok.startswith(kw)):
                return kw
    return None


def host_flags(host):
    flags = []
    if IP_RE.match(host):
        flags.append("ip_host")
    if host in SHORTENERS:
        flags.append("shortener")
    if host.rsplit(".", 1)[-1] in SUSPICIOUS_TLDS and not IP_RE.match(host):
        flags.append("bad_tld")
    if host.count(".") >= 4:
        flags.append("deep_subdomain")
    if host.count("-") >= 2:
        flags.append("hyphens")
    if host.startswith("xn--") or ".xn--" in host:
        flags.append("punycode")
    if brand_spoof(host):
        flags.append("brand_spoof")
    return flags


def analyze_url(raw):
    url = raw.rstrip(".,;:!?")
    try:
        parsed = urlparse(url if "://" in url else "http://" + url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return {"url": raw, "host": "", "flags": ["hyphens"]}
    flags = host_flags(host)
    if "@" in parsed.netloc:
        flags.append("at_sign")
    if url.lower().startswith("http://"):
        flags.append("insecure")
    return {"url": url, "host": host, "flags": flags}


def _spans(regex, text, limit=6):
    return [(m.start(), m.end()) for m in regex.finditer(text)][:limit]


def _credential_spans(text):
    out = []
    for m in CRED_RE.finditer(text):
        if NEGATION_RE.search(text[max(0, m.start() - 45):m.start()]):
            continue  # e.g. "Do not share your OTP" is a safety warning, not a request
        out.append((m.start(), m.end()))
    return out[:6]


def _shouting_spans(text):
    spans = _spans(re.compile(r"!{2,}|\?{3,}"), text, 3)
    words = list(re.finditer(r"\b[A-Za-z]{4,}\b", text))
    caps = [m for m in words if m.group().isupper()]
    if len(words) >= 8 and len(caps) / len(words) >= 0.35:
        spans += [(m.start(), m.end()) for m in caps[:4]]
    return spans


def _make(fid, name, weight, explanation, tip, spans, text, **extra):
    return {
        "id": fid, "name": name, "weight": weight, "severity": _severity(weight),
        "explanation": explanation, "tip": tip,
        "matches": [{"start": s, "end": e, "text": text[s:e][:80]} for s, e in spans],
        **extra,
    }


def scan(text):
    """Scan an email. Returns findings, links and the combined rule score (0..1)."""
    findings = []
    for rule in RULES:
        spans = _spans(rule["re"], text)
        if spans:
            findings.append(_make(rule["id"], rule["name"], rule["weight"], rule["explanation"], rule["tip"], spans, text))

    for fid, spans in (("credentials", _credential_spans(text)), ("shouting", _shouting_spans(text))):
        if spans:
            e = EXTRA[fid]
            findings.append(_make(fid, e["name"], e["weight"], e["explanation"], e["tip"], spans, text))

    # Sender header (only if the user pasted one)
    m = FROM_RE.search(text)
    if m:
        display, domain = m.group(1).lower(), m.group(3).lower()
        shown = [kw for kw, doms in BRANDS.items() if kw in _tokens(display) and not _is_official(domain, doms)]
        if shown or host_flags(domain):
            e = EXTRA["sender_mismatch"]
            findings.append(_make("sender_mismatch", e["name"], e["weight"], e["explanation"], e["tip"], [(m.start(), m.end())], text))

    # Links
    urls, by_flag = [], {}
    for um in URL_RE.finditer(text):
        info = analyze_url(um.group())
        info["flags"] = list(dict.fromkeys(info["flags"]))
        info["labels"] = [URL_FLAGS[f][0] for f in info["flags"]]
        urls.append(info)
        for f in info["flags"]:
            by_flag.setdefault(f, []).append((um.start(), um.start() + len(info["url"])))
    for f, spans in by_flag.items():
        name, weight, tip = URL_FLAGS[f]
        findings.append(_make("url_" + f, name, weight, "A link in the email shows this warning sign.", tip, spans[:4], text))

    findings.sort(key=lambda f: -f["weight"])
    remaining = 1.0
    for f in findings:
        remaining *= 1.0 - f["weight"]
    rule_score = round(1.0 - remaining, 3) if findings else 0.0
    return {"findings": findings, "urls": urls[:10], "rule_score": rule_score}
