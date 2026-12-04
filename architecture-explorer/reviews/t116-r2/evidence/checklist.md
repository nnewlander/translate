# Architecture Explorer 集中审核清单

> 这是候选材料。AI 建议不等于 Owner 决定；每项默认 Pending。技术原文见同目录 `batch-review.json`。

本批 1 项。您可在聊天中按下方序号说明各项意图和理由；Codex 先展示逐对象最终决定清单，您核对后一次集中确认。未明确决定的对象保持 Pending。

## 审核主题：质量异常分诊的适用范围

### 1. 质量异常分诊（候选职责）

**职责 / 关系**：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。

**需要判断的 Claims**

- 职责：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。
- 分类依据：分诊器按收到的终态、载荷及调用方要求判定。生产复处理、硬阻断及直接裁决调用各有输入边界。
- 阅读问题：同样写着 HUMAN_REQUIRED，为什么去向不同？
- 通俗解释：看到「需要人工」先确认这次走了哪条路径。分诊器按调用方交来的结果、材料要求和升级理由判去向。人工裁决入口另有自己的参数和核验。
  - 条件：材料有缺口：按当前单元的要求补齐审核上下文，再在允许的复处理路径重新核对。
  - 条件：就分诊器而言，传入已通过的终态会得到 RESOLVED。传入 HUMAN_REQUIRED、按本次要求检查无缺口且有明确升级理由时，才返回 TRUE_SEMANTIC_HUMAN。
  - 条件：既有 RAW 的复处理分支传入复处理终态和重建的上下文要求，这个调用没有传升级理由。硬阻断分支在没有既有分诊记录时，传入当前结果的语义终态、保存的载荷和空的上下文要求，仍检查载荷及其 V2 版本。
  - 条件：生产另有一处人工裁决调用直接传入 TRUE_SEMANTIC_HUMAN。入口核验当前单元的有效源文及审核组，批准的改动还要通过 QA。
  - 条件：尚无复处理终态且没有缺口时，结果为 UNKNOWN。
  - 例子：仓库 Chapter 1 的历史记录（docs/DECISIONS.md 第 197、225 行）：body.p.01102 的正文以 inevi- 截断。核对 OOXML 定位、分节关系与 PDF 阅读顺序后，发现续文在 footer39.xml 的 table.，因而重分类为可恢复的结构续接。
  - 例子：把齐全的续段材料和 HUMAN_REQUIRED 终态交给分诊器，单有「重试已用完」的标志仍得不到 TRUE_SEMANTIC_HUMAN。
  - 例子：分诊测试中，同一份齐全的正文续段材料在复处理仍为 HUMAN_REQUIRED 且附有 RECOVERY_EXHAUSTED_MATERIAL_DEFECT 时进入 TRUE_SEMANTIC_HUMAN。
- 仍需核对：历史续段案例早于当前分诊路径。后两个例子来自静态规则和仓库测试。某次生产走了哪条路径、是否实际送审或裁决，要分别核对该单元的审核载荷、终态、分诊记录、升级包及实际裁决和 QA 结果。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/human_required_triage.py:101-151`，`booktrans.production_worker.human_required_triage.classify_human_required`。
- 证据 2：`src/booktrans/production_worker/human_required_triage.py:77-98`，`booktrans.production_worker.human_required_triage.pipeline_gaps`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:590-608`，`booktrans.production_worker.production_checkpoint._human_escalation_reason`。
- 证据 4：`src/booktrans/production_worker/human_required_triage.py:34-36`，`booktrans.production_worker.human_required_triage.assert_human_adjudication_allowed`。
- 证据 5：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- AI 源码分析：分诊器查适用缺口和终态。现行 Worker 的复处理、硬阻断和直接裁决入口传入不同参数。

**不能证明**：某个实际单元是否满足对应条件、是否真的送审、裁决或通过 QA。

**保留未知项**：某次生产采用哪一调用路径、具体载荷与终态、是否进入裁决及 QA 结果需要当次工件。；历史 Chapter 1 续段案例早于当前生产分诊路径。

**疑点**：某次生产采用哪一调用路径、具体载荷与终态、是否进入裁决及 QA 结果需要当次工件。；历史 Chapter 1 续段案例早于当前生产分诊路径。

**风险**：把分诊器的条件当作所有裁决调用的保证，会误判生产记录。

**AI 建议**：APPROVED。请按候选所列源码和范围核对修订后的讲解。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

## 一次集中确认

