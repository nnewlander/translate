# Architecture Explorer 集中审核清单

> 这是候选材料。AI 建议不等于 Owner 决定；每项默认 Pending。技术原文见同目录 `batch-review.json`。

本批 5 项。您可在聊天中按下方序号说明各项意图和理由；Codex 先展示逐对象最终决定清单，您核对后一次集中确认。未明确决定的对象保持 Pending。

## 审核主题：候选结果处置：补材料、复处理与人工裁决

### 1. 质量异常分诊（候选职责）

**职责 / 关系**：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。

**需要判断的 Claims**

- 职责：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。
- 分类依据：分诊统一决定复处理结果是否已解决、缺材料、未知或可送人工。
- 阅读问题：同样写着 HUMAN_REQUIRED，为什么去向不同？
- 通俗解释：看到「需要人工」先查材料、再看复查结果。复查仍卡在语义判断、材料齐全，而且有证据说明自动处理已无法解决，才可交人工裁决。
  - 条件：材料有缺口：按当前单元的要求补齐审核上下文，再在允许的复处理路径重新核对。
  - 条件：复处理已通过：分诊返回 RESOLVED。复处理仍为 HUMAN_REQUIRED 时，必须有齐全的适用材料和明确的升级理由才能进入人工入口。
  - 条件：尚无复处理终态且没有缺口时，结果为 UNKNOWN。
  - 例子：仓库 Chapter 1 的历史记录（docs/DECISIONS.md 第 197、225 行）：body.p.01102 的正文以 inevi- 截断。核对 OOXML 定位、分节关系与 PDF 阅读顺序后，发现续文在 footer39.xml 的 table.，因而重分类为可恢复的结构续接。
  - 例子：已有正文续段对应的审核组和上下文，复处理仍报 HUMAN_REQUIRED，但只有「重试已用完」而没有可追溯的实质语义缺陷理由，仍拒绝放行。
  - 例子：分诊测试中，同一份齐全的正文续段材料在复处理仍为 HUMAN_REQUIRED 且附有 RECOVERY_EXHAUSTED_MATERIAL_DEFECT 时进入 TRUE_SEMANTIC_HUMAN。
- 仍需核对：历史 Chapter 1 案例说明为何要补材料；它早于这里的生产分诊路径。后两个是按静态规则和仓库测试构造的对照。要确认某次生产实际走了哪一支，需要该单元的审核载荷、复处理记录、分诊及升级记录。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/human_required_triage.py:101-151`，`booktrans.production_worker.human_required_triage.classify_human_required`。
- 证据 2：`src/booktrans/production_worker/human_required_triage.py:77-98`，`booktrans.production_worker.human_required_triage.pipeline_gaps`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:590-608`，`booktrans.production_worker.production_checkpoint._human_escalation_reason`。
- 证据 4：`src/booktrans/production_worker/human_required_triage.py:34-36`，`booktrans.production_worker.human_required_triage.assert_human_adjudication_allowed`。
- AI 源码分析：核对 classify_human_required 的通过、缺件、缺理由与 TRUE_SEMANTIC_HUMAN 分支，另读 _human_escalation_reason。

**不能证明**：具体批次是否复处理、是否送审；历史续段案例早于当前生产分诊。

**保留未知项**：具体批次是否复处理、是否送审；历史续段案例早于当前生产分诊。

**疑点**：暂无列明疑点

**风险**：同一份 Evidence 支持多个独立主张，逐项核对后分别决定批准范围。

**AI 建议**：APPROVED。分诊统一决定复处理结果是否已解决、缺材料、未知或可送人工。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 2. 审核上下文缺口（候选职责）

**职责 / 关系**：pipeline_gaps 比较 required_context 与落盘 reviewer_payloads。没有载荷时直接报告缺载荷；之后检查 V2 版本，以及适用的续段组、组合同、脚注道、保留数字的结构身份及前一个语义单元绑定。_persist_reviewer_payload 按工单持久化，已有记录时不覆写。

