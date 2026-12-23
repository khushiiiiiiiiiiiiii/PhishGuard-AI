"""Flask application: pages + JSON API.

Owner: Member 2 (Backend Developer)
(Security headers, validation and rate limiting come from Member 4's `security` package;
 the model comes from Member 1's `ml_model` package; templates are Member 3's.)
"""
import logging

from flask import Flask, abort, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from ml_model.predict import load_metrics, load_model
from security.headers import apply_security_headers
from security.rate_limit import RateLimiter
from security.validators import ValidationError, parse_history_args, parse_tz_offset, validate_email_text

from . import config, database
from .analyzer import analyze_email

log = logging.getLogger("phishguard")

ERROR_TEXT = {
    400: "The request could not be understood.",
    404: "That page or record does not exist.",
    405: "That method is not allowed here.",
    413: "The request is too large.",
    415: "Send the request as JSON.",
    429: "Too many requests. Please wait a moment and try again.",
    500: "Something went wrong on our side. Please try again.",
}


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(config.FRONTEND_DIR / "templates"),
        static_folder=str(config.FRONTEND_DIR / "static"),
    )
    app.config.update(
        DB_PATH=str(config.DB_PATH),
        MAX_CONTENT_LENGTH=config.MAX_CONTENT_LENGTH,
        RATE_LIMIT_MAX=config.RATE_LIMIT_MAX,
        RATE_LIMIT_WINDOW=config.RATE_LIMIT_WINDOW,
    )
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False

    db_path = app.config["DB_PATH"]
    database.init_db(db_path)
    model = load_model()
    limiter = RateLimiter(app.config["RATE_LIMIT_MAX"], app.config["RATE_LIMIT_WINDOW"])

    # ------------------------------------------------------------------ pages
    @app.get("/")
    def home():
        return render_template("index.html", active="home")

    @app.get("/analyze")
    def analyze_page():
        return render_template("analyze.html", active="analyze")

    @app.get("/dashboard")
    def dashboard_page():
        return render_template("dashboard.html", active="dashboard")

    @app.get("/history")
    def history_page():
        return render_template("history.html", active="history")

    @app.get("/awareness")
    def awareness_page():
        return render_template("awareness.html", active="awareness")

    @app.get("/result/<int:analysis_id>")
    def result_page(analysis_id):
        if database.get_analysis(db_path, analysis_id) is None:
            abort(404)
        return render_template("result.html", active="history", analysis_id=analysis_id)

    # -------------------------------------------------------------------- API
    @app.get("/api/health")
    def health():
        return jsonify(status="ok", model=model.name)

    @app.post("/api/analyze")
    def api_analyze():
        allowed, retry = limiter.check(request.remote_addr or "unknown")
        if not allowed:
            response = jsonify(error=ERROR_TEXT[429])
            response.status_code = 429
            response.headers["Retry-After"] = str(retry)
            return response
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Send a JSON body like {\"text\": \"...\"}."), 400
        try:
            text = validate_email_text(payload.get("text"))
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        result = analyze_email(text, model)
        preview = " ".join(text.split())[:120]
        result["id"], result["created_at"] = database.save_analysis(db_path, result, preview)
        return jsonify(result), 201

    @app.get("/api/history")
    def api_history():
        try:
            limit, offset, verdict = parse_history_args(request.args)
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        items, total = database.list_history(db_path, limit, offset, verdict)
        return jsonify(items=items, total=total, limit=limit, offset=offset)

    @app.get("/api/history/<int:analysis_id>")
    def api_history_item(analysis_id):
        result = database.get_analysis(db_path, analysis_id)
        if result is None:
            return jsonify(error=ERROR_TEXT[404]), 404
        return jsonify(result)

    @app.delete("/api/history/<int:analysis_id>")
    def api_history_delete(analysis_id):
        if not database.delete_analysis(db_path, analysis_id):
            return jsonify(error=ERROR_TEXT[404]), 404
        return jsonify(deleted=analysis_id)

    @app.delete("/api/history")
    def api_history_clear():
        return jsonify(deleted=database.clear_history(db_path))

    @app.get("/api/stats")
    def api_stats():
        try:
            tz = parse_tz_offset(request.args)
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        return jsonify(database.stats(db_path, tz))

    @app.get("/api/model-info")
    def api_model_info():
        metrics = load_metrics()
        if metrics is None:
            return jsonify(error="Model metrics are not available yet."), 404
        return jsonify(metrics)

    # --------------------------------------------------------------- plumbing
    @app.after_request
    def add_headers(response):
        return apply_security_headers(response, is_api=request.path.startswith("/api/"))

    @app.errorhandler(HTTPException)
    def http_error(exc):
        code = exc.code or 500
        message = ERROR_TEXT.get(code, exc.name)
        if request.path.startswith("/api/"):
            return jsonify(error=message), code
        return render_template("error.html", active="", code=code, message=message), code

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        log.exception("Unhandled error")           # details go to the log, never to the user
        if request.path.startswith("/api/"):
            return jsonify(error=ERROR_TEXT[500]), 500
        return render_template("error.html", active="", code=500, message=ERROR_TEXT[500]), 500

    return app
