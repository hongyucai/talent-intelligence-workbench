#!/usr/bin/env python3
"""Talent sourcing playbook for the DJI case — consent-first, no private scraping.

Answer to "能帮他们找到这些人吗？":
- NOW: produce a public talent map, 5 role personas, boolean/search queries, channel
  calendar, outreach + interview kit, opt-in intake schema, explainable matcher,
  AEL gates and an outcome-driven playbook revision loop.
- LATER (with authorization/consent): intake real candidates, match and run funnel.
- NEVER by this code: scrape private résumés/contact lists, infer protected traits,
  send messages without a human/authorized recruiter, or promise a hire.

Outputs:
  state/dji_hiring/sourcing_playbook.json    reusable, versioned playbook (v1)
  state/dji_hiring/sourcing_matches_demo.json  synthetic demo matches (not real people)
  state/dji_hiring/project_record.json        project memory: inputs, outputs, lessons
  state/dji_hiring/sourcing_report.html       3-page A4 sourcing pack
  state/dji_hiring/sourcing_outcomes_template.json
"""
from __future__ import annotations

import copy
import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from .bayes import beta_binomial
from .dji_case import CASE_CSS, BRAND_SVG, ROOT, OUT, STATE, load as load_dji, summary as dji_summary
from .vector import cosine, embed

SRC_OUT = OUT
TZ = timezone(timedelta(hours=8))


def now() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


# Primary cluster mapping is our sourcing interpretation of the 15 official hot jobs.
# (Official categories remain in D01; overlap is allowed in the capability themes.)
CLUSTERS: list[dict[str, Any]] = [
    {
        "id": "spatial_world", "name": "空间智能 / 世界模型", "priority": "核心",
        "job_titles": ["空间智能基础模型算法工程师", "世界模型算法工程师"],
        "summary": "让智能硬件看懂三维物理世界：3D 重建、可控数字孪生与闭环仿真。",
        "signals": ["3DGS/4DGS · NeRF", "多视图几何 · SLAM", "C++/PyTorch/CUDA", "空间基础模型 · 场景编辑", "log2world · 强化学习仿真"],
        "channels": ["三维视觉 / 图形学 / 机器人 / 具身智能实验室", "CVPR/ICCV/ECCV/SIGGRAPH/ICRA/IROS/CoRL 公开论文线索", "3DGS/NeRF/SLAM 开源项目（公开渠道）", "RoboMaster/机器人类竞赛（官方有专属通道）"],
        "query": '("3DGS" OR "4DGS" OR "NeRF" OR "SLAM" OR "多视图几何" OR "世界模型" OR "空间智能") AND ("C++" OR "PyTorch" OR "CUDA")',
        "proof": ["3D 重建/世界模型项目", "论文/专利或开源 repo", "仿真→实机 demo", "可复现的误差指标"],
        "interview": ["3DGS 与 NeRF 的取舍", "场景重建到部署的误差/约束", "sim-to-real 的 gap 与验证"],
    },
    {
        "id": "edge_ai_os", "name": "端侧 AI / OS / 推理部署", "priority": "核心",
        "job_titles": ["大模型推理部署算法工程师", "空间智能 OS 工程师", "空间智能应用开发工程师", "端侧 AI 系统工程师"],
        "summary": "把模型压进真实设备的功耗/时延/内存预算：算子、编译、OS、BSP、NPU/DSP。",
        "signals": ["量化/剪枝/蒸馏 · 推理图", "TensorRT/ONNX/TVM/MLIR", "C++/Linux/RTOS/BSP", "NPU/DSP/异构计算", "内存/时延/功耗 profiling"],
        "channels": ["嵌入式 / 操作系统 / 编译器 / 高性能计算实验室", "电子设计/智能车/操作系统/编译器类竞赛", "Linux/RTOS/推理框架开源社区（公开渠道）", "芯片/终端厂商与终端侧推理项目"],
        "query": '("TensorRT" OR "ONNX" OR "MLIR" OR "TVM" OR "NPU" OR "DSP" OR "RTOS" OR "BSP") AND ("量化" OR "蒸馏" OR "推理" OR "端侧" OR "嵌入式")',
        "proof": ["真实设备上的推理优化", "kernel/compiler/RTOS/BSP 项目", "端侧功耗/时延/内存报告", "可运行的开源 PR"],
        "interview": ["算子融合和量化误差", "内存带宽与端侧 profiling", "OS 调度与系统故障定位"],
    },
    {
        "id": "data_loop_agent", "name": "数据闭环 / Agent", "priority": "核心",
        "job_titles": ["Agent 智能作业算法工程师", "机器学习算法工程师", "数据闭环与自动标注算法工程师"],
        "summary": "让模型在长时序任务里会规划、调用工具、自我纠错；让真实回传数据变成训练燃料。",
        "signals": ["Planner/Reasoner · Tool-Use", "主动学习 · 自动标注", "数据质量 · 长尾挖掘", "多模态 · 强化学习", "真值生成 · 数据飞轮"],
        "channels": ["Agent / 多模态 / 大模型 / 数据引擎实验室", "NeurIPS/ICML/ICLR/CVPR/ACL/EMNLP 公开论文线索", "GitHub 上的 Agent/主动学习/标注项目（公开渠道）", "算法竞赛/开源社区"],
        "query": '("数据飞轮" OR "主动学习" OR "自动标注" OR "长尾" OR "Tool-Use" OR "Planner" OR "Reasoner" OR "VLA") AND ("Agent" OR "大模型" OR "强化学习")',
        "proof": ["Agent/工具调用任务评测", "自动标注/数据闭环 demo", "长尾主动采样报告", "防作弊与 eval 设计"],
        "interview": ["长时序任务失败与恢复", "工具调用的评测与安全", "自动标注质量评估", "数据飞轮如何防作弊"],
    },
    {
        "id": "ai_platform", "name": "AI 软件 / 平台底座", "priority": "支撑",
        "job_titles": ["后端开发工程师（深圳）", "AI DevOps 工程师", "AI全栈开发工程师（深圳）", "C++开发工程师（北京）", "大前端开发工程师"],
        "summary": "把 AI 能力变成研发和产品的基础设施：系统设计、跨端体验、工程效率。",
        "signals": ["C++/后端/前端", "DevOps/云原生", "AI 工具链/Agent 平台", "系统设计/性能优化", "跨端体验/质量"],
        "channels": ["计算机/软件工程实验室", "开源贡献（公开渠道）、ACM/ICPC、黑客松", "校园技术社团与工程实践社区"],
        "query": '("DevOps" OR "后端" OR "全栈" OR "C++" OR "前端") AND ("AI" OR "云原生" OR "平台" OR "工程效能")',
        "proof": ["高可用系统或平台项目", "性能/稳定性指标", "开发工具/Agent 平台项目", "开源 PR"],
        "interview": ["系统设计/故障定位", "工程效率与 AI 工具链", "跨端与质量保证"],
    },
    {
        "id": "digital_builder", "name": "数字管理构建者", "priority": "特殊计划",
        "job_titles": ["数字管理研发工程师（深圳）"],
        "summary": "把业务经验变成规则、模型和可验证代码：研发/供应链/营销/服务。",
        "signals": ["运筹优化 · 供应链", "需求预测 · 库存/分仓/路线规划", "SQL/Python/数据分析", "业务建模/咨询", "AI 工具使用"],
        "channels": ["工业工程/运筹/管理科学/统计/计算机交叉背景", "企业数字化/咨询/供应链实习", "官方说明：理工科背景优先"],
        "query": '("运筹优化" OR "供应链" OR "库存分配" OR "路线规划" OR "需求预测" OR "工业工程") AND ("Python" OR "SQL" OR "数据分析")',
        "proof": ["优化/预测项目", "业务建模与数据分析报告", "实际降本提效案例", "可验证的规则/代码"],
        "interview": ["业务问题抽象成模型", "规则如何验证", "跨团队推动与落地"],
    },
]

