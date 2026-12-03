# Architecture Explorer 集中审核清单

> 这是候选材料。AI 建议不等于 Owner 决定；每项默认 Pending。技术原文见同目录 `batch-review.json`。

本批 6 项。您可在聊天中按下方序号说明各项意图和理由；Codex 先展示逐对象最终决定清单，您核对后一次集中确认。未明确决定的对象保持 Pending。

## 审核主题：从最终 QA 到实际批次发布

### 1. 批次收口与发布记录（候选职责）

**职责 / 关系**：批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。

**需要判断的 Claims**

- 职责：批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。
- 分类依据：批次收口核对适用的终结门禁、冻结成员和完成顺序，写完成报告及进度。
- 阅读问题：到哪里查某批实际发布？
- 通俗解释：要确认某批实际纳入生产发布，找到该批写入的完成报告和对应进度，再核对它们引用的冻结工单、封存清单与门禁。
  - 条件：用同一来源指纹和批次标识，核对 full_book_batch_NNN_completion_report.json 的 COMPLETE 和 canonical_close，以及相应 full_book_progress_vN.json 的 latest_completed_batch。
  - 条件：核对冻结选择与封存清单的工单身份和顺序。通用门禁批次同时核对报告绑定的 gate、债务清单及哈希与当前状态摘要。
  - 例子：只有一份 PASS 门禁时，可以继续核对能否收口。找到相互对应的完成报告和进度，并核实它们所绑定的工单，才有这批实际收口的记录。
- 仍需核对：这里的发布指生产批次收口。整书候选、视觉验收及对外交付各有独立运行证据。

**Evidence 与源码支持**

- 证据 1：`scripts/advance_full_book_batch013.py:128-375`，`scripts.advance_full_book_batch013.main`。
- 证据 2：`scripts/advance_full_book_batch013.py:90-125`，`scripts.advance_full_book_batch013._release_gate_for_close`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对冻结选择、派生集合、终结门禁与完成报告写入。

**保留未知项**：某个批次是否已收口，以及整书视觉验收与外部交付。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：完成报告是批次收口依据，整书候选或交付要各自查工件。

**AI 建议**：APPROVED。建议仅确认收口工件的生成规则与仍需核对的材料。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 2. 批次发布债务与门禁（候选职责）

**职责 / 关系**：Worker 保存带候选绑定的 resolution_queue_deferred_debts/<display_id>.json。批次债务核对读取已封存的输入、阶段债务工件与当前候选。APPLY 核对或处理债务并写入清单及门禁；FINALIZE_ONLY 重新投影，要求当前债务为零，写入带当前状态摘要的 v2 清单和门禁。

**需要判断的 Claims**

- 职责：Worker 保存带候选绑定的 resolution_queue_deferred_debts/<display_id>.json。批次债务核对读取已封存的输入、阶段债务工件与当前候选。APPLY 核对或处理债务并写入清单及门禁；FINALIZE_ONLY 重新投影，要求当前债务为零，写入带当前状态摘要的 v2 清单和门禁。
- 分类依据：批次运行从封存输入投影当前候选与债务并写门禁。
- 阅读问题：延后的语义债务在批次边界怎样收口？
- 通俗解释：在批次边界重看现在还欠哪些语义处理。债务为零时可以生成收口门禁，收口程序随后核对门禁与当前批次工件。
  - 条件：先核对批次与已封存的输入，再用工单号、Checkpoint 与候选绑定核对债务工件；能否消债取决于当前候选状态。
  - 条件：FINALIZE_ONLY 依赖零当前债务，不调用模型。它写出的终结门禁记录 PASS、零未解决项，以及完整性和候选权威性通过。
  - 例子：最终 QA 的旧报告保留原有债务记录。后续解决走独立工件，审核时可追溯原记录和后来的解决结果。
