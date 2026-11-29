# 08i — 第 8 轮外部评审文献核查（2026-11-29）

来源：全部从 arXiv 下载 PDF（pdftotext）逐段读；venue 以 PDF 页眉或 arXiv comments 为准，缺失时用会议官网/proceedings 页核对。只记原文能支持的内容。

---

## 1. Saxena, Janzen, Maaß — "Diagnosing the Explicit-to-Applied Theory of Mind Gap in LLMs"（arXiv 2610.31060v1，2026-10-22，DFKI/Saarland）

**venue**：PDF 无会议页眉，arXiv 无 comments → 预印本（ACL 风格模板，含 "Limitations / Ethical Considerations"，可能投 *ACL，未证实）。

**核实结论：评审描述的数字全部属实，但"方法/训练"含义需要修正。**

- 设定（§2, Table 1）：把 4 个现成 ToM benchmark 切成 explicit 子集 B_E 和 applied 子集 B_A，gap = acc(B_E) − acc(B_A)。SimpleToM（mental-state vs behavior+judgment，3,441 题，二选一）、DynToM（understanding vs transformation）、OpenToM（attitude 作 explicit 代理 vs multihop first-order）、Hi-ToM（无配对 explicit，只看整体）。全部多选题，log-likelihood 打分。
- 模型：Qwen2.5-7B-Instruct、Llama-3.1-8B-Instruct、GPT-oss-20B，3 seeds。
- 两个假设：H1 capacity limitation vs H2 latent competence（§2.2）。
- 数字（§1, Fig.1, Table 16）：Llama-3.1-8B 在 SimpleToM 上 mental-state 99.4%、behavior 28.9%、overall 51.5%（✔）。MS-Reminder 单独 → 63.2%；MS-Reminder+BSTTT → 69.7%（即 +40.8pp ✔）；BSTTT-AR 单独只有 37.1%。BSTTT 在 reminder 之上只加 1.3–5.5pp（Table 5：Llama +2.2，Qwen +5.5，GPT-oss +1.3）。
  - 注意：原 SimpleToM 论文 Table 2 里 Llama-3.1-8B 是 MS 88.1 / behavior 38.5 / judgment 54.6，与 Saxena 的 99.4/28.9 不同（评分方式不同：生成 vs 选项 log-lik）。引用时要标明出处。
- **MS-Reminder** 不是 Saxena 的发明，是 SimpleToM 的 "MS remind"（App. C.3/C.4 明说）：先让模型答 mental-state 题，把题和模型自己的答案作为一轮对话前缀拼进 behavior/judgment 题。
- **BSTTT**（§3）：*test-time*、*per-episode*、*一次性* LoRA（rank 8，top 25% 层，K=3 步，lr 1e-4），在同一 scenario family 的已答 support 题上训练（SimpleToM |S|=1：用同一 family 的 mental-state 或 behavior 题作 support），评一道 held-out query 后 LoRA 重置。目标 AR（选项上的 cross-entropy）vs NTL（对 support 叙事做 LM loss）。NTL 基本零增益；AR 在 Hi-ToM 上 +13–16pp（Table 4），SimpleToM 上只 +1.8–2.5pp。
- Matched ICL（同样 support 放进上下文）常比 BSTTT 好（OpenToM Llama 56.4 vs 43.1）；GPT-oss 相反。Cross-scenario ICL（App. G.1, Table 11）GPT-oss SimpleToM behavior 73.4%。ICL 使 Llama behavior ↑ 但 judgment 26.2→14.0 ↓（选择性恢复）。
- 错误分析 §5.4：三类，其中 (iii) "perspective errors, predictions follow world knowledge rather than the agent's available information" —— 与我们的现象同名，但只是定性描述，无量化、无因果操控。
- Limitations：只 7–20B；全多选；episodic reset 不适合时序任务。

**评审问的几点逐项回答（基于全文）：**
| 问题 | 有没有 |
|---|---|
| 持久训练（训练后在新分布上测） | 没有。只有 test-time 单题 LoRA，且每题重置 |
| 跨格式迁移（训 A 测 B） | 没有系统研究。唯一相近：SimpleToM support 可能是同 family 的 mental-state 题（K 型）用于 behavior query；cross-scenario ICL 是"跨 family"非"跨格式" |
| 绑定到正确 agent / 旁观者信念 | 没有 |
| 反事实世界 / 状态陈述被当作世界证据 | 没有 |
| role-play / 第一人称代 NPC 决策 | 没有（全是第三人称预测题） |
| 机制（激活、patching、probe） | 没有 |
| reasoning 构造错误信念 | 没有（只有 CoT/Scratchpad 作为 prompt 干预） |

