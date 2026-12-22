# 方法与思想摘要

这份项目不是“用一个大模型写一篇招聘分析”。它把两类东西落在可复核的产物上：

1. **从招聘需求到人才寻源的可执行链路**（岗位 → 证据 → 画像 → 渠道 → 动作 → Outcome）
2. **可验证的递归进化方法论**（RSI 六方向的反向验证 + BEWM 世界模型 + consent-first）

> 这是一个 **case simulation**。它不是大疆官方报告，也不代表大疆内部需求。

## 1. 反向验证：SwarmLoop v1 离 RSI 还差什么

AI 进化的六个方向来自用户的 2026-12-22 论述。反向审计旧 SwarmLoop v1：

| RSI 方向 | v1 的真实状态 | 必须补的缺口 |
|---|---|---|
| 可验证奖励 | 有 AEL Gate、收据、Outcome、独立评审 | **Gate ≠ Reward**：缺 VerifierCard、隐藏测例、变异测试、判官校准 |
| 自举数据 / 拒绝采样 | 只有 Outcome → 信念/声誉/信息素 | 缺 TrainingExample、split、固定 anchor、held-out、去污染 |
| 自动化实验 | Curator 提案、沙箱/灰度 | 缺 ExperimentSpec/Runner：基线、对照、随机种子、停止规则 |
| 智能体工程 | TaskGraph、lease、预算、重试、并行 | 缺长程 AgentRun（plan→act→test→repair）、上下文压缩、代码沙盒 |
| 可扩展监督 | 评审组、HITL、反方 | 同模型互评不是独立；缺 judge 校准、交叉辩论、随机审计 |
| 算力 / 迭代周期 | 预算、时限、并行 | 缺 CycleLedger / T_cycle、缓存、人工等待与算力机会成本 |

**结论**：旧 SwarmLoop 的治理/证据骨架合理；它是一套“可信协作架构”，还不是 RSI 发动机。补强面：**Verifier Fabric · Reward Ledger · Data/Experiment Foundry · Oversight & Cycle Ledger**。

## 2. BEWM：贝叶斯证据世界模型

```
prior(来源/样本/口径)
  → likelihood(样本量/噪声/偏差/可靠度)
  → posterior(区间 + 版本)
  → predictive / decision
  → 校准（Brier / ECE / coverage）→ 更新
```

- 用 log-odds 更新：`logit(post) = logit(prior) + log LR`；能读区间，不伪装单点。
- “宇宙观”必须成为硬约束：量纲/守恒、时间/因果、空间/局部性、有限资源/噪声、抽样偏差、人/问责。
- 用机会约束：`Pr(C(s) > c) ≤ ε`；不可逆动作保留人签；高风险不能拿“期望收益”压过红线。
- 用 EVSI / Thompson / EI 只决定“下一步测什么”，不替代 Gate。
- `commander` 的 confidence 启发式不是 posterior。BEWM 要求它升级为带先验、似然、区间、校准记录的对象。

**反例**：把招聘页的 15 条热招岗位当作全公司 2027 校招岗位总体。这既不是概率抽样，也没有全量清单。因此我们只报“本页内描述统计”，并显式标“总体待验证”。

### 本项目如何用贝叶斯

- 15 条热招岗位里，11 个标题命中 AI/算法/模型/智能/数据闭环：
  - Jeffreys Beta(0.5, 0.5) 先验，Bernoulli 似然 → `posterior_mean = 0.7188`，95% CrI 48.3–90.3%；
  - 只是**页面内**的不确定性，不是总体、不是预测、不是因果。
- Outcome 试算：reply rate = replies/contacted，同样是 Beta 后验；n<5 标 insufficient；只产 proposal，不自动改权重。

## 3. 招聘需求 → 人才寻源

### 3.1 需求单（MissionSpec）

一句“校招该招谁”先变成可证伪问题：

- 目标：用公开证据判断该押的岗位簇/城市/能力
- 成功标准：15 条官方热招岗位逐条分析、每个判断可回源、3 个方向与 30 天行动
- 非目标：不预测 headcount、薪资、内部战略；不收集候选人 PII；不把 15 条热招岗位当总体
- 风控：R0 只读研究；对外发布需人审

