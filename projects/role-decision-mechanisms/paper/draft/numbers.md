# 正文数字出处（逐条核对；改动正文数字时同步更新）

| 正文位置 | 数字 | 出处 |
|---|---|---|
| 摘要、引言 P3、finding 1 | 依赖比 0.81–1.02 | results/freeze1_test_2026-11-29.txt，C1 各模型 unseen/seen：最低 Qwen3.5 sem .81，最高 Llama prior 1.02 |
| finding 1 | 四个模型中旁观者效应 0.10–0.41 | Freeze 1 C3 search drop：Mistral .10、Qwen3-8B .19、HER .34、Gemma .41（Llama .07、Qwen3.5 .02 不在此范围） |
| finding 1 | 屏蔽与删除相差 ≤ 0.02 | Freeze 1 C4：Qwen lex .08 vs .07，prior TV .07 vs .06，prior share .80 vs .78；Gemma .05/.05，.01/.01，.98/.98 |
| finding 2 | 选择性差 0.30 / 0.62 | results/freeze2_test_2026-11-29.txt 第 179、261 行（M1 lex） |
| finding 3 | 0.74 vs 0.92；0.66 vs 0.89 | freeze2_verdict 输出：M2a under（Qwen action 三种子 act p1 .739 / p3 .921；Gemma construct .661 / .887） |
| finding 3 | 世界 0.43 / 0.45 vs 底座 0.85 / 0.93 | M2a over：Qwen wrapdiv .431 vs .851；Gemma action .454 vs .927 |
| finding 4 | 行动 0.86–0.94；世界 0.86–0.91；信念 0.80–0.94 | M2b：Qwen final .861/.861、.897/.863、.804/.833；Gemma .942、.905、.935 |
| 摘要、finding 4 | KNP 泄漏降 40% / 62% | M3：Qwen final rel .40（两种子），Gemma final rel .62 |
| finding 4 | JSON 第一人称世界 0.55–0.63 | analyze_freeze2 逐包装：final json-p1 world0/world1 均值 Qwen s1 .556、s2 .546、Gemma .625 |

## ICML 初稿 v1（`../icml/main.tex`）新增数字的出处

| 正文位置 | 数字 | 出处 |
|---|---|---|
| 3.1 | 依赖比 0.81–1.02；看不到 − 干净视图 0.15–0.93；Llama 看得到 0.16–0.36、比值 0.94–1.02 | Freeze 1 C1 各模型行 |
| 3.1 | 先验信念选择 Qwen .58 / .79，Gemma .57 / .98 | Freeze 1 C4 prior share full / view |
| 3.1 | MV 选择性 0.02–0.07，参考 0.09–0.31，比例 10–26%，Gemma P 26% [17, 34] | Freeze 1 C5 各行 |
| 3.2 | 访问说明 .30–.51，认知说明 .01–.05，差 .29–.49；Llama .07 | Freeze 1 C2（Llama、Qwen3、Gemma、Mistral、Qwen3.5、HER） |
| 3.2 | 旁观者 search 下降 .19 / .41 / .10 / .34；Llama .07，Qwen3.5 .02；tell −.04 到 .21 | Freeze 1 C3 |
| 3.3 | 屏蔽：Qwen lex .84 → .07（view .06），prior .56 → .06（.06），share .58 → .81（.79）；Gemma .98 → .05，.77 → .01，.57 → .98 | Freeze 1 C4 |
| 4.2 | 底座 lex 选择性 .00；行动 .21–.52（Qwen 三种子）/ .68；认知 .04–.10 / .06；差 .30、.62；prior .16 / .31，sem .10 / .14 | Freeze 2 analyze 各检查点 M1 行与 "M1 action − construct" 汇总行 |
| 4.3 | 底座行动 .47 / .55，第一 / 第三人称 .39 / .55、.39 / .72；Qwen action s1 第一人称 .62–.68 vs 第三人称 .89–.94 | Freeze 2 analyze act_FB 行 |
| 4.3 | wrapdiv 行动 .94 / .95；世界第一 / 第三人称 .18 / .69；Gemma action .16 / .75；底座世界 .85 / .86、.93 / .93；gmixgold 世界 .42 / .43；Qwen action 种子世界下降 .14–.37 | Freeze 2 analyze world_FB 行 |
| 4.4 | final 出戏 / 叙述者 .90 / .90、.87 / .86、.89 / .92；信念比底座高 .47–.50；无知偏离底座 .30 / .41；M2c 行动降 .06–.07 / .01；wrap3 .93 / .91 / .88；Qwen final JSON 行动 .76–.82 | freeze2_verdict 输出与 analyze 行 |
| 4.5 | 只用合成数据的组 KNP 泄漏 .15–.17 / .19–.20，MV .04–.12；natural only 行动 .56 / .79 | analyze M3、M4、act_FB 行（action 三种子、construct 三种子、wrapdiv、wrap3；Gemma action、construct、wrapdiv） |
| 4.5 | JSON 第一人称世界 final .56 / .55 / .62，底座 .81 / .93，其余七个包装 .84–.97；Qwen 单任务组在该包装 .09–.43 | analyze world_FB 逐包装 |
| 4.5、附录 G | 位置效应 .31 / .49 / .42（JSON you）、.16 / .46 / .35（text you）、focal .09–.39；底座 ≤ .03；所有训练检查点 .09–.61；格式效应（前置）≤ .02 | `results/diag8_json_residual_2026-11-29.txt`；附录表格由 `src/table_diag8.py` 生成 |


