# Architecture Explorer 集中审核清单

> 这是候选材料。AI 建议不等于 Owner 决定；每项默认 Pending。技术原文见同目录 `batch-review.json`。

本批 2 项。您可在聊天中按下方序号说明各项意图和理由；Codex 先展示逐对象最终决定清单，您核对后一次集中确认。未明确决定的对象保持 Pending。

## 审核主题：中断后从封存记录判断恢复位置

### 1. Checkpoint 封存投影（候选职责）

**职责 / 关系**：校验工件完整性、预期 Checkpoint 顺序及批次目标上限，派生清单条目和下一步进度。

**需要判断的 Claims**

- 职责：校验工件完整性、预期 Checkpoint 顺序及批次目标上限，派生清单条目和下一步进度。
- 分类依据：清单条目登记封存工件，恢复读取该记录时须重做工件与合计核验。
- 阅读问题：恢复时，靠什么认定工单已完成？
- 通俗解释：清单记录封存证据的位置和汇总。投影函数计算该索引，实际发布由调用方决定。
  - 条件：从批次清单登记的封存记录找到工单和最终质量检查结果。
  - 条件：恢复时核对封存材料、原始响应哈希、最终质量检查的通过数与失败数，以及清单上的登记数量。
  - 例子：两张工单都有封存记录，最终质量检查通过两张、失败零张，且其他核验也通过，这两张才进入恢复时的顺序核对。
  - 例子：即使清单写着完成两张，只要最终质量检查记录有失败，程序就会拒绝将这份封存当作有效完成记录。
