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
