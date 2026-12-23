"""Start PhishGuard AI.

    python run.py                 -> http://127.0.0.1:5000
    python run.py --port 8000
"""
import argparse

from backend.app import create_app


def main():
    ap = argparse.ArgumentParser(description="Run the PhishGuard AI web app")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--debug", action="store_true", help="auto-reload while editing code")
    args = ap.parse_args()

    app = create_app()
    print(f"\n  PhishGuard AI is running.\n  Open  http://{args.host}:{args.port}  in your browser.\n  Press Ctrl+C to stop.\n")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
