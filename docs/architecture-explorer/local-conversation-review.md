# Architecture Explorer 对话审核

Owner 日常在 Codex 对话审核。先预检并展示项目、固定批次、预定发布位置、编号、中文名称、通俗讲解、共用 Evidence 与默认完整 Packet 范围。完整 Claims、定位与绑定可按需展开。

- 「全部批准，直接发布」明确批准本轮展示的全部对象。
- 「1批准，2暂缓，直接发布」只记这两项。未提及对象保持 Pending。
- 理由由 Owner 自愿提供。未提供时，确认记录省略 `reason`。
- 仅当消息的对象、决定、范围或发布授权存在实质歧义，或预检发现材料变化时，才请 Owner 澄清。对明确提交直接执行一次，不再展示第二份决定清单。AI 建议及此前对话中的批准不得套用到新批次。

## Codex 操作约定

使用项目显式解释器 `$python`，从已准备好的项目环境运行。以下变量指向实际受审仓库和请求，生成的 JSON 位于项目输出目录。

```powershell
& $python -m booktrans.architecture_explorer.owner_review preview --repository $repository --request $request
& $python -m booktrans.architecture_explorer.local_release submit --repository $repository --request $request --request-sha256 $displayedDigest --decisions $decisions --node-definitions $nodeDefinitions --relationship-definitions $relationshipDefinitions --publish
```

先用既有 `prepare` 生成请求。展示 `preview` 的材料，并保留同次输出的 `request_sha256` 和 `objects` 编号对应关系。`preview --details` 可展开同一批次的完整审核材料。已提交批次直接读回原记录。

正式发布的 `--build-data` 使用 [V6 组合构建](v6-combined-build.md) 生成的 `standalone/explorer-data.json`。保留同一构建目录的 `provenance.json` 和索引所选的派生 State。程序自动绑定并核对这些材料，从已验真档案读取历史 Decision。复制的页面可以离线浏览。若正式发布材料缺失或错配，恢复原构建材料后用原确认继续发布。

仅在 Owner 明确决定并授权发布之后，按上面保存的编号对应关系写入逐对象决定 JSON，键使用稳定对象 ID，值例如 `{"result":"APPROVED"}`。可用结果为 `APPROVED`、`REJECTED`、`DEFERRED`，只录明确决定。批准默认完整 Packet 范围。将原展示摘要传给 `submit`，不要从待提交文件重新取摘要替代。使用同一请求与同一决定重试。遇到不同内容时停下处理差异。

`local_release submit` 使用原有 T1 接口落盘 `local-human-confirmation`，随后在同一次命令中重建 Packet、核对确认、导入、更新 State、构建和读回。定义参数使用准备请求时的文件。只有一个对象类型时，省略另一个定义参数。未提及对象保持 Pending。显式暂缓记入确认历史，沿用已有适用决定。历史审核继续通过原信任材料验真。

各 Worktree 共用主仓库 `output/architecture-explorer/local-release/<project_id>` 下的项目发布目录。提交将记录写入主仓库 `output/architecture-explorer/local-confirmations/<project_id>`，按项目、源码快照、受审 Packet 和导入发布绑定定位。辅助文案或请求所在子目录变化后仍复用同一确认位置，记录保留原始提交时的展示内容。提交仍须提供 Owner 实际看到的精确请求摘要。下游使用 `submit` 输出的确认路径或 `owner_review_confirmation_path(repository, request)`。已有确认可用原路径读取。

## 本机发布与恢复

`$repository` 指向受审快照的干净 Worktree。常规审核发布从该 Worktree 读取渲染资产、项目选择页和第二个项目的材料。公共发布目录保存版本及入口。

```powershell
& $python -m booktrans.architecture_explorer.local_release publish --repository $repository --request $request --node-definitions $nodeDefinitions --relationship-definitions $relationshipDefinitions
```

`publish` 直接消费既有确认记录。发生技术故障时重跑原命令，保留原确认和 Decision ID。报告记录有效版本、导入目录、两份页面的产物哈希，以及从实际页面读回的决定、范围与 Evidence。有需要时可用 `owner_review read` 审计确认内容。

#130 先从选定的干净 Worktree 和 V6 构建准备一份完整候选。准备阶段读取当前发布和原审核归档，生成独立站、bundle 及发布清单。用输出目录下的相对路径保存并验收该候选。

```powershell
& $python -m booktrans.architecture_explorer.local_release prepare-refresh --repository $repository --build-data $buildData --output $candidate
```

提交验收时一并给出清单中的正式目标和 `version`。取得 Owner 对这个目标及版本的一次明确发布授权后，通过已有 `submit` 入口记录本地确认并立即发布。候选版本标识产物，本地确认记录授权范围。程序校验清单、前序发布和全部站点文件，直接安装这份完整候选。

```powershell
& $python -m booktrans.architecture_explorer.local_release submit --repository $repository --candidate $candidate --candidate-version $authorizedVersion --publish
```

恢复同一授权的发布时，`publish` 读取既有确认。若切换后读回失败，错误信息会给出读回阶段和实际有效版本。使用同一候选和版本重试。

```powershell
& $python -m booktrans.architecture_explorer.local_release publish --repository $repository --candidate $candidate --candidate-version $authorizedVersion
```

准备阶段核对原确认和已导入档案，重新评估当前适用性。对于 [P0 逐项审计](../../architecture-explorer/reviews/p0-relationship-continuity.json) 中已证明的旧快照误判，程序只在原发布、State、Decision、来源都与审计记录逐项匹配，且目标材料通过 Relationship Continuity 时纠正。发布清单记录来源版本、审计摘要和实际纠正对象。原确认继续作为原审核的凭据。回退使用下文的同一命令。

独立站入口为 `output/architecture-explorer/local-release/translate/standalone/index.html`。默认 bundle 入口为同一发布目录下的 `bundle/index.html`。两者读取同一个原子替换的 `active.js`。候选产物校验通过后才切换。打开的页面保留其完整版本。重新打开固定入口即可读取当前版本。

需要受控回退时，用 `local_release rollback --repository $repository` 切回上一完整版本。回退保留确认、原子导入、Decision 和页面历史。已回退的较新任务及其之前的迟到任务不会借重试重新切换版本。
