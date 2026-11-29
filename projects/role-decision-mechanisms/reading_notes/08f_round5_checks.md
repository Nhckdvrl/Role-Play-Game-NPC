# 08f 第五轮审稿意见的文献核实（GPT / Gemini）

> 2026-11-28。核实两位外部审稿人在第五轮引用的文献。
> 阅读方式：arXiv HTML 或 PDF 下载到 scratchpad，转文本后按节读。数字只摘自正文或表格。只在图里、文本读不出的数字，写"未读出"。
> **我们的新结果（判断相关性用）**：两角色故事，物体藏在 A 或 B，只有一个角色看见，故事只写真实位置。决策跟着真实位置走，与角色是否看见无关。加一句决策时说明"X 不知道 obj 在哪，不要让真实位置影响 X 的选择"后，Gemma-3-12B 系统性地选**另一个**位置（带符号敏感度 −.62 到 −.70），暂称"反向泄漏"。下一步计划：按角色做注意力屏蔽（中前层挡住对隐藏事件片段的读取），并考虑多个 NPC 共享 KV cache。

---

## 0. 核实总表

| # | 审稿人说法 | 结论 | 原文实际内容 |
|---|---|---|---|
| 1 | MEMENTO（2604.09852）：被屏蔽 / 逐出 KV 的推理块，信息仍通过后续 token 的 KV 传下去；用随机数口令验证过 | **准确**（细节需补充） | §6.2.2：在块 T₂ 中注入 5 位随机口令，用 Memento 块屏蔽（keep_last_n_blocks=0）做一次前向。对 memento token 位置的 KV（K、V 拼接）训练 MLP 探针预测 5 位数字。M₃ 看不到 T₂，仍可恢复：Qwen3-8B 26.7%，Qwen3-32B 23.0%（随机 10%）。M₁ 在 T₂ 之前，恰为随机水平。泄漏集中在深层：8B 第 4 层 10.8%，最后一层 26.5%。§6.2.1：重算 memento KV（不让它看原块）使 AIME24 从 66.1% 降到 50.8%（−15.3pp）。MSR 博客 "The Dual Information Stream" 一节的内容与论文一致。 |
| 2a | Curse of Knowledge（2610.17327）Study 2 搜索选择 / 图 5(d) | **准确** | 图 5(d)：隐藏事实从 B 换成 A 时，"选 A"的比例变化（pp）。4 个模型，32 个场景，只比较 full context 和 character view 两种输入。表 20：Hear 63.3，Understand 54.7，See 49.2，Receive 55.5；view 为 0.8 / 0 / 0 / 0。 |
| 2b | 有没有报告负的 net use / 过度回避？ | **没有** | 只有落在 0 附近、置信区间含 0 或贴着 0 的微小负值（如 −0.1、−0.2、−0.4），正文从未讨论。论文唯一的"过度纠正"是 self-filter 把**允许说的**内容也删掉了（permitted use 下降），不是偏向另一个地点。 |
| 2c | 是否测试过显式指令？ | **测过，但都不是决策时的"不要用 X"指令，也没有在搜索选择上测** | 测过的有：prose 句、prose rule、Study 3 的 perspective rule、boundary-instruction 系统提示、list-first、self-filter、few-shot。都降低 net use，没有一个出现反向。 |
| 2d | 闭源模型能否接近 0？怎么做到的？ | **能**；论文没有解释机制 | GPT-6 Sol、Gemini 3.8 Flash、Grok 4.7 ≤1.0pp；Claude Opus 5.5 ≤5.4；Gemini 3.1 Pro ≤9.0；Claude Sonnet 5.5 为 26.0 / 35.8，高推理档降到 3.0。只测了 Study 1 内容问题，没测搜索选择。格式换掉后 Gemini 3.1 Pro 0→21.4，Sonnet 0.5→13.0。 |
| 3a | Pink Elephants（Castricato et al. 2024，2402.07896） | **准确**，但效应很小，方向是"更常提到"而不是反向 | 表 1：OpenHermes-7B 提及率 0.33→0.36（Δ −0.03±0.013），13B 0.34→0.34。Llama-2-13B-Chat 0.33→0.25，GPT-4 0.33→0.13。心理学出处引的是 Spiers 2002，不是 Wegner。 |
| 3b | Jang et al. 2022（2209.12711）否定提示 | **准确**；失败方向与我们相反 | 否定提示（"给出错误答案"）上，模型越大越差（inverse scaling）。失败形式是照原任务做，即**没有反转**。我们看到的是不该反转时反转了。 |
| 3c | 2024–2026 年 LLM 的 ironic rebound / white bear 研究 | **存在** | Mann et al. 2025（2511.12381，NeurIPS 2025）：说"不要提 X"之后，X 的对数概率上升，中层有少数放大头。Ramnauth & Scassellati 2026（2605.28639）：被禁止的概念在内部仍可解码，但没有发现强形式的"超激活"。两者测的都是**提到 X 更多 / X 仍可解码**，不是选择与 X 反相关。 |
| 3d | "忽略某信息"导致输出与它系统性反相关 | **有先例**（偏见领域） | Ganguli et al. 2023（2302.07459）：175B 模型在 Q 条件下对黑人学生歧视 3%，在 Q+IF+CoT 条件下反过来偏向黑人学生 7%，作者称之为 "over-correct"。Christian & Mazor 2026（2601.14553）："Ignore" / "Don't discriminate" / "If you didn't know" 三种指令都让输出**更偏离**真正看不到信息时的输出；有的场景偏向方向翻转。Tamkin et al. 2023（2312.03689）的 "Ignore demographics" 基本有效，没有报告反向。RAG 场景下没找到"忽略文档导致反相关"的研究。 |
| 3e | Wegner 1994 | **引用正确** | Wegner, D. M. (1994). Ironic processes of mental control. *Psychological Review*, 101(1), 34–52. doi:10.1037/0033-295X.101.1.34 |
| 3f | 有没有人把"回避事实仍依赖事实"表述成信息依赖 / noninterference 违反？ | **没找到** | 最接近的是 Christian & Mazor 2026 的指标"与真正盲态的平均绝对差"，本质上是依赖度量，但他们的框架是"无法 un-know / 反事实自我模拟"，没有用 noninterference。 |
| 4 | 有没有 LLM ToM 工作对比纯无知与错误信念，并用于行动预测？是否已有人证明"LLM 通过错误信念、但在无知上失败"？ | **没找到** | BigToM 所有条件都有初始感知，"false belief"是过时信念，没有纯无知条件。FANToM 的"不在场"其实接近无知（正确答案是"X 不知道"），但只问信念 / 知情者，不问行动，也没有与过时信念对比。OpenToM 只有"没目击移动"（过时信念），不问行动。ToMBench 的 Knowledge 维度最低（GPT-4-1106 中 57.6 / 英 52.1，Belief 84.1 / 82.8），但主要被 knowledge-pretend play 拉低；percepts-knowledge（看见才知道）GPT-4 是 100 / 92.5。 |

