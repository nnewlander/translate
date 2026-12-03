# Architecture Explorer 集中审核清单

> 这是候选材料。AI 建议不等于 Owner 决定；每项默认 Pending。技术原文见同目录 `batch-review.json`。

本批 8 项。您可在聊天中按下方序号说明各项意图和理由；Codex 先展示逐对象最终决定清单，您核对后一次集中确认。未明确决定的对象保持 Pending。

## 审核主题：原文定位、冻结请求与翻译执行

### 1. 组装校准请求（候选职责）

**职责 / 关系**：load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。

**需要判断的 Claims**

- 职责：load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。
- 分类依据：冻结清单决定这一单取哪段原文、排在第几张。脚注凭据须同时匹配工单和原文单元。缺少原文材料会阻断组装，其他工单的脚注证据也不会借给这一单。
- 阅读问题：这张请求为何是这张工单？
- 通俗解释：冻结清单决定这一单取哪段原文、排在第几张。脚注凭据须同时匹配工单和原文单元。缺少原文材料会阻断组装，其他工单的脚注证据也不会借给这一单。
  - 条件：冻结 ID 必须同时对应一个 TranslationView 和一个 IR 块。
  - 条件：D050 先匹配工单 ID 和 unit UID，再验证标记与文字。
  - 例子：冻结顺序是 A、B，B 没有对应的 IR 块，Worker 拒绝组装该切片。
  - 例子：脚注 3 的证据属于另一工单，或工单 ID 相同但证据的原文单元不同，当前请求不会附上这份证据。
- 仍需核对：具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/selection.py:64-81`，`booktrans.production_worker.selection.frozen_checkpoint_order`。
- 证据 2：`src/booktrans/production_worker/selection.py:894-921`，`booktrans.production_worker.selection.load_checkpoint_requests`。
- 证据 3：`src/booktrans/ooxml/verified_footnotes.py:46-50`，`booktrans.ooxml.verified_footnotes.exact_evidence_for_work_order`。
- 证据 4：`src/booktrans/production_worker/selection.py:852-891`，`booktrans.production_worker.selection.build_calibration_request`。
- 证据 5：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 6：`src/booktrans/production_worker/worker.py:109-112`，`booktrans.production_worker.worker.load_views_and_blocks`。
- AI 源码分析：load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。

**不能证明**：某个 Checkpoint 实际匹配了哪份脚注记录，以及请求最终携带的内容。

**保留未知项**：具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。

**疑点**：具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。

**风险**：具体运行须另查当次工件。

**AI 建议**：APPROVED。请逐条检查附录中的静态范围及核心讲解。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 2. 投影片段与格式锚点（候选职责）

**职责 / 关系**：TranslationViewBuilder 从 IR 的 SourceLocator 解析 DOCX 部件及文字，把原单元身份、片段与格式锚点投影成 TranslationView。锚点的 anchor_id 和 template_locator 关联源模板。structural-tagged-synthetic 命令把视图写入 translation_views.jsonl，Worker 的冻结材料载入器读取此类文件；首次写请求时重建视图，当前执行再比对已保存和派生视图，选用与生效请求结构匹配的视图。请求组装消费片段和可用锚点。

**需要判断的 Claims**

- 职责：TranslationViewBuilder 从 IR 的 SourceLocator 解析 DOCX 部件及文字，把原单元身份、片段与格式锚点投影成 TranslationView。锚点的 anchor_id 和 template_locator 关联源模板。structural-tagged-synthetic 命令把视图写入 translation_views.jsonl，Worker 的冻结材料载入器读取此类文件；首次写请求时重建视图，当前执行再比对已保存和派生视图，选用与生效请求结构匹配的视图。请求组装消费片段和可用锚点。
- 分类依据：IR 里有地址，构建器用地址回到 DOCX 找文字和结构。它给片段留好身份和格式锚点，后面的请求就能带上同一段原文的结构。
- 阅读问题：原文位置怎样随片段进入请求？
- 通俗解释：IR 里有地址，构建器用地址回到 DOCX 找文字和结构。它给片段留好身份和格式锚点，后面的请求就能带上同一段原文的结构。
  - 条件：先用 IR 的部件和位置在同一源 DOCX 回找。视图可保存成逐行记录，Worker 按冻结工单找到视图和 IR 块后才能组装请求。
  - 例子：一段里的加粗文字形成带锚点的片段。请求带片段及可用锚点，视图保存用来关联原模板的位置。
- 仍需核对：某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/ooxml/translation_view.py:45-122`，`booktrans.ooxml.translation_view.TranslationViewBuilder.build`。
- 证据 2：`src/booktrans/ooxml/translation_view.py:203-211`，`booktrans.ooxml.translation_view._resolve`。
- 证据 3：`src/booktrans/production_worker/worker.py:109-112`，`booktrans.production_worker.worker.load_views_and_blocks`。
- 证据 4：`src/booktrans/production_worker/selection.py:894-921`，`booktrans.production_worker.selection.load_checkpoint_requests`。
- 证据 5：`src/booktrans/production_worker/selection.py:852-891`，`booktrans.production_worker.selection.build_calibration_request`。
- 证据 6：`src/booktrans/production_worker/worker.py:177-224`，`booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`。
- 证据 7：`src/booktrans/production_worker/worker.py:227-294`，`booktrans.production_worker.worker.current_batch_checkpoint_inputs`。
- 证据 8：`src/booktrans/cli.py:470-503`，`booktrans.cli.structural_tagged_synthetic_roundtrip`。
- 证据 9：`src/booktrans/ooxml/translation_view.py:241-251`，`booktrans.ooxml.translation_view._neighbors`。
- AI 源码分析：TranslationViewBuilder 从 IR 的 SourceLocator 解析 DOCX 部件及文字，把原单元身份、片段与格式锚点投影成 TranslationView。锚点的 anchor_id 和 template_locator 关联源模板。structural-tagged-synthetic 命令把视图写入 translation_views.jsonl，Worker 的冻结材料载入器读取此类文件；首次写请求时重建视图，当前执行再比对已保存和派生视图，选用与生效请求结构匹配的视图。请求组装消费片段和可用锚点。

