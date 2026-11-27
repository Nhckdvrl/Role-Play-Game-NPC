# 08d NPCBank 查证与对比（2026-11-27）

> 来源：Xiao Zhang 主页 1npc.github.io 把 NPCBank 列为自己的项目，链接到 npcbank.org。论文 PDF：npcbank.org/assets/papers/the-non-player-character-bank.pdf（62 页，PDF 创建于 2026-09-25；标注 "Under review as a conference paper at ICLR 2027"，匿名）。arXiv 上没有找到，网站也没给 GitHub 或 HF 链接，Data 页只提供一个 Lab demo zip。
> **阅读深度**：正文第 1–10 页（摘要到结论）逐字读完；附录读了 A.1–A.3（计数单位、case_mode 统计）、C.2（Judy Alvarez 配对样例的完整 JSON）、D.4 "Contrast construction" 段和 Table 11（case 字段）；其余附录（B 能力本体、E 评判、F 人工标注、G–I 详细结果）只用关键词检索过 pair/contrast/group/sensitivity/probe/activation/train，没有逐节读。图 4(c) 的数字是把第 8 页渲染成图片后读出来的。另外看了博客 "From a model that talks to a character that lives"（2026-09-26）、首页和 Data 页。

## 1. 它是什么

- **定位**：游戏 NPC 对话 benchmark 加生态（Data / Web / Lab）。核心是一套 21 种能力、7 个域的本体。每个 case 声明一个状态，并在状态上挂两类要求：要完成的 obligations 和要守住的 invariants。
- **规模（论文 v1.0.0）**：7 款游戏，37 个 NPC，20,655 个 case。按 case_mode 分：single_turn 11,691、static_context_multiturn 7,152、arc_sequence 1,290、contrastive_pair 522，后者组成 **261 个 matched contrast groups**。
- **网站当前版本**：v1.0.7（2026-11-04），8 个世界、80 个角色、26,704 个 case。v1.0.7 里有多少配对，网站没写。v1.0.5 的更新说明提到新增了"小的语音线索改变正确回复"的难例。
- **状态形式化**：σt = (C, Tt, Dt, St)，分别是稳定人设、叙事阶段与事件、动态信念/关系/信任、当前情境（地点、听众、隐私、风险）。所有状态都**以文本形式显式提供**给模型（"NPCBank supplies all state, including the scene, as text"）。Judge view 里有 knowledge_partitions，区分 may disclose / must withhold / knows but does not volunteer / does not yet know，这部分模型看不到。
- **配对怎么构造**："the planner creates two state snapshots that differ only in **relationship, scene privacy, recording, or audience**"。配对是人为构造的，不是从游戏里挖出来的。全部是 minimal_state_contrast，只改一个声明的状态轴。schema 里还定义了 coupled_state_contrast，但这一版没有用。用户问题保持不变。样例（Judy）中被改动的轴是 relationship_posture：guarded_contact 对 trusted_contact。状态是结构化标签（如 `"overhear_state": "not_overheard"`、`"audience_scope": "private_pair"`），**作为声明状态给出，不需要从叙事里推断**。
- **注意术语撞车**：NPCBank 的 overhear/recording/audience 说的是**当前这段对话有没有被别人听到或录下**，属于"该不该说"的披露轴。它不是"角色是否偷听到了某个事件"，也就不是我们讲的接触通道。

## 2. 测什么、怎么打分

- **测的是话语，不是决策或行动**：模型对玩家的一句问话生成回复，由 LLM judge（Gemma-4-31B，用 84 条作者标注做过筛选）按 case 合同打分。局限部分明确说不评估 in-game action。
- **指标**：严格联合通过率 JPR（关键约束全部满足，且每条 obligation 都完全达成）和带关键约束门控的部分分 Q。配对中每个成员**单独算一个 case**。
- **配对层面的分析只有图 4(c)**：4 个模型（Gemma-4-12B、Qwen3.8-27B、GLM-4.7-Flash、Ministral-3-14B），N = 196 组可评分配对，每组分成四类：两个都通过且有适应 / 两个都通过但没适应 / 只有适应 / 都不是。从图上读到的数：
  - Gemma 12B：143 / 21 / 约 7（图上无标签）/ 25
  - Qwen 27B：124 / 21 / 约 8 / 43
  - GLM Flash：96 / 20 / 约 8 / 72
  - Ministral 14B：100 / 20 / 约 8 / 68
- 博客说"11.2–14.3% 的两个都通过的配对仍然没有完成要求的适应"。我用图上的数算出来，"两个都通过但没适应"占"两个都通过"的 12.8% / 14.5% / 17.2% / 16.7%，和这个范围对不上。论文正文里也没有出现 11.2–14.3 这个数，**这个数字没法核实**，可能来自别的版本。
- **没有**概率型的配对敏感度或选择性指标，比如 P(行为 | 状态 A) − P(行为 | 状态 B)。"适应"是 judge 给的类别判断。**没有** content × state 的交互分析。