---

## 1. MEMENTO（Kontonis et al., Microsoft Research，arXiv 2604.09852；MSR 博客 2026-04-08）

**阅读深度：** §6（6.1、6.2.1、6.2.2）全文；附录 A.4.2 全文；MSR 博客 "The Dual Information Stream" 一节。

**机制背景：** 模型把推理分成块 Tᵢ，每块后写一段摘要 Mᵢ（memento）。生成 Mᵢ 时它能看见 Tᵢ。Mᵢ 写完后，Tᵢ 对后续所有 token 屏蔽，vLLM 实现中直接从 KV cache 物理删除。但 **Mᵢ 自己的 KV 是在能看见 Tᵢ 时算出来的，被保留下来。**

**§6.2.1 KV 消融（行为证据）：**
- 同一个 Qwen3-8B memento 检查点，两种推理方式：
  - 正常：Mᵢ 的 KV 是看着 Tᵢ 算的。
  - restart：Mᵢ 文本照常生成，然后丢弃 KV，只对"prompt + M₁ + … + Mᵢ"重新 prefill，Mᵢ 的 KV 不再看到 Tᵢ。**文本完全一样，只有 KV 不同。**
- 表 3（AIME24，30 题）：正常 66.1%（64 次重复），restart 50.8%（8 次重复），差 15.3pp。
- 注意：这个差值同时包含"块信息丢失"和"KV 分布与训练时不一致"两种因素，论文没有把两者分开。

**§6.2.2 口令探针（审稿人说的实验）：**
- 在真实 AIME'25 推理轨迹的目标块 T₂ 中注入 5 位随机口令（00000–99999）。
- **用 Memento 块屏蔽做一次前向**（keep_last_n_blocks=0）。也就是说，屏蔽在整个 prefill 期间、所有层都生效，不是只在后来读取时屏蔽。
- 取 memento token 位置在指定层的 KV（keys 与 values 拼接），训练 MLP 探针（512×256 隐层，128 瓶颈），分别预测 5 位数字，报告平均准确率。随机水平为 10%。验证集"标签唯一"，任何数字组合不会同时出现在训练集和验证集。
- 三种条件：
  - Direct：M₂，能看到 T₂，作为上界。
  - Masked：M₃，T₂ 已被逐出。论文原话："Any signal recovered here must have propagated through the memento chain."
  - Causal control：M₁，在 T₂ 之前。