**不能证明**：某次执行实际采用的视图版本，以及它与运行工件的对应关系。

**保留未知项**：某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。

**疑点**：某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。

**风险**：具体运行须另查当次工件。

**AI 建议**：APPROVED。请逐条检查附录中的静态范围及核心讲解。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 3. 解析当前生效请求（候选职责）

**职责 / 关系**：run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。

**需要判断的 Claims**

- 职责：run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。
- 分类依据：执行取当前有效的请求。首次由 Worker 用当前翻译视图组装并保存，之后按本批次的冻结范围和请求记录核对可用版本。核验失败就阻断执行。
- 阅读问题：执行究竟拿哪一版请求？
- 通俗解释：执行取当前有效的请求。首次由 Worker 用当前翻译视图组装并保存，之后按本批次的冻结范围和请求记录核对可用版本。核验失败就阻断执行。
  - 条件：首次创建需从不可变的文档／IR 和冻结工单得到当前视图，按同一个冻结顺序生成请求。
  - 条件：读取已有原件时，解析器校验它的工单顺序；若存在封存前修订，解析器还核对修订的上下文绑定与版本谱系。执行另外核对视图和生效请求的结构。
  - 例子：首次处理工单 B 时，Worker 可重新构建 B 的翻译视图并保存请求。之后重读同一批次时，执行以核验后的请求为准。
  - 例子：保存的请求顺序与冻结清单不符，Worker 阻断这次执行。
- 仍需核对：要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/production_worker/worker.py:177-224`，`booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`。
- 证据 3：`src/booktrans/production_worker/worker.py:227-294`，`booktrans.production_worker.worker.current_batch_checkpoint_inputs`。
- 证据 4：`src/booktrans/production_worker/unit_store.py:156-210`，`booktrans.production_worker.unit_store.resolve_effective_translation_request`。
- AI 源码分析：run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。

**不能证明**：某一运行实际写入、复用或采用了哪一版生效请求。

**保留未知项**：要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。

**疑点**：要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。

**风险**：具体运行须另查当次工件。

**AI 建议**：APPROVED。请逐条检查附录中的静态范围及核心讲解。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 4. 取得与生效请求匹配的 RAW（候选职责）

**职责 / 关系**：run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。

**需要判断的 Claims**

- 职责：run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。
- 分类依据：Worker 先找当前请求可以使用的 RAW，按请求和凭据核对。缺少匹配的行时才尝试获取。凑齐这批有效的 RAW 后，才有当前 RAW QA 的输入。
- 阅读问题：何时复用 RAW，何时重新获取？
- 通俗解释：Worker 先找当前请求可以使用的 RAW，按请求和凭据核对。缺少匹配的行时才尝试获取。凑齐这批有效的 RAW 后，才有当前 RAW QA 的输入。
  - 条件：常规基础 RAW 需按单元 UID 取到对应来源记录，且来源记录中的请求指纹与当前路由绑定一致。
  - 条件：独立的重取记录还要核对本批次和生效请求的绑定。更早的封存数据走源码中的专门证明分支。
  - 条件：重取失败或核验后仍缺有效行时，当前 RAW QA 停在输入边界。
  - 例子：同一单元的旧 RAW 指纹和当前结构化请求一致，且符合解析器条件，可以直接复用。
  - 例子：单元 UID 相同但常规来源记录的指纹对不上。若没有其他有效凭据，Worker 为这一行重新获取并单独保存凭据。
- 仍需核对：静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/production_worker/unit_store.py:424-500`，`booktrans.production_worker.unit_store.resolve_effective_provider_acquisition`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:4848-4885`，`booktrans.production_worker.production_checkpoint._translate_with_bounded_provider_contract_retry`。
- 证据 4：`src/booktrans/production_worker/unit_store.py:503-526`，`booktrans.production_worker.unit_store.persist_request_bound_provider_reacquisition`。
- 证据 5：`src/booktrans/production_worker/production_checkpoint.py:135-160`，`booktrans.production_worker.production_checkpoint._current_raw_qa_payload`。
- AI 源码分析：run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。

**不能证明**：某次调用实际使用的 Provider、RAW 复用结果及 QA 判定。

**保留未知项**：静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。

**疑点**：静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。

**风险**：具体运行须另查当次工件。

**AI 建议**：APPROVED。请逐条检查附录中的静态范围及核心讲解。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 5. 组装请求交给生效版本解析（候选协作）

**职责 / 关系**：fresh_checkpoint_requests_from_current_view 调用 load_checkpoint_requests；run_production_checkpoint 首次保存这些行，之后通过 current_batch_checkpoint_inputs 解析当前执行版本。

**需要判断的 Claims**

- 起点职责：load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。
- 终点职责：run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：Worker 保存首次组装的请求，以核验后的生效版本交给执行。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/selection.py:894-921`，`booktrans.production_worker.selection.load_checkpoint_requests`。
- 证据 2：`src/booktrans/production_worker/worker.py:177-224`，`booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 4：`src/booktrans/production_worker/worker.py:227-294`，`booktrans.production_worker.worker.current_batch_checkpoint_inputs`。
- AI 源码分析：fresh_checkpoint_requests_from_current_view 调用 load_checkpoint_requests；run_production_checkpoint 首次保存这些行，之后通过 current_batch_checkpoint_inputs 解析当前执行版本。

**不能证明**：某批次的请求已写入且成功解析为当前生效版本。

**保留未知项**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**疑点**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**风险**：箭头的适用范围限于列出的静态交接条件。

**AI 建议**：APPROVED。请核对持久化或消费点和真实方向后逐项决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 6. 生效请求进入路由与分派（候选协作）

**职责 / 关系**：生产 Worker 对生效 CalibrationRequest 调用 route_semantic_unit：恰有一个非保护可翻译片段且符合单段投影条件时选择 MT，否则选择结构化路线。缺少可用 RAW 时，translate_unit 将带路由绑定的请求交给 WorkerProviders 中对应的接收者。接收者可注入，默认由 providers_from_environment 构造。

**需要判断的 Claims**

- 起点职责：run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。
- 终点职责：候选职责：Worker/pipeline 编排请求处理、选择 Provider 路由，并完成受翻译结果合同约束的 RAW 投影。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：请求的片段形状决定走单段还是结构化路线。需要新响应时，Worker 把请求交给该路线对应的接收者；配置决定用哪个接收者。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/providers/router.py:57-80`，`booktrans.providers.router.route_semantic_unit`。
- 证据 3：`src/booktrans/production_worker/production_checkpoint.py:4848-4885`，`booktrans.production_worker.production_checkpoint._translate_with_bounded_provider_contract_retry`。
- 证据 4：`src/booktrans/production_worker/pipeline.py:290-304`，`booktrans.production_worker.pipeline.translate_unit`。
- 证据 5：`src/booktrans/production_worker/worker.py:98-106`，`booktrans.production_worker.worker.providers_from_environment`。
- AI 源码分析：生产 Worker 对生效 CalibrationRequest 调用 route_semantic_unit：恰有一个非保护可翻译片段且符合单段投影条件时选择 MT，否则选择结构化路线。缺少可用 RAW 时，translate_unit 将带路由绑定的请求交给 WorkerProviders 中对应的接收者。接收者可注入，默认由 providers_from_environment 构造。