您可以直接回复，例如："对象 1 可批准完整 Packet，理由……；对象 2 暂缓，理由……；对象 3 拒绝，理由……。请整理最终决定清单。" 未提及的对象保持 Pending。Codex 展示包含中文名称、稳定身份、决定、理由和完整范围的最终清单后，您只需对该明确清单确认一次。

## 审核附录

以下是同一份清单的完整审核范围。批准只覆盖对应对象的整个 Packet 和全部 Claims；若只认可其中一部分，请暂缓并重新准备材料。

### 对象 1：质量异常分诊 的完整范围

- 源码快照：`91063777de6e225e8537d5837c831c72cc957d7a`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "quality-human-required-triage"}
  - **NAME**（来源：candidate-fact.name）："质量异常分诊"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "分诊器按收到的终态、载荷及调用方要求判定。生产复处理、硬阻断及直接裁决调用各有输入边界。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["材料有缺口：按当前单元的要求补齐审核上下文，再在允许的复处理路径重新核对。", "就分诊器而言，传入已通过的终态会得到 RESOLVED。传入 HUMAN_REQUIRED、按本次要求检查无缺口且有明确升级理由时，才返回 TRUE_SEMANTIC_HUMAN。", "既有 RAW 的复处理分支传入复处理终态和重建的上下文要求，这个调用没有传升级理由。硬阻断分支在没有既有分诊记录时，传入当前结果的语义终态、保存的载荷和空的上下文要求，仍检查载荷及其 V2 版本。", "生产另有一处人工裁决调用直接传入 TRUE_SEMANTIC_HUMAN。入口核验当前单元的有效源文及审核组，批准的改动还要通过 QA。", "尚无复处理终态且没有缺口时，结果为 UNKNOWN。"], "examples": ["仓库 Chapter 1 的历史记录（docs/DECISIONS.md 第 197、225 行）：body.p.01102 的正文以 inevi- 截断。核对 OOXML 定位、分节关系与 PDF 阅读顺序后，发现续文在 footer39.xml 的 table.，因而重分类为可恢复的结构续接。", "把齐全的续段材料和 HUMAN_REQUIRED 终态交给分诊器，单有「重试已用完」的标志仍得不到 TRUE_SEMANTIC_HUMAN。", "分诊测试中，同一份齐全的正文续段材料在复处理仍为 HUMAN_REQUIRED 且附有 RECOVERY_EXHAUSTED_MATERIAL_DEFECT 时进入 TRUE_SEMANTIC_HUMAN。"], "rule": "看到「需要人工」先确认这次走了哪条路径。分诊器按调用方交来的结果、材料要求和升级理由判去向。人工裁决入口另有自己的参数和核验。", "title": "同样写着 HUMAN_REQUIRED，为什么去向不同？", "unknowns": "历史续段案例早于当前分诊路径。后两个例子来自静态规则和仓库测试。某次生产走了哪条路径、是否实际送审或裁决，要分别核对该单元的审核载荷、终态、分诊记录、升级包及实际裁决和 QA 结果。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da", "evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e", "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "role": "python_definition"}, {"evidence_id": "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da", "role": "python_definition"}, {"evidence_id": "evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次生产采用哪一调用路径、具体载荷与终态、是否进入裁决及 QA 结果需要当次工件。", "历史 Chapter 1 续段案例早于当前生产分诊路径。"], "zero_dependency_reason": "直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。"}

- Evidence 定位：

  - `evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f`：`src/booktrans/production_worker/human_required_triage.py:101-151`；symbol `booktrans.production_worker.human_required_triage.classify_human_required`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0`：`src/booktrans/production_worker/human_required_triage.py:77-98`；symbol `booktrans.production_worker.human_required_triage.pipeline_gaps`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da`：`src/booktrans/production_worker/production_checkpoint.py:590-608`；symbol `booktrans.production_worker.production_checkpoint._human_escalation_reason`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e`：`src/booktrans/production_worker/human_required_triage.py:34-36`；symbol `booktrans.production_worker.human_required_triage.assert_human_adjudication_allowed`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
- 零正式架构依赖：直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。
- 保留未知项：某次生产采用哪一调用路径、具体载荷与终态、是否进入裁决及 QA 结果需要当次工件。；历史 Chapter 1 续段案例早于当前生产分诊路径。

## 技术定位

以下索引仅供追溯；完整 Packet 原文也保存在 `batch-review.json`。

- 对象 1：`batch-review.json` → `objects` → `candidate-node::quality-human-required-triage`；Packet `5a653b97903077164be3329e5689b6c6d59ed23fa3aca8d07bd109f8855919f0`。

