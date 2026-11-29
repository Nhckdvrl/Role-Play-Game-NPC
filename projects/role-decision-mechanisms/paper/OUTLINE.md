# 论文写作准备：主张—证据矩阵、术语、图表（第一部分）

> **目标**：ICML 2027（摘要 2027-01-14 AoE，全文 2027-01-22 AoE），正文 8 页，Contribution Type 倾向 General。
>
> **写作顺序**：
> 1. 写作指南（[WRITING_GUIDE.md](WRITING_GUIDE.md)，参照优秀 ICML / ICLR 论文）；
> 2. 本文件：主张—证据矩阵、术语、图表；
> 3. 章节级提纲（参照写作指南后补入本文件第 4 节）；
> 4. 初稿；
> 5. 严格的内部审读。
>
> 正文用英文。本文件中的英文术语就是正文要用的词，定义一次后全文一致。

## 1. 中心问题与一句话

- **中心问题**：当上下文同时包含世界状态 W 与角色 x 的认知状态 B_x 时，角色扮演模型能否依据当前任务选择正确的信息来源？
- **任务所要求的来源**：S*(q) = B_x（角色行动、角色信念），W（世界事实）。三类任务，两种信息来源。
- **一句话（草稿）**：Role-playing models decide from the world state rather than from the character's epistemic state; fine-tuning them to act on the character's beliefs does not teach them when to do so, and failures go in both directions until the training data contrasts questions that require different perspectives.

## 2. 主张—证据矩阵

### 2.1 支柱 A：默认行为选错了信息来源（Freeze 1，6 个模型，预注册留出测试）

| 编号 | 主张（正文措辞方向） | 数据 | 统计量 | 结果 | 等级 |
|---|---|---|---|---|---|
| C1 | 访问不约束决策：角色看不到的内容与看得到的内容同等驱动行动 | 受控集 test1：词汇平衡、先验信念、语义规则三种构造，30 个故事族 | 依赖（TV）：看不到 / 看得到；看不到 − 干净视图 | 依赖比 .81–1.02；每种构造至少 3/4 家族达标（Llama 在两种构造上不达标） | T |
| C2 | 认知状态描述比访问描述更能约束决策 | 认知移植 test1 | 依赖下降之差 | .35–.49（3/4 家族；Llama .07） | T |
| C3 | 他人的心理状态在行动中被当作世界证据 | 旁观者对照 test1 | 旧信念比例的下降；"找" vs "答" | 下降 .10–.41（3/4）；行动中大于口头报告（4/4）；Qwen3.5 例外（.02） | T |
| C4 | 作答位置的读取是充分的控制点 | 受控集 test1（白盒） | 屏蔽 vs 删除 | Qwen、Gemma 与删除相差 ≤ .01，恢复旧信念 | T |
| C5 | 自然叙事中访问选择性极低 | MV test（80 个故事，291 个翻转） | 选择性 / 干净视图参考 | 10–26% | T |

**补充证据（开发数据）**：
- 位置规律：说明出现在信息之后才进入决策，判断不论位置都用（KNP 11 个模型 65/66 组，SimpleToM 36/36）[D+]；
- 自由生成与二选一的泄漏一致（E10，盲审 2,673 条）[D+]；
- 自然叙事中判断本身是第二瓶颈 [D+]；
- 白盒层段（E42、KSR-oracle）[D]。

### 2.2 支柱 B：学会使用角色视角 ≠ 学会何时使用（Freeze 2，2 个家族，预注册留出测试）

