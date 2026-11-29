# 08h 第七轮外部评审文献核查（GPT / Gemini，2026-11-28）

方法：arXiv 论文直接下载 HTML 全文（2407.06004 v3、2605.30233、2503.02854、2604.17819 v2、2606.29522、2605.30219、2507.06457、2604.19021、2611.07208 摘要、2509.05091 摘要、DEL-ToM 2505.17348v2、SymbolicToM 2306.00924、SimToM 2311.10227），转成纯文本后按章节和表格读。Gilbert 1991、Johnson et al. 1993 没拿到全文，只用书目记录和二手摘要核对。

---

## 1. PercepToM（Jung et al., EMNLP 2024, arXiv 2407.06004）—— 基本准确，但有三处需要修正

**设置（§2.4、App. C.2）**
- Percept-ToMi：从 Fixed & Disambiguated ToMi（Sclar 2023）的 4 类问题（1st/2nd-order × TB/FB）里各抽 150 题，perceiver 标注由 SymbolicToM 自动生成，再人工核对、修正。Percept-FANToM 用 FANToM 的短对话，人工标注 join/leave 时间后自动映射 perceiver。
- Perception inference：让模型对每句话（或每条 utterance）输出 JSON `{句子: [perceivers]}`。
- Perception-to-belief（P2B）：把**全部**句子连同各自的**真值** perceiver 列表组成 JSON 作为输入，再问原题（例："Where will Lucas look for the boots?"）。所以没被感知的句子仍然留在上下文里，只是加了标注。

**主要结果**
- §3.2：perception inference 平均准确率 Percept-ToMi 0.781、Percept-FANToM 0.926。TB 和 FB 之间差距很小（ToMi 除 GPT-3.5、Gemini 1.0 外都 <0.1；FANToM ≤0.014）。它和 ToM 成绩的相关性弱，而且不显著（Fig. 4）。
- §3.3：即使给了真值 perception，FB 仍明显差于 TB，P2B 成绩和原始 ToM 成绩接近，也就是额外的 perception 信息"几乎没用上"。P2B 与 ToM 正相关。
- §4.3 Table 1（PercepToM 用模型自己推断的 perception，按字符串匹配只保留目标角色感知到的句子，然后答题）：
  - ToMi FB：GPT-4T 0.780→1.000；Claude-3-Sonnet 0.277→0.937；Mixtral 0.597→0.964。
  - **例外**：GPT-4o 0.904→0.915，CoT 更高（0.987）；Llama-3-70B 0.803→0.744，**反而下降**。
  - FANToM FB：GPT-4o 0.017→0.566；GPT-4T 0.017→0.306。
- §4.4 Table 2（关键消融）：P2B（给真值 perception，但不删句子）对比 PercepToM+Oracle（给真值 perception，并删掉未感知的句子）。ToMi FB 分别是 GPT-4T 0.723→0.993、GPT-4o 0.863→0.993、Claude 0.384→0.987、Llama 0.320→0.980、Mixtral 0.607→0.970。作者的解释是"inhibitory control"不足，压不住无关信息。
  - **反向结果没被评审提到**：ToMi **TB** 上删句子反而变差，GPT-4o 0.854→0.660、Llama 0.810→0.677、Mixtral 0.894→0.757、GPT-4T 0.980→0.885。所以"过滤一定好"不成立。
- App. F：SymbolicToM 在 TB 上更好，作者推测原因是它把 ToM 问题改写成了 reality 问题。

**评审问题的回答**
- 是否测行动或决策？**没有**。只有 ToMi 的 "Where will X look for Y?"（措辞像行动，但答案就是信念位置）和 FANToM 的 belief / answerability / info-access 问答。没有开放式行动，也没有"答案≠信念位置"的设计。
- 反事实世界？**没有**。只有标准的 TB/FB。
- 评审说法"即使提供正确 perception，保留未感知内容仍会干扰"**准确**（Table 2）。但要补一句：他们给的 perception 是逐句 JSON 列表，不是自然语言的"X 没看到"，而且没有测正向信念陈述。

**和我们的关系**：这是和我们现象最接近的先例。(a) 他们的 P2B 条件 ≈ 我们的"负向 access 陈述几乎没用"；(b) PercepToM+Oracle ≈ 我们的 ledger + attention mask。我们的新东西有三点：正向信念陈述、反事实信念陈述、决策任务，以及 cueing 控制。他们的 TB 退化提醒我们，mask 在 TB 题上也要报告。

