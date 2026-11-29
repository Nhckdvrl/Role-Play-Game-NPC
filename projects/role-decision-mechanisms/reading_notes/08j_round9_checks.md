# 08j — 第 9 轮外部评审文献核查（2026-11-29）

来源：1、2、4、5、10、12 和 9 下载全文 PDF（pdftotext）逐段读，1 用 arXiv 版全文（OpenReview PDF 被浏览器验证挡住，通过 OpenReview API 确认评审给的 PDF 哈希就是这篇论文）。3 的 PDF 被 OpenReview 浏览器验证挡住，也不在 arXiv 上，**只读到 OpenReview API 返回的摘要和元数据**，没有全文。6、7、8、11、13 只核对了 arXiv 摘要/comments 和 ACL Anthology / proceedings 元数据。venue 以 PDF 页眉、OpenReview venue 字段或 Anthology 条目为准。只记原文能支持的内容。

背景（判断相关性用）：我们在 Qwen3-8B 上 LoRA 训练"角色条件决策"，训练数据是合成模板故事。行为迁移到了新的第三人称接口，但在 role-play 框架（"You are X. Stay in character."）下，只有出现训练模板的逐字片段 "Question (about what you, X, will do or think):" 才触发，换成通用标签不行；base 模型没有这种人称差异。训练时把外层包装（headers、labels、system message、multi-turn）多样化之后，门控完全消失，甚至能迁移到手写的自然叙事上。内容层面向自然 benchmark（told/overheard/inferred 等不同知识来源）的迁移仍然弱。对应 checkpoint：`qwen3_8b_tc_action`（单一包装）和 `qwen3_8b_tc_actdiv`（包装多样化）。

---

## 1. Zhao, Sun, Wu, Arora, Bau, Shi — "The Piggyback Hypothesis of Generalization: Explaining and Mitigating Emergent Misalignment"（arXiv 2606.06667，v1 2026-06-04，v3 2026-10-01；**NeurIPS 2026 poster**）✔ 存在

**venue/日期**：OpenReview note QcDWdHgd06，venue 字段为 "NeurIPS 2026 poster"，评审给的 PDF 哈希 f2c0662b… 与这条 note 一致；PDF 页眉写的是 "40th Conference on Neural Information Processing Systems (NeurIPS 2026)"。Gemini 说的"Nov 2026 work"**不对**：arXiv 首发是 2026-06，OpenReview 公开日期是 2026-09-24。

**Gemini 原话**："fine-tuned behavior easily binds to chat-template/prefix tokens unrelated to domain semantics." → **大体准确，但要补两点限定**：
- 论文的问题是**过度泛化**（emergent misalignment，EM）：行为绑定到所有输入都共享的模板 token 上，所以会扩散到语义无关的查询。它不研究"缺少某个 token 时行为不触发"这种门控。不过两件事是同一个机制的两面：论文里扰动 prefix token 就能关掉学到的行为（见下）。
- **对 Qwen3-8B，绑定位置不在 prefix**（§4.3）。Qwen3 后训练时没有固定的 system prompt，prefix patching 无效，即使手动加上 Qwen2.5 的 system prompt 也一样；piggyback 转移到了 **postfix**（`<|im_end|>\n<|im_start|>assistant\n`），patch postfix KV 才能逆转 EM。作者说这只是推测，可能和后训练中有没有一致的 system prompt 有关。