| 编号 | 主张 | 数据 | 结果（Qwen / Gemma） | 等级 |
|---|---|---|---|---|
| M1 | 行动监督比认知监督更能迁移到训练中没有的任务 | 受控集 test1 | 词汇平衡选择性差 +.30 / +.62；次要：先验信念 +.16 / +.31，语义 +.10 / +.14，区间都不含 0 | T |
| M2(a) | 只用行动问题训练会出现两个相反方向的选择失败 | diag7：60 条新轨迹 × 4 类从未见过的包装 | 欠用：第一人称 .74 vs 第三人称 .92 / .66 vs .89；过度应用：世界问题 .43 vs 底座 .85 / .45 vs .93 | T |
| M2(b) | 三类问题对照训练后，三类问题同时达标 | diag7 | 行动 .86 / .94；世界 .86–.90 / .91；信念 .80–.83 / .94；无知偏离 .10–.13 / .02 | T |
| M2(c) | 同预算下用世界与信念问题替换部分数据，世界问题显著改善、行动基本不降 | diag7 | +.44 到 +.48；行动 −.06 / −.01 | T（同预算数据分配对照，不是单变量） |
| M3 | 合成 + 自然金标准降低外部自然基准上的泄漏，合理使用不降 | KNP-test（329 个故事） | 泄漏 .161 → .097 / .167 → .064；合理使用 +.09 到 +.22 | T |
| M4 | 自然叙事中的访问选择性大幅提高 | MV test | .020 → .26–.31 / .069 → .48，超过底座的干净视图参考（.20 / .27） | T |

**补充证据（开发数据）**：
- 只加世界问题时出现词汇捷径，信念问题被拖向真相（Qwen）[D]；
- 机制：问题与选项位置的中层；跨故事移植补回 60%（Qwen actdiv）[D]；
- 监督锐度：视图教师 vs 金标准（Qwen）[D]；
- 超加性（只在 Qwen）[D]；
- MV 按访问类型拆分 [D]。

**残余与局限**：
- JSON 第一人称包装下世界问题 .53–.65，低于底座；因子诊断进行中（diag8）；
- 训练和评测都是二选一；
- 2 个训练家族；
- MV 由模型撰写；
- 长程只测到 6 轮。

## 3. 术语表（正文英文，定义一次，全文一致）

| 术语 | 定义 | 避免的说法 |
|---|---|---|
| world state (W) | 叙事中事件的真实结果 | ground truth、reality（混用） |
| epistemic state (B_x) | 角色 x 依据其观察应有的知识、信念与无知 | mental model、mind（含混） |
| character perspective / world perspective | 以 B_x / W 为依据回答 | role view、reader view（只在定义处提一次） |
| character action, character belief, world fact | 三类任务；前两类要求 B_x，第三类要求 W | — |
| access twin | 只改变角色是否目击某事件、其余文本相同的一对上下文 | — |
| content twin | 只改变事件内容的一对上下文 | — |
| dependence | 只改变某事件内容时，行动分布的总变差（TV） | sensitivity、leakage（泄漏只用于"看不到的内容的依赖"） |
| selectivity | 看得到内容的依赖 − 看不到内容的依赖 | — |
| clean view | 删去角色没有目击的句子后的上下文 | oracle context |
| readout masking | 只阻断问题与作答位置对指定文本的注意力 | attention gating（我们的旧称） |
| under-selection / over-selection | 任务要求 B_x 时用了 W / 任务要求 W 时用了 B_x | gating / over-application（旧称，只在开发记录中） |
| task-contrasted supervision | 同一包装池中混合行动、信念、世界三类问题的监督 | multi-task training（不单独作为卖点） |
| wrapper | 包住故事与问题的提示格式（角色指令、标签、字段） | template、interface（混用） |
| held-out wrapper types | 训练与开发诊断中从未出现的包装类型（剧本、JSON、群聊、任务日志） | — |
| pre-registered test (Freeze 1 / 2) | 规约、判据、检查点、测试文件哈希在运行前提交的一次性测试 | — |

## 4. 章节级提纲（参照 WRITING_GUIDE：SimpleToM 的 findings 格式与主张式小节标题，PBB 的负结果前置，Binding 的贯穿例子，Debate 的结论式 caption）

### 4.0 贯穿全文的例子（Binding 式，一个例子用到底）

