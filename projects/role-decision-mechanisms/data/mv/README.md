# 多视角叙事数据（2026-11-26/27）

带"谁知道什么"真值的自然散文故事，用于方法阶段（外部编译、自蒸馏）的训练、开发与留出测试。构造与质检见 `../../src/build_mv.py`，结果见 EXPERIMENTS_LOG 的"多视角叙事数据"与"多视角数据定稿"两节。

| 文件 | 内容 |
| --- | --- |
| `gen_prompt.md` | 生成规格（Sonnet 5.5 子 agent）：段落、`carries`、7 种访问路线、探针格式 |
| `assign.json` | 64 份体裁 × 文体分配（每份一个 agent，8 个故事） |
| `qc_prompt.md` | 盲审规格（看不到作者答案） |
| `qc_key.jsonl` | 每个探针的作者答案（knows、with_letter、route） |
| `qc_sonnet.jsonl` | 第一审员 Sonnet 5.5 的盲审 |
| `qc_step5.jsonl` | 第二审员 step-5 的盲审（36 条接口失败未计入） |
| `mv_clean.jsonl` | 最终集：512 个故事，只保留两位审员都与作者一致、且无显式标签的 2,493 个探针 |
| `mv_split.json` | 按生成批次的划分：train / dev / test = 45 / 9 / 10 批，探针 1,781 / 340 / 372。**test 留出，不在其上调任何东西** |

每个故事的字段：`segments`（`sid`、`text`、`carries`）、`events`（每个角色的 `access.route` 与 `evidence_sid`）、`probes`（问题、知情 / 不知情两个选项、`correct`）。某角色的干净视图 = 删去所有 `carries` 含该角色不知道的事件的段落（`build_mv.view`）。
| `flip_prompt.md` | 访问反事实对的编辑规格（Sonnet 5.5 子 agent） |
| `flips.jsonl` | 访问反事实对：1,674 处（train 1,405、dev 269），每条含编辑后的完整故事、该角色的干净视图、翻转后的路线与正确答案（`src/build_flip.py`） |
