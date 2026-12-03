# 首次确认：逐对象最终决定清单

> 请核对下列每项决定及完整批准范围。此清单只是离线内容绑定；真实 Owner 身份须由后续 GitHub Trust Policy 独立验证。

- 审核材料：`batch-review.json`，规范清单：`checklist.md`

## 对象 1：组装校准请求

- 稳定身份：`candidate-node::v4-t07-calibration-request`
- 最终决定：**APPROVED**
- 理由：认可冻结请求组装及脚注身份匹配规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（6 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`c1d80115978eafc5e09153020edaa093acf530dbe9c6b0d9e89fc8e9a364de56`；Claims：`b9aadeb1a9b9102729f4e6388eb4058d51f206c53bb3428f5dc0a33ed0677032`

## 对象 2：投影片段与格式锚点

- 稳定身份：`candidate-node::v4-t07-translation-segments`
- 最终决定：**APPROVED**
- 理由：认可原文定位、片段与格式锚点投影规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（9 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`12b31c2f42c93304a14e02bead990e43eabc1f1f968aeee8b1ecf1f2cadbd46b`；Claims：`ef91445ede689dcc7b0fd6a3dc0722275beb4c474aedd3a18f3dc9faaf0424e3`

## 对象 3：解析当前生效请求

- 稳定身份：`candidate-node::v6-t6-effective-request`
- 最终决定：**APPROVED**
- 理由：认可当前生效请求的解析和核验规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（4 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`271f00c6f5e255595b1f0fafec680c8705ec31dd5a27d2e516cc96195095d4b4`；Claims：`b06e699ed2c56fe7e64d22d129428907684ddac5ac8ef410ea35e715d9ecf0ce`

## 对象 4：取得与生效请求匹配的 RAW

- 稳定身份：`candidate-node::v6-t6-request-bound-raw`
- 最终决定：**APPROVED**
- 理由：认可匹配 RAW 的复用、重新获取及保存规则。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、NAME、CLASSIFICATION、RESPONSIBILITY、PLAIN_EXPLANATION、SOURCE_ASSIGNMENT、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（5 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`700a9e4f4d8658f7bdf93580f8be3cba1ecc241708a3d5ae2f6335e17176cddc`；Claims：`bd498438b705ffe2bb865fd28d3f5051e81af6fd9e47e809c3e49ca9a2b420bc`

## 对象 5：组装请求交给生效版本解析

- 稳定身份：`candidate-collaboration::candidate-collaboration:v6-t6-assembly-to-effective-request`
- 最终决定：**APPROVED**
- 理由：认可组装请求交给生效版本解析的关系。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（4 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`0bcf0934dbcfb28ea875df426a9f64dec40cd41abd0d069f59ea80026814edd7`；Claims：`e3cfe9396b6fc79888e732cb21f2c41079df56bb908cd16e3b7d0fea0c280b16`

## 对象 6：生效请求进入路由与分派

- 稳定身份：`candidate-collaboration::candidate-collaboration:v6-t6-effective-request-to-routing`
- 最终决定：**APPROVED**
- 理由：认可生效请求进入路由与分派的关系。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（5 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`76dc1dd3871f9cbbe85653095f473d5fa5c33a50b4944f4415eb19a877140b57`；Claims：`5fa9d3c4a9a199d23ddda8215fe50850b2168c438d6ae2f942319e1736e7f526`

## 对象 7：完整的生效 RAW 集合支持当前 QA

- 稳定身份：`candidate-collaboration::candidate-collaboration:v6-t6-request-bound-raw-to-qa`
- 最终决定：**APPROVED**
- 理由：认可完整有效 RAW 集合支持当前 QA 的条件。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（2 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`44beee59385ebfb0d93e5f8247e66d821a295d0bcd73191a8a8b717ece370dc7`；Claims：`bf68f08eb1e0f3c39edc851f86db3208b0b982c651de6f352a9f6d4a290b2369`

## 对象 8：按路由匹配或取得 RAW

- 稳定身份：`candidate-collaboration::candidate-collaboration:v6-t6-routing-to-request-bound-raw`
- 最终决定：**APPROVED**
- 理由：认可按路由匹配或取得 RAW 的关系。
- 批准范围：此对象完整 Packet 的全部 Claims（IDENTITY、ENDPOINT_RESPONSIBILITIES、SEMANTICS_AND_DIRECTION、RELATIONSHIP_DESCRIPTION、CANDIDATE_EVIDENCE、DEPENDENCIES_AND_LIMITS）；包含 Packet 中全部候选 Evidence（3 条）与依赖 Evidence（0 条），受下述源码快照及保留未知项约束。不覆盖其他对象或运行时结论。不能只批准其中一部分；若需缩小范围，应暂缓并重新准备 Packet。
- Evidence 精确身份与定位：见同一份 `checklist.md` 的本对象审核附录；Packet 摘要见下。
- 保留未知项（不批准）：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。
- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`（clean）
- Packet：`d6ce98bb215e75ad4f756375fd2afdd28e200495c43f95931dda736dd8ab26d5`；Claims：`9030d010675c1ea083fbeb4423edfff51c0bb230075c790bf9c47678107f95fd`

请仅在以上对象、决定、理由及范围均准确时，一次明确确认这份最终清单。