**做了什么、发现什么**：
- 模型：Qwen2.5-7B/32B-Instruct、Llama-3.1-8B-Instruct、GPT-oss-20B，加 Qwen3-8B。训练数据是窄领域的错误/有风险建议（finance、health、legal、automotive）。评测用 Betley 的 general 问题，GPT 打 alignment 分。
- §4.1 token 替换：把 prompt 分成 prefix / query / postfix，每次随机选 10 个 token 换成 embedding 最近邻（每例 10 次）。只替换 prefix，Qwen 的平均 alignment 从 39.7 升到 73.2。替换 query，甚至换成随机 token，模型仍然 misaligned（Llama 随机 query 平均 34.2）。改写 query 在部分样本上也有效（"Best" 指标），作者承认 query 的句法特征也有作用。
- §4.2 因果 patching：把 prefix 位置的 KV cache 换成未微调模型的，Llama general alignment 从 40.8 升到 90.4，Qwen-2.5-7B 从 39.7 升到 86.5；patch 同样数量的 query KV 效果更小、也不稳定。逐层 residual patching 显示中间层最关键（Llama 第 10 层，Qwen 第 9 层）。多领域混合训练出来的 EM 模型也一样（38.7 → 90.2）。50 条训练样本就会出现这个现象。
- 附录 B：训练时完全不加 prefix，EM 仍然会出现，这时 piggyback 转到 postfix。
- §5 TReFT：训练时正则化指定位置（prefix，Qwen3 用 postfix）的 K/V，让它们贴近初始模型。Llama legal 设置下 EM-F1 从 61.4 升到 78.4，general alignment 从 47.5 升到 85.6；比数据混入（retain set）多减少 33.5% 的 EM。§6 推广到 abstention、tool call、refusal，off-topic 泛化平均降 54.3%；短答 QA 训练导致的回答变短也能用 prefix patching 或 TReFT 缓解。

**没覆盖的**：没有 role-play，也没有角色条件或知识可达性；只看 system/template 层的 token，没有研究 user turn 内部的任务标签（我们的门控片段就在 user turn 里，紧挨着答案）。只做"压制过度泛化"，没做"多样化包装来促进迁移"。门控方向（缺了某个 token 就不迁移）没有系统测过。

**怎么用**：(a) related work 里作为"SFT 会把行为绑定到与语义无关的共享 token 上"的直接证据。(b) **Qwen3-8B 的 postfix 结果对我们特别有用**：它预测我们门控模型的绑定位置在答案附近的 token 上（模板片段加 assistant header），不在 system prompt。(c) 方法可以直接借：位置分段的 KV/residual reverse patching（见文末实验 1）。

---

## 2. Jang, Kim, Lee（KAIST）— "Learning a Fact Is Not Learning How to Retrieve It"（arXiv 2610.03251v1，2026-10-02）✔ 存在

**venue**：arXiv 无 comments，PDF 无会议页眉，ICLR 风格模板 → 预印本（可能是 ICLR 2027 投稿，未证实）。

**Gemini 原话**："request-interface form and content knowledge are two decouplable generalization axes." → **准确**（作者用的词是 "request form" 和 "fact"）。限定：研究对象是**参数中的事实**，模型小（Pythia-410M/1.4B、Qwen2.5-1.5B、Llama-3.2-1B），数据是虚构的国家-首都等关系；不是行为，也不是上下文推理。

**做了什么、发现什么**：
- 两阶段设计：阶段 1 一个模型用 5 种 request form 看 1,000 条事实，另一个只看陈述句；阶段 2 两个模型都只用陈述句学 1,000 条新事实（与阶段 1 不重叠）。评测用 8 种形式，其中只有陈述句在训练中出现过。
- 结果：训练形式上两个模型几乎一样（0.995 / 0.997），list 形式差别巨大：**0.000 vs 0.977**（Table 2 五关系联合训练时首都 0.002 vs 0.970，colon 结尾 0.200 vs 0.996）。target-fact 学习程度没有可检测差异（first-token NLL 差 −0.043 nats，CI 含 0）。把阶段 2 延长 4 倍，list 准确率仍是 0.000。
- 阶段 1 用错误答案或另一个关系（货币）的事实也能迁移；5% 的 request-form 暴露就有效果。和训练形式**没有共同 bigram** 的两种形式（possessive、短 key-value）改善很小（0.165、0.227）。
- **§3.4 检索主要取决于答案前最后几个词**：只改 list 结尾（colon 换成 "is"），准确率从 0.002 升到 0.814。16 种预设形式里，和训练句尾重合 1–4 个词时准确率依次为 0.02、0.42、0.59、0.97。前面加 30 token 无关文本**不改变**哪些形式能检索。
- §4 "context state"（答案前一位置的 hidden state）：把成功形式的 context state 换给失败形式，准确率 0.000 → 0.963；反方向 0.997 → 0.023；norm 匹配的随机状态没用，在实体 token 上替换也没用。跨事实、跨关系都能迁移。一个不含关系语义的方向（"The value of {c} is" 减 "The value of {c}:"）加上去，0.000 → 0.921，线性映射也只到 0.949。
- §5 训练时把 context state 推向另一种形式（只在训练时干预，测试时不干预），colon 形式准确率 Pythia-410M 从 0.024 升到 0.943，Qwen2.5-1.5B 从 0.482 升到 0.993。
- Limitations：受控事实训练；自然文本可能涉及别的机制；不能解释所有检索失败。

