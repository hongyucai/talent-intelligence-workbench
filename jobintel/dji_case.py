#!/usr/bin/env python3
"""DJI 2027 campus hiring-demand case study (public official pages only).

Produces:
  state/dji_hiring/summary.json      computed descriptive stats + Bayesian note
  state/dji_hiring/direction_card.json
  state/dji_hiring/graph.json
  state/dji_hiring/report.html       4-page A4 case report (exact source quotes)
  deliverables/大疆招聘需求案例/...  copies for sharing

The case is a *simulation*: the request is written as a plausible HR question;
it is NOT an official DJI report and uses only public careers pages retrieved
on 2026-12-22. The 15 jobs are the "hot jobs" listing, not all DJI openings.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from .bayes import beta_binomial

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dji_hiring"
STATE = ROOT / "state" / "dji_hiring"
OUT = ROOT / "deliverables" / "大疆招聘需求案例"
TZ = timezone(timedelta(hours=8))
RETRIEVED = "2026-12-22"

THEMES: list[tuple[str, list[str]]] = [
    ("空间智能 / 3D", ["空间智能", "3DGS", "4DGS", "三维", "定位"]),
    ("端侧 / 嵌入式", ["端侧", "嵌入式", "OS", "NPU", "DSP", "低功耗"]),
    ("软件 / 平台", ["DevOps", "后端", "全栈", "C++", "前端", "软件交付"]),
    ("大模型 / LLM", ["大模型", "LLM", "语言模型"]),
    ("推理部署 / 编译", ["推理", "量化", "蒸馏", "剪枝", "稀疏", "算子", "编译器", "推理图"]),
    ("机器学习 / 多模态", ["机器学习", "多模态", "视觉", "强化学习"]),
    ("Agent / Tool-Use", ["Agent", "Tool-Use", "Planner", "Reasoner"]),
    ("世界模型 / 仿真", ["世界模型", "数字孪生", "仿真", "场景编辑"]),
    ("数据闭环 / 自动标注", ["数据闭环", "自动标注", "数据飞轮", "真值", "主动样本", "长尾"]),
]

AI_TITLE_WORDS = ["算法", "AI", "Agent", "大模型", "智能", "模型", "数据闭环"]


def now() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def load() -> tuple[dict[str, Any], dict[str, Any]]:
    data = json.loads((DATA / "dji_hot_jobs_2026-12-22.json").read_text(encoding="utf-8"))
    sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    return data, sources


def summary(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    cats = Counter(j["category"] for j in jobs)
    cities = Counter(c for j in jobs for c in j["cities"])
    ai_jobs = [j for j in jobs if any(w.lower() in j["title"].lower() for w in AI_TITLE_WORDS)]
    theme_counts = {}
    for name, words in THEMES:
        hits = [j["title"] for j in jobs if any(w.lower() in (j["title"] + " " + j["description"]).lower() for w in words)]
        theme_counts[name] = {"n": len(hits), "jobs": hits}
    city_list = [{"city": c, "n": n, "share_of_jobs": round(n / len(jobs), 3)} for c, n in cities.most_common()]
    cat_order = ["算法", "软件", "嵌入式", "数字化"]
    cat_list = [{"category": c, "n": cats.get(c, 0), "share": round(cats.get(c, 0) / len(jobs), 3)} for c in cat_order if cats.get(c)]
    return {
        "generated_at": now(), "retrieved_at": RETRIEVED, "scope": "careers.dji.com 2027 拓疆者校招「热招职位」15 条（D01）",
        "n_jobs": len(jobs), "n_categories": len(cats), "n_cities": len(cities),
        "category_counts": cat_list, "city_counts": city_list,
        "multi_city_roles": sum(1 for j in jobs if len(j["cities"]) > 1),
        "city_mentions_total": sum(cities.values()),
        "ai_titled": {
            "n": len(ai_jobs), "denominator": len(jobs),
            "titles": [j["title"] for j in ai_jobs],
            "definition": "job title contains any of: " + " / ".join(AI_TITLE_WORDS),
            "beta_binomial_in_page": beta_binomial(len(ai_jobs), len(jobs)),
            "caveat": "Descriptive only: 15 hot jobs are not all openings and not a probability sample.",
        },
        "themes": theme_counts,
        "theme_note": "Keyword co-occurrence in title+description; roles may hit multiple themes; not a taxonomy of all jobs.",
        "missing": ["salary", "headcount", "degree", "years_experience", "all_openings", "internal_org_chart"],
        "sources_count": 4, "official_only": True,
        "fields": ["job_id", "source_id", "title", "category", "cities", "description", "url", "retrieved_at"],
        "jobs": jobs,
    }


def build_direction_card(s: dict[str, Any]) -> dict[str, Any]:
    return {
        "card_id": "dir_dji_campus_2027_v1",
        "created_at": now(), "owner": "案例模拟 · 校招负责人 / HRBP（非大疆内部角色）",
        "question": "2027 届校招，我们应该把招聘叙事和资源押在哪些岗位簇、城市与能力上？30 天内如何验证？",
        "verdict": "conditional", "verdict_label": "条件走",
        "confidence": {
            "page_evidence": "A — 官方一手、15 条热招岗位页面级完整枚举（2026-12-22）",
            "scope_coverage": "C — 只是热招页，不等于全部校招/社招岗位；不是概率抽样",
            "salary": "未评估 — 官方页面未披露，不引用论坛传闻",
            "headcount": "未评估 — 无公开总数，不能推断内部编制",
        },
        "one_liner": "主押「空间智能 / 世界模型 × 端侧 AI / OS / 推理部署 × 数据闭环 / Agent」三组交叉能力；深圳为主，上海、北京补强；把招聘叙事从泛“AI 算法”改成“把 AI 落到真实物理世界”。",
        "evidence": [
            {"claim": "官方 15 个热招岗位以技术研发为主：算法 6、软件 5、嵌入式 3、数字化 1。", "source_ids": ["D01"], "support": "D01 岗位类别计数"},
            {"claim": "11 / 15 个岗位标题直接命中 AI / 算法 / 模型 / 智能 / 数据闭环；页面内 Beta 后验均值 71.9%，95% CrI 48.3–90.3。", "source_ids": ["D01"], "support": "D01 标题；仅本页描述统计，不是总体占比"},
            {"claim": "城市覆盖：深圳 14 / 上海 10 / 北京 8（岗位可多选）；11 / 15 岗位可选多个城市。", "source_ids": ["D01"], "support": "D01 城市标签"},
            {"claim": "空间智能/3D 相关 4 个、端侧/嵌入式 5 个、推理部署/编译 3 个、大模型 3 个、机器学习/多模态 2 个（主题可重叠）。", "source_ids": ["D01"], "support": "D01 标题+简介关键词"},
            {"claim": "数字管理构建者计划直接把“模糊业务直觉”转化为“清晰、可验证、可运行的代码与算法”。", "source_ids": ["D04"], "support": "D04 原文"},
            {"claim": "2027 校招每位同学限投一个职位，招满即止；清晰的岗位簇与叙事选择更关键。", "source_ids": ["D01", "D03"], "support": "D01 说明 + D03 流程"},
        ],
        "options": [
            {"key": "A", "name": "泛 AI 算法岗优先", "fit": "medium", "gain": "认知强、传播简单", "cost": "容易同质化；弱化端侧/空间/数据闭环的差异化"},
            {"key": "B", "name": "三簇并进：空间/世界模型 · 端侧AI/OS · 数据闭环/Agent", "fit": "high", "gain": "和官网热招内容高度一致，能讲清‘AI 在物理世界落地’", "cost": "内容制作与岗位专题更复杂，需要跨团队协作"},
            {"key": "C", "name": "传统软件 / 大前端扩招", "fit": "low", "gain": "招聘供给池更大", "cost": "与热招页的最高信号不够一致；叙事被拉平"},
        ],
        "chosen_option": "B",
        "guardrails": [
            "不编造薪酬、headcount、职级/学历门槛、内部组织信息；官方页面没有的，标未知。",
            "15 条热招岗位是官方页面的“热招”展示，不等于全部校招/社招岗位；不作总体推断。",
            "官方网站是公司自述，不是独立市场调查；结论只适用于 2026-12-22 的公开页面。",
            "不采集候选人姓名、联系方式、简历等个人数据；不做敏感属性歧视。",
            "对外发布前过人工审核；任何招聘决定由人负责。",
        ],
        "leading_indicators": [
            {"metric": "三簇专题页 → 投递转化率", "window": "30天", "note": "需建立基线；看相对变化，不预设数值"},
            {"metric": "三簇投递 → 初筛通过率", "window": "30天", "note": "岗位吸引力/画像清晰度的早期信号"},
            {"metric": "初筛 → 面试通过率 / 面试官匹配度", "window": "30-45天", "note": "避免只看投递量"},
            {"metric": "offer 接受率 / 到岗周期", "window": "持续", "note": "最终质量指标，先建立数据埋点"},
            {"metric": "官方热招页变化", "window": "每周", "note": "若岗位簇变动，重跑本方向卡"},
        ],
        "kill_criteria": [
            "30 天后三簇的合格投递（初筛通过）明显低于其他簇；",
            "官方热招页不再以空间/端侧/数据闭环/Agent 为主要信号；",
            "对外关键表述找不到官方原文支撑；",
            "任何涉及薪酬/headcount 的对外说法被证实不可靠。",
        ],
        "next_actions": [
            {"week": "W1", "action": "对齐“三簇”口径与责任人；建立投递/初筛/面试/offer 的 30 天数据表；", "owner": "校招负责人 + 雇主品牌"},
            {"week": "W2", "action": "上线三篇技术叙事/岗位专题：空间智能、端侧AI/OS、数据闭环+Agent；用真实工程师任务与公开引语。", "owner": "雇主品牌 + 技术团队"},
            {"week": "W3", "action": "做 2 场小规模闭门技术分享/挑战赛，优先触达机器人、三维视觉、编译器、嵌入式实验室与竞赛社群。", "owner": "技术招聘 + 高校关系"},
            {"week": "W4", "action": "复盘投递/初筛/面试漏斗；如果三簇没有显著质量优势，调整叙事或停止；把结果入 AEL/Outcome。", "owner": "Commander / HR 负责人"},
        ],
        "unknowns": [
            "各岗位的实际 headcount、录用优先级与内部组织归属",
            "各岗位的学历/经验门槛、团队规模、面试流程差异",
            "招聘薪资与总包（官方页面未披露；不引用论坛传闻）",
            "不同渠道的候选人转化率、品牌认知变化",
            "15 条热招岗位是否覆盖全部校招岗位（官方页面没有给全量清单）",
        ],
        "non_goals": ["不预测内部战略", "不评价公司", "不生成候选人排名真值", "不做因果归因", "不编造薪资"],
        "methodology": {"commander": "方向卡/正反合", "swarmloop": "三权分置、Agent 分工、AEL Gate",
                        "BEWM": "范围、不确定性、描述性 Beta 后验、停止线", "source_policy": "仅官方一手页"},
    }


def graph(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    def node(i: str, t: str, label: str):
        nodes.append({"id": i, "type": t, "label": label})
    def edge(a: str, b: str, rel: str):
        edges.append({"from": a, "to": b, "relation": rel})
    node("company:dji", "company", "大疆创新 / DJI")
    for sid in ["D01", "D02", "D03", "D04"]:
        node("source:" + sid, "source", sid)
        edge("company:dji", "source:" + sid, "published_by")
    cats = sorted({j["category"] for j in jobs})
    for c in cats:
        node("category:" + c, "job_category", c)
    cities = sorted({c for j in jobs for c in j["cities"]})
    for c in cities:
        node("city:" + c, "city", c)
    for theme, _ in THEMES:
        node("theme:" + theme, "capability_theme", theme)
    for j in jobs:
        nid = "job:" + j["job_id"]
        node(nid, "job", j["title"])
        edge("company:dji", nid, "posts")
        edge(nid, "category:" + j["category"], "in_category")
        for c in j["cities"]:
            edge(nid, "city:" + c, "located_in")
        for theme, words in THEMES:
            if any(w.lower() in (j["title"] + " " + j["description"]).lower() for w in words):
                edge(nid, "theme:" + theme, "mentions_capability")
        edge(nid, "source:D01", "described_in")
    return {"generated_at": now(), "scope": "D01 15 hot jobs",
            "counts": {"nodes": len(nodes), "edges": len(edges),
                       "types": dict(Counter(n["type"] for n in nodes))},
            "nodes": nodes, "edges": edges}


# ---------------------------------------------------------------------------
# 4-page A4 shareable report
# ---------------------------------------------------------------------------
CASE_CSS = r"""
:root{--paper:#F3EFE6;--ink:#0A2035;--muted:#5A6B78;--line:rgba(10,32,53,.16);--navy:#08243D;--blue:#0C4A78;--cyan:#6FCBD6;--amber:#F5BA61;--teal:#0C7769;--rust:#A1512D;
--sans:"PingFang SC","Hiragino Sans GB","Noto Sans CJK SC","Microsoft YaHei",sans-serif;--mono:"SF Mono","JetBrains Mono","Menlo",monospace}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#D9D5CA}
body{font-family:var(--sans);color:var(--ink);-webkit-font-smoothing:antialiased}
.page{zoom:1.18;position:relative;width:672px;height:951px;margin:0 auto 18px;overflow:hidden;background:var(--paper);background-image:radial-gradient(rgba(10,32,53,.07) .6px,transparent .7px);background-size:20px 20px}
.page:first-child{margin-top:0}
.pad{padding:30px 38px 24px}
.brandrow{display:flex;justify-content:space-between;align-items:center;font-size:10px;letter-spacing:.05em;color:#60727E}
.brand{display:flex;align-items:center;gap:7px;font-weight:650;color:#1A4D69}
.brand svg{width:21px;height:21px}
.brand .slash{opacity:.35}
.kicker{font-family:var(--mono);font-size:8px;font-weight:700;letter-spacing:.13em;color:#28708C}
h1{margin:0;font-size:53px;line-height:1.1;letter-spacing:.02em;font-weight:760}
h2{margin:0;font-size:25px;line-height:1.2;letter-spacing:.025em;font-weight:740}
h3{margin:0;font-size:14px;line-height:1.35;font-weight:680;letter-spacing:.02em}
p{margin:0}
.small{font-size:9.5px;line-height:1.65;color:#5D6D78}
.num{font-family:var(--mono);font-weight:750;letter-spacing:-.05em}
.pagehead{display:flex;align-items:flex-end;gap:10px;border-bottom:2px solid #102F46;padding-bottom:11px;margin-bottom:14px}
.pagehead .pn{font-family:var(--mono);font-size:29px;line-height:1;color:#B36629;font-weight:750;letter-spacing:-.05em}
.pagehead .pt{font-family:var(--mono);font-size:7.4px;font-weight:700;letter-spacing:.13em;color:#2A6983;margin-left:auto;padding-bottom:4px}
.pagehead p{font-size:10px;color:#60727D;margin-left:8px;padding-bottom:2px}
/* cover */
.cover{position:relative;overflow:hidden;background:radial-gradient(510px 340px at 94% 20%,rgba(31,116,153,.35),transparent 72%),radial-gradient(440px 350px at 4% 0%,rgba(245,186,97,.09),transparent 75%),linear-gradient(138deg,#05192B 0%,#092640 58%,#0D3A58 100%);color:#EEF5FA;padding:31px 38px 27px}
.cover::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.047) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.047) 1px,transparent 1px);background-size:36px 36px;-webkit-mask-image:linear-gradient(100deg,rgba(0,0,0,.7),rgba(0,0,0,.25) 58%,rgba(0,0,0,.6));mask-image:linear-gradient(100deg,rgba(0,0,0,.7),rgba(0,0,0,.25) 58%,rgba(0,0,0,.6))}
.cover>*{position:relative;z-index:1}
.cover .brandrow{color:#BBD4E3}
.cover .brand{color:#F0F7FB}
.cover .ed{font-family:var(--mono);font-size:7.6px;letter-spacing:.08em;border:1px solid rgba(245,186,97,.42);border-radius:999px;padding:5px 9px;color:#F5BA61}
.cover .kicker{color:#79CBD5;margin-top:42px}
.cover h1{font-size:56px;margin-top:9px;line-height:1.11}
.cover h1 em{font-style:normal;color:#F5BA61}
.cover .lede{font-size:16px;line-height:1.65;color:#BFD6E4;margin-top:13px;max-width:600px}
.hero-say{margin-top:22px;padding:16px 19px 17px;border:1px solid rgba(111,203,214,.28);border-left:3px solid var(--amber);border-radius:0 12px 12px 0;background:rgba(255,255,255,.05)}
.hero-say .hl{font-family:var(--mono);font-size:7.8px;font-weight:700;letter-spacing:.12em;color:#78CAD5;margin-bottom:6px}
.hero-say .quote{font-size:25px;line-height:1.45;letter-spacing:.02em;font-weight:550;color:#F3F8FC}
.hero-say .quote b{color:#F5BA61;font-weight:650}
.hero-metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:19px}
.hm{padding:10px 11px 9px;border:1px solid rgba(255,255,255,.14);border-radius:9px;background:rgba(255,255,255,.045)}
.hm b{display:block;font-family:var(--mono);font-size:25px;line-height:1;font-weight:750;letter-spacing:-.04em;color:#F5BA61}
.hm span{display:block;margin-top:5px;font-size:8.5px;line-height:1.3;color:#B9D0DF}
.cover-direction{margin-top:14px;padding:13px 15px 12px;border-radius:12px;background:rgba(7,28,46,.5);border:1px solid rgba(111,203,214,.23)}
.cd-top{display:flex;justify-content:space-between;align-items:center}
.cd-top .lab{font-family:var(--mono);font-size:7.6px;font-weight:700;letter-spacing:.11em;color:#79CBD5}
.cd-top .verdict{font-size:11px;font-weight:650;color:#F5BA61;border:1px solid rgba(245,186,97,.4);border-radius:999px;padding:4px 10px;background:rgba(245,186,97,.08)}
.cover-direction p{margin-top:6px;font-size:16.5px;line-height:1.55;color:#ECF5FA;letter-spacing:.015em}
.cover-direction p b{color:#F5BA61;font-weight:650}
.cover-direction p em{font-style:normal;color:#9ADDE4}
.cd-tags{display:flex;gap:7px;margin-top:8px;flex-wrap:wrap}
.cd-tags span{font-size:8.3px;line-height:1;color:#BFD9E7;border:1px solid rgba(255,255,255,.16);border-radius:5px;padding:5px 7px}
.cover .foot{display:flex;justify-content:space-between;gap:10px;margin-top:22px;padding-top:9px;border-top:1px solid rgba(255,255,255,.14);font-size:8px;line-height:1.45;color:#92AFC1}
.cover .foot b{color:#C5D8E4;font-weight:500}
.cover-index{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:20px}
.ci{padding:10px 10px 9px;border-top:2px solid rgba(245,186,97,.6);background:rgba(255,255,255,.04);border-radius:0 0 7px 7px}
.ci span{display:block;font-family:var(--mono);font-size:8px;font-weight:700;letter-spacing:.09em;color:#F5BA61}
.ci b{display:block;margin-top:4px;font-size:11px;line-height:1.3;font-weight:620;color:#EEF7FB}
.ci p{margin-top:4px;font-size:8.1px;line-height:1.52;color:#AECBDB}
/* paper pages */
.box{border:1px solid var(--line);border-radius:10px;background:rgba(255,255,255,.55);padding:11px 13px}
.box.green{border-color:rgba(12,119,105,.18);background:rgba(220,235,229,.6)}
.box.warm{border-color:rgba(145,99,33,.2);background:rgba(240,230,213,.7)}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:11px}
.cols3{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}
.callout{border-left:3px solid var(--amber);background:#F5E8CD;padding:8px 10px;border-radius:0 7px 7px 0;font-size:9px;line-height:1.55;color:#5C4527}
.pill{display:inline-flex;align-items:center;padding:3px 7px;border:1px solid currentColor;border-radius:999px;font-size:8px;line-height:1;color:#1A607B;background:rgba(255,255,255,.35);white-space:nowrap}
.kv{display:grid;grid-template-columns:70px 1fr;gap:4px 8px;margin-top:8px;font-size:9.5px;line-height:1.48;color:#425969}
.kv dt{font-weight:650;color:#194962}.kv dd{margin:0}
.flow{display:flex;align-items:center;flex-wrap:wrap;gap:4px;margin:12px 0 13px;font-family:var(--mono);font-size:7.2px;font-weight:600;letter-spacing:.01em;color:#17546D;white-space:nowrap}
.flow span{padding:5px 7px;border:1px solid rgba(20,80,109,.16);border-radius:5px;background:rgba(255,255,255,.53)}
.flow i{font-style:normal;color:#A06A32}
.jobs-board{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}
.jcol{border:1px solid var(--line);border-radius:9px;background:rgba(255,255,255,.5);padding:8px 8px 7px;min-width:0}
.jcol h4{margin:0 0 5px;font-size:10px;color:#155577;display:flex;justify-content:space-between}
.jcol h4 span{font-family:var(--mono);font-size:12px;color:#A35E29}
.job-title{margin:0 0 5px;padding-bottom:5px;border-bottom:1px solid rgba(10,32,53,.1)}
.job-title b{display:block;font-size:8.7px;line-height:1.35;font-weight:650;color:#173B52}
.job-title em{display:block;font-style:normal;font-size:7.5px;line-height:1.35;color:#657986;margin-top:2px}
/* page 3 */
.bars{padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:rgba(255,255,255,.55)}
.barline{display:grid;grid-template-columns:95px 1fr 26px;align-items:center;gap:7px;margin-top:7px;font-size:9px;line-height:1.2;color:#365567}
.barline .track{height:9px;border-radius:5px;background:rgba(20,83,113,.11);overflow:hidden}
.barline .track i{display:block;height:100%;border-radius:5px;background:#1A6888}
.barline b{font-family:var(--mono);font-size:10px;text-align:right;color:#1B4E67}
.barlist{margin:7px 0 0;padding:0;list-style:none}
.insight{padding:11px 12px;border-left:3px solid var(--teal);background:rgba(255,255,255,.5);border-radius:0 8px 8px 0}
.insight b{display:block;font-size:11px;margin-bottom:4px;color:#0C5148}
.insight p{font-size:9px;line-height:1.6;color:#425B5B}
.quote-card{padding:22px 15px 11px;position:relative;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.55);font-size:10px;line-height:1.65;color:#2A4B5F}
.quote-card::before{content:"“";position:absolute;top:0;left:8px;font:700 30px Georgia,serif;color:#C8AD85;line-height:1}
.quote-card .src{display:block;margin-top:5px;font-family:var(--mono);font-size:7.4px;color:#76848C;letter-spacing:.02em}
.quote-card b{font-weight:650;color:#174760}
 /* page 4 */
.outputs{display:grid;grid-template-columns:1fr 1fr;gap:7px 10px;margin-top:10px}
.out{display:grid;grid-template-columns:27px 1fr;gap:8px;padding:8px 9px;border-radius:8px;border:1px solid var(--line);background:rgba(255,255,255,.55)}
.out .on{font-family:var(--mono);font-size:10px;font-weight:750;color:#B7682A}
.out b{display:block;font-size:9.8px;line-height:1.35;font-weight:650;color:#173D54}
.out span{display:block;margin-top:3px;font-size:8.4px;line-height:1.45;color:#5C6E79}
.plan{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:9px}
.week{padding:9px 9px 8px;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.52)}
.week .wk{font-family:var(--mono);font-size:9px;font-weight:700;color:#9A5D22}
.week h4{margin:3px 0 5px;font-size:10px;line-height:1.3;color:#163F56}
.week p{font-size:8.3px;line-height:1.5;color:#536875}
.metricline{display:flex;gap:5px;flex-wrap:wrap;margin-top:5px}
.metricline span{font-size:8px;line-height:1.25;color:#22596D;background:rgba(255,255,255,.56);border:1px solid rgba(26,86,113,.14);border-radius:5px;padding:4px 6px}
.sharebox{padding:13px 15px;border-radius:10px;background:#0B2A45;color:#E9F2F8;margin-top:12px}
.sharebox .lab{font-family:var(--mono);font-size:7.6px;letter-spacing:.12em;font-weight:700;color:#77CAD5}
.sharebox p{font-size:12.3px;line-height:1.55;margin-top:5px;color:#E8F2F8}
.sharebox b{color:#F5BA61;font-weight:600}
.footnote{display:flex;justify-content:space-between;gap:12px;margin-top:11px;padding-top:7px;border-top:1px solid var(--line);font-size:7.8px;line-height:1.5;color:#71808A}
.footnote b{color:#485E6B;font-weight:600}
@media screen{.cover-mode .page:not(.cover),.single-mode .page:not(.active-page){display:none}.cover-mode .page{margin-bottom:0}.single-mode .active-page{margin-bottom:0}}
@page{size:A4 portrait;margin:0}
@media print{html,body{background:#F3EFE6;width:793px}.page{margin:0;break-after:page}.page:last-child{break-after:auto}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def _bar_rows(items: list[tuple[str, int]], max_value: int | None = None, color: str = "") -> str:
    m = max_value or max([n for _, n in items] or [1])
    return "".join(
        f'<div class="barline"><span>{name}</span><span class="track"><i style="width:{max(2, n / m * 100):.1f}%{";background:" + color if color else ""}"></i></span><b>{n}</b></div>'
        for name, n in items
    )


BRAND_SVG = """<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="1" y="1" width="62" height="62" rx="17" fill="#165579"/><polygon points="32,12 49,22 49,42 32,52 15,42 15,22" fill="none" stroke="#EDF6FB" stroke-width="2.6" stroke-linejoin="round"/><circle cx="32" cy="26" r="3.6" fill="#F5BA61"/><circle cx="24.5" cy="38" r="3.2" fill="#EDF6FB"/><circle cx="39.5" cy="38" r="3.2" fill="#EDF6FB"/></svg>"""


def jobs_board(jobs: list[dict[str, Any]]) -> str:
    cat_order = ["算法", "软件", "嵌入式", "数字化"]
    cols = []
    for cat in cat_order:
        js = [j for j in jobs if j["category"] == cat]
        if not js:
            continue
        titles = "".join(
            f'<div class="job-title"><b>{j["title"]}</b><em>{" / ".join(j["cities"])}</em></div>'
            for j in js
        )
        cols.append(f'<div class="jcol"><h4>{cat}<span>{len(js)}</span></h4>{titles}</div>')
    return f'<div class="jobs-board">{"".join(cols)}</div>'


def render(s: dict[str, Any], card: dict[str, Any], gr: dict[str, Any]) -> str:
    b = s["ai_titled"]["beta_binomial_in_page"]
    cat_items = [(x["category"], x["n"]) for x in s["category_counts"]]
    city_items = [(x["city"], x["n"]) for x in s["city_counts"]]
    theme_sorted = sorted(s["themes"].items(), key=lambda kv: -kv[1]["n"])
    theme_items = [(k, v["n"]) for k, v in theme_sorted]
    # all quotes are exact snippets from the official pages, not generated prose
    quotes = """
    <div class="quote-card">“大疆正在为各产品线智能硬件构建&#39;会思考的大脑&#39;——一个能听懂任务、拆解任务、动态编排执行、并在长时序作业中自我纠错的 Agent 系统。”<span class="src">D01 · Agent 智能作业算法工程师</span></div>
    <div class="quote-card">“大疆正在让各产品线智能硬件真正‘看懂’三维物理世界……再到端侧、边侧、云端三层架构下的轻量化部署与持续闭环。”<span class="src">D01 · 空间智能基础模型算法工程师</span></div>
    <div class="quote-card">“将模糊的业务直觉和隐藏在经验中的判断规则，转化为清晰、可验证、可运行的代码与算法。”<span class="src">D04 · 数字管理构建者计划</span></div>
    """
    outputs = [
        ("01", "需求单 / MissionSpec", "把一句“该招什么人”改写成目标、成功标准、非目标、风控与验证窗口。"),
        ("02", "证据包 / Source Pack", "官方链接、原文引语、原文哈希、采集日；每条洞察可以回源。"),
        ("03", "岗位图谱 / Job Capability Graph", "15 岗位 × 4 类别 × 3 城市 × 9 能力主题，节点 / 边可重算。"),
        ("04", "方向卡 / Direction Card", "条件走：三簇并进 + 城市分工 + 反证 / 停手线 / 未知项。"),
        ("05", "招聘叙事 & 内容选题", "“把 AI 落到真实物理世界”三个技术专题：空间/世界模型、端侧AI/OS、数据闭环/Agent。"),
        ("06", "人才匹配原型", "画像 → 岗位簇的向量/结构化匹配 demo；只用于原型，不筛真人。"),
        ("07", "30 天验证实验", "三簇专题页、闭门技术分享/挑战赛、投递/初筛/面试漏斗指标。"),
        ("08", "AEL 门禁与复盘", "证据 / 范围 / 口径 / 合规四道检查；Outcome 回来后修订方向卡。"),
    ]
    outputs_html = "".join(
        f'<div class="out"><span class="on">{n}</span><div><b>{t}</b><span>{d}</span></div></div>'
        for n, t, d in outputs
    )
    plan = [
        ("W1", "对齐三簇", "定口径与责任人；建立投递/初筛/面试/offer 数据表；确认初始基线。"),
        ("W2", "叙事上线", "上线空间智能、端侧AI/OS、数据闭环+Agent 三篇专题；用工程师任务与公开原话。"),
        ("W3", "精准触达", "2 场闭门技术分享或挑战赛；触达三维视觉、机器人、编译器、嵌入式实验室/竞赛社群。"),
        ("W4", "复盘决策", "看三簇合格投递、面试通过、offer接受、周期；无质量优势则调整或停止。"),
    ]
    plan_html = "".join(
        f'<div class="week"><div class="wk">{w}</div><h4>{t}</h4><p>{d}</p></div>' for w, t, d in plan
    )
    jobs_html = jobs_board(s["jobs"])
    return CASE_HTML.replace("@@CSS@@", CASE_CSS).replace("@@BRAND@@", BRAND_SVG).replace(
        "@@CAT_BARS@@", _bar_rows(cat_items, max(cat_items and [n for _, n in cat_items] or [1]), "#1C6C8D")
    ).replace(
        "@@CITY_BARS@@", _bar_rows(city_items, max(n for _, n in city_items), "#0E786C")
    ).replace(
        "@@THEME_BARS@@", _bar_rows(theme_items, max(n for _, n in theme_items), "#A36728")
    ).replace("@@JOBS_BOARD@@", jobs_html).replace("@@QUOTES@@", quotes).replace(
        "@@AI_N@@", str(s["ai_titled"]["n"])
    ).replace("@@N@@", str(s["n_jobs"])).replace("@@MC@@", str(s["multi_city_roles"])).replace(
        "@@BETA_MEAN@@", f"{b['posterior_mean']*100:.1f}%"
    ).replace("@@BETA_CI@@", f"{b['ci95'][0]*100:.1f}–{b['ci95'][1]*100:.1f}%").replace(
        "@@OUTPUTS@@", outputs_html
    ).replace("@@PLAN@@", plan_html).replace("@@NODES@@", str(gr["counts"]["nodes"])).replace(
        "@@EDGES@@", str(gr["counts"]["edges"])
    )


CASE_HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=793">
<title>大疆校招，到底在找什么人？ · 招聘需求案例研究</title><style>@@CSS@@</style></head><body>
<!-- ================= PAGE 1 ================= -->
<section class="page cover">
  <div class="brandrow"><div class="brand">@@BRAND@@<span>人人AI</span><span class="slash">/</span><span>智慧工厂</span></div><span class="ed">案例模拟 · 非官方发布 · 2026-12-22</span></div>
  <div class="kicker">DJI CAMPUS HIRING / 2027 “拓疆者” / PUBLIC-EVIDENCE CASE</div>
  <h1>大疆校招，<br><em>到底在找什么人？</em></h1>
  <p class="lede">把 15 个官方热招岗位，跑一遍「需求 → 证据 → 洞察 → 行动」的招聘智能闭环。</p>
  <div class="hero-say"><div class="hl">如果只读一句</div><div class="quote">大疆在找的，不是“只会写代码的人”，<br>而是<b>能把 AI 落到真实物理世界的人</b>。</div></div>
  <div class="hero-metrics">
    <div class="hm"><b>15</b><span>官方“热招职位”<br>2027 校招页面</span></div>
    <div class="hm"><b>4</b><span>岗位类别<br>算法·软件·嵌入式·数字化</span></div>
    <div class="hm"><b>@@AI_N@@ / @@N@@</b><span>岗位标题命中<br>AI/算法/模型/智能/数据闭环</span></div>
    <div class="hm"><b>14</b><span>岗位可选深圳<br>上海 10 · 北京 8</span></div>
  </div>
  <div class="cover-direction">
    <div class="cd-top"><span class="lab">COMMANDER / 方向卡 · 条件走</span><span class="verdict">建议 · 先验证再放大</span></div>
    <p>主押三组交叉能力：<b>空间智能 / 世界模型 · 端侧 AI / OS · 数据闭环 / Agent</b>；<em>深圳为主，上海、北京补强。</em></p>
    <div class="cd-tags"><span>页面证据 A</span><span>全量校招 待验证</span><span>薪资 不判断</span><span>headcount 未知</span><span>仅 15 条热招岗位</span></div>
  </div>
  <div class="cover-index">
    <div class="ci"><span>P1 / VERDICT</span><b>先看方向卡</b><p>三组交叉能力、城市分工，以及哪些话现在不能说。</p></div>
    <div class="ci"><span>P2 / ASK + EVIDENCE</span><b>需求怎么提</b><p>MissionSpec + 官方来源 + 15 个热招岗位清单。</p></div>
    <div class="ci"><span>P3 / INSIGHT</span><b>数据变洞察</b><p>类别 / 城市 / 能力主题 + 贝叶斯区间 + 证据边界。</p></div>
    <div class="ci"><span>P4 / OUTPUT + ACTION</span><b>能交付什么</b><p>8 类产出物 + 30 天验证计划 + 停手线。</p></div>
  </div>
  <div class="foot"><div><b>先看边界：</b>不是大疆官方报告；仅依据 careers.dji.com 公开招聘页（采集于 2026-12-22）；15 条“热招岗位”不等于全部校招/社招岗位。</div><div><b>SwarmLoop</b> × AEL × BEWM<br>4 页案例 · 可以发给朋友</div></div>
</section>

<!-- ================= PAGE 2 ================= -->
<section class="page pad">
  <div class="pagehead"><span class="pn">01</span><h2>需求提出 → 数据获取</h2><span class="pt">FROM ASK TO EVIDENCE</span></div>
  <p class="small">这不是“先抓一堆数据再找结论”，而是先有可证伪的问题，再拿证据。下面的需求单是<strong>案例模拟</strong>，不是大疆内部需求。</p>
  <div class="cols2" style="margin-top:11px">
    <div class="box warm">
      <div class="kicker" style="color:#996025">MISSION SPEC / 需求单（模拟）</div>
      <dl class="kv">
        <dt>请求人</dt><dd>校招负责人 / HRBP（模拟）</dd>
        <dt>问题</dt><dd>2027 届校招，该把招聘叙事和资源押在哪些岗位簇、城市与能力上？30 天内如何验证？</dd>
        <dt>成功标准</dt><dd>逐条分析官方热招岗位；每个判断可回源；产出 3 个方向与可验证的 30 天行动。</dd>
        <dt>非目标</dt><dd>不预测 headcount / 薪资 / 内部战略；不收集候选人个人信息；不把典型样本当总体。</dd>
        <dt>风险</dt><dd>R0 只读研究；对外发布前必须人工确认。</dd>
      </dl>
    </div>
    <div class="box green">
      <div class="kicker" style="color:#0C6A5E">SOURCE PACK / 官方证据</div>
      <div class="small" style="margin-top:6px"><b>D01 热招职位</b> · 15 条岗位、4 类、城市标签与简介；页面：“2027 拓疆者校招网申进行中，仅允许投递 1 次。”<br>
      <b>D02 校园招聘</b> · 2027 项目 2026-06-25 开启；数字管理计划 2026-08-07 开启。<br>
      <b>D03 校招流程</b> · “每位同学限投递一个职位”；初筛/面试/结果反馈时间窗。<br>
      <b>D04 数字管理计划</b> · 把业务直觉转成“可验证、可运行的代码与算法”。</div>
      <div class="small" style="margin-top:6px;color:#4B7066">全部解析自 careers.dji.com（2026-12-22）；官网自述，不是独立调查。</div>
    </div>
  </div>
  <div class="flow"><span>Commander</span><i>→</i><span>MissionSpec</span><i>→</i><span>数据管家</span><i>→</i><span>岗位图谱</span><i>→</i><span>市场分析</span><i>→</i><span>AEL Gate</span><i>→</i><span>方向卡</span><i>→</i><span>Outcome</span></div>
  <div style="display:flex;justify-content:space-between;align-items:baseline"><h3>官方热招岗位清单 · 2027 拓疆者校招</h3><span class="small">D01 · 15 条 · 原标题与城市标签直接保留</span></div>
  @@JOBS_BOARD@@
  <div class="callout" style="margin-top:11px"><b>数据范围：</b>15 条热招岗位是官方页面展示，不代表全部岗位；官方页未披露：薪资、headcount、学历/经验门槛。因此本案例不产出这些结论，也不引用论坛/传闻。原始页面 HTML、SHA-256、引语与 URL 保存在 data/dji_hiring/。</div>
  <div class="footnote"><span><b>采集：</b>2026-12-22 · careers.dji.com 的 4 个公开页面（无登录）</span><span><b>处理：</b>官方 HTML → 15 条岗位 JSON → 词频/城市/主题统计 → 图谱 @@NODES@@ 节点 / @@EDGES@@ 边</span></div>
</section>

<!-- ================= PAGE 3 ================= -->
<section class="page pad">
  <div class="pagehead"><span class="pn">02</span><h2>数据怎么变成洞察</h2><span class="pt">FROM EVIDENCE TO DIRECTION</span></div>
  <div class="cols2">
    <div class="bars"><h3>岗位类别 · 15 条热招岗位</h3>@@CAT_BARS@@<p class="small" style="margin-top:7px">算法 6 + 嵌入式 3 + 2 个 AI 软件平台（AI DevOps / AI全栈）= 11/15 条与 AI/算法/模型/智能/数据闭环直接相关。</p></div>
    <div class="bars"><h3>城市覆盖 · 岗位可多选</h3>@@CITY_BARS@@<p class="small" style="margin-top:7px">@@MC@@/@@N@@ 条岗位可选多个城市；深圳出现在 14/15 条中，是绝对主场，上海、北京是重要卫星节点。</p></div>
  </div>
  <div class="box" style="margin-top:10px"><h3>能力主题 · 关键词共现（岗位可命中多个主题）</h3>@@THEME_BARS@@<p class="small" style="margin-top:5px">从 15 条官方简介原文中做关键词命中：空间/3D、端侧/嵌入式、软件/平台、大模型、推理/编译、机器学习/多模态、Agent、世界模型、数据闭环。是内容信号，不是岗位分类的互斥拆分。</p></div>
  <div class="cols3" style="margin-top:10px">
    <div class="insight"><b>01 · 不只是“算法岗”</b><p>大疆在招的是把 AI 做成系统的人：算法 + 端侧部署/OS + 软件平台 + 数据闭环。岗位之间是一条从模型到真实世界的链。</p></div>
    <div class="insight"><b>02 · 物理世界是差异化</b><p>“空间智能”“世界模型”“3DGS/4DGS”“实飞测试”等词把大疆和泛互联网算法岗区分开：模型要能被看到、被验证、被部署。</p></div>
    <div class="insight"><b>03 · 数字管理是隐藏信号</b><p>数字管理构建者计划直接把“经验直觉”翻译成“可验证、可运行的代码与算法”——和我们的可验证奖励 / 世界模型叙事同频。</p></div>
  </div>
  <div class="cols3" style="margin-top:10px">@@QUOTES@@</div>
  <div class="box" style="margin-top:10px;background:rgba(221,235,245,.7)">
    <div style="display:flex;justify-content:space-between;gap:10px;align-items:baseline"><h3>贝叶斯怎么用（只在本页面内）</h3><span class="pill">Beta-Binomial · n=15</span></div>
    <p class="small" style="margin-top:5px">“标题命中 AI 相关”的岗位为 @@AI_N@@/@@N@@。用 Jeffreys Beta(.5,.5) 先验，本页内后验均值 <b>@@BETA_MEAN@@</b>，95% 可信区间 <b>@@BETA_CI@@</b>。这不是总体占比、不是预测、更不是因果；只是把 15 条小样本的不确定性摆在台面上，并提醒“11/15 是页面事实，不是大疆内部真相”。</p>
  </div>
  <div class="callout" style="margin-top:9px"><b>不能从这 15 条推出：</b>整体招聘规模、薪酬、录取难度、学历门槛、各部门优先级、内推效果。要回答这些，需要用户授权的 ATS 漏斗数据与真实 Outcome。</div>
</section>

<!-- ================= PAGE 4 ================= -->
<section class="page pad">
  <div class="pagehead"><span class="pn">03</span><h2>系统能交付什么，30 天怎么验证</h2><span class="pt">FROM DIRECTION TO ACTION</span></div>
  <p class="small">用这套系统，招聘需求不只是一篇“分析报告”，而是一组可以被 Agent 接手、被 AEL 核对、被 30 天结果修正的交付物。</p>
  <div class="outputs">@@OUTPUTS@@</div>
  <h3 style="margin-top:13px">30 天验证实验 · 只做可回滚的小步</h3>
  <div class="plan">@@PLAN@@</div>
  <div class="cols2" style="margin-top:10px">
    <div class="box green"><h3>领先指标（先建基线，再看相对变化）</h3><div class="metricline"><span>三簇专题页 → 投递率</span><span>投递 → 初筛通过率</span><span>初筛 → 面试通过率</span><span>offer 接受率 / 到岗周期</span><span>每簇面试官匹配度</span><span>官方热招页变化</span></div><p class="small" style="margin-top:6px">诊断：如果只涨投递不涨初筛，是叙事/岗位画像问题；只涨初筛不涨面试，是能力门槛或筛选口径问题；offer 接受低，是整体体验/竞争问题。</p></div>
    <div class="box warm"><h3>停手线 / 失败条件</h3><p class="small" style="margin-top:5px">① 30 天后三簇的合格投递明显低于其他簇；② 官方热招页的岗位簇发生明显变化；③ 对外说法找不到官方原文；④ 涉及薪资/headcount 的声称不可靠。触发任一：停用/修订方向卡，重新采集。</p><p class="small" style="margin-top:6px">护栏：不编造、不外推、不泄露候选人信息；对外发布由人确认。</p></div>
  </div>
  <div class="sharebox"><div class="lab">FORWARDABLE / 给朋友的一句话</div><p>我用大疆 2027 校招官网的 15 个热招岗位跑了一遍“招聘需求洞察系统”：这轮校招最鲜明的信号不是泛招程序员，而是围绕<b>空间智能/世界模型、端侧 AI/OS、数据闭环/Agent</b>，找能把 AI 落到真实物理世界的人。这套系统能从一句需求，一直产出证据包、岗位图谱、方向卡和 30 天验证计划。</p></div>
  <div class="footnote"><span><b>本案例不是大疆官方报告。</b>仅使用 2026-12-22 公开的 4 个官网页面（sha256 留档）；15 条热招岗位 ≠ 全部招聘；官方页面未披露薪资/headcount/学历经验，本案例不编造、不推断。</span><span><b>人人AI · 智慧工厂</b><br>SwarmLoop × AEL × BEWM / 案例模拟</span></div>
</section>
<script>
const qp=new URLSearchParams(location.search);
if(qp.get('cover')==='1')document.body.classList.add('cover-mode');
if(qp.get('page')){document.body.classList.add('single-mode');const target=Number(qp.get('page'));[...document.querySelectorAll('.page')].forEach((p,i)=>{if(i+1===target)p.classList.add('active-page');});}
</script>
</body></html>"""


def main() -> None:
    data, sources = load()
    jobs = data["jobs"]
    s = summary(jobs)
    card = build_direction_card(s)
    gr = graph(jobs)
    STATE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (STATE / "summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    (STATE / "direction_card.json").write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    (STATE / "graph.json").write_text(json.dumps(gr, ensure_ascii=False, indent=2), encoding="utf-8")
    html = render(s, card, gr)
    (STATE / "report.html").write_text(html, encoding="utf-8")
    shutil.copyfile(STATE / "report.html", OUT / "大疆招聘需求案例.html")
    print(json.dumps({"jobs": s["n_jobs"], "categories": s["category_counts"], "cities": s["city_counts"],
                      "ai_titled": s["ai_titled"]["n"], "beta": s["ai_titled"]["beta_binomial_in_page"],
                      "graph": gr["counts"]}, ensure_ascii=False, indent=2))
    print("report:", STATE / "report.html")


if __name__ == "__main__":
    main()
