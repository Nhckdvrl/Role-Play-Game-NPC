# ICML 2027 写作指南（role-decision-mechanisms 论文）

适用对象：Part A（诊断：决策使用了角色不可能知道的世界信息）+ Part B（微调学不会"何时用角色视角、何时用世界状态"，task-contrasted supervision 修复）。
范例论文简称：**Debate**（2402.06782）、**Physics**（2309.14316，Physics of LM 3.1）、**Steal**（2403.06634）、**Binding**（2310.17191）、**SimpleToM**（2410.13648）、**PBB**（2506.18777，Programming by Backprop）。
阅读范围：六篇均读了摘要、引言、Figure 1、章节结构、至少一个结果章节、结论/局限部分；相关工作和附录只看了位置与长度，没有逐字读。Debate/Physics/Steal 的原文由 PDF 转文本，章节标题和分栏顺序可能有少量错位，下面引用的句子都来自原文。

写作的总原则只有一条：**审稿人读完摘要和 Figure 1 就应该能复述我们的三个结论，每个结论带一个数字和一个限定条件**。其余规则都是为这一条服务。

---

## 1. 推荐结构（8 页正文）

### 1.1 范例共同在做的事（结构依据）

| 做法 | 谁在做 | 对我们的含义 |
|---|---|---|
| 标题 = 一个可检验的主张或一个被命名的对象 | Debate（"Debating with More Persuasive LLMs Leads to More Truthful Answers"）、PBB（"…An Instruction Is Worth 100 Examples…"）、SimpleToM（"Exposing the Gap Between Explicit ToM Inference and Implicit ToM Application"） | 标题里放"知道但不用"这个 gap 加上修复，不放方法缩写 |
| 摘要里有明确的"问题→设置→数字结果→一句限定" | Debate（"76% and 88% accuracy (naive baselines obtain 48% and 60%)"）、Steal（"under $20 USD"，"hidden dimension of 1024 and 2048"） | 摘要至少 3 个具体数字 |
| 引言末尾给编号的发现（findings），每条带数字 | Debate（三条 findings，每条含百分比）、SimpleToM（三条 bullet）、Physics（Result 1–7） | 用"发现"而不是"贡献"的口吻，因为我们不是新算法 |
| Figure 1 要么是主结果图，要么是一个带具体例子的任务示意图 | Debate（主结果柱状图，caption 第一句就是结论）、Binding（机制示意图）、SimpleToM（同一故事配三个问题）、Steal（SVD 奇异值图证明关键现象）、Physics（mixed training 曲线） | 我们的 Figure 1 用一个"同一角色、同一 wrapper、三种问题"的例子加上 Part A/B 的核心数字条形图，二者组合 |
| 章节标题或段首标签就是结论 | SimpleToM（"Frontier LLMs can infer mental states, but struggle to use it"、"Test-time interventions are not a panacea"）、Debate（"Insight 1: Debate helps LLM judges answer hard questions better than consultancy."）、Physics（"Result 2-3: BIO Pretrain + QA Instruction Finetune"，引言里有 "Instruct finetune ⇏ knowledge extraction (unless data augmented)"） | 小节标题写成完整的主张句 |
| 局限性写成单独一段或一句具体的反例，不写泛泛的"future work" | Binding（Sec. 5 标题就叫"Generality and Limitations"，明确给出一个使用 "direct binding" 的反例任务）、PBB（"execution remains less reliable than when instructions are provided explicitly in-context"）、Debate（"Discussion, Limitations & Conclusion"，另有 Impact Statement） | 局限性紧贴结果，写数字 |
| 相关工作短，并且每段以"与我们的区别"收尾 | Binding（Sec. 6，每段末"In contrast, our work…"）、PBB（Sec. 2，"In contrast, PBB involves…"）、Steal（Sec. 2 约半页，用来界定 fidelity 目标）、Debate（Sec. 5 在 Discussion 之前，很短） | 相关工作放在方法之前（短版）或结果之后，不超过 0.6 页，剩余放附录 |

### 1.2 标题

模式：`[现象名词短语]: [具体 gap] and [修复]`，不超过 15 个词。

- Good: `Role-Playing LLMs Know What the Character Knows but Act on the World State: Diagnosis and Task-Contrasted Fine-Tuning`
- Bad: `Towards Understanding and Improving Perspective-Taking in Role-Playing LLMs via Mechanistic Analysis`（"towards"、"understanding and improving" 没有信息量）

（来源：Debate 的主张式标题、SimpleToM 的 "gap between X and Y" 句式。）

### 1.3 摘要模板（约 170–200 词，7 句，每句一个功能）