**需要判断的 Claims**

- 职责：pipeline_gaps 比较 required_context 与落盘 reviewer_payloads。没有载荷时直接报告缺载荷；之后检查 V2 版本，以及适用的续段组、组合同、脚注道、保留数字的结构身份及前一个语义单元绑定。_persist_reviewer_payload 按工单持久化，已有记录时不覆写。
- 分类依据：缺口核对按当前单元需要解释审核载荷的实际缺件。
- 阅读问题：先补哪份材料？
- 通俗解释：先查系统保存的审核材料，然后按这个单元实际需要逐项核对。缺的是可定位的材料，例如正文续段所属的审核组，或它真正接续的上一段。
  - 条件：载荷不存在时，先查该工单的 reviewer_payloads。正文续段要核对审核组和语义上相接的前文。
  - 条件：脚注和应原样保留的数字有各自的适用检查。已有载荷应保留，复处理应沿项目允许的路径保留新结果。
  - 例子：上一条物理记录是脚注，当前正文实际接续更早的正文。把脚注当上一语义单元会得到 PHYSICAL_PREVIOUS_NOT_SEMANTIC。
  - 例子：普通正文没有脚注道要求时，分诊不会仅因缺脚注道而报缺口。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/human_required_triage.py:77-98`，`booktrans.production_worker.human_required_triage.pipeline_gaps`。
- 证据 2：`src/booktrans/production_worker/production_checkpoint.py:4624-4646`，`booktrans.production_worker.production_checkpoint._persist_reviewer_payload`。
- 证据 3：`src/booktrans/production_worker/semantic_review_group.py:152-262`，`booktrans.production_worker.semantic_review_group.build_semantic_review_group`。
- AI 源码分析：核对 pipeline_gaps 每一项判断，再看 _persist_reviewer_payload 的首次落盘约束。

**不能证明**：具体单元的实际缺口与修复结果。

**保留未知项**：具体单元的实际缺口与修复结果。

**疑点**：暂无列明疑点

**风险**：同一份 Evidence 支持多个独立主张，逐项核对后分别决定批准范围。

**AI 建议**：APPROVED。缺口核对按当前单元需要解释审核载荷的实际缺件。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 3. 提供 QA 摘要（候选协作）

**职责 / 关系**：process_unit 到达语义审核调用时传入确定性 QA 摘要。审核由 reviewer 合同处理。满足 DIRECT_CORE_PASS 的 v2 快速路径可以跳过此次审核调用。

**需要判断的 Claims**

- 起点职责：生产 harness_qa_record 从响应段构造带标签的候选，调用 FormatAnchorQA，并输出 unit_uid、display_id、passed 与 diagnostics。qa_codes 从诊断提取代码。
- 终点职责：候选职责：根据本地调度理由把任务绑定的候选结果送入审核合同边界，并验证审核返回类型、请求绑定和审核结果合同；具体 reviewer receiver dispatch 仍未知，静态事实不证明运行可达。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：语义审核可参考检查单来判断译文含义。检查单记录固定规则的结果。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/pipeline.py:344-557`，`booktrans.production_worker.pipeline.process_unit`。
- 证据 2：`src/booktrans/production_worker/pipeline.py:454-461`，`review_with_contract_boundary`。
- 证据 3：`src/booktrans/production_worker/pipeline.py:458-458`，`_qa_summary`。
- AI 源码分析：核对 QA record 的通过信号如何参与语义审核决策；这是原有候选关系。

**不能证明**：具体运行的 reviewer 接单者、实际调用及后续分诊情况。

**保留未知项**：具体运行的 reviewer 接单者、实际调用及后续分诊情况。

**疑点**：暂无列明疑点

**风险**：同一份 Evidence 支持多个独立主张，逐项核对后分别决定批准范围。

