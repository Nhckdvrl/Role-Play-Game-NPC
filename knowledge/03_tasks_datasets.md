# 03 任务、数据集与基准

逐项细节、规模冲突、许可与可用性：
- 完整注释在 `raw/R2_eval_data_bibliography.md`；
- 资源核对在 [docs/RESOURCE_ATLAS.md](../docs/RESOURCE_ATLAS.md)；
- 我们自建数据的构造与划分在 `projects/role-decision-mechanisms/DATA.md`。

阅读深度：M = 方法与实验部分，T = 主要正文，B = 摘要或简介。下表只列选题与实验设计时最常用的。

## 1. 知识边界、视角与决策（与我们的主线最相关）

| 数据 / 基准 | 规模与结构 | 测什么 | 已知问题 |
|---|---|---|---|
| Curse of Knowledge 2610.17327 | 480 个场景，每个都有只在隐藏事实上不同的孪生版本；4 种获知渠道；JSON 世界状态；状态探针；二选一搜索 | 上下文访问越界；有内容 × 访问的 2×2（表 21） | 两种指标分开报告，没有合成选择性分数 |
| KNP（Yang 等，2601.12410） | 494 个人工验证的短故事，每个含一句角色不可能知道的话 | 自然叙事中的访问推断 | 只有约 3% 带自然访问标记；没有"角色确实知道"的孪生；人类基线只来自 2 人 × 50 题。我们按每隔三个取一划出 KNP-dev（165 个），其余 329 个为 KNP-test（方法阶段未用） |
| CHARM 2609.01352 | 40 个角色 × 5 个文化区域；680 道边界意识题，1,332 道边界遵守五选一 | 参数知识越界：识别 vs 遵守 | 要先确认模型确实知道答案 |
| TimeChara | 4 部小说、14 个角色、10,895 个样例 | 时间点知识边界 | 主实验均衡抽 600 例 |
| ReverieMem / KBF-QA 2606.25632 | 8 本小说，4,386 道题（可答 2,442 / 应拒答 1,944） | 知识边界与拒答 | 代码与数据入口未找到 |
| SimpleToM 2410.13648 | 约 1,147 个两句话故事 × 3 类问题 | 显式 vs 应用 ToM | — |
| T4D 2310.03051 | ToMi 改成"如果你在场会怎么做" | 第一人称行动 vs 知道 | GPT-4 50%，人类 90% |
| ToMi、BigToM、OpenToM、FANToM、HiToM、ExploreToM、ToMBench | 经典 ToM 基准 | 信念追踪 | "不知道"几乎都做成过时信念；最高 99% 可靠虚假线索答对（From Shortcuts to Reasoning） |
| RoleCDE 2606.01552 | 7,957 个角色—情境组合，23,871 个两选项困境（以 PDF 为准，Anthology 摘要写约 240K，有误） | 角色价值 vs 模型价值 | "价值脱钩"主要来自人设自相矛盾 [我们，选题阶段] |
| ANIMASK 2609.16667 | 40 部书或剧本冻结为故事世界，6 个前沿模型重演 | 有后果的抉择；模型先验 vs 人设 | — |
| HEART-Bench 2605.30058 | 11 个角色 × 1,000 条自传记忆，673 道四选一 | 经历 → 决策 | 干扰项是其他角色经裁定的回答；我们用作经历低用的外部评测 |
| LifeChoice 2404.12138 | 小说人物关键决策，四选一 | 人物决策 | 无故事基线已有 54–66%，对干预不敏感 [我们] |
| CausalToM（Lookbacks 2505.14685） | 模板化两角色故事反事实对 | 机制研究用的交换干预 | 数据未找到，可重新实现 |

## 2. 综合角色基准与评分器

| 基准 | 规模 | 要点 |
|---|---|---|
| CharacterBench / CharacterJudge（AAAI 2025） | 3,956 个角色，22,859 个中英样本，11 维 | 学习得到的评价器；RAR、Character-R1、CRPO 的共同参照 |
| CoSER / GCA（ICML 2025） | 771 本书、17,966 个角色；GCA 200 个场景，最多 20 轮 | 官方要求指定版本的 gpt-4o 作评委才能对照论文分数 |
| CharacterEval / CharacterRM（ACL 2024） | 中文，77 个角色，1,785 段对话 | 样本数论文与 README 不一致 |
| RAIDEN（COLING 2025） | 135 个中文角色，11 维 | 105 个训练角色私有 |
| PersonaGym（EMNLP 2025 Findings） | 200 个 persona，约 10K 题 | "dynamic"指题目生成，不是长期闭环 |
| RoleLLM / RoleBench（ACL 2024 Findings） | 100 个角色，168K 样本 | 区分指令泛化与角色泛化 |
| SocialBench、FURINA、DMT-RoleBench、RMTBench、PersonaArena | 群体 / 闭环 / 用户目的 / 多评审 | DMT-RoleBench 是真正的闭环；RMTBench 介于静态与闭环之间 |
| Anonymous RolePlayBench（SIGDIAL 2026） | 匿名化知名人物 | 分数显著下降：基准部分在测"认出人物" |

## 3. 交互、玩家与游戏环境

MCPDial（Minecraft，函数调用没有世界状态回执）、Sony CPDC 2025（动作函数没有执行返回）、CharacterBox（narrator 生成状态，不是物理引擎）、PALATE（真人对齐的用户模拟）、SOTOPIA-TOM（带私信权限的多方互动）、GRAIL（Avalon）、Quest of Aivengarde（真人玩家试验，与 CoG 2025 前序试验不独立）。

**共同局限**：多数"行动"没有可检查的执行结果。

## 4. 我们自建的数据与测试集（详见 `projects/role-decision-mechanisms/DATA.md`）

| 数据 | 用途 | 状态 |
|---|---|---|
| 受控双角色诊断集：matrix2（词汇平衡 / 先验信念）、matrix3r（语义规则）；场景族划分 dev / test1 | 访问是否约束决策 | test1 已用于 Freeze 1（只用于底座） |
| 认知移植 / 旁观者对照（transplant2） | 认知状态描述 vs 访问描述；角色绑定 | test1 已用于 Freeze 1 |
| 多视角叙事 MV（512 个 Sonnet 写的故事，2,493 个两审一致的探针，按生成批次划分 train / dev / test；翻转对 train 1,405 / dev 269 / test 291） | 自然叙事中的访问选择性；训练 | test 已用于 Freeze 1（只用于底座）；训练检查点未在其上评测 |
| 事件轨迹生成器 worldgen（多步移动、转告、隔窗看到；场景 0–2 dev，3–5 test） | 多步轨迹评测；训练数据 | 测试场景已用于观察训练，不再算正式测试集 |
| 60 条留出轨迹的 Sonnet 手写自然改写 + 模板式释义 | 迁移诊断（diag–diag6） | 开发数据 |
| Freeze 2 留出集 diag7（60 条新轨迹 × 4 类从未用过的包装 × 3 类问题；42 条新手写改写） | 训练方法的一次性测试 | 已生成、已算哈希，未运行 |

## 5. 测量注意事项

- 打分方式会改变数字：SimpleToM 生成式（88.1 / 38.5）与选项对数似然（99.4 / 28.9）。
- 二选一与是非题的水平不同；心理状态动词（"thinks"）本身会改变答案（2606.28524；我们的 E7、E7b）。
- 内容孪生包含上下文夹带（见过的 token 会被抬高），访问孪生可以抵消。
- 评委问题见 `methods-playbook.md` 第 1 节与 D4。
