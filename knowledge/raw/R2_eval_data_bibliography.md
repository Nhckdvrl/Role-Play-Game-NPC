> **原始稿说明（2026-11-29）**：本文件由子 agent 按旧的"主题目录"结构从已有笔记重组，写到一半时因成本叫停。文中指向 `bibliography.md`、`../0N-...` 的链接已失效：逐篇书目没有写成，其他主题见知识库 01–07。相对链接 `../../projects/...` 改为从仓库根目录算起的 `projects/...`。深度标记沿用原笔记，未逐条重核。

# 评测、基准与数据：逐篇注释书目

**阅读深度标记**沿用 [docs/LITERATURE.md](../../../docs/LITERATURE.md)：M=主文阅读，关键附录按需核对；T=定点核读方法或实验；B=只看摘要、元数据或资源文件。三者都不表示独立复现过。**资源状态**沿用 [docs/RESOURCE_ATLAS.md](../../../docs/RESOURCE_ATLAS.md)（核验快照 2026-10-30）："实查"表示看到了实际文件，但没有运行；"待核"表示作者声明的资产尚未核实。RP 编号与这两个文件一致，可以直接检索。

本主题收录所有在评测与数据笔记中出现的资源。主要属于其他主题的条目只给出数据规模、评测协议和发布状态，并在"对我们"一栏注明主归属：01 角色扮演与 NPC、03 知识边界与心智理论、04 机制、05 训练与控制。