**AI 建议**：DEFERRED。本次可先暂缓核对旧衔接，保留与新分诊对象独立的 Pending 对照。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 4. 把复处理终态交给分诊（候选协作）

**职责 / 关系**：production_checkpoint.py 第 7489–7511 行从复处理结果取语义终态，与重建的上下文要求和持久化审核载荷一并交给 classify_human_required。该调用未传升级理由，且保留已有分诊记录。

**需要判断的 Claims**

- 起点职责：run_production_checkpoint 的既有 RAW 复处理分支（production_checkpoint.py 第 7441–7511 行）重建审核组、保存审核载荷、运行审核，再按单元首次保存 production_reprocess。_reprocess_binding_matches_current_group 校验可复用记录对应当前组及候选。分诊读取复处理后的语义终态。
- 终点职责：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：复查结果和当时实际保存的材料一起用来判去向。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:1665-1689`，`booktrans.production_worker.production_checkpoint._reprocess_record`。
- 证据 2：`src/booktrans/production_worker/production_checkpoint.py:4624-4646`，`booktrans.production_worker.production_checkpoint._persist_reviewer_payload`。
- 证据 3：`src/booktrans/production_worker/human_required_triage.py:101-151`，`booktrans.production_worker.human_required_triage.classify_human_required`。
- 证据 4：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- AI 源码分析：逐行核对 production_checkpoint.py 7489–7511，分诊接收当前复处理语义终态、上下文和载荷。此处未传升级理由。

**不能证明**：某次复处理已运行、已通过或已满足人工入口。

**保留未知项**：某次复处理已运行、已通过或已满足人工入口。

**疑点**：暂无列明疑点

**风险**：同一份 Evidence 支持多个独立主张，逐项核对后分别决定批准范围。

**AI 建议**：APPROVED。复处理交接的方向和参数与调用一致。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 5. 核对审核材料（候选分解）

**职责 / 关系**：classify_human_required 在非通过终态调用 pipeline_gaps，得到该单元的适用缺口清单。

**需要判断的 Claims**

- 起点职责：classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。
- 终点职责：pipeline_gaps 比较 required_context 与落盘 reviewer_payloads。没有载荷时直接报告缺载荷；之后检查 V2 版本，以及适用的续段组、组合同、脚注道、保留数字的结构身份及前一个语义单元绑定。_persist_reviewer_payload 按工单持久化，已有记录时不覆写。
- 关系与方向：分解；从上述起点指向上述终点。
- 关系解释：分诊内部有一步专门查材料缺在哪里。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/human_required_triage.py:101-151`，`booktrans.production_worker.human_required_triage.classify_human_required`。
- 证据 2：`src/booktrans/production_worker/human_required_triage.py:77-98`，`booktrans.production_worker.human_required_triage.pipeline_gaps`。
- AI 源码分析：核对 classify_human_required 调用 pipeline_gaps，先通过时分支提前返回。

**不能证明**：某次运行走到缺口检查，或所有实际缺口均被发现。

**保留未知项**：某次运行走到缺口检查，或所有实际缺口均被发现。

**疑点**：暂无列明疑点

**风险**：同一份 Evidence 支持多个独立主张，逐项核对后分别决定批准范围。

**AI 建议**：APPROVED。核对材料是分诊的一项内部职责，适用范围与源码一致。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

## 一次集中确认

您可以直接回复，例如："对象 1 可批准完整 Packet，理由……；对象 2 暂缓，理由……；对象 3 拒绝，理由……。请整理最终决定清单。" 未提及的对象保持 Pending。Codex 展示包含中文名称、稳定身份、决定、理由和完整范围的最终清单后，您只需对该明确清单确认一次。

## 审核附录

以下是同一份清单的完整审核范围。批准只覆盖对应对象的整个 Packet 和全部 Claims；若只认可其中一部分，请暂缓并重新准备材料。

### 对象 1：质量异常分诊 的完整范围

