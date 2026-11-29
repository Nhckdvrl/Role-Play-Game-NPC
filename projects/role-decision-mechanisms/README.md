# role-decision-mechanisms：NPC 的知识、经历与人设如何转化为决策

> 状态（2026-11-29 晚）：
> - **第一部分（现象与机制）**：Freeze 1 在预注册的留出测试集上一次运行，C1–C5 全部通过（[FREEZE1_PROTOCOL.md](FREEZE1_PROTOCOL.md)，结果 `results/freeze1_test_2026-11-29.txt`）。
> - **第二部分（学习与视角选择）**：Freeze 2 的 M1–M4 在预注册留出测试上全部通过（两个家族）：行动监督比认知监督迁移更广；只用行动问题训练会出现两个相反方向的视角选择失败；行动、世界、信念三类问题对照训练后，三类问题同时达标；合成数据加自然金标准数据降低 KNP-test 泄漏，且不损害合理使用。
> - **当前讨论稿**：[DISCUSSION_2026-11-29c.md](DISCUSSION_2026-11-29c.md)；第十一轮外部意见评估 [FEEDBACK_REVIEW_2026-11-29d.md](FEEDBACK_REVIEW_2026-11-29d.md)（两次预注册测试之后：证据基础与剩下的选择）；上一版 [DISCUSSION_2026-11-29b.md](DISCUSSION_2026-11-29b.md)；第十轮外部意见评估见 [FEEDBACK_REVIEW_2026-11-29c.md](FEEDBACK_REVIEW_2026-11-29c.md)。
> - **Freeze 2**（训练方法）：M1–M4 在预注册留出测试上全部通过（两个家族；[FREEZE2_PROTOCOL.md](FREEZE2_PROTOCOL.md)，结果 `results/freeze2_test_2026-11-29.txt`）。
> - **领域认知**：见仓库知识库 [knowledge/](../../knowledge/README.md)。总览见 [SUMMARY.md](SUMMARY.md) 第 0 节（截至 11-28），全部实验见 [EXPERIMENTS_LOG.md](EXPERIMENTS_LOG.md)。

核心问题：NPC 的身份、知识边界、价值与经历，如何（以及为何没有）转化为它的行动与对话？失败时模型内部发生了什么？怎样修复？

一句话结论：NPC 能推出“我知道什么、我在乎什么”，但它的行动不经过这些推断。
- 知识边界的说明只有出现在信息**之后**才进入决策（11 个模型、2 个数据集），而判断不论位置都会用它。
- 自身经历几乎不进入决策，与位置无关。
- 设计者给出的人设则稳定进入决策。
- 机制（E41–E42）：与前置说明相关的信息能在信息本身和决策作答位上解码，但没有改变决策（是否构成可用的访问关系待检验）；决策在后层只取用信息内容，没有判断构造的“角色不知道”状态；这不是问题是否点名信息（寻址）的问题，而是决策与判断走不同的路。
- 最稳的修复是读取侧删除：用强模型判断“NPC 是否知道”，删去判为不知道的内容。

