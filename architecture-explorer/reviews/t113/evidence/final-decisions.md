# 首次确认：逐对象最终决定清单

> 请核对下列每项决定及完整批准范围。此清单只是离线内容绑定；真实 Owner 身份须由后续 GitHub Trust Policy 独立验证。

- 审核材料：`batch-review.json`，规范清单：`checklist.md`

## 对象 1：Checkpoint 封存投影

- 稳定身份：`candidate-node::sealed-checkpoint-manifest-projection`
- 最终决定：**APPROVED**
- 理由：认可工件完整性、Checkpoint 顺序、批次目标上限、清单投影及恢复核验相关主张和核心讲解。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（5 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某个真实批次已经封存、实际发布、成功恢复或形成完整源码归属。
- 源码快照：`9f029d918e462222ac6e2ee95fe616b31eaf5f0b`（clean）
- Packet：`79b4000cb01f4107293515d14d6d65a75f8f886fb538de73a699cded14e6d334`；Claims：`9e9ecfbe2f7e24b06d58563b00cb9b61debec697ee6934b0997865db34277b96`

## 对象 2：状态与控制决策

- 稳定身份：`candidate-node::state-and-control-decisions`
- 最终决定：**APPROVED**
- 理由：认可有效冻结清单选择、封存记录核验、错序拒绝、下一工单计算及继续条件相关主张和核心讲解。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（7 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某次运行通过前置校验、解除阻断或成功继续。
- 源码快照：`9f029d918e462222ac6e2ee95fe616b31eaf5f0b`（clean）
- Packet：`9907c613eca2efd466f1ab8da073abcd69cebd7a21544bd35a6511bced76d4be`；Claims：`26d6ae6cc313546139ad5a594c6fd62f02a23e1eea9a4213af389b53afeb4a3b`

请仅在以上对象、决定、理由及范围均准确时，一次明确确认这份最终清单。