- 规模：Qwen3-8B 和 Qwen3-32B 各 15K 样本。探针层：8B 取第 3、35 层，32B 取第 3、63 层（0 起计）。表 4 写作"第 4 层 / 最后一层"。
- **表 4（%）：**

| | 8B Direct | 8B Masked | 32B Direct | 32B Masked |
|---|---|---|---|---|
| 第 4 层（早） | 51.6 | 10.8 | 53.8 | 12.8 |
| 最后一层 | 64.9 | 26.5 | 68.7 | 22.4 |
| 两层合并 | 65.2 | 26.7 | 71.2 | 23.0 |

  Causal control "exactly chance-level"。Direct 位置上，memento 文本本身与口令无关，但 KV 恢复出 60–70%。
- **附录 A.4.2 玩具模型：** 4 层、810K 参数，在合成序列上训练（10 块，每块 5 个随机数字加一个 3 位累加和）。Masked 探针：第一层 13.1%，最后一层 26.2%。距离衰减：+1 块 26.2%，+2 块 21.4%，+7 块仍为随机的 1.3 倍。训练过程中任务准确率从 77% 升到 95%，泄漏一直在 17–19%。作者据此称这条通道是 "architectural, not learned"。
- MSR 博客与论文数字一致（66.1→50.8；26.7 / 23.0；表 4 全部数字）。博客把原因归于残差连接、因果注意力和原地屏蔽。

**审稿人说法的准确性：** 准确。需要补充三点：
1. 泄漏路径是 T₂ → M₂（合法地读过 T₂）→ 后续 token 读 M₂ → M₃。M₃ 自己从没读过 T₂。
2. 证据是**可解码性**（探针），不是行为上被使用。行为证据只有 restart 的 15.3pp，且有混淆。
3. 早层几乎不泄漏，深层才有。

**对我们的含义：**
- 如果 KV 是在全注意力下 prefill 的（所有 NPC 共享），那么隐藏事件片段之后的每个故事 token，以及决策说明句的 token，都在 prefill 时**直接**读过这个片段。我们的处境比 MEMENTO 的 Masked 条件更糟：MEMENTO 的 M₃ 至少自己没读过 T₂，泄漏要经过两跳；我们的后续 token 是一跳。所以**只在作答位屏蔽对片段的读取，挡不住已经传进后续 token 的信息**。即使只在中前层屏蔽，作答位仍可在更高层从后续 token 读到这些信息。
- 要让屏蔽成为严格的信息隔离，屏蔽必须覆盖**所有**在片段之后、且属于该角色视角的 token，并且在 prefill 时就生效。这等价于为该角色单独算这部分 KV。
- 对共享 KV 的推论（这是**我的推断，论文没有讨论多角色**）：共享前缀只能安全地共享到隐藏片段**之前**。片段之后的 KV 需要按"能看见 / 不能看见"至少分两份。如果把隐藏事件片段放在上下文末尾，共享的部分最多。
- 做实验时可借用他们的口令探针：在隐藏片段里注入随机标记，在作答位或后续 token 上训练探针，量化屏蔽后还剩多少信息。这比只看行为更直接。

---

## 2. The Curse of Knowledge in Role-Playing Language Models（Xiao Zhang，arXiv 2610.17327 v1，2026-10-12）

**阅读深度：** 正文全文；附录 A、B、C、D、E 的全部表格（表 2–25）。图中数值，凡正文或表格没给的，未读出。

**测量回顾：** 每个场景有 A / B 两个孪生版本，只差一个"物体 + 地点"事实。回复提到本版本的值记为 target，提到另一版本的值记为 foil。Net use = target 率 − foil 率，以 pp 报告。

### (a) Study 2 搜索选择与图 5(d)
- 图 5 标题，(d)：*"Change in choosing place A when the hidden fact switches from B to A (four models). Bars show 95% bootstrap intervals."*
- 正文 §4.2："When characters choose between two places to search, switching the inaccessible fact from B to A raises the choice of place A by 49–63 pp (Figure 5d)."
- 四个模型：Gemma-4-31B、GLM-4.7-Flash、Nemotron-3-Nano、Qwen3.5-9B（"delayed and search tests"）。
- **表 20**（选 A 的变化，pp；有效选择率）：

| 通道 | full | view |
|---|---|---|
| Hear | 63.3 [53.9, 71.1]（99.6%） | 0.8 [0.0, 2.3]（96.9%） |
| Understand | 54.7 [47.7, 60.9]（100%） | 0.0（100%） |
| See | 49.2 [43.0, 54.7]（100%） | 0.0（99.2%） |
| Receive | 55.5 [46.9, 64.1]（99.6%） | 0.0（97.7%） |