1. **背景加问题（1 句，不用 "In recent years"）**：直接说 role-play 部署要求模型按角色所知行动，而真实决策会用到角色不可能知道的信息。（Debate、Steal 都在摘要第一两句就把问题定成一个"we ask"式问题。）
2. **我们做了什么（1 句）**：Part A 诊断设置：counterfactual access twins、6 个模型、预注册 held-out 测试。
3. **Part A 结果（1 句，带数字）**：x% 的 twin 对里决策随世界信息改变而角色访问权限不变；attention masking 把该效应降低 y 个百分点。
4. **Part B 设置与负结果（1 句）**：对"按角色信念行动"做微调，模型学到的是一个固定偏向，而不是何时切换视角，并在两个相反方向上失败。
5. **修复（1 句）**：task-contrasted supervision（同一 wrapper 下混合 action / world / belief 问题）。
6. **修复结果（1 句，带数字和范围）**：在 held-out wrapper 与 2 个自然 benchmark 上提升 a→b；2 个模型家族，预注册。
7. **限定（半句到 1 句）**：只在 X 规模、Y 类设置下检验；不声称对所有模型成立。（PBB 摘要末尾给出 "execution … remains less reliable than when instructions are given in-context"；Debate 摘要用 "encouraging empirical evidence" 而不是 "proves"。）

模板示例（数字为占位符，写作时必须替换成真实数字）：

> Role-playing models should act on what the character knows, yet we find that their decisions in 6 models change with facts the character cannot access (x% of counterfactual access twins). Masking attention to the inaccessible span reduces this effect by y points, which localises the leak to the context rather than to the persona prompt. Fine-tuning on belief-consistent actions does not fix this: it produces a fixed bias toward the character's view, and the model fails in the opposite direction when the world state is the right reference. We propose task-contrasted supervision, which asks action, world and belief questions under the same wrappers. On held-out wrappers and two natural benchmarks, it raises accuracy from a to b in two model families. All tests were pre-registered; we report one effect that did not replicate (c).

### 1.4 引言（5 段加一个 findings 列表，约 1.1 页）

| 段 | 功能 | 范例依据 |
|---|---|---|
| P1 | 问题与为什么重要，2–3 句，用一个具体角色例子起头，不要领域概述 | Binding 引言直接用 Alice/Bob 的 "Context/Question" 例子；SimpleToM 用 Pringles 例子；Physics 用 Lincoln 例子 |
| P2 | 现有工作缺什么：给 (i)(ii)(iii) 三个具体缺口，每个缺口对应我们的一个设计选择 | SimpleToM 的 "(i) limited diversity … (ii) explicit use of percept and mentalizing verbs … (iii) limited exploration of applied ToM" |
| P3 | Part A 做法加主要数字（1 个设计原则句：access twin 如何隔离"访问权限"与"世界事实"）| Debate 用 "information-asymmetric" 一句话解释设置；Steal 先界定威胁模型 |
| P4 | Part B：负结果加修复加数字 | PBB 引言用 "We empirically demonstrate that the local objective … does not, in isolation, incentivise…" 把负结果放在引言前部 |
| P5 | 范围与限定一段：我们没有做什么 | Debate 引言末 "Although greater access to information is only one way in which future models may be stronger …"；Steal 的 Responsible disclosure 段 |
| 列表 | "Our findings are as follows:" 加 3–4 条，每条一句结论加一个数字 | Debate、SimpleToM。不叫 "contributions: we propose a novel…" |

注意：Physics 的引言把 Result 1–7 都写进引言（每条一句话加符号 ⇏/⇐⇒ 概括）。我们不需要 7 条，但 3–4 条必须在引言中一次性给全，不让读者等到第 5 节。

### 1.5 章节计划

1. Introduction（1.1 页）
2. Setup（0.8 页）：任务形式化；术语只在这里定义一次（见 2.4）；access twin 的构造；6 个模型；预注册协议一句话（细节放附录）
3. **Part A. Decisions use information the character cannot access**（1.8 页）
   - 3.1 "Models change their action when only the world state changes"（主结果，Figure 2）
   - 3.2 "The effect is localised to attention on the inaccessible span"（masking）
   - 3.3 "The effect holds on held-out tests" 与不成立的部分（见第 4 节）
4. **Part B. Belief fine-tuning teaches a bias, not a switch**（1.5 页）
   - 4.1 "Fine-tuning on belief actions fails in two opposite directions"
   - 4.2 "Task-contrasted supervision fixes both directions on held-out wrappers"
   - 4.3 "The fix transfers to natural benchmarks"