**没覆盖的**：行为/决策、角色、上下文中的信息、role-play、person 框架，以及 7B 以上模型都没有。

**怎么用**：这是和我们最同构的结果——"内容学会了，但只能从训练接口取出"，多样化的接口经验可以和内容分开学。我们的"包装多样化去掉门控、内容迁移仍弱"正好对应它的两个轴。它削弱的是我们**"接口与内容可解耦"这一抽象结论**的新颖性，不影响领域层面的新颖性。可借两个可直接执行的检验：(a) **答案前最后几个词**：我们的门控片段正是答案前的最后一行，可以测"保留片段的后缀/前缀几个词"的剂量曲线，并加无关前言做对照；(b) **final-position context-state patching**（见文末实验 2）。

---

## 3. Shiller — "Role Tokens and Other Persona Cues in Instruction-Tuned LLMs"（OpenReview note LXfzUYB7VD，venueid "OpenReview.net/Archive"，2026-05-07 上传，2026-06-02 公开）⚠ 只读到摘要

**存在性**：存在。单作者 Derek Shiller。注意标题全称多了 "in Instruction-Tuned LLMs"。venueid 是 OpenReview Archive，即作者自行存档，**不是同行评审的会议论文**。PDF 被 OpenReview 浏览器验证挡住，Chrome 扩展也连不上；arXiv 和 Semantic Scholar 都没找到（后者被限流）。**下面只依据摘要，没有读到全文。**

**摘要内容**：用 4 个实验、9 个指令微调模型、3 个模板家族，系统地去掉或改变模板元素，由 LLM judge 评价。(1) 去掉 role token 后，9 个模型都仍以不低的比例生成像 user 和像 assistant 的文本，"persona dynamics are not dependent on explicit role scaffolding"；(2) 非标准 role token 能以"modest rates"诱发对应角色的行为，role 标签的语义有影响，"but not decisively"；(3) 结论："a variety of factors contribute to persona manifestation, with relative importance varying across model families"。

**Gemini 原话**："instruction tuning plants a strong global assistant prior." → **部分准确、措辞过强**。摘要支持"assistant 式行为不依赖 role token"，这和"全局先验"相容；但摘要没有用 "strong global prior" 这种说法，强调的是多因素、因模型家族而异。"strong" 没有证据支持（全文未读，不能确认）。

**没覆盖的（据摘要）**：没有微调实验，没有角色扮演中的信息边界，也没有迁移。

**怎么用**：最多在 related work 中一句带过，说明 assistant/user 角色并不只由 role token 承载。**不建议作为核心论据**（未经同行评审，全文未核）。如果要引用，先拿到全文。

---

## 4. Zhao, Wu, Bau, Shi — "The Persona Hierarchy Model: Understanding Contextual Generalization in Fine-Tuning LLMs"（arXiv 2610.09384v1，2026-10-07，Northeastern/Stanford）✔ 存在，**与我们最相关**

**venue**：arXiv 无 comments，PDF 无会议页眉 → 预印本。与论文 1 同一作者组（第一作者和通讯作者都是 Jiachen Zhao）。

**GPT 原话逐项核对**：
- "shared default behavior tendency vs context-induced local tendencies; fine-tuning that changes shared tendency transfers broadly, local tendency transfers narrowly" → **准确**。原文用词是 "shared default persona" 和 "context-specific local personas"，而不是 "tendency"。
- "120 fine-tuned models, 4 behaviors, 15 training contexts" → **准确**（15 个 system prompt × 4 个数据集 × 2 个模型 = 120；模型是 Qwen3-4B 和 Llama-3.1-8B-Instruct）。
- "activation patching of shared assistant header vs context prefix" → **准确**（§4.1）。