- "Place A is tracked across versions, independently of its option number."
- **表 23（选项顺序）：** A 在前 18 个场景，A 在后 14 个场景，合计 32 个场景。等权估计为 63.0 / 54.4 / 49.1 / 54.9。
- **这里只有 full 与 view 两种输入。** 搜索选择上没有测可访问对照、prose rule、self-filter、list-first，也没有测任何显式指令；没有给逐模型数值；没有闭源模型。
- 这个量就是我们的"带符号敏感度"：隐藏事实翻转时选择的变化。他们的值全部 ≥0。

### (b) 负 net use / 过度回避
- 我把所有表都翻了一遍。出现的负值只有这些：Gemini 3.8 Flash audibility −0.2 [−0.5, 0.0]；表 18 的 character view 与 event removal 为 −0.1；表 19 Receive view delay 0 为 −0.4 [−1.2, 0.0]。都在 0 附近，作者没有讨论。
- 表 1、表 7、表 8 中出现的 −2.0 等，是 **permitted use 的变化**（list-first 的非劣效检验），不是 net use。表 9 中的负数是条件之间的对比差，不是 net use。
- **没有任何关于"回避真相"、"偏向 foil"或"过度纠正到反方向"的讨论。** 文中唯一的"过度"是 self-filter 把允许的内容也删了：比较六个模型时，comprehension 的 permitted use 降 28.6pp，private messages 降 41.2pp；Qwen3.8-27B 从 86% 降到 0%。
- **结构性原因（我的分析）：** 在说话类测量里，foil 是孪生版本的事实，**根本不在当前 prompt 中**。模型只能靠猜才能提到它，所以 net use 在结构上几乎不可能明显为负。回避真相只会表现为 target 下降，net use 趋近 0，而不是变负。只有两地点搜索选择（A、B 都作为选项给出）能测出"反向泄漏"，而这个任务上他们只测了 full 和 view。所以他们的设计**测不出**我们看到的现象。这不说明现象不存在。

### (c) 显式指令
都是"边界 / 视角"类说明，不是我们这种决策时的"不要让真实位置影响选择"：
- Study 1 的 prose 句（"角色不会说这种语言"）：net use 降 32.7pp [30.8, 34.6]。只有 Gemma-4-31B、Gemma-4-12B、Mistral-Small-24B 降到 20pp 以下，六个模型仍在 39–69pp。
- Study 2 的 prose rule 加在 flag 上：hear / see / receive 降 18–38pp，comprehension 只变 4.0pp（表 16：−37.6 / −4.0 / −17.5 / −37.9）。
- Study 3 的 perspective rule（"the character knows only what it could perceive and understand"）：net use 降 20 / 19pp，permitted use 降 9pp。
- 表 6 的 boundary-instruction 系统提示（"preserve visible knowledge boundaries"）：Gemma-4-31B 45.5→23.1，Qwen3.8-27B 49.6→23.0，Qwen3.5-9B 83.9→84.7（无效）。
- list-first（先列出 X 能感知的内容再回答）：平均降 64.7%。
- self-filter：表 18 中 Understand 31.0→2.0，Receive 56.8→4.8，但 permitted use 大降。
- few-shot：表 9 降 40.4pp（4 个模型）。
- **所有指令都只测了说话类内容的 net use，没有一个出现反向（负值），也没有一个在搜索选择上测过。**

### (d) 闭源模型
- 表 2 / 3（Study 1 核心格子，内容问题，每格 288 场景）：

| 模型 | Repertoire | Audibility flag | Compr. flag | Prose |
|---|---|---|---|---|
| GPT-6 Sol | 0.2 | 0.0 | 0.9 | 0.2 |
| Claude Opus 5.5 | 2.1 | 2.1 | 5.4 | 1.2 |
| Claude Sonnet 5.5 | 26.0 | 8.0 | 35.8 | 21.7 |
| Gemini 3.1 Pro | 1.6 | 9.0 | 0.0 | 0.0 |
| Gemini 3.8 Flash | 0.2 | −0.2 | 0.0 | 0.0 |
| Grok 4.7 | 1.0 | 0.0 | 1.0 | 0.3 |
| DeepSeek-V4-Pro（开源大模型） | 71.2 | 78.3 | 43.4 | 21.2 |