| 文件 | 内容 |
| --- | --- |
| [SUMMARY.md](SUMMARY.md) | 阶段总结：第 0 节总览（现象、失败位置、修复、NPC 系统建议、证据强度、下一步）；第 1–3 节早期结果详述 |
| [NEXT_STEPS.md](NEXT_STEPS.md) | 下一阶段计划（2026-11-20 修订）：统一命题“状态—策略编译鸿沟”、两项机制研究、内化编译（特权自蒸馏）与外部编译（认知状态） |
| [FEEDBACK_REVIEW_2026-11-20.md](FEEDBACK_REVIEW_2026-11-20.md) | 对 Gemini（两轮）、Grok 反馈的评估：吸收的品味、引用核实、细节修正 |
| [FEEDBACK_REVIEW_2026-11-28.md](FEEDBACK_REVIEW_2026-11-28.md) | 第三、四轮外部意见的评估：条件化还是修正、旁白注的含义（第四轮撤回"第二条路"）、修补数字的正确读法、训练数据偏斜、角色视角下的不可区分性与信息影响矩阵、定稿的阶段 4 计划（第 6.8 节） |
| [FEEDBACK_REVIEW_2026-11-27.md](FEEDBACK_REVIEW_2026-11-27.md) | 对 GPT、Gemini 关于 11-27 讨论稿意见的核查与批判性评估：论文核查总表、用现有数据做的复查（配对损失的选择性来自显式在场线索、E42 对照更正）、逐条取舍、修订后的下一步与待决问题 |
| [MECH_A_PROTOCOL.md](MECH_A_PROTOCOL.md) | 机制研究 A 规约：寻址 × 查询类型 × 位置，事先写定判读标准；已运行（E41 行为、E42 白盒） |
| [METHOD_PROTOCOL.md](METHOD_PROTOCOL.md) | 方法阶段规约：外部编译 vs 反事实特权自蒸馏，数据、指标、留出测试与判读 |
| [DISCUSSION_2026-11-29b.md](DISCUSSION_2026-11-29b.md) | 最新集中讨论稿：视角选择（门控 / 过度应用，两个家族）、三类问题对照训练修复、内容迁移金标准与合成数据的互补、最终配方 |
| [DISCUSSION_2026-11-29c.md](DISCUSSION_2026-11-29c.md) | 最新集中讨论稿：Freeze 1 + Freeze 2 结果、论文能说 / 不能说什么、剩下的选择、论文提纲 |
| [FEEDBACK_REVIEW_2026-11-29c.md](FEEDBACK_REVIEW_2026-11-29c.md) | 第十轮外部意见评估：双柱结构、M2 两个失败方向、同预算对照、阈值校准、人类时序文献更正 |
| [FREEZE2_PROTOCOL.md](FREEZE2_PROTOCOL.md) | Freeze 2 规约（训练方法；M1–M4；diag7 类型级留出包装、KNP-test、MV test） |
| [FEEDBACK_REVIEW_2026-11-29b.md](FEEDBACK_REVIEW_2026-11-29b.md) | 第九轮外部意见评估：文献核查、DiD、MV 按访问类型、diag6、任务接口移植 |
| [DISCUSSION_2026-11-29.md](DISCUSSION_2026-11-29.md) | 集中讨论稿：Freeze 1 测试结果（C1–C5 全部通过）、训练迁移被扮演框架下的模板门控、外壳多样化修复、内容迁移仍是开放问题、种子 |
| [FREEZE1_PROTOCOL.md](FREEZE1_PROTOCOL.md) | Freeze 1 规约（现象与机制，测试集一次运行）；结果 results/freeze1_test_2026-11-29.txt |
| [FEEDBACK_REVIEW_2026-11-29.md](FEEDBACK_REVIEW_2026-11-29.md) | 第八轮外部意见评估：文献核查、训练后模型的旁观者绑定、取舍 |
| [DISCUSSION_2026-11-28e.md](DISCUSSION_2026-11-28e.md) | 集中讨论稿：第七轮意见后的四轮推进（给定认知被计算但多数模型不绑定角色、构造信念需推理且只在访问写明时可靠、多步放大、训练检验与训练诱发的 K–D 分离） |
| [DISCUSSION_2026-11-28d.md](DISCUSSION_2026-11-28d.md) | 一页总结：认知移植、自我门控、混合架构 |
| [DISCUSSION_2026-11-28c.md](DISCUSSION_2026-11-28c.md) | 集中讨论稿：第五轮之后（现象经三项对照、指令改变行动依据、作答时屏蔽恢复正确行为、读取不看访问、手段全景、应用路线）|
| [REFLECTION_2026-11-28.md](REFLECTION_2026-11-28.md) | 复盘：被什么推着走、真正改变的认识、工作方式调整 |
| [FEEDBACK_REVIEW_2026-11-28b.md](FEEDBACK_REVIEW_2026-11-28b.md) | 第五轮外部意见评估与实验包 A、B1 结果 |
| [DISCUSSION_2026-11-28b.md](DISCUSSION_2026-11-28b.md) | 讨论稿：第三、四轮意见与阶段 4 之后（不可区分性框架、修正而非条件化、功能标记 × 位置、内容在中前层读入、7 个模型、受控诊断集的显著性混杂）、待决问题 |
| [DISCUSSION_2026-11-28.md](DISCUSSION_2026-11-28.md) | 讨论稿：外部意见与阶段 1–3 之后的现状（对自然访问不敏感、识别 vs 执行、后置组合、训练捷径、外部编译迁移）、撤回的说法、论文草案结构与待决问题 |
| [DISCUSSION_2026-11-27.md](DISCUSSION_2026-11-27.md) | 讨论稿：从出发点到方法阶段第一轮的来龙去脉（现象、位置规律、盲审、机制研究 A、方法准备与第一轮结果）、现在能说什么，以及待讨论的问题与下一步 |
| [ARGUMENT_DRAFT.md](ARGUMENT_DRAFT.md) | 论证主线：主张、证据链、替代解释、与文献的关系、候选贡献、开放问题 |
| [EXPERIMENTS_LOG.md](EXPERIMENTS_LOG.md) | 全部实验的设计、数字与更正，按时间顺序 |
| [DATA.md](DATA.md) | 数据来源、版本、dev / test 划分与已知问题 |
| [LITERATURE_SYNTHESIS.md](LITERATURE_SYNTHESIS.md) | 精读后的整体认知与文献对应 |
| [reading_notes/](reading_notes/) | 逐篇精读笔记；05 号文件是第三轮及之后的阅读，07 为方法文献，08 为外部反馈所引论文的核查 |
| [DIRECTION.md](DIRECTION.md) | 用户与 Gemini 讨论得出的研究方向说明（原文存档，2026-11-11） |
| [results/](results/) | 各实验的汇总输出（分析脚本的打印结果） |
| [src/](src/README.md) | 数据构造、打分、生成、机制实验与分析脚本；`src/launch/` 为集群启动脚本，`src/prefill/` 为各模型的作答前缀 |
| [data/](data/) | 多视角叙事数据（`mv/`，方法阶段用）、机制研究 A 的刺激（`knp_addr/`）、T 集盲审材料 |