**与我们的关系**：它是"K≫D 且部分可由提示恢复"的最新、最直接的同类工作，必须引用；它的 H1/H2 框架和"recoverable but not reliable"结论与我们 K/D 解离一致。我们剩下的空间：(a) 第一人称 role-play 决策而非第三人称预测；(b) 受控的 access 操控（explicit vs implicit access、旁观者信念、状态陈述作世界证据）——它完全没碰"信念被当作证据"这个方向；(c) 持久训练 + 跨格式/跨任务迁移矩阵（K-only → K 迁移但 D 不迁移；D-only → K、D 都迁移）——它只做 test-time 单题；(d) masked-teacher 蒸馏；(e) 机制分析。风险：评审可能会把我们的"K 训练不迁移到 D"看作其 BSTTT 结论的延伸，需要强调持久训练 + held-out 格式 + 选择性（selectivity）指标的差异。

---

## 2. Gu et al. — SimpleToM（arXiv 2410.13648v2，PDF 页眉 "Published as a conference paper at ICLR 2026"）✔

- 1,147 个故事 × 3 题（mental state / behavior / judgment），10 类信息不对称场景，故事避免心理动词。21 个模型。
- Table 2 关键数（MS / behavior / judgment）：GPT-4o 95.6/49.5/15.3；Claude-3.5-Sonnet 97.9/67.0/24.9；Llama-3.1-405B 97.8/58.2/10.0；Llama-3.1-8B 88.1/38.5/54.6（judgment 接近随机）；GPT-5 98.5/64.4/40.0；o1-preview 95.6/84.1/59.5；DeepSeek-R1 97.3/73.8/65.8。
- §5.3 "Test-time interventions are not a panacea"，Table 3（GPT-4o / Llama-405B / Claude-3.5）：
  - behavior：none 49.5/58.2/67.0 → MS remind 82.8/89.5/96.9；SysP 47.3/64.5/68.9；CoT 62.8/57.2/77.2。
  - judgment：none 15.3/10.0/24.9 → MS remind 42.2/25.8/84.1；SysP 14.9/9.9/27.1；CoT 39.2/35.2/39.4。
  - 结论：SysP、CoT 弱；MS remind 让 behavior >80% 但 judgment 仍低（除 Claude）→ "no simple test-time intervention could reliably patch"。评审表述 ✔（准确说：reminder 对 behavior 几乎闭合，对 judgment 未闭合）。
- **训练**：全文无 fine-tuning / training 实验（grep "fine|train|gradient" 仅见数据描述与"safety training"推测）。✔ 无训练。

---

## 3. Cook et al. — "Programming by Backprop: An Instruction is Worth 100 Examples When Finetuning LLMs"（arXiv 2506.18777v2，PDF 页眉 ICLR 2026）✔

- §3：Proactive PBB = Stage 1 在 train 指令上混合 L_decl（只学指令文本，如源码）+ L_exec（执行示例），Stage 2 只用 eval 指令的 declarative 文本训练；Retroactive PBB = Stage 1 学全部指令的 declarative 文本，Stage 2 只给 train 指令的执行监督。
- §5（Fig.3）：只做 Stage 1 或只做 Stage 2 → test 行为 "negligible-to-low"；完整 proactive 课程 Qwen3-14B 达 37% 执行准确率；仍不如指令在上下文中（"less reliable than explicitly conditioning in-context"）；无 CoT 也能部分执行但更低。
- "Retroactive PBB: RL vs. SFT"：Stage 2 用 RL（GRPO）"significantly more effective" 于 SFT；SFT 先记住 train 执行示例，需要更多样本才泛化。✔ 评审表述准确（限 retroactive 设定、random arithmetic 域）。在 Leetcode（预训练熟悉域）retroactive ≈ 只训 train executions。
- 也有：代码表示优于自然语言描述；单条指令可替代最多 100 条执行示例（Fig.5 cipher）。
- **与我们**：最贴切的类比——"declarative 知识（我们的 K/信念陈述）不会自动变成执行（D）"，除非先训练 instruction→behavior 映射。我们 "K-only 不迁移 D" 与其 "Stage 2 declarative alone 无效" 同构；但我们的"知识"是上下文中的观察可达性，不是权重中的规则。

---

## 4. Zhao, Awasthi, Haghtalab — "From Style to Facts"（arXiv 2503.05919v1；NeurIPS 2025 已核：neurips.cc/virtual/2025/poster/118307）✔

- Gemini v1.5 Pro/Flash 微调大规模研究（§1 summary, §4）：
  - QA 格式训练数据最强，Wikipedia 文章式最弱（Fig.4.1/4.2/4.4/4.5）；矩阵不对称：QA 训练 → 文章填空也好，反之不成立。
  - 训练格式与评测任务对齐是强预测因子（热图对角线）。
  - **推理**：事实作为推理链中间步骤出现时更难被提取；"models are generally poor at using finetuned knowledge during multi-step reasoning, even when they are able to surface the knowledge in direct question-answering"（Fig.4.3）。reasoning 评测上 reasoning 训练数据最好、QA 数据反而差；reasoning 训练数据在直接 QA 上弱。作者归因于 random access / reversal curse。
  - 数值信息比类别/情感信息难；"关于 persona 的信息"与"关于现实实体的信息"一样难/易（Fig.4.10）。