**不能证明**：某次执行选中的具体接收者及 Provider 调用结果。

**保留未知项**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**疑点**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**风险**：箭头的适用范围限于列出的静态交接条件。

**AI 建议**：APPROVED。请核对持久化或消费点和真实方向后逐项决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 7. 完整的生效 RAW 集合支持当前 QA（候选协作）

**职责 / 关系**：run_production_checkpoint 核对生效取件集合，_current_raw_qa_payload 要求它与当前请求 UID 集合恰好一致。若 RAW 与基线未变且有历史报告，函数读取并验证报告的 UID 集合，否则基于当前请求、视图与 RAW 运行 QA。

**需要判断的 Claims**

- 起点职责：run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。
- 终点职责：生产 harness_qa_record 从响应段构造带标签的候选，调用 FormatAnchorQA，并输出 unit_uid、display_id、passed 与 diagnostics。qa_codes 从诊断提取代码。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：每张生效工单都要有对应 RAW。材料完整后，Worker 才能核对可用的既有 QA 记录，或用当前材料计算 RAW QA。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/production_worker/production_checkpoint.py:135-160`，`booktrans.production_worker.production_checkpoint._current_raw_qa_payload`。
- AI 源码分析：run_production_checkpoint 核对生效取件集合，_current_raw_qa_payload 要求它与当前请求 UID 集合恰好一致。若 RAW 与基线未变且有历史报告，函数读取并验证报告的 UID 集合，否则基于当前请求、视图与 RAW 运行 QA。

**不能证明**：某批次的有效 RAW 已齐备、实际走了哪个 QA 分支，以及检查结果。

**保留未知项**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**疑点**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**风险**：箭头的适用范围限于列出的静态交接条件。

**AI 建议**：APPROVED。请核对持久化或消费点和真实方向后逐项决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

### 8. 按路由匹配或取得 RAW（候选协作）

**职责 / 关系**：生产 Worker 用路由决定构造 Provider 请求指纹，解析已保存的响应；仅对缺行调用分派，保存 RAW 与来源或带请求绑定的重取记录，再解析有效集合。

**需要判断的 Claims**

- 起点职责：候选职责：Worker/pipeline 编排请求处理、选择 Provider 路由，并完成受翻译结果合同约束的 RAW 投影。
- 终点职责：run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。
- 关系与方向：协作；从上述起点指向上述终点。
- 关系解释：执行用已经选定的路线核对是否有可复用的 RAW，再为缺行尝试获取并保存响应。

**Evidence 与源码支持**

- 证据 1：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`，`booktrans.production_worker.production_checkpoint.run_production_checkpoint`。
- 证据 2：`src/booktrans/production_worker/unit_store.py:424-500`，`booktrans.production_worker.unit_store.resolve_effective_provider_acquisition`。
- 证据 3：`src/booktrans/production_worker/unit_store.py:503-526`，`booktrans.production_worker.unit_store.persist_request_bound_provider_reacquisition`。
- AI 源码分析：生产 Worker 用路由决定构造 Provider 请求指纹，解析已保存的响应；仅对缺行调用分派，保存 RAW 与来源或带请求绑定的重取记录，再解析有效集合。

**不能证明**：某次执行复用了哪些 RAW、补取了哪些行，以及响应是否成功保存。

**保留未知项**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**疑点**：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

**风险**：箭头的适用范围限于列出的静态交接条件。

**AI 建议**：APPROVED。请核对持久化或消费点和真实方向后逐项决定。（仅供参考）

**Owner 决定：Pending**。可选择批准、拒绝或暂缓，并说明理由。

## 一次集中确认

您可以直接回复，例如："对象 1 可批准完整 Packet，理由……；对象 2 暂缓，理由……；对象 3 拒绝，理由……。请整理最终决定清单。" 未提及的对象保持 Pending。Codex 展示包含中文名称、稳定身份、决定、理由和完整范围的最终清单后，您只需对该明确清单确认一次。

## 审核附录

以下是同一份清单的完整审核范围。批准只覆盖对应对象的整个 Packet 和全部 Claims；若只认可其中一部分，请暂缓并重新准备材料。

