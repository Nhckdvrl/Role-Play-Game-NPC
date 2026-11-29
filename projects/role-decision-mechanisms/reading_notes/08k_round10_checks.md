# 08k — 第 10 轮外部评审（Gemini）人类文献核查：事前警告 vs 事后更正（2026-11-29）

来源与阅读深度（每条都单独标明）：
- 1 Gilbert, Krull & Malone 1990：**全文**（gwern.net 镜像 PDF，pdftotext，读了方法、Study 1/2 的结果与讨论）。
- 2 Gilbert, Tafarodi & Malone 1993：**只读到摘要**（Europe PMC 返回的 PubMed 摘要）。全文 PDF 在几个常见镜像上都拿不到；实验细节（红色字体等）只有一篇博客转述（见下），不是原文。
- 3 Ecker, Lewandowsky & Tang 2010：**全文**（emc-lab.org 作者 PDF，pdftotext 逐段读：引言、Exp 1/2 方法、Table 1、Figure 1 数字、General Discussion）。
- 4 Walter & Tukachinsky 2020：**只读到摘要**（Crossref 和 Semantic Scholar 返回的摘要）。Chapman 大学的接受稿 PDF 被 Cloudflare 挡住，SAGE 页面也打不开。因此"是否检验过 forewarning、时序调节变量的具体统计量"**没有核实**。
- 5 Schul 1993：**只读到摘要的转述**（HUJI 机构库页面给出的摘要概述 + Crossref 元数据，没有逐字摘要，没有全文）。
- 6 Kassin & Wrightsman 1979：**没有读到摘要或全文**（Crossref 只有题录；PsycNet 打不开）。设计与结果只有一份**二手转述**：Hastie 1980 的 NIJ 最终报告（NCJRS 全文 PDF，OCR 质量差）对这篇的两段概括。
- 7 arXiv 2601.07972：**全文**（arXiv PDF，19 页，读了摘要、引言、role-play 部分和结论）。
- 另外：Ecker 2010 全文里引用了若干相关文献（Loftus 范式里的警告时序、Schul & Manzury 1990），我只转述 Ecker 对它们的说法，标为"经 Ecker 转述"，没有读原文。

背景（判断相关性用）：我们的发现是，"X 没有看到/不知道 S"这种显式陈述，只有放在信息 S **之后**才改变 LLM 的决策；判断类问题里放在前后都能用。要和人类研究里"事前警告 vs 事后纠正"对比。05 号笔记第 205 行写过"人的研究通常发现事前警告比事后更正有效"，待核实。

---

## 1. Gilbert, Krull & Malone (1990), JPSP 59(4), 601–613, "Unbelieving the Unbelievable: Some Problems in the Rejection of False Information"（DOI 10.1037/0022-3514.59.4.601）✔ 存在

**Gemini 原话**："true/false 标签都是在命题之后呈现的。" → **部分准确，但整体说法错误**：Study 1 和 Study 3 确实如此，**Study 2 明确操纵了标签在刺激之前还是之后**。

**设计（全文）**：
- Study 1（Hopi 词汇学习）：28 个命题 "An X is a Y"（X 是无意义词），每个呈现 8 s，空屏 2 或 10 s 后出现信号词 true 或 false（3 s），或者什么都没有（filler）。部分 trial 在信号词出现后 750 ms 响一个音，要求按键，用来打断对命题的"去信"加工。所以 **Study 1 里标签一律在命题之后**，没有前置条件。结果：打断不影响 true 命题的正确识别（55% vs 58%），显著降低 false 命题的正确识别（55% → 35%）；把 false 误判为 true 的比例升到 33%，反向是 17%。
- **Study 2（"Phony Man"，微笑面孔，N≈19，被试内）**：被试在每张脸**之前或之后**收到信号词 true/false（"shortly before or after each face appeared"，并告诉被试"信号词有时在脸之前，有时在脸之后"）。位置（before/after）、真假、是否打断在被试内完全平衡。结果：Interruption × Signal Word 交互显著（F(1,17)=4.50，p<.05）：打断不影响 true 面孔（60% vs 65%），把 false 面孔的正确识别从 65% 降到 35%。**三阶交互不显著（F<1）**，作者的原话：被试把 false 脸误认为 true，"just as likely to do so when they learned about the face's insincerity before seeing the face as when they learned about the face's insincerity after"；"knowing ahead of time that information would be false apparently did not enable subjects to adopt a skeptic's set and represent the information initially as false"。
- Study 3（glark）：没有 true/false 标签；操纵的是"只读 vs 评估"，不属于标签时序问题。

