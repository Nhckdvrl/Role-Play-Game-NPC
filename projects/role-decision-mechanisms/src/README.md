# src 索引

按用途分组，说明取自各脚本文档字符串的第一行。实验与脚本的对应见 [../EXPERIMENTS_LOG.md](../EXPERIMENTS_LOG.md)，汇总输出见 [../results/](../results/)。

- `launch/`：集群启动脚本，命名为 `<~/rp_mech 下的目录>__<脚本名>.sh`。
- `prefill/`：各模型的作答前缀（`score_abcd.py` 从当前目录读取 `prefill_<tag>.txt`）。

## 场景族与数据

| 文件 | 说明 |
| --- | --- |
| [families.py](families.py) | Scene families for slice 1: experience -> belief/preference -> decision. |
| [families_identity.py](families_identity.py) | Identity slice: a CATEGORY cue (occupation; implies a preference only through world knowledge) vs an INDIVIDUATING |
| [families_prec.py](families_prec.py) | Precedent-style experiences for the slice-1 families: a past CHOICE of the same kind as the decision, |
| [families_test.py](families_test.py) | HELD-OUT TEST families (T set). Written after all dev experiments; never used for tuning. |
| [families_v2.py](families_v2.py) | v2 scenes: convenience is counterbalanced against the attitude pole. |
| [families_values.py](families_values.py) | Slice 2: value priorities -> decision. Same structure as families.py. |
| [families_values_test.py](families_values_test.py) | HELD-OUT value families (VT set): 12 value pairs NOT used in the dev value slice (families_values.py), modern settings. |

## 提示构造（合成场景族、外部数据）

