# BidSight · Bittensor 采购预测子网

**飞天羊　/　Proof of Intelligence AI Ideathon　/　Build a Subnet**

[在线体验](https://yiyuezhixia-oss.github.io/BidSight/) · [买家市场](https://yiyuezhixia-oss.github.io/BidSight/#market) · [合同核验](https://yiyuezhixia-oss.github.io/BidSight/#evidence) · [公开报告](https://yiyuezhixia-oss.github.io/BidSight/#report/BS-1005)

GitHub Pages 首次加载约 18 MB。加载时可先浏览样例。在线版通过 Pyodide 在浏览器中运行同一份 Python 评分和核验代码，状态保存在当前标签页，仅用于演示。跨用户购买、后端密钥隔离、DeepSeek、实时数据刷新及 Finney 只读接口请使用下方本机完整版。

在线版运行时基于 [Pyodide 0.27.7](https://github.com/pyodide/pyodide/tree/0.27.7)，包版本及校验值见 docs/runtime/pyodide-lock.json。修改源码后执行 `python pages/build.py` 及 `python pages/preview.py` 更新 docs 目录。

出口工厂在中标公告发布后决定向哪家企业、针对哪种需求物报价。矿工预判中标企业与海运进口量，验证者根据延迟到达的提单评分。开放竞争让买家能按可复算的往绩比较供应商。

## 本机启动

Windows 双击 Start.cmd。也可在本目录使用 Python 3.11+ 执行以下命令。

```
python -m pip install -r requirements.txt
python server.py
```

访问 http://127.0.0.1:8176/ 。API 文档见 /docs。DeepSeek 从后端环境变量 DEEPSEEK_API_KEY 读取，未配置时可以手工预测与复算。AI 调用发送演示清单或演示提单，按 API 提供方计费。首次访问会创建演示 UID，首个会话管理预置任务。其他会话可自行发布任务并推进自己的时钟。浏览器个人资料之间用独立 Cookie 区分，普通标签页共享身份。

## 3 分钟路演

1. 首页进入买家市场，筛选需要的品类。比较矿工历史成绩，使用演示积分按条购买。我的采购保留明细和核验后的报告。
2. 矿工预测 → 发布演示任务 → 选模板 → DeepSeek 辅助预测。可编辑预计中标需求方、需求物、进口档位、置信度。提交后查看签名回执。
3. 验证中心 → 公布中标方。买家只能购买其他矿工的预测。用另一个浏览器会话可购买刚才提交的内容。
4. 在验证中心推进到第 45 天。查看各矿工的企业判定、提单、逐项得分、快照差异与签名，运行复算或 DeepSeek 复核，查看公开成绩和权重。
5. 中标数据 → 查询官方记录 → 打开原合同或核对提单。在验证中心可只读查询 Finney 主网区块。

## 机制与架构

```mermaid
flowchart LR
  BOQ[招标清单] --> M[矿工预测]
  M --> S[签名及加密存证]
  S --> A[中标公告]
  A --> B[买家按条解锁]
  B --> F[矿工收入与储备]
  A --> V[提单核验]
  V --> C[质押加权选择规范快照]
  C --> W[公开成绩与拟提交权重]
  W --> B
```

- 贡献者按 6 位 HS 编码选取不同品类。48 小时内且中标前一次提交，至少 3 项且覆盖半数，最多 10 项，256 KB 上限。档位为 0、1–2、3–9、10+ TEU。置信度步长 5 个百分点。密封阶段公开带随机盐的哈希及签名。
- 验证者按提单号去重，40 尺柜折算为 2 TEU。对照企业、HS、到港时间和品类柜量上限，节点按演示质押 40/35/25 选择规范快照。低于 50% 或最高权重并列时挂起重采。用户触发复算重新生成样本并核对哈希。失配的节点采用规范快照复算。签名不符时拒绝评分。
- 企业命中单独展示。进口量项得分为顺位衰减 × (1 + 历史归一化熵) × 合同规模 × (2py − p²)，p 是置信度，y 是是否命中。高置信误判扣分。五项中最难的一项进入高难度分。指标包括 Top-5 命中率、Brier 误差、累计得分。
- 每次读取按当前已结算记录计算精度分和高难度分，分别除以成熟任务数平方根并截负。在途信用封顶为平均在途数三倍。三层各自归一后按 70% / 20% / 10% 合成，空层按其余层比例重分。/api/weights 提供 UID 和权重向量。未向链上提交。
- 在售期仅买家本人可读取已购明细。满期公开每份历史预测及成绩，无论是否售出。订单不公开。演示定价按历史命中率达到 60% 收 20 积分，否则 10 积分，70% 为矿工线索收入，30% 记作储备。无现金支付或链上回购。

## 数据与限制

中标数据页有 4 组真实合同快照和相应的授标详情。点击「刷新官方记录」重新请求搜索接口，失败时保留带时间的快照。运行 `python contracts.py` 可补采快照中缺少的详情。两种接口均来自 USAspending，不能独立证明进口。选择「对比验证」，填预判企业、需求物、进口档位，核实授标日并粘贴 CSV。没有海运证据会返回证据不足；同号冲突暂停判断。该工具供事后对照，输入的预测没有事前签名，不参与矿工计分。

点击「运行 7 项验证测试」可在现场复现匹配、重复、错企业、错品类、超时、同号冲突和缺少记录。运行 `python -m unittest -v` 检查所有自动化用例。验证中心的区块来自 Bittensor Finney 主网，只读，与本地积分及权重分开。

- 正式演示库 demo.sqlite 和 demo.key 留在本机，勿公开。数据库由单机后端管理，密钥与存储同机。仅绑定环回地址。三个本地验证身份共用进程，非独立运营方。演示 UID、授标时点、企业、example.com 邮箱、提单、质押及积分均为样本。只有任务发布者可推进演示时钟。
- 真实合同由 USAspending API 按 GSA、关键词和 2025 年交易期间查询，显示合同开始日。实际授标日另行核实。支持单票单品类授权 CSV 逐项比对，字段为 bill,importer,hs,arrival,units20,units40。企业名含逗号须用双引号。只比对输入，无法证明提单真实性和项目归属。真实合同不参与演示评分。未自动连接海关数据库，未查到记录不会推定为零进口。
- 试点顺序为授权历史数据回测、真实合同与提单匹配、独立验证节点测试网、付费试点。生产部署仍需身份及权限管理、独立密钥托管、主体关联图谱、数据授权、反串谋审计和实际链上共识。
- 运行 python test_flow.py 检查不同身份隔离、幂等购买、提交约束、共识与复算。下载已结算报告中的公开验证包，运行 python verify.py 文件名.json 验证内部一致性。验证包附带的公钥需与事先信任的公钥比对才能证明身份来源。

[参赛指南](https://glory-kangaroo-33f.notion.site/Proof-of-Intelligence-AI-Ideathon-435128052f9380f29708f704374ce675) · [Bittensor 文档](https://www.bittensor.com/docs) · [USAspending API](https://api.usaspending.gov/docs/endpoints) · [Natural Earth 地图](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/)