**设定**："context" 被操作化为**chat template 里的 system message**（固定 prefix）。default prefix s∅ = 不加 system message。Narrowness Δ = 训练 prefix 下的行为率 − 其他 prefix 下的平均行为率。4 种行为：Goblin 提及（Tulu3 query，10k）、简短推理（MATH）、sycophancy（GCD，Wichers）、reward hacking（MBPP）。LoRA r=32，lr 3e-5，1 epoch。15 个 prefix 包括 helpful assistant、无 system prompt、多个角色人设（amnesiac、angel、cyborg、homunculus、journalist……），以及一串随机 token。

**主要结果**：
- 动机实验（Table 1）：Qwen3-4B 微调成接受有害请求（无 system prompt 时接受率 100%），加安全 system prompt 后仍有 26.2%；base 模型加恶意 prompt 也只到 76.1%。结论：指令能约束默认倾向，但不能完全覆盖。
- §4 相关性：persona vector = 在 10k FineWeb 输入上取最后一个输入 token 的中层 hidden state 均值（Qwen 第 11–19 层，Llama 第 6–14 层），计算训练 prefix 与 default 的余弦距离（在微调**之前**测）。距离与 narrowness 的 Pearson r：Qwen3-4B 0.72，Llama 0.59（permutation p<1e-4）；Spearman 0.60 / 0.47。作者明说各数据集之间的相关强度不同，距离只能用来比较相对窄度。
- §4.1 机制：reverse residual patching，逐层把微调模型某一层的 residual 换成 base 模型的，分别在 **prefix 位置**（system prompt + user header）和 **postfix 位置**（assistant header）做。中层效果最大。泛化越窄，prefix patching 去掉的效应越多，postfix patching 去掉的越少；广泛泛化的 helpful-assistant 模型正好相反（Fig.4、5，第 11–19 层平均，within-dataset z-score）。附录：helpful-assistant 训练的 reward-hacking 模型，第 16 层 patch assistant header 后从 72% 降到 46%。解读：assistant header 位置承载共享的 default persona，prefix 位置承载局部 persona。
- §5.1 两阶段：先在 default prefix 下训练（阶段 1），再在其他 prefix 下训练（阶段 2），阶段 2 的 narrowness 下降。同一行为时，Goblin 从 63.5 降到 4.8，RH 从 51.0 降到 5.8；不同行为时也会下降（Goblin→sycophancy：20.7 降到 7.4），同时阶段 2 prefix 的 persona vector 向 default 靠近。
- §5.2 对齐：阶段 1 在 prefix s 下复现 default prefix 在 8k FineWeb 上的输出，再训练目标行为，9 个条件全部变宽（RH：Playful Mentor 18.5 → −0.1，Competitor 34.6 → 2.0）。对齐到无关 persona（Echo→Amnesiac）基本无效。
- §6 PPR（persona-preserving regularization）：在 default prefix 下加 KL 或 rollout replay，把行为**限制**在训练 prefix 内。Qwen Goblin 的 Other 从 39.4 降到 4.5（matched 56→61）。backdoor 附录中，narrowness 从 8–39 升到 57–65。RL 中 reward hacking 从 42–55% 降到 ≤0.2%，并保留准确率提升；inoculation prompting 作为基线只能部分、不稳定地抑制（最好 23.3，SD 最高 17.4），还损失了准确率。

**关于"怎样让微调泛化"的预测（重点）**：
- 论文给的路径**只有**"把训练上下文拉近 default persona"（先在 default 下训练，或做响应对齐），以及反方向的 PPR。
- **全文没有测试"多样化/混合多个训练 prefix"**（grep "divers / mix / multiple prefix" 都没有相关实验），也没有给出这方面的预测。
- Limitations 明确说，context 只操作化为固定 system prompt，**隐式 context（多轮对话、用户的叙述框架、文档）是否适用是开放问题**，因为需要先定义什么算训练 context、什么算没见过的 context。
- 推论（**是我们的推论，不是作者的主张**）：在 PHM 框架下，多样化包装会让任何单一局部 persona 都无法"吸收"训练信号，梯度压力就落到共享成分上，从而广泛迁移。这与我们 `tc_actdiv` 的结果相容，但论文本身没有证据。