### 对象 1：组装校准请求 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "v4-t07-calibration-request"}
  - **NAME**（来源：candidate-fact.name）："组装校准请求"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "冻结清单决定这一单取哪段原文、排在第几张。脚注凭据须同时匹配工单和原文单元。缺少原文材料会阻断组装，其他工单的脚注证据也不会借给这一单。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["冻结 ID 必须同时对应一个 TranslationView 和一个 IR 块。", "D050 先匹配工单 ID 和 unit UID，再验证标记与文字。"], "examples": ["冻结顺序是 A、B，B 没有对应的 IR 块，Worker 拒绝组装该切片。", "脚注 3 的证据属于另一工单，或工单 ID 相同但证据的原文单元不同，当前请求不会附上这份证据。"], "rule": "冻结清单决定这一单取哪段原文、排在第几张。脚注凭据须同时匹配工单和原文单元。缺少原文材料会阻断组装，其他工单的脚注证据也不会借给这一单。", "title": "这张请求为何是这张工单？", "unknowns": "具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b362815697032dcb4d29bc9c7ce8b3781503dac2e3b49c5fa7435fa32e456fa7", "evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1", "evidence:sha256:73ba50fb0d78c7e9fd5372fc445768b97362b28062f52b6499a55ff71582068b", "evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31", "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b362815697032dcb4d29bc9c7ce8b3781503dac2e3b49c5fa7435fa32e456fa7", "role": "python_definition"}, {"evidence_id": "evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1", "role": "python_definition"}, {"evidence_id": "evidence:sha256:73ba50fb0d78c7e9fd5372fc445768b97362b28062f52b6499a55ff71582068b", "role": "python_definition"}, {"evidence_id": "evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。"], "zero_dependency_reason": "使用此节点直接绑定的静态 Evidence。"}

