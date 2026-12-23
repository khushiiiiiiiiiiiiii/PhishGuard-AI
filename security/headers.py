"""HTTP security headers added to every response.

Owner: Member 4 (Cybersecurity Analyst)

The Content-Security-Policy only allows scripts, styles and images from this
same site. Even if an attacker managed to inject markup, the browser would
refuse to run it.
"""

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


def apply_security_headers(response, is_api=False):
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if is_api:
        response.headers["Cache-Control"] = "no-store"
    return response