---

## 2. Do Language Models Track Entities Across State Changes?（arXiv 2605.30233，ICML）—— 准确，有一处细节要改

- 数据是 Kim & Schuster boxes 数据集（7 个盒子，PUT/REMOVE/MOVE）。模型：CodeLlama-13B（主）、Gemma-2-2B、Llama-3.1-70B。
- §3.1 用线性 probe 读最后一个 token "the"：H1 是 100 个 **global 8-way probe**，每个**物体**一个，预测它在哪个盒子；H2 是 100 个 local 二分类 probe，判断该物体在不在**被问的盒子**里。结果 global non-trivial 准确率 <0.3（机会 ≈0.12），local 接近 0.9（机会 0.5），mention probe 很高。结论是"global 信息有，但没按盒子组织"，支持 H2：query 出现后才聚合。
  - 修正：global probe 是**按物体**设的，不是"按容器"。App. E 还显示操作短语的 token 上也解码不出增量的 local 状态。
- §3.2 用 prior-state probe：各层之间也没有顺序处理（H4，并行）。作者明确说这和 Li et al. 2025 的 toy 结果相反，原因可能是实体在上下文里被显式点名。
- 方法：线性 probe、path patching 找 A/B/C/D 四组 head、DCM 子空间 patching（PUT 与 DESCRIPTION 共用位置子空间）、ternary probe 加 INLP 零空间投影干预（§4.2.3）。另一个发现：REMOVE 是作用在物体 token 上的**全局**抑制标签，并据此预测了 no-op remove 等失败模式（§4.4，13B 的 DR 0.84）。

**和我们的关系**：支持"信念/状态在 query 时才拼出来"的看法。对我们来说就是：模型在决策时临时聚合"相关历史"，而这种聚合默认是世界视角，不是角色视角。全局 REMOVE 标签也提示，"X 没看到"这类否定信息可能用的是同一种粗糙的抑制机制。

---

## 3. (How) Do Language Models Track State?（Li, Guo, Andreas, ICML 2025, arXiv 2503.02854）—— 准确

- 任务是置换合成（S3/S5 word problems），用 GPT-2 和 Pythia 训练或微调。
- 发现两种机制：AA（associative scan）和 PAA（先算 parity，再对剩余部分做 associative scan）。没找到逐步模拟或完全并行的证据。证据来自 prefix patching、probe、误差模式、attention（parity heads）和训练动态。
- §4.4 / Fig. 5：AA 在长度泛化上一般更好。PAA 的 parity 截断长度大于 state 截断长度。
- §5.2：哪种机制出现取决于架构和初始化（预训练与否），**与规模关系不大**，数据顺序也有影响，带有随机性。§5.3：用中间任务做 curriculum（parity 预训练）可以把 Pile 预训练的 Pythia 从 AA 推向 PAA。
- 评审说"training/curriculum/architecture 决定"**基本准确**。还要加上 initialization 和 data order，并注意论文明确说 size 不是主要因素。

**和我们的关系**：只是背景，说明 toy 设置里有结构化的状态算法。它和 #2 的"自然语言里不增量"结论有张力，#2 也明确讨论了这一点。

---

## 4. Algorithmic Primitives of Theory of Mind Benchmarks（arXiv 2604.17819）—— 准确

- v1 标题是 "PDDL-Mind: Large Language Models are Capable on Belief Reasoning with Reliable State Tracking"（2026-04-20），v2 改成现标题（2026-10-15），方法名仍叫 PDDL-Mind。作者 Yi, Zhu, Jia, Thomason。
- 方法（§3）：预定义 PDDL domain，含 4 种类型、at/in/holding/seen/heard 等谓词、7 个动作。LLM 解析初始状态和动作序列，符号执行器检查前置条件后生成验证过的状态轨迹，最后由 LLM 答题。每题 3 次 LLM 调用。
- Table 1（GPT-4o）：

  | 设置 | MMToM-QA | MuMa-ToM | FANToM |
  |---|---|---|---|
  | w/o domain | 74.9 | 78.9 | 69.7 |
  | w/o verification | 77.4 | 79.6 | 74.7 |
  | full | 88.3 | 88.8 | 80.0 |
  | 人类 | 82.5 | 93.5 | 87.5 |

  FANToM 用的是逐题平均，不是 All。
