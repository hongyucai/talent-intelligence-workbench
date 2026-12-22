"""Talent sourcing workbench API (FastAPI router).

Reads the *already captured* official public snapshots (data/dji_hiring) and the
playbook logic in jobintel.sourcing. No candidate PII is accepted or stored.

Endpoints (all under /talent/api):
  GET  /health                 data readiness / counts
  GET  /overview               KPIs, direction card, category/city/theme summary
  GET  /jobs                   filterable official hot jobs
  GET  /clusters               five sourcing personas + Boolean search strings
  GET  /agents                 eight agent roles + boundaries
  GET  /playbook               full v1 sourcing playbook
  GET  /evidence               four official sources with quotes + SHA-256
  GET  /optimization           SIM-lite harness eval + improvement memory
  GET  /matches/demo           four SYNTHETIC demo profiles
  POST /match                  score a demo profile (not stored; no PII)
  POST /outcomes/preview       preview a human-review-only v2 proposal
  GET  /outcomes/template      blank outcome template
  GET  /files                  shareable deliverables ledger
  GET  /files/{name}           serve an allow-listed deliverable
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Body, HTTPException, Query
from fastapi.responses import FileResponse

from . import dji_case, harness_lab, sourcing

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dji_hiring"
OUT = ROOT / "deliverables" / "大疆招聘需求案例"
API_VERSION = "talent-1.1"
WARNING = "案例模拟，非大疆官方发布。仅使用 2026-12-22 的官方公开招聘页；15 条热招岗位不等于全部校招/社招岗位；不编造薪资/headcount/学历经验。"

router = APIRouter(prefix="/talent/api", tags=["talent"])


@lru_cache(maxsize=1)
def snapshot() -> dict[str, Any]:
    """Build the read model from data/ (not from browser input)."""
    data, sources = dji_case.load()
    jobs = data["jobs"]
    s = dji_case.summary(jobs)
    card = dji_case.build_direction_card(s)
    pb = sourcing.build_playbook()
    graph = dji_case.graph(jobs)
    demo = sourcing.demo_matches(pb)
    jc: dict[str, dict[str, Any]] = {}
    for c in pb["clusters"]:
        for jid in c["job_ids"]:
            jc[jid] = {"cluster_id": c["id"], "cluster_name": c["name"], "priority": c["priority"]}
    return {"data": data, "sources": sources, "jobs": jobs, "summary": s, "card": card,
            "playbook": pb, "graph": graph, "demo": demo, "job_cluster": jc}


def _jobs_with_cluster() -> list[dict[str, Any]]:
    snap = snapshot()
    out = []
    for job in snap["jobs"]:
        out.append({**job, **snap["job_cluster"][job["job_id"]]})
    return out


def _counts(snap=None) -> dict[str, Any]:
    snap = snap or snapshot()
    s = snap["summary"]
    return {"jobs": s["n_jobs"], "categories": s["n_categories"], "cities": s["n_cities"],
            "clusters": len(snap["playbook"]["clusters"]), "agents": len(snap["playbook"]["agent_roster"]),
            "sources": len(snap["sources"]["sources"]), "graph_nodes": snap["graph"]["counts"]["nodes"],
            "graph_edges": snap["graph"]["counts"]["edges"]}


@router.get("/health")
def health() -> dict[str, Any]:
    snap = snapshot()
    checks = {
        "official_jobs_15": len(snap["jobs"]) == 15,
        "sources_4": len(snap["sources"]["sources"]) == 4,
        "clusters_cover_15": sum(c["n_jobs"] for c in snap["playbook"]["clusters"]) == 15,
        "agents_8": len(snap["playbook"]["agent_roster"]) == 8,
        "no_salary_claims": all("salary" not in j and "headcount" not in j for j in snap["jobs"]),
    }
    return {"ok": all(checks.values()), "api_version": API_VERSION, "counts": _counts(snap), "checks": checks,
            "data_snapshot": snap["sources"]["retrieved_at"]}


@router.get("/overview")
def overview() -> dict[str, Any]:
    snap = snapshot()
    s = snap["summary"]
    themes = [{"name": k, "n": v["n"]} for k, v in sorted(s["themes"].items(), key=lambda kv: -kv[1]["n"])]
    return {
        "ok": True, "api_version": API_VERSION,
        "meta": {"title": "大疆 2027 校招 · 人才寻源台", "case_simulation": True,
                 "warning": WARNING, "retrieved_at": s["retrieved_at"],
                 "scope": "careers.dji.com 2027 拓疆者校招「热招职位」15 条（D01）"},
        "counts": _counts(snap), "kpis": {
            "jobs": s["n_jobs"], "categories": s["n_categories"], "cities": s["n_cities"],
            "ai_titled": s["ai_titled"]["n"], "ai_titled_share": round(s["ai_titled"]["n"] / s["n_jobs"], 3),
            "multi_city_roles": s["multi_city_roles"], "clusters": len(snap["playbook"]["clusters"]),
            "agents": len(snap["playbook"]["agent_roster"]),
        },
        "categories": s["category_counts"], "cities": s["city_counts"], "themes": themes,
        "ai_title": {"n": s["ai_titled"]["n"], "denominator": s["n_jobs"],
                     "definition": s["ai_titled"]["definition"],
                     "beta": s["ai_titled"]["beta_binomial_in_page"],
                     "caveat": s["ai_titled"]["caveat"]},
        "direction_card": snap["card"],
        "playbook": {"id": snap["playbook"]["playbook_id"], "version": snap["playbook"]["version"],
                     "status": snap["playbook"]["status"]},
        "clusters": [{"id": c["id"], "name": c["name"], "priority": c["priority"], "n_jobs": c["n_jobs"]}
                     for c in snap["playbook"]["clusters"]],
        "sources": [{"source_id": src["source_id"], "title": src["title"], "url": src["url"],
                     "retrieved_at": src["retrieved_at"]} for src in snap["sources"]["sources"]],
        "warnings": [WARNING, "没有真实候选人数据；匹配试算只用合成/描述文本，不保存。",
                     "没有真实招聘 Outcome；v1 不宣称已经变准。"],
    }


@router.get("/jobs")
def jobs(category: str = Query("", max_length=32), city: str = Query("", max_length=16),
         q: str = Query("", max_length=80), cluster_id: str = Query("", max_length=40)) -> dict[str, Any]:
    rows = _jobs_with_cluster()
    if category:
        rows = [j for j in rows if j["category"] == category]
    if cluster_id:
        rows = [j for j in rows if j["cluster_id"] == cluster_id]
    if city:
        rows = [j for j in rows if city in j["cities"]]
    if q.strip():
        needle = q.strip().lower()
        rows = [j for j in rows if needle in " ".join([j["title"], j["category"], j["description"],
                                                      " ".join(j["cities"]), j["cluster_name"]]).lower()]
    # facets from the unfiltered frame so the filter bar doesn't collapse after a click
    all_rows = _jobs_with_cluster()
    facets = {
        "categories": [{"name": c["category"], "n": c["n"]} for c in snapshot()["summary"]["category_counts"]],
        "cities": [{"name": c["city"], "n": c["n"]} for c in snapshot()["summary"]["city_counts"]],
        "clusters": [{"id": c["id"], "name": c["name"], "n": c["n_jobs"]} for c in snapshot()["playbook"]["clusters"]],
    }
    return {"ok": True, "total": len(rows), "all_total": len(all_rows),
            "applied": {"category": category, "city": city, "q": q, "cluster_id": cluster_id},
            "facets": facets, "items": rows}


@router.get("/clusters")
def clusters() -> dict[str, Any]:
    pb = snapshot()["playbook"]
    jobs_by_id = {j["job_id"]: j for j in snapshot()["jobs"]}
    out = []
    for c in pb["clusters"]:
        out.append({**c, "jobs": [{"job_id": j, "title": jobs_by_id[j]["title"],
                                   "cities": jobs_by_id[j]["cities"], "url": jobs_by_id[j]["url"]}
                                  for j in c["job_ids"] if j in jobs_by_id]})
    return {"ok": True, "total": len(out), "items": out}


@router.get("/agents")
def agents() -> dict[str, Any]:
    return {"ok": True, "items": snapshot()["playbook"]["agent_roster"]}


@router.get("/playbook")
def playbook() -> dict[str, Any]:
    return {"ok": True, **snapshot()["playbook"]}


@lru_cache(maxsize=1)
def optimization_snapshot() -> dict[str, Any]:
    """Load the SIM-lite pilot; compute in memory if a fresh clone has no state."""
    state = ROOT / "state" / "dji_hiring"
    try:
        report = json.loads((state / "harness_eval_report.json").read_text(encoding="utf-8"))
        memory = json.loads((state / "improvement_memory.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        report, memory = harness_lab.build_pilot()
    return {"report": report, "memory": memory,
            "status": "sim_lite_pilot", "note": "候选不自动生效；需人工复核。未做跨域四臂迁移。"}


@router.get("/optimization")
def optimization() -> dict[str, Any]:
    return {"ok": True, **optimization_snapshot()}


@router.get("/evidence")
def evidence() -> dict[str, Any]:
    src = snapshot()["sources"]
    items = []
    for s in src["sources"]:
        items.append({**s, "official": True})
    return {"ok": True, "retrieved_at": src["retrieved_at"], "items": items,
            "policy": "仅官方一手招聘页；原文 HTML 与 SHA-256 留档；未抓取候选人个人信息。"}


@router.get("/matches/demo")
def matches_demo() -> dict[str, Any]:
    return {"ok": True, "synthetic": True, "items": snapshot()["demo"],
            "warning": "合成画像，仅用来展示匹配器；不是真人，不可用于招聘决定。"}


@router.post("/match")
def match(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    body = payload or {}
    text = str(body.get("profile_text") or "").strip()
    if len(text) < 12:
        raise HTTPException(status_code=422, detail="profile_text 太短（至少 12 个字符）")
    if len(text) > 4000:
        raise HTTPException(status_code=422, detail="profile_text 过长（最多 4000 字符）")
    harness = str(body.get("harness") or "v1")
    if harness not in {"v1", "candidate"}:
        raise HTTPException(status_code=422, detail="harness 只支持 v1 / candidate")
    weight = (optimization_snapshot()["report"]["candidate"]["keyword_weight"]
              if harness == "candidate" else 0.65)
    res = sourcing.match_profile(text, snapshot()["playbook"], keyword_weight=weight)
    return {"ok": True, **res, "stored": False, "harness": harness, "keyword_weight": weight}


@router.post("/outcomes/preview")
def outcomes_preview(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    body = payload or {}
    rows = body.get("rows")
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=422, detail="rows 必须是非空数组")
    try:
        nxt = sourcing.apply_outcomes(snapshot()["playbook"], rows)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"ok": True, "preview": True, "stored": False,
            "proposal": {"version": nxt["version"], "status": nxt["status"],
                          "outcome_learning": nxt["outcome_learning"],
                          "version_history": nxt["version_history"][-1:]},
            "note": "仅试算、不写盘。真实晋升需 n≥5、consent 审计与人工复核。"}


@router.get("/outcomes/template")
def outcomes_template() -> dict[str, Any]:
    return {"ok": True, "template": {
        "note": "真实使用时只填聚合、去标识化、consent_verified 的数字；不要填姓名/联系方式。",
        "rows": [{"outcome_id": "o_001", "cluster_id": "spatial_world", "channel": "RoboMaster",
                  "contacted": 0, "replies": 0, "screens": 0, "interviews": 0, "offers": 0,
                  "accepts": 0, "consent_verified": True, "observed_at": "2026-12-22"}],
    }}


def _file_rows() -> list[dict[str, Any]]:
    if not OUT.is_dir():
        return []
    exts = {".pdf": "PDF", ".png": "PNG", ".json": "JSON", ".md": "MD", ".html": "HTML"}
    rows = []
    for p in sorted(OUT.iterdir(), key=lambda x: x.name):
        if p.is_file() and p.suffix.lower() in exts:
            rows.append({"name": p.name, "title": p.stem, "kind": exts[p.suffix.lower()],
                         "bytes": p.stat().st_size, "url": "/talent/api/files/" + quote(p.name)})
    return rows


@router.get("/files")
def files() -> dict[str, Any]:
    return {"ok": True, "items": _file_rows()}


@router.get("/files/{name}")
def file_download(name: str) -> FileResponse:
    allowed = {p.name for p in OUT.iterdir() if p.is_file()} if OUT.is_dir() else set()
    if name not in allowed:
        raise HTTPException(status_code=404, detail="文件不存在")
    path = (OUT / name).resolve()
    if path.parent != OUT.resolve():
        raise HTTPException(status_code=404, detail="文件不存在")
    media = {".pdf": "application/pdf", ".png": "image/png", ".json": "application/json; charset=utf-8",
             ".md": "text/markdown; charset=utf-8", ".html": "text/html; charset=utf-8"}.get(path.suffix.lower(),
                                                                                           "application/octet-stream")
    return FileResponse(path, media_type=media)
