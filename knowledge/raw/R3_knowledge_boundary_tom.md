> **原始稿说明（2026-11-29）**：本文件由子 agent 按旧的"主题目录"结构从已有笔记重组，写到一半时因成本叫停。文中指向 `bibliography.md`、`../0N-...` 的链接已失效：逐篇书目没有写成，其他主题见知识库 01–07。相对链接 `../../projects/...` 改为从仓库根目录算起的 `projects/...`。深度标记沿用原笔记，未逐条重核。

# 角色知识边界、心智理论与视角采择

检索截止 2026-11-29（笔记写于 2026-11-11 至 11-29）。本主题讨论四件事：角色不该知道的信息怎样进入它的回答和行动（参数知识越界与上下文访问越界）；模型能说出"谁知道什么"，却不按它预测或行动（显式 vs 应用心智理论）；人类视角采择研究能提供什么参照；隐私与情境完整性中的同型问题。证据边界：Curse of Knowledge、CHARM、KNP、SimpleToM、Saxena et al. 2026、SimToM、PercepToM、ThoughtTracing、DEL-ToM、ExploreToM、ToM-RL、RLVR-ToM、Zhu et al.、Bortoletto et al.、Guo et al.（Director VLM）、Yin et al. 读了全文或主要章节，其中不少论文是用网页抓取读的，长页面只处理了前约 100k 字符，附录可能截断。ReverieMem、NCP-Bench、Epistemic Memory Failures、TimeChara、CharacterBench 等只读到摘要或二手摘要。经典心理学论文（Keysar、Gilbert、Wegner、Wilson & Brekke、Wardlow Lane）只核对了摘要和书目记录，没有核对全文表格里的数字。逐篇说明见 [bibliography.md](bibliography.md)。

机制层（信念追踪、绑定、路由）主要放在 [04-mechanisms](../04-mechanisms/)；ToM 和访问控制的训练迁移问题与 [05-training-and-control](../05-training-and-control/) 有重叠；角色扮演基准的评测方法学见 [02-evaluation-and-data](../02-evaluation-and-data/)。

## 先读这些