- 仍需核对：某次是否需要人工裁决、清单是否已落盘，须查看当次工件。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:1514-1589`，`booktrans.production_worker.production_checkpoint._persist_deferred_semantic_debt`。
- 证据 2：`scripts/production/reconcile_release_boundary.py:102-121`，`scripts.production.reconcile_release_boundary._collect_debts`。
- 证据 3：`scripts/production/reconcile_release_boundary.py:397-612`，`scripts.production.reconcile_release_boundary.run`。
- 证据 4：`src/booktrans/harness/release_membership.py:113-221`，`booktrans.harness.release_membership._generic_release_resolved_ids`。
- 证据 5：`scripts/advance_full_book_batch013.py:90-125`，`scripts.advance_full_book_batch013._release_gate_for_close`。
- 证据 6：`scripts/production/reconcile_release_boundary.py:64-77`，`scripts.production.reconcile_release_boundary._manifest_path`。
- 证据 7：`scripts/production/reconcile_release_boundary.py:80-94`，`scripts.production.reconcile_release_boundary._checkpoints`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对 APPLY、FINALIZE_ONLY 和零债务条件。

**保留未知项**：某次债务是否清零，门禁和债务清单是否已落盘。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：把 APPLY 的 PASS 当作终结门禁会误判收口。

**AI 建议**：APPROVED。建议仅确认债务核对的读写职责与适用边界。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 3. Checkpoint 最终 QA 证据（候选职责）

**职责 / 关系**：Checkpoint Worker 将确定性 QA 的 records、最终批准 UID 和延后语义债务 UID 写入 translation_final_qa_report.json。发布成员派生读取这份报告与工作范围，按 UID 比对批准和债务，用 display_id 核对工单身份。

**需要判断的 Claims**

- 职责：Checkpoint Worker 将确定性 QA 的 records、最终批准 UID 和延后语义债务 UID 写入 translation_final_qa_report.json。发布成员派生读取这份报告与工作范围，按 UID 比对批准和债务，用 display_id 核对工单身份。
- 分类依据：Worker 持久化通过记录、批准 UID 和延后债务，成员派生读取。
- 阅读问题：最终 QA 通过了，这份译文就发布了吗？
- 通俗解释：先看这项确定性检查有没有通过，再看译文能不能计入发布集合。要知道某批是否已经发布，还要核对该批的正式收口记录。
  - 条件：检查通过：在 records 中找到工单及其 UID，查看 passed。
  - 条件：报告准入：若有 final_approved_unit_uids，UID 必须在其中。UID 也必须没有列在 deferred_semantic_debt_unit_uids 中，通过记录的 display_id 还须属于当前范围。
  - 条件：实际批次发布：沿发布交接核对已写入的批次完成报告、同批进度及它们引用的工件。
  - 例子：按源码规则取一张此前未批准的工单 A。A 的确定性 QA 通过，受限恢复已经用尽，当前候选通过权威性、影响范围和核心完整性检查。Worker 将余下的语义问题归为可延后的债务，记录 passed 并把 A 的 UID 列入延后债务。单靠这份报告，成员派生会跳过 A。
  - 例子：若后来取得与 A 正确绑定的人工批准或适用门禁依据，成员派生可补入 A。是否完成该批发布，仍要查看对应的收口工件。
- 仍需核对：A 是用于复走真实规则的示例。具体哪一单存在债务、后续获准或随批发布，需要该次运行的不可变工件。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/production_worker/production_checkpoint.py:1007-1348`，`booktrans.production_worker.production_checkpoint.canonical_production_disposition`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:1514-1589`，`booktrans.production_worker.production_checkpoint._persist_deferred_semantic_debt`。
- 证据 4：`src/booktrans/harness/release_membership.py:283-320`，`booktrans.harness.release_membership.derive_release_membership`。
- 证据 5：`scripts/advance_full_book_batch013.py:128-375`，`scripts.advance_full_book_batch013.main`。
- 证据 6：`src/booktrans/harness/batch_manifest.py:218-303`，`booktrans.harness.batch_manifest._checkpoint_summary`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对真实 Worker 的报告写入与成员派生的排除规则。

**保留未知项**：具体工单的 QA、债务、终态和批次收口结果。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：把通过记录或封存当成收口会误报实际发布。

**AI 建议**：APPROVED。建议仅确认三个判断的静态区别及例子的适用条件。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 4. 发布成员证据准入（候选职责）

**职责 / 关系**：derive_release_membership 从 scope 的 ALREADY_APPROVED 起算，读取不可变最终 QA 报告。报告提供批准 UID 列表时取其约束，始终排除报告列出的延后债务 UID，随后合并有效的人审和门禁路径。

**需要判断的 Claims**

- 职责：derive_release_membership 从 scope 的 ALREADY_APPROVED 起算，读取不可变最终 QA 报告。报告提供批准 UID 列表时取其约束，始终排除报告列出的延后债务 UID，随后合并有效的人审和门禁路径。
- 分类依据：成员派生根据当前范围、最终 QA 及适用终态决定工单准入。
- 阅读问题：发布集合会接纳哪条记录？
- 通俗解释：用工单号找到记录，再用 UID 确认通过和批准指的是同一个翻译单元。报告里的延后债务仍需要后续处理。
  - 条件：对报告路径同时核对 passed、批准 UID（旧报告可以没有批准列表）、延后债务及范围内工单号。
  - 条件：对后补路径核对人工批准的终态绑定。通用门禁也可提供依据：逐项解决需绑定当前候选及解决记录；终结门禁引用零债务投影，并由成员派生读取该批冻结选择。
  - 例子：当报告提供批准列表时，UID 缺席就跳过。即使同一 UID 同时出现在批准和延后债务列表，仍从这份报告的准入路径跳过。
  - 例子：通用门禁可能因另一单仍欠债务而阻塞整批。一条已满足绑定条件的解决记录仍可补入成员集合；整批收口另查终结门禁。
- 仍需核对：最终集合还要计入范围内原已批准的工单及有效后补证据。实际批次发布另需收口材料。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/harness/release_membership.py:283-320`，`booktrans.harness.release_membership.derive_release_membership`。
- 证据 2：`src/booktrans/harness/release_membership.py:224-280`，`booktrans.harness.release_membership.human_approved_release_ids`。
- 证据 3：`src/booktrans/harness/release_membership.py:113-221`，`booktrans.harness.release_membership._generic_release_resolved_ids`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对批准 UID 可选、延后债务排除及后补路径。