AGENTS: list[dict[str, str]] = [
    {"id": "sourcing_strategist", "name": "寻源策略师", "owns": "岗位簇 → 人才画像 → 寻源 Brief", "not": "不直接联系候选人，不承诺 headcount"},
    {"id": "channel_scout", "name": "渠道侦察", "owns": "公开实验室/会议/竞赛/开源/活动地图", "not": "不抓私域联系方式和私人群组"},
    {"id": "candidate_intake", "name": "自荐 / 内推入口", "owns": "候选人主动提交、明示同意、撤回", "not": "不替候选人填表，不擅存简历"},
    {"id": "match_agent", "name": "匹配 Agent", "owns": "技能/项目/城市/意向的可解释匹配", "not": "不用性别/年龄等敏感属性，不自动拒绝"},
    {"id": "outreach_writer", "name": "触达文案 Agent", "owns": "经授权的招聘方话术、活动邀约", "not": "不冒充大疆 HR，不群发骚扰"},
    {"id": "interview_designer", "name": "面试设计 Agent", "owns": "岗位簇的题单、评分 rubric、追问", "not": "不产生最终录用决定"},
    {"id": "auditor", "name": "招聘审计 Agent", "owns": "来源/同意/PII/公平/口径 Gate", "not": "不写结论，不替人签字"},
    {"id": "outcome_analyst", "name": "结果分析 Agent", "owns": "漏斗、校准、Playbook 版本建议", "not": "无真实 Outcome 不自改权重或宣称有效"},
]

OUTCOME_FIELDS = ["outcome_id", "cluster_id", "channel", "contacted", "replies", "screens", "interviews", "offers", "accepts", "consent_verified", "observed_at"]


def _cluster_jobs(jobs: list[dict[str, Any]], names: list[str]) -> list[dict[str, Any]]:
    return [j for j in jobs if j["title"] in names]


