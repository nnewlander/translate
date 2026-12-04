# 首次确认：逐对象最终决定清单

> 请核对下列每项决定及完整批准范围。此清单只是离线内容绑定；真实 Owner 身份须由后续 GitHub Trust Policy 独立验证。

- 审核材料：`batch-review.json`，规范清单：`checklist.md`

## 对象 1：批次收口与发布记录

- 稳定身份：`candidate-node::batch-canonical-close-records`
- 最终决定：**APPROVED**
- 理由：认可批次收口与实际完成记录的判断规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（2 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某个批次是否已收口，以及整书视觉验收与外部交付。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`1a33185e3ce55ed471398846258fb7ffe3f57b1cc6b4db731ae32e1f1c4203b8`；Claims：`6d263d5113d89b4826874d25b46d9d925348497d56976accf81ddd53e14e78da`

## 对象 2：批次发布债务与门禁

- 稳定身份：`candidate-node::batch-release-debt-reconciliation`
- 最终决定：**APPROVED**
- 理由：认可语义债务核对与终结门禁条件。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（7 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某次债务是否清零，门禁和债务清单是否已落盘。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`fa2eb7d18f4d8c94fb28c57c1d273073b1d85765fe1890fd966818c8cd9fb27e`；Claims：`1002dd1a6c7407d1fe23b8fc0605b31d24f9e2a1bd2ae993a921f71d3b050089`

## 对象 3：Checkpoint 最终 QA 证据

- 稳定身份：`candidate-node::checkpoint-final-qa-evidence`
- 最终决定：**APPROVED**
- 理由：认可最终 QA、发布资格及实际发布之间的区别。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（6 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体工单的 QA、债务、终态和批次收口结果。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`14a0939999f9e6cc681bd9fbb4a89566f07f625f9e32c5f44edded1a592a2962`；Claims：`3daedba35b687a088f06a3a1b934036d9bbb4fe990b45f0acb8a70706c3fe792`

## 对象 4：发布成员证据准入

- 稳定身份：`candidate-node::release-membership-evidence-rules`
- 最终决定：**APPROVED**
- 理由：认可发布成员准入及后补证据规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（3 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某次派生所用的范围、报告、人工批准和门禁版本。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`54aac939d0bc65be86206b608898fd20c9fd7447d3f22f37c5fc258cac4a026f`；Claims：`a77805fad9436bb8cc15caf35558ab671a0e6e879861bf54953ef429662b4525`

## 对象 5：终结门禁交给批次收口

- 稳定身份：`candidate-collaboration::candidate-collaboration:batch-release-debt-reconciliation-to-batch-canonical-close-records`
- 最终决定：**APPROVED**
- 理由：认可终结门禁交给批次收口的关系。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（3 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：对应批次工件是否生成且有效。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`7c694ba50a8835c15f658b76c639167b9d5c70deb6be4b51e8ac5c012d630158`；Claims：`0dd88be72bf6654c451bfcf5998580974d282f03cb1012e3701c51e71c8e0d34`

## 对象 6：派生集合供收口核对本批工单

- 稳定身份：`candidate-collaboration::candidate-collaboration:release-membership-derivation-to-batch-canonical-close-records`
- 最终决定：**APPROVED**
- 理由：认可发布集合供批次收口核对的关系。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（2 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：对应批次工件是否生成且有效。
- 源码快照：`67831fb0c55349978d14fc1f935080c847a92818`（clean）
- Packet：`46f1869185552bf5188cb3b36255377c7d8c4566c944f03ce1b0dbc25502d8a8`；Claims：`5321c13f9f660ab143c6f8752072865defe37e6e8bc9146eb2f099064b5a43bb`

请仅在以上对象、决定、理由及范围均准确时，一次明确确认这份最终清单。