**怎么理解**：这篇是**唯一直接操纵标签前/后**的 Gilbert 实验，结果是**位置没有效应**（在打断条件下，事前知道真假并不防止之后把假信息当真）。注意局限：Study 2 样本小（F 自由度 1,17），"没有交互"是零结果，不是等价检验；因变量是**对刺激的真假再认**，不是下游决策。

---

## 2. Gilbert, Tafarodi & Malone (1993), JPSP 65(2), 221–233, "You Can't Not Believe Everything You Read"（DOI 10.1037/0022-3514.65.2.221）✔ 存在，⚠ 只读到摘要

**Gemini 原话**：false 语句用红色字体同时标出（滚动文本），规则事先说明，操纵变量是认知负荷/打断，不是标签前/后。→ **摘要层面：大体准确（操纵变量那一点已核实）；红色字体和"规则事先说明"没有核实**。

**核实到的（摘要，Europe PMC/PubMed）**：三个实验，被试读关于刑事被告（Exp 1、2）或大学生（Exp 3）的**虚假信息**；一部分被试在**认知负荷**（Exp 1、2）或**时间压力**（Exp 3）下接触信息；因变量是对目标人物的判断（量刑、喜欢程度）。结论：负荷和时间压力都使被试相信了虚假信息并用它做后果性决策。摘要里**没有任何关于标签时序的操纵**，所以"操纵变量是负荷/时间压力而不是前/后"是对的。

**没有核实到的**：我只有一篇 LessWrong 博客文章（作者未核对）对这项研究的转述说"the color of the text indicated whether a particular statement was true or false"，报告"crawling across a video monitor"，负荷任务是在数字串里找 "5"。这支持"颜色标记真假、文本滚动、负荷是数字监控"，但这篇博客自己说**没有交代颜色何时出现**。"红色"、"同时出现"、"规则事先解释"这三点，我没有拿到原文，**不能确认也不能否定**。

**怎么用**：只引用到"负荷/时间压力下，被标为假的信息仍影响判断"这一点；不要引用任何关于它的标签位置的说法。

---

## 3. Ecker, Lewandowsky & Tang (2010), Memory & Cognition 38(8), 1087–1100, "Explicit warnings reduce but do not eliminate the continued influence of misinformation"（DOI 10.3758/MC.38.8.1087）✔ 存在，全文

**Gemini 原话**：预先警告比单纯事后撤回更能减少持续影响。→ **部分准确**。数据方向对，但**这不是一个"事前 vs 事后"的时序比较**：所有 retraction 条件的撤回都在误导信息之后（Message 11），变量是**撤回之外是否额外在开头加了警告**；没有"事后警告"条件。

**设计与数字（全文）**：
- Exp 1：125 名本科生，5 个组、每组 25 人、被试间。14 条纸质语句讲一起小巴事故，Message 4 给出误导信息（乘客是老人），Message 11 撤回。五个条件：无撤回控制；仅撤回（retraction-only）；撤回 + **故事开头前**的一般警告（"有时报道的事实没有核对"）；撤回 + 开头前的**特定警告**（详细解释持续影响效应并给两个例子）；撤回 + 同一条信息里的替代解释（冰球运动员）。15 分钟分心任务后做推断/事实回忆问卷，因变量是推断题里对误导信息的引用数（最高 20）。
- 平均引用数（Figure 1）：无撤回 5.06，仅撤回 4.04，一般警告 3.36，特定警告 2.12，替代解释 2.22。预设对比：仅撤回 vs 无撤回不显著（C2，F(1,120)=2.29，p=.13）；一般警告 vs 仅撤回不显著（C3，F=1.02，p=.32）；特定警告和替代解释合并 vs 仅撤回/一般警告 显著（C4，F=10.25，p=.002；C5 F=4.15，p=.04）。只分析记得撤回的被试（n 分别为 19/17/20/18）时，一般警告也变得有效。**所有条件都没有消除持续影响**。
- Exp 2：92 人，特定警告 + 替代解释组（42 人）的引用数明显低于 Exp 1 的单独条件（对比 F(1,89)=6.52，p=.01），仍不为 0（对记得撤回的被试 M=.84）。
- 作者自己明确说"we chose to present warnings before the encoding of the relevant materials to maximize their effectiveness"。因此论文没有检验"同一警告放到事后"。引言里（经 Ecker 转述）说：在 Loftus 误导范式里，提前警告能削弱后续暗示，而事后警告的效果"more mixed"（有的减少错误记忆，有的没有）。