def build_playbook() -> dict[str, Any]:
    d, sources = load_dji()
    jobs = d["jobs"]
    s = dji_summary(jobs)
    clusters = []
    for c in CLUSTERS:
        js = _cluster_jobs(jobs, c["job_titles"])
        clusters.append({**c, "job_ids": [j["job_id"] for j in js], "n_jobs": len(js)})
    covered = {j for c in clusters for j in c["job_ids"]}
    assert len(covered) == 15, (len(covered), covered)
    return {
        "playbook_id": "playbook_dji_campus_2027_sourcing_v1", "version": 1, "status": "draft_for_human_review",
        "created_at": now(), "based_on": {"direction_card": "dir_dji_campus_2027_v1", "summary_date": "2026-12-22"},
        "goal": "在获得授权/候选人同意的前提下，把公开人才地图 → 自荐/内推 → 匹配 → 面试验证 → Outcome 学成一条可执行、可回滚的招聘寻源链路。",
        "scope": "大疆 2027 拓疆者校招热招岗位的寻源作战包（方法演示，不是大疆内部流程）",
        "clusters": clusters,
        "channels": [
            {"channel": "官方校园招聘 / 2027 拓疆者", "evidence": ["D01", "D02", "D03"], "note": "官方说明 2027 校招 2026-06-25 开启，每位同学限投一个职位"},
            {"channel": "RoboMaster / RC 专属招聘通道", "evidence": ["D02"], "note": "官方校园页显示 RoboMaster 专属招聘通道，面向 RM/RC 参赛队员，全年开放"},
            {"channel": "实习生招聘", "evidence": ["D02"], "note": "官方校园页显示实习生招聘全年开放"},
            {"channel": "学术会议 / 论文作者（公开线索）", "evidence": [], "note": "仅用公开论文题名/作者主页等专业信息，不抓取私人邮箱；由授权招聘方按平台规则联系"},
            {"channel": "开源社区 / 公开 PR（按平台规则）", "evidence": [], "note": "只识别公开技术贡献；禁止自动群发/人肉/抓取联系方式"},
            {"channel": "高校实验室 / 竞赛 / 技术社团", "evidence": [], "note": "通过公开活动、讲座、挑战赛吸引主动报名"},
            {"channel": "员工内推 / 校友推荐", "evidence": [], "note": "候选人知情同意后进入统一入口"},
        ],
        "agent_roster": AGENTS,
        "intake_contract": {
            "required_fields": ["consent", "target_cluster", "years_experience", "education_level", "skills", "projects", "preferred_city", "contact_channel"],
            "consent_required": True,
            "purpose": "仅用于本招聘项目的匹配、联系与跟进",
            "data_minimization": "不收集身份证号、婚育、宗教、性取向、健康状况等与岗位无关的信息；不保存原始上传件超过约定保留期",
            "withdrawal": "候选人可随时要求撤回同意与删除数据",
            "automation_rule": "系统只做匹配/建议；任何拒绝都必须人工复核，并保留申诉渠道",
            "prohibited": ["未授权抓取简历/通讯录/私群", "买卖简历", "自动群发", "敏感属性推断", "伪造薪资/headcount/内推承诺"],
        },
        "outcome_schema": {"fields": OUTCOME_FIELDS, "consent_required": True,
                           "note": "每个 outcome 必须 consent_verified=true；无真实 outcome 时，Playbook 不升级权重。"},
        "learning_policy": {
            "method": "Beta-Binomial on replies/contacted by cluster×channel after consent_verified outcomes; report posterior mean + 95% CI; no automatic priority change without human review.",
            "minimum_n": 5,
            "human_review_required": True,
            "allowed_to_change": ["channel notes", "outreach variants", "priority hints in future versions"],
            "not_allowed_auto_change": ["ethical/consent rules", "AEL gates", "job evidence", "discrimination safeguards"],
        },
        "version_history": [{"version": 1, "at": now(), "reason": "initial playbook from direction card + 15 official hot jobs"}],
    }


DEMO_PROFILES: list[dict[str, str]] = [
    {"demo_id": "synthetic_spatial", "label": "合成画像 · 空间智能", "text": "多视图几何 3DGS 4DGS NeRF SLAM C++ PyTorch CUDA 三维重建 机器人 世界模型 仿真 实验室 论文"},
    {"demo_id": "synthetic_edge", "label": "合成画像 · 端侧AI/OS", "text": "Linux RTOS BSP TensorRT ONNX NPU DSP 量化 蒸馏 C++ 端侧 嵌入式 推理 编译器 内存 时延 功耗"},
    {"demo_id": "synthetic_agent", "label": "合成画像 · 数据闭环/Agent", "text": "数据飞轮 自动标注 主动学习 长尾 数据质量 大模型 Agent Tool-Use Planner Reasoner 多模态 强化学习 评测"},
    {"demo_id": "synthetic_digital", "label": "合成画像 · 数字管理", "text": "运筹优化 供应链 需求预测 库存分配 路线规划 SQL Python 数据分析 业务建模 咨询 数字化"},
]

DEMO_MATCH_TERMS: dict[str, list[str]] = {
    "spatial_world": ["3dgs", "4dgs", "nerf", "slam", "多视图", "cuda", "pytorch", "三维重建", "世界模型", "仿真"],
    "edge_ai_os": ["linux", "rtos", "bsp", "tensorrt", "onnx", "npu", "dsp", "量化", "蒸馏", "编译器", "端侧", "嵌入式", "推理", "内存", "时延", "功耗"],
    "data_loop_agent": ["数据飞轮", "自动标注", "主动学习", "长尾", "数据质量", "大模型", "agent", "tool-use", "planner", "reasoner", "多模态", "强化学习", "评测"],
    "ai_platform": ["devops", "后端", "全栈", "c++", "前端", "云原生", "平台", "工程效能"],
    "digital_builder": ["运筹", "供应链", "需求预测", "库存", "路线规划", "sql", "python", "数据分析", "业务建模", "咨询", "数字化"],
}