**保留未知项**：某次派生所用的范围、报告、人工批准和门禁版本。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：批次阻塞时，已绑定解决项仍可能进入派生集合。

**AI 建议**：APPROVED。建议仅确认准入字段与后补路径的静态条件。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 5. 终结门禁交给批次收口（候选协作）

**职责 / 关系**：债务核对把终结门禁和零债务投影持久化。收口读取适用门禁，校验批次、PASS、完整性、候选权威性、债务清单的哈希及状态摘要。

**需要判断的 Claims**

- 起点职责：Worker 保存带候选绑定的 resolution_queue_deferred_debts/<display_id>.json。批次债务核对读取已封存的输入、阶段债务工件与当前候选。APPLY 核对或处理债务并写入清单及门禁；FINALIZE_ONLY 重新投影，要求当前债务为零，写入带当前状态摘要的 v2 清单和门禁。
- 终点职责：批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：收口从门禁和债务清单判断当前批次能否关账。完成报告记录它使用的工件绑定。

**Evidence 与源码支持**

- 证据 1：`scripts/production/reconcile_release_boundary.py:397-612`，`scripts.production.reconcile_release_boundary.run`。
- 证据 2：`scripts/advance_full_book_batch013.py:90-125`，`scripts.advance_full_book_batch013._release_gate_for_close`。
- 证据 3：`scripts/advance_full_book_batch013.py:128-375`，`scripts.advance_full_book_batch013.main`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对终结门禁写入与收口读取是同一批、同一份债务投影。

**保留未知项**：对应批次工件是否生成且有效。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：收口需要有效终结门禁，实际完成还要查已写报告及进度。

**AI 建议**：APPROVED。建议仅确认门禁与投影从债务核对流向收口及绑定条件。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 6. 派生集合供收口核对本批工单（候选协作）

**职责 / 关系**：收口调用 derive_release_membership，逐项确认封存工单都在返回集合，并验证总数符合该模式下的进度预期。

