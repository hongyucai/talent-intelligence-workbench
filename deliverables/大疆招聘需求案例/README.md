# 大疆校招招聘需求 · 案例研究（可转发）

> **给朋友看：先发 [4 页 PDF](大疆招聘需求案例-4页.pdf) 或 [一页速览](大疆招聘需求案例-一页速览.png)。**

这是一个**案例模拟**：用「人人AI 智慧工厂」的 Commander / SwarmLoop / AEL / BEWM 方法，对 **大疆 2027 届“拓疆者”校园招聘官网公开招聘页** 做了一次从需求提出到数据洞察的分析。**不是大疆官方报告，不是内部信息，也不代表大疆观点。**

## 一句话

**大疆这轮校招在找的，不是“只会写代码的人”，而是能把 AI 落到真实物理世界的人。**
15 条官方热招岗位里：算法 6、软件 5、嵌入式 3、数字化 1；**11/15 的岗位标题命中 AI/算法/模型/智能/数据闭环**；岗位覆盖深圳 14、上海 10、北京 8（可多选）。关键词不是泛 AI，而是**空间智能 / 世界模型、端侧 AI / OS、数据闭环 / Agent**。

## 文件

| 文件 | 用途 |
|---|---|
| [大疆招聘需求案例-4页.pdf](大疆招聘需求案例-4页.pdf) | **首选分享**：4 页 A4，手机/电脑都好读 |
| [大疆招聘需求案例-一页速览.png](大疆招聘需求案例-一页速览.png) | 1586×2244 封面/一页速览，适合微信发图 |
| [大疆招聘需求案例.html](大疆招聘需求案例.html) | 可编辑源文件（4 页 HTML） |
| [大疆人才寻源作战包-3页.pdf](大疆人才寻源作战包-3页.pdf) | **续篇**：能/不能找到这些人、5 条人才画像、渠道/搜索词、8 个 Agent、30 天 consent-first 实验 |
| [大疆人才寻源作战包-一页速览.png](大疆人才寻源作战包-一页速览.png) | 寻源作战包第 1 页高清图 |
| [大疆人才寻源作战包.html](大疆人才寻源作战包.html) | 可编辑源文件（3 页 HTML） |
| [大疆校招-人才寻源Playbook.json](大疆校招-人才寻源Playbook.json) | v1 Playbook：5 个画像簇、8 个 Agent、consent 契约、Outcome schema |
| [大疆校招-人才画像匹配demo.json](大疆校招-人才画像匹配demo.json) | 4 个**合成**画像的匹配示例（非真人） |
| [大疆校招-Outcome模板.json](大疆校招-Outcome模板.json) | 漏斗聚合字段 + consent_verified 门禁 |
| [通用模板](../../data/playbooks/enterprise_hiring_sourcing_v1.json) | 下一个企业/岗位可复用的 sourcing playbook 骨架 |
| [可转发文案.md](可转发文案.md) | 直接复制到微信/群里的几段话 |
| [大疆校招-数据摘要.json](大疆校招-数据摘要.json) | 15 条岗位的统计、主题、Beta 后验与字段 |
| [大疆校招-方向卡.json](大疆校招-方向卡.json) | 方向、选项、证据、护栏、领先指标、停手线 |
| [大疆校招-15个热招岗位.json](大疆校招-15个热招岗位.json) | 15 条官方岗位记录（标题/类别/城市/原文简介/URL） |
| [大疆校招-官方来源.json](大疆校招-官方来源.json) | 4 个官方页面、原文引语、原始 HTML 的 SHA-256 |

原始页面快照在 `data/dji_hiring/raw/`；计算与报告生成代码在 `jobintel/dji_case.py` 与 `jobintel/sourcing.py`；状态输出在 `state/dji_hiring/`。

## 续篇：能帮他们找到这些人吗？

**可以直接做**：人才地图、5 条画像、布尔搜索词、公开渠道地图、候选人自荐/内推入口契约、可解释匹配、面试 rubric、8 个 Agent 分工、30 天寻源实验、Outcome 学习器。[**3 页寻源作战包 PDF**](大疆人才寻源作战包-3页.pdf) 讲清了这些，也讲清“做不到什么”。

- **需要授权**：候选人明示同意/被授权数据、ATS/CRM、由授权招聘方对外联系。
- **不会做**：未授权抓取私域简历、买卖简历、自动群发、按敏感属性筛人、编造薪资或 headcount、保证录用。
- **项目沉淀**：新增 `jobintel/sourcing.py`、`sourcing_playbook.json`、Outcome 模板、`tests/test_sourcing.py`、`docs/39`。详见 [39 · 从招聘洞察到人才寻源](../../docs/39-从招聘洞察到人才寻源-项目沉淀.md)。
- **学习**：`apply_outcomes()` 只产 v2 提案（Beta 后验，需 n≥5 且人审）；当前**没有真实 Outcome，不宣称已变准**。

## 网页工作台（前后端升级）

