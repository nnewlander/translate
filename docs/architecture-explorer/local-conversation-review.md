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
& $python -m booktrans.architecture_explorer.owner_review submit --repository $repository --request $request --request-sha256 $displayedDigest --decisions $decisions --publish
```

先用既有 `prepare` 生成请求。展示 `preview` 的材料，并保留同次输出的 `request_sha256` 和 `objects` 编号对应关系。`preview --details` 可展开同一批次的完整审核材料。已提交批次直接读回原记录。

仅在 Owner 明确决定并授权发布之后，按上面保存的编号对应关系写入逐对象决定 JSON，键使用稳定对象 ID，值例如 `{"result":"APPROVED"}`。可用结果为 `APPROVED`、`REJECTED`、`DEFERRED`，只录明确决定。批准默认完整 Packet 范围。将原展示摘要传给 `submit`，不要从待提交文件重新取摘要替代。使用同一请求与同一决定重试。遇到不同内容时停下处理差异。

T1 落盘现有 `local-human-confirmation` 记录。T2 使用 `read_owner_review_confirmation(path, expected_request)` 或 CLI `read` 读回，按独立重建的预期请求核验。对象缺席表示 Pending，理由可缺席。原有记录与历史信任规则保持兼容。

各 Worktree 共用主仓库 `output/architecture-explorer/local-release/<project_id>` 下的项目发布目录。提交将记录写入主仓库 `output/architecture-explorer/local-confirmations/<project_id>`，按项目、源码快照、受审 Packet 和导入发布绑定定位。辅助文案或请求所在子目录变化后仍复用同一确认位置，记录保留原始提交时的展示内容。提交仍须提供 Owner 实际看到的精确请求摘要。下游使用 `submit` 输出的确认路径或 `owner_review_confirmation_path(repository, request)`。已有确认可用原路径读取。