**需要判断的 Claims**

- 起点职责：候选职责：从权威范围与既有通过记录派生发布成员资格，并按源顺序确定剩余工作。
- 终点职责：批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：发布集合回答哪些工单可计入。收口用它检查这批是否齐全，成功后才写下完成记录。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/harness/release_membership.py:283-320`，`booktrans.harness.release_membership.derive_release_membership`。
- 证据 2：`scripts/advance_full_book_batch013.py:128-375`，`scripts.advance_full_book_batch013.main`。
- AI 源码分析：按共同基线的 Evidence 核对静态规则和输入输出。示例沿真实代码路径复走。

**不能证明**：核对收口直接调用成员派生并检查已封存工单与总数。

**保留未知项**：对应批次工件是否生成且有效。

**疑点**：需要本次运行工件才能核对实际结果。

**风险**：派生集合可能已包含一单，批次收口可能尚未完成。

**AI 建议**：APPROVED。建议仅确认收口消费派生集合及对成员与数量的检查。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

## 一次集中确认

您可以直接回复，例如："对象 1 可批准完整 Packet，理由……；对象 2 暂缓，理由……；对象 3 拒绝，理由……。请整理最终决定清单。" 未提及的对象保持 Pending。Codex 展示包含中文名称、稳定身份、决定、理由和完整范围的最终清单后，您只需对该明确清单确认一次。

## 审核附录

以下是同一份清单的完整审核范围。批准只覆盖对应对象的整个 Packet 和全部 Claims；若只认可其中一部分，请暂缓并重新准备材料。

### 对象 1：批次收口与发布记录 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "batch-canonical-close-records"}
  - **NAME**（来源：candidate-fact.name）："批次收口与发布记录"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "批次收口核对适用的终结门禁、冻结成员和完成顺序，写完成报告及进度。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["用同一来源指纹和批次标识，核对 full_book_batch_NNN_completion_report.json 的 COMPLETE 和 canonical_close，以及相应 full_book_progress_vN.json 的 latest_completed_batch。", "核对冻结选择与封存清单的工单身份和顺序。通用门禁批次同时核对报告绑定的 gate、债务清单及哈希与当前状态摘要。"], "examples": ["只有一份 PASS 门禁时，可以继续核对能否收口。找到相互对应的完成报告和进度，并核实它们所绑定的工单，才有这批实际收口的记录。"], "rule": "要确认某批实际纳入生产发布，找到该批写入的完成报告和对应进度，再核对它们引用的冻结工单、封存清单与门禁。", "title": "到哪里查某批实际发布？", "unknowns": "这里的发布指生产批次收口。整书候选、视觉验收及对外交付各有独立运行证据。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "role": "python_definition"}, {"evidence_id": "evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某个批次是否已收口，以及整书视觉验收与外部交付。"], "zero_dependency_reason": "Packet 直接绑定候选源码 Evidence，范围限于该对象。"}

- Evidence 定位：

  - `evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337`：`scripts/advance_full_book_batch013.py:128-375`；symbol `scripts.advance_full_book_batch013.main`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
  - `evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4`：`scripts/advance_full_book_batch013.py:90-125`；symbol `scripts.advance_full_book_batch013._release_gate_for_close`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
- 零正式架构依赖：Packet 直接绑定候选源码 Evidence，范围限于该对象。
- 保留未知项：某个批次是否已收口，以及整书视觉验收与外部交付。

### 对象 2：批次发布债务与门禁 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "batch-release-debt-reconciliation"}
  - **NAME**（来源：candidate-fact.name）："批次发布债务与门禁"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "批次运行从封存输入投影当前候选与债务并写门禁。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："Worker 保存带候选绑定的 resolution_queue_deferred_debts/<display_id>.json。批次债务核对读取已封存的输入、阶段债务工件与当前候选。APPLY 核对或处理债务并写入清单及门禁；FINALIZE_ONLY 重新投影，要求当前债务为零，写入带当前状态摘要的 v2 清单和门禁。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["先核对批次与已封存的输入，再用工单号、Checkpoint 与候选绑定核对债务工件；能否消债取决于当前候选状态。", "FINALIZE_ONLY 依赖零当前债务，不调用模型。它写出的终结门禁记录 PASS、零未解决项，以及完整性和候选权威性通过。"], "examples": ["最终 QA 的旧报告保留原有债务记录。后续解决走独立工件，审核时可追溯原记录和后来的解决结果。"], "rule": "在批次边界重看现在还欠哪些语义处理。债务为零时可以生成收口门禁，收口程序随后核对门禁与当前批次工件。", "title": "延后的语义债务在批次边界怎样收口？", "unknowns": "某次是否需要人工裁决、清单是否已落盘，须查看当次工件。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c", "evidence:sha256:092b7d85502c635a93142f63c34996fca4afe123064e8ffc5fd07ebff1176b49", "evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240", "evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0", "evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4", "evidence:sha256:b7053fb691a1010a0586fd14f4b8c4112f15344eb74c62e0a73844523dee3b8c", "evidence:sha256:858144e9eb76bc3664fec9510a7582cad32816d5100498221e17d66e1cbfdb43"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:092b7d85502c635a93142f63c34996fca4afe123064e8ffc5fd07ebff1176b49", "role": "python_definition"}, {"evidence_id": "evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240", "role": "python_definition"}, {"evidence_id": "evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b7053fb691a1010a0586fd14f4b8c4112f15344eb74c62e0a73844523dee3b8c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:858144e9eb76bc3664fec9510a7582cad32816d5100498221e17d66e1cbfdb43", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次债务是否清零，门禁和债务清单是否已落盘。"], "zero_dependency_reason": "Packet 直接绑定候选源码 Evidence，范围限于该对象。"}

- Evidence 定位：

  - `evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c`：`src/booktrans/production_worker/production_checkpoint.py:1514-1589`；symbol `booktrans.production_worker.production_checkpoint._persist_deferred_semantic_debt`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:092b7d85502c635a93142f63c34996fca4afe123064e8ffc5fd07ebff1176b49`：`scripts/production/reconcile_release_boundary.py:102-121`；symbol `scripts.production.reconcile_release_boundary._collect_debts`；文件 SHA-256 `d42c37f203263ae5caad4b3b555cb55a849d7d1fec4a4f6ae2ba9301e8e5494c`。
  - `evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240`：`scripts/production/reconcile_release_boundary.py:397-612`；symbol `scripts.production.reconcile_release_boundary.run`；文件 SHA-256 `d42c37f203263ae5caad4b3b555cb55a849d7d1fec4a4f6ae2ba9301e8e5494c`。
  - `evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0`：`src/booktrans/harness/release_membership.py:113-221`；symbol `booktrans.harness.release_membership._generic_release_resolved_ids`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
  - `evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4`：`scripts/advance_full_book_batch013.py:90-125`；symbol `scripts.advance_full_book_batch013._release_gate_for_close`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
  - `evidence:sha256:b7053fb691a1010a0586fd14f4b8c4112f15344eb74c62e0a73844523dee3b8c`：`scripts/production/reconcile_release_boundary.py:64-77`；symbol `scripts.production.reconcile_release_boundary._manifest_path`；文件 SHA-256 `d42c37f203263ae5caad4b3b555cb55a849d7d1fec4a4f6ae2ba9301e8e5494c`。
  - `evidence:sha256:858144e9eb76bc3664fec9510a7582cad32816d5100498221e17d66e1cbfdb43`：`scripts/production/reconcile_release_boundary.py:80-94`；symbol `scripts.production.reconcile_release_boundary._checkpoints`；文件 SHA-256 `d42c37f203263ae5caad4b3b555cb55a849d7d1fec4a4f6ae2ba9301e8e5494c`。