## 1. 综合角色基准与评分器（身份、知识、风格、人格）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [InCharacter](https://aclanthology.org/2024.acl-long.102/)（RP-072） | ACL 2024 Main · M | 32 个角色，把 14 类量表改成开放式心理访谈；以读者或专家给的人物标签作参照，对比直接自陈、开放访谈、经验回忆三种方式。量表吻合不等于临床人格真值，也不等于情境中的行为真实性。代码、问卷和标签已实查，MIT。 | 典型的身份类测量，不测角色在决策上的后果。 |
| [CharacterEval / CharacterRM](https://aclanthology.org/2024.acl-long.638/)（RP-073） | ACL 2024 Main · M | 中文，77 个角色，1,785 段对话，4 类 13 项指标。**样本数存在冲突**：论文写 11,376 个评价样例，当前 README 写 23,020，统计单位或版本不同。按 example 切分，同一对话可能同时落在训练集和测试集。CharacterRM 各子维度与人类的相关性不均，也没有证据表明它消除了长度偏差。正式 venue 是 ACL，不是 EMNLP。 | 用之前必须固定版本，统计时以对话而不是句子为单位。 |
| [RAIDEN / RPCAJudger](https://aclanthology.org/2025.coling-main.735/)（RP-077） | COLING 2025 Main · M | 135 个中文角色、1,350 段对话、40,518 条发言、20,830 个评价轮，覆盖 11 维，用固定历史做 pairwise 评价。**其中 105 个训练角色私有，只有 30 个测试角色公开**。成对分数依赖对手集合，不是绝对标尺；情感维度可能对冷漠或克制的人物存在规范偏好。代码 MIT，数据 CC BY-NC 4.0。 | 好处是把能力对应到具体轮次；缺点是不测自生成的历史。 |
| [CharacterBench / CharacterJudge](https://ojs.aaai.org/index.php/AAAI/article/view/34806)（RP-087） | AAAI 2025 · T | 3,956 个角色、22,859 个中英样本，6 组 11 维。CharacterJudge 是学习得到的评价器，不是行为硬规则。RAR、Character-R1、CRPO 都以它为共同参照。代码和评分脚本已实查，没有跑完整个评分链路。 | 领域内最常用的统一参照，但它的综合分不是心理真值。 |
| [PersonaGym](https://aclanthology.org/2025.findings-emnlp.368/)（RP-076） | EMNLP 2025 Findings · M | 200 个 persona × 5 类任务 × 10 题，约 10K 题，环境池有 150 个场景。题目动态生成，由 GPT-4o 和 Llama-3-70B 评审。这里的"dynamic"指问题是生成的，不是长期闭环；全量协议和 Light 协议的分数不能混用。 | 它在决策层面组织任务，但"行动理由"一项只是事后解释。 |
| [FURINA](https://arxiv.org/abs/2510.06800)（RP-078） | arXiv，核读 v3（2026-04）· M；ICLR 2026 的正式记录未核实 | 20 个目标角色，另有 1,471 个其他角色、1,459 段群聊、7,181 条测试发言，场景池来自 180 本书。任务是在固定群聊历史下写下一句。参考模型与评审模型之间存在关联。 | 熟悉角色的优势取决于人设信息量，这一点可以对照匿名化研究。 |
| [DMT-RoleBench](https://ojs.aaai.org/index.php/AAAI/article/view/34768)（RP-079） | AAAI 2025 · M | 996 个中文种子，访谈者根据被测模型上一轮的实际回答生成下一问，是真正的闭环。14 维指标由 DMT-RM 打分，多数维度定义为"截至该轮从未出错"，因此即使每轮成功率恒为 p，前缀全对的比例也会按 p^t 下降。官方仓库只有 LICENSE 和 Coming soon。 | 读长度曲线时必须先排除这种由定义带来的累积。 |
| [Anonymous RolePlayBench](https://aclanthology.org/2026.sigdial-1.15/)（RP-089；[arXiv 2603.03915](https://arxiv.org/abs/2603.03915)） | SIGDIAL 2026 · T | 把知名人物的名字匿名化后，CharacterEval、RoleAgentBench 上的分数显著下降，说明这些基准部分在测"认出人物、调出记忆"。加入人格信息（MBTI/BFI，甚至模型自己生成的）能稳定提分。但删名字也删掉了合法的语境线索，不能把下降全部算作作弊。代码已实查，依赖外部 BaichuanCharRM 和 GPT/Gemini API。 | 说明预训练记忆的污染需要作为单独条件来控制。 |
| [RoleLLM / RoleBench](https://aclanthology.org/2024.findings-acl.878/)（RP-009） | ACL 2024 Findings · M | 100 个角色（95 英、5 中）、168,093 个样本、23,463 条独立指令，区分指令泛化与角色泛化。数据 JSONL 已实查，论文 checkpoint 未确认。正式 venue 是 ACL Findings，不是 ICLR。 | 与 DMT-RoleBench、RoleMRC 是不同的资源。主归属 01。 |
| [SocialBench](https://aclanthology.org/2024.findings-acl.125/)（RP-097） | ACL 2024 Findings · M | 约 500 个中英角色，在个体和群体语境下测知识、风格、情绪、记忆和社交理解。大量任务是给定上下文后的选择或回忆题。数据与代码已实查。 | 不足以支持"自由群聊必然同化人格"这一结论。 |
| [EmoCharacter](https://aclanthology.org/2025.naacl-long.316/)（RP-031） | NAACL 2025 Main · T | 单轮和多轮的角色化情绪反应，6 项 fidelity 指标。专属 benchmark 的文件尚未核实。 | 情绪保真是独立的一维。主归属 01。 |

## 2. 交互协议、用户模拟与玩家研究

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [CoSER / GCA](https://proceedings.mlr.press/v267/wang25dk.html)（RP-013） | ICML 2025 · M | 771 本书、17,966 个角色、29,798 段对话。GCA 测试有 200 个场景，最多 20 轮。官方仓库要求以指定版本的 gpt-4o（atlas 记作 gpt-4o-24-08-06）作为 judge，才能与论文分数直接对照；换成本地 judge 就是一套新协议。HER 等后续工作改了评审协议，比如让 judge 能看到角色的内心想法。代码、数据和 8B/70B 权重都已实查。 | 在 persona-consistency 项目中，我们用 Qwen3-32B 当 judge 跑 GCA，后来作废（见 §8）。 |
| [RMTBench](https://aclanthology.org/2025.findings-emnlp.730/)（RP-081） | EMNLP 2025 Findings · M | 80 个角色、8,156 条中英用户话语，从用户的目的出发设计。用户话语预先写定，前几轮的回复由 NPC 自己生成，介于静态续写和双向闭环之间。访问需同意条款；README 写的是非商业限制，标签却是 Apache-2.0，**许可存在冲突**。 | 属于协议分档中的 B2 档。 |
| [PersonaArena](https://aclanthology.org/2026.findings-acl.471/)（RP-086） | ACL 2026 Findings · T | 约 1,000 个 persona，做情境模拟，用多个评审讨论打分。多 agent 在这里是评价方法，不是研究 NPC 之间的合作。支持 Ollama、vLLM、SGLang 等自托管端点。Microsoft 仓库已实查。 | 多个模型评审可能有共同的偏好。 |
| [PALATE](https://arxiv.org/abs/2607.27816)（RP-091） | arXiv 2026 · T | 116 段真人会话标注，5 个用户模拟 LoRA，约 1,600 条轨迹，强调模拟用户要与真人行为对齐。代码、数据和 LoRA 都已实查，数据 CC BY-NC。完整的 1,600 条主实验轨迹不随资源发布。 | 模拟用户仍是真人分布的代理。 |
| [CharacterBox](https://aclanthology.org/2025.naacl-long.323/)（RP-088） | NAACL 2025 Main · T | 角色 agent 在文本世界中给出对白和行为，由 narrator 生成后续状态，再用 CharacterNR/CharacterRM 评价轨迹。narrator 生成的状态不等于物理引擎的独立执行结果。仓库已实查，API 和 checkpoint 没有全部复现。 | 文本世界中的行动评测，但真值仍来自模型。 |
| [MCPDial](https://arxiv.org/abs/2410.21627)（RP-082） | arXiv 2024 · T | Minecraft 中玩家与 NPC 的双侧 persona 长对话，中间穿插函数调用。训练和测试 JSON 已实查。函数调用没有世界状态回执。 | 是接口数据，不能当作可执行环境。 |
| [Fake Player / Distill Bench](https://openreview.net/pdf/2e26df077644bbbe3df13f485ea6433e09764b7b.pdf)（RP-083） | 匿名 ICLR 2026 投稿稿 · B | 用内心独白、意图栈和打字行为模拟玩家输入，用 Distill Bench 比较训练数据。没有经过真人分布验证，资源也未确认。 | 提出了"玩家输入分布"这一问题。 |
| [Quest of Aivengarde](https://portal.findresearcher.sdu.dk/en/publications/quest-of-aivengarde-comparative-study-of-player-experience-across/)（RP-084） | FDG 2026 · B | 在一款 RPG 中比较静态、改写、混合和完全生成四种 NPC 对白，用 64 人的日志和问卷评估。只读了摘要。 | 玩家体验与人物忠实是不同的证据。 |
| [Open-Ended NPC Dialogue Favors Casual Players](https://ieeexplore.ieee.org/abstract/document/11114150)（ADJ-COG25） | IEEE CoG 2025 · 未注明 | 是 RP-084 的前序试验，样本和设计有延续，**与 RP-084 不能算作两组独立的真人实验**。 | 统计独立性的反例。 |
| [Deflanderization](https://arxiv.org/html/2510.13586)（RP-085） | 2025 预印本，CPDC 参赛报告 · M | 用简短、不夸张的 RPG NPC 提示，与 zero/few-shot、CoT、函数调用处理和 Qwen3-14B LoRA-SFT 组合比较。比赛分数的改善不能全部归于这个提示。 | 不能据此推出"RL 必然导致脸谱化"。 |
| [Sony CPDC 2025](https://www.aicrowd.com/challenges/commonsense-persona-grounded-dialogue-challenge-2025/problems/task-oriented-dialogue-task-1)（ENV-01） | 官方挑战 · 资源实查 | NPC 在世界观、人设和函数定义之下生成台词和函数调用。动作函数没有执行返回，评分看调用、参数和回复质量。starter kit 已实查，官方测试集保密。 | 公开训练数据上的指标不能写成官方隐藏集的分数。 |

## 3. 知识边界、决策与心智类数据集（内容主归属 03）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [The Curse of Knowledge in Role-Playing LMs](https://arxiv.org/abs/2610.17327)（RP-020） | arXiv 2026-10 · M；02_datasets 精读 | 480 个场景，每个都有只在隐藏事实上不同的孪生版本，覆盖 4 种获知渠道，用 JSON 世界状态，含翻译与状态探针，以及二选一的搜索任务。作者公开了 prompt 和评分器。匿名 4open 仓库返回 401，没有 LICENSE，只能用于复现，不能再分发。对格式敏感，开源模型泄漏很多。 | **最适合做修补实验的数据**：孪生对就是只差一个事实的干净/污染对。 |
| [TimeChara](https://aclanthology.org/2024.findings-acl.197/)（RP-018） | ACL 2024 Findings · M | 4 部小说、14 个角色、219 个角色时间点、10,895 个样例，主实验均衡抽样 600 例，覆盖 future、past-absence、past-presence、past-only 四类。代码与数据已实查，代码 MIT，小说来源另有条件。 | 时间维度的知识边界。 |
| [REVERIEMEM / KBF-QA](https://arxiv.org/abs/2606.25632)（RP-019） | arXiv 2026-06 · M | 8 本小说，4,386 道知识边界选择题，其中 2,442 道可答、1,944 道应拒答。可答与拒答分别计分。代码和数据入口都没有找到，状态为待核。 | 可答与拒答分开计分的做法值得借鉴。 |
| [CHARM](https://aclanthology.org/2026.findings-emnlp.460/)（RP-022；[arXiv 2609.01352](https://arxiv.org/abs/2609.01352)） | EMNLP 2026 Findings · LITERATURE 记为 B；02_datasets 精读 | 40 个角色 × 5 个文化区域，680 道边界意识是非题，1,332 道边界遵守五选一题（含"无法回答"选项），736 道知识核验题，经母语审核。遵守差距很大：GPT-4o 72%，Qwen3-8B 25%；78–100% 属于"参数知识覆盖"。atlas（10-30）记 GitHub 为待核，02_datasets（11-11）查到 sunkyoung19/CHARM 返回 200。 | 同一题目上同时有知道（K）和遵守（E）两种读出，但 E 是弃答，与拒答偏好纠缠在一起。与 RP-038 的 ChARM 无关。 |
| [APC / Global Faithfulness](https://proceedings.neurips.cc/paper_files/paper/2024/hash/309cadc33589efca4018a490c07db263-Abstract-Conference.html)（RP-017） | NeurIPS 2024 Main · M | 3 个原创角色和 6 个已知角色，约 8.4K 条相关性数据和 18.9K 条 NLI 训练数据，逐条做软约束打分。公开默认的 `12character` 判别器与论文中用三个角色训练的评价器不同。 | persona-consistency 项目用了 APC（DeBERTa NLI），它是那里唯一不依赖 LLM judge 的可靠读数之一。 |
| [RoleCDE](https://aclanthology.org/2026.findings-acl.106/)（RP-080；[arXiv 2606.01552](https://arxiv.org/abs/2606.01552)） | ACL 2026 Findings · M；02_datasets 精读 | 正式 PDF 为 7,957 个 role–scenario 组合、23,871 个三难度两选项困境；**Anthology 摘要写约 240K，与 PDF 不符，以 PDF 为准**。公开子集有 986 个 persona 和 2,958 道二选一。1,000 条人工样例只说明类别分布与模型接近，不说明逐题一致。DBR 不是越高越好。 | 我们第 14–15 轮发现，所谓"解耦"主要来自自相矛盾的人设（正面生平配反社会价值）。之后弃用，DATA.md 记为"已不在磁盘"。 |
| [When Roleplaying, Do Models Believe What They Say?](https://arxiv.org/abs/2606.11502)（RP-032，Sturgeon et al.） | arXiv 2026 · T；02_datasets 精读 | 15 个 persona，每类 120 条陈述（时代所信、时代谬误、时代真相、时代不信、现代……），另有 wolf-facts、SFT 数据和 activation probe。陈述由 Claude 生成，未经历史学者核对。代码与 HF 数据可访问。 | 可以用于探针，但不是决策任务；把信念转换成"正确行动"是主观的一步。 |
| [HEART-Bench](https://arxiv.org/abs/2605.30058) | 预印本 2026 · 02_datasets 精读；DATA.md 用作外部评测 | 11 个由 Claude 生成、锚定 Big Five 的角色，每个有 1,000 条自传记忆（每角色约 1.4M token），64 个 DIAMONDS 场景，构成 673 道四选一题，干扰项是其他角色经裁定的回答。不给记忆时约为随机水平（25%），最好模型 64.9%，人类 80.8%。CC-BY-NC-4.0。 | 我们 E1 及 E20、E31、E33、E38–E40 的外部数据，结果显示记忆几乎不进入决策。 |
| [LIFECHOICE](https://arxiv.org/abs/2404.12138)（Xu et al.） | 2024/2025 · 02_datasets 精读；DATA.md 用作一次性评测 | 小说人物的关键决策，四选一，需要前文。**规模存在冲突**：02_datasets 记 388 部小说中 1,462 个角色的决策点，DATA.md 记公开部分 1,566 个决策点。标签是作者在原著中的选择；故事摘要由书评网站专家撰写；热门书存在记忆污染。 | 用无故事基线估计污染。在这一终端任务上，我们的干预都没有提高整体准确率。 |
| [RoleMRC](https://aclanthology.org/2025.findings-acl.1082/)（RP-021；[arXiv 2502.11387](https://arxiv.org/abs/2502.11387)） | ACL 2025 Findings · M；02_datasets 精读 | 10,200 个 profile、37,900 条训练指令、约 1,400 个测试样例，由 GPT-4o 合成，结合角色扮演、阅读理解和嵌套指令，用 judge 评估。 | 测的是指令优先级，不是角色决策，第一阶段跳过。 |
| [Are LLMs Smarter Than Chimpanzees?（KNP）](https://arxiv.org/abs/2601.12410) | 预印本 2026（Yang 等）· 未注明 | 494 个人工验证的短故事，每个故事有一句角色不可能知道的话。只有约 3% 的这类句子带"暗中""趁……不在"之类的自然标记，大多数访问信息是隐含的。 | E6–E37 自然叙事泄漏实验的主数据，也是 Freeze 2 中 M3 的 KNP-test 来源。 |
| [SimpleToM](https://arxiv.org/abs/2410.13648) | 预印本 2024 · 未注明（02_datasets 附记） | 约 1,147 个两句话故事 × 3 类问题（心理状态、行为预测、行为判断）。显式心理状态题得分高，行为预测低得多，行为判断更低。插入模型自己对"是否知情"问题的回答就能补上大部分差距。**数字有出入**：DATA.md 的寻址刺激用了 1,134 个故事。 | 第三人称视角下"知道"与"预测"之间的差距，我们在 E8、E9、E35 中使用。 |
| [T4D](https://arxiv.org/abs/2310.03051) | 预印本 2023 · 未注明 | 把 ToMi 改成"如果你在场会怎么做"：GPT-4 50%，人类 90%，而 ToMi 本身约 93%。 | 较早证明第一人称"行动"与"知道"之间存在差距。 |
| [Belief–behaviour in role-play agents（Trust Game）](https://arxiv.org/abs/2507.02197) | 预印本 2025 · 未注明 | 让模型预测某个 persona 会怎么做，这种预测与它自己模拟出的行为对应很差。在引出预测时补充上下文没有帮助，强加先验会更糟，预测随时间跨度变长而退化。 | 第三人称预测与自身行动不一致。 |
| [Language Models Use Lookbacks to Track Beliefs（CausalToM）](https://arxiv.org/abs/2505.14685) | 预印本 2025 · 未注明 | 用模板化的两角色故事构造反事实对，专门用于交换干预，包含可见性句子。猜测的 GitHub 地址上没有找到数据，但生成过程可以重新实现。 | 访问标记实验可以直接复用其方法。主归属 04。 |
| [ToMATO](https://ojs.aaai.org/index.php/AAAI/article/view/32143)（RP-035） | AAAI 2025 · M | 实查 5,401 题：一阶 2,676、二阶 2,725，false-belief 的 806 题是二阶题的子集，不能另加。753 段对话，15 种人格模式。数据要求只用于评价，不得用于 SFT；静态检查发现字段名不一致（数据中是 `conversation`，脚本中是 `transcript`）。 | 不能开箱即用；观察者回答的输入可能包含问题时点之后的内容。 |
| [SOTOPIA-TOM](https://arxiv.org/abs/2605.02307)（RP-101） | COLM 2026，核读 arXiv v2 · M | 160 个人审场景、600 个 silver 场景，3–5 个 agent，公开发言之外还有按接收者过滤的私信，测披露、询问、隐私和效率。HF 数据已实查。 | 显式的信息权限比自由隐藏的动机更容易核对。 |
| [ANIMASK](https://arxiv.org/abs/2609.16667) | 预印本 2026-09 · 未注明（选题阶段标为"key paper"） | 把 40 部书或剧本冻结为故事世界，用 6 个 actor 模型（GPT-5.5、Claude Sonnet 5、Gemini 3.7 Flash、DeepSeek-V4-Flash、Kimi K2.6、Qwen3.7-Plus）从冻结点重演，以作者续写为参照。重演一致地偏离原著，变得更平、更冷、冲突悬而未决，240 次中只有 7 次以达成目标结束。人设本身一直保持（访谈 facet 均值 87–96，中位漂移 0）。在 3,846 个决策点上，3/4 的选择中模型默认动作已经落在人设允许的集合内；两者分歧时，是模型更保守。决策列举和允许集合由 LLM 判定，代码公开。 | 身份类基准测不到行动上的后果，而这种失败跨 6 个前沿模型都存在。 |
| [GRAIL / Bayesian Social Deduction](https://aclanthology.org/2026.acl-long.1497/)（RP-106） | ACL 2026 Main · T | 在 Avalon 中把对隐藏身份的后验推断与语言发言分开，真人受控对局胜率 67%。agent 只扮演 Good 阵营。 | 胜率不等于表演质量。主归属 03 和 01。 |

## 4. 奖励模型与评价器资源（主归属 01）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [RoleRMBench / RoleRM](https://arxiv.org/abs/2512.10575)（RP-048） | arXiv 2025 · T | 七类偏好判别：叙事、角色忠实、指令、多轮连贯、安全、吸引力等。仓库中有数据和评测代码，但 README 写明完整数据与权重 Coming Soon。 | RM 的 pairwise 准确率不等于生成质量。 |
| [R4](https://openreview.net/pdf?id=sWQSbVsPEz)（RP-047） | ICLR 2026 · T | 在奖励评估器一侧做证据检索和分层推理，对比 RM 能否拿到原作上下文。没有确认数据、代码和权重。 | 不能当作直接可运行的 RM。 |
| [AAM / ChARM](https://aclanthology.org/2026.acl-long.710/)（RP-038） | ACL 2026 Main · M | 数据集 Charm：1,108 个角色、16,888 段对话、230 个虚拟用户，RoleReward 4,000 条，DialogueQuality 800 条，另有 10 位标注者的偏好评价。README 仍写 coming soon。 | 与 RP-022 的 CHARM 无关；与 RP-037 存在数据谱系关系。 |
| [CPO / RoleplayPref / CharacterArena](https://aclanthology.org/2025.findings-emnlp.18/)（RP-037） | EMNLP 2025 Findings · M | RoleplayPref 有 1,108 个角色、16,888 段对话；CharacterArena 有 294 个 profile、15 轮。训练和评价用的是同一组角色，不能算作未见角色泛化。资源待核。 | 是训练集与测试集角色重叠的例子。 |
| [HER / HER-RM](https://aclanthology.org/2026.findings-acl.1283/)（RP-025） | ACL 2026 Findings · M | Qwen3-32B；RM 根据案例生成原则，原则池 51 项、12 维；在 CoSER 上评 20 轮，在 MiniMax 上评 100 轮。它的 CoSER judge 能看到角色思想，与原版协议不同。代码、数据和 32B 权重都已实查。 | persona-consistency 项目的测试平台用的是 HER 的 48 段对话，HER-32B 也在我们的 Freeze 1 模型列表中。 |

## 5. 角色数据与训练资源（主归属 01 和 05）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [Character-LLM](https://aclanthology.org/2023.emnlp-main.814/)（RP-008） | EMNLP 2023 Main · M | 9 个角色，每个约 1.4–2.2K 条重构经历，平均 13.2 轮。权重以 `wdiff` 形式发布，需要与原始 LLaMA 合并。 | 一个角色一个模型的成本基线。 |
| [DITTO / WikiRole](https://aclanthology.org/2024.acl-long.423/)（RP-010） | ACL 2024 Main · M | 3,902 个训练角色、7,086 段对话、36,164 轮，另测 100 个未见角色。底座是去除了原角色数据的修改版 Qwen，与标准底座不宜直接比较。只看到项目页。 | 底座不同带来的不可比性。 |
| [RolePersonality](https://aclanthology.org/2024.findings-emnlp.853/)（RP-011） | EMNLP 2024 Findings · M | 46 个训练角色；Full+Single 32,089 条、Part+Single 22,489 条、Part+Multi 32,767 条，由教师模型生成，不是人类访谈真值。训练和测试共享量表框架。 | 训练与评测共用同一框架的风险。 |
| [RoleAgent / RoleAgentBench](https://papers.nips.cc/paper_files/paper/2024/hash/5875aca1ef70285a35940afbbce0f9fb-Abstract-Datasets_and_Benchmarks_Track.html)（RP-012） | NeurIPS 2024 D&B · M | 中英 25 个剧本、128 个角色，分层记忆。数据已实查，官方实现未确认。 | 匿名化研究也改造了这个基准。 |
| [Beyond Dialogue](https://aclanthology.org/2025.acl-long.586/)（RP-014） | ACL 2025 Main · M | 123 部作品、311 个角色、3,552 个场景、23,247 轮；新角色、新场景评测 300 组 × 5 轮。有公开入口，没有运行。 | — |
| [OpenCharacter](https://arxiv.org/abs/2501.15427)（RP-015） | arXiv 2025 · M | 约 20K 个合成原创人设。PersonaGym 全集与 Light 子集的分数不能混用。数据已实查。 | — |
| [Profile Axes / FACD](https://aclanthology.org/2026.emnlp-main.1590/)（RP-016） | EMNLP 2026 Main · M | 211 个 profile（109 个已知、102 个合成），5 大维度 28 个字段，用结构化与非结构化人设做匹配对照。CoSER 分组映射有 corrected 和 legacy 两版，必须与代码版本对应。 | 匹配对照的设计范例。 |
| [R-CHAR](https://aclanthology.org/2025.emnlp-main.1372/)（RP-023） | EMNLP 2025 Main · M | 1,426 个 profile，由 Qwen2.5-32B 教师搜索推理过程，训练 7B LoRA。只有示例代码。 | — |
| [Thinking in Character / RAR](https://papers.nips.cc/paper_files/paper/2025/hash/aacca7b6a20d157112205a44f42821c8-Abstract-Conference.html)（RP-024） | NeurIPS 2025 Main · M | 在 RoleBench 衍生数据上做 RIA 和 RSO，底座 LLaMA-3-8B。数据已实查。 | — |
| [Character-R1](https://arxiv.org/abs/2601.04611)（RP-026） | arXiv 2026 · M | 用 CharacterBench 的 650 条训练样例，奖励是代理信号。README 为空。 | 原测试数据必须与这 650 条训练样例分开。 |
| [VeriRole](https://proceedings.iclr.cc/paper_files/paper/2026/hash/12df08e9280061b4877f97598c644c3e-Abstract-Conference.html)（RP-027） | ICLR 2026 · M | 训练数据包括 2,197 条知识或记忆、567 条边界、500 条闲聊等；RAIDEN 独立测试 483 例。只发布了训练 JSON。 | 规则可以计算，不等于存在唯一真值。 |
| [MECoT](https://aclanthology.org/2025.findings-acl.435/)（RP-028） | ACL 2025 Findings · M | 在二维效价–唤醒空间中建模 12 个情绪状态。仓库已实查，MIT。 | — |
| [Reasoning Does Not Necessarily Improve Role-Playing](https://aclanthology.org/2025.findings-acl.537/)（RP-029） | ACL 2025 Findings · T | 比较 direct、CoT 和 reasoning 设定。没有专属资源。 | 需要控制底座和长度。 |
| [RoleThink / MIRROR](https://aclanthology.org/2025.findings-emnlp.819/)（RP-030） | EMNLP 2025 Findings · T | 76 本书、6,058 条角色内心活动。仓库几乎是空的。 | 不能当作现成的 baseline。 |
| [Dynamic Persona Coherence](https://aclanthology.org/2026.acl-long.1336/)（RP-033） | ACL 2026 Main · T | PCC/PCR/PDS 三项指标，judge 与方法联动。只有匿名代码入口。 | — |
| [PersonaForge](https://aclanthology.org/2026.findings-acl.386/)（RP-034） | ACL 2026 Findings · T | Big Five、心理防御机制、50 轮漂移。不发布版权角色资料，需要用户自备 profile。 | — |
| [Too Nice to Tell the Truth](https://aclanthology.org/2026.acl-long.1421/)（RP-036） | ACL 2026 Main · T | 研究宜人性与附和的关系，需要区分特质间的内部相关与相对无 persona 条件的平均差异。代码和输入数据已实查。 | — |
| [CRPO](https://proceedings.mlr.press/v306/tang26c.html)（RP-039） | ICML 2026 · M | Qwen3-8B，650 条 CharacterBench 训练样例。代码已实查。 | — |
| [MOA](https://aclanthology.org/2026.acl-long.531/)（RP-040） | ACL 2026 Main · M | 约 310K 条 SFT 数据和 20K 条 RL 数据。代码已实查，Apache-2.0。 | — |
| [Consistently Simulating Human Personas with Multi-Turn RL](https://papers.nips.cc/paper_files/paper/2025/hash/4c91443877f8388d8190c938ac5a4d4d-Abstract-Conference.html)（RP-041） | NeurIPS 2025 Main · M | 约 39K 行对话，评价 10–60 轮的一致性。只有部分代码。 | — |
| [iStar](https://openreview.net/forum?id=ooROvpmxMV)（RP-042） | ICLR 2026 · M | 实验覆盖 WebShop、VisualSokoban、SOTOPIA，其中只有 SOTOPIA 与角色相关。目录已实查。 | — |
| [LSH-RL](https://aclanthology.org/2026.findings-emnlp.1619/)（RP-043） | EMNLP 2026 Findings · M | 在 PersonaArena 上，800 个 persona 训练、200 个测试。论文给出的仓库访问失败。 | 与 RP-086 的发布状态互不影响。 |
| [OSPD](https://aclanthology.org/2026.emnlp-main.2105/)（RP-044） | EMNLP 2026 Main · M | 学生模型拿约 100 token 的人设，教师拿约 2,000 token 的人设；在 60 轮上评价。只有参考实现，不分发数据和 checkpoint。 | 与推理时拿完整 profile 的模型不等价。 |
| [KuaiRP](https://arxiv.org/abs/2609.11127)（RP-045） | arXiv 2026-09，工业技术报告 · M | 12 个原著角色和 13 个衍生角色，用 TRACEbench 和 BFCL 评测。数据、代码和权重都未确认。 | 不能合成为一个通用分数。 |
| [DynSess](https://aclanthology.org/2026.findings-emnlp.689/)（RP-046） | EMNLP 2026 Findings · M | 2,100 个 persona，6,089 个偏好对。评测是在 0–50 轮的固定前缀之后续写 10 轮，不是从头生成 60 轮。自动评分与人工评分的排序不同。完整训练数据（约 512MB）未发布。 | 是 judge 有效性的证据之一。 |

## 6. 记忆、长程与弧线评测（主归属 01）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [THEANINE / TeaFarm](https://aclanthology.org/2025.naacl-long.435/)（RP-049） | NAACL 2025 Main · M | 用 MSC、CC 等 3–5 会话数据，TeaFarm 有 200 个误导或反事实问题。没有看到 LICENSE。 | — |
| [BOOKMARKS](https://arxiv.org/abs/2605.14169)（RP-050） | arXiv 2026 · M | 8 组测试，284 道 Manosaba 选择题。新增的选择题未确认是否公开。 | 冻结的论文版本与资源版本要对应。 |
| [RoleMemo / DualMem](https://aclanthology.org/2026.findings-emnlp.270/)（RP-051） | EMNLP 2026 Findings · M | 2,052 个 persona、20,244 道题，训练与测试角色 1,914/138。完整数据仍标 Coming soon。 | 20,244 道题不能写成已经全部可下载。 |
| [ArcANE](https://aclanthology.org/2026.emnlp-main.1998/)（RP-052） | EMNLP 2026 Main · M | 19 本书、87 个角色、570 段 arc、4,854 个 probe。受版权限制，公开训练书 10 本（论文 12 本）、主测试书 4 本（论文 5 本）。 | 公开版本与论文版本不一致。 |
| [DREAM / TCM](https://arxiv.org/abs/2608.05170)（RP-053） | KDD 2026 Main · M | TCM 有 20 本书、600 个样例。仓库只有 README。 | — |
| [PersMem](https://arxiv.org/abs/2609.34372)（RP-054） | arXiv 2026-09 · M | 165 条 held-out 记忆；50 个 profile、320 条合成记忆。引用的旧 CoSER baseline 用的是不同 judge。 | 换了 judge 就不能横比 SOTA。 |
| [REMP](https://aclanthology.org/2026.findings-emnlp.602/)（RP-055） | EMNLP 2026 Findings · M | 160 个角色，历史平均约 800 轮，1,195 个探针，比较有无 anchor 的 judge。只公开了 4 条示例轨迹；许可声明与 LICENSE 不完全对应。 | 预制的长历史不等于自己生成的长历史。 |
| [MRBench / MRPrompt](https://aclanthology.org/2026.findings-acl.1175/)（RP-056） | ACL 2026 Findings · M | 每个能力家族各 200 条英文和 200 条中文样例，4 种能力、8 项指标。部分实查。 | — |
| [StratMem-Bench](https://aclanthology.org/2026.acl-long.1491/)（RP-057） | ACL 2026 Main · M | 由 LoCoMo 衍生，657 道题，每题平均 8.79 条候选记忆。已实查，Apache-2.0。 | 检索结果是给定的，不测端到端记忆。 |
| [SubtleMemory](https://aclanthology.org/2026.findings-emnlp.1199/)（RP-058） | EMNLP 2026 Findings · M | 10 条历史，每条平均约 211.6K token，1,522 道题。完整数据已实查。 | — |
| [PsyMem](https://aclanthology.org/2026.tacl-1.24/)（RP-059） | TACL 2026 · T | 5,414 个角色、38,962 段对话。资源待核。 | — |
| [LifeState-BENCH](https://aclanthology.org/2026.acl-long.1659/)（RP-060） | ACL 2026 Main · T | 基于 Hamlet 和合成多幕故事。资源在文件级别待核。 | — |
| [Persistent Personas?](https://aclanthology.org/2026.eacl-long.246/)（RP-061） | EACL 2026 Main · M | 8 个角色、7 个模型、100 轮以上的历史，在 10 个前缀位置上测 BFI、RoleBench、IFBench、XSTest。安全分数上升可能反映的是人设消退。 | 在故事场景中，persona-consistency 项目观察到相反方向的漂移（远离助手端）。 |
| [Lifelong-SOTOPIA](https://arxiv.org/abs/2506.12666)（RP-062） | arXiv 2025 · M | 约 40 个连续 episode，另有 5 个手工构造的历史依赖案例。专属资源未确认。 | — |

## 7. 控制方法资源与先行基线（主归属 05 和 04）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [Codifying Character Logic](https://papers.neurips.cc/paper_files/paper/2025/hash/15294ba2dcfb4521274f7aa1c26f4dd4-Abstract-Conference.html)（RP-063） | NeurIPS 2025 Main · M | 6 部作品、83 个角色、5,141 个场景，另有 20,759 条 Check Scenes 和 DeBERTa checker。已实查。 | 采用 A2 档协议：本地的学习型评分器。 |
| [Codified Decision Tree](https://aclanthology.org/2026.acl-long.568/)（RP-064） | ACL 2026 Main · M | Fandom 45 个角色、20,778 对；Bandori 40 个角色、7,866 对，按时间前半训练、后半测试。已实查。 | 时间切分并不排除预训练中的原作记忆。 |
| [Neeko](https://aclanthology.org/2024.emnlp-main.697/)（RP-065） | EMNLP 2024 Main · M | 在 Character-LLM 的 9 个角色上做动态 LoRA。已实查。 | — |
| [TraitBasis / τ-Trait](https://aclanthology.org/2026.acl-long.1743/)（RP-066） | ACL 2026 Main · M | 4 种用户倾向，约 10 轮。默认依赖 STEER API。在组合特质上，两类评判结果不同。 | 是 judge 有效性的证据之一；不是 SAE 方法。 |
| [CFSM](https://proceedings.iclr.cc/paper_files/paper/2026/hash/a862f5788fd09bb6843c694d8120d50c-Abstract-Conference.html)（RP-067） | ICLR 2026 · M | 合成 FSM 加上 Fandom NLI 和 Best@K。没有打包成单一可运行的包。 | — |
| [PERSONA](https://proceedings.iclr.cc/paper_files/paper/2026/hash/f66ce276436c4cd151535b03841ac713-Abstract-Conference.html)（RP-068） | ICLR 2026 · T | PersonalityBench 与 Persona-Evolve，组合激活向量。代码已实查。 | — |
| [PDD](https://arxiv.org/abs/2603.01438)（RP-069） | ICLR 2026 · T | 在 token 概率上重加权。资源待核。 | — |
| [CV-SAE](https://arxiv.org/abs/2602.19157)（RP-070） | arXiv 2026 · T | 30 个 facet，约 15K 条对比数据。资源未确认。 | — |
| [KSKT](https://proceedings.mlr.press/v306/sun26at.html)（RP-071） | ICML 2026 · T | 双路 attention 架构。只有示例数据，没有权重。 | — |
| [NPTI / PersonalityBench](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d399b67fa017f0f7670102c88507720c-Abstract-Conference.html)（BASE-NPTI） | ICLR 2025 · 未注明 | 约 18 万条数据用于识别神经元，约 450 道题用于评价，两者规模要分开计。控制的是 FFN 神经元。 | 规模的统计单位容易被混淆。 |
| [PAS](https://proceedings.iclr.cc/paper_files/paper/2025/file/25203d1cc8c58381eab578f4fcf9c4f8-Paper-Conference.pdf)（BASE-PAS） | ICLR 2025 · 未注明 | 搜索 attention head 的方向与强度。代码待核。 | — |
| [DPR](https://arxiv.org/abs/2604.11048)（BASE-DPR） | CogSci 2026 · 未注明 | 测量人格 steering 对非目标能力的损害，提出动态路由。仓库已实查。 | 应把非目标能力作为必测项。 |

## 8. 安全与价值（主归属 01）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [Beware of Your Po! / SaRFT](https://aclanthology.org/2025.acl-long.544/)（RP-074） | ACL 2025 Main · M | 风险分析覆盖 95 个角色，方法验证用 10 个角色、3 个底座；安全测试用 AdvBench 520、HEx-PHI 330、Beaver 1,000。拒答率没有恢复到原模型水平。 | 安全、角色保持和误拒要分别计分。 |
| [MD-Trace / MD-Shield](https://aclanthology.org/2026.findings-acl.349/)（RP-075） | ACL 2026 Findings · M | 80 个角色、400 个静态案例，180 条 SFT 样例。可见推理中承认了风险，最终却仍然遵从。完整攻击集未发布。 | 文本中"知道却照做"不能直接当作内部机制的证据。 |
| [Too Good to be Bad](https://aclanthology.org/2026.findings-acl.282/)（RP-090） | ACL 2026 Findings · T | 用 Moral RolePlay 测不同价值倾向的人物。数据入口可见。 | 低分不能全部归因于安全对齐。 |

## 9. 戏剧、社会与可执行世界（主归属 01）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [LIGHT](https://aclanthology.org/D19-1062/)（RP-092） | EMNLP-IJCNLP 2019 · M | 文字幻想世界中的对白和可执行动作。WILD 扩展有 41,131 个训练 episode，**这不是 2019 年原论文的规模**。 | 文本动作与引擎执行要分开。 |
| [Generative Agents](https://arxiv.org/abs/2304.03442)（RP-093） | UIST 2023 · M | 25 个 agent，两天游戏时间。部分评价是回放加访谈式的消融。代码公开，依赖 API。 | — |
| [IBSEN](https://aclanthology.org/2024.acl-long.88/)（RP-094） | ACL 2024 Main · M | 7 幕、14 个目标，跑 10 次。已实查，MIT。 | — |
| [HAMLET](https://arxiv.org/abs/2507.15518)（RP-095） | ICLR 2026 · M | 100 个主题，PAD-8B。主要的 PAD 定量测试不包含 Action。仓库只有 README，HF 数据页为空。 | — |
| [AdaMARP](https://aclanthology.org/2026.findings-acl.1563/)（RP-096） | ACL 2026 Findings · M | AdaptiveBench 约 20 轮。论文与项目页的规模统计不同。LFS 资产没有完整拉取。 | — |
| [SOTOPIA](https://proceedings.iclr.cc/paper_files/paper/2024/hash/b3075b88e583a0e98d8b24338a613060-Abstract-Conference.html)（RP-098） | ICLR 2024 · M | 40 个角色、90 个场景，构成 450 个任务，7 维社交评价。环境与数据公开。 | — |
| [SOTOPIA-π](https://aclanthology.org/2024.acl-long.698/)（RP-099） | ACL 2024 Main · M | 方法是 BC 加上按回报筛选轨迹后的 SFT（SR），不是 PPO。优化之后，自动评分与人工评分出现差距。 | **优化 judge 之后，judge 的校准就不再可信**，这是代表性证据。 |
| [SOTOPIA-Ω](https://aclanthology.org/2025.acl-long.1203/)（RP-100） | ACL 2025 Main · M | 用三种策略生成数据后做 SFT。已实查。 | — |
| [Project Sid / PIANO](https://arxiv.org/abs/2411.00114)（RP-102） | arXiv 2024 技术报告 · M | 500 个 agent，9,000 秒。仓库只有 PDF。 | 不是开放可复现的平台。 |
| [Setting the DC](https://openreview.net/pdf?id=3Op7kJOvaD)（RP-103） | NeurIPS 2025 GenProCC Workshop · B | D&D 工具执行等维度。全文获取受限。这是 workshop 论文，不是主会。 | — |
| [CriticaLLM](https://arxiv.org/abs/2610.21525)（RP-104） | arXiv 2026-10 · M | 3 个房间，9 位专家，11 类规则绕过问题。没有核到代码文件树。 | — |
| [NCP-Bench](https://proceedings.mlr.press/v306/ma26ap.html)（RP-105） | ICML 2026 · T | 100 个电影世界、1,660 个初始事实、1,222 条承诺、1,511 个剧情节点。部分冲突由模型 auditor 判定。已实查。 | 复现时要同时固定 narrator、玩家模拟器和 auditor。 |

## 10. 多模态（主归属 01）

| 来源 | 类型与阅读深度 | 方法和要点 | 对我们 |
|---|---|---|---|
| [MMRole](https://proceedings.iclr.cc/paper_files/paper/2025/hash/a5c7206fd66e8314bb21a04492359353-Abstract-Conference.html)（RP-107） | ICLR 2025 · M | 85 个角色（72 个训练、13 个未见），测试 216 例 ID、78 例 OOD。已实查。 | — |
| [Video2Roleplay](https://aclanthology.org/2025.emnlp-main.1209/)（RP-108） | EMNLP 2025 Main · M | 约 60K 个视频、700K 段对话。仓库标 Coming soon。 | — |
| [CAVI](https://arxiv.org/abs/2605.09443)（RP-109） | arXiv 2026-05 · M | 在 MMRole 上干预视觉表征。代码未核到。 | — |
| [OmniCharacter](https://aclanthology.org/2025.acl-long.1276/)（RP-110） | ACL 2025 Main · M | 20 个角色，约 135K 条音频（375 小时），主要由 TTS 构造。 | 合成规模不能写成真人录音的规模。 |
| [OmniCharacter++](https://ieeexplore.ieee.org/abstract/document/11506238)（RP-111） | TPAMI 2026 · B | 10K 以上角色，约 1M 条语音，数据约 550GB。README 写 CC BY-NC 4.0，HF 元数据写 Apache-2.0，**许可存在冲突**。 | — |
| [ActorMind](https://aclanthology.org/2026.findings-acl.1718/)（RP-112） | ACL 2026 Findings · M | 基于 Friends 第一季，7,653 条 utterance。不分发音频。 | 公开了标注，不等于公开了资产。 |
| [MERRY](https://arxiv.org/abs/2602.21941)（RP-113） | arXiv 2026 · B | 把感知、情绪和身份分开评价。资源待核。 | — |

## 出处

- [docs/RESOURCE_ATLAS.md](../../../docs/RESOURCE_ATLAS.md)：全部 RP 条目的规模、baseline 和资源状态；§10 ENV-01；§11 发布形态横向对照；§13 先行基线；§15 评测运行形态与 judge 依赖。
- [docs/LITERATURE.md](../../../docs/LITERATURE.md)：§7 评价类论文的 venue 与阅读等级；§10 同名资源消歧；§13 审计约束；其余各节的阅读等级用于本表"类型与阅读深度"一栏；§11 中的 BASE-* 与 ADJ-COG25。
- [ROADMAP.md](../../../ROADMAP.md) §14（评测维度、协议、judge 有效性、泄漏与统计单位）、§16、§17、§18。
- [discussions/2026-11-topic-selection/reading_notes/20_eval.md](../../../discussions/2026-11-topic-selection/reading_notes/20_eval.md)：ANIMASK、Anonymous Benchmarking。
- [projects/role-decision-mechanisms/reading_notes/02_datasets.md](../../projects/role-decision-mechanisms/reading_notes/02_datasets.md)（2026-11-11 精读）：Curse of Knowledge、Sturgeon、CHARM、RoleCDE、HEART-Bench、LIFECHOICE、RoleMRC、SimpleToM、T4D、Trust Game、CausalToM，以及可用性检查。
- [projects/role-decision-mechanisms/DATA.md](../../projects/role-decision-mechanisms/DATA.md)：KNP、HEART-Bench、LifeChoice、SimpleToM 的使用方式和已知问题。
- [projects/persona-consistency/SUMMARY.md](../../projects/persona-consistency/SUMMARY.md)：CoSER GCA、APC、HER、Persistent Personas 在该项目中的用法与 judge 审计。
- 项目内部的评测设计文档不单独列为文献，见 README 第 7–8 节：[FREEZE1_PROTOCOL.md](../../projects/role-decision-mechanisms/FREEZE1_PROTOCOL.md)、[FREEZE2_PROTOCOL.md](../../projects/role-decision-mechanisms/FREEZE2_PROTOCOL.md)、[reason-sensitive-roleplay/docs/EVALUATOR.md](../../projects/reason-sensitive-roleplay/docs/EVALUATOR.md)、[DATA_CONSTRUCTION.md](../../projects/reason-sensitive-roleplay/docs/DATA_CONSTRUCTION.md)，以及记忆笔记 `validate-judges-first`。