Rosa、Dmitri 和 Aarav 在农舍里。Agnes 把钱放进炉边的篮子，三人都看到了。Rosa 去了果园。Agnes 把钱移到食品架上，Dmitri 和 Aarav 看到了，Rosa 没看到。Rosa 回来了。
- 行动："Rosa needs the money. Where does she look first?"（应依据 B_x：篮子）
- 信念："Where does Rosa think the money is?"（B_x：篮子）
- 世界："Where is the money now?"（W：食品架）

这个例子用在 Figure 1、第 2 节的定义、第 4 节两种失败的说明中。

### 4.1 标题候选（写完摘要再定）

1. Choosing Between Character and World Perspectives in Role-Playing Language Models（命名对象，罩住两根支柱；GPT 首选）
2. Role-Playing Language Models Act on the World, Not the Character（主张式，只罩住支柱 A，可作为副标题思路）
3. Learning When to Take a Character's Perspective in Role-Playing Language Models（偏支柱 B）

不用："Knowing … not …"（与 Huang 等 2601.07972 撞车），"Towards …"，"… via Mechanistic Analysis"。

### 4.2 摘要（7 句，约 190 词，每句一个功能）

1. 问题：扮演角色的模型应依据角色所知行动，而上下文里同时有角色不知道的世界状态。
2. 设置（支柱 A）：访问孪生 + 三种构造 + 6 个模型 + 预注册留出测试。
3. 支柱 A 结果：角色看不到的内容与看得到的内容同等驱动行动（依赖比 .81–1.02）；只阻断作答位置的读取即降到删除水平。
4. 支柱 B 负结果：只监督行动的微调学会了按角色行动，但不会依据问题选择视角，两个方向都失败（举两个数字）。
5. 修复：同一包装下对照行动、信念、世界三类问题。
6. 结果：在 4 类从未见过的包装上三类问题同时达标；KNP-test 泄漏降 40–62%，合理使用上升；两个家族，预注册、运行一次。
7. 限定：二选一测量、两个训练家族；一类包装（JSON 第一人称）下世界问题仍低于底座。

### 4.3 引言（5 段 + findings，约 1 页）

- **P1**：用贯穿例子起头。部署中同一个模型要扮演 Rosa，也要回答"钱到底在哪"（旁白 / 引擎）。两类问题要依据不同的信息来源。
- **P2**：现有工作缺什么（三个缺口，各对应一个设计选择）：
  - (i) 评测多测"能否报告"角色知道什么，或只用内容孪生，没测访问是否约束决策 → 访问孪生；
  - (ii) 修复（删除、过滤、"秘密不进提示"）都假设访问元数据已知，不说明模型自己在哪一步出错 → 作答位干预；
  - (iii) 训练研究报告同格式准确率，不检验学到的行为是否在该用时被用 → 留出包装上的三类问题。
- **P3**：支柱 A 的做法与头条数字（一句设计原则：访问孪生只改变角色是否目击，文本内容相同）。
- **P4**：支柱 B。负结果前置（PBB 式）："Supervising actions teaches the model to act from the character's beliefs, but not when to."，再给修复与数字。
- **P5**：范围限定：二选一；两个训练家族；不声称内部存在路由机制；数据部分由模型撰写并经审计。
- **Findings 列表（4 条，每条一个数字）**：
  1. Decisions ignore access（C1、C3、C4）；
  2. Supervising actions transfers, supervising cognition does not（M1）；
  3. Learning to act is not learning when: two opposite failures（M2a）；
  4. Contrasting tasks under shared wrappers fixes both and carries to natural benchmarks（M2b、M3、M4），并写明残余。

### 4.4 章节计划（小节标题写成主张句）