5. Related Work（0.5 页，每段末写"与本文区别"）
6. Discussion and Limitations（0.5 页）
7. Conclusion（3–4 句，不重复摘要）
附录：每个模型每个设置的完整表、预注册文本、prompt、失败/不显著结果、judge 审计。

这个顺序参考 SimpleToM（设计→结果→相关工作→结论）和 Binding（先建立现象，再给结构，再单独一节 generality and limitations）。Debate 把相关工作放在结果之后、Discussion 之前，同样很短。

---

## 2. 风格规则（中文说明，英文示例）

### 2.1 精确主张加数字加范围

每条主张三要素：量、比较对象、适用范围。Debate 的写法 "non-expert human judges achieve 88% and non-expert LLM judges achieve 76% accuracy with debate, where naive performance is 60% and 48% respectively" 是标准样板。

- Bad: `Models significantly rely on world information when acting as characters.`
- Good: `In 6 models, the action changed in 41–73% of access twins when only the character's access to a fact changed (chance-corrected baseline: 4%).`
- Bad: `Our method greatly improves generalisation.`
- Good: `On held-out wrappers, task-contrasted supervision raises belief-consistent accuracy from 58% to 81% (Qwen) and from 61% to 79% (Llama); the single-task baseline stays at 59% and 62%.`

数字必须全部来自结果文件，上面是格式示例。

### 2.2 一段一个观点，段首是主题句，段尾是证据或限定

结果段的标准构造（SimpleToM 5.1、PBB 5.1 都是这样）：**段首标签或主题句（主张）→ 数字证据 → 一句解释或对比 → 一句 caveat**。

> **Opposite failure directions.** Fine-tuning on belief actions pushes the model toward the character's view regardless of the question: on world-state questions it drops from 94% to 62%, while the unfine-tuned model errs the other way (Table 2). Both errors are consistent with a model that learned a fixed preference rather than a rule about when each view applies. We only test two families, so we do not claim the same split in larger models.

- 主题句放结论，不放"we now turn to"一类导航句。
- 一段超过 8 句就拆。
- 允许在结果段首使用加粗的 run-in 标签（SimpleToM 5.1 的 "Mental state (MS) question:"、PBB 的 "Role of curricula."、Binding 的 "Generality of binding ID vectors."），但每段最多一个，并且不要在正文中间再加粗。

### 2.3 局限性与 hedge 的写法

范例 hedge 的方式是**具体**而不是语气词：

- PBB："While PBB induces executable behaviour, it remains less reliable than explicitly conditioning the model on the instruction in-context." 先给结论，再给可量化的短板。
- Binding：给出反例任务而不是写 "may not generalise"。
- Debate："encouraging empirical evidence"，不写 "we prove"；Impact Statement 里写明误用风险。
- SimpleToM 对解释性语句用 "suggests"："This large inconsistency suggests that…"，对数字不用 hedge。

规则：**数字不 hedge，解释才 hedge；hedge 只用 suggests / is consistent with / in our setting；每个 hedge 后面跟一个具体范围。**

- Bad: `This might potentially indicate that models may struggle with perspective-taking in some cases.`
- Good: `This is consistent with a fixed bias toward the character view; we did not test whether it also holds above 14B parameters.`

### 2.4 术语：定义一次，全篇不变

每个术语只用一个名字，在 Setup 里用一句话定义，之后不换同义词。Binding 的 "binding ID" 全文一致，PBB 的 "Proactive/Retroactive PBB"，SimpleToM 的 "explicit ToM" vs "applied ToM" 都是这样。

我们需要固定的词（建议，写作时先在文件顶部建词表）：access twin、world-state action、belief action、wrapper、task-contrasted supervision、leak（一个定义）。不要在同一论文里交替使用 "leakage / contamination / bleed-through"、"belief question / perspective question / character question"。

- Bad: `The model leaks world facts… this contamination… the bleed-through…`
- Good: `We call an action a leak when it changes with a fact that the twin's character cannot access. All leak rates below use this definition.`

### 2.5 图表 caption 写发现

Debate Figure 1 的 caption 以 "Across all judges, using debate helps to answer questions better than baselines." 开头，然后才交代设置。SimpleToM Table 3 的 caption 以 "In general, none of these interventions is sufficient to close the gap…" 结尾。

模板：`Figure N. [一句话结论，含数字]. [设置一句话：什么在 x 轴，误差条是什么，n 是多少]. [如有例外，说明]`

- Bad: `Figure 2. Results of the attention masking experiment on six models.`
- Good: `Figure 2. Masking attention to the inaccessible span cuts the leak rate in all six models (mean 52% → 17%). Bars show leak rate over 400 access twins; error bars are 95% bootstrap CIs. The reduction is smallest for Model F (9 points).`

