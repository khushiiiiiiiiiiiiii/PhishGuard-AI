"""SQLite storage for analysis history and dashboard statistics.

Owner: Member 2 (Backend Developer)

All SQL uses ? placeholders (parameterised queries), so user text can never
change the meaning of a query (SQL-injection safe).
"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import SCHEMA_PATH

LEVEL_ORDER = ["low", "moderate", "high", "critical"]


def _connect(db_path):
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def session(db_path):
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with session(db_path) as conn:
        conn.executescript(Path(SCHEMA_PATH).read_text(encoding="utf-8"))


def save_analysis(db_path, result, preview):
    with session(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO analyses (preview, verdict, risk_score, risk_level, ml_probability, rule_score, model_name, result_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (preview, result["verdict"], result["risk_score"], result["risk_level"],
             result["ml_probability"], result["rule_score"], result["model_name"], json.dumps(result)),
        )
        new_id = cur.lastrowid
        created = conn.execute("SELECT created_at FROM analyses WHERE id = ?", (new_id,)).fetchone()["created_at"]
    return new_id, created


def _summary(row):
    return {k: row[k] for k in ("id", "created_at", "preview", "verdict", "risk_score", "risk_level", "ml_probability")}


def list_history(db_path, limit=20, offset=0, verdict=None):
    where, params = ("WHERE verdict = ?", [verdict]) if verdict else ("", [])
    with session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS c FROM analyses {where}", params).fetchone()["c"]
        rows = conn.execute(
            f"SELECT * FROM analyses {where} ORDER BY id DESC LIMIT ? OFFSET ?", params + [limit, offset]
        ).fetchall()
    return [_summary(r) for r in rows], total


def get_analysis(db_path, analysis_id):
    with session(db_path) as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if row is None:
        return None
    result = json.loads(row["result_json"])
    result.update(id=row["id"], created_at=row["created_at"])
    return result


def delete_analysis(db_path, analysis_id):
    with session(db_path) as conn:
        return conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,)).rowcount > 0


def clear_history(db_path):
    with session(db_path) as conn:
        return conn.execute("DELETE FROM analyses").rowcount


def stats(db_path, tz_offset=0, days=14):
    """Numbers for the dashboard. tz_offset is JavaScript's getTimezoneOffset() (minutes)."""
    shift = f"{-tz_offset:+d} minutes"
    with session(db_path) as conn:
        totals = conn.execute(
            """SELECT COUNT(*) AS total,
                      COALESCE(SUM(verdict = 'phishing'), 0) AS phishing,
                      COALESCE(SUM(verdict = 'legitimate'), 0) AS legitimate,
                      COALESCE(AVG(risk_score), 0) AS avg_risk
               FROM analyses"""
        ).fetchone()
        levels = {r["risk_level"]: r["c"] for r in conn.execute(
            "SELECT risk_level, COUNT(*) AS c FROM analyses GROUP BY risk_level")}
        daily_rows = conn.execute(
            """SELECT date(created_at, ?) AS day, verdict, COUNT(*) AS c
               FROM analyses GROUP BY day, verdict""", (shift,)).fetchall()
        blobs = conn.execute("SELECT result_json FROM analyses").fetchall()

    today = (datetime.now(timezone.utc) - timedelta(minutes=tz_offset)).date()
    lookup = {(r["day"], r["verdict"]): r["c"] for r in daily_rows}
    timeline = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        timeline.append({"date": d, "phishing": lookup.get((d, "phishing"), 0), "legitimate": lookup.get((d, "legitimate"), 0)})

    counts = {}
    for blob in blobs:
        for ind in json.loads(blob["result_json"]).get("indicators", []):
            counts[ind["name"]] = counts.get(ind["name"], 0) + 1
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]

    return {
        "total": totals["total"], "phishing": totals["phishing"], "legitimate": totals["legitimate"],
        "avg_risk": round(totals["avg_risk"], 1),
        "levels": [{"level": lv, "count": levels.get(lv, 0)} for lv in LEVEL_ORDER],
        "timeline": timeline,
        "top_indicators": [{"name": n, "count": c} for n, c in top],
    }