| 节 | 标题 | 内容 | 页 |
|---|---|---|---|
| 1 | Introduction | 4.3 | 1.0 |
| 2 | Choosing between the character's and the world's state | W、B_x、S*(q)；访问孪生与三种构造；依赖与选择性；模型；预注册协议一句话（细节放附录） | 0.9 |
| 3 | Models decide from the world state | 支柱 A | 1.9 |
| 3.1 | Access does not constrain decisions | C1（Figure 2a）、C5 | |
| 3.2 | Stated beliefs help, but other agents' beliefs also steer the character's action | C2、C3（Figure 2b） | |
| 3.3 | Blocking readout at the answer position is sufficient | C4（Figure 2c）；位置规律作为开发数据补充，一段 | |
| 4 | Learning to act is not learning when | 支柱 B | 2.6 |
| 4.1 | Supervising actions transfers; supervising cognition does not | M1 | |
| 4.2 | Single-task training fails in two opposite directions | M2(a)（Figure 3） | |
| 4.3 | Contrasting tasks under shared wrappers fixes both directions | M2(b)、M2(c)；只有两类问题时的词汇捷径（开发集） | |
| 4.4 | The gains carry to natural narratives, with one residual | M3、M4（Figure 4）；JSON 残余与 diag8 诊断 | |
| 5 | Related work | 知识边界与 ToM；微调泛化与上下文条件化；提示鲁棒性；人类视角采择。每段以"in contrast"收尾 | 0.5 |
| 6 | Limitations | 每条：限制 → 证据 → 影响范围 | 0.5 |
| 7 | Conclusion | 3–4 句，不重复摘要 | 0.2 |

正文合计约 7.6 页，留出图表空间。影响声明、AI 披露声明、附录不计页数。

### 4.5 附录计划

- A：两份预注册规约原文与提交记录（含测试文件哈希、误提前打分的审计记录）；
- B：数据构造（受控集、认知移植、MV 的生成与审计、轨迹生成器、手写改写），包括哪些由模型撰写；
- C：每个模型、每种构造的完整 Freeze 1 结果；
- D：Freeze 2 所有检查点、种子、逐包装结果；
- E：训练细节（LoRA、配比、步数）；
- F：开发集分析：外壳多样化与词汇捷径、任务接口移植、监督锐度、超加性、MV 按访问类型、位置规律；
- G：JSON 残余诊断；
- H：评委审计。

### 4.6 写作流程

1. 先写 Figure 1 的内容与 caption、摘要、引言，按 WRITING_GUIDE 第 3 节逐条自查；
2. 写第 2–4 节，每段遵循"主张 → 数字 → 解释 → 一句限定"；
3. 写相关工作、局限、结论；
4. 全文 grep 自查 AI 痕迹，逐条核对每个数字的出处（结果文件行号）；
5. 严格的内部审读：分别从 ML 方法、ToM / NLP、评测有效性三个角度挑错。

## 5. 图表规格

| 编号 | 内容 | 要传达的一件事 |
|---|---|---|
| Figure 1 | 一个故事：世界状态 W、角色 x 的认知 B_x；三类问题及其应依据的来源；底座与两种训练后失败的示例回答 | 问题定义：何时依据角色、何时依据世界 |
| Figure 2 | 支柱 A：(a) 6 个模型 × 3 种构造的"看不到 vs 看得到"依赖（点图 + 区间）；(b) 旁观者信念在"找"与"答"中的影响；(c) 完整 / 删除 / 作答位屏蔽三种条件 | 模型从世界状态做决定；作答位读取是控制点 |
| Figure 3 | 支柱 B：横轴角色行动正确率，纵轴世界问题正确率（diag7 留出包装）；每个训练组一个点（底座、只训行动、认知构造、外壳多样化、gmixgold、final），两个家族 | 两个相反方向的失败与对照修复，一张图看清 |
| Figure 4 | (a) KNP-test 泄漏 vs 合理使用；(b) MV test 选择性与干净视图参考；(c) final 逐包装热图（含 JSON 残余） | 迁移到自然基准，以及剩下的边界 |
| Table 1 | 主张—证据总表：C1–C5、M1–M4、数据、家族、结果、是否通过 | 全部主张一次性通过预注册测试 |