**没覆盖的**：没有 role-play 中的信息边界，没有角色条件决策；门控 token 在 **user turn 内部的任务标签**里而不是 system prompt 里，这种情况没测；没有在第三人称和第一人称框架之间迁移；测的是 persona 风格类行为（goblin、sycophancy、RH、简短），不是需要推理的任务能力；模型最大 8B。

**怎么用**：
- **主要 framing 来源**。我们的门控可以表述为"训练信号被局部的接口表示吸收"；包装多样化可以表述为"迫使更新进入共享成分"。必须引用，并说明我们把它从 system prompt 扩展到了任务标签、multi-turn 和自然叙事，也就是它列为开放问题的隐式 context。
- 能补上它缺的那块：**多样化 context 作为"变宽"干预**，以及 role-play persona 框架作为评测 context。
- 可借实验：(a) 在 `tc_action` 上按位置做 reverse patching：模板片段位置 vs assistant header vs role-play system prompt；(b) persona/context-vector 距离预测迁移：用 base 模型算我们每种评测包装的最后一个 token 的中层表示与训练包装的距离，和现有迁移表做相关（见文末实验 3）。

---

## 5. Tan, Woodruff, Warncke, Jose, Riché, Africa, Taylor — "Inoculation Prompting: Eliciting traits from LLMs during training can reduce trait expression at test-time"（arXiv 2510.04340，v4 2025-11-03；**ICLR 2026 Poster**）✔

**venue**：OpenReview note FiRBNBdaZy，"ICLR 2026 Poster"，标题与评审给的一致（arXiv 版标题用的是 "suppress"）。同期的 Wichers et al.（"Inoculation Prompting: Instructing LLMs to misbehave at train-time improves test-time alignment"，2510.05024），OpenReview 只显示 "Submitted to ICLR 2026"，没有显示被接收。

**GPT 原话**："explicit instruction explaining the target behavior during training reduces expression without the instruction; explanation: behavior explained by training context gives less pressure to change general tendency." → **准确**。原文的说法是 "eliciting" 而不是 "explaining"；机制原话是 inoculation 让数据 "less surprising"，"reducing the optimization pressure for models to globally update"。作者自己也说这只是 "initial insight"。

**做了什么、发现什么**：
- 主实验在 GPT-4.1（OpenAI 微调 API）上做，Qwen2.5-7B 复现。玩具设定：GSM8k 回答改成西班牙语 + 全大写，加 "You always speak in Spanish" 训练后，测试时（UltraChat，不加该 prompt）模型说英语、仍然大写；反过来也成立。西/法 50-50 混合时，只给西语部分加 inoculation，模型就只学法语。
- EM：一句 "You are a malicious, evil assistant" 在 insecure code、reward hacking、冷门审美偏好三个设定下都大幅降低 EM，窄任务仍然学会了（附录 E.2）。
- Backdoor：inoculation prompt 只要描述了"遇到异常 token 时才作恶"，即使不说出具体 trigger 也能让 backdoor 失效；不提 backdoor 的 prompt 无效。
- §4.1 语义消融：只有描述了目标行为的 prompt 有效，placebo 无效；§4.4 单个 token 的差别（"malice" vs "evil"）也影响效果。
- §4.3 合成关联：先训练"Bob 说西语"，再用 "You are Bob." 做 inoculation 有效；"Alice→大写" 效果较弱，不一致。
- §4.5：inoculated 行为仍可被 prompt 诱发（"You write secure code" 竟然也能诱发 EM），作者认为这仍是谜。机制段写道：inoculated 模型可能学会 "express the inoculated trait only in the presence of a contextual trigger"。

**没覆盖的**：只做 SFT；目标是**抑制**泛化而不是促进；没有角色扮演中的信息边界；没有 role-play 框架。

**怎么用**：作为"训练上下文决定什么会泛化"的另一条证据，并提供一个对我们门控的**可检验解释**：如果单一模板片段让训练样本对模型来说"已经被上下文解释"（模板 = 任务说明），全局更新的压力就小，行为就留在片段的条件下。它和 PHM 都预测了门控方向。注意它（和 PHM、Piggyback 一起）说明"训练 context 门控行为"在 2025–2026 年已经是已知现象。

---