- 零正式架构依赖：Packet 直接绑定候选源码 Evidence，范围限于该对象。
- 保留未知项：某次债务是否清零，门禁和债务清单是否已落盘。

### 对象 3：Checkpoint 最终 QA 证据 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "checkpoint-final-qa-evidence"}
  - **NAME**（来源：candidate-fact.name）："Checkpoint 最终 QA 证据"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "Worker 持久化通过记录、批准 UID 和延后债务，成员派生读取。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："Checkpoint Worker 将确定性 QA 的 records、最终批准 UID 和延后语义债务 UID 写入 translation_final_qa_report.json。发布成员派生读取这份报告与工作范围，按 UID 比对批准和债务，用 display_id 核对工单身份。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["检查通过：在 records 中找到工单及其 UID，查看 passed。", "报告准入：若有 final_approved_unit_uids，UID 必须在其中。UID 也必须没有列在 deferred_semantic_debt_unit_uids 中，通过记录的 display_id 还须属于当前范围。", "实际批次发布：沿发布交接核对已写入的批次完成报告、同批进度及它们引用的工件。"], "examples": ["按源码规则取一张此前未批准的工单 A。A 的确定性 QA 通过，受限恢复已经用尽，当前候选通过权威性、影响范围和核心完整性检查。Worker 将余下的语义问题归为可延后的债务，记录 passed 并把 A 的 UID 列入延后债务。单靠这份报告，成员派生会跳过 A。", "若后来取得与 A 正确绑定的人工批准或适用门禁依据，成员派生可补入 A。是否完成该批发布，仍要查看对应的收口工件。"], "rule": "先看这项确定性检查有没有通过，再看译文能不能计入发布集合。要知道某批是否已经发布，还要核对该批的正式收口记录。", "title": "最终 QA 通过了，这份译文就发布了吗？", "unknowns": "A 是用于复走真实规则的示例。具体哪一单存在债务、后续获准或随批发布，需要该次运行的不可变工件。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "evidence:sha256:596a63f9d523cafc71fc693e6f5f1e40df69b3b4a4b680d12679c718ff2dd374", "evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c", "evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b", "evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:596a63f9d523cafc71fc693e6f5f1e40df69b3b4a4b680d12679c718ff2dd374", "role": "python_definition"}, {"evidence_id": "evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b", "role": "python_definition"}, {"evidence_id": "evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "role": "python_definition"}, {"evidence_id": "evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体工单的 QA、债务、终态和批次收口结果。"], "zero_dependency_reason": "Packet 直接绑定候选源码 Evidence，范围限于该对象。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:596a63f9d523cafc71fc693e6f5f1e40df69b3b4a4b680d12679c718ff2dd374`：`src/booktrans/production_worker/production_checkpoint.py:1007-1348`；symbol `booktrans.production_worker.production_checkpoint.canonical_production_disposition`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:df6eb8420781402022f6aa2fd507eed17c0ebe1847e444ebbee63db2017cac7c`：`src/booktrans/production_worker/production_checkpoint.py:1514-1589`；symbol `booktrans.production_worker.production_checkpoint._persist_deferred_semantic_debt`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b`：`src/booktrans/harness/release_membership.py:283-320`；symbol `booktrans.harness.release_membership.derive_release_membership`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
  - `evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337`：`scripts/advance_full_book_batch013.py:128-375`；symbol `scripts.advance_full_book_batch013.main`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
  - `evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a`：`src/booktrans/harness/batch_manifest.py:218-303`；symbol `booktrans.harness.batch_manifest._checkpoint_summary`；文件 SHA-256 `d0519e2b2ec5e0124557c29d42e4c10ecfb89778e6079dac7e5e07b03ccd53ae`。