### 2.6 实验协议句：一句说明，细节放附录

正文每个实验只写：数据多少、模型哪些、指标是什么、基线是什么。Debate 在方法里用 "We run protocols for three rounds. For ablations … see Appendix A.8." 这种指针句；Steal 把推导移到附录，正文只放 Lemma 和 Table 1。

### 2.7 引言和摘要之外，不用 "novel / first / state-of-the-art"

Steal 敢写 "the first model-stealing attack that extracts precise, nontrivial information from black-box production language models"，因为它有 under $20 的成本数字和对 OpenAI 的确认。我们没有这类可核实的"首个"，不要写。SimpleToM 写 "the first dataset of its kind testing both explicit and applied ToM" 是做 benchmark 的论文，我们不是。

---

## 3. AI 痕迹清单（含改写）

原则：这些都是**密度问题**，单独出现一次不算错。范例论文里也有破折号和 bold 标签（SimpleToM 摘要用了多处破折号；PBB 和 Binding 用 run-in 粗体标签）。判断标准是：把句子删掉后论证有没有损失，没有就删。写完后全文检索下面每一项，每项压到 0–2 处。

| # | 痕迹 | 为什么像 LLM | 改写前 → 后 |
|---|---|---|---|
| 1 | 破折号过多（全文 >10 处） | LLM 用破折号替代逗号、冒号、括号 | `The model — despite being told otherwise — acts on the world state.` → `The model acts on the world state even when told not to.` |
| 2 | "delve / underscore / pivotal / landscape / tapestry / realm / intricate / multifaceted" | 高频 LLM 词 | `We delve into the intricate landscape of persona fidelity.` → `We measure how often the model keeps to the persona.` |
| 3 | 填充副词 "crucially / notably / importantly / interestingly / it is worth noting that" | 不含信息 | `Importantly, the effect persists for all models.` → `The effect persists for all six models.` |
| 4 | 三连并列（tricolon）"robust, scalable, and generalizable" | 凑节奏，三项通常没有各自证据 | `Our method is simple, effective, and general.` → `Our method needs no extra data beyond the three question types and works in two model families.` |
| 5 | "not only … but also"、"not just X, it is Y" | 修辞对仗 | `The fix not only improves held-out accuracy but also transfers to natural benchmarks.` → `The fix improves held-out accuracy (58→81%) and transfers to two natural benchmarks.` |
| 6 | 正文里的反问句 | 论文正文几乎不用；Debate/Steal 的 "we ask" 只出现在摘要或引言 1 次 | `So why do models fail? The answer lies in the training signal.` → `The training signal contains only belief-consistent actions, so the model has no cue for when to switch views.` |
| 7 | 正文中间的粗体伪标题（**Key insight:**、**Takeaway:**）和大段 emoji/符号强调 | 排版而不是论证。范例仅在结果段首用 run-in 标签 | `**Key insight:** the model ignores access.` → 删标签，写成主题句 `The model ignores access when the world fact is salient.` |
| 8 | 正文用项目符号列方法或结果 | 范例只在引言 findings 列表和少量设置枚举用列表 | 把 5 条 bullet 的结果写成 2 个段落，每段一个主题句 |
| 9 | 对称句对 "On one hand … on the other hand …"、"X is Y, while Z is W" 反复出现 | 假平衡 | `Fine-tuning helps with belief questions, while it hurts world questions.` → `Fine-tuning raises belief accuracy by 22 points and lowers world-question accuracy by 32 points.` |
| 10 | 通用开头 "In recent years, LLMs have achieved remarkable success…"、"With the rapid development of…" | Debate/SimpleToM 的引言首句都直接说具体问题（"Most existing approaches to align LLMs rely on…"、"As LLMs are now regularly used as conversational agents, it is critical that…"） | `In recent years, role-playing LLMs have attracted growing attention.` → `Role-playing systems are deployed as game NPCs that should act on what their character believes.` |
| 11 | 夸大形容词 "striking / remarkable / dramatic / significantly（无统计检验）/ substantial" | 没有数字 | `We observe a striking drop.` → `Accuracy drops from 94% to 62%.` 若用 "significant"，必须给检验和 p 值或 CI |
| 12 | "we demonstrate / showcase / highlight / unveil / shed light on" | 动词夸张。范例用 "we find / we show / we introduce / we investigate" | `We showcase that models leak.` → `We find that models leak.`（只有做了因果干预才写 show） |
| 13 | 段尾总结句重复上一段（"In summary, these results show that…"、"Overall, this highlights the importance of…"） | 凑段落长度 | 删除。如果确实需要过渡，只写下一步要回答的具体问题，如 `We next test whether masking removes the effect.` |
| 14 | 空洞的意义句 "This has important implications for the safe deployment of role-playing systems." | 无信息 | 改成具体含义：`A game NPC that acts on facts it cannot know will break quest logic that depends on hidden information.` |
| 15 | "plays a crucial role / serves as a testament / a comprehensive study / a systematic investigation" | 自我评价 | `We conduct a comprehensive evaluation of 6 models.` → `We evaluate 6 models on 3 test sets.` |
| 16 | 每段长度、每句长度高度一致；每段都以 "This" 开头 | 节奏单一 | 混合短句与长句，主语多样化；用具体名词代替 "This" |
| 17 | 括号中大量 "e.g." 列举，每个概念配 3 个例子 | 堆例子 | 保留 1 个最有代表性的例子（Binding 全文用 Alice/Bob 一个例子到底） |
| 18 | 过度礼貌或对冲："may potentially", "could possibly", "to some extent" | 双重 hedge | 见 2.3；保留一个 hedge 并给范围 |