- **与我们**："能答（QA）≠ 能在多步使用"以及"格式对齐决定迁移"，与我们 K-only 训练迁移到新 K 格式但不迁移到 D 相合。区别：他们注入的是参数知识，我们是上下文中的 access 约束。

---

## 5. Kong et al. — "From Reasoning Traces to Reusable Modules"（arXiv 2606.18089v2，comments "ICML2026"，PDF 页眉 Proceedings of the 43rd ICML）✔

- 理论：hierarchical latent selection model，atom = skills（局部操作）+ routing mechanisms（中间结果如何选取/复用）；SFT 提供 compound traces，RL 把它们分解为可复用 atom 并重组（Thm 3.1/3.4）。
- 实验：合成字符串变换（沿 Yuan et al. 2025），Qwen 系；OOD = 训练中从未出现的组合。
  - Table 1：同一 SFT（L=3）起点，RL 用 atomic（L=1）→ L=4 OOD 14.8%；RL 用 compound（L=3）→ 42.6%（SFT 基线 4.8%）。
  - Finding 2（Fig.5）：删掉 1/3 atomic skill 后，只回注孤立 atom 不能泛化到更深组合，回注含该 atom 的组合 trace 才恢复。
  - Finding 4（Fig.8）：SFT 在组合 trace 上训练 OOD 更好，**甚至在 L=1 atom 任务上**也更好；SFT 与 RL 组合集不相交时 OOD 最好。
  - §4.6：Qwen3-4B vs Thinking 版数学 trace 的补充分析。
- 评审表述 ✔（"composition training yields better compositional generalization"；SFT vs RL 角色不对称）。
- **与我们**：为"训练动作（复合：判断 access + 选择行动）比只训练判断（atom）迁移更广"提供理论类比；但其 atom 是程序化字符串函数，不是 ToM。注意我们的偏好是避免 training dynamics 主题，只作解释性引用。

---

## 6. Jung et al. — "Prismatic Synthesis"（arXiv 2505.20161v2 PDF 页眉仍为 "Preprint. Under review"；NeurIPS 2025 已核：neurips.cc/virtual/2025/poster/118069）✔

- G-Vendi = 小 proxy 模型（Qwen2.5-0.5B-Instruct）下归一化 loss 梯度（随机投影降维）的 Vendi 熵。>300 次训练（math: Llama-3.2-1B；NLI: DeBERTa-v3-large），控规模与质量。
- Table 1（100K 规模，OOD Spearman ρ）：Math — G-Vendi 0.899 vs Embedding Vendi 0.754、Embedding DisSim 0.751、2-gram entropy 0.736、Skill Set Entropy 0.812；NLI — G-Vendi 0.893 vs 0.841/0.806/0.664。✔ 梯度多样性优于词汇/嵌入多样性。
- 注：embedding 基线并不差（ρ 0.75–0.84），差距是中等幅度；Skill-set entropy 也有 0.81。
- **与我们**：可作为"合成轨迹多样性应在模型梯度空间度量"的方法参考（例如解释为何 D-only 数据迁移更广），属边缘相关。

---

## 7. Allen-Zhu & Li — "Physics of Language Models: Part 3.2, Knowledge Manipulation"（arXiv 2309.14402v2）

- **venue**：ICLR 2025 ✔（proceedings.iclr.cc 2025 条目、iclr.cc/virtual/2025/poster/28369；ICLR 版为扩展摘要，完整内容在 arXiv）。Gemini 所说正确。
- 内容（§1, Results 1–8）：合成 biography 数据预训练 + QA 微调；manipulation 在一半人物上训练、在另一半（只在预训练见过）上测。
  - Result 3：classification（"出生月份是否偶数"）/comparison 不用 CoT 就失败，即使 100% 能提取该属性、即使 25,000 个 QA 训练样本；100 选项比较 250 万样本仍近随机。
  - Result 4：训练中加入 CoT 样本不提升 non-CoT 推理。Result 5：提升提取能力不提升 manipulation。
  - Result 7/8：inverse search 近 0%，与训练方法/数据/规模无关，除非数据里本身有反向表述；GPT-3.5/4 也失败（Result 6/8）。
- 评审表述基本 ✔；需修正一点：inverse search 是"即使用 CoT 也不行"，classification/comparison 才是"需要 CoT（训练+推理）"。
- **与我们**：参数知识 → 操作的失败，与"上下文 access 知识 → 行动"是类比而非同一现象；可在 related work 里一句带过。

---

## 8. Feng & Steinhardt — "How do Language Models Bind Entities in Context?"（arXiv 2310.17191，PDF 页眉 ICLR 2024）✔

- 一句话：Pythia/LLaMA 足够大模型用 "binding ID" 向量把上下文中的实体与属性绑定，因果干预可交换绑定，binding ID 构成连续子空间且距离反映可区分度。与我们"旁观者信念影响目标角色行动"（绑定错位假说）直接相关，可作机制检验的起点。