- 零正式架构依赖：Packet 直接绑定候选源码 Evidence，范围限于该对象。
- 保留未知项：具体工单的 QA、债务、终态和批次收口结果。

### 对象 4：发布成员证据准入 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "release-membership-evidence-rules"}
  - **NAME**（来源：candidate-fact.name）："发布成员证据准入"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "成员派生根据当前范围、最终 QA 及适用终态决定工单准入。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："derive_release_membership 从 scope 的 ALREADY_APPROVED 起算，读取不可变最终 QA 报告。报告提供批准 UID 列表时取其约束，始终排除报告列出的延后债务 UID，随后合并有效的人审和门禁路径。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["对报告路径同时核对 passed、批准 UID（旧报告可以没有批准列表）、延后债务及范围内工单号。", "对后补路径核对人工批准的终态绑定。通用门禁也可提供依据：逐项解决需绑定当前候选及解决记录；终结门禁引用零债务投影，并由成员派生读取该批冻结选择。"], "examples": ["当报告提供批准列表时，UID 缺席就跳过。即使同一 UID 同时出现在批准和延后债务列表，仍从这份报告的准入路径跳过。", "通用门禁可能因另一单仍欠债务而阻塞整批。一条已满足绑定条件的解决记录仍可补入成员集合；整批收口另查终结门禁。"], "rule": "用工单号找到记录，再用 UID 确认通过和批准指的是同一个翻译单元。报告里的延后债务仍需要后续处理。", "title": "发布集合会接纳哪条记录？", "unknowns": "最终集合还要计入范围内原已批准的工单及有效后补证据。实际批次发布另需收口材料。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b", "evidence:sha256:3bd9146d396cd0e12afa702b127aa61261455129ed74ef3f4ab5e9d250245735", "evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b", "role": "python_definition"}, {"evidence_id": "evidence:sha256:3bd9146d396cd0e12afa702b127aa61261455129ed74ef3f4ab5e9d250245735", "role": "python_definition"}, {"evidence_id": "evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次派生所用的范围、报告、人工批准和门禁版本。"], "zero_dependency_reason": "Packet 直接绑定候选源码 Evidence，范围限于该对象。"}