- Evidence 定位：

  - `evidence:sha256:b362815697032dcb4d29bc9c7ce8b3781503dac2e3b49c5fa7435fa32e456fa7`：`src/booktrans/production_worker/selection.py:64-81`；symbol `booktrans.production_worker.selection.frozen_checkpoint_order`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1`：`src/booktrans/production_worker/selection.py:894-921`；symbol `booktrans.production_worker.selection.load_checkpoint_requests`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:73ba50fb0d78c7e9fd5372fc445768b97362b28062f52b6499a55ff71582068b`：`src/booktrans/ooxml/verified_footnotes.py:46-50`；symbol `booktrans.ooxml.verified_footnotes.exact_evidence_for_work_order`；文件 SHA-256 `c5a5110a1cd24f8350234dced95bd0503b50501a3dec43a67a6b1638b5000574`。
  - `evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31`：`src/booktrans/production_worker/selection.py:852-891`；symbol `booktrans.production_worker.selection.build_calibration_request`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a`：`src/booktrans/production_worker/worker.py:109-112`；symbol `booktrans.production_worker.worker.load_views_and_blocks`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
- 零正式架构依赖：使用此节点直接绑定的静态 Evidence。
- 保留未知项：具体脚注匹配须查看该 Checkpoint 的注册表与请求工件。请求组装完成后，由生产 Worker 解析生效版本，再进入翻译执行。

### 对象 2：投影片段与格式锚点 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "v4-t07-translation-segments"}
  - **NAME**（来源：candidate-fact.name）："投影片段与格式锚点"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "IR 里有地址，构建器用地址回到 DOCX 找文字和结构。它给片段留好身份和格式锚点，后面的请求就能带上同一段原文的结构。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："TranslationViewBuilder 从 IR 的 SourceLocator 解析 DOCX 部件及文字，把原单元身份、片段与格式锚点投影成 TranslationView。锚点的 anchor_id 和 template_locator 关联源模板。structural-tagged-synthetic 命令把视图写入 translation_views.jsonl，Worker 的冻结材料载入器读取此类文件；首次写请求时重建视图，当前执行再比对已保存和派生视图，选用与生效请求结构匹配的视图。请求组装消费片段和可用锚点。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["先用 IR 的部件和位置在同一源 DOCX 回找。视图可保存成逐行记录，Worker 按冻结工单找到视图和 IR 块后才能组装请求。"], "examples": ["一段里的加粗文字形成带锚点的片段。请求带片段及可用锚点，视图保存用来关联原模板的位置。"], "rule": "IR 里有地址，构建器用地址回到 DOCX 找文字和结构。它给片段留好身份和格式锚点，后面的请求就能带上同一段原文的结构。", "title": "原文位置怎样随片段进入请求？", "unknowns": "某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:da57fd65dbea8d1300e028919b3ff6e1e298c2763dc7a7cb00fb83555ef79192", "evidence:sha256:b31fcccc56f731444d27555823d70e6b56cac15438f8eb534ee7492725049a92", "evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a", "evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1", "evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31", "evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7", "evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590", "evidence:sha256:80885db753213744530da71214385d868749a5ce1bd271129c5eb1b010f9917d", "evidence:sha256:bcc9d9627b3d1c2474d3cec5c5bb203d7cb7cd5194eaf3669d790760c8fc54f8"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:da57fd65dbea8d1300e028919b3ff6e1e298c2763dc7a7cb00fb83555ef79192", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b31fcccc56f731444d27555823d70e6b56cac15438f8eb534ee7492725049a92", "role": "python_definition"}, {"evidence_id": "evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a", "role": "python_definition"}, {"evidence_id": "evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1", "role": "python_definition"}, {"evidence_id": "evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31", "role": "python_definition"}, {"evidence_id": "evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7", "role": "python_definition"}, {"evidence_id": "evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590", "role": "python_definition"}, {"evidence_id": "evidence:sha256:80885db753213744530da71214385d868749a5ce1bd271129c5eb1b010f9917d", "role": "python_definition"}, {"evidence_id": "evidence:sha256:bcc9d9627b3d1c2474d3cec5c5bb203d7cb7cd5194eaf3669d790760c8fc54f8", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。"], "zero_dependency_reason": "使用此节点直接绑定的静态 Evidence。"}

- Evidence 定位：

  - `evidence:sha256:da57fd65dbea8d1300e028919b3ff6e1e298c2763dc7a7cb00fb83555ef79192`：`src/booktrans/ooxml/translation_view.py:45-122`；symbol `booktrans.ooxml.translation_view.TranslationViewBuilder.build`；文件 SHA-256 `8f3665aa45f190766b52373d084c201db0c8d4b6700cac6d7e9dad46ce6f9f5f`。
  - `evidence:sha256:b31fcccc56f731444d27555823d70e6b56cac15438f8eb534ee7492725049a92`：`src/booktrans/ooxml/translation_view.py:203-211`；symbol `booktrans.ooxml.translation_view._resolve`；文件 SHA-256 `8f3665aa45f190766b52373d084c201db0c8d4b6700cac6d7e9dad46ce6f9f5f`。
  - `evidence:sha256:da0cab08951ad99c28b95e7fbdb37f4062721ef60fbccd844367b237f295728a`：`src/booktrans/production_worker/worker.py:109-112`；symbol `booktrans.production_worker.worker.load_views_and_blocks`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1`：`src/booktrans/production_worker/selection.py:894-921`；symbol `booktrans.production_worker.selection.load_checkpoint_requests`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:fbeed4e7ce6bd8a227539432b9068a6501d22285bd07708d6e5d0c9e1dea3b31`：`src/booktrans/production_worker/selection.py:852-891`；symbol `booktrans.production_worker.selection.build_calibration_request`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7`：`src/booktrans/production_worker/worker.py:177-224`；symbol `booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590`：`src/booktrans/production_worker/worker.py:227-294`；symbol `booktrans.production_worker.worker.current_batch_checkpoint_inputs`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:80885db753213744530da71214385d868749a5ce1bd271129c5eb1b010f9917d`：`src/booktrans/cli.py:470-503`；symbol `booktrans.cli.structural_tagged_synthetic_roundtrip`；文件 SHA-256 `9cf0c71c2fa31d01b15f125230a106d215e66f6d760ccfb38ac29b1db4f1823c`。
  - `evidence:sha256:bcc9d9627b3d1c2474d3cec5c5bb203d7cb7cd5194eaf3669d790760c8fc54f8`：`src/booktrans/ooxml/translation_view.py:241-251`；symbol `booktrans.ooxml.translation_view._neighbors`；文件 SHA-256 `8f3665aa45f190766b52373d084c201db0c8d4b6700cac6d7e9dad46ce6f9f5f`。
- 零正式架构依赖：使用此节点直接绑定的静态 Evidence。
- 保留未知项：某次执行实际采用已保存视图还是新投影，需要结合该次请求工件和运行记录。

### 对象 3：解析当前生效请求 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "v6-t6-effective-request"}
  - **NAME**（来源：candidate-fact.name）："解析当前生效请求"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "执行取当前有效的请求。首次由 Worker 用当前翻译视图组装并保存，之后按本批次的冻结范围和请求记录核对可用版本。核验失败就阻断执行。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["首次创建需从不可变的文档／IR 和冻结工单得到当前视图，按同一个冻结顺序生成请求。", "读取已有原件时，解析器校验它的工单顺序；若存在封存前修订，解析器还核对修订的上下文绑定与版本谱系。执行另外核对视图和生效请求的结构。"], "examples": ["首次处理工单 B 时，Worker 可重新构建 B 的翻译视图并保存请求。之后重读同一批次时，执行以核验后的请求为准。", "保存的请求顺序与冻结清单不符，Worker 阻断这次执行。"], "rule": "执行取当前有效的请求。首次由 Worker 用当前翻译视图组装并保存，之后按本批次的冻结范围和请求记录核对可用版本。核验失败就阻断执行。", "title": "执行究竟拿哪一版请求？", "unknowns": "要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7", "evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590", "evidence:sha256:bc0abed89a746a4ae7f3513c417e4aff8e95520228f95f1768be9a022861b023"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7", "role": "python_definition"}, {"evidence_id": "evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590", "role": "python_definition"}, {"evidence_id": "evidence:sha256:bc0abed89a746a4ae7f3513c417e4aff8e95520228f95f1768be9a022861b023", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。"], "zero_dependency_reason": "使用此节点直接绑定的静态 Evidence。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7`：`src/booktrans/production_worker/worker.py:177-224`；symbol `booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590`：`src/booktrans/production_worker/worker.py:227-294`；symbol `booktrans.production_worker.worker.current_batch_checkpoint_inputs`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:bc0abed89a746a4ae7f3513c417e4aff8e95520228f95f1768be9a022861b023`：`src/booktrans/production_worker/unit_store.py:156-210`；symbol `booktrans.production_worker.unit_store.resolve_effective_translation_request`；文件 SHA-256 `087785a0f40e1bd75141325ef00dc22fa71005cc4d93bbb14108e7ded52a23ab`。
- 零正式架构依赖：使用此节点直接绑定的静态 Evidence。
- 保留未知项：要确认某次运行创建、复用或采用了哪份请求，须查该次 Checkpoint 的请求工件及谱系。

### 对象 4：取得与生效请求匹配的 RAW 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：candidate-fact.object-key）：{"kind": "candidate-node", "node_id": "v6-t6-request-bound-raw"}
  - **NAME**（来源：candidate-fact.name）："取得与生效请求匹配的 RAW"
  - **CLASSIFICATION**（来源：node-review-definition.classification）：{"node_type": "responsibility", "rationale": "Worker 先找当前请求可以使用的 RAW，按请求和凭据核对。缺少匹配的行时才尝试获取。凑齐这批有效的 RAW 后，才有当前 RAW QA 的输入。"}
  - **RESPONSIBILITY**（来源：candidate-fact.responsibility）："run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。"
  - **PLAIN_EXPLANATION**（来源：candidate-fact.plain-explanation）：{"conditions": ["常规基础 RAW 需按单元 UID 取到对应来源记录，且来源记录中的请求指纹与当前路由绑定一致。", "独立的重取记录还要核对本批次和生效请求的绑定。更早的封存数据走源码中的专门证明分支。", "重取失败或核验后仍缺有效行时，当前 RAW QA 停在输入边界。"], "examples": ["同一单元的旧 RAW 指纹和当前结构化请求一致，且符合解析器条件，可以直接复用。", "单元 UID 相同但常规来源记录的指纹对不上。若没有其他有效凭据，Worker 为这一行重新获取并单独保存凭据。"], "rule": "Worker 先找当前请求可以使用的 RAW，按请求和凭据核对。缺少匹配的行时才尝试获取。凑齐这批有效的 RAW 后，才有当前 RAW QA 的输入。", "title": "何时复用 RAW，何时重新获取？", "unknowns": "静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。"}
  - **SOURCE_ASSIGNMENT**（来源：candidate-fact.source-assignment）：{"evidence_ids": ["evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "evidence:sha256:255eaae7512c66bdcdbf5b44e2e92dfb6f59825a23404eb145fcff24f5ca28d4", "evidence:sha256:0a82f7c07a78a50cec175e06feadc7f2db561310c17736b5e4468ecd4b502a15", "evidence:sha256:f801a3ed0400b9f69fe520b0f57f7d56872ec18d7d6b233a243dc6ad1f985ca5", "evidence:sha256:f91c6dc85bf960471d91f564a4882bfd008ce8cfb6b6a9c0d7f587ccc7925902"], "note": "静态源码事实只支持这项候选解释，不证明完整源码归属、运行可达或审核批准。", "relationship_ids": [], "status": "unverified"}
  - **CANDIDATE_EVIDENCE**（来源：node-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:255eaae7512c66bdcdbf5b44e2e92dfb6f59825a23404eb145fcff24f5ca28d4", "role": "python_definition"}, {"evidence_id": "evidence:sha256:0a82f7c07a78a50cec175e06feadc7f2db561310c17736b5e4468ecd4b502a15", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f801a3ed0400b9f69fe520b0f57f7d56872ec18d7d6b233a243dc6ad1f985ca5", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f91c6dc85bf960471d91f564a4882bfd008ce8cfb6b6a9c0d7f587ccc7925902", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：node-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。"], "zero_dependency_reason": "使用此节点直接绑定的静态 Evidence。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:255eaae7512c66bdcdbf5b44e2e92dfb6f59825a23404eb145fcff24f5ca28d4`：`src/booktrans/production_worker/unit_store.py:424-500`；symbol `booktrans.production_worker.unit_store.resolve_effective_provider_acquisition`；文件 SHA-256 `087785a0f40e1bd75141325ef00dc22fa71005cc4d93bbb14108e7ded52a23ab`。
  - `evidence:sha256:0a82f7c07a78a50cec175e06feadc7f2db561310c17736b5e4468ecd4b502a15`：`src/booktrans/production_worker/production_checkpoint.py:4848-4885`；symbol `booktrans.production_worker.production_checkpoint._translate_with_bounded_provider_contract_retry`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:f801a3ed0400b9f69fe520b0f57f7d56872ec18d7d6b233a243dc6ad1f985ca5`：`src/booktrans/production_worker/unit_store.py:503-526`；symbol `booktrans.production_worker.unit_store.persist_request_bound_provider_reacquisition`；文件 SHA-256 `087785a0f40e1bd75141325ef00dc22fa71005cc4d93bbb14108e7ded52a23ab`。
  - `evidence:sha256:f91c6dc85bf960471d91f564a4882bfd008ce8cfb6b6a9c0d7f587ccc7925902`：`src/booktrans/production_worker/production_checkpoint.py:135-160`；symbol `booktrans.production_worker.production_checkpoint._current_raw_qa_payload`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
- 零正式架构依赖：使用此节点直接绑定的静态 Evidence。
- 保留未知项：静态源码说明何时分派和校验。实际 Provider、调用次数、命中的记录和 QA 判定须查当次工件。

### 对象 5：组装请求交给生效版本解析 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:v6-t6-assembly-to-effective-request"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "v4-t07-calibration-request", "responsibility": "load_checkpoint_requests 严格迭代 frozen_checkpoint_order 并校验每个 ID 都有 TranslationView 和 BlockIR。按 (logical_work_order_id, unit_uid) 从已验证 D050 注册表取证；build_calibration_request 复制片段、可用锚点、保护文本和上下文，并检查脚注依据是否与源文本及片段一致。"}, "target": {"node_id": "v6-t6-effective-request", "responsibility": "run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "v4-t07-calibration-request", "target_node_id": "v6-t6-effective-request"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "组装请求交给生效版本解析", "plain_explanation": "Worker 保存首次组装的请求，以核验后的生效版本交给执行。", "professional_description": "fresh_checkpoint_requests_from_current_view 调用 load_checkpoint_requests；run_production_checkpoint 首次保存这些行，之后通过 current_batch_checkpoint_inputs 解析当前执行版本。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1", "role": "python_definition"}, {"evidence_id": "evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7", "role": "python_definition"}, {"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。"], "zero_dependency_reason": "关系方向和条件由绑定的静态 Evidence 直接支持。"}

- Evidence 定位：

  - `evidence:sha256:3c19df400635193cac42d45639627a09bb43df07e2a17dc85e8eaf96468067c1`：`src/booktrans/production_worker/selection.py:894-921`；symbol `booktrans.production_worker.selection.load_checkpoint_requests`；文件 SHA-256 `3514a4dfbef76af6bad5a3e6ab9c1e03f43a4fe4896aff55bd9c1f238236e81a`。
  - `evidence:sha256:90c03fd942cccbbae0ea44ff560e39784085fdaa97e2ea0a79d79bc48a3731e7`：`src/booktrans/production_worker/worker.py:177-224`；symbol `booktrans.production_worker.worker.fresh_checkpoint_requests_from_current_view`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:fb86257bc487acd64aec1990f5686151efbe740bcfa72c6bd57761d315d27590`：`src/booktrans/production_worker/worker.py:227-294`；symbol `booktrans.production_worker.worker.current_batch_checkpoint_inputs`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