- 源码快照：`1cce68ddbd9f75cd0344a6547ccf792e93bf9758`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "quality-human-required-triage"}
  - **NAME**（来源：candidate-fact.name）："质量异常分诊"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "分诊统一决定复处理结果是否已解决、缺材料、未知或可送人工。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["材料有缺口：按当前单元的要求补齐审核上下文，再在允许的复处理路径重新核对。", "复处理已通过：分诊返回 RESOLVED。复处理仍为 HUMAN_REQUIRED 时，必须有齐全的适用材料和明确的升级理由才能进入人工入口。", "尚无复处理终态且没有缺口时，结果为 UNKNOWN。"], "examples": ["仓库 Chapter 1 的历史记录（docs/DECISIONS.md 第 197、225 行）：body.p.01102 的正文以 inevi- 截断。核对 OOXML 定位、分节关系与 PDF 阅读顺序后，发现续文在 footer39.xml 的 table.，因而重分类为可恢复的结构续接。", "已有正文续段对应的审核组和上下文，复处理仍报 HUMAN_REQUIRED，但只有「重试已用完」而没有可追溯的实质语义缺陷理由，仍拒绝放行。", "分诊测试中，同一份齐全的正文续段材料在复处理仍为 HUMAN_REQUIRED 且附有 RECOVERY_EXHAUSTED_MATERIAL_DEFECT 时进入 TRUE_SEMANTIC_HUMAN。"], "rule": "看到「需要人工」先查材料、再看复查结果。复查仍卡在语义判断、材料齐全，而且有证据说明自动处理已无法解决，才可交人工裁决。", "title": "同样写着 HUMAN_REQUIRED，为什么去向不同？", "unknowns": "历史 Chapter 1 案例说明为何要补材料；它早于这里的生产分诊路径。后两个是按静态规则和仓库测试构造的对照。要确认某次生产实际走了哪一支，需要该单元的审核载荷、复处理记录、分诊及升级记录。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da", "evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "role": "python_definition"}, {"evidence_id": "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da", "role": "python_definition"}, {"evidence_id": "evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体批次是否复处理、是否送审；历史续段案例早于当前生产分诊。"], "zero_dependency_reason": "直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。"}