- 人工分析 40 个失败：13 个是 parsing/state 错误，27 个是信念或反事实推理错误。
- 评审说它"分离了 parsing、state tracking 和下游推理"**准确**。但"反事实"在这里指 benchmark 题型，不是改写世界。另外 FANToM 的 All 指标暴露出跨问题一致性问题，作者把它归到 belief-reasoning consistency。

**和我们的关系**：结论方向相同，瓶颈在显式状态构建，不在"信念推理"本身。不过它只测 QA，状态轨迹是世界状态加 seen/heard，没有测"给了状态之后是否 cueing"。

---

## 5. When Does Activation Steering Change What a Model Computes From?（arXiv 2606.29522）—— 准确

- 任务是四元数群 Q8 和二面体群 D8 上的游走，状态 = visible 坐标（Klein 四元群商）+ hidden bit。模型：Qwen2.5-Coder-7B 和 Mistral-7B，用 LoRA 训练出三组：base、final-answer-only、running-state（每步写出中间状态）。
- §4–5.1：在当前状态 token 上做 rank-16 的类条件均值差编辑，只翻转 hidden 坐标，字面 token 不变。next-state agreement 在两个群上分别是 0.80 和 0.91（HTML 丢了群符号，无法确认哪个对应哪个），随机子空间或正交补 ≈0.02。
- **两个控制**（§4 定义，§5.1 / App. B 给数值）：
  - **move-swap**：固定编辑后的状态，换掉下一步 move，看 next state 是否按新 move 相应变化。selectivity +0.57 / +0.68。
  - **conflicting-continuation**：往上下文里注入一个真实出现过的"反事实状态"，它自带的后续与"当前 move 作用于编辑状态"的结果冲突，看模型跟哪个。第一组跟当前 move 0.80、跟注入后续 0.20，selectivity +0.595 [0.515, 0.675]；第二组是 +0.805 [0.745, 0.860]。Mistral 上为 0.84–0.89。
  - 作者的结论是 "the edit supplies a state and not an answer"。
- §5.2：效应在 rank 1–2 就饱和，属于低秩。**只有 running-state 组**通过 Use 和两项控制。base 和 final-answer 组能解码出状态，但 Use 接近机会水平（App. B.1）。
- §6：Function Vector steering 不写入这个 register（余弦 0.254，只有 5.7–13.4% 的能量落在子空间内），向量范数是自然变化的 77×/26×。

**和我们的关系**：这是对"answer cueing"担忧最直接可借鉴的设计。我们可以照搬两个控制：(i) move-swap 的类比是固定信念陈述，改变决策规则或任务（search 改成 avoid、answer 改成 mislead），看决策是否按"信念 × 任务"变化，而不是照抄位置；(ii) conflicting-continuation 的类比是信念陈述里的位置与"该采取的行动位置"不同，比如"X 认为钥匙在 A，但 A 锁着，X 会先去拿 A 的钥匙 B"。

---

## 6. When Should Models Change Their Minds?（CBM / BeliefTrack, arXiv 2605.30219）—— 准确

- BeliefTrack 有两个闭世界环境：Rule Discovery（改编自 Wason 2-4-6）和 Circuit Diagnosis，信念空间有限，由符号 verifier 做逐轮评估。三种失败：Failed Stay、Failed Update、Failed Isolation（干净轨迹对、加噪轨迹错）。
- 比较的方法：BT-Prompt、few-shot、SFT（SFT-RD/CD）、GRPO 加 dense Jaccard belief-state reward（RL-RD/CD），以及表征 steering（§6.3 / App. C）。
- 摘要里的数字：RL 平均把失败率降低 70.9%，steering 降低 46.1%。SFT 跨环境迁移不稳定，还损伤 GSM8K（Qwen2.5-7B 83.3→69.7/70.9），RL 没有这个问题。
- 评审描述**准确**。

**和我们的关系**：Failed Isolation 对应我们的"未见信息泄漏"，但它的场景是模型自己的信念，不是第三方角色的信念。belief-state reward 只能作为方法备选，按我们的范围偏好，这属于训练路线，要慎用。

---

## 7. DEL-ToM / SymbolicToM / SimToM

