# Reading notes, round 3 (2026-11-13): judgment vs use, routing, training generalization

Full texts in `~/rp_mech/main/` (names in brackets), blogs in `~/rp_mech/blogs/`.

## A. "Represented / judged but not used" — now a genre

**Evidence Integration in LLMs (2609.04290) [evidence_integration]** — closest general result to ours.
- Distributional law: evidence shifts the receiver's answer distribution through a receiver prior weight plus an evidence tilt. Linear to within a small quadratic term.
- Source cues (e.g. tool vs. user attribution) enter as an additive premium in the tilt and as a steeper discount of the prior. "Scalar source trust is a special case."
- Key dissociation: models that correctly reject a candidate still adopt it 93–100% of the time (propositional constraints) and up to 99.4% (held-out science). In the extreme, Qwen3-32B rejects every violating assignment in isolation and adopts every one it rejected.
- Mechanism: candidate integration happens late (handoff at 79–81% of depth). Verification directions are decodable but steering them does not change the decision (Llama), although it does in Gemma. Under a J-lens decomposition the verbalizable workspace holds none of the causal arbitration state.
- Mapping to us: K is "verification/attribution", the decision is "integration". Our pattern (K excludes, decision uses at 0.35–0.9) is a role-perspective instance of their verification–adoption dissociation. Their additive tilt with a source premium matches our logit-additive account (source affects weights only mildly).
- Difference: they study answer candidates and knowledge conflict; we study *whose* evidence (epistemic access, perspective). They find late integration; we find early content reading with late logit writing (DLA L40–43). These are compatible: reading early, arbitration late.

**Value–policy dissociation in LLM agents (2611.10457)** — action values are linearly decodable mid-network even when the policy picks the worse action. Interventions at later layers move preferences more. "Value use, not value representation, is the locus of failure."

**Knowing–doing gap in tool use (2605.14038)** — tool-necessity and tool-call signals are both decodable but become nearly orthogonal in late layers; up to 54% mismatch.

**KAPPA (2509.23782)** — knowledge vs prediction subspaces diverge in deeper layers; projecting predictions onto the knowledge subspace at inference reduces MCQ errors.

**Explicit-to-applied ToM gap (2610.31060)** — SimpleToM, Llama-3.1-8B: mental-state recognition 99.4% vs behavior prediction 28.9%. Reminders (answered support questions in context) give most of the recovery; test-time training adds 1–5 points. Recovery is selective: behavior prediction can improve while judgment regresses (cf. our "told" over-weighting after SFT).

**CARD (2608.20763)** — in VLMs, steering the belief direction moves belief and knowledge predictions but not the action/intent prediction, which defaults to a per-protagonist prior. The routing failure is from belief to action.

Takeaway: "the model knows but does not act on it" is no longer a novel claim by itself (2026 has at least six papers). What is still ours:
1. The specific axis: whose information it is (role perspective / epistemic access) and the identity-vs-individuating axis.
2. Source-insensitive, roughly additive early reading, with replication in real-novel long contexts.
3. A mechanism that separates reading (shared, early) from question-end aggregation, plus the probe-gate negative (no portable static ownership feature).
4. The training double dissociation (use transfers across attribute types; access control does not leave the training format).

## B. Routing over a value slot (belief vs reality, mental spaces)