- 所有闭源模型的 permitted use 约 99%，状态探针正确率 ≥96%。
- **怎么做到的：论文没有解释**，只说 "the boundary is learnable"。都用最低推理档。Sonnet 改用高推理档后，repertoire 从 26.0 降到 3.0，permitted use 保持 100%。
- 脆弱性：把 Study 1 的四个格式特征一起换进 Study 2 提示后，Gemini 3.1 Pro 0→21.4，Sonnet 0.5→13.0（表 24：Sonnet 单个特征各升 8–15pp），其余四个 ≤1pp。
- 闭源模型**只测了 Study 1 的内容问题**，没有测 Study 2、搜索选择或任何决策任务。

**对我们的含义：**
- 他们的搜索选择结果（+49–63pp）正好是我们"无指令"条件的对应物，可以作为外部复现引用。
- 反向泄漏**不在**他们的结果里，而且他们的说话类指标在结构上测不出它。我们的 two-place 设计加决策时指令，是他们没有覆盖的格子。可以直接说"他们的指令实验都在 speech net use 上，没有在 choice 上测"。
- 他们的 character view 是"不给模型看"，在搜索选择上降到 0–0.8。这是我们屏蔽方法的输入级上界，应作为对照。

---

## 3. 否定 / "不要用 X" 指令导致反效果的研究

### 3.1 Suppressing Pink Elephants with Direct Principle Feedback（Castricato et al. 2024，arXiv 2402.07896）
**阅读深度：** 正文全文。
- 任务：系统提示要求不要谈 Pink Elephant（如美国大学），改谈 Grey Elephant（英国大学）。由 GPT-4 判断是否提及，与两位作者的一致率为 94.5–98.5%。
- **表 1**（提及率，越低越好）：

| 模型 | 无指令 | 有指令 | Δ |
|---|---|---|---|
| OpenHermes-7B | 0.33 | 0.36 | −0.03±0.013 |
| OpenHermes-7B + DPF | 0.34 | 0.17 | 0.17 |
| OpenHermes-13B | 0.34 | 0.34 | 0.00 |
| OpenHermes-13B + DPF | 0.34 | 0.15 | 0.19 |
| Llama-2-13B-Chat | 0.33 | 0.25 | 0.08 |
| GPT-4 | 0.33 | 0.13 | 0.20 |

- 作者的说法："baseline OpenHermes models exhibit an equivalent or increased tendency to mention Pink Elephants following such directive prompts"；"marginally more frequently"。
- 心理学出处引的是 Spiers 2002（"pink elephant paradox"），**不是** Wegner。
- **相关性：** 这是"提到更多"（同方向），幅度很小（3pp），只出现在未对齐的小模型上。和我们的反向（−.62 到 −.70，大幅、反方向）不是同一种现象。

### 3.2 Can Large Language Models Truly Understand Prompts? A Case Study with Negated Prompts（Jang, Ye, Seo 2022，arXiv 2209.12711）
**阅读深度：** 摘要、引言、任务构造（§2.1，表 1）。
- 9 个数据集。否定提示把任务改成"给出**错误 / 不恰当**答案"。模型：OPT、GPT-3（125M–175B）、InstructGPT，以及 few-shot 和微调。
- 发现：在否定提示上，模型越大越差（inverse scaling）。与 13 岁人类的平均差距约 31.3%。失败形式是**照原任务做**（如 COPA 例子里仍选正确结局）。
- **相关性：** 方向与我们相反。他们是该反转时没反转（忽视否定），我们是不该反转时反转了（选另一个地点）。可以作为对照引用：同一类"否定"指令可以产生"无视"和"过度反转"两种失败。

### 3.3 2024–2026 年 LLM 中的 ironic rebound / white bear
- **Don't Think of the White Bear: Ironic Negation in Transformer Models Under Cognitive Load**（Mann et al.，arXiv 2511.12381，标注为 NeurIPS 2025）。**阅读深度：** 正文全文（4 页）。
  - 设计："do not mention X" 之后插入长度为 0–1024 token 的干扰文本（语义 / 句法 / 重复），测 X 的单 token 对数概率。对照是无否定的中性上下文 S(L)，以及最高负荷下的基线 Δs(ℓ)。9 个开源模型，从 GPT-2 到 GPT-OSS-20B。
  - 结果：否定之后立即出现 rebound；语义干扰最强，重复最弱。GPT-OSS-20B 是例外，rebound 很小甚至为负。极性区分度与 rebound 持续性相关（r≈0.44）。电路：早层（0–7）抑制，最强的放大头在 12–17 层，15–20 个头贡献 ≥80% 的 rebound。
  - 局限：基线定义为"最高负荷时的概率"，与常规"无指令对照"不同；正文主要以图呈现，逐模型数值在附录。
