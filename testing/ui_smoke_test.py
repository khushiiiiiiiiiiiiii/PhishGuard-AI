"""Browser smoke test: opens every page in a real headless Chromium and checks that
nothing is broken (JavaScript errors, '[object ...]' text, horizontal scroll on phones).

Owner: Member 5 (QA, Testing & Integration Lead)

This is OPTIONAL: it needs Playwright (pip install playwright && playwright install chromium).
Start the app first (python run.py), then run:  python -m testing.ui_smoke_test
Add --shots to also save screenshots into testing/reports/screenshots/ (use them in your PPT/report).
"""
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("Playwright is not installed. This test is optional - `pytest` does not need it.")

BASE = "http://127.0.0.1:5000"  # change if you start the app on another port
SHOTS = Path(__file__).parent / "reports" / "screenshots"
SAMPLES = ["bank", "prize", "class", "otp"]


def main(save_shots):
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, size in (("desktop", {"width": 1280, "height": 900}), ("phone", {"width": 390, "height": 800})):
            page = browser.new_page(viewport=size)
            page.on("pageerror", lambda e, l=label: problems.append(f"[{l}] JavaScript error: {e}"))
            page.on("console", lambda m, l=label: problems.append(f"[{l}] console {m.type}: {m.text}")
                    if m.type == "error" and "/nope" not in m.location.get("url", "") else None)

            page.goto(BASE + "/analyze")
            for name in SAMPLES:                      # creates history so every page has data
                page.click(f"[data-sample={name}]")
                page.click("#analyze-btn")
                page.wait_for_selector(".verdict")
                page.wait_for_timeout(300)
            if save_shots and label == "desktop":
                SHOTS.mkdir(parents=True, exist_ok=True)

            for path in ("/", "/analyze", "/dashboard", "/history", "/awareness", "/result/1", "/nope"):
                page.goto(BASE + path)
                page.wait_for_timeout(500)
                text = page.inner_text("body")
                if "[object" in text or "undefined" in text or "NaN" in text:
                    problems.append(f"[{label}] {path}: page shows broken text ([object ...], undefined or NaN)")
                overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                if overflow > 0:
                    problems.append(f"[{label}] {path}: scrolls sideways by {overflow}px")
                if save_shots:
                    page.screenshot(path=str(SHOTS / f"{label}_{path.strip('/').replace('/', '_') or 'home'}.png"), full_page=True)
            page.close()
        browser.close()
    print("UI smoke test:", "FAILED" if problems else "passed")
    for line in problems:
        print(" -", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main("--shots" in sys.argv))
