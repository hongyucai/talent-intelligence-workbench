"""Talent intelligence workbench: standalone page, API contract, filters, consent gate."""
from __future__ import annotations

from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    from app.main import create_app

    return TestClient(create_app())


def test_talent_page_and_assets(client):
    r = client.get("/talent")
    assert r.status_code == 200
    assert "大疆 2027 校招 · 人才寻源台" in r.text
    assert "/talent/app.js" in r.text and "/talent/style.css" in r.text
    assert client.get("/talent/app.js").status_code == 200
    assert client.get("/talent/style.css").status_code == 200
    assert client.get("/talent/favicon.svg").status_code == 200
    root = client.get("/", follow_redirects=False)
    assert root.status_code == 307 and root.headers["location"] == "/talent"
    assert client.get("/health").json()["app"] == "talent-intelligence-workbench"


def test_overview_contract(client):
    data = client.get("/talent/api/overview").json()
    assert data["ok"] is True
    assert data["counts"] == {"jobs": 15, "categories": 4, "cities": 3, "clusters": 5, "agents": 8,
                              "sources": 4, "graph_nodes": 36, "graph_edges": 107}
    assert data["kpis"]["ai_titled"] == 11
    assert {c["category"]: c["n"] for c in data["categories"]} == {"算法": 6, "软件": 5, "嵌入式": 3, "数字化": 1}
    assert {c["city"]: c["n"] for c in data["cities"]} == {"深圳": 14, "上海": 10, "北京": 8}
    assert data["direction_card"]["verdict"] == "conditional"
    assert data["direction_card"]["chosen_option"] == "B"
    assert len(data["sources"]) == 4
    assert data["ai_title"]["n"] == 11
    assert data["ai_title"]["beta"]["posterior_mean"] == 0.7188
    assert data["meta"]["case_simulation"] is True
    assert "15 条" in data["meta"]["scope"] and "热招职位" in data["meta"]["scope"]


def test_jobs_filter_and_facets(client):
    all_ = client.get("/talent/api/jobs").json()
    assert all_["total"] == 15 and all_["all_total"] == 15
    assert all(j["cluster_id"] and j["cluster_name"] for j in all_["items"])
    assert {c["name"] for c in all_["facets"]["categories"]} == {"算法", "软件", "嵌入式", "数字化"}
    assert client.get("/talent/api/jobs", params={"category": "算法"}).json()["total"] == 6
    assert client.get("/talent/api/jobs", params={"cluster_id": "spatial_world"}).json()["total"] == 2
    assert client.get("/talent/api/jobs", params={"city": "北京"}).json()["total"] == 8
    q = client.get("/talent/api/jobs", params={"q": "3DGS"}).json()
    assert q["total"] == 1 and "世界模型" in q["items"][0]["title"]
    assert client.get("/talent/api/jobs", params={"q": "no-such-skill"}).json()["total"] == 0


def test_clusters_agents_evidence_cover_all(client):
    cs = client.get("/talent/api/clusters").json()
    assert cs["total"] == 5
    assert sum(c["n_jobs"] for c in cs["items"]) == 15
    assert sum(len(c["job_ids"]) for c in cs["items"]) == 15
    assert all(c["query"] and c["signals"] and c["channels"] for c in cs["items"])
    assert len(client.get("/talent/api/agents").json()["items"]) == 8
    ev = client.get("/talent/api/evidence").json()
    assert len(ev["items"]) == 4
    assert all(len(x["sha256"]) == 64 and x["quote"] for x in ev["items"])
    assert ev["policy"].startswith("仅官方一手招聘页")


def test_synthetic_match_is_bounded(client):
    matches = client.get("/talent/api/matches/demo").json()
    assert matches["synthetic"] is True and len(matches["items"]) == 4
    assert client.post("/talent/api/match", json={"profile_text": "太短"}).status_code == 422
    r = client.post("/talent/api/match", json={"profile_text": "3DGS 4DGS NeRF SLAM C++ PyTorch CUDA 三维重建 世界模型 仿真"})
    assert r.status_code == 200
    body = r.json()
    assert body["top_cluster"]["cluster_id"] == "spatial_world"
    assert body["stored"] is False and body["synthetic_demo"] is True
    assert len(body["all_scores"]) == 5


def test_outcome_preview_requires_consent_and_never_writes(client):
    before = client.get("/talent/api/playbook").json()["version"]
    row = {"outcome_id": "o1", "cluster_id": "spatial_world", "channel": "RoboMaster",
           "contacted": 20, "replies": 6, "screens": 2, "interviews": 1, "offers": 1,
           "accepts": 1, "consent_verified": True, "observed_at": "2026-12-22"}
    r = client.post("/talent/api/outcomes/preview", json={"rows": [row]})
    assert r.status_code == 200
    body = r.json()
    assert body["preview"] is True and body["stored"] is False
    assert body["proposal"]["version"] == 2
    assert body["proposal"]["status"] == "proposed_for_human_review"
    rowout = body["proposal"]["outcome_learning"][0]
    assert rowout["contacted"] == 20 and rowout["replies"] == 6
    assert 0 < rowout["reply_rate_posterior"]["posterior_mean"] < 1
    # consent gate + basic validation
    assert client.post("/talent/api/outcomes/preview", json={"rows": [row | {"consent_verified": False}]}).status_code == 422
    assert client.post("/talent/api/outcomes/preview", json={"rows": [row | {"replies": 99}]}).status_code == 422
    assert client.post("/talent/api/outcomes/preview", json={"rows": []}).status_code == 422
    # preview never bumps the canonical playbook
    assert client.get("/talent/api/playbook").json()["version"] == before == 1


def test_files_allowlist_and_health(client):
    files = client.get("/talent/api/files").json()["items"]
    names = {f["name"] for f in files}
    assert "大疆人才寻源作战包-3页.pdf" in names
    assert "大疆招聘需求案例-4页.pdf" in names
    r = client.get("/talent/api/files/" + quote("大疆人才寻源作战包-3页.pdf"))
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
    assert client.get("/talent/api/files/..%2F..%2Fetc%2Fpasswd").status_code == 404
    assert client.get("/talent/api/health").json()["ok"] is True



def test_optimization_endpoint_and_candidate_harness(client):
    op = client.get("/talent/api/optimization").json()
    assert op["ok"] is True and op["status"] == "sim_lite_pilot"
    report = op["report"]
    assert report["baseline"]["correct"] == 14 and report["candidate"]["correct"] == 15
    assert report["candidate"]["keyword_weight"] == 0.55
    assert op["memory"]["problems"][0]["id"] == "P1"
    assert report["gates"][1]["ok"] is False  # human review still pending
    text = "3DGS 4DGS NeRF SLAM C++ PyTorch CUDA 三维重建 世界模型 仿真"
    assert client.post("/talent/api/match", json={"profile_text": text}).json()["harness"] == "v1"
    r = client.post("/talent/api/match", json={"profile_text": text, "harness": "candidate"})
    assert r.status_code == 200 and r.json()["keyword_weight"] == 0.55
    assert client.post("/talent/api/match", json={"profile_text": text, "harness": "magic"}).status_code == 422

def test_openapi_is_available(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/talent/api/overview" in spec["paths"]