独立服务启动后打开 `http://127.0.0.1:8000/talent`：

```bash
uvicorn app.main:app --port 8000
```

五段式：**总览 / 岗位图谱 / 画像与渠道 / 试算台 / 证据与交付**。可筛 15 条岗位、点开 JD 原文、复制布尔搜索词、试算画像匹配、预览 consent Outcome → v2 提案，并直接下载交付文件。

后端：`jobintel/talent_api.py`（`/talent/api/*`）；前端：`web/talent/{index.html,style.css,app.js}`；测试：`tests/test_talent_api.py`；说明：[docs/40](../../docs/40-招聘寻源台-前后端升级.md)。

实屏：[招聘寻源台-总览.png](招聘寻源台-总览.png) · [招聘寻源台-试算台.png](招聘寻源台-试算台.png) · [招聘寻源台-优化回路.png](招聘寻源台-优化回路.png)

## 4 页都讲了什么

- **P1 · 结论先行**：大疆在找什么人？一页速览 + 方向卡 + 证据边界。
- **P2 · 需求提出 → 数据获取**：模拟的 MissionSpec；4 个官方来源；15 个热招岗位的完整清单（4 类）。
- **P3 · 数据 → 洞察**：岗位类别/城市/能力主题；三条洞察；官方原话；贝叶斯区间（只在本页内）；不能推出什么。
- **P4 · 交付什么 → 30 天怎么验证**：8 类产出物、30 天行动、领先指标、停手线、可转发的总结句。

## 方向卡（条件走）

**主押**：空间智能 / 世界模型 × 端侧 AI / OS / 推理部署 × 数据闭环 / Agent；**深圳为主，上海、北京补强**。

- 页面证据：**A**（官方一手、15 条热招岗位页面级完整枚举，采集 2026-12-22）。
- 全量校招覆盖：**待验证**（热招页 ≠ 全部校招/社招岗位）。
- 薪资 / headcount / 学历经验门槛：**不判断**（官方招聘页未披露；不引用论坛传闻）。
- 这是“条件走”：30 天后用三簇的合格投递/初筛/面试/offer 数据验证；不显著就停或改。

## 方法与思想（已在报告里体现）

| 环节 | 用的方法 | 在案例里是什么 |
|---|---|---|
| 需求提出 | **Commander** 定框、方向卡、条件结论 | 一句模糊的“该招谁” → MissionSpec（问题/标准/非目标/风险/30天验证） |
| 协作/执行 | **SwarmLoop** 三权分置、Agent 分工 | Data Steward（清洗）→ Ontology Curator（能力词表）→ Market Analyst（计数/主题）→ Auditor（边界）→ Commander（方向卡） |
| 证据/放行 | **AEL** 证据链、Gate、HITL | 每条结论带 D01–D04 来源、原文引语、采集日、SHA-256；官方未披露项进“未知”，不编造 |
| 不确定性 | **BEWM / 贝叶斯** | “标题命中 AI 相关”11/15 → Beta(.5,.5) 后验均值 71.9%，95% CrI 48.3–90.3%（仅本页、不是总体）；先写下停手线 |
| 数字 ↔ 物理 | **世界约束/校准** | 大疆案例的重点恰好是“空间智能/世界模型/端侧部署”，不是纯数字世界；BEWM 的规则防止把公司招聘页自述当市场真相 |

## 来源与边界（请一看）

- 来源：`careers.dji.com` 公开页面（采集 2026-12-22）：
  - 热招职位：https://careers.dji.com/zh-CN/campus/hot-jobs
  - 校园招聘：https://careers.dji.com/zh-CN/campus
  - 拓疆者校招流程：https://careers.dji.com/zh-CN/campus/recruitment
  - 数字管理构建者计划：https://careers.dji.com/zh-CN/campus/digital-recruitment
- 15 条“热招职位”只是该页面的热招列表，**不是全部校招/社招岗位**，也不是随机样本。
- 官方页面是公司自述，不是独立市场调查。官方页面没有披露薪资/headcount/学历经验门槛；报告没有编造、没有引用论坛传闻。
- 不包含任何候选人个人信息；不输出个人筛选/排名真值。
- **不是大疆官方报告，不用于代表大疆对外发言。**

## 复现

```bash
python3 -m jobintel.dji_case
# 生成 state/dji_hiring/report.html 及 4 个 JSON
```

```bash
# 导出 PDF 和封面速览（Chrome headless）
'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --headless=new --no-sandbox \
  --no-pdf-header-footer --print-to-pdf='deliverables/大疆招聘需求案例/大疆招聘需求案例-4页.pdf' \
  "file://$PWD/state/dji_hiring/report.html"
'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --headless=new --no-sandbox \
  --hide-scrollbars --window-size=793,1122 --force-device-scale-factor=2 \
  --screenshot='deliverables/大疆招聘需求案例/大疆招聘需求案例-一页速览.png' \
  "file://$PWD/state/dji_hiring/report.html?cover=1"
```
