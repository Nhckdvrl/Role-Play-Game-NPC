# 第十二轮外部评审（Claude Fable 3/6，GPT 4/6）的处理方案

> **原则**（用户 2026-12-05）：
> - 不在正文里逐条防御审稿意见，而是妥善处理和管理；
> - 守住论文的尺度：不收缩、不防御，也不盲目扩张，不去证明更大的问题；
> - 最终目标是一篇内容组织好、novelty 足够的好叙事。
>
> **算力**：所有节点可用，同时最多 8 张空卡。

## 1. 两份评审的共同判断

| 维度 | 共同点 | 分歧 |
|---|---|---|
| 最有价值的结果 | "双向失败"：只测一个方向会把训练误判为成功（GPT 认为是全篇最重要的结果，Fable 列为优点 3） | Fable 认为现象本身已有先行工作，重要性给 2；GPT 认为足以改变评测方式，给 3 |
| 设计 | 访问孪生干净；先验信念构造最有说服力 | — |
| 主要短板 | ①外部效度：二选一读出与训练目标相同，没有生成式检查；②"修复"表述偏满；③图未完成、正文超页 | Fable 还要求种子、外部基线、闭源模型、思考模式 |
| 可加强处 | GPT：同一故事上能否两个方向同时答对；Fable：只训行动组的信念题准确率反而高于只训信念组，这条强证据没用上 | — |

**判断**：两份评审都把论文看成"一个已知现象 + 一个训练配方"。真正的新意，即视角选择、双向失败、选择由提示框架决定，没有被正文组织成主线。所以要做的是重组叙事，而不是加防御。

## 2. 叙事方案

**一句话**：角色扮演模型不是依据问题来选择视角，而是依据提示的框架。底座模型默认用世界状态；只训角色行为的微调把默认值挪到角色一侧，并把它挂在框架线索上（人称、包装、角色名出现的位置）；只有在同一框架内对照需要不同视角的问题，才能让问题本身决定视角。

**贡献重排（引言 findings）**：

1. **度量**：访问孪生（文本固定，只改角色能否看到）衡量视角的使用；选择正确率（同一故事上行动题从角色出发、世界题从世界出发，两者都答对）衡量视角的选择。
2. **默认状态**：底座模型从世界状态做决定。未见事件的影响与已见事件相同；未见内容在问题处被读取（屏蔽问题与作答位置即等于删除）。
3. **训练移动默认值，而不是教会选择**：
   - 只训一类问题后，行动正确率从 .47 / .55 涨到 .80–.95；
   - 但选择正确率停在底座水平（.39–.60 / .40–.77），因为世界题被拖走，或第一人称下仍用世界；
   - 失败方向取决于框架线索。
4. **对照教会选择**：同一包装内对照三类问题后，选择正确率达到 .83–.87 / .93（不计 JSON 第一人称为 .89–.94 / .97）。加上自然叙事金标准后，迁移到 KNP 与 MV。剩下的一条线索是角色名出现的位置。

**这样组织的好处**：

- 第 3 节（默认状态）与第 4 节（训练）由同一个概念连起来。
- "双向失败"从一个观察变成主结论，并有一个单一指标支撑。
- JSON 残余不再是孤立的缺陷，而是"框架线索决定视角"这一主线在细粒度上的又一例证。
- 第 3 节的屏蔽结果（问题处读取）、第 4 节的触发条件（指令 + 第二人称问句）、激活复制（问题与选项位置）、身份位置效应（紧挨问题），可以作为同一条线索的不同侧面，在讨论中一段话串起来。只用行为层面的措辞，不声称机制。

## 3. 逐条处理

### 3.1 改叙事或措辞（正文）

