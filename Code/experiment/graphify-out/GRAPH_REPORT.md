# Graph Report - experiment  (2026-11-16)

## Corpus Check
- Corpus is ~11,034 words - fits in a single context window. You may not need a graph.

## Summary
- 190 nodes · 343 edges · 14 communities (8 shown, 6 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.87)
- Token cost: 82,110 input · 0 output

## Community Hubs (Navigation)
- Cấu hình & đáp án vàng
- Năm cấu hình truy hồi
- Bản thảo báo cáo & kết quả
- Đơn vị bằng chứng & đóng gói
- Runner & công cụ hỏi–đáp
- Metric bằng chứng
- Sinh báo cáo
- Chấm điểm & LLM-judge
- Corpus HAFT-Trucking
- Metric nêu tên hàm
- Mối đe dọa tính hợp lệ
- Nhiệm vụ N1 (locate)
- Nhiệm vụ N2 (behavior)
- Nhiệm vụ N3 (trace)

## God Nodes (most connected - your core abstractions)
1. `Unit` - 22 edges
2. `b3_hybrid()` - 10 edges
3. `symbol_units()` - 10 edges
4. `load_questions()` - 9 edges
5. `_cached_matrix()` - 8 edges
6. `main()` - 7 edges
7. `embed_texts()` - 7 edges
8. `_dense()` - 7 edges
9. `read_jsonl()` - 7 edges
10. `Draft report: call-graph-guided retrieval for enterprise code QA at company Z` - 7 edges

## Surprising Connections (you probably didn't know these)
- `B3 method: cosine seeds + 2-hop BFS + proximity rerank` --references--> `b3_hybrid()`  [INFERRED]
  docs/bao-cao-draft.md → retrievers.py
- `P4 Code Comprehensor (CodeGraph, CodeScribe, CodeContrast, Master Agent)` --semantically_similar_to--> `Code Comprehensor (Ericsson, arXiv 2610.30016)`  [INFERRED] [semantically similar]
  docs/bao-cao-draft.md → README.md
- `B3 method: cosine seeds + 2-hop BFS + proximity rerank` --semantically_similar_to--> `B3 Call-graph-guided hybrid retrieval (proposed)`  [INFERRED] [semantically similar]
  docs/bao-cao-draft.md → README.md
- `Answer grading rubric 0/1/2 (two independent graders)` --semantically_similar_to--> `Blind human grading 0/1/2 with Cohen's kappa`  [INFERRED] [semantically similar]
  docs/human-protocols.md → README.md
- `Evidence metrics (sym_recall, all_found, file_recall, ctx_precision, MRR, hit@k)` --references--> `evidence_metrics()`  [INFERRED]
  README.md → metrics.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Five retrieval configurations compared under same 3000-token budget** — readme_b0_bm25, readme_b1_vector_rag, readme_b1f_function_vector, readme_b2_graphify_baseline, readme_b3_call_graph_hybrid, readme_token_budget_3000 [EXTRACTED 1.00]
- **RQ3 user study tasks N1-N4 (locate/behavior/trace/impact)** — docs_human_protocols_user_study_rq3, docs_human_protocols_task_n1_email_backoff, docs_human_protocols_task_n2_refresh_reuse, docs_human_protocols_task_n3_rate_limit_trace, docs_human_protocols_task_n4_build_daily_windows [EXTRACTED 1.00]
- **P3-guided evaluation practices (blind graders, judge as reference, manifest)** — docs_bao_cao_draft_p3_llm4se_evaluation, docs_bao_cao_draft_llm_judge_failure, docs_human_protocols_grading_rubric, docs_bao_cao_draft_reproducibility_table [INFERRED 0.85]

## Communities (14 total, 6 thin omitted)

### Community 0 - "Cấu hình & đáp án vàng"
Cohesion: 0.06
Nodes (13): Pilot question set (32: locate/behavior/trace/impact), check(), enclosing(), Add-question workflow (goldtools where/check, questions.json), test_b3_with_alpha_one_and_no_hops_equals_dense_symbols_prefix(), test_chunk_covers_symbol_by_first_line(), test_dataset_is_valid_json_with_resolvable_gold(), test_dense_and_hybrid_return_ranked_units() (+5 more)