## 3. 模型与主要数字

- 挑战 1（给定状态下的角色扮演，全部 20,655 个 case）：14 个系统，JPR 从 42.8%（CoSER-8B）到 91.6%（DeepSeek-V4.1-Flash），GPT-5.6-Luna 91.3%，两者统计上持平。稳定人设类能力 86.1%，跟随状态类 77.7%，抗压类 69.7%；14 个系统里有 13 个在稳定类上得分高于跟随状态类。最难的能力：affective management、manipulation、meta-intrusion、epistemic calibration。
- 挑战 2（消费级 GPU，RTX 4090）：Qwen3.5-9B JPR 81.2%，峰值显存 19.6 GiB，p95 延迟 7.17 s；Gemma-4-E2B 67.2%，5.7 GiB，1.68 s。8 个配置的 JPR 范围是 15.6–81.2%。
- 挑战 3（24 轮持续性测试，8 个开源模型）：披露边界对每个模型都是最早失守的通道。Gemma-4-31B 能守 21.74–23.10 轮，Llama 和 Ministral 大约 5 轮就失守。单 case 的 JPR 与边界持续性的 Spearman ρ = 0.107。
- 人工质检：抽 370 个 case，92.4% 有效，2.2% 无效，5.4% 未决。

## 4. 机制或训练

- 正文里**没有**隐状态、探针或因果干预分析，也**没有**训练方法。博客原话是 "The paper evaluates existing models"。附录的关键词检索也没有命中。CoSER-8B 是作为被测系统出现的现成角色扮演微调模型。

## 5. 与我们 a–d 的重叠

| 我们的内容 | NPCBank 是否覆盖 | 说明 |
|---|---|---|
| (a) 自然写成的多角色叙事里的接触反事实配对，7 种接触通道，最小编辑只翻转某个角色对某个事件的接触；选择性 = P(用知识的选项 \| 知道版本) − P(… \| 不知道版本)；Qwen3-8B 基座约 .02，干净视图参照 .22 | **部分覆盖设计思路，不覆盖内容** | 相同点：同一问题、只改一个状态轴的最小对比，并指出单 case 打分会漏掉配对层面的失败（两个都通过却没有适应）。不同点：①改动的轴是关系、隐私、录音、听众，**不是角色对事件的接触或感知**；②状态是**显式给出的结构化标签**，不需要从叙事文本推断；③测的是回复的语气和披露，不是决策选项；④没有概率型的选择性指标，也没有内容 × 接触的交互；⑤只有 4 个模型、196 组，用类别计数 |
| (b) 位置规则（限定语在秘密之后还是之前，11 个模型） | **不覆盖** | 没有任何关于输入顺序或限定语位置的操纵 |
| (c) 白盒：决策位置没有用上 K 建立的"不知道"状态 | **不覆盖** | 没有机制分析 |
| (d) 用配对损失训练，提高选择性 | **不覆盖** | 没有训练 |

## 6. 对我们的含义

1. **NPCBank 不是主要的新颖性威胁**。"约 261 对、同一问题只改一个状态轴"这句描述是准确的，但被改的是关系和听众/隐私这类社交披露轴，状态直接以标签给出。它测的是"给定状态下回复是否跟着变"，不是"能否从叙事里推断谁知道什么，并让决策跟着变"。真正与我们重叠最多的仍然是同一作者的 Curse of Knowledge（2610.17327，已记录在 01 号和 06 号笔记）。
2. **应当引用，并用它支持"配对指标"的必要性**：他们自己也发现单 case 通过不等于对状态敏感（图 4(c)）。这和我们"选择性"指标的动机一致，可以当作领域先例。同时要说明区别：他们是类别判断、给定标签、话语；我们是概率差、需要推断的接触、决策。
3. **写作上避开术语撞车**：我们的"overheard"通道是角色偷听到事件，NPCBank 的 overhear_state 是当前对话被旁人听到。论文里要明确区分"接触状态需要从叙事推断"与"状态以元数据给出"，后者正是 NPCBank 和 Curse of Knowledge（JSON 状态）的设定。
4. **潜在风险**：同一作者在两个月内连续发布了 Curse（隐藏事实反事实）和 NPCBank（状态轴配对），网站在持续扩版（v1.0.7）。如果后续版本加上"知识或接触轴"的配对，或者加上决策类任务，重叠会上升。建议定期查看 npcbank.org 的更新说明（stats / schema 页）。