**机制（Ecker 的讨论，作者标明为推测）**："a warning most likely reduces the CIE by allowing participants to tag misinformation as outdated at encoding, putting participants in an altered retrieval mode"，即警告改变编码（给信息打上"将被过时"的标签）并提高提取阶段的监控。

**没覆盖**：没有事后警告；一般警告在全样本不显著，论文摘要的"even less effective"对应的是这个结果，不要说成"一般警告有效"。

---

## 4. Walter & Tukachinsky (2020), Communication Research 47(2), 155–177, "A Meta-Analytic Examination of the Continued Influence of Misinformation in the Face of Correction: How Powerful Is It, Why Does It Happen, and How to Stop It?"（DOI 10.1177/0093650219854600）✔ 存在，⚠ 只读到摘要

**Gemini 的数字**：32 个实验，N = 6,527。→ **准确**（摘要："32 studies (N = 6,527)"；摘要用的是 studies，不是 experiments，我没法核实"实验"这个计数单位）。

**摘要原文要点**：整体 r = –.05，p = .045（"correction does not entirely eliminate the effect of misinformation"）。更好的纠正：连贯、与受众世界观一致、由误导信息的来源方发出。更差的纠正：误导信息归于可信来源，误导信息在纠正前被重复多次，或误导信息与纠正之间**有时间间隔（time lag）**。

**时序方面**：摘要里的时序变量是**误导信息与纠正之间的间隔变长，纠正效果变差**。摘要**没有提到 forewarning、纠正先于误导（pre-emptive correction）与后于误导的比较**；由于所有"纠正"在定义上都是后于误导信息的，这篇元分析大概率没法回答"事前 vs 事后"（这是推测，没读全文）。统计量（调节变量效应大小、置信区间）**没有核实**。

**结论**：这篇不能支持"事前警告优于事后更正"；也不能反驳。引用时只能说"纠正与误导之间的延迟越长，纠正越弱"，并标明是摘要层面。

---

## 5. Schul (1993), JESP 29(1), 42–62, "When Warning Succeeds: The Effect of Warning on Success in Ignoring Invalid Information"（DOI 10.1006/jesp.1993.1003）✔ 存在，⚠ 摘要层面

**Gemini 原话**：编码之后再折扣更难，当人们事先不知道哪些信息会无效时。→ **部分，且期刊错了**：我找到的论文是 JESP（Academic Press），不是 JPSP；没有找到 Schul 在 JPSP 的对应论文。

**摘要转述（机构库页面，未逐字）**：问的问题是，事先被告知"有些信息是无效的"，是否能帮人们为之后的折扣做准备。结果：**提前警告只有在人们在处理信息时被再次提醒的情况下才有帮助**，被提醒的人处理信息更慢。作者推论：人们不是靠降低精细编码来准备，而是似乎在生成反事实场景/替代解释；摘要还提到其他可能帮助成功折扣的过程。

**对 Gemini 的描述**：摘要支持的是"提前警告本身不够，需要处理时的提醒"；**没有**说"事后折扣更难"，也没有出现"事先不知道哪些信息无效"这一对比（至少在摘要转述中没有）。所以可以说**方向相近但不是同一个主张**。另外，Ecker 2010 里引的是另一篇 Schul & Manzury (1990, EJSP)：经 Ecker 转述，成功忽略了无效证词的模拟陪审员，在被问"被告是否有攻击性"或印象评价时却做不到——即折扣成功与否取决于**判断类型**。这点和我们"判断题两种位置都能用，行动决策只有事后位置有效"的结构有一点平行，但只是经二手转述，未读原文。

---

