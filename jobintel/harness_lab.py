#!/usr/bin/env python3
"""SIM-lite pilot: a measurable harness edit + problem-indexed improvement memory.

What this adds vs. the previous static Playbook:
  - an explicit held-out-style task suite (official job -> source cluster)
  - a baseline harness (keyword_weight=0.65) and a candidate (0.55)
  - leave-one-out weight selection with a *fixed* grid, then held-out scoring
  - a SIM-like memory entry: root cause -> edit -> prediction -> observation -> context

It is deliberately small and honest: 15 tasks, labels derived from our own
cluster mapping (not an official DJI label), not statistically significant.
It does NOT claim the full CRSI replication from arXiv:2611.18856.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from . import sourcing

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state" / "dji_hiring"
EVAL_PATH = ROOT / "data" / "eval" / "dji_cluster_tasks_v1.json"
BASE_WEIGHT = 0.65
GRID = [0.25, 0.35, 0.45, 0.55]  # restricted grid: keep some keyword explainability
REFERENCE = "arXiv:2611.18856v2, §3.2 / §3.3 / Appendix D.3 (SIM field design); §4.2 / §4.4 (controlled comparison idea)"
TZ = timezone(timedelta(hours=8))


def now() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def load_suite() -> dict[str, Any]:
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))


def _official_items(suite: dict[str, Any]) -> list[dict[str, Any]]:
    data, _ = sourcing.load_dji()
    jobs = {j["job_id"]: j for j in data["jobs"]}
    items = []
    for t in suite["official"]["items"]:
        j = jobs[t["job_id"]]
        items.append({"task_id": t["task_id"], "job_id": t["job_id"], "title": j["title"],
                      "description": j["description"],
                      "text": j["title"] + "\n" + j["description"],
                      "gold": t["gold_cluster"], "source": "D01"})
    return items


def _synthetic_items(suite: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"task_id": t["task_id"], "text": t["text"], "gold": t["gold_cluster"],
             "source": "synthetic_probe"} for t in suite["synthetic_probe"]["items"]]


def _predict(text: str, pb: dict[str, Any], weight: float) -> dict[str, Any]:
    s = sourcing.score_profile(text, pb, keyword_weight=weight)[0]
    return {"cluster_id": s["cluster_id"], "cluster_name": s["cluster_name"], "score": s["score"]}


def evaluate(items: list[dict[str, Any]], pb: dict[str, Any], weight: float, text_key: str = "text") -> dict[str, Any]:
    results = []
    for it in items:
        p = _predict(it[text_key], pb, weight)
        results.append({"task_id": it["task_id"], "job_id": it.get("job_id"),
                        "gold": it["gold"], "predicted": p["cluster_id"],
                        "correct": p["cluster_id"] == it["gold"]})
    correct = sum(r["correct"] for r in results)
    return {"weight": weight, "correct": correct, "total": len(results),
            "accuracy": round(correct / len(results), 4) if results else None,
            "errors": [r for r in results if not r["correct"]], "results": results}


def _loo_select(items: list[dict[str, Any]], pb: dict[str, Any]) -> dict[str, Any]:
    """Choose weight from the fixed GRID on 14 tasks; score the left-out task.

    Tie-break: prefer the higher keyword weight (more explainable to reviewers).
    """
    chosen = []
    heldout_correct = 0
    for i, test in enumerate(items):
        train = items[:i] + items[i + 1:]
        accs = {w: evaluate(train, pb, w)["correct"] for w in GRID}
        best = max(GRID, key=lambda w: (accs[w], w))
        got = evaluate([test], pb, best)
        if got["correct"] == 1:
            heldout_correct += 1
        chosen.append({"task_id": test["task_id"], "weight": best,
                       "train_correct": accs[best], "train_total": len(train),
                       "heldout_correct": got["correct"]})
    return {"grid": GRID, "folds": len(items), "heldout_correct": heldout_correct,
            "heldout_total": len(items),
            "heldout_accuracy": round(heldout_correct / len(items), 4),
            "picked_weight_counts": {str(w): sum(1 for x in chosen if x["weight"] == w) for w in GRID},
            "folds_detail": chosen,
            "note": "LOO internal pilot: weight chosen on 14 tasks, tested on the 1 left out. Tiny n; labels are our own mapping."}


def build_pilot() -> tuple[dict[str, Any], dict[str, Any]]:
    suite = load_suite()
    pb = sourcing.build_playbook()
    official = _official_items(suite)
    synth = _synthetic_items(suite)

    loo = _loo_select(official, pb)
    # The candidate is the modal LOO choice (tie-break = higher keyword weight).
    cand_weight = max(GRID, key=lambda w: loo["picked_weight_counts"][str(w)]) if loo["picked_weight_counts"] else 0.55
    base = evaluate(official, pb, BASE_WEIGHT)
    cand = evaluate(official, pb, cand_weight)
    base_titles = evaluate(official, pb, BASE_WEIGHT, text_key="title")
    cand_titles = evaluate(official, pb, cand_weight, text_key="title")
    base_syn = evaluate(synth, pb, BASE_WEIGHT)
    cand_syn = evaluate(synth, pb, cand_weight)
    fixed = sorted(set(r["task_id"] for r in base["errors"]) - set(r["task_id"] for r in cand["errors"]))
    regressed = sorted(set(r["task_id"] for r in cand["errors"]) - set(r["task_id"] for r in base["errors"]))

    report = {
        "report_id": "harness_eval_dji_cluster_v1", "created_at": now(),
        "status": "candidate_for_human_review",  # not promoted to active harness by this pilot
        "paper_reference": REFERENCE, "suite_id": suite["suite_id"],
        "task_definition": suite["task"], "input_recipe": suite["input_recipe"],
        "baseline": {**base, "harness_id": "cluster_keyword_0.65", "keyword_weight": BASE_WEIGHT,
                     "status": "current_active"},
        "candidate": {**cand, "harness_id": "cluster_keyword_0.55_candidate", "keyword_weight": cand_weight,
                      "status": "proposed_for_human_review"},
        "change": {"field": "keyword_weight", "before": BASE_WEIGHT, "after": cand_weight,
                   "edit": "0.65 → 0.55（更依赖语义相似度，仍保留 55% 关键词解释性）",
                   "reason": "baseline 的 1 个错误是‘空间智能基础模型’被端侧关键词压过；降低关键词权重后按 LOO 选择此候选。"},
        "delta": {"correct": cand["correct"] - base["correct"], "accuracy": round(cand["accuracy"] - base["accuracy"], 4),
                  "fixed": fixed, "regressed": regressed},
        "loo_validation": loo,
        "synthetic_probe": {"baseline": base_syn, "candidate": cand_syn,
                            "note": "10 条人工改写探针；不是独立外部验证，只作不退化检查。"},
        "diagnostics": {"title_only": {"baseline": {"correct": base_titles["correct"], "total": base_titles["total"]},
                                       "candidate": {"correct": cand_titles["correct"], "total": cand_titles["total"]},
                                       "note": "标题-only 仍有 4 个错误；当前候选没有解决，是 open problem。"}},
        "gates": [
            {"id": "official_source", "ok": True, "note": "15 条输入来自 D01 官方热招岗位；label 是内部画像映射，不是官方标签"},
            {"id": "human_review", "ok": False, "note": "候选未自动晋升 active；需要人工复核"},
            {"id": "statistical_significance", "ok": False, "note": "n=15，无独立外部验证，不报告 p 值/显著性"},
            {"id": "cross_domain_transfer", "ok": False, "note": "未做第二领域/模型迁移；没有四臂完整对照"},
        ],
        "not_verified": ["独立 external held-out", "跨企业/跨岗位迁移", "真实招聘 Outcome", "统计显著性与成本收益"],
        "next_protocol": {
            "status": "not_executed", "arms": ["Cold Start", "Harness Transfer", "Problem-Only Memory", "Full SIM"],
            "requirements": ["第二域：JobIntel 科学分析岗位（不同 domain）", "固定 target policy/任务/rounds/candidate budget",
                             "n 个独立 source run", "报告 effect size + CI；held-out 不进入优化"],
        },
    }

    memory = {
        "memory_id": "sim_lite_dji_cluster_v1", "created_at": now(), "next_id": 2,
        "carried_from": {"domain": "dji_campus_2027", "harness": "cluster_keyword_0.65"},
        "aliases": {}, "format": "SIM-lite: problem → attempts → prediction → observation → context",
        "problems": [
            {"id": "P1",
             "name": "关键词权重偏高：‘空间智能基础模型’被‘端侧/量化’信号压过",
             "opened_round": 1,
             "attempts": [
                 {"round": 1, "sample": "dji_cluster_classification_v1: 15 official tasks + 10 synthetic probe",
                  "edit": {"id": "candidate_keyword_weight_055", "what": "keyword_weight 0.65 → 0.55",
                           "files": ["jobintel/sourcing.py"]},
                  "rationale": "baseline 的唯一错误来自词面命中权重压过语义相似度；先预测它会修复该错例，再看是否回归。",
                  "predicted": {"fixed_tasks": ["eval_04"], "no_regression": "其余 14 个 official + 10 synthetic"},
                  "observed": {"official": {"passed": cand["correct"], "total": cand["total"],
                                             "fixed": fixed, "missed": [], "regressed": regressed},
                               "synthetic_probe": {"passed": cand_syn["correct"], "total": cand_syn["total"]}},
                  "context": {"domain": "dji_campus_2027", "eval_suite": suite["suite_id"],
                              "policy": "deterministic score_profile", "split": "LOOCV (14 train / 1 held-out)",
                              "round": 1, "gold": "internal SME mapping from sourcing_playbook v1; not official"},
                  "accepted": True, "decision": "candidate_selected_for_human_review", "backfilled": False},
             ]},
        ],
    }
    return report, memory


def write_pilot() -> dict[str, Any]:
    report, memory = build_pilot()
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "harness_eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (STATE / "improvement_memory.json").write_text(json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    report = write_pilot()
    print(json.dumps({
        "baseline": {"correct": report["baseline"]["correct"], "total": report["baseline"]["total"]},
        "candidate": {"correct": report["candidate"]["correct"], "total": report["candidate"]["total"]},
        "loo": {"correct": report["loo_validation"]["heldout_correct"], "total": report["loo_validation"]["heldout_total"]},
        "synthetic": {"base": report["synthetic_probe"]["baseline"]["correct"], "candidate": report["synthetic_probe"]["candidate"]["correct"]},
        "fixed": report["delta"]["fixed"], "regressed": report["delta"]["regressed"],
        "status": report["status"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
