# 知识库更新记录

- 2026-11-29：建立知识库。
  - **原因**：领域认知散落在各项目的阅读笔记、选题讨论和 ROADMAP 里，只存在于上下文中，没有按领域结构维护。用户要求参照 data-centric RSI 的知识库补建。
  - **原始稿**：由已有笔记重组。R2（评测与数据）、R3（知识边界与 ToM）、R4（机制）、R5（训练与控制）是子 agent 写到一半的产物，任务因成本被叫停后保留为原始稿。R1（角色扮演系统）未写，02 暂依据 ROADMAP 与选题阶段的综合。
  - **主笔写成**：00–07、`findings/`、`methods-playbook.md`。
  - **本地原文**：161 篇，从会话临时目录迁到 `~/rp_mech/kb_papers/`，见 `papers/INDEX.md`。
  - **资料缺失**：选题阶段的论文全文（`~/rp_read`）与声音实验数据（`~/rp_voice`）在当前节点上已不存在，只有笔记。
- 2026-11-29：首版 00–07 的事实主要取自原始稿与 findings。原始稿与原笔记的深度标记沿用，未逐条重核；标 [核] 的是外部意见轮次中读全文核查过的。
- 2026-11-29：补 `raw/R1_roleplay_systems.md`（Sonnet 子 agent，只依据已有笔记重组，约 110 个系统与论文）。
  - 应用了 ROADMAP §17 的更正（RoleLLM 是 ACL 2024 Findings、SOTOPIA-π 不是策略梯度、HER 的提升不全来自 RL 等）。
  - 引入 [全文\*] 标记：选题阶段称精读、但笔记未逐篇标注的条目。
  - 记录的笔记间冲突：RoleCDE"价值脱钩"（09 / ROADMAP 当作稳健结论，我们的复查显示主要来自人设矛盾，两说并存）；思考是否有益（未定）；ArcANE 分数在两处语境不同。
  - 02、04、07、README 已同步。
- 2026-11-29：Gemma 最终配方与 Qwen 最终配方种子 2 的 diag6 结果：视角选择修复跨家族成立（Gemma 出戏世界 .56 → .95）。findings、04、06 同步；讨论稿 DISCUSSION_2026-11-29b 按知识库重写。
- 2026-11-29：第十轮外部意见后的文献核查（08k）。更正人类时序证据：Gilbert 1990 研究 2 中位置无效应，Gilbert 1993 不是位置操纵，Ecker 2010 不是时序对照；01（D9）、05 已改。证据等级定义统一（[D+] = 开发数据 ≥ 2 个家族，种子另注）。
- 2026-11-29 晚：Freeze 2 测试运行，M1–M4 在两个家族上全部通过。findings、04、06 中的训练结论升为 [T]；记录残余弱点（JSON 第一人称包装下的世界问题）。
- 2026-11-29 深夜：JSON 残余的因子诊断（diag8，探索性）：原因是身份线索的位置（故事之后、紧挨问题），不是 JSON 格式。findings 第 5、7 节同步。
- 2026-12-05：第十二轮外部评审（Claude Fable 3/6，GPT 4/6）后的补充分析：选择正确率（含按格式拆分）、真信念单元、自由作答、开启思考、C3 词汇对照。findings 第 5 节同步。论文按 ICML 正式稿重写（标题 Learning to Act Is Not Learning When）。

- 2026-12-06 role-decision-mechanisms: added post-review round (three seeds, format/story controls, natural-narrative two-way test) to findings §5.x.
