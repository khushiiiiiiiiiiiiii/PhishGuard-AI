"""Functional tests: pages and API endpoints.

Owner: Member 5 (QA, Testing & Integration Lead)
(These exercise Member 2's backend and Member 3's pages from the outside.)
"""
import pytest

from .conftest import LEGIT_EMAIL, PHISHING_EMAIL


def analyze(client, text):
    return client.post("/api/analyze", json={"text": text})


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"


def test_analyze_phishing_email(client):
    r = analyze(client, PHISHING_EMAIL)
    assert r.status_code == 201
    data = r.get_json()
    assert data["verdict"] == "phishing"
    assert data["risk_level"] in ("high", "critical")
    assert data["id"] >= 1
    for key in ("summary", "indicators", "urls", "top_terms", "segments", "advice", "ml_probability", "rule_score"):
        assert key in data
    assert any(i["id"].startswith("url_") for i in data["indicators"])


def test_analyze_legitimate_email(client):
    data = analyze(client, LEGIT_EMAIL).get_json()
    assert data["verdict"] == "legitimate"
    assert data["risk_level"] in ("low", "moderate")


def test_segments_rebuild_the_original_text(client):
    data = analyze(client, PHISHING_EMAIL).get_json()
    assert "".join(s["text"] for s in data["segments"]) == PHISHING_EMAIL.strip()


def test_history_lists_newest_first_and_filters(client):
    analyze(client, LEGIT_EMAIL)
    analyze(client, PHISHING_EMAIL)
    body = client.get("/api/history").get_json()
    assert body["total"] == 2 and body["items"][0]["verdict"] == "phishing"
    only = client.get("/api/history?verdict=legitimate").get_json()
    assert only["total"] == 1 and only["items"][0]["verdict"] == "legitimate"


def test_history_pagination(client):
    for _ in range(3):
        analyze(client, PHISHING_EMAIL)
    page = client.get("/api/history?limit=2&offset=2").get_json()
    assert len(page["items"]) == 1 and page["total"] == 3


def test_get_one_analysis_round_trips(client):
    created = analyze(client, PHISHING_EMAIL).get_json()
    fetched = client.get(f"/api/history/{created['id']}").get_json()
    assert fetched["verdict"] == created["verdict"] and fetched["risk_score"] == created["risk_score"]
    assert fetched["segments"] == created["segments"]


def test_delete_one_and_clear_all(client):
    a = analyze(client, PHISHING_EMAIL).get_json()["id"]
    analyze(client, LEGIT_EMAIL)
    assert client.delete(f"/api/history/{a}").status_code == 200
    assert client.get(f"/api/history/{a}").status_code == 404
    assert client.delete(f"/api/history/{a}").status_code == 404
    assert client.delete("/api/history").get_json()["deleted"] == 1
    assert client.get("/api/history").get_json()["total"] == 0


def test_stats_numbers_add_up(client):
    analyze(client, PHISHING_EMAIL)
    analyze(client, PHISHING_EMAIL)
    analyze(client, LEGIT_EMAIL)
    s = client.get("/api/stats?tz=-330").get_json()
    assert s["total"] == 3 and s["phishing"] == 2 and s["legitimate"] == 1
    assert sum(l["count"] for l in s["levels"]) == 3
    assert len(s["timeline"]) == 14
    assert sum(d["phishing"] + d["legitimate"] for d in s["timeline"]) == 3
    assert s["top_indicators"]


def test_stats_on_empty_database(client):
    s = client.get("/api/stats").get_json()
    assert s["total"] == 0 and s["avg_risk"] == 0 and len(s["timeline"]) == 14


def test_model_info(client):
    info = client.get("/api/model-info").get_json()
    assert info["selected_model"] in info["models"]
    assert {"accuracy", "precision", "recall", "f1", "confusion_matrix"} <= set(info["models"][info["selected_model"]])


@pytest.mark.parametrize("path", ["/", "/analyze", "/dashboard", "/history", "/awareness"])
def test_pages_load(client, path):
    r = client.get(path)
    assert r.status_code == 200 and b"PhishGuard" in r.data


def test_saved_result_page_and_missing_page(client):
    created = analyze(client, PHISHING_EMAIL).get_json()
    assert client.get(f"/result/{created['id']}").status_code == 200
    assert client.get("/result/99999").status_code == 404


def test_static_assets_are_served(client):
    for path in ("css/style.css", "js/common.js", "js/results.js", "js/analyze.js", "js/dashboard.js",
                 "js/history.js", "js/awareness.js", "js/result-page.js", "img/favicon.svg"):
        assert client.get("/static/" + path).status_code == 200, path