## 附录（`../icml/main.tex` 附录 A–E、G）

| 位置 | 数字 | 出处 |
|---|---|---|
| 附录 A | Freeze 1 规约最后修改 01:00:41，首个测试输出 02:21:43（约 80 分钟后），结果 06:47，与结果一起提交（173bc87） | `ls --time-style=full-iso` 文件时间；`git log` |
| 附录 A | Freeze 2 规约提交 2126875（18:39），结果 93cf6f3（20:03）；阈值校准 .15 → .20、.80 → .70 | `git log`；FREEZE2_PROTOCOL.md 第 5、7 节 |
| 附录 A 表 | 测试文件 sha256 前 16 位 | FREEZE1_PROTOCOL.md、FREEZE2_PROTOCOL.md 第 7 节 |
| 附录 B | 30 个故事族（场景 4–6 × 10 组人名）；MV 512 个故事、2,493 个探针；KNP-dev 165 / KNP-test 329 | test1.jsonl 的 fid 计数；AI_USE_LOG；knowledge/03 |
| 附录 C、D 表 | 全部数字 | `src/table_freeze1.py`、`src/table_freeze2.py` 从结果文件生成（`../icml/tables/`） |
| 附录 E | 训练池 67,200 / 33,600 + 4,200 / 100,800 + 33,600 / 12,744 / 33,600 / 33,600；Qwen 约 45 分钟、Gemma 约 75 分钟 | `~/rp_mech/traincog/train_items*.jsonl` 计数；`run_*/train.log` 第 700 步耗时 2605 s / 4068 s |
| 附录 F、H | 开发集分析的全部数字 | `appendix_dev_sources.md`（逐项 file:line 出处，Sonnet 子 agent 只读提取，主笔逐条核对后写入） |

## ICML 正式稿（2026-12-05）

正文只保留描述性数字，其余都在由脚本生成的表与图中：

| 位置 | 出处 |
|---|---|
| 表 1（注释的作用） | `src/table_notes.py`：Freeze 1 C2、C3 与 `results/c3_control_2026-12-05.txt` |
| 表 2（行动 vs 信念监督的选择性） | `src/table_m1.py`：Freeze 2 analyze 的 M1 行 |
| 表 3（留出格式主结果） | `src/table_main.py`：Freeze 2 analyze、`diag7_joint_tb`、`freeform` |
| 图 1 底部选择正确率范围 | 表 3 中各组均值的范围 |
| 图 3–6 | `figs/fig_partA.py`、`fig_partB.py`、`fig_format.py`、`fig_transfer.py`，均直接读结果文件 |
| 正文 40% / 62%（KNP） | Freeze 2 verdict M3 rel |
| 正文“真信念单元三类问题都高于 0.9” | `results/diag7_joint_tb_2026-12-05.txt` TB 行（训练组 .94–.97） |
| 附录表 | `src/table_freeze1.py`、`table_freeze2.py`、`table_selection.py`、`table_c3ctrl.py`、`table_freeform.py` |
