# HermesGov — ACM SIGMOD 2027 Industrial Track Reproducibility Artifact

**Paper**: *HermesGov: A Governed Multi-Path Semantic Query Engine and MCP Runtime for Enterprise Layered Data Warehouses*

---

## 1. Scope of Released Artifacts vs. Proprietary Enterprise Boundaries

In alignment with ACM SIGMOD reproducibility guidelines for industrial deployments, this repository provides complete, standalone Python reference implementations, formal verification harnesses, 2025--2026 SOTA comparator benchmarks, public/enterprise benchmarks, archived multi-LLM traces, and figure generation scripts for **HermesGov**:

- **Fully Reproducible Open-Source Components (Zero Proprietary Dependencies)**:
  - `benchmarks/run_planner_and_guard_ablation.py`: Standalone implementation of **Algorithm 1** (Recursive Multi-Path Metric Planner), **Algorithm 2** (<=3-Hop Unique-Path Verified Join BFS), the **Eight-Dimension Certification Gate**, the **40-case CTE-aware AST SQL Guard**, **180-fault orthogonal gate ablation**, and **1,000-run/path latency microbenchmarks** on the 105-table OneData topology (`seed=42`).
  - `benchmarks/run_tpcds_public_benchmark.py`: Public **TPC-DS** 36-table OneData layered benchmark (`seed=42`), reproducing 1,000-run/path latencies, `180/180` fault interception, and `40/40` AST SQL Guard accuracy.
  - `benchmarks/run_stage2_formal_and_scale_bench.py`: **10,000-Topology Property-Based Formal Model Checker** verifying **Theorem 4.1** and **Theorem 4.2**, **Multi-Scale Estate Sweep (`36 -> 105 -> 500 -> 1,599` tables)**, and calibrated **Equation (1)** silent-corruption drift model (`seed=42`).
  - `benchmarks/run_sota_2025_2026_comparators.py`: Genuine head-to-head evaluation against contemporary 2025--2026 deterministic agent-security and SQL-lineage guards (`Progent-ToolDSL`, `FIDES-SessionIFC`, `SQLMesh-PlanLint`, and `Combined-2026`) backed by real `sqlglot` StarRocks AST parsing across both 180-fault dual-warehouse suites and all 288 live six-LLM completions.
  - `benchmarks/run_6model_dual_benchmark_llmhub.py`: Dual-warehouse (Enterprise Core 12 traps + Public TPC-DS 12 traps) live caliber-trap evaluation harness across six independent foundation model families (`Claude-Opus-5.5`, `GPT-6.2-Sol`, `Gemini-4-Argon`, `Kimi-K3.1-Pro`, `DeepSeek-V4-Pro`, `Qwen3.8-27B`); archived 288-trial traces are included in `results/experiments_6model_dual_benchmark.json`.
  - `benchmarks/generate_paper_figures.py` & `benchmarks/sigmod_arch_primitives.py`: Regenerates all four vector PDF figures (`figures/fig_architecture.pdf`, `fig_production_evolution.pdf`, `fig_ablation_latency.pdf`, `fig_caliber_traps.pdf`) directly from `results/*.json`.
- **Enterprise Privacy Boundary**:
  - Proprietary StarRocks warehouse records, internal SSO credentials, and live ERP connectors remain confidential under corporate data-governance policy. Redacted aggregate governance telemetry (97-day snapshot reconciliation counts, 213-query evolution statistics, and Q01--Q50 audit summaries) is provided in `results/experiments_live_prod_telemetry.json`.

---

## 2. One-Click Reproduction (< 30 Seconds)

### Prerequisites
Python 3.9+ with `sqlglot`, `numpy`, and `matplotlib`:
```bash
pip install -r requirements.txt
```

### Run All Deterministic Benchmarks, 2025--2026 SOTA Comparators & Figures
```bash
bash reproduce_all.sh
```

### Expected Verified Output (`seed=42`)
- **10,000-Topology Formal Model Checker (Theorems 4.1 & 4.2)**: `10,000/10,000 (100.0%)` bounded termination (`depth <= 16`, `BFS <= 256`), `0/10,000` uncertified primary leaks, and `< 1e-12` relative error across all `4,824` certified plans.
- **2025--2026 SOTA Guard Showdown (Tables 6 & 7)**: `Progent-ToolDSL` and `FIDES-SessionIFC` achieve `40/40 (0 FP)` on SQL/MCP security and eliminate all `15/103` hardcoded tenant leaks yet block `0/180` layered semantic defects; `SQLMesh-PlanLint` and `Combined-2026` catch `45/180 (25.0%)` (drift + cast mismatches), leaving `75.0%` of semantic defects open; **Full HermesGov** blocks `180/180 (100.0%)` semantic faults and `40/40 (0 FP)` SQL attacks.
- **Warehouse-Scale Planning Invariance (`36 -> 1,599` Tables)**: Lineage-scoped planning stays flat (`~0.8 us` at `rho=100%`, `~5.6 us` at `rho=0%`), `~213x` faster than unscoped BFS at `1,599` tables.

---

## License
Released under the [MIT License](LICENSE).