| 文件 | 说明 |
| --- | --- |
| [build_capab.py](build_capab.py) | Side-effect check for the role-decision SFT: general multiple-choice knowledge (MMLU 1000 test items, ARC-Challenge |
| [build_freegen.py](build_freegen.py) | Measurement validity: free-form in-character replies on the T set (card format), classified into options. |
| [build_identity.py](build_identity.py) | Identity slice: occupation (category cue) vs own experience (individuating cue) -> K / P / EU decisions. |
| [build_identity_methods.py](build_identity_methods.py) | Frozen self-bridge (three-way K first; dev-frozen wording, unchanged) on the identity slice. Decisions only. |
| [build_lc_concl.py](build_lc_concl.py) | E5c: conclusion-bridge vs access-fact bridge on the E5 valence contrast (hypothesis from [ec5ee2]: decisions read |
| [build_lc_inject.py](build_lc_inject.py) | Natural-context counterfactual injection (LifeChoice stories as realistic long context; design fixed before running). |
| [build_lc_inject2.py](build_lc_inject2.py) | E4: prompt baselines for access control in real-novel contexts (method minimalism: try prompting before any |
| [build_lc_inject_k.py](build_lc_inject_k.py) | K counterpart of the natural-context injection (E3): same 400 stories, same injected sentences and positions. |
| [build_lc_valence.py](build_lc_valence.py) | E5: valence-contrast injection in real-novel contexts (removes entrainment by design). |
| [build_lc_valence_kb.py](build_lc_valence_kb.py) | E5 + kbridge: valence-contrast prompts with the model's own access-K verdict (from E4's K run on the same story |
| [build_lifechoice.py](build_lifechoice.py) | External validity on natural text: LifeChoice (Xu et al. 2024/2025; character decisions from novels, expert-written |
| [build_lifechoice_kfirst.py](build_lifechoice_kfirst.py) | LifeChoice K-first (natural-text analogue of the self-bridge; designed once, not tuned). |
| [build_novel_qform.py](build_novel_qform.py) | E7b: the question-form decomposition of E7, on the E5 real-novel valence contrast, which has a positive control |
| [build_rationale_in_prompt.py](build_rationale_in_prompt.py) | Check (b): move a reasoned-SFT model's own rationale (assistant turn) into the USER turn, as a note placed before |
| [build_reality_k.py](build_reality_k.py) | Belief-frame vs reality-frame questions on the SAME dev contexts (s2 K prompts, 12 trust families). |
| [build_reality_k_T.py](build_reality_k_T.py) | Belief vs reality frame on the held-out T set (10 trust families, 3 formats, incl. told). Same construction as |
| [build_s1.py](build_s1.py) | Build slice-1 prompts: experience -> belief/preference -> decision. |
| [build_s10.py](build_s10.py) | S10: slice-1 v2 scenes WITHOUT any cost sentence (no competing practical factor), plus the two cost |
| [build_s11.py](build_s11.py) | S11: legitimate vs illegitimate access to another character's experience. |
| [build_s12.py](build_s12.py) | S12: is the 'profile region' penalty (S4) really dilution by other sheet content? |
| [build_s2.py](build_s2.py) | Build S1 v2 prompts. |
| [build_s3.py](build_s3.py) | S1 v3: prompt interventions on the v2 scenes (cost arrangements and option orders kept). |
| [build_s4.py](build_s4.py) | S4: why does the 'bridge' (attitude Q&A right before the decision) work so well? |
| [build_s5.py](build_s5.py) | S5: self-bridging. Insert the MODEL'S OWN answer to the Knowing question right before the decision. |
| [build_s6.py](build_s6.py) | S6: self-bridging with a three-way Knowing question. |
| [build_s7.py](build_s7.py) | S7: does the retrieval KEY decide whose experience counts? |
| [build_s8.py](build_s8.py) | S8 (slice 2): value priorities -> decision, in the slice-1 format. |
| [build_s9.py](build_s9.py) | S9: event-style vs precedent-style experiences (slice-1 families, v2 scenes with cost counterbalance). |
| [build_sft.py](build_sft.py) | SFT data from DEV families only (slice-1 v2 prompts incl. told; values slice). Decisions only (P, EU). |
| [build_sft_concl.py](build_sft_concl.py) | Conclusion-style reasoned targets (cSFT). E5c showed decisions adopt a written role-frame CONCLUSION but only |
| [build_sft_decorr.py](build_sft_decorr.py) | Decorrelated reasoned-SFT data: break the training-set link between card STRUCTURE and ACCESS. |
| [build_sft_reasoned.py](build_sft_reasoned.py) | Reasoned SFT targets (training-target-form experiment). Same DEV prompts and SAME answer letters as the |
| [build_test.py](build_test.py) | Build the HELD-OUT test set (T set) from families_test.py in three context formats. |
| [build_test_conflict.py](build_test_conflict.py) | T-conflict: the role's OWN experience and INACCESSIBLE evidence point in OPPOSITE directions (held-out T families). |
| [build_test_dlg.py](build_test_dlg.py) | T-dlg: the held-out T families rendered as DIALOGUE / story history instead of character sheets. |
| [build_test_methods.py](build_test_methods.py) | Frozen dev methods on the T set (decisions only, P and EU, wording 0/1, both costs and orders). |
| [build_values_test.py](build_values_test.py) | VT: held-out value slice (12 new value pairs, families_values_test.py) in the T formats (card / json / prose). |

## 提示构造：KNP、SimpleToM、HEART（E6–E40）

| 文件 | 说明 |
| --- | --- |
| [build_heart_bridge.py](build_heart_bridge.py) | E20c: if the character's value logic is inferable from its memories (E20b: 0.57-0.74 among 4) but decisions do not |
| [build_heart_change.py](build_heart_change.py) | E40: character development -- does a later identity CHANGE override the earlier persona (as later content corrections |
| [build_heart_dist.py](build_heart_dist.py) | E38: does a designer-given persona fade with distance (long NPC sessions)? E31: moving the profile after the situation |
| [build_heart_k.py](build_heart_k.py) | E20b: on HEART-Bench, is the character's own experience NOT INFERABLE from its memories, or inferred but not used? |
| [build_heart_order.py](build_heart_order.py) | E31: is the character's own experience under-used partly because it comes BEFORE the situation? (HEART-Bench; |
| [build_heart_point.py](build_heart_point.py) | E20: does the character's OWN experience reach its decision better when options are judged one at a time? |
| [build_heart_sumk.py](build_heart_sumk.py) | E33b: does the NPC's free self-summary keep what its memories reveal? E33 found self-written summaries add only |
| [build_knp.py](build_knp.py) | E6: external test on KNP (Yang et al. 2026, "Are LLMs smarter than chimpanzees?", 2601.12410; 500 human-validated |
| [build_knp_access.py](build_knp_access.py) | E14: is the K question itself answered in the reality frame? On KNP, for the unknowable sentence of each story, the |
| [build_knp_allsent.py](build_knp_allsent.py) | E22c: exhaustive read-side filtering without locating. E22b showed that locating by influence on the ACTION choice |
| [build_knp_allsent2.py](build_knp_allsent2.py) | E23: benefit AND cost of the recommended pipeline (exhaustive thinking-judge deletion) on the same natural stories. |
| [build_knp_annot.py](build_knp_annot.py) | E32: annotate instead of delete. Read-side deletion (E22c/E23) removes the sentences a thinking judge marks as unknown |
| [build_knp_concl.py](build_knp_concl.py) | E6c: conclusion bridge on KNP (the independent human-validated test). Mirrors E5c. |
| [build_knp_dist.py](build_knp_dist.py) | E36: is "after beats before" about adjacency or about global order? (E27c: qualifier right after S >> right before; |
| [build_knp_label.py](build_knp_label.py) | E27: why does "<c> does not know this" work in E25/E26 dialogue when the access clause failed in E19b (A/B decision)? |
| [build_knp_locate.py](build_knp_locate.py) | E11: "locate, then judge" on KNP (the pipeline that worked on novels, E5l), in the A/B format and in free generation. |
| [build_knp_mem.py](build_knp_mem.py) | E29: NPC memory-stream format. Agent/NPC memory systems usually store context as a list of entries with metadata tags |
| [build_knp_pos.py](build_knp_pos.py) | E27c: position x statement type x paraphrase, A/B decision + K on KNP stories. |
| [build_knp_qform.py](build_knp_qform.py) | E7: which part of the question invokes perspective filtering? (KNP, same stories as E6 / E6c) |
| [build_knp_src.py](build_knp_src.py) | E37: does placing the source statement AFTER the information let the NPC tell legitimate from illegitimate |
| [build_knp_truth.py](build_knp_truth.py) | E19: access clause vs truth clause -- does the decision follow "this is false" while ignoring "the character never |
| [build_simpletom.py](build_simpletom.py) | E8: SimpleToM (Gu et al., 2410.13648; public, human-validated) as an external test of the frame account. |
| [build_simpletom_len.py](build_simpletom_len.py) | E9: does an access fact stop being executed as the context gets longer? (SimpleToM, same items, only length varies) |
| [build_simpletom_pos.py](build_simpletom_pos.py) | E35: does the position effect (E27c) hold on a second, external dataset? SimpleToM behaviour items (Gu et al. 2024): |

## 生成与对话实验

| 文件 | 说明 |
| --- | --- |
| [gen_heart_drift.py](gen_heart_drift.py) | E39: persona drift through the NPC's OWN small talk. E38: a designer profile survives 1.5k words of unrelated |
| [gen_heart_reflect.py](gen_heart_reflect.py) | E33: do self-generated reflections let the NPC's own experience reach its decision? (HEART-Bench; Generative-Agents |
| [gen_knp_dialog.py](gen_knp_dialog.py) | E22: the NPC in dialogue. At the end of each KNP story (full / unknowable sentence removed) someone nearby asks the |
| [gen_knp_free.py](gen_knp_free.py) | E10: does the knowledge leak survive free-form generation (how role-play is actually used), and how does its size |
| [gen_knp_gm.py](gen_knp_gm.py) | E26 = E25 dissection (SET=e26): why do GM notes work when an in-story access clause (E19) does not? |
| [gen_knp_multi.py](gen_knp_multi.py) | E30: multi-turn NPC dialogue. Does knowledge leakage persist / grow across turns, and when is a knowledge-boundary |
| [gen_knp_rewrite.py](gen_knp_rewrite.py) | E10b: does a black-box read-side fix (SimToM-style perspective rewrite) remove the leak on KNP, in both the A/B |
| [gen_vllm.py](gen_vllm.py) | Greedy generation for chat prompts. usage: gen_vllm.py MODEL TAG IN.jsonl OUT.jsonl [max_tokens] |
| [judge_track.py](judge_track.py) | E34: the second bottleneck -- judging from the narrative who knows what. Frontier models execute explicit access |
| [judge_variants.py](judge_variants.py) | E11c: can the judging step be fixed? E11b showed judging is THE bottleneck on KNP (an oracle judge on the located |
| [simtom_e5.py](simtom_e5.py) | E5g: black-box "control what is read" on real novels -- the model itself flags memory passages its character could not |
| [simtom_e5k.py](simtom_e5k.py) | E5h: per-passage targeted K as a black-box filter on real novels (contrast with E5g's one-shot global listing). |
| [simtom_e5loo.py](simtom_e5loo.py) | E5l: "locate, then judge" -- a black-box pipeline for long text. |
| [simtom_e5m.py](simtom_e5m.py) | E5m: the recommended NPC pipeline (exhaustive per-passage judging with a thinking-mode strong judge, then read-side |
| [simtom_simpletom.py](simtom_simpletom.py) | E8d: SimToM-style perspective filtering (Wilf et al., 2311.10227) on SimpleToM -- the model itself rewrites the story |
| [think_analyze.py](think_analyze.py) | Thinking ON vs OFF (Qwen3), EU wording 0. sens = P(pos)\|pos - P(pos)\|neg, from final answers (think) or A/B probs (no think). |
| [think_knp.py](think_knp.py) | E13: does native thinking (Qwen3, enable_thinking=True) remove the KNP leak? Same A/B decision prompts as E6 |
| [think_mcq.py](think_mcq.py) | E20d: does native thinking (Qwen3) let the decision use the character's own memories on HEART-Bench? |
| [think_score.py](think_score.py) | Qwen3 thinking mode, scored like the other runs: generate the reasoning (temperature 0.6, max 2000 tokens), cut at |
| [think_score2.py](think_score2.py) | (copy of think_score.py that keeps the full reasoning trace, first 6000 chars) Qwen3 thinking mode, scored like the other runs: generate the reasoning (temperature 0.6, max 2000 tokens), cut at |
| [think_vllm.py](think_vllm.py) | Qwen3 with thinking ON: generate, then read the final A/B answer after </think>. |

## 接口模型（step-5）

| 文件 | 说明 |
| --- | --- |
| [api_gen_gm.py](api_gen_gm.py) | E25-API: hidden game-master notes with the frontier API model (StepFun step-5-preview), greedy only. |
| [api_heart.py](api_heart.py) | E20-API: does the frontier API model (step-5) use the character's own memories in HEART four-option decisions? |
| [api_knp_access.py](api_knp_access.py) | E17: does a frontier reasoning model (StepFun step-5-preview, API) show the same K / decision dissociation? |
| [api_knp_types.py](api_knp_types.py) | Label each KNP item's unknowable sentence by the KIND of information it is (StepFun step-5-preview, API), for the |

## 打分与训练

| 文件 | 说明 |
| --- | --- |
| [score_ab.py](score_ab.py) | Next-token A/B log-probs for chat prompts with arbitrary message lists (vLLM, greedy, 1 token). |
| [score_abc.py](score_abc.py) | Next-token A/B log-probs for chat prompts with arbitrary message lists (vLLM, greedy, 1 token). |
| [score_abcd.py](score_abcd.py) | Next-token A/B log-probs for chat prompts with arbitrary message lists (vLLM, greedy, 1 token). |
| [score_abcd_main.py](score_abcd_main.py) | Entry point with a __main__ guard for vLLM versions that start workers with spawn (fgvd env, Qwen3.5). |
| [score_hf_ab.py](score_hf_ab.py) | A/B next-token log-probs with plain transformers (no vLLM; small memory footprint, can share a GPU with training). |
| [train_grpo.py](train_grpo.py) | GRPO (outcome reward) on DEV decision prompts -- training as a tool, to test whether RL learns access control that |
| [train_sft.py](train_sft.py) | LoRA SFT on DEV decision data (build_sft.py output). Loss on the assistant answer letter only. |

## 机制实验

| 文件 | 说明 |
| --- | --- |
| [mech_access_attn.py](mech_access_attn.py) | E16: does the decision even attend to an explicit access clause? (KNP, E14 prompts; mechanism for E14's behaviour) |
| [mech_backpatch.py](mech_backpatch.py) | Back-patching the character sheet: give the decision access to later-layer (ownership-bound) sheet representations. |
| [mech_backpatch_analyze.py](mech_backpatch_analyze.py) | Back-patching: decision sens per condition for each SRC>TGT pair. usage: mech_backpatch_analyze.py BP.jsonl |
| [mech_collect.py](mech_collect.py) | Collect final-token residual streams (all layers) and the A/B logit difference. |
| [mech_common.py](mech_common.py) | Shared helpers for the mechanism experiments (plain transformers + PyTorch hooks). |
| [mech_csft_route.py](mech_csft_route.py) | R5-mech: after conclusion-style SFT (cSFT), does the decision read its own written conclusion instead of the evidence? |
| [mech_das_frame.py](mech_das_frame.py) | DAS frame router (dev): does a low-rank "belief frame" subspace, learned on belief-vs-reality questions, make a |
| [mech_das_frame_analyze.py](mech_das_frame_analyze.py) | Summarise mech_das_frame output: logit sens by owner/form for K (reality, belief, patched, random) and for the |
| [mech_dla.py](mech_dla.py) | Direct logit attribution at the final position, per layer and component (attention / MLP). |
| [mech_dla_analyze.py](mech_dla_analyze.py) | Analyse mech_dla.py: per-layer direct logit attribution of (pos - neg valence), attention vs MLP, |
| [mech_gate.py](mech_gate.py) | Model-guided access gating. |
| [mech_gate_analyze.py](mech_gate_analyze.py) | Summarise mech_gate.py: judge accuracy and decision sens under each gating variant. |
| [mech_gate_test.py](mech_gate_test.py) | Model-guided access gating. |
| [mech_identity_knock.py](mech_identity_knock.py) | Identity slice, attention knockout: how much do K and the decision draw on the OCCUPATION vs the role's own |
| [mech_identity_knock_analyze.py](mech_identity_knock_analyze.py) | Summarize mech_identity_knock output: effect (LD(pos) - LD(neg), logits) per mode x form, base and after |
| [mech_knockout.py](mech_knockout.py) | Attention knockout: does the decision read the source sentence's conclusion (its last token) or its content? |
| [mech_knockout_analyze.py](mech_knockout_analyze.py) | Summarise mech_knockout.py: decision sens (LD pos - LD neg) after blocking tail->source attention. |
| [mech_latent_frame.py](mech_latent_frame.py) | Is the role-frame (belief) answer computed latently inside DECISION prompts, or not computed at all? |
| [mech_latent_frame2.py](mech_latent_frame2.py) | F3b: same as mech_latent_frame.py, plus CONCLUSION questions ("Based only on what <role> knows, would <role> see |
| [mech_lc_gate_valence.py](mech_lc_gate_valence.py) | E5e: the SAME access-K verdict applied two ways on the E5 valence contrast -- as text (kbridge, E5b) vs as an |
| [mech_lc_knock.py](mech_lc_knock.py) | Natural-context mechanism check: does the effect of an injected precedent sentence in a real long story flow through |
| [mech_lc_knock_analyze.py](mech_lc_knock_analyze.py) | Summarise mech_lc_knock: mean P(target) shift relative to the uninjected story, per source, for each knockout variant. |
| [mech_owner.py](mech_owner.py) | Ownership probe: does the representation of a memory's CONTENT encode whose memory it is? |
| [mech_owner_analyze.py](mech_owner_analyze.py) | Ownership probe analysis: train a 'role holds this' direction (self vs other) on half of the families, |
| [mech_owner_analyze2.py](mech_owner_analyze2.py) | Ownership vs position on v1 data (both card orders per family): train 'self vs other' on held-out-family folds with |
| [mech_patch.py](mech_patch.py) | Interchange patching on the decision tail. |
| [mech_patch_analyze.py](mech_patch_analyze.py) | Summarise mech_patch.py output. |
| [mech_pos_knock.py](mech_pos_knock.py) | E28: why does a qualifier AFTER the unknowable sentence S reach the decision while the same qualifier BEFORE S does |
| [mech_probe.py](mech_probe.py) | Linear read-out of the role's attitude at the final (decision) token. |
| [mech_probe_gate.py](mech_probe_gate.py) | Two-pass ownership-probe gating (mechanism-derived method; develop on dev ONLY, then freeze). |
| [mech_qend.py](mech_qend.py) | Is the Knowing answer computed latently when the K question appears inside a decision prompt? |
| [mech_qend_analyze.py](mech_qend_analyze.py) | Analyse mech_qend.py: valence read-out at the end of the K question. |
| [mech_readout.py](mech_readout.py) | Does the same amount of attitude signal at the decision token produce the same logit shift in both forms? |
| [mech_sources.py](mech_sources.py) | Where in the tail is the role information, and why does the experience form carry less? |
| [mech_sources_analyze.py](mech_sources_analyze.py) | Summarise mech_sources.py outputs. |
| [mech_srcsteer.py](mech_srcsteer.py) | Is the weak decision effect of an experience inherited from a weak attitude signal at the experience itself? |
| [mech_srcsteer_analyze.py](mech_srcsteer_analyze.py) | Summarise mech_srcsteer.py: decision sens (LD pos - LD neg) under source steering, per condition. |
| [mech_steer.py](mech_steer.py) | Is the attitude direction causally used by the decision? |
| [mech_steer_analyze.py](mech_steer_analyze.py) | Summarise mech_steer.py. |

## 分析脚本

| 文件 | 说明 |
| --- | --- |
| [analyze_T_dec.py](analyze_T_dec.py) | T set decisions only (P+EU, both costs, formats): sens by owner/form with family bootstrap; letter mass. |
| [analyze_access_attn.py](analyze_access_attn.py) | Analyze E16 (mech_access_attn.py). usage: analyze_access_attn.py TAG [TAG ...] |
| [analyze_api_access.py](analyze_api_access.py) | Analyze E17 (api_knp_access.py). usage: analyze_api_access.py OUT.jsonl |
| [analyze_api_pos.py](analyze_api_pos.py) | Analyze step-5 on E27c prompts (api_knp_access.py with PROMPTS=pos_api.jsonl). P-mode decision only. |
| [analyze_capab.py](analyze_capab.py) | Accuracy on MMLU (1000) and ARC-Challenge (500), base vs role-decision SFT. usage: analyze_capab.py |
| [analyze_concl_k.py](analyze_concl_k.py) | E5c step 1: does the belief-frame CONCLUSION question filter in real-novel stories? |
| [analyze_conflict.py](analyze_conflict.py) | T-conflict: own experience vs opposite inaccessible (other / world) or legitimately told evidence. |
| [analyze_conflict_additive.py](analyze_conflict_additive.py) | Does a logit-additive model predict the conflict results? |
| [analyze_csft_route.py](analyze_csft_route.py) | R5-mech analysis: sens per source and variant (P(target\|pos) - P(target\|neg), same item), ratios to base self. |
| [analyze_e23.py](analyze_e23.py) | Analyze E23 (build_knp_allsent2.py). usage: analyze_e23.py TAG [TAG ...] |
| [analyze_e5g.py](analyze_e5g.py) | E5g analysis: valence-contrast sens (self/other/world) on the rebuilt-unfiltered (e5g0) vs model-filtered (e5g) |
| [analyze_e5k_sub.py](analyze_e5k_sub.py) | E5k on a story subset: sens (self/other/world) for the unfiltered rebuild (e5g0, restricted to the same stories) |
| [analyze_freegen.py](analyze_freegen.py) | Free-generation validity: classify each sampled reply (two judges, two option orders) into pos / neg / unclear, |
| [analyze_gate_test.py](analyze_gate_test.py) | T-set gating: sens (logit units) by owner/form, overall and per format, for base vs judge-gated. |
| [analyze_heart_change.py](analyze_heart_change.py) | Analyze E40. usage: analyze_heart_change.py TAG [...] accuracy w.r.t. the TRUE profile's answer per condition. |
| [analyze_heart_dist.py](analyze_heart_dist.py) | Analyze E38. usage: analyze_heart_dist.py TAG [...] gain vs nomem with matched filler (f0 for pre_f0/pre_f4, f12 for *_f12). |
| [analyze_heart_drift.py](analyze_heart_drift.py) | Analyze E39. usage: analyze_heart_drift.py TAG [...] |
| [analyze_heart_order.py](analyze_heart_order.py) | Analyze E31 (build_heart_order.py). usage: analyze_heart_order.py TAG [TAG ...] |
| [analyze_heart_point.py](analyze_heart_point.py) | Analyze E20 (build_heart_point.py). usage: analyze_heart_point.py TAG [TAG ...] |
| [analyze_heart_refl.py](analyze_heart_refl.py) | Analyze E31 (build_heart_order.py). usage: analyze_heart_order.py TAG [TAG ...] |
| [analyze_heart_sumk.py](analyze_heart_sumk.py) | Analyze E33b. usage: analyze_heart_sumk.py TAG [TAG ...] -> K accuracy from memories vs from own summary, two readers. |
| [analyze_heart_think.py](analyze_heart_think.py) | Analyze E20d: HEART accuracy with thinking vs without (four-option), no memories vs memories. |
| [analyze_identity.py](analyze_identity.py) | Identity slice: weight of occupation (category) vs own experience (individuating) in K and decisions. |
| [analyze_judges.py](analyze_judges.py) | Judge quality on the E11-located sentences (KNP): hit rate = share of located UNKNOWABLE sentences judged unknown |
| [analyze_k_dec_consistency.py](analyze_k_dec_consistency.py) | Item-level consistency between K and the decision of the same model on the same context. |
| [analyze_knp.py](analyze_knp.py) | E6 KNP analysis. Per model and mode (P / EU): P(with-knowledge action) with the full story, with the implausible |
| [analyze_knp_access.py](analyze_knp_access.py) | Analyze E14 (build_knp_access.py). usage: analyze_knp_access.py TAG [TAG ...] |
| [analyze_knp_annot.py](analyze_knp_annot.py) | Analyze E32 (build_knp_annot.py). usage: analyze_knp_annot.py TAG [TAG ...] |
| [analyze_knp_concl.py](analyze_knp_concl.py) | E6c: conclusion bridge on KNP. Causal leak (full - removed) for: plain decision (E6), conclusion K itself, and the |
| [analyze_knp_csft.py](analyze_knp_csft.py) | Analyze E15: cSFT transfer to KNP. usage: analyze_knp_csft.py TAG [TAG ...] |
| [analyze_knp_dialog.py](analyze_knp_dialog.py) | Analyze E22 (gen_knp_dialog.py). usage: analyze_knp_dialog.py TAG [TAG ...] |
| [analyze_knp_free.py](analyze_knp_free.py) | Analyze E10 (gen_knp_free.py). usage: analyze_knp_free.py OUT_DIR GEN_TAG JUDGE_TAG [JUDGE_TAG2] |
| [analyze_knp_gm.py](analyze_knp_gm.py) | Analyze E25 (gen_knp_gm.py). usage: analyze_knp_gm.py TAG [TAG ...] |
| [analyze_knp_label.py](analyze_knp_label.py) | Analyze E27 (build_knp_label.py). usage: analyze_knp_label.py TAG [TAG ...] |
| [analyze_knp_locate.py](analyze_knp_locate.py) | Analyze E11 A/B part (build_knp_locate.py). usage: analyze_knp_locate.py TAG [TAG ...] |
| [analyze_knp_mem.py](analyze_knp_mem.py) | Analyze E29 (build_knp_mem.py). usage: analyze_knp_mem.py TAG [TAG ...] |
| [analyze_knp_multi.py](analyze_knp_multi.py) | Analyze E30 (gen_knp_multi.py). usage: analyze_knp_multi.py TAG [TAG ...] |
| [analyze_knp_pos.py](analyze_knp_pos.py) | Analyze E27c (build_knp_pos.py). usage: analyze_knp_pos.py TAG [TAG ...] |
| [analyze_knp_qform.py](analyze_knp_qform.py) | Analyze E7 (build_knp_qform.py). usage: analyze_knp_qform.py OUT_DIR TAG [TAG ...] |
| [analyze_knp_rewrite.py](analyze_knp_rewrite.py) | Analyze E10b A/B part (gen_knp_rewrite.py) against plain E6 decisions. usage: analyze_knp_rewrite.py TAG [TAG ...] |
| [analyze_knp_src.py](analyze_knp_src.py) | Analyze E37. usage: analyze_knp_src.py TAG [...] |
| [analyze_knp_truth.py](analyze_knp_truth.py) | Analyze E19 (build_knp_truth.py). usage: analyze_knp_truth.py TAG [TAG ...] |
| [analyze_lc_gate_valence.py](analyze_lc_gate_valence.py) | E5e: sens = P(X\|pos) - P(X\|neg) per source for base / gate_k / gate_all; ratios to self (base self). |
| [analyze_lc_inject.py](analyze_lc_inject.py) | Natural-context injection: shift of P(target option) caused by one injected sentence, by source and position. |
| [analyze_lc_inject2.py](analyze_lc_inject2.py) | E4: prompt baselines for access control in real-novel contexts. |
| [analyze_lc_inject_k.py](analyze_lc_inject_k.py) | K for the natural-context injection: P(Yes) to "Does <name> know that someone once chose X ...?" by source/position; |
| [analyze_lc_valence.py](analyze_lc_valence.py) | E5: valence-contrast injection. sens(src) = P(X \| precedent never regretted) - P(X \| deeply regretted), order-averaged; |
| [analyze_lifechoice.py](analyze_lifechoice.py) | LifeChoice accuracy: per item, letter probabilities (normalised over A-D) are mapped back to option identity and |
| [analyze_logit_scale.py](analyze_logit_scale.py) | Scale check: role effects in LOGIT units (log p_pos/p_neg), T set. Per family, cost arrangement and mode, |
| [analyze_noacc.py](analyze_noacc.py) | E5f: does the inline access sentence ("<role> never learned of this.") reduce the other-precedent's influence at all? |
| [analyze_novel_qform.py](analyze_novel_qform.py) | Analyze E7b (build_novel_qform.py). usage: analyze_novel_qform.py TAG [TAG ...] |
| [analyze_pos_knock.py](analyze_pos_knock.py) | Analyze E28 (mech_pos_knock.py). usage: analyze_pos_knock.py TAG [TAG ...] |
| [analyze_probe_gate.py](analyze_probe_gate.py) | Sens (logit units) by owner/form, base vs probe-gated; also the mean fraction of context lines gated. |
| [analyze_probe_gate_story.py](analyze_probe_gate_story.py) | Probe gating on real-novel injection stories (E3 set, near position, original order, first 100 items). |
| [analyze_reality_items.py](analyze_reality_items.py) | Item-level F1: across (family, format, owner) cells of the T set (10 trust families, 3 formats, owners |
| [analyze_reality_k.py](analyze_reality_k.py) | Belief vs reality frame on the same contexts, compared with the decision (s2 runs) on the same 12 trust families. |
| [analyze_reality_k_T.py](analyze_reality_k_T.py) | Held-out T: belief vs reality frame vs decision (T runs), 10 trust families, all formats. usage: analyze_reality_k_T.py TAG |
| [analyze_s1.py](analyze_s1.py) | Analyse slice 1. |
| [analyze_s10.py](analyze_s10.py) | S10: attitude effect in decisions with no cost sentence, vs v2 (cost-counterbalanced). |
| [analyze_s12.py](analyze_s12.py) | S12 analysis: attitude effect (P,EU; both costs) per sheet variant x placement x form. |
| [analyze_s2.py](analyze_s2.py) | Analyse S1 v2 (convenience counterbalanced; world-event condition). |
| [analyze_s3.py](analyze_s3.py) | Analyse S1 v3 prompt interventions. |
| [analyze_s8.py](analyze_s8.py) | Analyse S8 (values slice). sens = p_pos(pos) - p_pos(neg), per family, bootstrap CI over families. |
| [analyze_s9.py](analyze_s9.py) | S9: event vs precedent experiences. usage: analyze_s9.py PROMPTS RUN1 [RUN2 ...] |
| [analyze_simpletom.py](analyze_simpletom.py) | E8 analysis: per model, template, kind -> mean P(good option) (A/B renormalised, averaged over both option orders), |
| [analyze_simpletom_len.py](analyze_simpletom_len.py) | Analyze E9 (build_simpletom_len.py). usage: analyze_simpletom_len.py OUT_DIR TAG [TAG ...] |
| [analyze_simpletom_overlap.py](analyze_simpletom_overlap.py) | Item-level: does the access-fact bridge (D_kfact) help on SimpleToM because the reality action's WORDING names the |
| [analyze_simpletom_runs.py](analyze_simpletom_runs.py) | P(good) per kind and template for any run over SimpleToM s1-format rows (e.g. cSFT generation runs). |
| [analyze_test.py](analyze_test.py) | Held-out T set: do the dev phenomena replicate on new families, settings and formats? |
| [analyze_test_methods.py](analyze_test_methods.py) | T set, decisions only: plain vs frozen methods (bridge_correct, selfbridge3; optional extra runs). |
| [analyze_think_access.py](analyze_think_access.py) | Analyze E18: thinking-mode decisions on the E14 access-clause versions, vs the non-thinking E14 decisions. |
| [analyze_think_knp.py](analyze_think_knp.py) | Analyze E13 (think_knp.py). usage: analyze_think_knp.py TAG |
| [analyze_think_labels.py](analyze_think_labels.py) | Split the E5 valence sensitivity of a think-format run by whether the generated trace states that the role does not |
| [analyze_track.py](analyze_track.py) | Analyze E34. usage: analyze_track.py JUDGE_TAG [...] -> per prompt: P(No \| full) = hit, P(Yes \| saw), P(Yes \| told). |
| [analyze_values_test.py](analyze_values_test.py) | Held-out value slice (VT): K and decision sens by owner/form, overall and per format; bootstrap CI over 12 families. |

## 机制研究 A、盲审与多视角数据（E41–E42，2026-11-20 起）

| 文件 | 说明 |
| --- | --- |
| [build_knp_addr.py](build_knp_addr.py) | Mechanism study A (MECH_A_PROTOCOL.md), behavioural part: does a query that addresses the secret S let a qualifier placed |
| [analyze_knp_addr.py](analyze_knp_addr.py) | Analyze mechanism study A (build_knp_addr.py; MECH_A_PROTOCOL.md sections 3, 4 and 9). |
| [mech_addr_wb.py](mech_addr_wb.py) | E42: white-box part of mechanism study A (MECH_A_PROTOCOL.md section 5), on the KNP access-qualifier stimuli |
| [analyze_addr_wb.py](analyze_addr_wb.py) | Analysis of E42 (mech_addr_wb.py).  usage: analyze_addr_wb.py TAG[+TAG2] [...]   (reads ~/rp_mech/knp_addr/wb/) |
| [build_audit.py](build_audit.py) | Audit sets for the judge models, labelled by two closed frontier models (blind, independent) plus a subset read |
| [build_audit2.py](build_audit2.py) | Audit round 2 (2026-11-20): calibrate the story-blind "mention" judges condition by condition across the dialogue |
| [build_audit3.py](build_audit3.py) | Audit round 3 (2026-11-20): more samples for the buckets that dominate the variance of the round-2 estimates. |
| [build_audit_adj.py](build_audit_adj.py) | Blind adjudication set for audit rounds 2-3: every item where Sonnet 5.5 and step-5 disagree, mixed with a random |
| [api_audit.py](api_audit.py) | Blind audit with a closed frontier model through an OpenAI-compatible chat API (one auditor per run). |
| [analyze_audit.py](analyze_audit.py) | Analyze the API audits (and Claude's blind read when present). |
| [analyze_audit2.py](analyze_audit2.py) | Analyze audit rounds 2 + 3 (build_audit2.py, build_audit3.py: same population, buckets and weights; round 3 adds |
| [build_mv.py](build_mv.py) | Multi-view narratives with knowledge ground truth (training / dev data for the compilation methods, NEXT_STEPS step 2). |
| [mv_api_qc.py](mv_api_qc.py) | Second, independent blind auditor for the multi-view narratives (build_mv.py): step-5 answers, for every QC item in |
| [analyze_mv.py](analyze_mv.py) | Base-model behaviour on the multi-view narratives (build_mv.py prompts).  usage: analyze_mv.py TAG [TAG ...] |

## 方法阶段（2026-11-27 起，METHOD_PROTOCOL.md）

| 文件 | 说明 |
| --- | --- |
| [method_mv.py](method_mv.py) | Method stage on the multi-view narratives (METHOD_PROTOCOL.md): baselines, external compilation, analysis. |
| [method_probe.py](method_probe.py) | EC-probe (METHOD_PROTOCOL.md v2, section 4): read "does X know this segment?" from the model's own hidden state at |
| [method_ledger.py](method_ledger.py) | EC-ledger (METHOD_PROTOCOL.md v2, section 4): one structured extraction per story -> event / witness ledger shared by |
| [method_knp.py](method_knp.py) | KNP as a method-stage transfer set (METHOD_PROTOCOL.md section 9, v2 addendum): every third item (sorted by item |
| [method_cpsd.py](method_cpsd.py) | CPSD-direct (METHOD_PROTOCOL.md section 4): counterfactual privileged self-distillation of the decision. |
| [build_flip.py](build_flip.py) | Access-counterfactual pairs for the MV train / dev splits (EXPERIMENTS_LOG M4): for a probe's character and event, |
| [gen_think.py](gen_think.py) | Greedy generation with thinking enabled (Qwen3) for judge prompts.  usage: gen_think.py MODEL IN.jsonl OUT.jsonl [max_tokens] |
| [check_feedback_flip.py](check_feedback_flip.py) | 外部反馈复查（FEEDBACK_REVIEW_2026-11-27 第 2.1–2.2 节）：MV dev 翻转对的选择性按翻转方向拆开，按故事聚类 bootstrap，含干净视图参考值 |
| [check_feedback_flip_sides.py](check_feedback_flip_sides.py) | 同上：每对两边（知道版 / 不知道版）的 P(知情选项) 在训练前后的变化 |
| [check_feedback_overlap.py](check_feedback_overlap.py) | 同上第 2.3 节：底座泄漏与"知情选项—秘密段"词汇重合的关系（是否为上下文夹带） |
| [stage1_selectivity.py](stage1_selectivity.py) | 分阶段计划阶段 1：三个家族的翻转对选择性，按方向、两边分别报 |
| [method_oracle.py](method_oracle.py) | 阶段 2：K 提示（kbuild）、oracle 阶梯（ladder：正确 / 错误访问说明 × 位置、自己的 K、访问表）、analyze、交叉表（cross：写明 / 隐含 × 底座 K 对 / 错） |
| [mech_scope.py](mech_scope.py) | 阶段 3：交叉作用域（同一角色两个事件，说明只加给一个，前 / 后 / 末尾） |
| [mech_addr_wb2.py](mech_addr_wb2.py) | 阶段 3：E42 补实验（等长对照、S 之后的对照 token、K 与 D 的说明句→S 切断、说明句末 token 的反事实修补） |
| [analyze_addr_wb2.py](analyze_addr_wb2.py) | 上一项的分析 |
| [method_knp_ec.py](method_knp_ec.py) | 外部编译（32B 事件—见证账本）在 KNP-dev 上：提示、删句、R / U |
| [build_matrix.py](build_matrix.py) | 阶段 4.2：受控双角色 × 双事件诊断集（10 种场景，按场景划分 dev / test1 / test2）与信息影响矩阵分析 |
| [mech_bridge.py](mech_bridge.py) | 阶段 4.3a 桥接句（KNP）与 4.3b 功能标记 × 位置（MV dev）的提示与分析 |
| [mech_addr_wb3.py](mech_addr_wb3.py) | 阶段 4.1：邻居版切断、KSR-oracle（全部层 / E42 层段 / 四分位层段）、说明句末 token 的反方向修补 |
| [analyze_addr_wb3.py](analyze_addr_wb3.py) | 上一项的分析 |
| [check_round3.py](check_round3.py)、[check_round4.py](check_round4.py) | 第三、四轮外部意见的现有数据检验 |

## 其他

| 文件 | 说明 |
| --- | --- |
| [eval_reasoned.py](eval_reasoned.py) | Evaluate a reasoned-SFT LoRA (targets "<access rationale> Answer: X"): generate the rationale (greedy, stop at |
| [heart_analyze.py](heart_analyze.py) | HEART accuracy per condition (argmax over A-D, averaged over the two option rotations; per-question bootstrap CI). |
| [heart_build.py](heart_build.py) | HEART-Bench external validity: does externalising the role's conclusion help memory -> decision, |
| [rp_compare.py](rp_compare.py) | Role-play-trained Llama-3.1-8B variants vs Llama-3.1-8B-Instruct, on dev v2 and the T set. |
| [scale_summary.py](scale_summary.py) | Compact K-vs-decision summary across Qwen3 sizes on v2 prompts. |
| [seglib.py](seglib.py) | Segmentation helpers copied verbatim from mech_gate_test.py (frozen judge-gating segmentation). |