def score_profile(profile_text: str, playbook: dict[str, Any],
                  keyword_weight: float = 0.65) -> list[dict[str, Any]]:
    """Score a *demo* profile against cluster descriptions. No storage, no PII use."""
    d, _ = load_dji()
    titles = {j["title"]: j for j in d["jobs"]}
    profile_text = str(profile_text or "")
    pv = embed(profile_text)
    scores = []
    for c in playbook["clusters"]:
        docs = (c["name"] + " " + c["summary"] + " " + " ".join(c["signals"]) + " " +
                " ".join(titles[t]["description"] for t in c["job_titles"] if t in titles))
        sim = cosine(pv, embed(docs))
        hits = [t for t in DEMO_MATCH_TERMS[c["id"]] if t.lower() in profile_text.lower()]
        hit_score = min(1.0, len(hits) / 5.0)
        w = max(0.0, min(1.0, float(keyword_weight)))
        combined = round(w * hit_score + (1.0 - w) * max(0.0, sim), 4)
        scores.append({"cluster_id": c["id"], "cluster_name": c["name"], "score": combined,
                       "keyword_hit_score": hit_score, "matched_terms": hits, "vector_similarity": sim,
                       "evidence": f"画像命中 {len(hits)} 个信号词：{', '.join(hits) or '无'}",
                       "note": "仅 demo：非真人，不用于招聘决定"})
    scores.sort(key=lambda x: -x["score"])
    return scores


def match_profile(profile_text: str, playbook: dict[str, Any],
                  keyword_weight: float = 0.65) -> dict[str, Any]:
    scores = score_profile(profile_text, playbook, keyword_weight=keyword_weight)
    return {"top_cluster": scores[0], "all_scores": scores,
            "synthetic_demo": True, "not_stored": True,
            "warning": "仅用于合成/公开描述的试算；不要粘贴真实简历或联系方式；不保存输入。"}