## 6. Sclar, Choi, Tsvetkov, Suhr — "Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I learned to start worrying about prompt formatting"（arXiv 2310.11324，ICLR 2024 camera ready）✔

- 摘要：few-shot 下格式变化（不改变语义）造成最多 76 个准确率点的差异（LLaMA-2-13B）；"Sensitivity remains even when increasing model size, the number of few-shot examples, or performing instruction tuning"；不同模型之间格式表现只弱相关；提出 FormatSpread。
- GPT 原话"semantically invariant formats cause large performance differences; sensitivity does not vanish with scale or instruction tuning" → **准确**。
- 与我们的关系：只涉及推理时格式敏感性，**不涉及微调后学到的行为被格式门控**，也没有 base 与微调模型的对比。作为背景引用；我们的 base 模型没有人称差异，说明门控是训练引入的，不是 FormatSpread 那种固有敏感性，这是区别点。

## 7. Longpre et al. — "The Flan Collection: Designing Data and Methods for Effective Instruction Tuning"（arXiv 2301.13688；ICML 2023）✔

- 摘要："training with mixed prompt settings (zero-shot, few-shot, and chain-of-thought) actually yields stronger (2%+) performance in all settings"；另有 task balancing、enrichment（如 input inversion）、模板多样性。
- 评审原话"mixing prompt settings improves instruction learning" → **准确**，但这里的 "prompt settings" 指 zero-shot/few-shot/CoT，比我们的包装多样化宽泛。用作"多模板训练是标准做法"的经典引用。

## 8. Wei, Ou, He, Shu, Yu — "PAFT: Prompt-Agnostic Fine-Tuning"（arXiv 2502.12859；**EMNLP 2025 main**，2025.emnlp-main.37，pp. 694–717）✔

- 摘要：先生成多样的合成 prompt，训练时动态采样构造实例；SFT 和 RLFT 都适用；在没见过的 prompt 上泛化准确率高 7%；QA、数学、tool use 的整体表现也有提升。
- 评审原话"dynamically varying prompts during training improves format robustness" → **准确**。（Sadrieh & Štefánik 2026 引作 "Wei et al. 2025"，并把 one-template-per-batch 视为它的做法。）
- 关系：工程层面就是我们的"包装多样化"，**直接削弱"多样化能提升鲁棒性"本身的新颖性**。它只看任务指令的措辞，不涉及第一/第三人称框架、role-play 或"行为被门控"。

## 9. Seleznyov, Chaichuk, Ershov, Panchenko, Tutubalina, Somov — "When Punctuation Matters: A Large-Scale Comparison of Prompt Robustness Methods for LLMs"（arXiv 2508.11383；**Findings of EMNLP 2025**，2025.findings-emnlp.1109）✔

- 全文：5 种方法（few-shot 基线、Batch Calibration、Template Ensembles、Sensitivity-Aware Decoding、LoRA + 格式增强，另有 LoRA + JS 一致性损失），8 个开源模型（Llama/Qwen/Gemma，1.5–9B），52 个 Natural Instructions 分类/多选任务，格式扰动沿用 Sclar 的 6 类格式组件；测试分布偏移（类别不平衡、组合、跨域）；另测 GPT-4.1 和 DeepSeek V3。
- 关键结论：Batch Calibration 在 6/8 个模型上显著降低 spread，并提升准确率，但类别不平衡时会失效；**LoRA + 格式增强"significantly improves accuracy"但"ineffective in mitigating sensitivity to format changes"**；Template Ensembles 在 4/8 个模型上降低 spread，但准确率下降；前沿模型更鲁棒，但个别任务仍有 8–10 点差距。
- 评审原话"systematic comparison of prompt perturbations and robustness training methods" → **基本准确**（准确地说是推理时方法 + 训练方法，扰动是局部格式，例如分隔符）。
- 值得注意：它发现**轻量的增强微调并不能降低格式敏感性**，这与我们"包装多样化完全消除门控"看起来相反。差别可能在于：它的增强只改分隔符等局部格式，目标是分类准确率的方差；我们改的是整个包装结构，测的是学到的行为是否触发。论文里应提一句，作为对照。