| 意见 | 来源 | 处理 |
|---|---|---|
| 双向失败应是主结论 | GPT | 按第 2 节重组摘要、引言、第 4 节；新增"选择正确率"作为第 4 节的主指标，图 3 加一个面板 |
| 同一故事上能否两个方向都答对 | GPT Q2 | 已算（零成本，`results/diag7_joint_tb_2026-12-05.txt`），即上面的选择正确率 |
| 真信念单元排除"选非最终位置"的捷径 | Fable W3 | 已算：所有训练组 .94–.97。正文一句，附录给表 |
| 只训行动组的信念题准确率高于只训信念组 | Fable 优点 5 | 写进 4.2，作为"行动监督迁移更远"的第二条证据（Qwen .69–.87 vs .62–.70；Gemma .95 vs .75） |
| 3.1 标题"访问不约束决策"过于绝对（Gemma 底座第三人称 .72） | Fable W2 | 标题改为直接陈述所测量的内容："Unseen events move decisions as much as seen ones"；第 4 节已报告底座在留出包装上的正确率 |
| "removes both failures"过满 | Fable W3，GPT | 摘要改为"在留出格式上"；不加额外限定句 |
| KNP 降幅与三类对照并列，归因不清 | GPT 二.1 | 摘要改为"对照训练加自然叙事金标准"，与 4.5 的结论一致 |
| "answer position"措辞超出干预范围 | GPT 二.2，Fable W5 | 统一为"question and answer positions"；"在读出处进入"改为"在问题处被读取" |
| 引言说训练研究只报训练格式准确率，对 ExploreToM 不准确 | GPT 三 | 改为：已有训练工作检验对新故事和基准的迁移，但没有检验学到的行为是否只在需要时使用 |
| 预注册在摘要中分量过重 | Fable W7 | 摘要中缩成半句 |
| "九项主张"与表 1 的 11 行 | Fable | 表注：M2 含三部分 |

### 3.2 只在附录里处理（核对后的事实）

| 意见 | 核对结果 | 处理 |
|---|---|---|
| d_view 应恒为 0 | 两个内容版本里，角色看到的另一事件的语序（词汇构造）或开场摆放（先验信念构造）也随之变化；删去未见事件后，留下的是这一与问题无关的差异。语义规则构造没有这种耦合，所以 d_view = 0 | 附录 B 加一句；正文定义处加半句 |
| 表 4 与表 6 的 Qwen 数字不同 | C4 是单独的 HF 前向（显式注意力掩码），C1 是 vLLM 打分，项目覆盖相同 | 附录 C 表注一句 |
| 底座无知偏离 .30 vs 表 .29 | 舍入：.295 | 正文用 .29 |
| 信念增益 .47–.50 vs 表算出 .46–.49 | 正文用的是配对差值（未舍入） | 不改 |
| F.7 合理使用 .54 vs 表 8 的 .19 | 两处定义不同：前者是 P（看到的版本），后者是差值 | 附录 F 改为同一定义的写法 |
| KNP-test 是否始终留出 | 现象阶段（11-13 起）的底座实验用过全部 494 个故事；方法阶段（11-27 起）才划分 dev / test，KNP-test 从未用于方法选择 | 正文改为"从未用于方法开发"；时间线写进附录 B |
| 附录 H 的内部路径、旧项目 | — | 删去路径与日期；旧项目压缩成一句（保留"人工盲标"的结论，支撑引言中关于评委的说法） |
| C2 的认知说明直接给出答案位置 | 开发集已有证据：反事实信念需要经由规则推导才能落到行动上，模型能执行（Gemma、Mistral、HER、Qwen3.5 约 .8–.98），不是抄答案 | 附录 F 加一段，正文不加防御 |

### 3.3 本轮的小实验（只做直接服务主线的）

| 实验 | 回答的问题 | 规模 | 状态 |
|---|---|---|---|
| 自由生成检查：去掉选项，模型直接写地点，字符串匹配判对错，不用评委 | 选择正确率是否只是二选一读出的产物（训练目标 = 评测读出） | 留出包装的全部假信念样例（1,400 个，5,600 条提示）；Qwen 底座 / 只训行动 / 多格式 / final ×2，Gemma 底座 / 只训行动 / 只训信念 / final | 试跑中（fvcrc13） |
| Qwen3-8B 开启思考 | 推理能否让底座自己选对视角 | 同一提示集，只做一个模型 | 试跑中 |
| C3 词汇对照：旁观者"曾在某处落下一只手套"（提到同一地点，不涉及信念） | 他人信念被当作世界证据，还是单纯的词汇启动 | Freeze 1 冻结的同一批测试故事；5 个底座模型 | 运行中（fvcrc10、fvcrc12） |

都标为冻结后的探索性分析，不改变任何预注册结论。

### 3.4 不处理（及理由）