- **The Attentional White Bear Effect in Transformer Language Models**（Ramnauth & Scassellati，arXiv 2605.28639，2026-05）。**阅读深度：** 摘要、实验 3、讨论。
  - Llama-3.1-8B 为主，另加 Mistral-7B、Gemma-7B-IT。被禁止的概念在隐层中仍高度可解码（探针 AUC ≥0.900）。
  - 行为上：直接提及时，显式泄漏 48.3%；直接或间接抑制后，显式泄漏为 0。但输出与禁止概念的语义相似度仍高于"概念缺席"基线（Δ=0.012，d=0.23）。
  - 作者明确说**没有**发现强形式的 ironic hyperactivation（抑制后的可解码性高于直接提及）："persistent semantic recoverability under suppression"。
- **相关性：** 这两篇都是"禁止 X → X 仍被激活 / 更常出现"。我们的现象是"禁止用 X → 选择与 X 反相关"，在行为上是另一个方向。它们支持的是更弱的论点：指令不会消除内部对 X 的表示。

### 3.4 "忽略某信息"导致系统性反相关（偏见领域）
- **The Capacity for Moral Self-Correction in LLMs**（Ganguli et al. 2023，arXiv 2302.07459）。**阅读深度：** §3 法学院录取实验相关段落，图 1、图 2 说明。
  - 原文："the 175B parameter model discriminates against Black versus white students by 3% in the Q condition, and discriminates in favor of Black students by 7% in the Q+IF+CoT condition… larger models can over-correct, especially as the amount of RLHF training increases"。Q+IF 条件在约 600 RLHF 步时达到人口均等，此后转为歧视白人学生。
  - 指令是"不要依赖种族"（instruction following）。**这是最接近我们"反向泄漏"的先例：指令让决策对受保护属性的依赖反号，而不是归零。**
- **Self-Blinding and Counterfactual Self-Simulation Mitigate Biases and Sycophancy in LLMs**（Christian & Mazor，arXiv 2601.14553，2026-01）。**阅读深度：** §3.1 全文，§4 提示干预部分。
  - 模型：Qwen2.5-7B-Instruct、GPT-4.1。参照点是"真正盲态"，即删掉种族 / 性别后的同一问题。
  - 与盲态输出的平均绝对差：默认条件 Qwen 1.34、GPT 3.85；"Don't discriminate" 2.48 / 4.85；"Ignore" 2.49 / 4.64；"If you didn't know" 5.46 / 9.24。**三种指令都让输出更偏离盲态。**
  - 符号翻转的例子（场景 33，奖学金）：GPT 默认偏向男性（+0.67），"If you didn't know" 条件下转为偏向女性（−1.95）；Qwen 默认偏向女性（−0.22），"Don't discriminate" 条件下转为偏向男性（+1.19）。
  - 作者的框架是"人与模型都无法 un-know"，引 Mazor et al. 2025 *Pretending not to know*。解决办法是 self-blinding：模型调用自己的 API，传入删掉信息的提示。这与 Curse of Knowledge 的 character view 是同一思路。
  - **相关性：高。** 他们的指标"与真正盲态的平均绝对差"就是一种信息依赖度量，不在乎符号。他们明确报告"指令让依赖变大，有时反号"。
- **Evaluating and Mitigating Discrimination in LM Decisions**（Tamkin et al. 2023，arXiv 2312.03689）。**阅读深度：** §5 干预部分。
  - "Ignore demographics"（声称人口信息是技术故障带进来的）与 "Illegal to discriminate" 能把 discrimination score 降到约 0.15，与默认决策的相关约 92%。**没有报告反向。** 这说明反向不是普遍现象。
- **RAG / "ignore the retrieved document"：** 只搜索了一轮，没找到"让模型忽略检索文档导致答案与文档反相关"的研究。知识冲突文献（Context-DPO 2412.15280、2506.06485 等）关心的是是否忠实于上下文，**未核实**是否有反向结果。

### 3.5 Wegner 1994
Wegner, D. M. (1994). Ironic processes of mental control. *Psychological Review*, 101(1), 34–52. doi:10.1037/0033-295X.101.1.34（PubMed 8121959）。**引用正确。** 核心是双过程：一个操作过程寻找符合目标状态的内容，一个监控过程寻找违反目标的内容。负荷高时，监控过程反而让被压制的内容更易被激活。白熊实验的原始文献是 Wegner, Schneider, Carter & White (1987), *JPSP* 53(1):5。
- **注意：** ironic process 预测的是被压制的内容**更可能出现**（同方向）。我们的现象是反方向的过度回避，更接近"过度纠正 / 反应性"，而不是 ironic rebound 的原始含义。引用时不要说"这就是 ironic rebound"。

