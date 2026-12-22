# 41 · 对比 arXiv:2611.18856：Self-Improvement Memory 与当前系统设计

> 2026-12-22 落地进展：本轮已实现 SIM-lite 第一步，见 [docs/42-SIM-lite落地报告](42-SIM-lite落地报告.md)。

> 论文：[Self-Improvement Memory Enables Continual Recursive Self-Improvement](https://arxiv.org/abs/2611.18856)（v2, 2026-11-29；CC BY 4.0）
> 对比对象：当前 **Talent Intelligence Workbench / 大疆招聘寻源台**（已实现）+ **SwarmLoop / AEL / BEWM** 的系统设计（部分仍是蓝图）。
> **结论先行：二者不是替代关系。论文补的是“优化器自己的持续经验记忆”（SIM），我们有的是“有证据边界、有治理、有领域接地”的外层系统。我们最大的差距是缺一个可重复测量、可跨域迁移的 harness 优化闭环。**

---

## 1. 论文一句话与边界

论文研究 **Continual Recursive Self-Improvement (CRSI)**：当 **benchmark 或 policy model 改变**时，如何继续之前的 **harness optimization**。

这里的 **harness** 是围绕固定 policy model 的 **可执行外围**：上下文、工具、执行流、prompt、middleware、skill、子 agent、memory 等。**policy weights 保持冻结**；递归优化的是 harness，而不是模型权重。论文的“recursive self-improvement”是 **harness-level RSI**，不是“AGI 自己改权重”。

问题：如果只把 evolved harness 交到新 benchmark / 新模型，优化器不知道过去为什么改、预测过什么、实测结果如何。于是它可能重复失败、误改仍有效的东西。

论文的方法：给 **harness optimizer**（而不是 task-solving policy）一份 **Self-Improvement Memory (SIM)**。

## 2. 论文核心设计（精确拆解）

### 2.1 外循环

对每个 source/target setting `σ = (M, X)`：evolve set 与 held-out eval set 分开；只有 evolve feedback 能进入 proposer、selector、SIM 和停止判断。每轮 t：

```
C_t = P(H_t, F_t, D_t; M_t)              # proposer 生成 k 个 harness 候选编辑
H_{t+1} = S(H_t, F_t, C_t, F_t^C; M_t)  # selector 先筛选再选
M_{t+1} = U(M_t, e_t)                    # 将本轮选中的编辑/结果写入记忆
```

`N=10 rounds`、`k=5 candidate proposals/round`；没有选中时保留原 harness。  
重要：**held-out evaluation 不进入优化循环**。

### 2.2 SIM 记录什么

SIM 是按 **反复出现的根因（recurring harness problem）** 分组的记录，不是按时间排序的普通日志。每个 problem 条目含若干 attempts；每个 attempt 记录：

- 修改后的 `what` / 涉及 `files`
- rationale（为什么改）
- **predicted**（评估前预测哪类任务会变好）
- **fixed / missed**（评估后哪些修好、哪些没修好）
- `passed / total`、`domain`、`round`、`accepted`、`backfilled`
- **即使编辑失败、回退或被后来的版本替代，记录仍保留**

Proposer 和 selector 都读 **完整 SIM**（论文不检索、不截断）；proposer 自己判断新问题是否匹配已有根因，完全相同的根因文本才确定性合并，别名保留；没有单独相似度检索器。

### 2.3 迁移设计（最强的方法论贡献）

四个对照条件、**同一 evolved harness 起点、同一 target policy/tasks/rounds/candidate budgets**：

1. **Cold Start**：从 seed harness 开始，无 SIM
2. **Harness Transfer**：从 source-evolved harness 开始，无 SIM
3. **Problem-Only Memory**：只带根因，不带编辑/结果历史
4. **Full SIM**：带完整 problem → attempts → outcomes → context

四个 domain：coding（TB2.1→TB4）、text classification、agentic workspace、engineering design。每个 source→target 都是一次**兼容接口**下的跨数据/跨模型迁移。

## 3. 论文的主要证据（别只看摘要）

| 证据 | 数值 | 说明 |
|---|---|---|
| Cross-dataset，6 个 transition | Full SIM 全部最高；比 Harness Transfer **+2.43–4.35 分**；比 Problem-only **+0.20–6.06 分** | 仅根因记忆的效果 mixed：相对 Harness Transfer 从 −1.82 到 +2.40 |
| Cross-model，Opus 5.5→Gemini 3.8 Flash，4 个 domain | Full SIM 全部最高；比 Harness Transfer **+3.60–11.33 分** | workspace：68.41 起点 → Harness Transfer 73.42 vs Full SIM 84.75 |
| 10 次独立 Terminus-2 source RSI + paired coding continuation | 9/10 对 SIM 更好；start 18.36 → **21.70 vs 19.33**；**+2.36**（95% CI 1.05–3.68，p=0.003） | 最强统计证据；单位是“独立 source run” |
| Cross-generation，TB2.1 | 3.5 Flash: 70.2→73.3（fresh RSI）→76.8（CRSI）；3.8 Flash: 87.2→88.9→90.5 | 但也出现 Gemini 4 Argon：fresh 95.6 > CRSI 94.8，说明**非普适、会回退** |
| 共享 harness（3 个模型） | unified synthesis held-out 75.24，接近 per-model 75.20；sequential CRSI 74.20；shared seed 73.28 | 作者说差异很小，**不能证明等价/排名** |
| Source retention | AHE source trace 保持 90.22；Full SIM 在 TB2.1 少损失 3/225 个 successful rollouts，Harness Transfer 少损失 6/225 | 迁移不只是 target gain，还要看 source 保留 |

**论文自己承认的 limitation**：独立重复只在 coding；其他 domain 每条件仅一次；只测兼容 harness 接口；optimizer 的 planning/search 固定；比较的是完整 procedure（继承 memory + target 更新），不是逐项因果；优化轮次/候选数匹配，但 token 与 runtime 没有匹配；一个 coding round 约 4 小时（1.7h eval + 34min candidate sampling）。它没有处理 consent、PII、组织伦理、候选者权利或真实业务 Outcome。

## 4. 与当前系统的差异矩阵

| 维度 | 论文 SIM/CRSI | 当前系统（招聘寻源台 + SwarmLoop/AEL/BEWM 设计） | 判断 |
|---|---|---|---|
| 优化对象 | 可执行 harness 的 prompt/tools/context/flow/code | 招聘 playbook / 工作流 / 方法论设计；代码 harness 尚未定义为可优化对象 | **我们不是同一个优化闭环** |
| 优化谁 | LLM proposer + selector 自动改 harness；policy weights 冻结 | 人审 + 静态设计 + 有限 Beta 更新；8 个 Agent 是职责设计，未形成自动试验循环 | 论文闭环更强 |
| 训练/评价信号 | benchmark 的 scalar score，evolve/held-out 分离，5 rollouts/任务，10 rounds×5 candidates | 15 条公开 JD 的统计；API/tests 是结构检查；无 heldout quality task，无真实 Outcome | **最大缺口** |
| 记忆单位 | problem → attempts → predicted/observed/fixed/missed/context | `version_history` 版本；`project_record.lessons` 几条经验；`sourcing_playbook` 5 个画像 | 我们只有“结论记忆”，缺**尝试级优化器记忆** |
| 能否保留失败 | 是，失败/回退/被替代的尝试全部保留 | `version_history` 只有 version/time/reason；没有失败尝试结构 | 论文更强 |
| 迁移 | 跨 dataset + 跨 model，4 个对照，matched start/budgets | `enterprise_hiring_sourcing_v1` 通用模板存在；没有跨企业/岗位/模型试验数据 | 我们只是“可迁移设想” |
| 反馈来源 | 可冻结、可重跑、可打分的 benchmark | 招聘是长周期、稀疏、隐私受限的真实结果；当前 `outcomes=[]` | 我们不能照搬评测假设 |
| 安全/治理 | 主要靠 held-out isolation + 冻结 verifier；无 consent/PII 框架 | AEL Gate / 人工签核 / consent-first / 不编造薪资、不抓私域简历 / 边界标注 / SHA-256 来源 | **我们优势明显** |
| 不确定性 | 统计检验；对 LLM judge 偏差仅作提醒 | BEWM：先验/似然/区间/校准；在页内 Beta(0.5,0.5) 后验，明确“不是总体” | 我们更诚实于“未知”；但校准闭环未实跑 |
| 产品化与领域接地 | 论文的 4 个 benchmark 设置；无组织落地 | 可点可筛的 Web 工作台 + API + 测试 + 5 画像 + 8 Agent 职责 + 可转发报告 | **我们更像可用的领域系统** |
| 证据 | 多域、重复源 run、p=0.003 | 结构可核查（15 jobs/4 sources/36 nodes/107 edges）但**无效果证据** | 论文更接近“科学证据” |

## 5. 我们的优势（相对论文）

1. **治理与问责**：AEL Gate、人审、不可逆动作人工、责任链；论文的 proposer/selector 以 benchmark 分数为目标，主要是 held-out 防泄漏，没有组织级签字与合规边界。
2. **领域接地 + 证据链**：官方页面、原始引语、SHA-256、未知项（薪资/headcount/学历门槛）、可追溯范围；论文的价值判断完全来自 benchmark 分数。
3. **不确定性表达**：BEWM 有先验来源/后验区间/校准/机会约束，明确“不是总体”；论文假设 `J` 可测，较少处理外部效度。
4. **consent-first 数据伦理**：候选人同意、最小字段、撤回/删除、不做敏感属性筛人——论文没有这类数据与风险。
5. **多目标的人类决策**：招聘不只需要最大化一个分数；还有合规、候选人体验、周期、成本、公平与可解释性。我们的系统有“stop-line/gate/人审”的位置。
6. **可用性**：独立 FastAPI + 前端 + API + 测试 + 可下载交付物；论文做的是研究实验，不是可操作的企业工作台。
7. **确定性、可离线复现**：15 条快照、哈希、测试、固定向量/统计；不依赖昂贵的 LLM 试错来得到“同页事实”。

## 6. 我们的劣势（论文会指出什么）

1. **缺“优化器记忆”**：我们的 `project_record.lessons` 是少量结论；没有 problem-indexed attempt history，也没有预测→观察→接受/拒绝的记录。不能从过去尝试学习“哪类编辑在什么条件下有效”。
2. **缺可比较的 outcome / held-out**：没有任务集、hold-out、独立标定 `J`，无法区分“我们的设计变好”与“人写的说明更漂亮”。
3. **缺配对、重复、控制组**：单一公司/单次人工选择；没有 Cold Start/Harness Transfer/Problem-only/Full memory 四臂，也没有 n 次独立 source run。
4. **没有真正的 harness 版本机**：`sourcing_playbook` v1 有 `version_history`，但无编辑 diff、predicted/fixed/missed、上下文（domain/policy/round）、被替代后的 retained record 等。`apply_outcomes()` 只更新 reply-rate 后验，不是 harness 搜索/选择。
5. **没有迁移实验**：`enterprise_hiring_sourcing_v1.json` 是模板，但没有第二家公司/岗位/模型上的检验；我们不知道 v1 迁移会正向还是负向。
6. **8 个“智能体”目前是角色设计**，不是自动执行、评估、选择 harness 的 production multi-agent loop；Agent 职责与真实执行之间还有距离。
7. **“自进化/递归改进”容易变成营销词**：没有带预测的编辑历史与独立评测，就不能宣称 RSI；目前正确状态仍是 `draft_for_human_review`。
8. **缺少算力/周期账本**：论文会追问每轮成本、候选数、运行时间；我们的 `CycleLedger` 仍在设计里。 
9. **多目标尚未量化**：论文有明确的 `J`；我们的质量/同意/公平/周期仍主要靠人审与阈值，难做受控比较。

## 7. 值得直接借用的 5 件事（按 P0→P2）

### P0：先定义 `J` + held-out 任务，再谈自改进

- 构建 `evaluation/`：固定 evolve/held-out；每例含人工 gold（如：JD→画像簇、quote→source 验证、匹配文案是否合规/是否有来源）。
- 指标向量至少：`quality`（人评/命中率）、`evidence_accuracy`、`consent_violation=0`（硬 Gate）、`cycle_time`、`cost`。
- 公开测试不进入优化；报告单次结果时明确只是 case study。
- **不把 15 条官方 JD 当 held-out；它只是 source corpus。** 需要新的独立任务。

### P0：加 `ImprovementMemory`（SIM-lite），按根因分组

最低 schema（建议 `state/improvement_memory.json`）：

```json
{
  "problems": [{
    "id": "P1", "name": "画像匹配把‘科研经历’误当‘工程交付’", "opened_round": 1,
    "attempts": [{
      "round": 3, "harness_version": "sourcing_playbook_v2",
      "context": {"domain": "dji_campus_2027", "split": "evolve", "policy": "human"},
      "edit": {"what": "重写匹配权重", "files": ["jobintel/sourcing.py"]},
      "predicted": ["会修复 3 个金牌样本"],
      "observed": {"fixed": ["g1", "g2"], "missed": ["g3"], "passed": 7, "total": 10},
      "accepted": true, "backfilled": false
    }]
  }]
}
```

要求：**先写 predicted，再评估**；失败/回退/被替代也保留；根因完全相同时合并但保留 aliases；context 必须含 domain/model/split/round；不得自动改 consent/AEL 门。

### P1：把“四臂”变成我们的默认对比协议

从相同 seed/harness 出发，固定 rounds、candidates、tasks：

| arm | 起点 | 记忆 |
|---|---|---|
| Cold Start | seed harness | 无 |
| Harness Transfer | 上次 evolved harness | 无 |
| Problem-Only | 上次 evolved harness | 仅根因 |
| Full Memory | 上次 evolved harness | 完整 attempts/outcomes |

**论文提醒：source 变好 ≠ target 起点就更好**（FewShotAll source 76.6→72.92 反降，仍被 Full SIM 救回 77.92）。我们迁移到新企业/新岗位/新模型时必须重新基线，不能假设 v1 模板会天然更好。

### P1：多域/多模型迁移实验

至少两个项目：`大疆校招 2027` 与已有的 `jobintel 科学分析岗位`（77 条 BOSS 公开摘要）；甚至用两种向量/语言配置做“policy”变化。记录 source/target 的 before/after；报告 source-retention。

### P2：进入受控自进化，而不是自动改规则

- LLM proposer 可提议“匹配权重/题单/检索提示”的版本；selector 先做 `AEL Gate`（来源/合规/风险）再按 `J` 选。
- 只允许改 prompts、权重、路由、有测试的代码；**不自动改 consent/AEL、反歧视、人工签核**。
- 用 `CycleLedger` 记录 rounds/candidates/tokens/runtime。论文 coding round ≈4h，我们的业务任务更应算时间。

## 8. 我的评价（一句话版）

- **论文赢在“可测量的持续改进”**：它把“过去为什么改、预测什么、结果如何”变成 optimizer 的持久对象，并用四个对照 + 配对重复证明了**记忆本身有因果价值**。
- **我们赢在“可信的领域落地”**：证据链、consent、BEWM 不确定性、AEL 人审，正是论文没有的。
- **最好的下一步不是推翻现有设计**，而是把 SIM 嵌进 SwarmLoop 的 **Playbook/SkillCard 进化层**：**SIM 做“优化器的记忆”，BEWM 做“不确定性”，AEL 做“放行与问责”**。没有 `J`、held-out、独立 repeats 的“自进化”应继续叫设计，而不是宣称已经发生。
