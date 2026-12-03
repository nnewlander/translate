Issue #113 的两项真实审核资产

published/ 是同一批正式原子导入的原件。独立站与 bundle 的 Translate
共同消费该目录；构建过程没有各自的导入步骤。definitions/ 包含两项
已审节点的 Definition。evidence/ 保存两次确认、发布计划、Receipt、
Anchor 候选、试读和构建材料。已有 #84 审核资产继续从其原本入口加载。

审核源码为 9f029d918e462222ac6e2ee95fe616b31eaf5f0b 的干净检出。
build-snapshot.json 是 reviewed CLI 继承的输入快照。节点审核所绑定的
实时源码快照由 CLI 对 --repository 指向的干净检出扫描得到，以 Packet
为准。交付运行版本可从单独工作树运行，渲染资产由该工作树提供。

宿主必须通过现有安装流程保有经独立授权的安装摘要
e9fdb2df7948e1fa56f6f804eafc15ab46857e3fa2ee0b4707d788e031a8a20a。
归档供消费和取证，宿主授权仍由原有信任配置和宿主安装文件验证。

批准仅覆盖两项各自 Packet 的静态解释。保留未知事项和既有源码归属，
其余未审核对象继续 Pending。

逐项 Claims 与 Evidence 见 evidence/checklist.md。packet-bindings.json
保存发布前的指纹核对，其中 Pending 是当时的状态。试读记录中的绝对
路径记录原取证环境；交付时可从干净受审检出按 evidence/checklist.md
里的相对源码路径和行号复核。

双入口交付验证使用原 reviewed CLI 的 build 和 booktrans.architecture_explorer.v5
的 bundle 子命令。两者均传入 --review-batch-directory 指向本目录的 published/。
节点 Definitions 由本目录和 reviews/t84 的 node-definitions.json 合并；
关系沿用 reviews/t84 的 relationship-definitions.json。历史 #84 使用其
原 Decision 和 Receipt，再对受审快照刷新 State；旧 supervisor-worker
逐对象 Decision、Receipt 及 State 沿用 reviewed CLI 的原有输入。
本地交接中的 output/v6e/reproduction.json 保存历史输入的生成命令，
output/v6e/delivery/build-commands.json 保存本次完整双入口命令。
