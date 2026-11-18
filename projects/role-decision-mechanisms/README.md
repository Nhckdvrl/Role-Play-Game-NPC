# role-decision-mechanisms：NPC 的知识、经历与人设如何转化为决策

> 状态（2026-11-18）：E1–E40 已完成并整理，暂停新实验。**总览见 [SUMMARY.md](SUMMARY.md) 第 0 节**，论证主线见 [ARGUMENT_DRAFT.md](ARGUMENT_DRAFT.md)，全部实验见 [EXPERIMENTS_LOG.md](EXPERIMENTS_LOG.md)。

核心问题：NPC 的身份、知识边界、价值与经历，如何（以及为何没有）转化为它的行动与对话？失败时模型内部发生了什么？怎样修复？

一句话结论：NPC 能推出“我知道什么、我在乎什么”，但它的行动不经过这些推断。
- 知识边界的说明只有出现在信息**之后**才进入决策（11 个模型、2 个数据集），而判断不论位置都会用它。
- 自身经历几乎不进入决策，与位置无关。
- 设计者给出的人设则稳定进入决策。
- 最稳的修复是读取侧删除：用强模型判断“NPC 是否知道”，删去判为不知道的内容。

| 文件 | 内容 |
| --- | --- |
| [SUMMARY.md](SUMMARY.md) | 阶段总结：第 0 节总览（现象、失败位置、修复、NPC 系统建议、证据强度、下一步）；第 1–3 节早期结果详述 |
| [ARGUMENT_DRAFT.md](ARGUMENT_DRAFT.md) | 论证主线：主张、证据链、替代解释、与文献的关系、候选贡献、开放问题 |
| [EXPERIMENTS_LOG.md](EXPERIMENTS_LOG.md) | 全部实验的设计、数字与更正，按时间顺序 |
| [DATA.md](DATA.md) | 数据来源、版本、dev / test 划分与已知问题 |
| [LITERATURE_SYNTHESIS.md](LITERATURE_SYNTHESIS.md) | 精读后的整体认知与文献对应 |
| [reading_notes/](reading_notes/) | 逐篇精读笔记；05 号文件是第三轮及之后的阅读 |
| [DIRECTION.md](DIRECTION.md) | 用户与 Gemini 讨论得出的研究方向说明（原文存档，2026-11-11） |
| [results/](results/) | 各实验的汇总输出（分析脚本的打印结果） |
| [src/](src/README.md) | 数据构造、打分、生成、机制实验与分析脚本；`src/launch/` 为集群启动脚本，`src/prefill/` 为各模型的作答前缀 |
| [data/](data/) | 人工盲审材料（未完成） |

## 复现

- 环境：集群 `~/miniconda3/envs/verl-clean`（vLLM 0.11，Qwen3 / Llama / Gemma / Mistral / Phi）；Qwen3.5 需要 `fgvd` 环境，并用 `src/score_abcd_main.py` 入口（新版 vLLM 以 spawn 启动子进程，需要 `__main__` 保护）。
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

与其他工作的边界：
- `projects/reason-sensitive-roleplay`：研究多轮对话中依据证据改变决定的训练方法；本项目研究角色条件决策的机制与修复，不以训练为主。
- `discussions/2026-11-topic-selection`：上一轮选题中放弃的方向；本项目复用其数据与发现。
