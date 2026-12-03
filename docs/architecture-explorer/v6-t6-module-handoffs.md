# V6 T6 七模块阅读交接

适用 [T6 #118](https://github.com/nnewlander/translate/issues/118) 与 [V6 Spec #112](https://github.com/nnewlander/translate/issues/112) 的 A5 和受影响的 A8。共同开发基线为 `67831fb0c55349978d14fc1f935080c847a92818`，tree 为 `3f01636f63ac18a7f5ade165bf7ce6bbd7ba73eb`。

## 七模块走查

| 模块 | 基线入口与断点 | 候选路径和核对问题 | 归属 |
|---|---|---|---|
| 文档理解与定位 | 「IR 地址如何成为翻译视图？」已有片段通向范围与请求。数据流总览缺少原文入口，片段详情缺少可复述的原文到请求交接。 | 数据流总览 → 构造翻译视图 → 片段 → 范围与请求。打开「原文位置支撑片段」「视图片段进入请求」，分别核对模板位置及请求用到的字段。 | T6 |
| 工作范围与请求构造 | 「冻结顺序如何约束请求？」和 D050 View 都到请求，已有两个有向关系。请求上下文止于节点详情。 | 从冻结顺序进入请求字段，再检查 D050；返回请求字段后沿组装请求进入执行。检查少一项视图或 IR 即阻断，错工单或错源单元的脚注记录不会附上。 | T6 |
| 翻译执行与模型接入 | 语义路由能下钻到 Provider 分派，质量 View 已有「提交 RAW」。从已组装请求缺少到执行的路径。 | 「组装好的请求由谁接手？」核对持久化请求、当前生效版本与路由。下钻「哪些 RAW 可以交给当前 QA？」核对指纹、缺行获取、保存和完整集合门禁；沿质量记录抵达既有「候选结果处置」。 | T6；质量处置之后由 T4 |
| 质量判断与受限修复 | 「候选结果处置」与「Checkpoint QA 恢复依据」。 | T6 在既有「提交 RAW」结束；重新处理、材料缺口及人工裁决条件由 #116 复验。 | T4 |
| 生产证据与 Checkpoint | 「Checkpoint 证据工件」「清单发布与恢复」。 | 沿封存工件及有效清单到恢复判断，核对报告、记录和前缀。 | T1；数据流导航见 T2 |
| 生产调度与控制 | 「状态与控制决策」、正式 Supervisor → Worker 启动关系。 | 当前有效冻结清单与封存前缀证明下一张工单；其他阻断影响能否继续。 | T1 |
| 候选文档与发布验证 | 「从封存工件到批次发布」「发布成员资格与后继选择」。 | 从最终 QA 沿成员资格及债务门禁追到批次收口，由 #117 复验检查通过、具备资格和实际发布。 | T5 |

## 源码锚点和阅读顺序

1. [TranslationViewBuilder.build](../../src/booktrans/ooxml/translation_view.py#L45) 通过 [部件与定位解析](../../src/booktrans/ooxml/translation_view.py#L203) 从 DOCX／IR 投影片段与锚点。[Worker 加载视图和块](../../src/booktrans/production_worker/worker.py#L109) 以及 [首次创建时重建](../../src/booktrans/production_worker/worker.py#L176) 给出两种读取场景。若要辨认某次运行走了哪个分支，回查该次 Checkpoint。
2. [load_checkpoint_requests](../../src/booktrans/production_worker/selection.py#L894) 按冻结顺序要求视图与块齐全，再用工单 ID 和原文单元 UID 取 D050。组装出的请求把这些材料交给下一个 View。
3. [生产 Worker 创建与解析请求](../../src/booktrans/production_worker/production_checkpoint.py#L5384) 保存首次生成的 `translation_request.jsonl`，[生效请求解析](../../src/booktrans/production_worker/unit_store.py#L156) 校验当前身份和请求谱系。新 View 回答原有字段图未回答的问题，即组装结果由谁保存、执行取哪个版本。
4. [路由与获取](../../src/booktrans/production_worker/production_checkpoint.py#L5422) 使用生效请求。[translate_unit](../../src/booktrans/production_worker/pipeline.py#L290) 展示 MT 与结构化分派，生产路径用注入的或从环境构造的 providers。[RAW 解析](../../src/booktrans/production_worker/unit_store.py#L424) 核对请求指纹、重取记录和适用历史证明；[RAW QA 输入](../../src/booktrans/production_worker/production_checkpoint.py#L135) 以当前请求集合为边界。第二个新 View 回答响应何时可复用、由谁保存、在什么条件下交给 QA。

## 审核和 T7 复验

- 新候选为两个 Node、四个 Collaboration 和各自绑定的 Evidence。片段和请求的两段新核心讲解沿用 T1 的分层阅读与审核材料合同。辅助类比、术语和示例用于阅读，逐对象核心主张以具名审核材料为准。
- 重放数据流总览 → 原文定位 → 片段 → 请求字段／D050 → 执行 → 路由／RAW → 「候选结果处置」；再从数据流总览的冻结顺序入口抵达同一请求。核对各 View 的方向、阅读顺序、桌面和窄窗口、线与标签 Evidence、返回焦点、综合与数据流及独立站与 bundle。
- 在 T7 的组合候选上接续 T4 分诊和 T5 发布路径。历史对照保留 T1 的已审核主张、原 Supervisor → Worker 关系及其 13 条 Evidence。Owner 的语义、视觉验收和逐项可信决定随实际候选留证。
- 未知项包括实际批次使用的请求和视图版本、D050 匹配结果、Provider 实现及其响应、RAW 复用和当次 QA 或发布结果。更深入的 Provider 运行证据和 DOCX 写回／包保真／视觉验收保留原清单边界。