- 零正式架构依赖：关系方向和条件由绑定的静态 Evidence 直接支持。
- 保留未知项：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

### 对象 6：生效请求进入路由与分派 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:v6-t6-effective-request-to-routing"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "v6-t6-effective-request", "responsibility": "run_production_checkpoint 在首次创建时调用 fresh_checkpoint_requests_from_current_view 并写入 translation_request.jsonl。解析器读原件时校验冻结顺序；存在封存前派生修订时，还要校验修订记录所绑定的源文档、批次、Checkpoint、选择器、清单及追加式谱系。current_batch_checkpoint_inputs 比对请求和视图的结构，选用匹配的冻结或重建视图。"}, "target": {"node_id": "translation-routing-and-acquisition", "responsibility": "候选职责：Worker/pipeline 编排请求处理、选择 Provider 路由，并完成受翻译结果合同约束的 RAW 投影。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "v6-t6-effective-request", "target_node_id": "translation-routing-and-acquisition"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "生效请求进入路由与分派", "plain_explanation": "请求的片段形状决定走单段还是结构化路线。需要新响应时，Worker 把请求交给该路线对应的接收者；配置决定用哪个接收者。", "professional_description": "生产 Worker 对生效 CalibrationRequest 调用 route_semantic_unit：恰有一个非保护可翻译片段且符合单段投影条件时选择 MT，否则选择结构化路线。缺少可用 RAW 时，translate_unit 将带路由绑定的请求交给 WorkerProviders 中对应的接收者。接收者可注入，默认由 providers_from_environment 构造。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:4e2f5b8f4df9cd957c300be39038a518ec9320963488d80642d55076656d2bfa", "role": "python_definition"}, {"evidence_id": "evidence:sha256:0a82f7c07a78a50cec175e06feadc7f2db561310c17736b5e4468ecd4b502a15", "role": "python_definition"}, {"evidence_id": "evidence:sha256:2bbed5580700f742f3334e8ad69970f5a74f0f568580ba2a046706ef96facc8c", "role": "python_definition"}, {"evidence_id": "evidence:sha256:75d95356d0ae83525bad30c798c1a91c092cc8f36fd87aa7f029f2b442008fae", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。"], "zero_dependency_reason": "关系方向和条件由绑定的静态 Evidence 直接支持。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:4e2f5b8f4df9cd957c300be39038a518ec9320963488d80642d55076656d2bfa`：`src/booktrans/providers/router.py:57-80`；symbol `booktrans.providers.router.route_semantic_unit`；文件 SHA-256 `e7afed458897b106165a58465639900698e7ff1d461b4eee888724a98cd9dffa`。
  - `evidence:sha256:0a82f7c07a78a50cec175e06feadc7f2db561310c17736b5e4468ecd4b502a15`：`src/booktrans/production_worker/production_checkpoint.py:4848-4885`；symbol `booktrans.production_worker.production_checkpoint._translate_with_bounded_provider_contract_retry`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:2bbed5580700f742f3334e8ad69970f5a74f0f568580ba2a046706ef96facc8c`：`src/booktrans/production_worker/pipeline.py:290-304`；symbol `booktrans.production_worker.pipeline.translate_unit`；文件 SHA-256 `4c8d8fea1682f8efba066c1ba95b807c7971ed7f6998a4b26482980bdacf1d67`。
  - `evidence:sha256:75d95356d0ae83525bad30c798c1a91c092cc8f36fd87aa7f029f2b442008fae`：`src/booktrans/production_worker/worker.py:98-106`；symbol `booktrans.production_worker.worker.providers_from_environment`；文件 SHA-256 `7901a807e1cee6fdee2139f37074505b10bceb227de00816eac1d33f8429ab2a`。
- 零正式架构依赖：关系方向和条件由绑定的静态 Evidence 直接支持。
- 保留未知项：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

### 对象 7：完整的生效 RAW 集合支持当前 QA 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:v6-t6-request-bound-raw-to-qa"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "v6-t6-request-bound-raw", "responsibility": "run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。"}, "target": {"node_id": "quality-qa-record", "responsibility": "生产 harness_qa_record 从响应段构造带标签的候选，调用 FormatAnchorQA，并输出 unit_uid、display_id、passed 与 diagnostics。qa_codes 从诊断提取代码。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "v6-t6-request-bound-raw", "target_node_id": "quality-qa-record"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "完整的生效 RAW 集合支持当前 QA", "plain_explanation": "每张生效工单都要有对应 RAW。材料完整后，Worker 才能核对可用的既有 QA 记录，或用当前材料计算 RAW QA。", "professional_description": "run_production_checkpoint 核对生效取件集合，_current_raw_qa_payload 要求它与当前请求 UID 集合恰好一致。若 RAW 与基线未变且有历史报告，函数读取并验证报告的 UID 集合，否则基于当前请求、视图与 RAW 运行 QA。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f91c6dc85bf960471d91f564a4882bfd008ce8cfb6b6a9c0d7f587ccc7925902", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。"], "zero_dependency_reason": "关系方向和条件由绑定的静态 Evidence 直接支持。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:f91c6dc85bf960471d91f564a4882bfd008ce8cfb6b6a9c0d7f587ccc7925902`：`src/booktrans/production_worker/production_checkpoint.py:135-160`；symbol `booktrans.production_worker.production_checkpoint._current_raw_qa_payload`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
- 零正式架构依赖：关系方向和条件由绑定的静态 Evidence 直接支持。
- 保留未知项：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