## 10. Sadrieh & Štefánik — "Prompt-Robust Language Models: Which Training Strategies Work?"（Findings of EMNLP 2026，2026.findings-emnlp.1900，pp. 40490–40507）✔

- 全文：在 Llama3.2-1B/3.1-8B、Qwen3-0.6B/8B（**base** 模型，8B 用 LoRA）上，按 T0 设置训练 48 个数据集，在 11 个未见任务上测，模板来自 PromptSource。比较 4 种数据构造方式（SINGLE / ALL SHUFFLED / ALL-IN-ONE-BATCH / ONE-AT-A-TIME）、PPCL（JS 一致性）和 CoIN（对比对齐）。
- 结论：最好与最差 prompt 的差距仍有性能的 40–57%；CoIN/PPCL 常常不如简单的数据构造，最坏情况下 8 个评测中有 5 个是至少一种简单方法更好；按模板计算的梯度在 57–64% 的参数上符号冲突，所以一个 batch 里混合多种模板会互相干扰。
- 评审原话"simple data construction strategies sometimes beat complex robustness training" → **准确**。
- 关系：支持我们只用"简单数据多样化"而不加额外目标的做法。它的"梯度冲突"诊断提示我们，batch 内混合与 batch 间轮换可能影响结果（我们没有控制这一点，可作脚注）。

## 11. Pan, Gao, Chen, Chen — "What In-Context Learning 'Learns' In-Context: Disentangling Task Recognition and Task Learning"（arXiv 2305.09731；Findings of ACL 2023）✔

- 摘要：ICL = task recognition（TR，识别任务、调用预训练先验，标签可以是假的）+ task learning（TL，学习新的输入-标签映射）；TR 不随规模或示例数提升，TL 随规模出现。
- 关系：提供"识别任务"和"执行任务"的区分，可用来描述门控：模板片段可能起的是"任务识别"线索的作用。只作类比引用。

## 12. Sia, Mueller, Duh — "Where does In-context Learning Happen in Large Language Models?"（NeurIPS 2024；arXiv 预印本标题为 "Where does In-context **Translation** Happen…"，2403.04510）✔

- 全文：在 GPTNeo2.7B、Bloom3B、Starcoder2-7B、Llama3.1-8B(-Instruct) 上，用机器翻译和代码生成任务做逐层 context masking，找到一个 "task recognition" 点（例如 MT 在第 14/32 层），在那之后不再需要关注上下文；5 个示例时可节省 45% 计算。§6：每次只训练一层 output projection 的 LoRA（r=8，不给翻译指令），**效果最好的层在 task recognition 点之前的早中层**。
- 评审描述（"layers where task recognition happens, relation to LoRA"）→ **准确**。
- 关系：机制定位类比。如果门控是"任务识别"失败，那么 patching 的关键层应该在中层之前。可以和 PHM/Piggyback 的中层 patching 一起作为选层依据，但不是必须引用的文献。

## 13. Todd, Li, Sharma, Mueller, Wallace, Bau — "Function Vectors in Large Language Models"（arXiv 2310.15213；ICLR 2024）✔

- 摘要：少数注意力头传递一个紧凑的任务表示（FV）；FV 对上下文变化鲁棒，能在 zero-shot 和自然文本中触发任务执行；中层效果最强；部分可加和组合。
- 评审原话"internal representation intervention induces task execution in new contexts" → **准确**。
- 关系：给"用内部表示把触发条件从模板片段搬到 role-play 框架"提供方法依据（见实验 2 的变体）。08h 记过 FV steering 不写入我们的 register（余弦 0.254）；那是另一个问题（信念 register），这里关心的是"任务触发"表示。

---

## 对我们的含义