## 6. Kassin & Wrightsman (1979), JPSP 37, "On the Requirements of Proof: The Timing of Judicial Instruction and Mock Juror Verdicts" ✔ 存在，⚠ 无摘要/全文

**存在性**：Crossref 返回题名和 JPSP 出处；我没有拿到卷页以外的元数据（有一份法律期刊引用写 37 卷，OCR 质量差，需要核对；Crossref DOI 为 10.1037/0022-3514.37.10.1877，页码这里没有核实）。

**二手转述（Hastie 1980，NIJ 报告对这篇的概括）**：给大学生看 1 小时的庭审录像，指令（instructions）**只在审判前**、**只在审判后**或**从不**出现；转述说"a clear effect of instruction timing on conviction rates"：先接受指令的被试**比事后指令组和无指令组更少判有罪**，且这个效应似乎来自先指令者对"被告做了所指控行为"的信心更低，而不是主观证明标准变高；事后指令组对庭审信息的回忆更差（Hastie 认为这多半是干扰造成的，意义不大）。

**对 Gemini 原话"证据之前的陪审团指令比之后更有效"**：→ **方向上和这份转述一致，但有两个限定**。(a) 转述里的指令内容我无法确认；题名中的 "requirements of proof" 暗示是证明标准类指令（presumption of innocence、reasonable doubt 之类），**不是"请忽略这条证据"这类折扣指令**，而且这是我从题名做的推测，没有原文支持。(b) 因变量是总体有罪率，不是对某条被标为无效信息的依赖。所以不能当作"警告 vs 更正某条已编码信息"的直接证据。

---

## 7. Huang, Qin, Qiu, Levy, Kaufman, Dredze — "Knowing But Not Doing: Convergent Morality and Divergent Action in LLMs"（arXiv 2601.07972v1，2026-01-12，cs.CL）✔ 存在，全文

**题名核对**：与 Gemini 给的一致，完整题名多了副标题 "Convergent Morality and Divergent Action in LLMs"。arXiv 页面无 comments，PDF 无会议页眉，预印本。作者：Jen-tse Huang、Jiantong Qin、Xueli Qiu、Sharon Levy、Michelle R. Kaufman、Mark Dredze（前两位共同一作）。

**研究什么**：价值观（Schwartz 的 10 种基本价值），不是角色知识。ValAct-15k：3,000 个来自 Reddit 的求助情境，10 个前沿 LLM（5 美 5 中）加 55 名人类（保留 47 人）。三个发现：(1) 场景决策上模型间几乎一致（r≈1.0），人类差异很大（r∈[−0.79, 0.98]）；(2) 自报价值（PVQ-40）与情境中表现出的价值相关很弱（LLM r=0.3，人类 r=0.4），作者称 "knowledge-action gap"；(3) 让模型"assume the persona of someone who holds value v and act accordingly"比"select the action that best reflects value v"成绩最多低 6.6%（Gemini-2.5-Pro），作者命名为 "role-play resistance/aversion"。

**和我们的距离**：
- 主题只在字面上接近："knowing vs doing" 指的是**自报价值观 vs 情境选择**，没有"谁知道什么 / 角色是否看到某信息"，没有训练，没有信息可达性。
- 与 role-play 有一点交集：它有 persona-prompt 条件，但那是"持有某价值观的人格"，不是"角色的知识边界"。
- 对我们的短语 "Knowing Is Not Acting"（DISCUSSION_2026-11-29b.md 第 147 行的候选标题）：**有措辞撞车风险，但不是同一研究**。06_landscape 笔记已把它列入（价值观，"无" role-play 对应）。如果标题保留"Knowing … Not … Acting/Doing"这一结构，**需要在 related work 里明确区分**，或改标题措辞（如突出 "character's knowledge"）。

---

## 8. 早先笔记"人类研究常发现事前警告优于事后更正"是否被 3–6 支持：**部分支持（partly），不能写成一般结论**

