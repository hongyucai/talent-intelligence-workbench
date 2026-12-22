"""Consent-first sourcing playbook tests: mappings, demo, hard gates, versioning."""
from __future__ import annotations

import json

import pytest

from jobintel import sourcing


def test_playbook_covers_all_official_jobs_without_double_count():
    pb = sourcing.build_playbook()
    assert pb["playbook_id"].endswith("sourcing_v1") and pb["version"] == 1
    assert pb["status"] == "draft_for_human_review"
    assert len(pb["clusters"]) == 5
    assert sum(c["n_jobs"] for c in pb["clusters"]) == 15
    assert sum(len(c["job_ids"]) for c in pb["clusters"]) == 15
    assert all(c["job_ids"] for c in pb["clusters"])
    assert [c["priority"] for c in pb["clusters"]][:3] == ["核心", "核心", "核心"]
    assert len(pb["agent_roster"]) == 8
    assert pb["intake_contract"]["consent_required"] is True
    assert pb["outcome_schema"]["consent_required"] is True
    assert "未授权抓取简历/通讯录/私群" in pb["intake_contract"]["prohibited"]


def test_demo_matches_are_synthetic_and_sensible():
    pb = sourcing.build_playbook()
    demo = sourcing.demo_matches(pb)
    assert len(demo) == 4
    top = {d["demo_id"]: d["top_cluster"]["cluster_id"] for d in demo}
    assert top["synthetic_spatial"] == "spatial_world"
    assert top["synthetic_edge"] == "edge_ai_os"
    assert top["synthetic_agent"] == "data_loop_agent"
    assert top["synthetic_digital"] == "digital_builder"
    assert all("非真人" in d["top_cluster"]["note"] for d in demo)
    assert all(d["top_cluster"]["matched_terms"] for d in demo)


def test_outcomes_require_consent_and_valid_counts():
    pb = sourcing.build_playbook()
    base = {"outcome_id": "o1", "cluster_id": "spatial_world", "channel": "RoboMaster",
            "contacted": 20, "replies": 6, "screens": 3, "interviews": 2, "offers": 1,
            "accepts": 1, "consent_verified": True, "observed_at": "2026-12-22"}
    with pytest.raises(ValueError):
        sourcing.apply_outcomes(pb, [base | {"consent_verified": False}])
    with pytest.raises(ValueError):
        sourcing.apply_outcomes(pb, [base | {"replies": 21}])
    with pytest.raises(ValueError):
        sourcing.apply_outcomes(pb, [base | {"cluster_id": "unknown"}])  # not checked? keep schema integrity separate
    nxt = sourcing.apply_outcomes(pb, [base])
    assert nxt["version"] == 2 and nxt["status"] == "proposed_for_human_review"
    assert len(nxt["outcome_learning"]) == 1
    row = nxt["outcome_learning"][0]
    assert row["replies"] == 6 and row["contacted"] == 20
    assert row["reply_rate_posterior"]["posterior_mean"] > 0.25
    # gates / consent fields are never changed by learning
    assert nxt["intake_contract"] == pb["intake_contract"]
    assert nxt["learning_policy"] == pb["learning_policy"]


def test_report_is_boundary_first():
    pb = sourcing.build_playbook()
    html = sourcing.render_sourcing(pb, sourcing.demo_matches(pb))
    for phrase in ["能帮他们找到", "不抓私域简历", "候选人明示同意", "无真实 Outcome", "不是大疆官方招聘标准"]:
        assert phrase in html
    assert "source:" not in html.lower()  # no fake external citations
    json.dumps(pb, ensure_ascii=False)  # serializable


def test_reusable_template_exists():
    p = sourcing.ROOT / "data" / "playbooks" / "enterprise_hiring_sourcing_v1.json"
    tpl = json.loads(p.read_text(encoding="utf-8"))
    assert tpl["template_id"] == "enterprise_hiring_sourcing_v1"
    assert len(tpl["steps"]) == 8 and "ConsentIntake" in "".join(tpl["steps"])
    assert any("consent_verified=true" in g for g in tpl["gates"])