def demo_matches(playbook: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for p in DEMO_PROFILES:
        scores = score_profile(p["text"], playbook)
        out.append({"demo_id": p["demo_id"], "label": p["label"], "profile_text": p["text"],
                    "top_cluster": scores[0], "all_scores": scores})
    return out


def apply_outcomes(playbook: dict[str, Any], outcomes: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a proposed next version. Never changes gates; needs human review.

    Every row must be consent_verified and aggregated (no personal identifiers).
    """
    if not outcomes:
        raise ValueError("no outcomes")
    groups: dict[tuple[str, str], dict[str, int]] = {}
    valid_ids = {c["id"] for c in playbook["clusters"]}
    for r in outcomes:
        missing = [k for k in ["cluster_id", "channel", "contacted", "replies", "consent_verified"] if k not in r]
        if missing:
            raise ValueError("outcome missing: " + ",".join(missing))
        if not r["consent_verified"]:
            raise ValueError("outcome without consent_verified=true is rejected")
        if r["replies"] > r["contacted"]:
            raise ValueError("replies > contacted")
        if r["cluster_id"] not in valid_ids:
            raise ValueError("unknown cluster_id: " + str(r["cluster_id"]))
        if any(int(r[k]) < 0 for k in ["contacted", "replies"]):
            raise ValueError("negative count")
        key = (str(r["cluster_id"]), str(r["channel"]))
        g = groups.setdefault(key, {"contacted": 0, "replies": 0})
        g["contacted"] += int(r["contacted"])
        g["replies"] += int(r["replies"])
    nxt = copy.deepcopy(playbook)
    nxt["version"] = int(playbook.get("version", 1)) + 1
    nxt["status"] = "proposed_for_human_review"
    nxt["version_history"] = list(playbook.get("version_history", [])) + [
        {"version": nxt["version"], "at": now(), "reason": "outcome-based proposal; requires human review before use"}]
    nxt["outcome_learning"] = []
    for (cid, channel), g in groups.items():
        b = beta_binomial(g["replies"], g["contacted"])
        nxt["outcome_learning"].append({"cluster_id": cid, "channel": channel, **g, "reply_rate_posterior": b,
                                         "note": "insufficient data" if g["contacted"] < 5 else "human review required before priority change"})
    return nxt


def build_project_record(playbook: dict[str, Any]) -> dict[str, Any]:
    return {
        "project_id": "dji_campus_2027_sourcing", "project_type": "enterprise_hiring_sourcing",
        "created_at": now(), "status": "playbook_draft",
        "request": "以类似大疆校招的需求为起点，沉淀一个可复用的人才寻源项目模板。",
        "inputs": ["data/dji_hiring/dji_hot_jobs_2026-12-22.json", "state/dji_hiring/direction_card.json"],
        "artifacts": ["state/dji_hiring/sourcing_playbook.json", "state/dji_hiring/sourcing_report.html",
                      "deliverables/大疆招聘需求案例/大疆人才寻源作战包-3页.pdf",
                      "docs/39-从招聘洞察到人才寻源-项目沉淀.md",
                      "data/playbooks/enterprise_hiring_sourcing_v1.json"],
        "outcomes": [],
        "lessons": [
            {"lesson": "招聘洞察 ≠ 人才名单；先把岗位簇翻译成画像、布尔搜索与渠道地图，再用 consent-first 入口收人。", "status": "adopt"},
            {"lesson": "没有候选人授权/ATS 数据时，答案必须是“不能直接给真人名单”，并说明需要什么授权。", "status": "adopt"},
            {"lesson": "官方招聘页是 company self-description；Sourcing 推断必须与官方事实分开标注。", "status": "adopt"},
            {"lesson": "每个项目留下一版 Playbook + Outcome schema + 测试，下一轮只改可回滚的字段。", "status": "adopt"},
        ],
        "next_cel": ["接入用户授权/候选人自荐数据", "设置 funnel 埋点", "30 天后运行 apply_outcomes", "人工审核 v2"],
        "not_verified": ["真实候选人数据", "真实招聘转化", "渠道转化率", "对大疆内部招聘流程的影响"],
    }


def _cluster_html(c: dict[str, Any], jobs: list[dict[str, Any]]) -> str:
    titles = " / ".join(c["job_titles"])
    signals = "".join(f"<span>{s}</span>" for s in c["signals"])
    channels = "".join(f"<li>{x}</li>" for x in c["channels"])
    return f'''<div class="cluster-card"><div class="cc-head"><span class="pill">{c["priority"]}</span><b>{c["name"]}</b><em>{c["n_jobs"]} 个热招岗位</em></div>
      <div class="cc-sub">{titles}</div><div class="cc-signals">{signals}</div><div class="cc-bottom"><div><b>去哪找（公开线索）</b><ul>{channels}</ul></div><div class="cc-query"><b>布尔搜索起点</b><code>{c["query"]}</code><p><b>看什么证据：</b>{' · '.join(c["proof"])}</p></div></div></div>'''


def render_sourcing(playbook: dict[str, Any], demo: list[dict[str, Any]]) -> str:
    d, _ = load_dji()
    jobs = d["jobs"]
    cluster_html = "".join(_cluster_html(c, jobs) for c in playbook["clusters"])
    agents_html = "".join(f'<div class="agent-card"><div class="aid">{a["id"]}</div><b>{a["name"]}</b><p>{a["owns"]}</p><span>✕ {a["not"]}</span></div>' for a in playbook["agent_roster"])
    checks = ["官方证据可回源", "候选人明示同意", "最小化个人信息", "不做敏感属性歧视", "不伪造薪资/headcount", "人工复核才放行", "Outcome 可回放"]
    checks_html = "".join(f"<span>{x}</span>" for x in checks)
    demo_one = demo[0]["top_cluster"]
    return (SOURCING_HTML.replace("@@CSS@@", SOURCING_CSS).replace("@@BRAND@@", BRAND_SVG)
            .replace("@@CLUSTERS@@", cluster_html).replace("@@AGENTS@@", agents_html)
            .replace("@@CHECKS@@", checks_html).replace("@@DEMO@@", f'示例：空间智能画像 → {demo_one["cluster_name"]}（score={demo_one["score"]}；仅合成 demo）')
            .replace("@@HISTORY@@", str(len(playbook["version_history"]))))


SOURCING_CSS = CASE_CSS + r"""
.sourcing-hero h1{font-size:43px;line-height:1.12;margin-top:8px}
.sourcing-hero .sub{font-size:14px;line-height:1.5;color:#516A78;margin-top:8px}
.sourcing-hero .sub b{color:#0A665B;font-weight:650}
.pillars{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:13px}
.pillar{padding:10px 11px 9px;border:1px solid var(--line);border-radius:9px;background:rgba(255,255,255,.55)}
.pillar h3{font-size:11px;margin-bottom:5px;color:#17536C}
.pillar.ok{background:rgba(220,235,229,.73);border-color:rgba(12,119,105,.18)}
.pillar.ok h3{color:#0A685B}.pillar.warn{background:rgba(241,231,214,.8);border-color:rgba(145,99,33,.18)}.pillar.warn h3{color:#8D5B22}.pillar.no{background:rgba(240,223,215,.62);border-color:rgba(160,66,37,.18)}.pillar.no h3{color:#8F4229}
.pillar ul{margin:0;padding-left:12px}.pillar li{font-size:8.5px;line-height:1.55;color:#4C626E;margin:3px 0}
.sourcing-loop{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin-top:11px;font-size:7.5px;font-weight:650;color:#15516B;white-space:nowrap}
.sourcing-loop span{border:1px solid rgba(20,80,109,.16);border-radius:5px;padding:5px 7px;background:rgba(255,255,255,.55)}
.sourcing-loop i{color:#A46A2D;font-style:normal}
.agent-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:8px}
.agent-card{padding:8px 9px 7px;border:1px solid rgba(12,70,108,.12);border-radius:8px;background:rgba(255,255,255,.55)}
.agent-card .aid{font-family:var(--mono);font-size:6.8px;color:#2A6B83;letter-spacing:.03em;overflow-wrap:anywhere;line-height:1.25}
.agent-card b{display:block;margin-top:2px;font-size:11px;color:#123E56}
.agent-card p{margin:3px 0 4px;font-size:8.1px;line-height:1.45;color:#46606E}
.agent-card span{display:block;font-size:7.5px;line-height:1.35;color:#9A4B2D}
.answer-bar{margin-top:12px;padding:11px 13px;border-radius:9px;background:#0B2A45;color:#E6F0F7}
.answer-bar .k{font-family:var(--mono);font-size:7.3px;letter-spacing:.11em;color:#7ACBD5;font-weight:700}
.answer-bar p{font-size:13px;line-height:1.55;margin-top:4px}
.answer-bar b{color:#F5BA61;font-weight:600}
.cluster-card{margin-top:4px;padding:6px 10px 6px;border:1px solid var(--line);border-radius:9px;background:rgba(255,255,255,.55)}
.cc-head{display:flex;align-items:center;gap:7px}
.cc-head b{font-size:13px;color:#123C55}.cc-head em{margin-left:auto;font-style:normal;font-family:var(--mono);font-size:7.5px;color:#72828C}
.cc-sub{font-size:8.2px;line-height:1.45;color:#687B86;margin-top:3px}
.cc-signals{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
.cc-signals span{font-size:7.7px;color:#1C5872;border:1px solid rgba(24,85,112,.15);background:rgba(255,255,255,.45);border-radius:4px;padding:3px 5px;line-height:1}
.cc-bottom{display:grid;grid-template-columns:1fr 1.15fr;gap:10px;margin-top:4px}
.cc-bottom b{font-size:8px;color:#1D4F68}
.cc-bottom ul{margin:2px 0 0;padding-left:11px}.cc-bottom li{font-size:7.8px;line-height:1.36;color:#4B616E}
.cc-query code{display:block;margin-top:3px;padding:4px 5px;background:#0D2B44;color:#C9E5EC;border-radius:4px;font-family:var(--mono);font-size:6.8px;line-height:1.45;overflow-wrap:anywhere}
.cc-query p{font-size:7.7px;line-height:1.45;color:#546A77;margin-top:4px}
.week4{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:8px}
.w4{padding:9px;border-radius:8px;border:1px solid var(--line);background:rgba(255,255,255,.55)}
.w4 em{font-family:var(--mono);font-size:8px;font-style:normal;font-weight:700;color:#A05C22}
.w4 b{display:block;font-size:10px;margin:3px 0 4px;color:#18425A}.w4 p{font-size:8.1px;line-height:1.5;color:#536875}
.gatechips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.gatechips span{font-size:7.8px;line-height:1.2;color:#1A5B70;background:rgba(255,255,255,.55);border:1px solid rgba(22,86,110,.14);border-radius:4px;padding:4px 6px}
.learning{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:9px}
.learnbox{padding:10px 11px;border-radius:9px;border:1px solid var(--line);background:rgba(255,255,255,.55)}
.learnbox b{display:block;font-size:10px;color:#18425A}.learnbox p{font-size:8.4px;line-height:1.55;color:#526976;margin-top:4px}
.learnbox code{background:#E9E5DB;padding:1px 3px;border-radius:3px;font-size:7.5px}
.outro{margin-top:10px;padding:10px 12px;border-radius:9px;background:#0B2A45;color:#E8F2F8;font-size:11px;line-height:1.55}
.outro b{color:#F5BA61}
.asset-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:7px}
.asset{padding:8px 9px 7px;border:1px solid var(--line);border-radius:7px;background:rgba(255,255,255,.55)}
.asset code{display:block;font-family:var(--mono);font-size:7px;line-height:1.4;color:#1C6078;overflow-wrap:anywhere}
.asset b{display:block;margin-top:3px;font-size:8.6px;line-height:1.4;color:#173E55}
.asset span{display:block;margin-top:3px;font-size:7.8px;line-height:1.45;color:#5D6E78}
"""


SOURCING_HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=793"><title>大疆人才寻源作战包 · 能帮他们找到这些人吗？</title><style>@@CSS@@</style></head><body>
<!-- PAGE 1 -->
<section class="page pad sourcing-hero">
  <div class="brandrow"><div class="brand">@@BRAND@@<span>人人AI</span><span class="slash">/</span><span>智慧工厂</span></div><span class="ed" style="font-family:var(--mono);font-size:7px;color:#8C99A0">SOURCING PLAYBOOK · 2026-12-22</span></div>
  <div class="kicker" style="margin-top:27px">FROM HIRING INSIGHT TO TALENT SOURCING / CONSENT-FIRST</div>
  <h1>能帮他们找到<br>这些人吗？</h1>
  <p class="sub"><b>能帮到“人才地图 → 搜索 → 自荐/内推 → 匹配 → 面试验证 → Outcome”这一整段；</b><br>不能绕过同意，直接把私人简历库或联系方式交出去。</p>
  <div class="pillars">
    <div class="pillar ok"><h3>现在就能做</h3><ul><li>5 条人才画像与能力词典</li><li>布尔搜索词 × 渠道地图</li><li>候选人自荐/内推入口契约</li><li>可解释匹配 + 面试 rubric</li><li>触达文案 + 漏斗指标</li><li>AEL 合规门禁 + Outcome 学习</li></ul></div>
    <div class="pillar warn"><h3>需要授权 / 前提</h3><ul><li>候选人明示同意或被授权数据</li><li>ATS / CRM 或自建 consent 数据表</li><li>由招聘方/授权 HR 对外联系</li><li>岗位 headcount 与面试流程由人给</li><li>渠道活动与隐私条款需审</li></ul></div>
    <div class="pillar no"><h3>不会做 / 不能承诺</h3><ul><li>不抓私域简历、通讯录、私人群组</li><li>不买卖简历、不人肉、不自动群发</li><li>不编造薪资/headcount/内推承诺</li><li>不按性别/年龄等敏感属性筛人</li><li>不保证“找到”或“录用”</li></ul></div>
  </div>
  <div class="sourcing-loop"><span>公开人才地图</span><i>→</i><span>自荐 / 内推</span><i>→</i><span>明示同意</span><i>→</i><span>可解释匹配</span><i>→</i><span>面试验证</span><i>→</i><span>Offer</span><i>→</i><span>Outcome</span><i>→</i><span>Playbook vN</span></div>
  <h3 style="margin-top:15px">智能体能做哪些事 · 8 个岗位角色</h3>
  <div class="agent-grid">@@AGENTS@@</div>
  <div class="answer-bar"><div class="k">SHORT ANSWER / 一句话</div><p>我们不是直接交出一串简历；而是把 <b>“找谁、去哪找、如何合规触达、怎么验证、如何越做越准”</b> 做成一套可运行、可学习的系统。</p></div>
  <div class="footnote" style="margin-top:12px"><span><b>边界：</b>本 Playbook 为案例模拟，不代表大疆官方招聘流程；候选人数据必须经同意后进入。</span><span>人人AI · 智慧工厂<br>SwarmLoop / AEL / BEWM</span></div>
</section>

<!-- PAGE 2 -->
<section class="page pad">
  <div class="pagehead"><span class="pn">01</span><h2>五条人才画像 · 去哪里找</h2><span class="pt">PERSONAS &amp; SOURCING MAP</span></div>
  <p class="small">画像由 15 个官方热招岗位（D01）按能力主题推演，<b>不是大疆官方招聘标准</b>；搜索词是公开人才信号的起点，不是用来抓取个人联系方式。主题可重叠；人数是我们建议的寻源重点，不是官方 headcount。</p>
  @@CLUSTERS@@
  <div class="footnote"><span><b>用法：</b>3 个核心簇做叙事与渠道，平台簇保障工程底座，数字管理簇做差异化；所有候选人先走自荐/内推/授权入口。官方通道：RoboMaster/RC、实习生、2027 拓疆者校招。</span><span>@@DEMO@@</span></div>
</section>

<!-- PAGE 3 -->
<section class="page pad">
  <div class="pagehead"><span class="pn">02</span><h2>怎么开始，怎么越用越会</h2><span class="pt">03 / 30-DAY SOURCING &amp; LEARNING LOOP</span></div>
  <p class="small">不先做“全员简历抓取”。先做一个 30 天、可回滚的 consent-first 寻源实验：只以公开内容和候选人主动同意为入口。</p>
  <div class="week4">
    <div class="w4"><em>W1 / SETUP</em><b>口径与入口</b><p>确认 5 画像/3 核心簇；上线自荐+内推表单（同意、用途、期限、撤回）；建漏斗指标与基线；指定 human owner。</p></div>
    <div class="w4"><em>W2 / MAP</em><b>公开人才地图</b><p>按簇列实验室/会议/竞赛/开源/活动；发布 3 篇技术叙事；RoboMaster/实习生通道导流。只做公开线索，不抓私人联系。</p></div>
    <div class="w4"><em>W3 / CONNECT</em><b>授权的轻触达</b><p>由招聘方发出活动邀请/内容；候选人主动报名后才入库。2 场闭门分享或挑战赛，以学习意愿为第一信号。</p></div>
    <div class="w4"><em>W4 / REVIEW</em><b>漏斗与校准</b><p>看每簇有效自荐、同意率、初筛/面试通过、周期。若某簇无合格池，改画像/渠道或停；把数据写成 Outcome。</p></div>
  </div>
  <div class="learning">
    <div class="learnbox"><b>Consent-first 数据流</b><p>候选人主动提交 → 明示同意（仅限本招聘项目）→ 最小字段 → 仅授权 HR 可见 → 匹配建议 → 候选人可撤回/删除 → 到期清理。<b>不做</b>：未同意采集、自动外呼、把匹配当录用决定。</p><div class="gatechips">@@CHECKS@@</div></div>
    <div class="learnbox"><b>Playbook 怎么“越用越会”</b><p>v1 是依据 15 条官方热招岗位的初始 Playbook（当前 <b>无真实 Outcome，不升级</b>）。当 30 天漏斗回来：<code>contacted → replies → screens → interviews → offers → accepts</code> 聚合成匿名 Outcome → Beta 后验 → 人工审 → v2。只用允许的结论，不改 consent/AEL 门槛。</p><p>入口：<code>python3 -m jobintel.sourcing --outcomes outcomes.json</code>（需要真实同意数据；无数据时只输出 v1）。</p></div>
  </div>
  <h3 style="margin-top:15px">本轮不是一次性回答：沉淀成项目资产</h3>
  <div class="asset-grid">
    <div class="asset"><code>sourcing_playbook.json</code><b>v1 · 5 条画像</b><span>8 个 Agent 分工、consent 契约、outcome schema、版本历史。</span></div>
    <div class="asset"><code>sourcing_outcomes_template.json</code><b>漏斗最小心跳</b><span>contacted → replies → screens → interviews → offers → accepts；必须 consent_verified。</span></div>
    <div class="asset"><code>apply_outcomes()</code><b>安全学习入口</b><span>按 cluster×channel 做 Beta 后验；n&lt;5 标 insufficient；v2 只提案，人审才生效。</span></div>
    <div class="asset"><code>tests/test_sourcing.py</code><b>护栏有测试</b><span>无同意不接收、replies≤contacted、敏感属性不参与；无真实数据仍不宣称有效。</span></div>
  </div>
  <div class="learning" style="margin-top:9px">
    <div class="learnbox"><b>下一轮 v1 → v2 怎么改</b><p>① 真实 Outcome 按 cluster × channel 聚合，先过 consent 审计；② 每个数字来自招聘系统/活动后台，不手填拍脑袋；③ <code>apply_outcomes</code> 只产 <b>proposal</b>：Beta 后验 + 95% CI，样本 n&lt;5 标 insufficient；④ 人审后只改渠道笔记/触达变体/优先级，不改 consent 与 AEL Gate。</p></div>
    <div class="learnbox"><b>这个项目给系统留下的可复用经验</b><p>① 先有需求卡与证据，再谈找真人；② 没授权/没同意 → 输出缺口与下一步数据请求，而不是名单；③ 每次项目都落 <code>playbook + outcome template + tests</code>，下次从模板起稿；④ “变准”只能由可回放的 Outcome 证明，不能由 Agent 自说自话。</p></div>
  </div>
  <div class="callout" style="margin-top:8px"><b>泛化模板 enterprise_hiring_sourcing_v1：</b>DemandSpec → RolePersonas → SourcingMap → ConsentIntake → ExplainableMatch → InterviewRubric → OutcomeLedger → PlaybookVersion。<b>换公司/岗位只换数据与权重；consent、隐私、敏感属性与 AEL 门槛不换。</b></div>
  <div class="outro"><b>给朋友的一句话：</b>这套系统不能替你偷偷“搜到简历”，但它能把大疆这类招聘需求变成一张可执行的人才地图：先找对人群，再让对的人主动来；用同意、证据和 Outcome 让寻源越来越准。</div>
  <div class="footnote"><span><b>状态：</b>v1 是 draft_for_human_review；缺真实候选人数据与真实招聘 Outcome。</span><span>3 页寻源作战包 · 2026-12-22<br>人人AI · 智慧工厂</span></div>
</section>
<script>
const qp=new URLSearchParams(location.search);
if(qp.get('page')){document.body.classList.add('single-mode');const n=Number(qp.get('page'));[...document.querySelectorAll('.page')].forEach((p,i)=>{if(i+1===n)p.classList.add('active-page')});}
</script>
</body></html>"""


def main(outcomes_path: str | None = None) -> int:
    playbook = build_playbook()
    demo = demo_matches(playbook)
    STATE.mkdir(parents=True, exist_ok=True)
    SRC_OUT.mkdir(parents=True, exist_ok=True)
    (STATE / "sourcing_playbook.json").write_text(json.dumps(playbook, ensure_ascii=False, indent=2), encoding="utf-8")
    (STATE / "sourcing_matches_demo.json").write_text(json.dumps(demo, ensure_ascii=False, indent=2), encoding="utf-8")
    (STATE / "project_record.json").write_text(json.dumps(build_project_record(playbook), ensure_ascii=False, indent=2), encoding="utf-8")
    tmpl = {"generated_at": now(), "note": "Fill with aggregate, consent_verified, de-identified numbers only; no PII.",
            "rows": [{"outcome_id": "o_001", "cluster_id": "spatial_world", "channel": "RoboMaster", "contacted": 0, "replies": 0,
                      "screens": 0, "interviews": 0, "offers": 0, "accepts": 0, "consent_verified": True, "observed_at": RETRIEVED}]}
    (STATE / "sourcing_outcomes_template.json").write_text(json.dumps(tmpl, ensure_ascii=False, indent=2), encoding="utf-8")
    html = render_sourcing(playbook, demo)
    (STATE / "sourcing_report.html").write_text(html, encoding="utf-8")
    (SRC_OUT / "大疆人才寻源作战包.html").write_text(html, encoding="utf-8")
    (SRC_OUT / "大疆校招-人才寻源Playbook.json").write_text(json.dumps(playbook, ensure_ascii=False, indent=2), encoding="utf-8")
    (SRC_OUT / "大疆校招-人才画像匹配demo.json").write_text(json.dumps(demo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"playbook": playbook["playbook_id"], "version": playbook["version"], "clusters": [(c["name"], c["n_jobs"]) for c in playbook["clusters"]],
                      "agents": len(playbook["agent_roster"]), "demo_top": [(d["demo_id"], d["top_cluster"]["cluster_name"], d["top_cluster"]["vector_similarity"]) for d in demo]}, ensure_ascii=False, indent=2))
    if outcomes_path:
        data = json.loads(Path(outcomes_path).read_text(encoding="utf-8"))
        nxt = apply_outcomes(playbook, data.get("rows", []))
        (STATE / "sourcing_playbook_next.json").write_text(json.dumps(nxt, ensure_ascii=False, indent=2), encoding="utf-8")
        print("proposed next version ->", STATE / "sourcing_playbook_next.json")
    return 0


RETRIEVED = "2026-12-22"

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--outcomes", default=None)
    args = ap.parse_args()
    raise SystemExit(main(args.outcomes))
