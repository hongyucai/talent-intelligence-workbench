# Talent Intelligence Workbench

[![CI](https://github.com/hongyucai/talent-intelligence-workbench/actions/workflows/ci.yml/badge.svg)](https://github.com/hongyucai/talent-intelligence-workbench/actions/workflows/ci.yml)

### 大疆 2027 校招 · 招聘寻源台

**从 15 条官方热招岗位，到 5 条人才画像、8 个智能体，再到一套 consent-first 的寻源 Playbook。**

> 把“他们在找什么人”做成可运行、可核对、可验证的工作台：需求 → 证据 → 岗位图谱 → 人才画像 → 渠道/搜索词 → 匹配试算 → Outcome → Playbook v2。
>
> **案例模拟 · 非大疆官方发布。** 仅使用 careers.dji.com 2026-12-22 的 4 个公开页面；没有候选人 PII，没有真实招聘 Outcome。

![Talent Intelligence Workbench](deliverables/大疆招聘需求案例/招聘寻源台-总览.png)

## 这是什么

一个独立可运行的招聘寻源项目：

- **官方证据**：15 条 2027 “拓疆者”热招岗位，4 个官方页面，原文引语 + 采集日 + SHA-256
- **需求图谱**：4 个岗位类别、3 城、9 个能力主题；页面内 Beta(0.5, 0.5) 后验 11/15 → 71.9%（95% CrI 48.3–90.3%）
- **5 条人才画像**：空间智能/世界模型、端侧 AI/OS、数据闭环/Agent、AI 软件平台、数字管理构建者
- **寻源地图**：每条画像都有信号词、公开渠道、布尔搜索串、证据与面试追问
- **8 个智能体**：寻源策略 / 渠道侦察 / 自荐入口 / 匹配 / 触达 / 面试设计 / 审计 / 结果分析
- **试算台**：合成画像匹配 + consent 的聚合 Outcome 预览 → v2 提案
- **边界**：不抓私域简历、不买卖简历、不自动群发、不按敏感属性筛人；无授权不提供真人名单

## Quick start

```bash
git clone https://github.com/hongyucai/talent-intelligence-workbench.git
cd talent-intelligence-workbench
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
# 打开 http://127.0.0.1:8000/talent  ·  http://127.0.0.1:8000/docs
```

或者：

```bash
python3 -m app.main
```

无需 Node 构建；前端是原生 JS + CSS。API 文档由 FastAPI 自动生成（`/docs`）。

## 六个界面

| 界面 | 你能做什么 |
|---|---|
| **01 总览** | 方向卡「条件走」、4 个 KPI、招聘结构图、系统链路、下一步入口 |
| **02 岗位图谱** | 15 条官方岗位、类别/城市/主题条形图；按类别/画像/城市/关键词筛选；点卡看 JD 原文与官方链接 |
| **03 画像与渠道** | 5 条画像卡、布尔搜索串一键复制、8 个 Agent 的能做/不能做、consent 边界 |
| **04 试算台** | 合成画像匹配（Top 5 分数 + 命中信号）；Outcome → v2 提案（Beta 后验，**只预览、不写盘**） |
| **05 证据与交付** | 4 个官方来源、引语、SHA-256；18 个交付文件下载 |
| **06 优化回路** | SIM-lite harness eval：14→15、LOO 15/15、P1 尝试记录、gates；候选不自动生效 |

![试算台](deliverables/大疆招聘需求案例/招聘寻源台-试算台.png)

![SIM-lite 优化回路](deliverables/大疆招聘需求案例/招聘寻源台-优化回路.png)

## 后端 API

统一前缀 `/talent/api`。读取官方公开快照 + `jobintel/sourcing.py` 的 consent-first Playbook：

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 数据就绪检查（15 jobs / 4 sources / 5 clusters / 8 agents） |
| GET | `/overview` | 方向卡、KPI、类别、城市、能力主题、Beta 后验 |
| GET | `/jobs?category=&city=&q=&cluster_id=` | 过滤后的 15 条岗位 + facets |
| GET | `/clusters` | 5 条画像 + jobs + 布尔搜索串 + 渠道 |
| GET | `/agents` | 8 个智能体 + `owns` / `not` |
| GET | `/playbook` | 完整 v1 Playbook（含 consent 契约） |
| GET | `/evidence` | D01–D04 官方来源、引语、SHA-256 |
| GET | `/matches/demo` | 4 个**合成**画像 demo |
| POST | `/match` | `{profile_text}` → 5 条画像分数（不存；非真人） |
| POST | `/outcomes/preview` | `{rows:[…]}` → v2 proposal（只预览、不写盘） |
| GET | `/outcomes/template` | consent 聚合模板 |
| GET | `/files` · `/files/{name}` | 交付文件清单 / 白名单下载 |

样例：

```bash
curl -s http://127.0.0.1:8000/talent/api/overview | python3 -m json.tool | head
curl -s http://127.0.0.1:8000/talent/api/jobs?category=算法 | python3 -m json.tool | head
curl -s -X POST http://127.0.0.1:8000/talent/api/match \
  -H 'content-type: application/json' \
  -d '{"profile_text":"3DGS 4DGS NeRF SLAM C++ PyTorch CUDA 三维重建 世界模型"}' | python3 -m json.tool
```

## 数据与边界

- **来源**：`careers.dji.com` 的 4 个公开页（2026-12-22）：
  [热招职位](https://careers.dji.com/zh-CN/campus/hot-jobs) ·
  [校园招聘](https://careers.dji.com/zh-CN/campus) ·
  [校招流程](https://careers.dji.com/zh-CN/campus/recruitment) ·
  [数字管理构建者计划](https://careers.dji.com/zh-CN/campus/digital-recruitment)
- 15 条“热招职位”只是该页面的热招列表，**不是全部校招/社招岗位**，也不是随机样本。
- 官方页面是公司自述，不是独立市场调查；薪资、headcount、学历经验门槛未披露 → 保持未知。
- 匹配 demo 是**合成画像**，不是真人；不用于招聘决定；不保存输入。
- **没有真实候选人数据，没有真实招聘 Outcome** → v1 仍是 `draft_for_human_review`。
- 真实落地需要：授权 headcount/面试流程、候选人明示同意的自荐入口、30 天匿名聚合 Outcomes。

更多： [`docs/39 · 从招聘洞察到人才寻源`](docs/39-从招聘洞察到人才寻源-项目沉淀.md) ·
[`docs/40 · 招聘寻源台前后端升级`](docs/40-招聘寻源台-前后端升级.md) ·
[`docs/41 · SIM 论文对比`](docs/41-SIM论文对比与设计启示.md) · [`docs/42 · SIM-lite 落地报告`](docs/42-SIM-lite落地报告.md) · [`docs/methods.md`](docs/methods.md) ·
[数据与来源](data/dji_hiring/sources.json)

## 仓库结构

```
app/main.py                 独立 FastAPI 入口（/ /talent /health /docs）
jobintel/
  dji_case.py               15 条岗位统计、方向卡、图谱、4 页报告
  sourcing.py               5 条画像、8 个 Agent、Outcome 学习
  talent_api.py             /talent/api/* 路由
  bayes.py · vector.py       Beta 后验 / 128 维确定性向量
web/talent/                 六段式前端（无构建步骤）
data/dji_hiring/            官方快照、原文 HTML、sources.json
data/playbooks/             enterprise_hiring_sourcing_v1 通用模板
deliverables/大疆招聘需求案例/  4 页洞察、3 页寻源作战包、1 页速览、数据与截图
docs/                       方法与前后端说明
tests/                      21 个 pytest 用例
.github/workflows/ci.yml    GitHub Actions
```

## 验证

```bash
python3 -m pytest -q
```

- API、过滤、consent gate、文件白名单、OpenAPI；浏览器 CDP 实测筛选、JD 弹层、匹配、Outcome 预览
- 全量测试通过；`/talent` 无外部 CDN，favicon 200
- 截图：`deliverables/大疆招聘需求案例/招聘寻源台-总览.png` / `招聘寻源台-试算台.png`

## 方法

- **AEL / SwarmLoop**：证据 → 结论 → Gate → Outcome；三权分置，不让人审被绕过
- **BEWM**：先验有来源、后验有区间、校准有记录、决策有约束
- **consent-first**：候选人主动提交/明示同意 → 最小字段 → 只给授权 HR → 可撤回/删除
- **项目型学习**：`apply_outcomes()` 只产 proposal；n<5 标 insufficient；无 Outcome 不升级
- RSI 六方向反向验证与 BEWM 摘要见 [`docs/methods.md`](docs/methods.md)

## License / attribution

- Code: [MIT](LICENSE)
- 官方招聘页原文、公司名与商标属于 **DJI 大疆创新**；本项目引用为评论与研究用途，**不是大疆官方产品或报告**。
- 本案例、设计及文档由 人人AI · 智慧工厂（hongyucai）于 2026-12-22 独立完成。