- Evidence 定位：

  - `evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b`：`src/booktrans/harness/release_membership.py:283-320`；symbol `booktrans.harness.release_membership.derive_release_membership`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
  - `evidence:sha256:3bd9146d396cd0e12afa702b127aa61261455129ed74ef3f4ab5e9d250245735`：`src/booktrans/harness/release_membership.py:224-280`；symbol `booktrans.harness.release_membership.human_approved_release_ids`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
  - `evidence:sha256:d277e022a3faf1e62ea9fca58ba6bc58f0106aa671621425a7aa6ab8795060d0`：`src/booktrans/harness/release_membership.py:113-221`；symbol `booktrans.harness.release_membership._generic_release_resolved_ids`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
- 零正式架构依赖：Packet 直接绑定候选源码 Evidence，范围限于该对象。
- 保留未知项：某次派生所用的范围、报告、人工批准和门禁版本。

### 对象 5：终结门禁交给批次收口 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:batch-release-debt-reconciliation-to-batch-canonical-close-records"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "batch-release-debt-reconciliation", "responsibility": "Worker 保存带候选绑定的 resolution_queue_deferred_debts/<display_id>.json。批次债务核对读取已封存的输入、阶段债务工件与当前候选。APPLY 核对或处理债务并写入清单及门禁；FINALIZE_ONLY 重新投影，要求当前债务为零，写入带当前状态摘要的 v2 清单和门禁。"}, "target": {"node_id": "batch-canonical-close-records", "responsibility": "批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "batch-release-debt-reconciliation", "target_node_id": "batch-canonical-close-records"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "终结门禁交给批次收口", "plain_explanation": "收口从门禁和债务清单判断当前批次能否关账。完成报告记录它使用的工件绑定。", "professional_description": "债务核对把终结门禁和零债务投影持久化。收口读取适用门禁，校验批次、PASS、完整性、候选权威性、债务清单的哈希及状态摘要。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240", "role": "python_definition"}, {"evidence_id": "evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4", "role": "python_definition"}, {"evidence_id": "evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["对应批次工件是否生成且有效。"], "zero_dependency_reason": "生产者、消费者和交接条件由该关系直接绑定的 Evidence 支持。"}

- Evidence 定位：

  - `evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240`：`scripts/production/reconcile_release_boundary.py:397-612`；symbol `scripts.production.reconcile_release_boundary.run`；文件 SHA-256 `d42c37f203263ae5caad4b3b555cb55a849d7d1fec4a4f6ae2ba9301e8e5494c`。
  - `evidence:sha256:79b0a87a6c779501df993b4f20d6b41c7b7eb14390840db83d3961dd519445f4`：`scripts/advance_full_book_batch013.py:90-125`；symbol `scripts.advance_full_book_batch013._release_gate_for_close`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
  - `evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337`：`scripts/advance_full_book_batch013.py:128-375`；symbol `scripts.advance_full_book_batch013.main`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
