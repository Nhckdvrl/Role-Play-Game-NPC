# 08g — 第 6 轮外部评审（GPT / Gemini）文献声明核查（2026-11-28）

方法：逐条打开原文（arXiv abs + HTML 全文，必要时看具体 section/table；arXiv 版本差异单独核对；HF API / GitHub README 查权重）。
经典心理学论文只拿到摘要（Europe PMC / 出版方页面），全文表格数字未核。

结论速览：claim 1 有两处实质偏差（数字来自 v1；"reversible" 没有实现）；claim 6 里 CRPO / RAPO 没有公开权重；其余基本准确。

---

## 1. Ho et al. 2026, "Language Models Can Control Their Own Attention"（Declarative Attention, DA），arXiv 2609.02737

- **存在**。作者 Namgyu Ho, Huzama Ahmad, Woosung Koh, Se-Young Yun（KAIST AI）；Tal Schuster, Cicero Nogueira dos Santos（Google DeepMind）。v1 2026-09-02，v2 2026-10-14。
- **Tags**（§2）：`<global>`（全上下文）/ `<focus magic_chunks="2">`（指定 chunk）/ `<local>`（"attends to no context segments"）+ `<answer>`。上下文被切成 "Magic Chunk N"。何时用、用几次都不限制。
- **实现**（§2.3, §4, App. B.3）：vLLM；FSM 像 parse tool call 一样解析输出流，每个 decode step 更新 mask；通过 hook attention metadata builder **改写 vLLM block table**，不改 kernel/scheduler，FlashAttention 只是少读 block（保留区间向外取整到 block 边界）。只作用于 global attention 层（SWA、GDN 层不动）。scaffold（system prompt、question、instruction）和已生成的 response **始终可见**。
- **只在 decode**：prefill 不做 mask（roofline 估计"excludes prefill, which DA does not reduce"，§5.2）；§6.1："During prefill, the tokens visible to `<local>` were contextualized using the full context"，作者**假设**这些 KV 携带了被 mask token 的间接信息（"carry indirect information about the masked tokens"）。无 prefill 重算。
- **"reversible"：评审说法不准确**。KV 不被 evict（§2.3 只是限制 read；§8.4 "the sequence is never edited"），所以逐步 mask 本身是非破坏的；但 "reversible context compaction"（out-of-focus 内容 offload 再不重 prefill 地恢复）只在 §8.4 作为**未来工作**提出。
- **数字：评审引用的是 v1 摘要**。v1：Gemma-4-31B 52.0% / Qwen-3.6-27B 31.1% attended-token 减少，掉点 1.27pp / 2.75pp。**当前 v2**（摘要 + §5.1 Table 2）：45.8±5.6% / 19.6±7.4%，掉点 1.40±0.17pp / 2.10±0.33pp（三次 run 均值）。15 个长上下文 source（RULER、LongBench v1/v2、LooGLE、ZeroSCROLLS；E.3 另 6 个）。还测了 Gemma-4-E4B/12B、Qwen-3.5-4B/9B，以及 DeepSeek-V4-Flash（§6.5）。
- **纯 zero-shot prompting，无训练**，thinking 关闭；"We leave post-training for DA to future work"（§8.2）。
- **与我们的关系**：直接是 self-gating（a）的工程先例——模型自己声明 attention 范围、decode 时改 block table、共享 KV。但两点差异关键：(i) DA 的目标是效率（选"该看"的），我们要的是**按角色 access 屏蔽**（选"不能看"的）；(ii) DA 明说 prefill KV 已经被全上下文污染，并怀疑存在间接泄漏——这正是我们"story KV untouched 但只挡 Q/A 位置"方案需要正面量化的问题（我们已有结果显示这样挡就能恢复角色一致行为，可以作为对 DA §6.1 假设的一个反向/补充证据）。

## 2. Guo et al. 2026, "Asking What a Director Sees Can Change What Vision-Language Models Choose"，arXiv 2610.29318

- **存在，基本准确**。作者单位：Stanford（Guo, Yang）、CUHK（Ren）、UMD（Zhang, Sun, Yang）。2026-10-21。
- 任务（§3, Table 1）：渲染的 Director Task，3–4 个编号方块，一个隔板挡住最大的那个（hidden block）；160 个场景。Question A = "Which numbered blocks can the director see?"，Question B = mean / move。baseline 只删掉 Question A。
- 效应（Table 5，move，有 vs 无 visibility question）：gpt-5.5 +11.8、gpt-5.6-sol +11.8、gpt-6-sol +46.0、gpt-5.6-terra +88.3、gpt-5.6-luna +77.4、gpt-6-luna +41.0、Qwen3.8-27B +16.9（Table 2 另一 batch：Qwen +17.5）。→ "6 个 GPT 模型 +12–88pp、Qwen +17pp" 准确（11.8 四舍五入为 12）。mean 条件下增幅很小（≤+3.6）。
- 318/334（§5, Table 11）：有问题条件下 Qwen 的 334 次 hidden-block 选择中，318 次 trace 里认为 director **看不到**所选方块——作者解读为"视角被陈述后又被搁置"，而非缺信息。准确。另：own-view 解读 39% vs 12%。
- 显式陈述可见方块（Table 2）：terra +1.5（n.s.）、gpt-6-sol +20.8*、luna 0.0、Qwen −23.6*；§6 的组合约束（说明 director 知道什么、指的是什么）下 "正确报告 + hidden 选择" 联合率 <1%。
- **关系**：几乎是我们 K-D 分离 + "先问 K 反而更糟"的 VLM 平行证据（K 正确但 D 违背、指令改变动作基础）。需要在 related work 里明确对比；他们没有任何机制干预。