**Belief–reality separation lives in routing (2607.11945) [belief_reality_router]** and its companion **One mechanism for many mental spaces (2607.10248) [mental_spaces_router]**.
- A generic low-rank value slot holds the attributed value (no belief/reality tag inside it).
- A low-rank router at the query position selects which frame (character's belief or reality) is read out. Belief and reality routers are dissociable and flip a query between frames without injecting the donor value.
- Asserted belief fills the slot directly; derived belief arrives by a visibility-gated lookback (Prakash et al.).
- "A value-token-only analysis would miss it entirely." The same router/slot format serves counterfactual, depictive, temporal and other spaces.
- Report vs rule-use values are causally separable subspaces (§4.7 of the companion).
- Explicit scope gap: they "do not test action prediction from belief".
- Mapping to us:
  - Our M8 failure (static content-token ownership features do not transfer to novels) fits their claim that frame selection lives at the query position, not on value tokens.
  - Our M3 (the difference lies in what the question end aggregates) is consistent with a router at the query position.
  - Testable hypothesis: decision questions do not invoke the role-frame router. Transplanting the router state from the K query into the decision query (DAS on the query position) should then make the decision read role-frame values and reduce leaks. This is exactly the action-from-belief case they leave open.

**Entity tracking across state changes (2605.30233)** — models do not track states incrementally; they aggregate prior context at the final query phrase. Removal is marked by a tag on the object token. Consistent with on-demand computation at the query.

**Cell-based binding (2604.19052)** — entity × relation indices form a low-dimensional subspace; attributes are retrieved by index. More binding machinery; no action component.

## C. Context distraction / entrainment

**Contextual entrainment (2505.09338)** — any token that appeared in the prompt gets a higher logit, even random tokens; counterfactual content increases the effect. A small set of "entrainment heads" drives it.
- Confound for our E3: the injected precedent copies the option text, so part of the decision shift may be entrainment rather than evidence use. The self/other ratio compares like with like and K still excludes the other sentence, so the dissociation survives. A "mention-only" control would size the entrainment part.

**Focus directions (2503.23306)** — "contextual heads" in middle/late layers allocate attention to relevant context; distraction = too little attention there; a query/key direction moves attention away from sinks toward relevant spans. Possible tool: is there a direction that moves the decision's reading toward role-held spans?

## D. Training generalization

**SFT memorizes, RL generalizes (2501.17161)** — with outcome rewards, RL generalizes to rule and visual variants; SFT memorizes and can hurt OOD, but SFT is needed first to stabilize the output format.

**Illusion of role separation (2505.00626)** — fine-tuning for system/user role separation learns shortcuts (task-type association, position bias). Their fix is representational: modify position IDs so role membership is distinguishable from the input onward, instead of patching shortcuts with more data.
- For us: the analogue is to make provenance an input-level feature (segment or position marking) rather than something late layers must infer. This is the same family as instructional segment embeddings in prompt-injection defense.

**Contextual integrity via reasoning + RL (2506.04245)** — about 700 synthetic examples with explicit CI reasoning plus RL reduce inappropriate disclosure and transfer to PrivacyLens (human-annotated, agentic).
- This contradicts the idea that access control cannot be learned in a transferable way. It suggests the format matters: reasoning-shaped targets plus outcome rewards, not answer-only SFT.

**Persona Selection Model (Anthropic blog, 2026-02) [blogs/psm.txt]** — post-training updates a distribution over which character the Assistant is. A training episode generalizes as "what kind of character would do this" (emergent misalignment, inoculation prompting, out-of-context declarative learning).
- Possible explanation of our double dissociation: "act on your own experience" is evidence about a *trait* and generalizes broadly (identity conflicts, novels). "Do not use what this character cannot know" requires per-item inference about who saw what; answer-only SFT on cards gives evidence for a narrow pattern ("ignore the other card") rather than a trait.
- Prediction: training that states the reason ("Maren never heard of this, so…") or rewards outcomes should generalize access better than answer-only SFT.

**Assistant Axis (2601.10387)** — the leading persona direction is the Assistant axis; drift away from it in role-play contexts. Peripheral to our question.

## E. Methodology

**A Pragmatic Vision for Interpretability (Nanda et al., 2025-12) [blogs/nanda.txt]**
- Ground work in a North Star plus a proxy task with empirical feedback.
- Method minimalism: start with prompting, steering, probing, reading CoT; only build complex methods once these baselines fail.
- For us: before any complex gating method, the prompting baseline must be tested. Ask the model which pieces of evidence the character could know, then decide (an access-K-first reminder in natural text).

## F. Role-play knowledge boundaries (benchmarks)

- **CHARM (2609.01352)**: two-stage tests, boundary awareness vs boundary compliance (our K vs decision, behavioral only).
- **Concept incongruence (2505.14905)**: role-play shifts temporal behavior (death as a boundary).
- **TimeChara / RoleFact**: retrieval or expert-based fixes; no mechanism.

## G. Added 2026-11-13 (night)

- **SimToM / Think Twice (Wilf et al., ACL 2024, 2311.10227)** — two-stage perspective-taking prompt: first filter the story to what the character knows, then answer. Large gains on BigToM false-belief; near-perfect with human-annotated perspectives, so perspective-taking is the bottleneck. UniToMBench (2506.09450) reports it can hurt simple belief tracking (overthinking).
  - For us it is the canonical prompting baseline for access control. Our "abridge" (state what the character personally knows that bears on the decision) is a light version; full SimToM filtering of 4,000-word stories is too costly at scale.
- **Language models represent beliefs of self and others (Zhu et al., ICML 2024, 2402.18496)** — agent-specific belief status is decodable from attention-head activations; steering top heads toward belief directions improves ToM QA.
- **Brittle Minds, Fixable Activations (Bortoletto et al., 2406.17513)** — representations of others' beliefs are sensitive to prompt wording; contrastive activation addition (CAA) improves ToM reasoning without probe training.
  - Both test belief QA (our K), not action. Our frame-steering experiment applies CAA from a contrastive pair to the action/decision side.
- **Instructional Segment Embedding (Wu et al., ICLR 2025, 2410.09102)** — a learned segment embedding per token (system/user/data/output) makes provenance an input feature; trained by SFT; gains on instruction-hierarchy robustness.
  - Conceptual limit for our problem: input tags work only when provenance is given structurally (cards, channels). In narratives, who knows what must be inferred (K), so input-level provenance cannot by itself solve access control in natural text.
- **Caution on causal abstraction (Sutter et al., 2025; cited by the router paper)** — with expressive maps, interchange interventions can fit almost anything. Keep subspaces linear and low-rank, report random-subspace floors, and rely on structural tests (transfer across conditions), not interchange accuracy alone.
- **Verbalizable Representations Form a Global Workspace (Gurnee, Sofroniew et al., Transformer Circuits 2026) [blogs/jlens.txt]** — the Jacobian lens (average first-order causal effect of an intermediate activation on future outputs, over many contexts) defines a sparse "J-space" of report-ready representations in intermediate layers; editing J-space vectors changes what the model reports. Key observation for us: an intermediate (a count) appears in the J-space only when it is asked for or needed — essentially zero when the same information drives a non-verbal decision (line wrapping), moderate under explicit report.
  - Hypothesis for us: the role-bound attitude is a workspace content produced when asked (K), while the decision is computed through a pathway that bypasses the workspace. Test: J-lens readout of attitude tokens at the decision prompt's end vs the K prompt's end; and whether editing that J-space content moves the decision. Costly (Jacobians averaged over contexts) but feasible for a handful of tokens.

## H. [ec5ee2] Added 2026-11-13 (early morning)

- **Director task / two-systems theory of mind (Keysar et al. 2000, 2003; Apperly & Butterfill 2009; Samuel et al. 2020)** — adult listeners consider objects the speaker cannot see. Egocentric interpretation is the default and perspective-taking takes extra effort or explicit suppression. Two-systems account: a fast implicit system plus a slow flexible one. Caveat: some director-task success can come from selective attention rather than ToM.
  - LLM analogue: the model's "own" perspective is the reader's omniscient view (reality frame), so the model's egocentric default is the curse of knowledge. Our F1/F3 say decisions run on this default and perspective filtering is the effortful, on-demand system that only runs when asked.
- **Multimodal models on the director task (Prunty et al. 2026, 2603.23510)** — deficits in level-2 visuospatial perspective taking, with mirroring heuristics. Visual, not epistemic.
- **Curse of knowledge in embodied agents (2512.15776)** — the leader perceives the target in 35% of episodes, but the team succeeds only 17%. Behavioral only.
- **Masked by Consensus (ACL 2026, 2604.12373)** — privileged self-knowledge about correctness, ~5% premium in factual domains; unrelated to role simulation.
- Search result worth noting: no mechanistic study found of whether privileged context contaminates the simulation of a character who lacks that knowledge.
- **Reasoning and ToM (2026)** — mixed: 2602.10625 (nine LLMs) finds reasoning models do not consistently beat non-reasoning ones, with long reasoning collapsing; capping length or adding CoT to non-reasoning models helps. 2601.16853 finds RLVR reasoning models more robust on ToM, with traces that spontaneously split "what A knows / what B knows" (perspective-taking, context filtering). A later paper (2608.04646) argues reasoning training gives a more stable way to apply existing patterns, not a new ToM concept. EACL 2026: self-other prefilling elicits more faithful perspective-taking.
  - For us (the other session's think/GRPO runs): check whether RL-trained reasoning traces spontaneously contain "what <role> knows" sections, and whether leak reduction is concentrated in traces that do.
- **Training ToM: shortcuts decide generalization (2026)** — 2606.09092 (From Shortcuts to Reasoning): rule-based RL elicits ToM only when the data offers no cheap shortcuts, and reasoning-RL then generalizes better than SFT across datasets and to higher-order tasks. 2507.15788 / ACL 2026 Findings (Small LLMs do not learn generalizable ToM via RL): RLVR gains on false-belief tasks appear unpredictably, do not transfer OOD, and look like narrow overfitting; prolonged RL exploits dataset statistics. ToM-Synth (ACL 2026 Findings): 27K RL examples from structured social units transfer to ToM/EQ/commonsense benchmarks.
  - For us: our SFT double dissociation fits the shortcut account. Answer-only training on one format (cards, where "the other character's card" is a positional cue) learns access control as a format rule. Design principle for any further training (reasoned SFT, GRPO): remove the shortcut by mixing formats (card/json/prose/dialogue), randomizing card order, and including natural-text injections, then evaluate on held-out natural text.
- **Inoculation prompting (Tan et al., ICLR 2026, 2510.04340; Wichers et al., 2510.05024)** — eliciting a trait in the training prompt reduces its expression at test time, because a less surprising episode puts less pressure on global updates. The training-time context controls what generalizes. Related to PSM.
- **Are LLMs Smarter Than Chimpanzees? (Yang et al. 2026, 2601.12410) [knowledge_state_bench]** — the closest behavioral competitor. KNP: 500 human-validated short natural stories (~93 words), each with one sentence the character cannot know that implies an action; choose the action without vs with that knowledge. Humans 92%; Claude-4.5-Opus 69%; GPT-5.4 61%; GPT-4o at chance. IKD: detect plot holes where a character acts on knowledge they should not have; best LLM 68% vs humans 76%. Models "neglect the knowledge-state constraint even with extensive reasoning". Behavioral only: no mechanism, no K-vs-decision contrast, no interventions. Data public (github DingyiYang/HumanStory).
  - Positioning: they establish that frontier models fail to act on what the character knows. We explain why (decisions read the reality frame; perspective filtering runs only when asked), show the K–decision dissociation, and test interventions. KNP is also an independent, human-validated test set for us (E6).
- **StorySim (arXiv ID not verified)** — controllable story generation from storyboards with precise character perspectives (a character's perspective = what they observe), used to build ToM/world-model evaluations. A possible generator for perspective-controlled natural-text tests. (Note: 2506.10161, downloaded as `storysim`, is actually "Can LLMs Generate Good Stories? Insights and Challenges from a Narrative Planning Perspective" (Wang & Kreminski), which finds that causal planning works within limits but character intentionality and dramatic conflict remain hard.)
- **Says Who? zero-shot focalization annotation (Hicke et al. 2024/2025, 2409.11390)** — LLMs label Genette's focalization modes (internal = limited to one character's knowledge; external = observable facts only; zero = omniscient) about as well as trained annotators (GPT-4o mean F1 ~85%; human alpha 0.55). So models can classify whose knowledge a passage is limited to, yet no work tests whether they act within that limit. This is another "can report perspective, does not act on it" case.

## H. ToM post-training and shortcuts (added 2026-11-13, 04:15)

- **From Shortcuts to Reasoning (2606.09092) [shortcuts_to_reasoning]** — popular ToM datasets admit shortcuts (up to 99% by spurious cues; pure state-tracking questions). After auditing and cleaning, Thinking-RFT (rule-based RL with reasoning) beats SFT and no-thinking RFT on accuracy, higher-order and cross-dataset generalization and counterfactual robustness. Traces and attention ground on causal anchors, not surface cues. Conclusion: RL elicits ToM only when the data has no cheap shortcuts.
- **RLVR for ToM in small models (2507.15788) [rlvr_tom_overfit]** — 7B model trained with RLVR on HiToM / ExploreToM / FANToM: large in-distribution gains, no improvement on held-out ToM benchmarks or new formats; prolonged RL overfits dataset statistics.
- **Reasoning models and ToM (2601.16853) [rlvr_tom_traces]** — RLVR reasoning models' advantage on ToM tests is mainly robustness, not new reasoning paths.
- **KNP / Act-on-Known (2601.12410, "Are LLMs smarter than chimpanzees?")** — 500 human-validated short stories; one sentence is unknowable to the character and implies an action; humans 92%, Claude-4.5-Opus 69%, GPT-4o at chance. Behavioural only. [ec5ee2] built E6 on it (full vs unknowable sentence deleted; access-K; kbridge).
- Implications for our training runs:
  - Our dev training data is card-only, so "the line sits in the other character's card" is a shortcut. R2 shows Qwen took it.
  - GRPO on the same card-only data is predicted to fail to transfer; a null there would not show that RL cannot learn access control.
  - The informative arms are the decorrelated data (dSFT, then GRPO on the same data; Qwen on GPU0) against card-only GRPO (Llama on GPU1).
- **Shoes-of-Others prefilling (EACL 2026 Findings, 2506.05970)** — prefill the output with "Let's put ourselves in A's shoes." and let the model reason; improves ToM in conversational and narrative benchmarks without world-state changes; gains depend on model and data. It is a generated-reasoning method (like our E5d zero-shot "think about what X knows", which only partly reduced the evidential leak), not a single-pass trigger. Contrast with our E5c: a short role-frame conclusion question answered first, then inserted, removed most of the leak.

## I. 问题的措辞能否单独触发“视角”？（为 E7 准备，2026-11-13 05:25）

- **2606.28524**（Olmo2、Pythia 发展轨迹）：“thinks”这类非叙实动词会让模型偏向错误信念的答案，**真实信念条件下也一样**，作者称与前人一致。这说明“心理状态动词”可能只是一个表层线索，让模型无差别地倾向“角色不知道 / 角色想法与现实不同”，而不是触发了真正的过滤。
  - 对 E7 的含义：只看水平会被这种偏向混淆。我们的因果泄漏（原文减删句）在同一问法内相减，可以消掉无差别的偏向；但如果偏向把认可概率压到地板，泄漏也会被机械地压小。因此 E7 要同时报告水平（P(with|removed)）和泄漏，并用“带知识减不带知识”的对比泄漏复核。若“认为”问法的泄漏低，同时删句版本的水平并不低，才算真正的过滤。
- **SimpleToM 2026 修订版**（2410.13648v2）：显式心理状态问题好，行为预测与判断差；让模型复述此前的心理状态答案、配合针对心理状态的思维链，能显著提高行为预测。这与我们的“结论式桥接”一致：把心理状态问题的答案写进决策提示。
- **PICTURE（Jeon & Lee，ACL 2026 长文 1674）**：SimToM 一类“先隐藏角色不知道的事件，再答题”的做法依赖严格的输出格式（JSON、图、故事子集），会损害推理。改为自由形式的思维链后，模型全程看得到角色不知道的事件，必须自己抑制它们。作者验证：在推理中**明确写出“角色不知道某事件”**，模型就能抑制，错误信念任务平均提高 7.3%。
  - 与我们的关系：它测的是信念问题，不是行动问题；而且“不知道”写在模型自己的思维链里、紧接着就答题，相当于我们的访问事实桥接加上推理。我们的 E5c、E6c 显示，**不推理、直接决策**时访问事实只部分有效，写出结论才有效。两者合起来的预测是：访问事实要变成可用的约束，需要一步推理把它转成结论。E5d（零样本推理）和 R 系列可以检验这一点。
- **PercepToM**（2407.06004）：模型能判断谁看到了什么，却不会用这个判断去推信念；先过滤上下文再问信念就能改善。这是“访问事实不被执行”的又一个例子，与我们 E5c、E6c 的访问事实桥接只部分有效一致。

## J. Added 2026-11-13 (morning): SimpleToM and "told to ignore" literature

- **SimpleToM (Gu et al., 2410.13648; ICLR 2026)** — 1,147 short stories; each has a key fact the character cannot perceive. Frontier models answer the awareness question at >95% but predict behaviour at about 50% (GPT-4o 49.5%). Their "mental-state reminder" (the model's own awareness answer in the prompt), combined with CoT, lifts behaviour prediction to 93.5%. The authors read this as a limitation: the application is not autonomous.
  - For us it is a public, human-validated test of the same dissociation. We run it as E8 with our frame contrasts (awareness / reality / conclusion questions, deletion ceiling, access-fact and conclusion bridges, narrator and second-person role-play templates).
  - Caution on reading its numbers: P(naive action) mixes two things an access fact can do. It can **suppress** use of the key fact, or **add** a cue ("unaware → behaves normally"). E5's valence contrast responds only to suppression; additive cues cancel.
- **Instructions to ignore context only partly work**:
  - Context–memory conflict (2506.06485): models do not fully suppress their parametric knowledge even when instructed.
  - Distraction by semantically related irrelevant context (2404.03302; GSM-IC line): related but irrelevant passages flip answers.
  - "Illusion of robustness" (2607.12963): aggregate accuracy hides prediction flips caused by task-irrelevant context.
  - RAG studies: ignore-prompts help a little.
  - Our access facts are the role-play instance of "ignore this", with one difference: whether the information should be used depends on a mental-state judgment (who knows it), and the model makes that judgment correctly.

## J. 比较选项与单项评价：评审文献中的同型现象（2026-11-13 06:35）

- **Tripathi、Wadhwa、Durrett、Niekum，2504.14716**（Pairwise or Pointwise?）：LLM 评审中，成对比较比绝对打分更容易被干扰特征左右（自信、冗长、迎合）。往较差的回答里加干扰特征，就能翻转成对偏好；绝对打分更稳。小模型最明显。
  - 与 E7 的对应：在 KNP 上，二选一的泄漏是是否题的 1.4–2 倍，与动词无关。角色不可知的证据在这里就是一个“干扰特征”：它让一个选项相对更好，成对比较就会放大这种相对优势。
  - 区别：评审文献里的干扰特征与任务无关，我们的干扰证据与任务本身相关，只是不该被这个角色使用。所以问题不只是“成对更易受干扰”，而是**比较两个行动时，模型计算的是“哪一个更好”，这个量天然是在全知框架里定义的**。
  - 要区分“过滤”与“迟钝”：E5c 已有的数据显示，在小说中，是否题（带限定语）对本人经历的敏感度不低于决策（Qwen 0.707 对 0.352；Llama 0.391 对 0.376），他人 / 本人比值更低（Qwen 0.23 对 0.70；Llama 0.39 对 0.42，世界 0.58 对 0.74）。Qwen 上是真过滤，Llama 主要过滤世界证据。E7b 用同一批数据拆分动词与格式。
- **Generic "unaware" cue (E8c) vs the ToM-shortcut literature**:
  - Shapira et al. (2023, "Clever Hans or Neural Theory of Mind?") and Ullman (2023, trivial alterations) showed that ToM-benchmark success often rests on surface cues.
  - Our E8c finds the same thing on the *intervention* side. In all 4 families, a large part of the mental-state-reminder gain comes from "X is not aware that <unrelated fact>". Fact-specific suppression is near 0 in Qwen and Llama at 8B and grows with scale and in Gemma/Mistral.
  - Implication for evaluation: a reminder or prompting intervention on applied ToM should be reported with an irrelevant-unawareness control. Otherwise cue effects get counted as perspective-taking.

## K. 2026 年同一现象的行为记录：知道边界、照样越界（07:40）

- **CHARM（2609.01352）**：多文化角色幻觉基准，40 个真实与虚构角色，时间边界与跨作品边界；可弃权的选择题。两阶段：边界觉察（能否认出问题超出角色所知）与边界遵守（具体问到时能否弃权）。结论：**幻觉主要来自遵守失败，模型常常承认超出了角色所知，然后照样回答**；再把问题交给角色本身检验，许多是“参数知识覆盖”。只有行为，没有机制或缓解。
- **EAST（2607.11363，Google，2026 年 7 月）**：两个各带人设的模型要在四个词中独立选同一个，分对称、非对称、零知识三种条件。只有前沿模型能随认知条件调整。推理中常写出正确的事实（“对方不知道我的职业”），然后照样选自己的人设词，作者称为**推理到行动的落差**，并把错误归为“自我中心的显著性投射”。没有缓解实验。
- **REVERIEMEM（2606.25632）**：针对角色使用自己视角之外事实的“事实越界”，KBF-QA（八部小说，4,386 题），用记忆结构改进，知识边界保真度 +34.6。属于从输入侧控制角色能读到什么，与 SimToM、E8d、E5g 同一思路。
- **ERABAL、CharacterBench、RPEval**：较早的边界一致性维度与边界感知训练。
- **定位**：这些工作都记录了“觉察到边界 ≠ 遵守边界”这一行为现象（CHARM 的觉察 / 遵守、EAST 的推理到行动落差、SimpleToM 的显式 / 应用落差）。我们提供的是它们都缺的部分：
  1. 机制上的定位：决策读现实框架；模型自己的 K 用来门控读取时足以守住边界（E5e）。
  2. 把判断交给决策的各种方式的系统比较：门控读取 > 写出结论 > 写出访问事实（后者主要是泛泛提示）。
  3. 测评格式本身的影响：选项比较比单项评价泄漏更多（E7、E7b）；自由生成与选项比较相近（E10），所以 CHARM 一类选择题测到的遵守失败不是格式产物，单项是否题反而会低估。
  4. 推理中写出“不知道”约束不了决策（R4），与 EAST 的推理到行动落差同型；写成结论才会被执行（E5c、E6c、R5）。

## L. 第四轮：跨领域对照与机制文献（2026-11-13 15:30）

- **Goodfire，mechanistic shaping**（goodfire.com/research/mechanistic-shaping）：把可解释性信号变成训练损失。
  - 两种做法：reliance shaping 惩罚某个概念对输出的影响（用归因估计），概念仍可被表示；expression shaping 惩罚概念本身的激活。概念方向来自探针、SAE 特征或对比激活差，训练中定期重拟合。
  - 结果：胸片捷径、谄媚（7B / 13B / 32B，DPO 后谄媚回到起点，能力保留）、奖励作弊（诚实完成 96–98%），且能迁移到别的禁止文件。
  - 提醒：对内部信号施压会让概念换位置或重编码，监控需要重拟合探针。
  - **与我们的关系**：E16 说明不可知信息被读进来了、只是不该被决策使用。这正是 reliance 而非 expression 的问题：我们要的不是“不表示”，而是“决策不依赖”。可以设想的训练目标是“决策对不可知证据的反事实不变性”（原文与删句输出一致），作用在决策上而不是在理由上。但此前所有训练法（cSFT、rSFT、GRPO）迁移到 KNP 都失败，在找到能定义“不可知”的可迁移信号之前不急于做。
- **Prakash 等，Language Models use Lookbacks to Track Beliefs**（2505.14685，ICLR 2026，Llama-3-70B）：
  - 信念追踪用“回看”：信息复制到地址与指针两处，QK 回路在需要时解引用，OV 回路把内容带过来。
  - 其中的“可见性回看”：可见性句子里生成可见性 ID（约 10–23 层），指针被带到问题与答案词元，在问题位置解引用（约 24–31 层）。
  - 他们只研究了信念问题，没有改变问题类型。
  - **与 E16 形式上一致**：访问信息在读到时就被编码，只在问题位置被取用；决策的作答位置注意力相同，却不使用访问句。可检验的假设是：决策问题不发出“解引用可见性”这一步。可以用他们的交换干预思路，在决策提示的问题词元上移植 K 提示的问题词元状态（之前 F2 在单一最终位置、单层的 DAS 没有找到可移植子空间）。
- **法律心理学：要求陪审团忽略不可采信证据**（Steblay、Hosch、Culhane、McWethy 2006，元分析，48 项研究，8,474 人）：
  - 指示基本无效，证据仍按其内容推动裁决；给出理由时略好。
  - 关键区分：证据因“不可信”被排除时，陪审员能忽略；因“程序原因”被排除时（证据本身真实），他们照用。
  - **对应**：“角色不可能知道”是程序性排除，信息本身真实且有诊断性。现实框架的说法预测，“这条信息是假的”会被决策执行，“角色不知道”不会。→ **E19**。
- **ConfAIde**（Mireshghallah 等，2310.17884，ICLR 2024）：模型在人类不会透露的情境下透露私密信息（GPT-4 39%，ChatGPT 57%），隐私提示与思维链都无效；高层级需要心理理论来判断信息流。与我们的“推理中写出不知道也不约束决策”（R4、E13）同型，区别在于他们看的是输出中的信息泄露，我们看的是决策对信息的使用。
- **Sun、Bai、Dredze，What Is Seen Cannot Be Unseen**（2506.06485，ACL 2026）：被明确要求只依据上下文时，模型仍无法完全压制参数知识；作为判定者时也被自身知识带偏。方向相反（上下文 vs 参数），同属“被告知不要用、仍然用”。
- **隐藏知识**（Gekhman 等，Inside-Out，2503.15299）：内部能排对的答案，外部可能从不生成，平均差约 40%。这是“表示 ≠ 使用”的另一种形式。

## M. 与 E25/E26（主持人笔记）相关的检索（2026-11-16）

- **Control Illusion（arXiv 2502.15851）**、**IHEval（2502.08745）**、**IH-Benchmark（2607.25987）**：系统层与用户层的分离不能可靠建立指令优先级；模型偏好某些约束类型，与它们所在的层级无关。E26 的 user_gm 对 gm_hard 正好在 NPC 设定里检验这一点：如果两者效果相当，“GM 笔记有效”就与系统层无关。
- **CharacterBench（AAAI 2025）**的“边界一致性”、**RPEval（2025）**的“角色外知识泄漏”、**ERABAL / MORTISE**的边界陷阱问题：都测“角色是否答出时代或设定之外的知识”，即被直接问到时的说漏嘴。它们不区分：
  - 同一场景中由叙事交代、但角色看不到的信息；
  - 这些信息放在叙事里还是系统层。
  E25/E26 的问题（秘密放在哪里、怎么标注，NPC 才不用它）在这些工作中没有对应。
- 检索中没有找到专门测“主持人秘密 / 多角色信息不对称”的 NPC 基准。这一设定是我们相对已有工作的增量。

## N. 与 E27–E31（说明的位置）相关的文献（2026-11-16）

- **Gilbert, Tafarodi & Malone (1993) “You can't not believe everything you read”**（JPSP 65(2)）：被试扮演法官读犯罪报告，假信息用红字标出；认知负荷下，被标为假的信息仍影响量刑。Gilbert 的“斯宾诺莎式”解释：理解即接受，“不信”是事后需要努力的第二步，容易被打断。
  - 与我们的对应：K 完成了“不信 / 不知道”的第二步，决策没有完成。这与人在负荷下的表现相似。
  - 关键区别：人的研究通常发现事前警告（forewarning）比事后更正有效；我们在 LLM 决策中看到的正相反，单独成句的事后说明远比前置框架有效（E27c）。待核实 Gilbert 原文中标签的时序是否被操纵。
- **Feng et al.（EMNLP 2025 Findings，arXiv 2505.18555）《Unraveling Misinformation Propagation in LLM Reasoning》**：在数学推理链中，越早插入事实更正，越能阻止错误传播；即使有明确指令，模型纠正错误的成功率也不到一半。
  - 他们的“早”指在模型自己的推理链中尽早更正，防止错误被后续步骤引用。我们的“后”指在输入中，说明紧跟被说明的内容。两者不矛盾：都说明更正要在内容被“用起来”之前、紧贴内容出现。
- **人类的“持续影响效应”**（continued influence effect）：更正能减弱、但不能消除错误信息的影响，效果取决于连贯性、重复与时机等。我们的 E30 中，紧跟信息的提醒能维持 3 轮，与此相容。
- 检索中没有找到在 LLM 中直接比较“说明放在内容之前 / 之后”的研究。E27c、E28 的位置效应可能是新的。