逐条：
- 3（Ecker 2010）：**支持"事前警告有效"**，但**没有对照事后警告**，所以不能说"优于事后"。仅在撤回之外加开头警告能再降低引用数（特定警告 2.12 vs 仅撤回 4.04），未消除。
- 4（Walter & Tukachinsky）：摘要层面**不支持也不反驳**；时序变量是误导信息与纠正之间的间隔，间隔大则纠正弱。
- 5（Schul 1993）：摘要层面**部分支持**：提前警告本身不够，需要处理时提醒。
- 6（Kassin & Wrightsman）：二手转述**支持**"先指令更少判有罪"，但指令类型和因变量与"撤回某条信息"不同。
- 1（Gilbert 1990 Study 2）：**反例**：在打断条件下，事前知道信息是假的与事后知道一样，都没有防止把假信息当真。

**人类证据在时序上的小结**：
- 直接比较"同一警告放在前 vs 放在后"的证据在我读到的材料里**几乎没有**；Ecker 全文里提到的是 Loftus 误导范式文献（Chambers & Zaragoza 2001、Greene et al. 1982 等，**经 Ecker 转述，没读原文**）：事前警告有效，事后警告结果不一（有的有效、有的无效）。
- 事前警告的有效性有明确的限定：特定警告有效，一般警告在全样本不显著；Schul 1993 摘要说需要在处理时被再提醒。
- 文献提出的机制差异：**事前警告改变编码**（Ecker：给误导信息打上"将被过时"的标签，并让提取阶段更警惕；Schul：生成替代解释）；**事后更正发生在信息已经整合进心智模型之后**（Ecker 引的 mental-event model：撤回在模型里留下缺口，旧信息继续被提取）。Gilbert 的 Spinozan 观点则是：理解即初始接受，"去信"是之后才有的、需要资源的操作，且事前知道真假也不能让这一步改成"初始即拒绝"（Study 2）。
- 要注意：Gilbert 的结果和 Ecker 的结果之间表面上有张力：前者说事前信息不帮助，后者说事前警告帮助。区别可能在于被警告的内容（逐条真假标签 vs 对持续影响效应的一般性解释）和因变量（再认 vs 推断），这是我的解读，原文没有讨论这点。

---

## 对我们的含义

**可以引用，用于时序比较**：
1. Ecker, Lewandowsky & Tang (2010)：作为"事前警告能降低但不能消除对被撤回信息的依赖"的人类证据，并引用它的编码阶段标记机制；必须同时说明它没有测事后警告。
2. Gilbert, Krull & Malone (1990) Study 2：**这是唯一直接操纵标签前/后的实验，结果是位置无效**；可用来说明"人类中事前标签不比事后标签更好"，与我们 LLM 里"事后才有效"的不对称形成对比。注意是小样本零结果，且因变量是再认。
3. Schul (1993) 加 Schul & Manzury (1990，经 Ecker 转述)：用于说明折扣成功依赖处理时的提醒和判断类型；写之前建议拿到全文，目前只有摘要层面。
4. 说明"是否引用"的条件：Kassin & Wrightsman (1979) 可以放在"法律场景里指令的时序"一句话里，但需要先取得摘要核对指令内容；现在只有二手转述。

**不能引用/不能这样用**：
- 不能写"人类研究通常发现事前警告优于事后更正"。05 号笔记第 205 行应改为"事前警告在 Ecker 2010 中有效，但没有与事后警告对比；Gilbert 1990 Study 2 里标签前后无差异；直接的前后比较证据很少"。
- Gilbert, Tafarodi & Malone (1993) 不能用来说明标签位置（摘要里没有这个变量），且"红色字体、规则事先说明"没有核实，不要引用这些细节。
- Walter & Tukachinsky (2020) 不能用来支持或反驳时序结论；只能引用"误导信息与纠正之间间隔越长纠正越弱"，并标明只读了摘要。
- Gemini 把 Schul 1993 写成 JPSP，实际是 JESP，引用时用 JESP 29(1)。
- "Knowing But Not Doing" 不是我们的相关工作（价值观，非角色知识），但标题措辞要避开撞车。

**对我们的发现的提示**：我们的结果（显式否定语只有放在信息之后才改变行动决策）与人类文献的"事前警告改变编码"方向**相反**，也与 Gilbert 1990 Study 2 的"位置无效"不同。这使它更像一个 LLM 特有的结果（或者说与"先到的信息被先整合，之后的陈述才能覆盖"一类的位置依赖有关），而不是人类效应的复现。写作时应当说"与人类中的事前警告优势不同"，而不是借人类文献来解释它。
