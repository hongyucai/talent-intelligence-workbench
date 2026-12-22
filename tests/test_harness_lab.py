"""SIM-lite pilot: real eval calculation, weight selection, memory schema."""
from __future__ import annotations

from jobintel import harness_lab


def test_suite_has_15_official_and_10_synthetic():
    s = harness_lab.load_suite()
    assert s["suite_id"] == "dji_cluster_classification_v1"
    assert s["official"]["n"] == 15 and len(s["official"]["items"]) == 15
    assert s["synthetic_probe"]["n"] == 10
    assert all(x["gold_cluster"] in
               {"spatial_world", "edge_ai_os", "data_loop_agent", "ai_platform", "digital_builder"}
               for x in s["official"]["items"] + s["synthetic_probe"]["items"])


def test_baseline_candidate_and_loo_are_computed_from_real_predictions():
    report, _ = harness_lab.build_pilot()
    assert report["baseline"]["correct"] == 14 and report["baseline"]["total"] == 15
    assert report["candidate"]["correct"] == 15 and report["candidate"]["total"] == 15
    assert report["delta"]["fixed"] == ["eval_04"]
    assert report["delta"]["regressed"] == []
    # the candidate is the modal LOO choice; the tie-break favours keyword explainability
    assert report["candidate"]["keyword_weight"] == 0.55
    assert report["loo_validation"]["picked_weight_counts"]["0.55"] == 15
    assert report["loo_validation"]["heldout_correct"] == report["loo_validation"]["heldout_total"] == 15
    assert report["synthetic_probe"]["baseline"]["correct"] == 10
    assert report["synthetic_probe"]["candidate"]["correct"] == 10
    assert report["diagnostics"]["title_only"]["candidate"]["correct"] == 11


def test_memory_records_prediction_observation_and_context():
    report, mem = harness_lab.build_pilot()
    p = mem["problems"][0]
    a = p["attempts"][0]
    assert p["id"] == "P1" and "关键词" in p["name"]
    assert a["edit"]["id"] == "candidate_keyword_weight_055"
    assert a["predicted"]["fixed_tasks"] == ["eval_04"]
    assert a["observed"]["official"]["fixed"] == ["eval_04"]
    assert a["observed"]["official"]["passed"] == 15
    assert a["observed"]["official"]["regressed"] == []
    assert a["context"]["eval_suite"] == "dji_cluster_classification_v1"
    assert a["context"]["split"].startswith("LOOCV")
    assert a["accepted"] is True and a["decision"] == "candidate_selected_for_human_review"
    assert a["backfilled"] is False
    assert report["status"] == "candidate_for_human_review"
    # gates are not silently claimed as passed
    gate = {g["id"]: g["ok"] for g in report["gates"]}
    assert gate["human_review"] is False and gate["cross_domain_transfer"] is False


def test_weight_change_is_isolated_and_default_is_unchanged():
    from jobintel import sourcing

    pb = sourcing.build_playbook()
    # job_04 is the single baseline error; the candidate changes only keyword_weight
    prompt = "空间智能基础模型算法工程师\n大疆正在让各产品线智能硬件真正\"看懂\"三维物理世界，从空间几何与语义统一基础模型的预训练与后训练，到下游感知、定位、规划任务的全面适配，再到端侧、边侧、云端三层架构下的轻量化部署与持续闭环。"
    assert sourcing.score_profile(prompt, pb) [0]["cluster_id"] == "edge_ai_os"
    assert sourcing.score_profile(prompt, pb, keyword_weight=0.65)[0]["cluster_id"] == "edge_ai_os"
    assert sourcing.score_profile(prompt, pb, keyword_weight=0.55)[0]["cluster_id"] == "spatial_world"