## 3. 心理学三篇

- **Wardlow Lane, Groisman & Ferreira 2006**（Psych Sci 17(4):273–277）：准确。说话者描述共享物体，存在仅说话者可见的尺寸对比物，用对比形容词（"small"）即泄漏。一半试次被指示 conceal 私有物体身份；摘要原话："the conceal instruction caused speakers to refer to privileged objects more than they did in the baseline condition"。具体百分比未取到全文。后续：Liersch & Wardlow Lane 2012（指令 + 金钱激励时泄漏最多）。
- **Wilson & Brekke 1994**（Psych Bull 116(1):117–142）：框架准确。mental contamination = 由不可访问/不可控的心理加工导致的不想要的反应；correction 需要觉察、知道方向和大小、有动机、有能力控制；纠正可能 under / over / 无调整（overcorrection 是框架中的明确可能结果）。仅核了摘要与二手综述。
- **Keysar, Lin & Barr 2003**（Cognition 89(1):25–41）：准确。Exp 1 参与者自己把物体藏进袋子（只有自己知道），director 的描述与之匹配时仍常把它当所指，有人甚至去拿袋子；Exp 2 参与者认为 director 持有错误信念时同样。摘要："a stark dissociation between an ability to reflectively distinguish one's own beliefs from others'" 与日常运用。具体百分比（常被引的 "71% 至少一次"）本次**未核实**。

## 4. "Faithfulness as Information Flow"（Jia, Benton, Easley），arXiv 2605.24286

- 单位：Michigan State + Anthropic（Fellows Program）。2026-05-22。
- 四种训练期干预（§5, Table 2, App. A），**都不改 rollout / reward / advantage，只改 policy update**：
  - **Update Mask**：update 时 forward 把 answer→prompt 的 attention logit 设为 −∞（Eq. 7），即**answer 在算 loss 时不能读 prompt**（rollout 时没变）。不兼容 FlashAttention，O(s²)。
  - **Gradient Mask**：forward 不变，对 answer→prompt attention 边加 stop-gradient（Eq. 8，挡关于 attention weights 与 values 的梯度）。同样 O(s²)。
  - **CoT Gradient**：masked linear layer（Eq. 9），forward 数值相同，只有 CoT 位置贡献参数梯度。兼容 FlashAttention。
  - **FACT**（Faithfulness-Adversarial CoT Training）：对 prompt hidden states 做 FGSM 式扰动（Eq. 10）后重算 update loss（§5 说某层 ℓ，App. B 说 embedding 层；ε=0.05/0.2）。
- 任务：hinted arithmetic（Gemma3-1B-IT，hint 75% 正确）、可 reward hack 的代码修复（CodeContests，Gemma3-4B/12B-IT）、DAPO-Math（Qwen2.5-7B-Instruct）。
- 结果（多在图里）：干预提高 hint mention / hack 的 verbalization；CoT Gradient 在 wrong-hint 例子上准确率明显更高；代码 hidden-test 准确率都在 ~0.32；DAPO-Math 上 CoT Gradient 无提示准确率与 vanilla 持平，隐式 verbalization ~0.9 而 vanilla 下降。
- **OOD**（§6.4）：无 hint 训练、测试时注入错误 hint → **两者跟随错误 hint 的比例相当**，鲁棒性没改善，收益只是"跟随时更透明"。Update/Gradient Mask 在 7B 上因 O(s²) 不可行。干预不消除 hack，只让它更可见。
- **关系**：对（c）"让中间认知状态因果驱动动作"最直接的方法先例——Update Mask 就是训练期的"answer 不能直读 prompt，必须经 CoT"，和我们推理期"Q/A 位置不读隐藏句"的 mask 同构。但他们的 OOD 负结果提醒：信息流约束带来的是可监控性，不一定带来行为改变。

## 5. "From Belief Inference to Task Action"（Yin et al.），arXiv 2610.34759