### Community 1 - "Năm cấu hình truy hồi"
Cohesion: 0.13
Nodes (20): b0_bm25(), b1_dense_chunks(), b1f_dense_symbols(), b2_graphify(), b3_hybrid(), _bm25(), _cached_matrix(), chunk_matrix() (+12 more)

### Community 2 - "Bản thảo báo cáo & kết quả"
Cohesion: 0.09
Nodes (21): I02 failure: Graphify file-first ordering ignores call neighbors, Impact analysis remains hard (BM25 competitive), P1 LLM4SE survey, P2 Semantic recall (lexical vs semantic code finding), P4 Code Comprehensor (CodeGraph, CodeScribe, CodeContrast, Master Agent), Draft report: call-graph-guided retrieval for enterprise code QA at company Z, RQ1 Graphify (B2) vs RAG (B1): complementary, RQ2 Hybrid B3 results (sym_recall 0.776) (+13 more)

### Community 3 - "Đơn vị bằng chứng & đóng gói"
Cohesion: 0.16
Nodes (15): _bare(), chunk_units(), estimate_tokens(), file_lines(), iter_source_files(), load_graph_json(), pack(), _py_spans() (+7 more)

### Community 4 - "Runner & công cụ hỏi–đáp"
Cohesion: 0.17
Nodes (14): ask(), cmd_answer(), cmd_judge(), cmd_manifest(), cmd_retrieve(), cmd_sensitivity(), cmd_sheet(), generate() (+6 more)

### Community 5 - "Metric bằng chứng"
Cohesion: 0.20
Nodes (8): answer_mentions(), bootstrap_ci(), covered(), evidence_metrics(), gold_locations(), unit_is_relevant(), wilcoxon(), Evidence metrics (sym_recall, all_found, file_recall, ctx_precision, MRR, hit@k)

### Community 6 - "Sinh báo cáo"
Cohesion: 0.36
Nodes (7): _by(), _fmt(), main(), table_answers(), table_overall(), table_split(), table_tests()

### Community 7 - "Chấm điểm & LLM-judge"
Cohesion: 0.29
Nodes (6): P3 LLM4SE evaluation methodology, Appendix A reproducibility table (per P3), Answer grading rubric 0/1/2 (two independent graders), cohen_kappa(), Blind human grading 0/1/2 with Cohen's kappa, LLM-judge llama3.1:8b (reference signal only)

## Knowledge Gaps
- **15 isolated node(s):** `IT5440 Experiment 5TT (README)`, `B0 BM25 (identifier-split, 40-line chunks)`, `Evidence metrics (sym_recall, all_found, file_recall, ctx_precision, MRR, hit@k)`, `Pinned-commit source-only corpus`, `P1 LLM4SE survey` (+10 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 65 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `b3_hybrid()` connect `Năm cấu hình truy hồi` to `Bản thảo báo cáo & kết quả`, `Đơn vị bằng chứng & đóng gói`?**
  _High betweenness centrality (0.217) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `b3_hybrid()` (e.g. with `B3 method: cosine seeds + 2-hop BFS + proximity rerank` and `B3 Call-graph-guided hybrid retrieval (proposed)`) actually correct?**
  _`b3_hybrid()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `IT5440 Experiment 5TT (README)`, `B0 BM25 (identifier-split, 40-line chunks)`, `Evidence metrics (sym_recall, all_found, file_recall, ctx_precision, MRR, hit@k)` to the rest of the system?**
  _15 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Cấu hình & đáp án vàng` be split into smaller, more focused modules?**
  _Cohesion score 0.05758582502768549 - nodes in this community are weakly interconnected._
- **Why does `Unit` connect `Đơn vị bằng chứng & đóng gói` to `Năm cấu hình truy hồi`, `Runner & công cụ hỏi–đáp`, `Metric bằng chứng`?**
  _High betweenness centrality (0.125) - this node is a cross-community bridge._
- **Should `Năm cấu hình truy hồi` be split into smaller, more focused modules?**
  _Cohesion score 0.12605042016806722 - nodes in this community are weakly interconnected._
- **Why does `B3 Call-graph-guided hybrid retrieval (proposed)` connect `Bản thảo báo cáo & kết quả` to `Năm cấu hình truy hồi`?**
  _High betweenness centrality (0.116) - this node is a cross-community bridge._