- 仍需核对：核对通过后仍要检查这些工单是否从冻结清单的第一张起顺序匹配。要确认某一批次实际封存了什么，需要读取该次的清单和工件。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:3502-3528`，`booktrans.production_worker.production_checkpoint._prepared_generation_ready_for_commit`。
- 证据 2：`src/booktrans/harness/batch_manifest.py:191-215`，`booktrans.harness.batch_manifest.sealed_checkpoint_manifest_projection`。
- 证据 3：`src/booktrans/harness/batch_manifest.py:218-303`，`booktrans.harness.batch_manifest._checkpoint_summary`。
- 证据 4：`scripts/production/rebuild_production_campaign_state.py:167-184`，`scripts.production.rebuild_production_campaign_state._checkpoint_ids`。
- 证据 5：`scripts/production/rebuild_production_campaign_state.py:187-212`，`scripts.production.rebuild_production_campaign_state._validate_manifest`。
- AI 源码分析：封存投影校验材料后派生清单条目。_checkpoint_ids 使用封存记录解析工件并核对 RAW、最终 QA 数量和清单计数。_validate_manifest 使用其工单序列继续核对。

**不能证明**：某个真实批次已经封存、实际发布、成功恢复或形成完整源码归属。

**保留未知项**：某个真实批次已经封存、实际发布、成功恢复或形成完整源码归属。

**疑点**：暂无列明疑点

**风险**：把静态校验结果扩大为运行成功或证据范围之外的架构保证。

**AI 建议**：DEFERRED。先完成独立试读，再由 Owner 对核心文字和限定范围作决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 2. 状态与控制决策（候选职责）

**职责 / 关系**：重建状态时，_selection_for 读取活动批次的冻结清单，存在对账修订时按版本号选择最新修订。_checkpoint_ids 解析封存工件，核对原始响应哈希、最终 QA 通过／失败数和清单计数。_validate_manifest 按清单中的检查点顺序汇总工单，要求序列与冻结清单的等长前缀完全相同，否则拒绝重建。derive_campaign_state 在校验通过后，以完成数为下标取得下一张工单，全完成时返回空值。函数分别生成恢复位置和 campaign_status。

**需要判断的 Claims**

- 职责：重建状态时，_selection_for 读取活动批次的冻结清单，存在对账修订时按版本号选择最新修订。_checkpoint_ids 解析封存工件，核对原始响应哈希、最终 QA 通过／失败数和清单计数。_validate_manifest 按清单中的检查点顺序汇总工单，要求序列与冻结清单的等长前缀完全相同，否则拒绝重建。derive_campaign_state 在校验通过后，以完成数为下标取得下一张工单，全完成时返回空值。函数分别生成恢复位置和 campaign_status。
- 分类依据：状态重建核对活动批次的有效冻结清单及封存序列，再派生下一单位置和继续条件。
- 阅读问题：中断后，怎么知道下一张工单？
- 通俗解释：程序按这批工单事先固定的顺序，逐张核对已经封存的完成记录。只有记录从第一张开始完全对得上，且还有剩余，程序才能给出下一张。
  - 条件：先找到这批当前有效的工单清单。若清单曾因对账而修订，以有效修订为准。
  - 条件：先核实已封存的记录和最终质量检查结果，再比对完成记录中的工单及排列顺序。
  - 例子：原定 A、B、C，封存记录是 A、B，材料核验通过。下一张是 C。
  - 例子：原定 A、B、C，封存记录却是 B、A。虽然同样是两张，顺序从第一张就对不上，程序拒绝重建。
  - 例子：A、B、C 全部按顺序完成并通过核验，这一批就没有下一张。
- 仍需核对：算出下一张只确定了到哪里接手。能否继续还要看是否有必须人工处理或其他阻断。要确认某次运行实际有没有继续，要看该次的状态和运行记录。

**Evidence 与源码支持**

- 证据 1：`scripts/production/rebuild_production_campaign_state.py:146-164`，`scripts.production.rebuild_production_campaign_state._selection_for`。
- 证据 2：`scripts/production/rebuild_production_campaign_state.py:167-184`，`scripts.production.rebuild_production_campaign_state._checkpoint_ids`。
- 证据 3：`scripts/production/rebuild_production_campaign_state.py:187-212`，`scripts.production.rebuild_production_campaign_state._validate_manifest`。
- 证据 4：`scripts/production/rebuild_production_campaign_state.py:226-286`，`scripts.production.rebuild_production_campaign_state.derive_campaign_state`。
- 证据 5：`scripts/production/production_campaign_supervisor.ps1:465-490`，`Refresh-State`。
- 证据 6：`scripts/production/production_campaign_supervisor.ps1:418-424`，`Invoke-AuthoritativeHandoffDecision`。
- 证据 7：`scripts/production/production_campaign_supervisor.ps1:975-987`，`Get-AutoRecoveryPolicy`。
- AI 源码分析：_selection_for 选用数字版本最高的对账清单，_checkpoint_ids 核对封存与最终 QA，_validate_manifest 拒绝错序，derive_campaign_state 分别派生下一单位置和状态。

**不能证明**：某次运行通过前置校验、解除阻断或成功继续。

**保留未知项**：某次运行通过前置校验、解除阻断或成功继续。

**疑点**：暂无列明疑点

**风险**：把静态校验结果扩大为运行成功或证据范围之外的架构保证。

**AI 建议**：DEFERRED。先完成独立试读，再由 Owner 对核心文字和限定范围作决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

## 一次集中确认

您可以直接回复，例如："对象 1 可批准完整 Packet，理由……；对象 2 暂缓，理由……；对象 3 拒绝，理由……。请整理最终决定清单。" 未提及的对象保持 Pending。Codex 展示包含中文名称、稳定身份、决定、理由和完整范围的最终清单后，您只需对该明确清单确认一次。

## 审核附录

以下是同一份清单的完整审核范围。批准只覆盖对应对象的整个 Packet 和全部 Claims；若只认可其中一部分，请暂缓并重新准备材料。

### 对象 1：Checkpoint 封存投影 的完整范围

- 源码快照：`9f029d918e462222ac6e2ee95fe616b31eaf5f0b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "sealed-checkpoint-manifest-projection"}
  - **NAME**（来源：candidate-fact.name）："Checkpoint 封存投影"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "清单条目登记封存工件，恢复读取该记录时须重做工件与合计核验。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："校验工件完整性、预期 Checkpoint 顺序及批次目标上限，派生清单条目和下一步进度。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["从批次清单登记的封存记录找到工单和最终质量检查结果。", "恢复时核对封存材料、原始响应哈希、最终质量检查的通过数与失败数，以及清单上的登记数量。"], "examples": ["两张工单都有封存记录，最终质量检查通过两张、失败零张，且其他核验也通过，这两张才进入恢复时的顺序核对。", "即使清单写着完成两张，只要最终质量检查记录有失败，程序就会拒绝将这份封存当作有效完成记录。"], "rule": "清单记录封存证据的位置和汇总。投影函数计算该索引，实际发布由调用方决定。", "title": "恢复时，靠什么认定工单已完成？", "unknowns": "核对通过后仍要检查这些工单是否从冻结清单的第一张起顺序匹配。要确认某一批次实际封存了什么，需要读取该次的清单和工件。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:14202e1b6a52c1432d376afe1d67272e56a7243d71e748009b90753e609d3986", "evidence:sha256:4e2d93be851ba8bd91b64c67ea6d9d8259f6cb5d23f7a7bf0a94d157a3b67cda", "evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a", "evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836", "evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:14202e1b6a52c1432d376afe1d67272e56a7243d71e748009b90753e609d3986", "role": "python_definition"}, {"evidence_id": "evidence:sha256:4e2d93be851ba8bd91b64c67ea6d9d8259f6cb5d23f7a7bf0a94d157a3b67cda", "role": "python_definition"}, {"evidence_id": "evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a", "role": "python_definition"}, {"evidence_id": "evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某个真实批次已经封存、实际发布、成功恢复或形成完整源码归属。"], "zero_dependency_reason": "主张由此节点直接绑定的候选静态 Evidence 支持，无需借用既有 Worker 启动关系的批准。"}