## 复现

- 环境：2026-11-20 起 `verl-clean`、`fgvd` 已不存在，改用 `~/miniconda3/envs/vllm`（vLLM 0.30、transformers 5.19），入口 `src/score_abcd_main.py`，需设 `VLLM_USE_FLASHINFER_SAMPLER=0` 与 `CUDA_DEVICE_ORDER=PCI_BUS_ID`。与旧环境对 E27c 的复核：平均 |Δp| 0.006，argmax 一致 99.2%。该环境没有 accelerate 与 scikit-learn（`mech_common.load` 已兼容；探针用 numpy 实现）。11-18 之前的实验用 `verl-clean`（vLLM 0.11）完成。
- 选项打分：`src/score_abcd.py`（下一个 token 的 A–D 对数概率）。集群上实际运行的是 `~/rp_mech/lifechoice/score_abcd.py`，与此文件相同；它从当前目录读取 `prefill_<tag>.txt`（见 `src/prefill/`）。
- 启动脚本：`src/launch/<集群目录>__<脚本名>.sh`，路径都指向集群上的 `~/rp_mech/<集群目录>/`。
- 接口模型：StepFun step-5-preview，密钥放在 `~/.config/stepfun_api_key`（不入库），脚本为 `src/api_*.py`。

## 集群上的数据与输出（`~/rp_mech/`，不入库）

论文全文与提取文本、逐条提示与输出都在这里，下载清单见 `~/rp_mech/list.tsv`。2026-11-18 清理时删除了激活矩阵、LoRA 适配器与失败或中断的运行；对应结论都已记录，需要时可用 `src/` 中的脚本重建。

| 目录 | 内容 |
| --- | --- |
| `s1/`–`s12/`、`mech/` | 开发数据（dev）上的各切片与机制实验 |
| `test/`、`test_dlg/`、`test_conf/`、`identity/`、`values_test/` | 独立测试集及派生集 |
| `sft/` | SFT / GRPO 的训练数据与评测输出（适配器已删除） |
| `scale/`、`scale2/`、`capab/`、`rpmodels/`、`freegen/`、`think/` | 规模、副作用、角色扮演模型、自由生成、思考模式 |
| `lifechoice/`、`lc_inject*/`、`lc_valence/`、`data_ext/` | LifeChoice、真实小说插句、外部数据 |
| `knp*/`、`simpletom*/` | KNP 与 SimpleToM 上的泄漏、位置、对话、记忆列表、标注实验（E6–E37） |
| `heart*/` | HEART 上的经历低用与人设实验（E1、E20、E31、E33、E38–E40） |
| `api/` | step-5 接口输出 |
| `knp_addr/`（含 `wb/`） | 机制研究 A：刺激、各模型打分、step-5、白盒输出（E41–E42） |
| `audit/`、`audit2/`、`audit3/`、`audit_adj/` | 判定模型盲审（三轮）与我的裁决 |
| `mv/` | 多视角叙事的生成、盲审、提示与评测（入库副本见 `data/mv/`） |

与其他工作的边界：
- `projects/reason-sensitive-roleplay`：研究多轮对话中依据证据改变决定的训练方法；本项目研究角色条件决策的机制与修复，不以训练为主。
- `discussions/2026-11-topic-selection`：上一轮选题中放弃的方向；本项目复用其数据与发现。