### 对象 8：按路由匹配或取得 RAW 的完整范围

- 源码快照：`06eacd621547663ffb2d946de8a1b84595e3e01b`；工作树状态：`clean`。
- 如批准：批准此对象完整 Packet 的全部 Claims、下列 Evidence 所界定的静态解释；不批准保留未知项、其他对象或未经证实的运行时结论。
- 完整 Claims：

  - **IDENTITY**（来源：relationship-review-definition.object-key）：{"kind": "candidate-collaboration", "object_id": "candidate-collaboration:v6-t6-routing-to-request-bound-raw"}
  - **ENDPOINT_RESPONSIBILITIES**（来源：relationship-review-definition.endpoint-bindings）：{"source": {"node_id": "translation-routing-and-acquisition", "responsibility": "候选职责：Worker/pipeline 编排请求处理、选择 Provider 路由，并完成受翻译结果合同约束的 RAW 投影。"}, "target": {"node_id": "v6-t6-request-bound-raw", "responsibility": "run_production_checkpoint 由路由绑定的 Provider 请求计算指纹，调用 resolve_effective_provider_acquisition。基础 RAW 与来源记录、绑定当前请求的重取记录、特定历史封存证明按各自合同校验。缺行时按路由获取，基础行追加到 RAW 和来源日志；如已有历史 RAW，则独立保存带请求绑定的重取记录。有效集合完整后才生成当前 RAW QA 输入。"}}
  - **SEMANTICS_AND_DIRECTION**（来源：relationship-review-definition.semantics）：{"direction": {"source_node_id": "translation-routing-and-acquisition", "target_node_id": "v6-t6-request-bound-raw"}, "family": "collaboration"}
  - **RELATIONSHIP_DESCRIPTION**（来源：candidate-relationship）：{"name": "按路由匹配或取得 RAW", "plain_explanation": "执行用已经选定的路线核对是否有可复用的 RAW，再为缺行尝试获取并保存响应。", "professional_description": "生产 Worker 用路由决定构造 Provider 请求指纹，解析已保存的响应；仅对缺行调用分派，保存 RAW 与来源或带请求绑定的重取记录，再解析有效集合。"}
  - **CANDIDATE_EVIDENCE**（来源：relationship-review-definition.candidate-evidence-ids）：[{"evidence_id": "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0", "role": "python_definition"}, {"evidence_id": "evidence:sha256:255eaae7512c66bdcdbf5b44e2e92dfb6f59825a23404eb145fcff24f5ca28d4", "role": "python_definition"}, {"evidence_id": "evidence:sha256:f801a3ed0400b9f69fe520b0f57f7d56872ec18d7d6b233a243dc6ad1f985ca5", "role": "python_definition"}]
  - **DEPENDENCIES_AND_LIMITS**（来源：relationship-review-definition.dependencies-and-limits）：{"dependencies": [], "retained_unknowns": ["具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。"], "zero_dependency_reason": "关系方向和条件由绑定的静态 Evidence 直接支持。"}