**自查流程（建议脚本化）**：写完后对 tex 文件做关键字 grep（`—`、`delve`、`crucial`、`notably`、`importantly`、`not only`、`showcase`、`In recent years`、`\textbf{`、`itemize`），统计每项出现次数；再随机抽 5 段，检查每段的第一句是否是主张、最后一句是否是证据或限定。

---

## 4. 预注册结果与局限的写法

### 4.1 预注册结果

1. **先说预注册了什么，再说结果。** 在 Setup 里一句话：`Hypotheses, test sets, metrics and pass criteria (M1–M4) were fixed before the held-out test was run; the document is in Appendix X and was committed on [date].` 不使用 "rigorous" 这类形容词，事实本身就是证据。
2. **一次运行的测试，就写"run once"。** 不要写 "we found that"，写 `The test was run once; Table 3 reports all four criteria.`
3. **通过和不通过都放进主表。** 用 pass/fail 列，不通过的也写在正文。Binding 的 "direct binding" 反例、PBB 的 "less reliable than in-context" 都是把不利结果放在正文的例子。
4. **区分三类结果并在文字里分别标注**：(a) 预注册并通过；(b) 预注册但未通过；(c) 探索性，事后加入。(c) 在文字中明确写 `exploratory`，不得和 (a) 同等表述。
5. **预注册不等于因果。** Part A 的因果结论只来自干预（attention masking），不来自预注册本身。写 `The test confirms the predicted direction; the intervention shows the effect is mediated by attention to the span.`
6. **偏差与调整披露。** 偏离预注册的每一处（模型替换、样本剔除、judge 更换）列表放附录，正文一句 `We deviated from the plan in N places (Appendix X); none changes a pass/fail outcome.`（前提是这句成立。如果有改变结论的偏离，必须直接说。）
7. **held-out 的定义写具体**：held-out 指什么（wrapper 模板、角色、场景，哪一维是新的），避免只写 "held-out"。
8. **用区间而不是 p 值叙事。** 给 95% CI 或 bootstrap 区间，写清重采样单位（twin 对、场景、模型）。

示例：

- Bad: `Our rigorous pre-registered experiments conclusively demonstrate that the method works across settings.`
- Good: `On the pre-registered held-out wrappers, the method passes all four criteria in both model families (Table 3; the test was run once). Gains on the natural benchmarks are smaller (+4.1 and +2.7 points) and their CIs include 0 for one family.`

### 4.2 局限性（Discussion 里一节，0.3–0.5 页）

写法参考 Binding（具体反例）、PBB（可量化短板）、Debate（Impact Statement 单独写误用）。结构：每条局限一段，**限制是什么 → 证据 → 对结论的影响范围**。

建议覆盖：
- 模型规模和家族：只测 6 个（Part A）与 2 个家族（Part B）；不声称对更大或闭源模型成立。
- 构造性：twin 与 wrapper 是我们构造的，自然分布上的比例未知；自然 benchmark 上的提升幅度小于 held-out wrapper（如实写）。
- 机制范围：attention masking 证明了 attention 路径的因果作用，未证明它是唯一路径；没做 circuit 级解释。
- judge：说明 judge 审计结果（已用两个闭源 API 和自己的盲标子集校验）和剩余的不一致率。
- 修复的代价：对其他能力的副作用（若有测量就写数，没测量就写 `not measured`）。
- 部署含义：不写 "can be deployed"，只写 "the intervention changes the measured behaviour in these settings"。

示例：

