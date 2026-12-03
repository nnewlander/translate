# T1 试读证据记录

## 2026-12-03  独立试读通过

Owner 确认由真实非技术读者完成独立试读，并提供原话：「可以很好理解，没问题。」据此记录独立试读通过。Owner 未提供具体回答、操作过程、提示或格式细节，记录以所提供的反馈为限。

按 2026-12-03 修订并读回核验的 #112 A1，真实非技术读者独立试读并获得、如实记录通过反馈即满足独立试读要求。本次已满足。工程取证见下；正式可信审核按独立流程继续。 [Spec #112](https://github.com/nnewlander/translate/issues/112) · [T1 #113](https://github.com/nnewlander/translate/issues/113) · [T7 #119](https://github.com/nnewlander/translate/issues/119)

## Owner 反馈

Owner 在本轮对话确认：「T1 阅读设计及文案正式定稿，最新试读反馈无问题，可以继续推进。」此前 Owner 已在对话中说明实际体验页面后选择恢复 `a81dbe9f47d9d2560c6bdf1c920913de0ad91bd8` 的讲解。最终 T1 `9f029d918e462222ac6e2ee95fe616b31eaf5f0b` 与选定版本的 Git tree 一致。以上记录 Owner 的体验与转述。

## 修订前的 Spec A1 取证记录

当前对话、已有试读交接与本地验收产物未提供独立非技术读者的原始记录。仍需补已有试读的一条简短记录：

- 读者对冻结顺序 A、B、C 的三种情形的原话：封存 A、B 且核验通过，封存 B、A，以及全部完成。
- 是否独立读完并作答、是否提示及实际提示内容、实际误解或明确记录无误解。若曾提示，留存已有的独立复述结果或注明尚无。

以上是修订前的取证要求和记录缺口。当前结论见首节。

## Spec A1 工程取证

已核对实际构建中的状态与控制决策 Evidence。冻结清单按有效版本选择。封存工件、RAW 指纹、最终 QA 数量及清单计数先通过检查，然后把按检查点顺序收集的工单序列与冻结顺序的等长前缀比较。错序触发 `SEALED_CHECKPOINT_SELECTION_PREFIX_MISMATCH`。前置校验通过后，用完成数取得第一张未完成工单，全完成时为空。恢复位置与继续状态是两个结果，后者还受阻断条件约束。

[冻结清单选择](<D:/translate/worktrees/architecture-explorer-v6-t1/scripts/production/rebuild_production_campaign_state.py:146>) · [封存及最终 QA 核验](<D:/translate/worktrees/architecture-explorer-v6-t1/scripts/production/rebuild_production_campaign_state.py:167>) · [顺序核对和错序拒绝](<D:/translate/worktrees/architecture-explorer-v6-t1/scripts/production/rebuild_production_campaign_state.py:187>) · [下一单与状态](<D:/translate/worktrees/architecture-explorer-v6-t1/scripts/production/rebuild_production_campaign_state.py:283>) · [页面 Evidence 绑定](../packet-bindings.json) · [正式 Spec A1](https://github.com/nnewlander/translate/issues/112)