- Evidence 定位：

  - `evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0`：`src/booktrans/production_worker/production_checkpoint.py:5235-8380`；symbol `booktrans.production_worker.production_checkpoint.run_production_checkpoint`；文件 SHA-256 `e8cd85709860d975f92208d87037b89e1f15dc40c4f0f1ec8727694d1d6eac9c`。
  - `evidence:sha256:255eaae7512c66bdcdbf5b44e2e92dfb6f59825a23404eb145fcff24f5ca28d4`：`src/booktrans/production_worker/unit_store.py:424-500`；symbol `booktrans.production_worker.unit_store.resolve_effective_provider_acquisition`；文件 SHA-256 `087785a0f40e1bd75141325ef00dc22fa71005cc4d93bbb14108e7ded52a23ab`。
  - `evidence:sha256:f801a3ed0400b9f69fe520b0f57f7d56872ec18d7d6b233a243dc6ad1f985ca5`：`src/booktrans/production_worker/unit_store.py:503-526`；symbol `booktrans.production_worker.unit_store.persist_request_bound_provider_reacquisition`；文件 SHA-256 `087785a0f40e1bd75141325ef00dc22fa71005cc4d93bbb14108e7ded52a23ab`。
- 零正式架构依赖：关系方向和条件由绑定的静态 Evidence 直接支持。
- 保留未知项：具体批次的生效请求、Provider 调用、RAW 复用及 QA 执行须查对应工件。

## 技术定位

以下索引仅供追溯；完整 Packet 原文也保存在 `batch-review.json`。

- 对象 1：`batch-review.json` → `objects` → `candidate-node::v4-t07-calibration-request`；Packet `c1d80115978eafc5e09153020edaa093acf530dbe9c6b0d9e89fc8e9a364de56`。
- 对象 2：`batch-review.json` → `objects` → `candidate-node::v4-t07-translation-segments`；Packet `12b31c2f42c93304a14e02bead990e43eabc1f1f968aeee8b1ecf1f2cadbd46b`。
- 对象 3：`batch-review.json` → `objects` → `candidate-node::v6-t6-effective-request`；Packet `271f00c6f5e255595b1f0fafec680c8705ec31dd5a27d2e516cc96195095d4b4`。
- 对象 4：`batch-review.json` → `objects` → `candidate-node::v6-t6-request-bound-raw`；Packet `700a9e4f4d8658f7bdf93580f8be3cba1ecc241708a3d5ae2f6335e17176cddc`。
- 对象 5：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:v6-t6-assembly-to-effective-request`；Packet `0bcf0934dbcfb28ea875df426a9f64dec40cd41abd0d069f59ea80026814edd7`。
- 对象 6：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:v6-t6-effective-request-to-routing`；Packet `76dc1dd3871f9cbbe85653095f473d5fa5c33a50b4944f4415eb19a877140b57`。
- 对象 7：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:v6-t6-request-bound-raw-to-qa`；Packet `44beee59385ebfb0d93e5f8247e66d821a295d0bcd73191a8a8b717ece370dc7`。
- 对象 8：`batch-review.json` → `objects` → `candidate-collaboration::candidate-collaboration:v6-t6-routing-to-request-bound-raw`；Packet `d6ce98bb215e75ad4f756375fd2afdd28e200495c43f95931dda736dd8ab26d5`。