- Bad: `Limitations: Our work has some limitations. Future work could explore more models and settings.`
- Good: `Part B is tested on two model families at 7–8B scale. The fix could fail if the failure mode depends on scale, and we have no evidence either way. On natural benchmarks the gain is 2.7–4.1 points, well below the 21-point gain on held-out wrappers, so we read the wrapper result as an upper bound for natural settings.`

### 4.3 不夸大的检查表

- 每个 "we show" 后面是否有一个数字和一个比较对象？
- 每个 "robust / general / consistently" 是否对应 ≥3 个模型或设置，并且正文列出了例外？（项目 memory 中的规则：pilot 需要 ≥3 家族、≥2 个 prompt 改写；写作时同样用这个标准限定 "robust"。）
- 标题和摘要里的最强动词，是否被第 3–4 节的最弱证据支持？以最弱证据为准降级措辞。
- 是否把 "模型在我们的测试里表现出 X" 写成了 "模型 X"？

---

## 附录：六篇范例逐篇记录

### A. Debate（2402.06782，ICML 2024 best paper）
- **标题模式**：主张式。"Debating with More Persuasive LLMs Leads to More Truthful Answers"，因果动词 leads to。
- **摘要逐句**：(1) 背景：对齐依赖人工标注；(2) 问题升级：模型会超过人类，评估者变成非专家；(3) "we ask: can weaker models assess the correctness of stronger models?"；(4) 类比设置（专家有信息，非专家没有）；(5) 方法 debate；(6) 数字结果 "76% and 88% accuracy respectively (naive baselines obtain 48% and 60%)"；(7) 第二个发现：优化说服力；(8) 结论用 "encouraging empirical evidence"。无单独限定句，限定在结论一词里。
- **引言段落角色**：P1 对齐为何需要无标签监督；P2 scalable oversight 范式与 debate 的来源；P3 设置（信息不对称，quote tool）；P4 引入 persuasiveness 指标；然后 "Our findings are as follows:" 三条编号发现（各含数字）；段尾一句范围限定 "Although greater access to information is only one way in which future models may be stronger…"。
- **贡献陈述**：编号 findings，每条以粗体主张句开头，后接数字。
- **Figure 1**：主结果图（各 judge 在各协议下的准确率）。Caption 首句即结论，末句给次要结论和 "suggesting limitations of current LLMs"。
- **章节标题**：描述性（"Results with Language Model Judges"），但每段以 "Insight N: [完整主张句]." 起头，主张在段内。
- **结果段构造**：Insight 标签（主张）→ 设置一句（测试集、采样）→ 数字（"75.6% vs 92.5%"）→ 解释。
- **hedge 与局限**：合并节 "Discussion, Limitations & Conclusion"，另有 Impact Statement 说明误用风险；附录有逐次实验日志（数据版本、实验日期），体现透明度。
- **相关工作**：Sec. 5，约 1 页内，位于结果之后、Discussion 之前，以引用串联为主。

### B. Physics of LM 3.1（2309.14316，ICML 2024）
- **标题模式**：系列名加部分编号加主题名，"Part 3.1, Knowledge Storage and Extraction"。系列品牌代替主张。
- **摘要逐句**：(1) LLM 能存储知识；(2) 问题 "do they answer … based on exposure to similar questions (cheating), or by genuinely learning to extract"；(3) 方法：受控传记数据集；(4) 发现：提取能力与数据多样性强相关；(5) 无增强则 0%；(6) 探针解释；(7) 给行业的两条建议。
- **引言**：P1 人类记忆类比并定义研究对象；P2 区分 "memorization of knowledge" 与传统 memorization（定义术语）；P3 核心问题单独成行；P4 先前工作缺口；P5 提出受控合成数据；然后用 "Result 1 … Result 7" 列表，每条一句加符号（⇏、⇐⇒）；"Practical Implications"；"Related Work" 作为 1.1 小节放在引言内。
- **贡献陈述**：Result 编号，结论式标题，如 "Instruct finetune ⇏ knowledge extraction (unless data augmented)"。
- **Figure 1**：mixed training 的准确率与 loss 曲线（数据图，不是示意图）。
- **章节标题**：以 "Result N:" 起头，即结论式 ("Result 6: Celebrity Can Help Minority")。
- **结果段**：设定（微调数据比例 p）→ 现象（0% 或接近 0）→ 对比（增强后明显提升）→ 对结论的符号总结。
- **hedge 与局限**：正文几乎无单独局限节；结论里写 "Using synthetic data allows for greater control"，以受控性代替普适性声称。
- **相关工作**：嵌在引言（1.1），按主题加粗标签，每段结尾说明与本文发现的差异。长度中等，另有附录。

