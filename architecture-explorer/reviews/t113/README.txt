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
