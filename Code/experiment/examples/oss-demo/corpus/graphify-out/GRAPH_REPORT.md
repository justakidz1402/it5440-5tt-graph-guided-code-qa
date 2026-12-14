# Graph Report - corpus  (2026-12-08)

## Corpus Check
- 15 files · ~15,791 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 257 nodes · 628 edges · 11 communities
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 7 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `19a09859`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- retrievers.py
- json
- run.py
- sufficiency.py
- units.py
- make_claude_report.py
- metrics.py
- reproduce.py
- linkcheck.py
- report.py
- ask.py

## God Nodes (most connected - your core abstractions)
1. `Unit` - 23 edges
2. `read_jsonl()` - 20 edges
3. `load_questions()` - 16 edges
4. `cmd_sheet()` - 14 edges
5. `check()` - 13 edges
6. `analyse()` - 12 edges
7. `b3_hybrid()` - 11 edges
8. `main()` - 10 edges
9. `text_hash()` - 10 edges
10. `symbol_units()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `ablate()` --calls--> `read_jsonl()`  [EXTRACTED]
  ablation_hops.py → run.py
- `token_stats()` --calls--> `_units_by_uid()`  [EXTRACTED]
  analysis.py → run.py
- `analyse()` --calls--> `read_jsonl()`  [EXTRACTED]
  analysis.py → run.py
- `import_answers()` --calls--> `expected_pairs()`  [EXTRACTED]
  claude_bridge.py → run.py
- `import_answers()` --calls--> `load_questions()`  [EXTRACTED]
  claude_bridge.py → run.py

## Import Cycles
- None detected.

## Communities (11 total, 0 thin omitted)

### Community 0 - "retrievers.py"
Cohesion: 0.11
Nodes (26): b0_bm25(), b1_dense_chunks(), b1f_dense_symbols(), b2_graphify(), b3_hybrid(), _bm25(), _cached_matrix(), _caller_hops() (+18 more)

### Community 1 - "json"
Cohesion: 0.09
Nodes (20): ablate(), main(), analyse(), by_config(), cluster_bootstrap(), cluster_ci(), contrast(), family() (+12 more)

### Community 2 - "run.py"
Cohesion: 0.13
Nodes (22): _batches(), export_answers(), export_judge(), cmd_answer(), cmd_judge(), cmd_kappa(), cmd_manifest(), cmd_retrieve() (+14 more)

### Community 3 - "sufficiency.py"
Cohesion: 0.12
Nodes (20): analyse(), cmd_score(), cmd_sheet(), format_points(), _h(), _load(), mcnemar_exact(), overlap_questions() (+12 more)

### Community 4 - "units.py"
Cohesion: 0.15
Nodes (14): _bare(), chunk_units(), estimate_tokens(), file_lines(), iter_source_files(), load_graph_json(), pack(), _py_spans() (+6 more)

### Community 5 - "make_claude_report.py"
Cohesion: 0.23
Nodes (11): area_of(), collect(), f3(), main(), markdown(), pct(), pv(), summary() (+3 more)

### Community 6 - "metrics.py"
Cohesion: 0.17
Nodes (9): agreement_counts(), answer_mentions(), bootstrap_ci(), cohen_kappa(), covered(), evidence_metrics(), gold_locations(), unit_is_relevant() (+1 more)

### Community 7 - "reproduce.py"
Cohesion: 0.23
Nodes (7): check_kappa(), check_linkage(), check_report(), main(), pointed_at(), _sections(), verify()

### Community 8 - "linkcheck.py"
Cohesion: 0.24
Nodes (6): _by_pair(), check(), file_hash(), h(), _norm(), _sheet_path()

### Community 9 - "report.py"
Cohesion: 0.27
Nodes (10): _by(), _fmt(), main(), _models_line(), table_answers(), table_grading(), table_overall(), table_split() (+2 more)

### Community 10 - "ask.py"
Cohesion: 0.36
Nodes (3): ask(), generate_claude(), generate()

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Unit` connect `retrievers.py` to `run.py`, `sufficiency.py`, `units.py`, `metrics.py`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Should `retrievers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10520487264673312 - nodes in this community are weakly interconnected._
- **Why does `read_jsonl()` connect `run.py` to `json`, `make_claude_report.py`, `reproduce.py`, `linkcheck.py`, `report.py`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.09024390243902439 - nodes in this community are weakly interconnected._
- **Why does `check()` connect `linkcheck.py` to `json`, `run.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `run.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13012477718360071 - nodes in this community are weakly interconnected._
- **Should `sufficiency.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11742424242424243 - nodes in this community are weakly interconnected._