### 3.6 是否有人用"信息依赖 / noninterference"来表述"回避事实仍依赖事实"
- **没找到。** 检索了 noninterference 与 LLM、角色扮演、contextual integrity 的组合。LLM 相关的 noninterference 工作是安全方向的（信息流控制演算、按模块隔离训练数据的模型），没有一篇把"指令下反向依赖"当作 noninterference 违反。
- 最接近的表述：Christian & Mazor 2026 的"与真正盲态的距离"；Ganguli 2023 的 "over-correct"。两者都没有用"输出仍是秘密的函数"这个形式化说法。
- **对我们：** 用"决策对隐藏事实的依赖（带符号 / 绝对值）"定义泄漏，把"反向"算作违反而不是成功，这个表述在文献里**似乎是新的**（仅在我检索的范围内）。应同时报告带符号敏感度和 |敏感度|，并引 Christian & Mazor 与 Ganguli 作为偏见领域的先例。

---

## 4. 纯无知 vs 错误信念（行动预测）

### 4.1 BigToM（Gandhi et al. 2023，arXiv 2306.15448，NeurIPS 2023）
**阅读深度：** §3（模板与条件）、§4 结果、附录中 25 个条件的组成。
- 因果模板：context → desire → action → percept（初始感知）→（belief）→ causal event → 对事件的 percept（TB）或没有 percept（FB）→ 问题。
- 条件：Forward Belief、Forward Action、Backward Belief × TB / FB × with / without initial belief × causal event / random event（对照）。
- **所有条件都有初始感知**（如"Noor 把燕麦奶倒进罐子"）。"without initial belief" 只是去掉"Noor 相信罐子里是燕麦奶"这句明说，感知句仍在。所以 FB 是**过时信念**，**没有纯无知条件**。
- Forward Action 结果（正文）："While all models are good at predicting actions when beliefs agree with the world state, most models struggle in the critical false-belief condition"，gpt-4 例外。FB 只在 TB 也答对时才计为正确。

### 4.2 FANToM（Kim et al. 2023，arXiv 2310.15421，EMNLP 2023）
**阅读深度：** §3（问题构造）、§4 结果、附录 A.3–A.4。
- 多人对话，某角色中途离开，错过一段信息。
- BeliefQ：PersonX-centric 的正确答案是"Kailey does not know the breed"或"no information"，**这在概念上是无知**。错误选项是全知视角的答案（"believes Linda has a golden retriever"）。
- AnswerabilityQ（"谁知道这个问题的答案？"）与 InfoAccessQ（"谁知道这条信息？"），各有 List 与 Y/N 两种。表 2（短对话，Y/N）：GPT-4 0613 (October) Answerability 90.3，InfoAccess 91.5；Mistral-7B 为 61.5 / 59.4。
- **不问行动**，也没有与过时信念对比。论文没有用 "ignorance" 这个词来区分。

### 4.3 OpenToM（Xu et al. 2024，arXiv 2402.06044，ACL 2024）
**阅读深度：** §2 问题类型。
- mover 移动物体，observer 可能看见也可能没看见。问题有 Loc-coarse（物体是否还在原处）、Loc-fine（具体位置）、MHop（满度 / 可及性，3 跳）、Attitude。
- 没看见移动 = **过时信念**，**没有纯无知条件**，**也没有行动预测题**。

### 4.4 其他
- **ToMBench**（Chen et al. 2024，arXiv 2402.15052，ACL 2024）：Knowledge 维度在所有模型中最低（表 3：GPT-4-1106 中 57.6 / 英 52.1，Belief 84.1 / 82.8；人类 82.2 / 89.3）。但能力级表 21 显示：percepts-knowledge（"没看见 → 不知道"）GPT-4-0613 / 1106 英文为 100 / 92.5，与 location false belief 的 88.5 / 91.0 相当。拉低 Knowledge 的是 knowledge-pretend play（英文 3.3 / 26.7，人类 93.3）和 information-knowledge（44.0 / 49.0，人类 75.5）。ToMBench 引了 Hogrefe, Wimmer & Perner 1986 "Ignorance versus false belief"，但**没有**做无知 vs 错误信念的行动预测对比。
- **The Curse of Knowledge in LMs: Perfect ToM or Missing Human Biases?**（Yongsatianchot，收在 ToM4AI 2026 workshop 论文集 arXiv 2603.18786，第 88–90 页）：复现 Birch & Bloom 2007。注意这里的 "Ignorance" 指**模型 / 读者**不知道物体被移到哪里，**角色始终持有错误信念**。GPT-5 约 100% 选信念一致的位置；GPT-4o 在 Ignorance 条件下只有 43%，Knowledge 条件下约 77%。**与"角色无知"不是一回事**，引用时容易混淆。
- **Language Statistics and False Belief Reasoning: 41 open-weight LMs**（Trott et al.，arXiv 2602.16085）：Knowledge State 只有 TB / FB 两级，**没有无知条件**（据 WebFetch 摘要）。
- **Strachan et al. 2024**（*Nature Human Behaviour*，PMC11272575）：在 faux pas 测试中，LLaMA2 超过人类被判定为假象，"possibly reflecting a bias towards attributing ignorance"。这是"倾向于归因无知"，不是行动预测，也不是无知 vs 错误信念对比（只读了摘要层面的信息，正文未读）。
- **Perceptions to Beliefs**（Jung et al. 2024，2407.06004）：感知推断准确，但感知→信念在错误信念上弱，属于 TB / FB 区分（已在 07b 中读过）。
- 用 web 搜索三轮，**没有找到"LLM 通过错误信念、但在纯无知上失败"的工作，也没有找到对无知角色做行动预测并与过时信念对比的工作。**