- Evidence 定位：

  - `evidence:sha256:14202e1b6a52c1432d376afe1d67272e56a7243d71e748009b90753e609d3986`：`src/booktrans/production_worker/production_checkpoint.py:3502-3528`；symbol `booktrans.production_worker.production_checkpoint._prepared_generation_ready_for_commit`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:4e2d93be851ba8bd91b64c67ea6d9d8259f6cb5d23f7a7bf0a94d157a3b67cda`：`src/booktrans/harness/batch_manifest.py:191-215`；symbol `booktrans.harness.batch_manifest.sealed_checkpoint_manifest_projection`；文件 SHA-256 `d0519e2b2ec5e0124557c29d42e4c10ecfb89778e6079dac7e5e07b03ccd53ae`。
  - `evidence:sha256:61b8e74e17f2ffde296b7c6ef48648f92c7f45a7dd694da0dcde6d3048ceaf6a`：`src/booktrans/harness/batch_manifest.py:218-303`；symbol `booktrans.harness.batch_manifest._checkpoint_summary`；文件 SHA-256 `d0519e2b2ec5e0124557c29d42e4c10ecfb89778e6079dac7e5e07b03ccd53ae`。
  - `evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836`：`scripts/production/rebuild_production_campaign_state.py:167-184`；symbol `scripts.production.rebuild_production_campaign_state._checkpoint_ids`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
  - `evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617`：`scripts/production/rebuild_production_campaign_state.py:187-212`；symbol `scripts.production.rebuild_production_campaign_state._validate_manifest`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
- 零正式架构依赖：主张由此节点直接绑定的候选静态 Evidence 支持，无需借用既有 Worker 启动关系的批准。
- 保留未知项：某个真实批次已经封存、实际发布、成功恢复或形成完整源码归属。

### 对象 2：状态与控制决策 的完整范围

- 源码快照：`9f029d918e462222ac6e2ee95fe616b31eaf5f0b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "state-and-control-decisions"}
  - **NAME**（来源：candidate-fact.name）："状态与控制决策"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "状态重建核对活动批次的有效冻结清单及封存序列，再派生下一单位置和继续条件。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："重建状态时，_selection_for 读取活动批次的冻结清单，存在对账修订时按版本号选择最新修订。_checkpoint_ids 解析封存工件，核对原始响应哈希、最终 QA 通过／失败数和清单计数。_validate_manifest 按清单中的检查点顺序汇总工单，要求序列与冻结清单的等长前缀完全相同，否则拒绝重建。derive_campaign_state 在校验通过后，以完成数为下标取得下一张工单，全完成时返回空值。函数分别生成恢复位置和 campaign_status。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["先找到这批当前有效的工单清单。若清单曾因对账而修订，以有效修订为准。", "先核实已封存的记录和最终质量检查结果，再比对完成记录中的工单及排列顺序。"], "examples": ["原定 A、B、C，封存记录是 A、B，材料核验通过。下一张是 C。", "原定 A、B、C，封存记录却是 B、A。虽然同样是两张，顺序从第一张就对不上，程序拒绝重建。", "A、B、C 全部按顺序完成并通过核验，这一批就没有下一张。"], "rule": "程序按这批工单事先固定的顺序，逐张核对已经封存的完成记录。只有记录从第一张开始完全对得上，且还有剩余，程序才能给出下一张。", "title": "中断后，怎么知道下一张工单？", "unknowns": "算出下一张只确定了到哪里接手。能否继续还要看是否有必须人工处理或其他阻断。要确认某次运行实际有没有继续，要看该次的状态和运行记录。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b357173663cd2d1a1c65a61f5e3d6a21b0824f4accf3d0f86856c5a6f6c8584f", "evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836", "evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617", "evidence:sha256:a0591d41b501f6c09df798d41204d56ccab85302ed50008bd9c89c9c6e65b584", "evidence:sha256:6972e39e21b49c4853e9763f549b5fb5fdf039cc0a15f3184ed74f0d613b0b7d", "evidence:sha256:3289d8975d805468296e9a2bc30e1e1e276899ad97b3c17323ed6b55c9c210ff", "evidence:sha256:d2b5c8a38a7c98c892a06003fee65d5be4ecb926e9b00d9b2acfe9feee7a5692"], "note": "内部职责和源码归属尚未完整核验，当前仅作为导航候选。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b357173663cd2d1a1c65a61f5e3d6a21b0824f4accf3d0f86856c5a6f6c8584f", "role": "python_definition"}, {"evidence_id": "evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617", "role": "python_definition"}, {"evidence_id": "evidence:sha256:a0591d41b501f6c09df798d41204d56ccab85302ed50008bd9c89c9c6e65b584", "role": "python_definition"}, {"evidence_id": "evidence:sha256:6972e39e21b49c4853e9763f549b5fb5fdf039cc0a15f3184ed74f0d613b0b7d", "role": "powershell_function_entry"}, {"evidence_id": "evidence:sha256:3289d8975d805468296e9a2bc30e1e1e276899ad97b3c17323ed6b55c9c210ff", "role": "powershell_function_entry"}, {"evidence_id": "evidence:sha256:d2b5c8a38a7c98c892a06003fee65d5be4ecb926e9b00d9b2acfe9feee7a5692", "role": "powershell_function_entry"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次运行通过前置校验、解除阻断或成功继续。"], "zero_dependency_reason": "主张由此节点直接绑定的候选静态 Evidence 支持，无需借用既有 Worker 启动关系的批准。"}

- Evidence 定位：

  - `evidence:sha256:b357173663cd2d1a1c65a61f5e3d6a21b0824f4accf3d0f86856c5a6f6c8584f`：`scripts/production/rebuild_production_campaign_state.py:146-164`；symbol `scripts.production.rebuild_production_campaign_state._selection_for`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
  - `evidence:sha256:1858836ae2d86887370ca2276d0a360f2bfddad06cd7faf2f1036ec585d3a836`：`scripts/production/rebuild_production_campaign_state.py:167-184`；symbol `scripts.production.rebuild_production_campaign_state._checkpoint_ids`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
  - `evidence:sha256:f7d457f95620dae438d0442772057f01c474bd2b043eed0fdf82f702008b0617`：`scripts/production/rebuild_production_campaign_state.py:187-212`；symbol `scripts.production.rebuild_production_campaign_state._validate_manifest`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
  - `evidence:sha256:a0591d41b501f6c09df798d41204d56ccab85302ed50008bd9c89c9c6e65b584`：`scripts/production/rebuild_production_campaign_state.py:226-286`；symbol `scripts.production.rebuild_production_campaign_state.derive_campaign_state`；文件 SHA-256 `45d35e13ba616dc78651178d167077c1d5b0cea7faf0f2b15ebf68111e04d27e`。
  - `evidence:sha256:6972e39e21b49c4853e9763f549b5fb5fdf039cc0a15f3184ed74f0d613b0b7d`：`scripts/production/production_campaign_supervisor.ps1:465-490`；symbol `Refresh-State`；文件 SHA-256 `63c6c8556f684d2b12d695869be456ac0d9614d7c778a998d1731df54811ed47`。
  - `evidence:sha256:3289d8975d805468296e9a2bc30e1e1e276899ad97b3c17323ed6b55c9c210ff`：`scripts/production/production_campaign_supervisor.ps1:418-424`；symbol `Invoke-AuthoritativeHandoffDecision`；文件 SHA-256 `63c6c8556f684d2b12d695869be456ac0d9614d7c778a998d1731df54811ed47`。
  - `evidence:sha256:d2b5c8a38a7c98c892a06003fee65d5be4ecb926e9b00d9b2acfe9feee7a5692`：`scripts/production/production_campaign_supervisor.ps1:975-987`；symbol `Get-AutoRecoveryPolicy`；文件 SHA-256 `63c6c8556f684d2b12d695869be456ac0d9614d7c778a998d1731df54811ed47`。
- 零正式架构依赖：主张由此节点直接绑定的候选静态 Evidence 支持，无需借用既有 Worker 启动关系的批准。
- 保留未知项：某次运行通过前置校验、解除阻断或成功继续。

## 技术定位

以下索引仅供追溯；完整 Packet 原文也保存在 `batch-review.json`。

- 对象 1：`batch-review.json` → `objects` → `candidate-node::sealed-checkpoint-manifest-projection`；Packet `79b4000cb01f4107293515d14d6d65a75f8f886fb538de73a699cded14e6d334`。
- 对象 2：`batch-review.json` → `objects` → `candidate-node::state-and-control-decisions`；Packet `9907c613eca2efd466f1ab8da073abcd69cebd7a21544bd35a6511bced76d4be`。