### C. Stealing Part of a Production Language Model（2403.06634，ICML 2024 best paper）
- **标题模式**：动作加对象，"Stealing Part of …"，"Part of" 本身是范围限定。
- **摘要逐句**：(1) "we ask: how much information can an adversary learn…"；(2) 领域定义；(3) "We introduce the first model-stealing attack that extracts precise, nontrivial information…"；(4) 具体做了什么（恢复 embedding projection layer）；(5) "For under $20 USD…ada and babbage"，隐藏维度 1024 和 2048；(6) gpt-3.5-turbo 的维度及 "under $2,000" 估计；(7) 防御与未来。
- **引言**：P1 模型保密现状（引官方技术报告原文）；P2 API 暴露了什么；Contributions 段（做了什么、为什么有用的 First/Second/Third/Finally）；有效性与成本数字；**Responsible disclosure 段**放在引言里，写明与 OpenAI 的协作和删除数据。
- **贡献陈述**：一整段叙述加 "First…Second…Third…Finally" 的理由列表，不是 bullet；每个数字都可核验（MSE 10^-4、$200）。
- **Figure 1**：奇异值图（Pythia-1.4b），直接展示关键现象（hidden dimension 处断崖），解释核心思想，不是系统示意图。
- **章节标题**：描述性（"Extraction Attack for Logit-Vector APIs"），Table 1 用 "Motivation" 列解释每个设置为什么存在。
- **结果段**：形式化引理加 Table 2 数值，"The results are in Table 2. As a point of reference…"。
- **hedge 与局限**：Future Work 开头 "We are motivated … not because we expect to be able to steal an entire production transformer model bit-for-bit"，主动限定目标；Defenses 一节直接写防御与代价；结论两段，措辞克制 "existence proof"。
- **相关工作**：Sec. 2，约半页，用来界定目标（accuracy vs fidelity），位于方法之前。

### D. How do Language Models Bind Entities in Context?（2310.17191，ICLR 2024）
- **标题模式**：一个问题（"How do … ?"），对象是被命名的机制。
- **摘要逐句**：(1) 为什么需要 binding；(2) 用 "green square / blue circle" 例子；(3) "We analyze LM representations and identify the binding ID mechanism"；(4) 机制在 Pythia 与 LLaMA 全部足够大的模型中出现；(5) 因果干预证明；(6) binding ID 向量形成连续子空间；(7) "Overall, our results uncover … providing a step towards"（定位为 "a step"）。
- **引言**：P1 LM 推理机制未知，动机；P2 binding 的定义，人类心理学类比；P3 Alice/Bob 的 context-question 例子；P4 "Overall, our key technical contribution is the identification of a robust general mechanism…"，指向 §3、§4、§5；最后 "Finally, we qualify our findings by showing that despite their ubiquity, binding IDs are not universal"，引言内就给反例。
- **贡献陈述**：一段叙述，每个主张后指向章节号，不用列表；声明开源代码数据。
- **Figure 1**：机制示意图，用同一个 Alice/Bob 例子，caption 把机制讲成可复述的 3 句话。
- **章节标题**：名词性（"Existence of Binding IDs"、"Structure of Binding ID"），小节用性质名（"Factorizability of Activations"、"Position Independence"），每个性质对应一个预测，先预测后验证。
- **结果段**：假设→预测→干预设计→数字（"Accuracy is consistently high…"）→基线（Zeros、Random，"Both lead to chance accuracy"）。
- **hedge 与局限**：Sec. 5 "Generality and Limitations of Binding ID"，用 "our mechanism is not fully universal" 并指向附录 §E 的反例任务。
- **相关工作**：Sec. 6，约 1 页，4 个粗体标签段，在 Conclusion 之前；每段以 "In contrast, our work…" 收尾。