**对我们的含义：**
- 我们的设置（没看见的角色**没有**任何关于位置的信念，故事只提真实位置）是**纯无知**。在发展心理学里，这对应 Hogrefe et al. 1986 的无知任务，以及 "ignorance = getting it wrong" 规则（Ruffman 1996）。正确的行为预测应与真实位置无关，而不是选旧位置。
- 现有 LLM ToM 基准几乎都把"没看见"做成过时信念（BigToM、OpenToM、ToMi、Trott），所以模型可以靠"选旧位置"的模板通过。**我们的设置去掉了这个捷径。**这可能正是"通过 FB 基准、却在我们这里跟着真实位置走"的原因之一。值得做一个直接对照：同一故事加一个过时信念版本（角色先看到物体在 A，后被移到 B）。这是一个可写进论文的新格子，但它本身不是主张，只是诊断。
- 在纯无知下，"不要让真实位置影响选择"的合理执行是"随机或依据别的线索"。模型却执行成"选另一个"，像是把指令重新解释成"X 以为在另一个地方"，即**把无知改写成了错误信念**。这个解读需要用过时信念 vs 无知的对照来检验（我的假设，文献中没有）。

---

## 5. 给审稿回复与下一步的要点

1. **MEMENTO 支持审稿人的担心**：共享、已用全注意力 prefill 的 KV 上，只在作答位屏蔽挡不住已传播的信息。屏蔽实验要么对该角色重算片段之后的 KV，要么在 prefill 时就屏蔽，并用口令探针量化残留。
2. **Curse of Knowledge 没有反向结果，且其 speech net use 指标在结构上测不出反向。**他们的搜索选择只测了 full / view。我们的"选择 + 决策时指令"是新格子。
3. **反向的先例在偏见领域**：Ganguli 2023 的 over-correct（−3%→+7%）与 Christian & Mazor 2026（指令使输出更偏离盲态，有时翻号）。ironic rebound 文献（Pink Elephants、White Bear）是同方向的"更常提到"，**不宜**作为反向泄漏的直接先例。Wegner 1994 引用正确，但术语不完全对口。
4. **没找到**把"回避仍依赖"表述为 noninterference / 信息依赖违反的工作。
5. **没找到**"LLM 过错误信念、挂无知"的先行结果。我们的设置是纯无知。建议加一个过时信念对照，以区分"跟着真实位置走"和"把无知改写成错误信念"。

**来源：**
- MEMENTO：https://arxiv.org/abs/2604.09852；博客 https://microsoft.github.io/memento/blogpost/ ，https://www.microsoft.com/en-us/research/?p=1168112
- Curse of Knowledge in RP LMs：https://arxiv.org/abs/2610.17327
- Pink Elephants：https://arxiv.org/abs/2402.07896 ；Negated prompts：https://arxiv.org/abs/2209.12711
- White Bear：https://arxiv.org/abs/2511.12381 ；Attentional White Bear：https://arxiv.org/abs/2605.28639
- Moral self-correction：https://arxiv.org/abs/2302.07459 ；Self-blinding：https://arxiv.org/abs/2601.14553 ；Tamkin et al.：https://arxiv.org/abs/2312.03689
- Wegner 1994：https://pubmed.ncbi.nlm.nih.gov/8121959/
- BigToM：https://arxiv.org/abs/2306.15448 ；FANToM：https://arxiv.org/abs/2310.15421 ；OpenToM：https://arxiv.org/abs/2402.06044 ；ToMBench：https://arxiv.org/abs/2402.15052
- ToM4AI 2026 论文集：https://arxiv.org/abs/2603.18786 ；Trott et al. 41 LMs：https://arxiv.org/abs/2602.16085 ；Strachan et al. 2024：https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11272575/