| 问题 | 一手资料 | 值得带走的判断 |
|---|---|---|
| 角色看不到、听不到的上下文会不会进入它的行为 | [The Curse of Knowledge in RP LMs](https://arxiv.org/abs/2610.17327) | 会。11 个开源模型状态探针答对，扮演时仍有约 60–70 pp 的净使用，搜索选择也被带偏 49–63 pp。只换排版，泄漏能从 0 变成 62。5/6 个闭源模型 ≤9 pp（多数 ≤1），说明这个任务可以做到。 |
| 参数知识越界：认出边界不等于守住边界 | [CHARM](https://arxiv.org/abs/2609.01352) | 越界主要来自遵守失败，不是识别失败：GPT-4o 识别失败 8.9%，遵守缺口 72.1%。还要先确认模型确实知道答案，再计算越界。 |
| 自然叙事里，访问要靠常识推断时会怎样 | [KNP / IKD](https://arxiv.org/abs/2601.12410) | 人类 92%，前沿模型 61–69%。延长推理没有明显改善，提示模型关注角色知识平均 +14.8。数据集没有"角色确实知道"的孪生条件。 |
| 显式 ToM 与应用 ToM 差多远 | [SimpleToM](https://arxiv.org/abs/2410.13648) · [Saxena et al. 2026](https://arxiv.org/abs/2610.31060) | 心理状态题 >95%，行为预测约 50%，行为评判更低。把模型自己对心理状态题的回答放回提示（MS remind），行为预测基本补齐，评判仍然补不齐。测试时训练在提醒之上只多 1.3–5.5。 |
| 给了感知标签为什么还不够 | [PercepToM](https://arxiv.org/abs/2407.06004) · [SimToM](https://arxiv.org/abs/2311.10227) | 不删上下文、只加真值感知标签，几乎没有帮助；把未感知内容物理删掉才有效。两次调用优于单提示，Oracle 过滤可达 96。代价是真信念题可能变差。 |
| 哪类修复能迁移 | [ExploreToM](https://arxiv.org/abs/2412.12175) · [Small LLMs RLVR](https://arxiv.org/abs/2507.15788) · [From Shortcuts to Reasoning](https://arxiv.org/abs/2606.09092) | 答案监督（SFT 或 RLVR）在同模板基准上大涨，换风格基本不迁移。只有清理掉数据捷径后，推理式 RL 才显示出跨数据集泛化。 |
| 人类是否也"能说出却不用" | Keysar, Lin & Barr 2003 · Epley/Keysar 锚定—调整 · Gilbert et al. 1993 | 成年人明知对方看不见某物，仍把它当作所指；以自我视角为锚、调整不足；被标为假的信息在认知负荷下仍影响判断。但人类"知识诅咒"的复现并不稳（Ryskin & Brown-Schmidt，7 次中 3 次显著）。 |
| 叫模型"别用"会怎样 | [Christian & Mazor 2026](https://arxiv.org/abs/2601.14553) · [Ganguli et al. 2023](https://arxiv.org/abs/2302.07459) · Wardlow Lane et al. 2006 | "忽略 / 别歧视 / 假如你不知道"三种指令都让输出更偏离真正看不到信息时的输出，有时方向翻转。人类被要求隐瞒私有信息时，泄漏反而更多。 |
| 工程上怎么防 NPC 泄密 | llm-npc-engine · Ian Bicking · [CaMeL](https://arxiv.org/abs/2503.18813) | 共识是秘密不进提示，把不该看的内容挡在生成器之外。这些做法都假设"谁知道什么"已经由设计者或标注给出。 |

## 一、角色知识边界：两类越界，一种形态

**两类边界要分开。** 参数知识边界指时代、作品之外或职业之外的知识，见 CHARM、TimeChara、RoleFact、Dynamic Attention Gating、Tell Me What You Don't Know。上下文访问边界指同一场景里由叙事交代、但角色看不到或听不到的内容，见 Curse of Knowledge、KNP、ReverieMem、NPCBank。两类失败的内部状态可能不同。Tell Me What You Don't Know 发现，线性探针能把上下文冲突与非冲突分开，但区分参数冲突的效果很差。所以参数冲突可能连内部"察觉"都弱（K 失败），上下文冲突则是知道却不做（K 对、D 错）。Dynamic Attention Gating 的门控只取决于系统提示、不随上下文变化，作者自己写明它管不了"上下文里有、但此刻不该知道"的内容。两类越界不应合并统计。

**跨论文共识。**
- **察觉 / 判断远好于遵守 / 行动。** 至少 5 项独立的角色扮演类工作支持这一点：CHARM（识别 vs 遵守）、Curse（状态探针 87–100% 答对仍泄漏）、KNP（推理延长无效）、NPCBank（单条都通过的配对里，仍有 11.2–14.3% 没有做出要求的适配）、EAST（推理里写出对方不知道，照样选自己的人设词）。MRBench 报告"选择"与"边界"能力几乎不相关（r 0.08 / 0.04），但存在天花板效应，且相关按实例计算，只能当旁证。
- **规模不能稳定修复。** Curse 中 Qwen3.5 从 0.8B 到 9B，泄漏从 13.9 升到 82.7（小模型可能根本没读懂内容）。KNP 扩大规模只略有提升。CHARM 中越界答案大多被验证为参数记忆覆盖（不同笔记分别记为 5/6 个模型 78–100%，以及覆盖率 50–100%，两说并存），越知名的作品越难压住。反例是 Curse 中 5/6 个闭源模型 ≤9 pp（GPT-6 Sol、Gemini 3.8 Flash、Grok 4.7 ≤1），Claude Sonnet 5.5 开高推理档后从 26 降到 3。这说明边界可以学会，但没有论文解释闭源模型是怎么做到的。
- **服从很脆弱。** Curse 中只换状态排版，Gemma-4-31B 从 0 变到 62（确认集 96）；只换角色卡，Qwen3.8-27B 从 6–9 变到 68–72。闭源模型换格式后也会升高（Gemini 3.1 Pro 0→21.4）。不同模型的决定性格式特征各不相同。
- **"作者 / 第三人称"框架几乎不减少泄漏。** Curse Study 3 中作者框架为 76/81 pp，扮演为 82/87 pp；SimpleToM 的第三人称行为预测本身就失败。最大的落差在"知道"与"需要用到这个知识的任务"之间，不在预测与扮演之间。

**有争议或证据薄弱。**
- 思考 / 推理是否有用：Curse 和 KNP 都说基本无用；Sonnet 开高推理档在 Curse 上有效。Recall-based prompting（时间截止任务）发现 CoT 有害，GPT-4o 从 0.505 降到 0.251。
- KNP 没有"角色确实知道"的孪生条件，所以测不出"会按访问调整"，只测得出"避开了 K"。Curse 有完整的内容 × 访问 2×2（表 21），但两种指标分开报告，没有合成选择性分数，也没有做交互检验（08c 核查纠正了"只有内容孪生"的猜测）。
- 长程与多轮：NCP-Bench（二手摘要）报告最好模型 20 轮后只有 42% 的故事保持完整；Epistemic Memory Failures（摘要）报告相反方向的失败，即角色忘了自己已经知道的事。两者都只读到摘要层面。

## 二、显式 ToM 与应用 ToM

这一节把"能识别心理状态"（显式）与"用它预测或评判行为、做决定"（应用）分开整理。Saxena et al. 用同一基准切出两个子集 B_E 与 B_A，以 gap = acc(B_E) − acc(B_A) 作为定义。

**诊断：差距普遍存在，至少 8 项独立工作。**

| 工作 | 显式 | 应用 | 说明 |
|---|---|---|---|
| SimpleToM（ICLR 2026） | GPT-4o 95.6 | 行为 49.5，评判 15.3 | 21 个模型；o1-preview 行为 84.1，DeepSeek-R1 73.8 |
| Saxena et al.（2026-10 预印本） | Llama-3.1-8B 心理状态 99.4 | 行为 28.9 | 用选项对数似然打分；原 SimpleToM 生成式打分为 88.1 / 38.5，引用时要注明出处 |
| PercepToM（EMNLP 2024） | 感知推断 0.78 / 0.93 | 感知→信念弱，FB 明显差于 TB | 给了真值感知标签，P2B 成绩仍接近原始 ToM 成绩 |
| Guo et al. Director VLM（2610.29318） | Qwen 334 次选了被挡方块，其中 318 次推理里认为 director 看不到 | 先问"director 看得见什么"，move 任务反而增加选被挡方块（6 个 GPT 模型 +12–88 pp，Qwen +17） | 视角被说出来后又被搁置 |
| Yin et al.（2610.34759） | Claude Opus 5.5 信念 455/455 全对 | 主观最优方案只有 67.9% | 给 Qwen3.5-4B 正确信念后决策 100%，原生任务只有 20% |
| CARD（2608.20763，VLM） | 沿信念方向引导能改变信念与知识预测 | 行动 / 意图预测不动，退回每个主角的先验 | 断点在信念→行动 |
| EAST（Google，workshop） | 推理中写出"对方不知道我的职业" | 仍选自己人设的词 | 两份笔记对失败原因的归纳不同，见书目 |
| Hicke et al. 聚焦标注 | GPT-4o 识别 Genette 聚焦方式 F1 约 85% | 没有人测模型能否在聚焦范围内行事 | 叙事学版本的"能报告、未检验能否执行" |

角色扮演中的 CHARM、Curse、KNP，以及隐私领域的 PrivacyChecker、ConfAIde（见第五节），是同一形态在其他领域的版本。2026 年至少已有六篇论文写"模型知道却不做"（证据整合、价值—策略、工具使用、KAPPA、CARD、显式—应用 ToM），这个说法本身已经不新（机制方面见 [04-mechanisms](../04-mechanisms/)）。

**修复：读取侧删除与"把结论写在问题旁"最有效。**
- **物理删除未感知内容。** 独立证据有 SimToM（单提示 58.75 vs 两提示 81.0；Oracle 视角 96）、PercepToM（GPT-4o FANToM-FB：只给标签 .006，删除后 .571；ToMi-FB：Oracle 删除使 5 个模型达到 0.97–0.99）、EnigmaToM（去掉迭代屏蔽，平均降 0.10–0.17）、Curse 的 character view（泄漏 →0，正当使用 +0.6），以及 Christian & Mazor 的 self-blinding。代价也有记录：PercepToM 中删句后 ToMi 真信念题变差（GPT-4o 0.854→0.660，Llama 0.810→0.677）；Curse 中直接删事件后，角色只在 32% 的回复里报告可观察的部分；SimToM 生成式视角在 CosmosQA 上会编造。
- **把心理状态的结论写在问题旁。** SimpleToM 的 MS remind 把行为预测从 49.5/58.2/67.0 提到 82.8/89.5/96.9（GPT-4o / Llama-405B / Claude-3.5），评判仍低（Claude 例外）。Saxena 的 Llama-3.1-8B 从 28.9 提到 63.2。PrivacyChecker 的逐流判断（泄漏 33→8%）和"显式结论标签"（Doing What They Say）属于同一类。这些工作都没有比较提醒放在什么位置。
- **在推理里写出"X 不知道"：结论冲突。** PICTURE（ACL 2026）报告，在自由形式 CoT 中明确写"角色不知道某事件"，错误信念任务平均提高 7.3%。EAST、Guo et al. 和我们的 R4 / E13 则显示，写出访问事实不约束行动。差别可能在任务：PICTURE 测的是信念题，后几项测的是行动或决策。
- **推理模型：** ThoughtTracing 发现 o1 / o3-mini 在假信念题接近 100，真信念题却崩到 36，过度归因"不知道"。2602.10625 发现推理模型并不稳定地更好；2601.16853 发现 RLVR 推理模型更稳健，推理中会自发分段写"A 知道什么 / B 知道什么"；2608.04646 认为推理训练只是让已有模式应用得更稳定。证据不一致。
- **表示层引导对信念题的改善多于行为题。** Zhu et al. 的信念方向使 Mistral 前向信念 FB 从 0.33 升到 0.66，前向行为 Both 只从 0.26 升到 0.31。Bortoletto et al. 的 CAA 在行为题上的增益普遍小于信念题，而且在一个非信念对照任务上同样提升（44→66）。CARD 也是信念动、行动不动。至少 3 项工作支持。
- **训练：同模板内大涨，跨风格基本不迁移。** ExploreToM-8B 在 ToMi 上 68→95，FANToM 不动；ToM-RL 的"OOD"其实是同族模板；Small LLMs RLVR 在 OpenToM / FANToM-List 上与 CoT 持平，HiToM 出现"越难越对"的反转。反方证据：From Shortcuts to Reasoning 显示清理捷径后，Thinking-RFT 跨数据集泛化更好；ToM-Synth 的 27K RL 样本迁移到 ToM / EQ 基准；CI 推理 + RL 的约 700 条合成样本迁移到 PrivacyLens。所以"答案监督学到的是 (上下文类型, 问题类型)→答案 的捷径"有 3 项工作支持，"去掉捷径后能迁移"有 2–3 项支持，两边都不是定论。

## 三、ToM 基准的构造问题

- **"不知道"几乎都被做成了过时信念。** BigToM 所有条件都有初始感知；OpenToM 只有"没目击移动"；ToMi 和 Trott et al. 41 LMs 都只有 TB / FB 两级。FANToM 的"不在场"接近纯无知，但只问信念和知情者，不问行动。ToMBench 的 Knowledge 维度最低（GPT-4-1106 中文 57.6、英文 52.1），主要是被 knowledge-pretend play 拉低的；percepts-knowledge 一项 GPT-4 为 100 / 92.5。三轮检索都没找到"LLM 通过错误信念、却在纯无知上失败"的工作，也没找到在纯无知条件下做行动预测的工作。在过时信念条件下，模型可以靠"选旧位置"的模板通过。
- **表层线索和捷径。** Shapira et al. 2023 和 Ullman 2023 显示 ToM 成功常依赖表层线索；From Shortcuts to Reasoning 发现流行 ToM 数据集最高 99% 可以靠虚假线索答对；ExploreToM 中随机采样的故事至少 78% 不需要 ToM；2606.28524 发现"thinks"这类非叙实动词会让模型偏向错误信念答案，真实信念条件下也一样。
- **名称容易混淆。** Yongsatianchot（ToM4AI 2026）里的 "Ignorance" 指读者或模型不知道物体移到了哪里，角色本身始终持有错误信念，与"角色无知"不是一回事。
- **打分方式会改变数字。** SimpleToM 原文用生成式打分（Llama-3.1-8B 88.1 / 38.5），Saxena 用选项对数似然（99.4 / 28.9）。KNP 的人类基线只来自 2 名标注者，每人 50 题。

## 四、人类视角采择与相关心理学

- **导演任务与双系统。** Keysar et al. 2000、2003：成年听者会考虑说话者看不到的物体。Exp 1 中参与者自己把物体藏进袋子，director 的描述与之匹配时，参与者仍常把它当作所指，有人甚至去拿袋子。论文原话是能反思地区分自己与他人的信念，与日常运用之间存在 "stark dissociation"。常被引用的"71% 至少一次"没有核实。Apperly & Butterfill 2009 的双系统理论认为，快速隐式系统是默认，慢速灵活系统需要努力；Samuel et al. 2020 提醒，部分导演任务中的成功可能来自选择性注意，而不是 ToM。
- **锚定—调整。** Epley、Keysar：人以自己的知识为锚，向他人视角调整不足；叙事式反馈能减少自我中心偏差，单纯的准确率反馈不能。
- **知识诅咒的人类效应不稳。** Ryskin 与 Brown-Schmidt 的大规模复现中，7 次里只有 3 次显著。Birch & Bloom 2007 是 LLM 复现的范式来源。
- **理解即接受。** Gilbert 1991（Spinozan 模型）和 Gilbert, Tafarodi & Malone 1993：被标为假的信息在认知负荷下仍影响量刑，"不信"是事后、费力、容易被打断的第二步。人类研究常发现事前警告优于事后更正，我们在 LLM 决策中看到的方向相反；Gilbert 原文是否操纵了标签时序，尚未核实。持续影响效应：更正能减弱、但不能消除错误信息的影响。
  - **（2026-11-29 更正，见 `projects/role-decision-mechanisms/reading_notes/08k_round10_checks.md`）**：Gilbert 1993 操纵的是认知负荷，不是标签时序；Gilbert 1990 研究 2 操纵了标签前 / 后，位置无效应。"人类研究常发现事前警告优于事后更正"只得到部分支持（Ecker 2010 只有事前警告条件，不是时序对照）。
- **要求忽略。** Steblay et al. 2006 元分析（48 项研究，8,474 人）：要求陪审团忽略不可采信证据的指示基本无效。证据因"不可信"被排除时，陪审员能做到忽略；因程序原因被排除时（证据本身真实），他们照样使用。"角色不可能知道"属于程序性排除。
- **心理污染与纠正。** Wilson & Brekke 1994：纠正需要觉察、知道方向和大小、有动机、有能力控制，结果可能纠正不足、过度纠正或不调整。Wardlow Lane et al. 2006：要求说话者隐瞒私有物体，反而让他们更多提到它；Liersch & Wardlow Lane 2012 发现，指令加金钱激励时泄漏最多。Wegner 1994 的 ironic process 预测被压制的内容更易出现，方向是"同向"，与"过度回避"不同，引用时不要混用。
- **来源监控与发展心理学。** Johnson, Hashtroudi & Lindsay 1993 提出 Source Monitoring Framework；Hogrefe, Wimmer & Perner 1986 区分无知与错误信念；Ruffman 1996 提出 "ignorance = getting it wrong" 规则。

LLM 版的自我中心有一个特点：模型"自己的视角"就是读者的全知视角，所以知识诅咒是它的默认状态。人类研究提供的是类比和设计灵感，人类效应本身的稳健性也有限，不能直接拿来当基准。

## 五、隐私与情境完整性

情境完整性（CI）把隐私定义为符合情境规范的信息流，规范由行动者、信息类型和传输原则三要素决定。同型发现：
- ConfAIde（ICLR 2024）：GPT-4 在人类不会透露的情境下透露私密信息 39%，ChatGPT 57%，隐私提示和 CoT 都无效。
- PrivacyChecker（2509.17488）：GPT-4o 98% 判为敏感，仍在 33% 的情况下泄漏。在生成中显式抽取信息流并逐流判断后，泄漏降到 8%。剩余失败中，判断错 18 例，判断对却照做 11 例。
- CI 推理 + RL（2506.04245）：约 700 条合成样本，迁移到人工标注的智能体基准 PrivacyLens。这是"访问控制可以迁移地学到"的反例，提示格式（推理形式的目标加结果奖励）可能比"答案式 SFT"重要。
- Google Research 博客（2026-10-05）把 CI 推广为"情境安全"，建议在监督层加情境策略引擎；这是立场文章，没有实验数字。
- CaMeL 用系统设计把不可信数据隔离在规划模型之外（主要归属 05）。

区别在于：隐私研究看的是输出中的信息泄露，角色扮演看的是决策对信息的使用；隐私研究的判断对象是"该不该说"，角色扮演还多一步"角色能不能知道"。

## 六、工程实践：NPC 系统怎么处理秘密

- llm-npc-engine 的原则是"模型不是被要求保守秘密，而是从没被告知秘密"：每条知识带前置条件，条件不满足时文本不进入提示。作者称在 8B 模型上，指令式保密经常失败。
- Ian Bicking：只有分开的提示才能限制信息；单一提示里所有内容对每次交互都可见。可以把隐藏真相拆成碎片分给不同角色。
- Inworld 的知识过滤器（官方页面只读到摘要）：按设计时设定的知识约束 NPC。
- ReverieMem 是学术版的同一思路：给事实元组加可见集合，检索时硬过滤，可见性由 LLM 离线标注、作者核查。

所有这些做法，以及 Curse 的 character view，都**假设"谁知道什么"已经给定**。在开放世界或自然叙事中，访问条件写不过来，这一步就是瓶颈。

## 七、相邻：知识截止与时间泄露

通用领域里，"只用某时点之前的知识"已有提示与训练两条线。Recall-based prompting（EMNLP 2026）：Self-Recall 在所有模型和数据集上都优于基线，CoT 和 Plan-and-Solve 反而有害。TCFT：训练模型生成时间批判，Qwen2.5-7B 问答泄露率从 76.75% 降到 0.75%；作者还发现"假设今天是某日"这种隐式框架比明写限制泄露更多，限制写在前面优于写在后面（后一条与我们的位置结论方向相反，但任务是参数知识，不是上下文访问）。这些工作都不涉及虚构角色或态度。

## 方法论上必须照做

1. **泄漏与正当使用一起报告。** Curse 在结论里明确提出这一要求。过度回避有记录：ThoughtTracing 中真信念题降到 36；PercepToM 删句后 TB 变差；Saxena 的 ICL 改善了行为，评判却从 26.2 降到 14.0；Zhu 的引导使真信念从 0.95 降到 0.85；Curse 的 self-filter 使可说内容的使用降 28.6–41.2。
2. **优先用访问孪生，不要只用内容孪生。** 内容孪生中，"本版 − 孪生版"的差异包含上下文夹带（见过的 token 会被抬高）；访问孪生的内容 token 完全相同，可以抵消夹带。KNP 只有"不知道"一侧。
3. **用带符号的敏感度和绝对值敏感度定义泄漏。** Curse 的说话类净使用在结构上几乎不可能为负，测不出"反向泄漏"。只有二选一，且两个选项都在提示里时，才能测出来。
4. **提醒类干预要加"无关的不知情"对照。** 我们的 E8c 发现，"X 不知道 <无关事实>"能拿到提醒增益的很大一部分，否则会把线索效应算成视角采择。
5. **以模型确实知道为条件计算越界。** CHARM 先用知识核验题确认参数中有该事实，再分开测识别与遵守。
6. **区分纯无知与过时信念**，尤其是做行动预测时。
7. **不在测试集上调层、强度和提示。** 打分方式（生成 vs 对数似然）和人类基线的规模要写清楚。
8. **心理状态动词和题型（二选一 vs 是非）本身会改变水平**（2606.28524；我们的 E7、E7b）。比较时要同时报告水平和差值。

## 与我们研究的关系

[role-decision-mechanisms](../../projects/role-decision-mechanisms/SUMMARY.md) 第 0 节的主要结论在本主题文献中的位置：

- **K–D 差距**（角色不可能知道的信息进入行动；K 判对、决策照用）与 CHARM、Curse、SimpleToM、Saxena、KNP、PercepToM、Guo、Yin 同型。行为层面的诊断已经拥挤，单纯再证明泄漏存在、提示难修，贡献很小（[06_landscape](../../projects/role-decision-mechanisms/reading_notes/06_landscape_2026-11.md) 第七节）。
- **位置规律**（说明写在信息之后才进入决策，判断不分前后；E27c、E35、E36）：ToM 文献中的 MS remind 和 PrivacyChecker 恰好都属于"之后"，但没有工作比较提醒的位置（[07b](../../projects/role-decision-mechanisms/reading_notes/07b_methods_tom.md) 第四节"文献空白"）。人类研究的"事前警告更好"与此方向相反，TCFT 在参数知识上也是"前面更好"，需要在论文中正面讨论。
- **读取侧删除**就是 SimToM、PercepToM-Oracle 和 Curse character view 的做法。我们的增量在于：自然叙事中访问要靠推断（判断命中 0.79–0.88，误判 9–19%，见 SUMMARY 0.2 B），而文献中的修复都假设访问元数据已知。事件—见证账本（DISCUSSION_2026-11-27）对应 ReverieMem 的可见集合和 PercepToM 的"逐句感知标注 + 程序抽取"。
- **"给了标签仍然用"**：PercepToM 的 P2B、Zhu 的信念方向几乎不改变行为、SimToM 单提示失效，是 E13 / E42"K 的'不知道'状态在后层不迁移到 D"的三个外部旁证。
- **明确指令导致反向泄漏**（Gemma 敏感度 −.62 到 −.70，SUMMARY 0.2 E 阶段 4）：在偏见领域有先例（Ganguli 的 over-correct、Christian & Mazor 的翻号），人类有 Wardlow Lane 的隐瞒指令反而增加泄漏和 Wilson & Brekke 的过度纠正；ironic rebound 文献是同向的，不宜作为直接先例（[08f](../../projects/role-decision-mechanisms/reading_notes/08f_round5_checks.md) 第 3 节）。
- **纯无知 vs 过时信念**：我们的两角色藏物设置是纯无知，现有基准基本都是过时信念。建议加一个过时信念对照，用来区分"跟着真实位置走"与"把无知改写成错误信念"（08f 第 4 节）。
- **训练迁移**：ExploreToM、RLVR-ToM 的负结果与我们卡片 SFT 和 GRPO 不迁移的结果一致；Saxena 只做了测试时单题 LoRA，我们的持久训练、跨格式迁移矩阵和选择性指标是它没有覆盖的（[08i](../../projects/role-decision-mechanisms/reading_notes/08i_round8_checks.md) 第 1 节）。详见 [05-training-and-control](../05-training-and-control/)。
- 方法阶段的设计（外部编译 vs 内化编译、R × U 前沿）见 [METHOD_PROTOCOL.md](../../projects/role-decision-mechanisms/METHOD_PROTOCOL.md) 与 [NEXT_STEPS.md](../../projects/role-decision-mechanisms/NEXT_STEPS.md)，数据见 [data/mv](../../projects/role-decision-mechanisms/data/mv/README.md)。

## 开放问题

1. **怎样从自然叙事或游戏事件中自动、可靠地构建每个角色的认知状态？** 有效的修复（character view、可见性过滤、知识前置条件、SimToM-Oracle）都把这一步交给人或元数据。SimToM 的 Oracle 96 说明过滤质量决定上限。现有证据缺：在自然风格叙事上逐段的访问真值，以及按访问路线（在场、偷听、事后被告知、隐含不在场、状语）分组的判断准确率。
2. **显式→应用的差距能否靠持久训练跨格式地补上？** 负证据（ExploreToM、RLVR-ToM、我们的卡片 SFT）和正证据（清理捷径后的 Thinking-RFT、ToM-Synth、CI-RL→PrivacyLens）并存。缺的是同一批模型上，"去捷径数据 × 答案 / 推理监督 × 跨风格评测"的受控对照，以及训练后机制是否改变的回测。
3. **"不知道"该怎样进入行动？** 纯无知条件下的行动预测几乎没有人测过，过时信念基准可以用模板通过。缺无知 vs 过时信念在行动层面的配对基准。
4. **修正和提醒的时序是不是通用规律？** 人类研究支持事前警告，TCFT 发现参数知识限制写在前面更好，我们的上下文访问实验则是"之后"更好。缺跨任务（参数 vs 上下文、信念题 vs 行动题）的系统比较。
5. **选择性应该怎样度量？** Curse 分开报告净使用与正当使用；KNP 没有知道孪生；部分访问（只知道话题、事后才得知）用二值标志表达不了。缺一个在自然叙事、决策层面，把访问效应与内容猜测分开的交互指标，以及部分访问的测法。
6. **"别用 X"类指令什么时候导致过度纠正？** 偏见领域有翻号的例子，Tamkin et al. 的 "Ignore demographics" 却基本有效、没有报告反向。缺在决策任务上系统地测带符号依赖的研究。
7. **人类参照该取多高？** KNP 人类 92% 只来自 2 人 × 50 题；人类知识诅咒的复现 7 次中只有 3 次显著；导演任务中部分成功来自选择性注意。要把"像人一样有偏"还是"无偏"作为 NPC 的目标，现在没有依据。