| 意见 | 理由 |
|---|---|
| Gemma 补到 3 个种子、含种子方差的区间 | Gemma 的效应量远大于 Qwen 的种子间差异（M1 .62，选择正确率 .93）；Qwen 的种子范围已在附录 D 全部列出。补种子不改变叙事 |
| 闭源 / 更大模型 | 超出尺度。局限中写一句：Zhang (2026) 报告多数闭源模型泄漏较少，本文只测 ≤ 32B 的开源模型 |
| 角色扮演质量、通用能力评测 | 超出尺度；局限中保留"未测" |
| 外部基线（CoT、SimToM 式两步、系统指令） | 开发集已有：指令与限定语无稳健作用；思考模式不修泄漏；删除（SimToM 的做法）就是干净视图，本文已作为参照。附录 F 汇总一段。思考模式另有上面的小检查 |
| 事件引擎轨迹上的依赖比值 | 轨迹没有内容孪生，不能直接算；选择正确率已覆盖同一问题 |
| MV 人工标注抽样 | 用户无法人工标注；MV 已由两个不同厂商的模型盲审，并有 KNP（人工核验的外部基准）作独立验证 |

## 4. 篇幅与图

- 叙事重组本身会把正文压短：数字密集的句子移到附录，第 3 节压缩。目标是正文接近 8 页；最终压到 8 页放在精修图之后（与用户此前的安排一致）。
- 图：
  - 图 2c 图例补全；
  - 图 3 改为两个面板：(a) 行动 vs 世界散点，(b) 各组的选择正确率；
  - 图注里的 TODO 去掉，留作源文件注释。
- 图 1 的正式绘制留到精修阶段。

## 5. 执行记录（2026-12-05）

### 5.1 新分析与实验的结果

- **选择正确率与真信念单元**（零成本，`results/diag7_joint_tb_2026-12-05.txt`，`src/analyze_diag7_joint.py`）：
  - 选择正确率（同一故事上行动题与世界题都答对，按模型偏好的选项计）：底座 .42 / .50；只训行动各组 .39–.59 / .40–.48；只训信念 .49–.66 / .77；对照训练 .87、.83 / .93。
  - 按概率计的口径（两题各采样一次、都对的概率）排序相同：对照训练 .72–.84，单任务各组 .37–.67，底座 .40–.49。
  - 真信念单元：所有训练组的三类问题都在 .94–.97，排除了“选物品离开的位置”这种捷径。
- **C3 词汇对照**（`src/analyze_c3ctrl.py`，Freeze 1 冻结的同一批测试故事，冻结后的探索性分析）：
  - 重新打分得到的信念注释效应与 Freeze 1 完全一致（Qwen .19，Gemma .41，Llama .07）；
  - 只提同一地点、不涉及信念的注释（“旁观者曾把一只手套落在那里”）几乎不动：−.00 / .06 / .04。
  - Mistral .10 / .00，HER .34 / .03（信念注释 / 只提地点）。结论：旁观者效应来自信念，不是词汇启动。
- **自由作答**（`src/build_freeform.py`、`gen_freeform.py`、`score_freeform.py`，留出格式的全部 1,400 个假信念样例，贪心解码，按说出的地点判对错，`results/freeform_2026-12-05.txt`）：选择正确率 Qwen 底座 .18，只训行动 .50（三种子均值），多格式只训行动 .42，行动加自然叙事 .38，只训信念 .60，对照训练 .73 / .78；Gemma 依次为 .29、.44、.50、.55、.71、.85。对照训练在两个家族都最好。
- **开启思考**（Qwen3-8B 底座，4,096 token 预算，99/5,600 条截断）：选择正确率 .31；第三人称 .55，第一人称 .07。扮演角色时推理也救不回选择。
- **按格式拆分的选择正确率**（`results/selection_by_format_2026-12-05.txt`）：单任务组在第三人称格式约 .85–.95，第一人称约 .05–.4；对照训练两边都约 .9（JSON 第一人称除外）。

### 5.2 叙事与版面的决定

