# 42 · SIM-lite 落地报告：把论文的差异项接进当前架构

> 对应论文：[arXiv:2611.18856v2](https://arxiv.org/abs/2611.18856)；对比见 [docs/41](41-SIM论文对比与设计启示.md)。
> 本轮只落地 **P0 的第一小步**：可测任务 + 受控改动 + problem-indexed improvement memory。不是完整 CRSI 复现。

## 1. 落地了什么

| 差异项（docs/41） | 本轮实现的 SIM-lite |
|---|---|
| 缺可测的 held-out 任务 | `data/eval/dji_cluster_tasks_v1.json`：15 条官方岗位（title+description→5 个主画像簇）+ 10 条人工合成探针；明确标注 gold 是**内部画像映射**，不是官方标签 |
| 无基准分数 | baseline `keyword_weight=0.65`：14/15；candidate `0.55`：15/15；LOO 15/15 |
| 没有优化器记忆 | `state/dji_hiring/improvement_memory.json`：P1 problem → attempt（编辑、预测、观察、上下文、accepted/decision） |
| 没有“先预测再实测” | 候选编辑的 `predicted.fixed_tasks` 先写为 `eval_04`，之后在 observed 里核对 fixed/regressed |
| 候选不自动生效 | 状态 `candidate_for_human_review`；`gates.human_review=false`；`gates.cross_domain_transfer=false` |
| 前端看不到优化回路 | `/talent` 新增第 6 个 tab **优化回路 / SIM-lite memory**；`/talent/api/optimization` 提供 report + memory |
| 候选能否试算 | `POST /talent/api/match` 增加可选 `harness: "candidate"`（**默认仍是 v1**，candidate 不主动晋升） |

相关代码：`jobintel/harness_lab.py`；数据：`data/eval/dji_cluster_tasks_v1.json`；状态：`state/dji_hiring/{harness_eval_report,improvement_memory}.json`；测试：`tests/test_harness_lab.py`。

## 2. 结果（内部 pilot，别夸大）

| 指标 | baseline (v1, w=.65) | candidate (w=.55) | 读法 |
|---|---:|---:|---|
| 官方 15 任务分类 | 14/15 (93.3%) | **15/15 (100%)** | 唯一修复 `eval_04`（空间智能基础模型→spatial_world）；无回退 |
| LOO：14 train 选权重，测 1 条 | — | **15/15** | 固定 grid [.25,.35,.45,.55]，每折都选 .55；15 个折的 held-out 都正确 |
| 人工合成探针 10 条 | 10/10 | 10/10 | 不退化检查；**不是外部独立验证** |
| 标题-only 15 条 | 11/15 | 11/15 | 仍 4 个错误 → open problem，候选未解决 |
| 根因记录 | — | P1 / 1 attempt | 预测 eval_04 被修复，observed 确认；regressed 空 |

**为什么只改一个权重**：baseline 的唯一错误是“空间智能基础模型算法工程师”被“端侧/量化/部署”关键词压过（spatial 语义分 0.777 但 keyword 为 0，edge 靠 keyword 0.4 反超）。把 keyword_weight 从 .65 降到 .55，同时保留多数组件的解释性；候选来自固定的 LOO grid，不是从 held-out 上调参。

**限制（写在前面）**：

- n=15，gold 是我们的画像映射，不是外部金标；不报告 p 值，不声称统计显著；
- synthetic 10 条由项目参与者编写，可能和权重设计同源；只当不退化检查；
- 没有第二域/第二模型，没有论文式的四臂（Cold Start / Harness Transfer / Problem-Only / Full SIM）；
- proposer 仍是人 + 固定 grid，不是自动 LLM proposer/selector；
- 候选未自动晋升为 active；AEL / consent / 反歧视门没有改动；
- 没有真实候选人 Outcome；这不是招聘效果结论。

## 3. 这轮如何改变当前架构

在原有 **SwarmLoop / AEL / BEWM / 招聘寻源台** 上，加了一个 **SIM-lite 优化记忆层**：

```
source evidence / task suite
        │
        ▼
baseline harness (v1) ──► candidate edit (v1.1, proposed)
        │                    │ predicted → observed
        │                    ▼
        └──────────► SIM-lite memory: problem → attempts → context
                             │
                  AEL gate / human review
                             │
                       promotion held
```

保留当前架构的底线：**候选只产 proposal**；consent / AEL / 反歧视 / 来源边界不被自动修改；没有真实 Outcome 就不说“招聘效果变好”。

新增 API：

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/talent/api/optimization` | 返回 eval report + SIM-lite memory + gate 状态 |
| POST | `/talent/api/match` | 新增 `harness:"candidate"` 可选；默认 v1 |

前端第 06 tab 显示：14→15、15/15 LOO、10/10 synthetic probe、P1 problem/attempt、gates/未验证项；并明确标记 `CANDIDATE_NOT_ACTIVE`。

## 4. 复现

```bash
python3 -m jobintel.harness_lab      # 生成 eval report + improvement memory
python3 -m pytest -q                 # 21 tests
uvicorn app.main:app --port 8000     # /talent → 06 优化回路；/docs → /talent/api/optimization
```

看完整 harness eval JSON：`state/dji_hiring/harness_eval_report.json`；看记忆：`state/dji_hiring/improvement_memory.json`；看测试：`tests/test_harness_lab.py`。

## 5. 下一轮（不在这轮冒充做了）

1. **第二个 domain**：JobIntel 科学分析岗位（不能拿同一 15 条当 held-out）；
2. **四臂对照**：Cold Start、Harness Transfer、Problem-Only Memory、Full SIM；相同 rounds/candidate budget；
3. **独立评分与统计**：多个独立 source run，报告效应量 + CI；用 BEWM 报后验，不伪装成显著；
4. **自动 proposer/selector**：先做人工 candidate，再放开到 prompt/权重/路由的有限编辑；
5. **CycleLedger**：记录轮次、候选数、token/runtime。
