"""DJI public-page case: evidence integrity, small stats, direction card, HTML."""
from __future__ import annotations

from collections import Counter

from jobintel import dji_case


def test_dji_official_jobs_shape():
    data, sources = dji_case.load()
    jobs = data["jobs"]
    assert data["source_id"] == "D01" and len(jobs) == 15
    assert Counter(j["category"] for j in jobs) == Counter({"算法": 6, "软件": 5, "嵌入式": 3, "数字化": 1})
    assert len({j["title"] for j in jobs}) == 15
    assert all(j["source_id"] == "D01" and j["url"].startswith("https://apply.careers.dji.com/") for j in jobs)
    assert len(sources["sources"]) == 4
    assert all(len(s.get("sha256", "")) == 64 for s in sources["sources"])
    # official page never claims salary/headcount: do not invent those fields
    assert all("salary" not in j and "headcount" not in j for j in jobs)


def test_dji_summary_and_bayesian_note():
    data, _ = dji_case.load()
    s = dji_case.summary(data["jobs"])
    assert s["n_jobs"] == 15 and s["n_categories"] == 4 and s["n_cities"] == 3
    cities = {x["city"]: x["n"] for x in s["city_counts"]}
    assert cities == {"深圳": 14, "上海": 10, "北京": 8}
    assert s["ai_titled"]["n"] == 11
    b = s["ai_titled"]["beta_binomial_in_page"]
    assert b["posterior_mean"] == 0.7188
    assert b["ci95"][0] < b["ci95"][1]
    assert s["themes"]["空间智能 / 3D"]["n"] == 4
    assert s["themes"]["端侧 / 嵌入式"]["n"] == 5
    assert "salary" in s["missing"]


def test_dji_graph_direction_and_report():
    data, _ = dji_case.load()
    s = dji_case.summary(data["jobs"])
    card = dji_case.build_direction_card(s)
    g = dji_case.graph(data["jobs"])
    assert card["verdict"] == "conditional" and card["chosen_option"] == "B"
    assert any("15 条热招岗位" in x for x in card["guardrails"])
    assert card["kill_criteria"] and card["leading_indicators"]
    assert g["counts"]["nodes"] == 36 and g["counts"]["edges"] == 107
    html = dji_case.render(s, card, g)
    assert "大疆校招" in html and "11 / 15" in html and "不是大疆官方报告" in html
    assert "空间智能" in html and "贝叶斯怎么用" in html
    assert "薪酬、headcount" in html or "薪资、headcount" in html