- Evidence 定位：

  - `evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f`：`src/booktrans/production_worker/human_required_triage.py:101-151`；symbol `booktrans.production_worker.human_required_triage.classify_human_required`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0`：`src/booktrans/production_worker/human_required_triage.py:77-98`；symbol `booktrans.production_worker.human_required_triage.pipeline_gaps`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:590f60c9708de8ddf1ffdac19fc362bd39840440b51cc1e705e09ae60f14d8da`：`src/booktrans/production_worker/production_checkpoint.py:590-608`；symbol `booktrans.production_worker.production_checkpoint._human_escalation_reason`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:c422a068c0dd6143069713f3336b63726dab6a0f08110cda84d11a6d58705a0e`：`src/booktrans/production_worker/human_required_triage.py:34-36`；symbol `booktrans.production_worker.human_required_triage.assert_human_adjudication_allowed`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
- 零正式架构依赖：直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。
- 保留未知项：具体批次是否复处理、是否送审；历史续段案例早于当前生产分诊。

### 对象 2：审核上下文缺口 的完整范围

- 源码快照：`1cce68ddbd9f75cd0344a6547ccf792e93bf9758`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "quality-review-context-gaps"}
  - **NAME**（来源：candidate-fact.name）："审核上下文缺口"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "缺口核对按当前单元需要解释审核载荷的实际缺件。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："pipeline_gaps 比较 required_context 与落盘 reviewer_payloads。没有载荷时直接报告缺载荷；之后检查 V2 版本，以及适用的续段组、组合同、脚注道、保留数字的结构身份及前一个语义单元绑定。_persist_reviewer_payload 按工单持久化，已有记录时不覆写。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["载荷不存在时，先查该工单的 reviewer_payloads。正文续段要核对审核组和语义上相接的前文。", "脚注和应原样保留的数字有各自的适用检查。已有载荷应保留，复处理应沿项目允许的路径保留新结果。"], "examples": ["上一条物理记录是脚注，当前正文实际接续更早的正文。把脚注当上一语义单元会得到 PHYSICAL_PREVIOUS_NOT_SEMANTIC。", "普通正文没有脚注道要求时，分诊不会仅因缺脚注道而报缺口。"], "rule": "先查系统保存的审核材料，然后按这个单元实际需要逐项核对。缺的是可定位的材料，例如正文续段所属的审核组，或它真正接续的上一段。", "title": "先补哪份材料？"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "evidence:sha256:f90a7e06eda966e54fe0f6c59a1f83c80c27307742d5c0a4a5e3f7d93e91cf4c", "evidence:sha256:aa70f8e13feda6e1f66b1c114a414539e8276a23a47c4288fda44b5dcb45cae1"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f90a7e06eda966e54fe0f6c59a1f83c80c27307742d5c0a4a5e3f7d93e91cf4c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:aa70f8e13feda6e1f66b1c114a414539e8276a23a47c4288fda44b5dcb45cae1", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体单元的实际缺口与修复结果。"], "zero_dependency_reason": "直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。"}

- Evidence 定位：

  - `evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0`：`src/booktrans/production_worker/human_required_triage.py:77-98`；symbol `booktrans.production_worker.human_required_triage.pipeline_gaps`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:f90a7e06eda966e54fe0f6c59a1f83c80c27307742d5c0a4a5e3f7d93e91cf4c`：`src/booktrans/production_worker/production_checkpoint.py:4624-4646`；symbol `booktrans.production_worker.production_checkpoint._persist_reviewer_payload`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:aa70f8e13feda6e1f66b1c114a414539e8276a23a47c4288fda44b5dcb45cae1`：`src/booktrans/production_worker/semantic_review_group.py:152-262`；symbol `booktrans.production_worker.semantic_review_group.build_semantic_review_group`；文件 SHA-256 `dcdc5f2d52fef8ddd5b9d5eab68e24ecd9729fb52a09964254b50a279372081d`。
- 零正式架构依赖：直接绑定静态定义和当前讲解；与其他候选共享证据不构成批准依赖。
- 保留未知项：具体单元的实际缺口与修复结果。

### 对象 3：提供 QA 摘要 的完整范围

- 源码快照：`1cce68ddbd9f75cd0344a6547ccf792e93bf9758`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:quality-qa-record-to-semantic-review-contract-boundary"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "quality-qa-record", "responsibility": "生产 harness_qa_record 从响应段构造带标签的候选，调用 FormatAnchorQA，并输出 unit_uid、display_id、passed 与 diagnostics。qa_codes 从诊断提取代码。"}, "target": {"node_id": "semantic-review-contract-boundary", "responsibility": "候选职责：根据本地调度理由把任务绑定的候选结果送入审核合同边界，并验证审核返回类型、请求绑定和审核结果合同；具体 reviewer receiver dispatch 仍未知，静态事实不证明运行可达。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "quality-qa-record", "target_node_id": "semantic-review-contract-boundary"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "提供 QA 摘要", "plain_explanation": "语义审核可参考检查单来判断译文含义。检查单记录固定规则的结果。", "professional_description": "process_unit 到达语义审核调用时传入确定性 QA 摘要。审核由 reviewer 合同处理。满足 DIRECT_CORE_PASS 的 v2 快速路径可以跳过此次审核调用。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:1330bb40914dc1def7813d5192e5543a35f76d203a505ea8193c09b403976925", "role": "python_definition"}, {"evidence_id": "evidence:sha256:21bdd7d118512a9003b58a70c49bed4c10f42a27df0ef5a88614b4f5e363b8e5", "role": "python_call"}, {"evidence_id": "evidence:sha256:fb6927f10564c9c02c296502861b6e10148849dc6470f19a3653a05a4a7b6dfd", "role": "python_call"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体运行的 reviewer 接单者、实际调用及后续分诊情况。"], "zero_dependency_reason": "直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。"}

- Evidence 定位：

  - `evidence:sha256:1330bb40914dc1def7813d5192e5543a35f76d203a505ea8193c09b403976925`：`src/booktrans/production_worker/pipeline.py:344-557`；symbol `booktrans.production_worker.pipeline.process_unit`；文件 SHA-256 `4c8d8fea1682f8efba066c1ba95b807c7971ed7f6998a4b26482980bdacf1d67`。
  - `evidence:sha256:21bdd7d118512a9003b58a70c49bed4c10f42a27df0ef5a88614b4f5e363b8e5`：`src/booktrans/production_worker/pipeline.py:454-461`；symbol `review_with_contract_boundary`；文件 SHA-256 `4c8d8fea1682f8efba066c1ba95b807c7971ed7f6998a4b26482980bdacf1d67`。
  - `evidence:sha256:fb6927f10564c9c02c296502861b6e10148849dc6470f19a3653a05a4a7b6dfd`：`src/booktrans/production_worker/pipeline.py:458-458`；symbol `_qa_summary`；文件 SHA-256 `4c8d8fea1682f8efba066c1ba95b807c7971ed7f6998a4b26482980bdacf1d67`。
- 零正式架构依赖：直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。
- 保留未知项：具体运行的 reviewer 接单者、实际调用及后续分诊情况。

### 对象 4：把复处理终态交给分诊 的完整范围

- 源码快照：`1cce68ddbd9f75cd0344a6547ccf792e93bf9758`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:quality-reprocessing-record-to-quality-human-required-triage"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "quality-reprocessing-record", "responsibility": "run_production_checkpoint 的既有 RAW 复处理分支（production_checkpoint.py 第 7441–7511 行）重建审核组、保存审核载荷、运行审核，再按单元首次保存 production_reprocess。_reprocess_binding_matches_current_group 校验可复用记录对应当前组及候选。分诊读取复处理后的语义终态。"}, "target": {"node_id": "quality-human-required-triage", "responsibility": "classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "quality-reprocessing-record", "target_node_id": "quality-human-required-triage"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "把复处理终态交给分诊", "plain_explanation": "复查结果和当时实际保存的材料一起用来判去向。", "professional_description": "production_checkpoint.py 第 7489–7511 行从复处理结果取语义终态，与重建的上下文要求和持久化审核载荷一并交给 classify_human_required。该调用未传升级理由，且保留已有分诊记录。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:1bfcdbc5df4122352b3aedbc33ac36eab54b6cd656d8f54e2be1f37ab22f5fa5", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f90a7e06eda966e54fe0f6c59a1f83c80c27307742d5c0a4a5e3f7d93e91cf4c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次复处理已运行、已通过或已满足人工入口。"], "zero_dependency_reason": "直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。"}

- Evidence 定位：

  - `evidence:sha256:1bfcdbc5df4122352b3aedbc33ac36eab54b6cd656d8f54e2be1f37ab22f5fa5`：`src/booktrans/production_worker/production_checkpoint.py:1665-1689`；symbol `booktrans.production_worker.production_checkpoint._reprocess_record`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:f90a7e06eda966e54fe0f6c59a1f83c80c27307742d5c0a4a5e3f7d93e91cf4c`：`src/booktrans/production_worker/production_checkpoint.py:4624-4646`；symbol `booktrans.production_worker.production_checkpoint._persist_reviewer_payload`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f`：`src/booktrans/production_worker/human_required_triage.py:101-151`；symbol `booktrans.production_worker.human_required_triage.classify_human_required`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
- 零正式架构依赖：直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。
- 保留未知项：某次复处理已运行、已通过或已满足人工入口。

### 对象 5：核对审核材料 的完整范围

- 源码快照：`1cce68ddbd9f75cd0344a6547ccf792e93bf9758`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-decomposition", "object_id": "candidate-decomposition:quality-human-required-triage-to-quality-review-context-gaps"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "quality-human-required-triage", "responsibility": "classify_human_required 先识别 MODEL_ACCEPTED 或 HUMAN_APPROVED，再对照 pipeline_gaps。仅在复处理终态为 HUMAN_REQUIRED、缺口为空且传入明确升级理由时返回 TRUE_SEMANTIC_HUMAN。生产路径另由 _human_escalation_reason 核对是否有实质语义缺陷及恢复是否用尽。单有 auto_repair_exhausted 标志不会放行。"}, "target": {"node_id": "quality-review-context-gaps", "responsibility": "pipeline_gaps 比较 required_context 与落盘 reviewer_payloads。没有载荷时直接报告缺载荷；之后检查 V2 版本，以及适用的续段组、组合同、脚注道、保留数字的结构身份及前一个语义单元绑定。_persist_reviewer_payload 按工单持久化，已有记录时不覆写。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "quality-human-required-triage", "target_node_id": "quality-review-context-gaps"}, "family": "decomposition"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "核对审核材料", "plain_explanation": "分诊内部有一步专门查材料缺在哪里。", "professional_description": "classify_human_required 在非通过终态调用 pipeline_gaps，得到该单元的适用缺口清单。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f", "role": "python_definition"}, {"evidence_id": "evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次运行走到缺口检查，或所有实际缺口均被发现。"], "zero_dependency_reason": "直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。"}

- Evidence 定位：

  - `evidence:sha256:240ed99461d8fff134ac8e139c0e6d581503f5891f0c56483017b7eb01dc0d0f`：`src/booktrans/production_worker/human_required_triage.py:101-151`；symbol `booktrans.production_worker.human_required_triage.classify_human_required`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
  - `evidence:sha256:626951eb521ef934ece344937f5250eda1d7070e7d33d15d40f4e117720a35e0`：`src/booktrans/production_worker/human_required_triage.py:77-98`；symbol `booktrans.production_worker.human_required_triage.pipeline_gaps`；文件 SHA-256 `f3c3481c11eb221b4bc025ce128d9177cf58c8a7ae50bee44e23aaeb8149a64f`。
- 零正式架构依赖：直接核对调用和精确端点绑定；不借用两端或其他关系的审核结论。
- 保留未知项：某次运行走到缺口检查，或所有实际缺口均被发现。

## 技术定位

以下索引仅供追溯；完整 Packet 原文也保存在 `batch-review.json`。

- 对象 1：`batch-review.json` → `objects` → `candidate-node::quality-human-required-triage`；Packet `f0b9b79929e30b7372aa7c4b7397e252f006d8cc279b7ba7f4cb3b6864b014f6`。
- 对象 2：`batch-review.json` → `objects` → `candidate-node::quality-review-context-gaps`；Packet `88be5ee9eec59bbd02e5a08fad19358afa1b7515efd4eb42525fce25312af3a8`。
- 对象 3：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:quality-qa-record-to-semantic-review-contract-boundary`；Packet `f16e95bbbd42c97cb115406145b35ceaaf2b7d45d98b04bd0e18c09367c94b6a`。
- 对象 4：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:quality-reprocessing-record-to-quality-human-required-triage`；Packet `276be49b18949ca66da4d5a7cb52d8dbf7d2822355d7701833b955a6ee44ae34`。
- 对象 5：`batch-review.json` → `objects` → `candidate-decomposition::candidate-decomposition:quality-human-required-triage-to-quality-review-context-gaps`；Packet `6f072f7c1aa51b2af82ed37defa73ea9f47fe305a03da208ab19e26eb4e12f31`。