### 3.2 方向卡（条件走）

**主押**：空间智能 / 世界模型 × 端侧 AI / OS / 推理部署 × 数据闭环 / Agent；深圳为主，上海、北京补强。

- 页面证据 A：官方一手、15 条热招岗位页面级完整枚举；
- 全量校招覆盖：待验证；薪资、headcount：未知；
- 30 天后用三簇的有效自荐/初筛/面试/offer 数据决定继续/调整/停。

### 3.3 5 条人才画像

| cluster | 画像 | 关键信号 |
|---|---|---|
| `spatial_world` | 空间智能 / 世界模型 | 3DGS/4DGS、NeRF、SLAM、C++/PyTorch/CUDA、场景编辑、log2world、RL 仿真 |
| `edge_ai_os` | 端侧 AI / OS / 推理部署 | 量化/剪枝/蒸馏、TensorRT/ONNX/TVM/MLIR、Linux/RTOS/BSP、NPU/DSP、时延/内存/功耗 |
| `data_loop_agent` | 数据闭环 / Agent | Planner/Reasoner、Tool-Use、主动学习、自动标注、长尾、数据飞轮 |
| `ai_platform` | AI 软件 / 平台底座 | C++/后端/前端、DevOps/云原生、AI 工具链/Agent 平台 |
| `digital_builder` | 数字管理构建者 | 运筹优化、需求预测、库存/分仓/路线、SQL/Python、业务建模 |

每条画像都有：能力信号、公开渠道、布尔搜索起点、证据、面试追问。**目录是案例解释，不是官方招聘标准**。

### 3.4 consent-first：我们怎么“找这些人”

**能做**：公开人才地图、画像、布尔搜索、渠道日历、候选人主动自荐/内推入口、可解释匹配、面试 rubric、Outcome 学习。
**需要前提**：候选人明示同意 / 被授权数据、ATS/CRM、授权招聘方对外联系、headcount 与流程由人给。
**不做**：抓私域简历、通讯录、私人群组；买卖简历；自动群发；按敏感属性筛人；编造薪资；保证录用。

流转：

```
公开人才地图 → 自荐/内推 → 明示同意 → 可解释匹配 → 面试验证 → Offer → Outcome → Playbook vN
```

### 3.5 项目型学习（安全版本）

1. 每个 outcome 必须 `consent_verified=true`，聚合、去标识化；
2. 按 cluster×channel 对 replies/contacted 做 Beta 后验；
3. `contacted < 5` → insufficient，不作有效结论；
4. `apply_outcomes()` 只产 `version+1 / proposed_for_human_review`；
5. 人审后只改渠道笔记、触达变体、优先级；consent/AEL/反歧视门永不自动改；
6. 没有真实 Outcome → 不自称“变准”，当前是 `v1 draft_for_human_review`。

## 4. 什么被验证，什么没有

**已验证（结构层）**
- 15 条官方岗位可枚举、类别/城市/主题可重算；
- 5 条画像覆盖全部 15 条岗位，每岗只计一次；
- 来源有 URL、原文引语、采集日、SHA-256；
- API、筛选、consent gate、预览不写盘、文件白名单通过 pytest；浏览器交互通过 CDP 实测。

**未验证**
- 总体招聘规模、薪资、录取难度、学历门槛、部门优先级、内推效果；
- 真实候选人匹配/推荐效果；真实招聘转化；任何因果结论。
- 5 条画像与匹配分数的工程权重只是初始假设，没有真实 Outcome 校准。 

## 5. 来源

- [热招职位 - DJI大疆招聘](https://careers.dji.com/zh-CN/campus/hot-jobs)（采集 2026-12-22）
- [校园招聘 - DJI大疆招聘](https://careers.dji.com/zh-CN/campus)
- [拓疆者校园招聘](https://careers.dji.com/zh-CN/campus/recruitment)
- [数字管理构建者计划](https://careers.dji.com/zh-CN/campus/digital-recruitment)

本页是方法摘要；完整的岗位数据、引语和哈希在 [`data/dji_hiring/`](../data/dji_hiring/)；可回算的 Playbook 在 [`state/dji_hiring/sourcing_playbook.json`](../state/dji_hiring/sourcing_playbook.json)。