- **标题**：Learning to Act Is Not Learning When: Perspective Selection in Role-Playing Language Models。
- **正文 8 页**：数字移到图表与附录，正文只保留描述性数字；新增主结果表（表 1）和讨论一节（视角在读问题的位置决定；对评测与训练的含义）。
- **每张图只讲一件事**：
  - 图 1（第 2 页顶部，TikZ）：同一故事、三个问题、三类模型；底部是选择正确率。
  - 图 2（流程，TikZ）：度量 → 训练配比 → 留出格式上的测试。
  - 图 3：底座的依赖哑铃图（看到 vs 没看到，干净视图作参照）；屏蔽恢复先验信念。
  - 图 4（核心）：从底座出发的箭头（行动 vs 世界）；选择正确率点图（种子小点，自由作答用空心点）。
  - 图 5：KNP 按家族分面的箭头图；角色名位置的哑铃图。
- **配色**：用 dataviz 校验脚本检查全对比。底座为暖灰；只训行动与角色视角共用赭红 #C0582D；只训信念为绿 #4E9A6B；对照训练为蓝 #2B5FA8；世界视角为石板灰蓝。字体为 Nimbus Roman，与正文一致。
- **参考的 ICML 论文**：Emergent Misalignment（2025 oral，图 1 讲清整个现象，图注首句加粗写结论，结果用带误差棒的点图）；Debate（2024 best paper，第 1 页即放核心结果）；Physics of LM 3.1（2024）；CollabLLM（2025）。

### 5.3 篇幅与平衡（用户 12-05 的几条要求）

- 正文写满 8 页，第 9 页起为 AI 使用声明、影响声明与参考文献（ICML 要求这两段声明位于参考文献之前）。
- 图表平衡：正文 6 张图（概念、流程、底座结果、训练主结果、按格式热图、迁移与残余）和 3 张表（注释、行动 vs 信念监督、留出格式主结果）。浮动体约占正文的四分之一，与 Emergent Misalignment、Debate、CollabLLM 相当；定性示例移到附录。
- 局限改为“Scope and future work”：说明设计理由和延伸方向，不主动罗列弱点；细节留在附录。

## 6. Final acceptance check (2026-12-05, against every item of the /goal)

**Story spine (one sentence per section, checked against abstract → introduction → conclusion)**
- §1: a role-play model has to choose, question by question, whether to answer from the character's view B_x or from the world W. Existing role-play evaluations test only one direction.
- §2: two measurements. Access twins hold the text fixed and vary only access. Selection accuracy has to be right in both directions at once.
- §3: base models decide from W. Unseen events count about as much as seen ones (six models, three constructions), and the unseen event enters through the question (masking).
- §4: training on actions moves the default to B_x and ties it to framing (failures in both directions). Contrasting questions within the same formats teaches the choice. The cue that remains is where the character is named.
- §5–8: the choice is made where the question is read. Evaluation should test both directions; training should vary the question with the formats held fixed.
- Abstract, introduction contribution list and conclusion are consistent with this spine. "Nearly doubles" matches 0.42/0.50 → 0.84/0.93.

**Novelty positioning (what each closest line of work lacks)**
- CHARM / curse-of-knowledge benchmarks: test only whether the character leaks information (one direction).
- SimpleToM: gap between explicit and applied ToM, but no world/narrator direction.
- SimToM / perception-to-belief: delete or filter unseen content before reading. The access-twin text is held fixed, so filtering does not apply.
- ExploreToM: belief-tracking training. Tests transfer, not the choice between B_x and W.
- Lookbacks: belief retrieval at the query. Our masking result is consistent with it.
- Novelty: (i) the problem defined as a two-sided choice; (ii) the access-twin + selection-accuracy measurements; (iii) "learning to act ≠ learning when", with failures in both directions; (iv) the contrastive-mixture fix, pre-registered.