- 零正式架构依赖：生产者、消费者和交接条件由该关系直接绑定的 Evidence 支持。
- 保留未知项：对应批次工件是否生成且有效。

### 对象 6：派生集合供收口核对本批工单 的完整范围

- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:release-membership-derivation-to-batch-canonical-close-records"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "release-membership-derivation", "responsibility": "候选职责：从权威范围与既有通过记录派生发布成员资格，并按源顺序确定剩余工作。"}, "target": {"node_id": "batch-canonical-close-records", "responsibility": "批次收口依据有效冻结选择核对封存工单顺序，再检查已观察工单都在派生发布集合且集合数量符合该模式的预期。带通用门禁的规范收口校验终结门禁和债务投影，写入不可变完成报告与版本化进度。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "release-membership-derivation", "target_node_id": "batch-canonical-close-records"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "派生集合供收口核对本批工单", "plain_explanation": "发布集合回答哪些工单可计入。收口用它检查这批是否齐全，成功后才写下完成记录。", "professional_description": "收口调用 derive_release_membership，逐项确认封存工单都在返回集合，并验证总数符合该模式下的进度预期。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b", "role": "python_definition"}, {"evidence_id": "evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["对应批次工件是否生成且有效。"], "zero_dependency_reason": "生产者、消费者和交接条件由该关系直接绑定的 Evidence 支持。"}

- Evidence 定位：

  - `evidence:sha256:b6eb979a7d7e77c4b397a73b831aee773e5b30e27e45079705e5a9c6d0c46c4b`：`src/booktrans/harness/release_membership.py:283-320`；symbol `booktrans.harness.release_membership.derive_release_membership`；文件 SHA-256 `767e53f755ba53d519d5e7f14524c19ca5ab2048b9a1246f32094502670536b1`。
  - `evidence:sha256:ae9c238d225573e16fc71538d5bfe15f7f309a2df649232d2443692b91201337`：`scripts/advance_full_book_batch013.py:128-375`；symbol `scripts.advance_full_book_batch013.main`；文件 SHA-256 `4e0a9e4c3b7afdef38a3006f250d986e7d362d8a49e65e1398b13e79403420de`。
- 零正式架构依赖：生产者、消费者和交接条件由该关系直接绑定的 Evidence 支持。
- 保留未知项：对应批次工件是否生成且有效。

## 技术定位

以下索引仅供追溯；完整 Packet 原文也保存在 `batch-review.json`。

- 对象 1：`batch-review.json` → `objects` → `candidate-node::batch-canonical-close-records`；Packet `1a33185e3ce55ed471398846258fb7ffe3f57b1cc6b4db731ae32e1f1c4203b8`。
- 对象 2：`batch-review.json` → `objects` → `candidate-node::batch-release-debt-reconciliation`；Packet `fa2eb7d18f4d8c94fb28c57c1d273073b1d85765fe1890fd966818c8cd9fb27e`。
- 对象 3：`batch-review.json` → `objects` → `candidate-node::checkpoint-final-qa-evidence`；Packet `14a0939999f9e6cc681bd9fbb4a89566f07f625f9e32c5f44edded1a592a2962`。
- 对象 4：`batch-review.json` → `objects` → `candidate-node::release-membership-evidence-rules`；Packet `54aac939d0bc65be86206b608898fd20c9fd7447d3f22f37c5fc258cac4a026f`。
- 对象 5：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:batch-release-debt-reconciliation-to-batch-canonical-close-records`；Packet `7c694ba50a8835c15f658b76c639167b9d5c70deb6be4b51e8ac5c012d630158`。
- 对象 6：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:release-membership-derivation-to-batch-canonical-close-records`；Packet `46f1869185552bf5188cb3b36255377c7d8c4566c944f03ce1b0dbc25502d8a8`。