### E. SimpleToM（2410.13648，ICLR 2026）
- **标题模式**：基准名加冒号加 "Exposing the Gap Between X and Y"，gap 就是主张。
- **摘要逐句**：(1) ToM 被越来越多地测试；(2) "Yet most evaluations stop at explicit belief attribution"；(3) "We introduce SimpleToM"；(4) 轴一：多层 ToM；(5) 轴二：日常场景；(6) 例子故事和三个问题；(7) "Experiments reveal a striking gap"；(8) "This exposes a critical fragility"；(9) 机会与展望。摘要偏长，含大量形容词，对我们是反例（"striking"、"critical"、"surprising"）。
- **引言**：P1 为什么要推理他人信念（具体失败例）；P2 ToM 要求多视角；P3 先前工作三个缺陷 (i)(ii)(iii)；P4 目标与问题层级；P5 数据集规模（1147 stories，3441 questions）与结果概述；然后三条 bullet "contributions and findings"；开源声明。
- **贡献陈述**：3 条 bullet，第 2、3 条是发现（"decoupled capabilities"），非方法。这是与我们最接近的格式。
- **Figure 1**：任务示意图，同一故事配三类问题（explicit / behavior / judgment），带具体选项，caption 逐一解释 (a)(b)(c)。
- **章节标题**：设计部分名词性；结果部分是主张句（"Frontier LLMs can infer mental states, but struggle to use it"，"Not all scenarios are made equal"，"Test-time interventions are not a panacea"）。
- **结果段**：每个问题类型一个加粗 run-in 标签；然后 "GPT-3.5 (36.5% accuracy)"，"o1-preview … (84.1%)"；"at least a 30% performance drop"；脚注给置信区间方法。解释句用 "This large inconsistency suggests that…"。
- **hedge 与局限**：结论本身写 "Our analyses reveal a jarring gap"，语气强；干预节标题 "not a panacea" 用于避免把 prompt 修复说成解决；Ethics statement 单独列出；persona 注入放在附录 P。
- **相关工作**：Sec. 6，在结果之后，约 1 页，另有附录对比表。

### F. Programming by Backprop（2506.18777，ICLR 2026）
- **标题模式**：命名方法加冒号加量化口号 "An Instruction Is Worth 100 Examples"。
- **摘要逐句**：(1) 现状：LLM 从示范学行为；(2) 缺口：大量数据是声明式的；(3) "We introduce PBB: a training regime that…"；(4) 比喻解释；(5) 核心原则（把"学习指令如何映射到行为"和"内化新指令"分开）；(6) 两个课程；(7) 受控实验，两个领域，优于同质混合；(8) "Crucially, PBB is highly sample efficient, with a single instruction substituting for up to 100 execution examples"；(9) 限定 "Though execution … remains less reliable than when instructions are given in-context"；(10) 含义（数据治理与安全）。
- **引言**：P1 声明式 vs 演示式数据与人类类比；P2 in-context 指令 vs 内化；Figure 1 方法示意；P3 "We empirically demonstrate that the local objective… does not, in isolation, incentivise learning"（负结果前置）加先前工作定位；P4 引入 PBB；P5 两个课程（proactive/retroactive）；P6 实验概述与指向节号；P7 限定（可靠性不如 in-context）和扩展趋势。无 bullet 贡献列表，用叙述加图指针。
- **贡献陈述**：叙述式，主张加 "(Figure 2)" "(Section 5.1)" 指针；Figure 2 单独展示头条结果（1 条指令约等于 100 个示例）。
- **Figure 1**：方法示意（两阶段课程）；Figure 2：头条数字；Figure 3：6 个子图，caption 逐子图写结论（"Upper Left: …"）。
- **章节标题**：Sec. 5 下的小节是领域名（"PBB for Algorithmic Execution"），主张放在段首 run-in 标签："Role of curricula."、"Reliability and implicit execution."、"Retroactive PBB: RL vs. SFT."
- **结果段**：标签 → "We find that simply including instructions in the training data is insufficient…"（先给负结果）→ 消融证明（stage ablation）→ 数字（"37% average execution accuracy"）→ 限定（"less reliable than…"）。
- **hedge 与局限**：用 "noisily"、"limited ability"、"remains less reliable" 这类带内容的限定词；无独立 Limitations 节，限定散在摘要、引言、结论；有 Reproducibility Statement。
- **相关工作**：Sec. 2 放在方法之前，约 1 页，按主题分粗体标签段，每段以 "In contrast, PBB…" 或 "PBB differs in that…" 收尾。与我们最近的体裁：训练迁移发现，主张是"需要什么训练结构才能让行为迁移"，与 task-contrasted supervision 的论点平行。

---

## 5. 每个范例对我们最直接的一条借鉴

1. Debate：Figure 1 + caption 首句写结论；findings 带数字；Insight 句式。
2. Physics：引言一次性列出全部结果，用一个符号总结每个因果链；用受控设置换取普适性克制。
3. Steal：可核验的成本/规模数字；主动说明目标与不目标；伦理/披露段放在引言。
4. Binding：一个贯穿全文的例子；每个机制属性对应一个预测与干预；单独一节写限定并给反例。
5. SimpleToM：主题最近；三条 findings 的格式；结果节标题写成主张；"not a panacea" 式的修复局限。注意其摘要形容词偏多，不要模仿。
6. PBB：体裁最近；把负结果（简单加入指令不够）前置到引言；用 "less reliable than X" 写限定；Figure 2 放头条数字。