**Evidence for each item**
- Experiments: every table regenerates byte-identical from results/ and every statistical figure pixel-identical. The free-form results cover 15 checkpoints plus the thinking run; C3 control covers 5 models. No jobs on any node.
- Numbers in the main text: about 10 descriptive numbers in prose (dataset sizes, 95%, 2,000 resamples, 40%/62%, training budget); all results are in figures and tables.
- Statistical definitions: clean view = floor for a model acting from B_x; selection uses the higher-probability option on false-belief cases; MV selectivity is named separately from controlled-story selectivity; the KNP drop is relative to the base model. Intervals: percentile bootstrap, 2,000 resamples, unit stated per data set.
- Palette (dataviz validator, light surface, all pairs): terracotta #C0582D / teal-green #3E9C7A / blue #2B5FA8 pass all checks, with deutan ΔE 9.3. Base = recessive gray #B3AEA9 with a #7D7873 outline and a direct label (normal-vision ΔE ≥ 16.4 against every hue). Gold darkened to #AD8828 (contrast ≥ 3:1).
- Chart types: dumbbell + masking arrows (Fig 3), action×world vector plane + seed dot plot (Fig 4), sequential single-hue heatmap (Fig 5), leakage×legitimate-use vectors + before/after arrows (Fig 6). No bar charts of means and no dual axes.
- Language: in 5,346 words of main text, the following each occur 0 times: Notably, Moreover, Furthermore, Crucially, Importantly, delve, leverage, robust, significant, em-dash. Prose semicolons reduced to about 3. Prior-work claims are scoped to role-play. Sentences that volunteered weaknesses were removed.
- Format: ICML 2027 template; main text fills pages 1–8 exactly; page 9 starts with AI Use Statement, Impact Statement and References; no undefined references.

### 6b. Supplementary evidence (second acceptance pass)
- **Independent first-impression review** (a separate model read the PDF in the role of an ICML AC; clarity 4/5, novelty 3/5).
  - Main risk: the claim "prior work asks only one question" is open to attack via the reality questions in ToMi-type benchmarks.
  - Fix: the introduction and related work now state the gap explicitly. Belief-tracking benchmarks ask reality questions of an observer outside the story; a role-play model has to step out of the character it is playing.
  - The review said "nearly doubles" was inconsistent with Table 3. That was a misreading: Table 3 has 0.42→0.84 and 0.50→0.93, so the wording stays.
  - It suggested changing the title. That is a decision for the user, so it is left as is.
- **Number audit:**
  - KNP 40%/62% = M3 rel for the task-contrasted arms (results/freeze2_test_2026-11-29.txt). The action+natural arms reach 44%/92%, so the main text now says "at least".
  - "above 0.9" = true-belief accuracy of the task-contrasted arms (diag7: 0.939–0.969).
  - "a tenth to a quarter" = C5 10–26%.
  - 60/42/512/494 and 6,000/750 match the data and training appendices.
  - "On MV, the trained models exceed what the base models reach with the unseen content removed" = M4 0.26–0.55 vs. clean-view references 0.20/0.27.
- **Chart-type redesign history:**
  - The previous draft (d08ab26) used make_figs.py with 4 bar charts and 1 hlines plot.
  - The current draft replaces them with a dumbbell plot, an action×world vector plane, seed dot plots, a single-hue heatmap and before/after arrows. Commits: 5f4c20d (types), e6fef43 (palette).
- **Fig 2:** the dependence formula now uses $a_0$, matching §2; the masking and selection-accuracy labels no longer overflow the panel border.

### 6c. Third pass
- **Pre-registered verdicts:**
  - results/freeze1_test_2026-11-29.txt: C1–C5, PASS=5, FAIL=0.
  - results/freeze2_test_2026-11-29.txt: M1–M4 sub-tests, PASS=17, FAIL=0.
- **Line-by-line pass through the main text (§3–§4):**
  - "the place of the first placement" → "the place the character last saw" (consistent with the Fig 3 terminology).
  - "A statement about someone's mind thus enters the decision…" → "The model treats a statement about someone's mind the way it treats the unseen event…".
  - In §4, "decision" (the character's action) was overloaded with the perspective choice, so the opening now uses "this choice" for the latter.
- **Title:** kept as "Learning to Act Is Not Learning When: Perspective Selection in Role-Playing Language Models" (recommended option; four alternatives offered to the user). §5–§6 read sentence by sentence: "point to the same place" → "point the same way"; the long sentence in "Why acting transfers further" split in two; the related-work wording on reality questions fixed.
- **Fig 5 redesign (this pass):**
  - The single-hue heatmap (arm × format × person; the reader had to compare shades across two panels) became a per-arm dumbbell plot. Open markers = asked about the character, filled = addressed as the character, averaged over formats; small dots are single formats, and the JSON outlier is labelled directly.
  - The figure's only message (the choice breaks once the model plays the character, except in the task-contrasted arm) can now be read off the line length.
  - Same data file (results/selection_by_format_2026-12-05.txt). Qwen task-contrasted is averaged over its two seeds. Height tuned so pages 1–8 remain exactly full.