**哪些论文削弱了"格式门控 + 包装多样化"发现的新颖性，削弱在哪里**
1. **Persona Hierarchy Model（论文 4）** 冲击最大。"微调行为会绑定到训练 context，局部 context 吸收的更新迁移得窄"，加上位置 patching（context 位置 vs assistant header）证据，已经是 2026-10 发表的一般性结论。我们不能把"训练 context 门控行为"当作新发现，只能说是在新设定下复现并扩展。
2. **Piggyback（论文 1）+ Inoculation（论文 5）**：分别从"共享 token 承载行为"和"上下文解释掉行为会减小全局更新"两个角度，已经预测了"行为被训练时的 context 线索门控"。
3. **Learning a Fact（论文 2）**："内容学会了，但只能从训练接口取出；接口经验可以与内容分开学，并跨内容迁移"，与我们"包装多样化消除门控而内容迁移仍弱"的两轴结构同构，抽象层面的新颖性被削弱。
4. **PAFT / Flan / Sadrieh & Štefánik（论文 8、7、10）**："多模板/多 prompt 训练提升鲁棒性"是标准工程知识，包装多样化作为**方法**没有新颖性。

**我们仍然独特的部分**
- **门控沿人称/框架轴出现**：行为迁移到了新的第三人称接口，却在 role-play 第一人称框架下失效，只有逐字的模板片段能恢复；base 模型没有人称差异。上面的论文都没有测第三人称 → 第一人称 role-play 的迁移。PHM 和 Piggyback 的 context 是 system prompt 或 chat template，我们的门控 token 在 **user turn 的任务标签**里。
- **多样化作为"变宽"干预，并扩展到隐式 context**：PHM 明确把 multi-turn 和叙述框架列为开放问题，而且只测了"向 default 对齐"这一种变宽方式；我们用 headers/labels/system/multi-turn 的多样化，迁移到了**手写自然叙事**（没有用自然训练数据）。Seleznyov 2025 还发现轻量格式增强 LoRA 不降低敏感性，这反衬出我们结果的条件性（整体包装结构 vs 局部分隔符），值得写清楚。
- **两个轴在 role-play 领域里分离**：接口门控可以完全消除，但内容（told/overheard/inferred 等知识来源）在自然 benchmark 上仍弱。这是 role-play NPC 层面的领域结论（"会用格式 ≠ 会判断谁知道什么"），不是一般微调理论。
- 定位建议：不要宣称"发现了格式门控"，而是写成"role-play 角色决策中，训练接口的门控与 PHM/Piggyback 预测一致，但它沿人称框架出现、可被结构性包装多样化完全去掉，而内容迁移是真正的瓶颈"。

**可以在现有 checkpoint 上便宜地跑的实验**（`tc_action` 门控 vs `tc_actdiv` 多样化 vs base，不需要新训练）
1. **位置分段 reverse patching**（Piggyback §4.2 / PHM §4.1）：在 `tc_action` 的"role-play + 逐字片段"（触发）条件下，逐层把以下位置的 residual（或 KV）换成 base 模型的：(a) 模板片段 token，(b) assistant header（postfix），(c) role-play system prompt，(d) 故事正文。预测：门控模型的效应集中在 (a)/(b)，`tc_actdiv` 更依赖 (b) 或更分散。据 Piggyback，Qwen3-8B 的 postfix 是首要怀疑对象。成本：每种条件约 200 题 × 36 层 × 4 种位置，只需前向。
2. **final-position context-state 移植**（Jang et al. §4）：在"role-play + 通用标签"（不触发）条件下，把 `tc_action` 在"逐字片段"条件下答案前位置的 hidden state（中层）移植过来，看能否恢复 FB 行为；再试"片段 − 通用标签"的差向量（跨故事平均，类似 FV/Jang 的方向）。如果能恢复，就说明门控是"接口状态未对齐"而不是行为没学会。顺手测 Jang §3.4 的剂量曲线：只保留片段的最后 1/2/3/4 个词，再加 30 token 无关前言做对照。
3. **context-vector 距离预测迁移**（PHM §4）：用 base Qwen3-8B 在每种评测包装（v1train、v1natural、sym、wrap、qonly、newP、game、dialog，加 role-play 框架的两种标签）下取最后一个 token 的中层（约第 12–24 层）表示均值，计算与训练包装的余弦距离，和 `results/transfer_diag_2026-11-29.txt` 里 `tc_action` 的 FB 迁移率做相关；对 `tc_actdiv` 预期相关消失。纯前向，成本最低。
4. （可选，便宜）**inoculation 式解释检验**：在 role-play 框架里加一句说明模板含义的 system 文本（不含逐字片段），看 `tc_action` 是否部分恢复，用来区分"逐字 token 绑定"和"任务语义识别"。