- **DEL-ToM**（Wu, Xie, Zhang, Xu, EMNLP 2025 main, pp. 11383–11397, arXiv 2505.17348）—— 准确。把 DEL 模拟器嵌进 Hi-ToM 生成器，合成 2 万个带过程标签的故事，训练 Process Belief Model 给每步信念更新打分，推理时用 BoN 或 beam 选轨迹。评测集是 Hi-ToM 和 Kosinski 任务，**只有信念 QA**。
- **SymbolicToM**（Sclar et al., ACL 2023）—— 准确。按角色维护多阶信念图，答题时只把目标角色图里的句子喂给模型，还会把 ToM 问题改写成 reality 问题。在 ToMi 及其结构/改写鲁棒集上测，**只有信念 QA**（ToMi 的 "where will X look"）。
- **SimToM**（Wilf et al., "Think Twice", ACL 2024, arXiv 2311.10227）—— 准确。两阶段：先做 perspective-taking，把上下文过滤到角色知道的内容，再答题。**测了 BigToM 的 Forward Action 题**（二选一预测角色行动），也测 ToMi。Oracle 视角（人工过滤）下，ToMi FB 从 81.0 到 96，BigToM FB 从 70.5 到 96.0（§7.2）。
- 结论：三篇里只有 SimToM 碰到"行动"，而且是 BigToM 的二选一 forward action，行动由信念直接决定，没有分离 cueing。没有一篇测开放式决策或反事实信念。

---

## 8. Gemini 的引用

- **Gilbert 1991**, "How mental systems believe", *American Psychologist* 46(2):107–119, doi:10.1037/0003-066X.46.2.107 —— 存在，内容准确（书目记录和二手摘要；全文未读）。论点是 Spinozan 模型：理解即自动接受，拒斥（unbelieving）是事后的、费力的过程；Cartesian 模型则是先理解、再评估。
- **ProToM** —— 存在，但**描述需修正**。Bortoletto, Zhou, Ying, Shu, Bulling，**Findings of ACL 2026**（不是主会），arXiv 2509.05091。内容是用 Bayesian inverse planning 推断目标，再以期望效用选反馈，促进多智能体亲社会行为（Doors-Keys-Gems、Overcooked）。和信念-access 无关。
- **Structured Machine Theory of Mind from Agent Trajectories / BDIBottleneck** —— 存在，**arXiv 2611.07208**（2026-11）。ResearchGate 那份没核对，以 arXiv 为准。内容：在行人导航轨迹上监督 belief/desire 通道，goal head 只读这些通道，因此可以做反事实干预。desire 干预效果连贯；belief 干预（把某地点标为不可用）会降低该地点的预测概率，但作者原话是 "in a complex way"。和我们关系弱：它是轨迹模型，不是 LLM。
- **arXiv 2507.06457**（A Systematic Analysis of Hybrid Linear Attention）—— **部分**。它训练了 72 个模型（340M/1.3B），发现 LM 分数不随 linear:full 比例变化，而 RULER recall 随 full-attention 层增多上升（3:1 附近饱和），作者把原因归于 KV cache 的无界状态。**它没有做逐层机制分析**，没有说"full 层做精确召回、linear 层聚合语义"，这是评审的引申。
- **FG²-GDN**（arXiv 2604.19021）—— 存在，**但 EMNLP 2026 录用未能证实**（arXiv 页无 venue，检索也没找到）。内容是把 GDN 的标量 β 改成按通道的向量（FG²-GDN+ 再把 key/value 解耦），提升关联召回。关于混合架构只有设计层面的一句话："MLA layers handle tasks that benefit from full pairwise interaction, while the linear attention layers provide efficient long-range recurrence"。相关工作里提到纯线性模型难以精确复制。**没有实证说明 linear 层聚合语义**。
- **Johnson, Hashtroudi & Lindsay 1993**, "Source monitoring", *Psychological Bulletin* 114(1):3–28, doi:10.1037/0033-2909.114.1.3 —— 存在且准确（书目记录）。这是 Source Monitoring Framework 的奠基综述。

**对我们的提醒**：如果 Qwen3.5 确实是 GDN + full attention 的混合架构（需要对照 config 确认）：decode 时的 attention mask 只作用在 full-attention 层，linear 层的递归状态已经吸收了未见句子，所以混合模型上的 mask 效果不能直接当成"只读角色可见内容"。这一点不需要上述论文支持，是架构本身决定的，应该在 mask 实验里单独报告或检查。