- 单位：CUHK-Shenzhen、ByteDance、深圳大数据研究院。2026-10-26。
- 五个层级（§4.1）：world understanding / information access / belief / decision / execution。环境：C-WAH（VirtualHome 上，43 configs）与 CalBench（90 个 source task）。
- 信息不对称：C-WAH 由真实路线、观察、消息构造个人历史，参考信念由规则 replay 得出；CalBench 有 PUBLIC vs PRIVATE 变体（更新只发给部分人）。作者称之为**同一任务的匹配变体，不是 counterfactual worlds**。
- 控制（§4.3, Table 1）：supplied access、supplied beliefs（**评估器计算的正确信念**）、文本 vs 符号表示、结构化 vs 叙事历史。**没有喂错误/反事实信念，也没有把模型自己生成的信念回填**（"The former answer is not passed to the latter"）。
- 数字核对：Claude Opus 5.5 在 CalBench 91 个故事上 455/455 信念全对，但 309/455 = 67.9% 方案是主观最优（在提出者自己已知日历下可行且位移成本最小）；Table 1 另一分母下为 68.9%。Qwen3.5-27B 在 C-WAH supplied beliefs 后任务成功 55.0%→75.0%。Qwen3.5-4B：given-belief decision 100%，但 native 续写任务只 20.0%。准确。
- 模型：Qwen3.5-4B/9B/27B、Claude Opus 5.5、Gemini 3.1 Pro Preview、GPT-6.1 Sol。无训练、无 attention 干预、**无 role-play/persona 框架**（只是故事中具名 agent，提示"只用自己的信息"）。
- **关系**：与我们的 K-D 分离最接近的同期工作（belief 恢复 ≠ 用于决策），且其 supplied-belief 就是（b）transplant 实验的"correct belief"一臂。我们的差异：角色扮演 NPC、反事实世界、可观察 vs 不可观察的显式 access 操纵、own-generated / counterfactual belief 两臂、以及机制干预（attention mask）。

## 6. 权重发布

- **HER**（arXiv 2601.21459，Du et al.，Fudan 等）：**已发布**。`ChengyuDu0123/HER-32B`（HF 卡标为 HER-RL，即 RL 后最终模型；base Qwen/Qwen3-32B，33B BF16，Apache-2.0）+ `ChengyuDu0123/HER-RM-32B`（生成式 reward model，base Qwen3-32B）+ `ChengyuDu0123/HER-Dataset`。SFT checkpoint 未见单独发布。输出格式：`<system_thinking>`（第三人称规划）/ `<role_thinking>`（角色第一人称、对他人隐藏）/ `<role_action>` / 纯文本对白。
- **CRPO**（arXiv 2605.25511，Tang et al., HIT-Shenzhen 等，ICML 2026 poster）：backbone Llama-3.2-3B-Instruct 与 Qwen3-8B；**只发布代码**（github.com/Toyhom/CRPO，EasyR1/verl 训练脚本），HF 上**未找到 CRPO 权重**（该作者 HF 只有一个早期 Qwen2.5-0.5B roleplay reward model）。
- **Psy-CoT / RAPO**（arXiv 2606.27025，Xu et al.，标注 NeurIPS 2026）：RL 训练 Qwen2.5-7B-Instruct、Qwen3-4B-Instruct、Llama-3.1-8B-Instruct；Psy-CoT 无训练评测还用了 Qwen2.5-14B、Llama-3.3-70B。App. I："plan to release this model after acceptance"——**目前未发布**，无代码/权重链接。

## 7. OPCD（Ye, Dong, Wu, Huang, Wei；Microsoft Research），arXiv 2602.12275

- 是 **On-Policy Context Distillation**：student **不带 context** 自己采样，在每个 token 上最小化与**带 context 的 teacher**（冻结；可同模型或更大模型）的 reverse KL（top-256 近似）（§3, Eq. 1–2）。对比 off-policy CD（teacher 样本 + forward KL，exposure bias）。
- 应用：experiential knowledge（把过往解题经验整合进参数）与 system prompt distillation。
- 关键发现：OPCD 超过 in-context 和 CD（如 Qwen3-8B 数学 79.7 vs in-context 77.6 / CD 78.5，Table 1）；OOD（IF-Eval、跨域医疗）保持更好（约高 2–4 点，§4.5）；小 student 可从大 teacher 学经验，而直接把知识塞进小模型 context 反而可能掉点（§4.4）；teacher-student 远好于 self-distillation（后者可能发散，Table 5）。
- **关系**：若（c）走"把 access-gated 推理期行为内化到权重"，OPCD 是现成范式：teacher = 带 access mask（或带正确信念）的同一模型，student = 无 mask 的模型自己 rollout。

## 8. 可选

- **Havasi, Parbhoo, Doshi-Velez, NeurIPS 2022 "Addressing Leakage in Concept Bottleneck Models"**：确认。soft concept 概率向 label predictor 泄漏额外信息；hard concept 避免泄漏但性能差（归因于 Markov 假设与不灵活的 concept predictor）；方案是 side channel（学 latent concept）+ autoregressive concept predictor。与我们"中间 belief 状态是否真的是唯一通道"的问题同构。
- **FRODO**（Paul, West, Bosselut, Faltings, "Making Reasoning Matter", Findings EMNLP 2024, arXiv 2402.13950）：确认。12 个 LLM 的 causal mediation 显示答案不可靠地依赖中间推理；FRODO = inference module（隐式因果 reward 学生成正确推理步）+ reasoning module（counterfactual + causal preference 目标学忠实地基于中间推理作答），OOD 泛化更好。
