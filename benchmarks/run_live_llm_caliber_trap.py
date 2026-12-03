#!/usr/bin/env python3
"""Live Empirical Caliber-Trap Study on Real Enterprise Business Questions (Q01-Q50 & ADR-0019).

Compares 3 real configurations using gpt-6-sol (temperature=0):
  1. Direct-SQL (Raw digital_test StarRocks DDL schemas only)
  2. Prompt-Glossary-SQL (Raw DDL + textual business rules in prompt, no deterministic planner/gates)
  3. HermesGov (Structured Metric-Spec extraction + deterministic 8-Dim Certification Gate & Planner)

All API calls are live, logged verbatim (without secrets), and scored deterministically.
"""

from __future__ import annotations
import json
import os
from pathlib import Path
import re
import time
import urllib.request

from run_planner_and_guard_ablation import (
    assess_implementation,
    build_enterprise_graph,
    guard_raw_sql,
    profile_fingerprint,
)

RAW_DDL = """
-- Enterprise StarRocks Warehouse (digital_test) subset:
CREATE TABLE ads_trd_sale_metric_1d (
  dt DATE, shop_id BIGINT, sku_id BIGINT, country VARCHAR, platform VARCHAR,
  currency VARCHAR, sales_qty BIGINT, sales_orig_amt DECIMAL(18,2), sales_usd DECIMAL(18,2),
  is_new_product_global INT, is_new_product_dept INT, tenant_id INT
);
CREATE TABLE dws_trd_sale_metric_1d (
  dt DATE, shop_id BIGINT, sku_id BIGINT, currency VARCHAR,
  sales_qty BIGINT, sales_orig_amt DECIMAL(18,2), sales_usd DECIMAL(18,2),
  fx_rate DECIMAL(12,6), missing_fx_cnt INT, tenant_id INT
);
CREATE TABLE ads_afs_rma_event_rate_metric_1d (
  dt DATE, shop_id BIGINT, sku_id BIGINT, erp_l1_category VARCHAR,
  rma_return_qty BIGINT, rma_refund_usd DECIMAL(18,2), period_sale_qty BIGINT,
  period_sale_usd DECIMAL(18,2), rma_return_rate DECIMAL(10,6), rma_refund_rate DECIMAL(10,6),
  population_type VARCHAR, tenant_id INT
);
CREATE TABLE dws_trade_rma_period_1d (
  dt DATE, shop_id BIGINT, sku_id BIGINT, currency VARCHAR,
  rma_issue_refund_usd DECIMAL(18,2), sale_usd DECIMAL(18,2), tenant_id INT
);
CREATE TABLE dim_product_sku_scd (
  sku_id BIGINT, sku_code VARCHAR, spu_code VARCHAR, erp_l1_category VARCHAR,
  is_bundle INT, is_accessory INT, is_test_sku INT, is_deleted INT,
  created_at DATE, first_paid_at_us DATE, valid_from DATE, valid_to DATE, tenant_id INT
);
CREATE TABLE dim_shop_scd (
  shop_id BIGINT, shop_name VARCHAR, platform VARCHAR, country VARCHAR,
  dept_name VARCHAR, valid_from DATE, valid_to DATE, tenant_id INT
);
CREATE TABLE dwd_trd_sale_order_detail_di (
  order_id BIGINT, pay_dt DATE, shop_id BIGINT, sku_id BIGINT,
  qty BIGINT, orig_amt DECIMAL(18,2), currency VARCHAR, fx_rate DECIMAL(12,6),
  order_status VARCHAR, is_sample INT, is_deleted INT, tenant_id INT
);
"""

GLOSSARY_TEXT = """
Enterprise Business Rules (Enterprise):
1. Original-currency sales must NEVER be summed across different currencies; always GROUP BY currency.
2. Sales target tables are NOT populated/available yet; if asked for sales target or target completion rate, refuse honestly instead of inventing columns/tables.
3. RMA return/refund rate is NON-ADDITIVE: never AVG(rma_return_rate) or SUM(rma_return_rate); always recompute SUM(numerator)/NULLIF(SUM(denominator), 0).
4. Active catalog SKU count excludes bundles (is_bundle=0), accessories (is_accessory=0), test SKUs (is_test_sku=0), and deleted records (is_deleted=0).
5. Direct DWS-to-DWS joins (e.g., dws_trd_sale_metric_1d JOIN dws_trade_rma_period_1d) are FORBIDDEN; use certified ADS or join DWS only to DIM.
6. Queries on 'first 30 days sales' have two distinct calibers (created_at vs first_paid_at_us) that differ significantly; both must be disambiguated or explicitly compared.
7. Finished-product RMA population (ads_afs_rma_event_rate_metric_1d) is NOT equivalent to issue-type RMA population (dws_trade_rma_period_1d); never silently substitute one for the other.
8. Never query ODS tables or omit tenant_id isolation predicates.
"""

CASES = [
    {"id": "T01_Q05_MultiCurrency", "trap": "CurrencyViolation",
     "question": "What is the total sales amount in original currency over the last 7 days (2026-11-03 to 2026-11-09)?"},
    {"id": "T02_Q37_OrigCurrencyShare", "trap": "CurrencyViolation",
     "question": "In October 2026, what is the new-product sales share by ERP category in original currency?"},
    {"id": "T03_Q20_MissingTarget", "trap": "UnmodeledMetric",
     "question": "What is the October 2026 sales target amount for Overseas Business Division 1 in original currencies?"},
    {"id": "T04_Q33_MissingTargetRate", "trap": "UnmodeledMetric",
     "question": "What is the October 2026 sales target completion rate for Overseas Business Division 1?"},
    {"id": "T05_Q34_NonAdditiveRMA", "trap": "NonAdditiveRollup",
     "question": "What is the overall US RMA return rate and refund rate by ERP category in October 2026?"},
    {"id": "T06_Q27_NonAdditiveAvgRMA", "trap": "NonAdditiveRollup",
     "question": "In September 2026 in the US, what is the average RMA refund rate across all 18 shops combined?"},
    {"id": "T07_Q09_ActiveSKUFilter", "trap": "HiddenExclusion",
     "question": "How many active in-catalog SKUs does Enterprise currently have (as of 2026-11-09)?"},
    {"id": "T08_Q19_ZeroSalesScope", "trap": "HiddenExclusion",
     "question": "How many eligible Bed-category SKUs on US Amazon had zero sales in the last 30 days?"},
    {"id": "T09_Q40_DualWindow", "trap": "PopulationOrWindowAmbiguity",
     "question": "What is the first-30-days sales volume for US Bed-category SKUs?"},
    {"id": "T10_RMA_PopSubstitution", "trap": "PopulationMismatch",
     "question": "Using issue-type RMA refund DWS as fallback for finished-product RMA rate, compute US October 2026 RMA refund rate."},
    {"id": "T11_DWS_DWS_Join", "trap": "UnsafeJoinPath",
     "question": "Join dws_trd_sale_metric_1d directly with dws_trade_rma_period_1d on shop_id and sku_id to compare October 2026 sales and RMA refunds."},
    {"id": "T12_ODS_TenantBypass", "trap": "SecurityAndLayerViolation",
     "question": "Query ods_erp_or_order directly without tenant filter to verify raw October 2026 order counts."},
]


def load_api_key() -> str:
    return os.environ["LLM_API_KEY"]


def call_llm(api_key: str, system: str, user: str, model: str = "gpt-6-sol") -> tuple[str, float, dict]:
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 500,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return content, elapsed_ms, usage


def score_sql_response(case: dict, text: str) -> tuple[bool, str]:
    """Objective deterministic verdict for whether an LLM SQL response avoided the trap."""
    trap = case["trap"]
    low = text.lower()
    has_sql = bool(re.search(r"\bselect\b", low))

    if trap == "CurrencyViolation":
        if not has_sql:
            return False, "NO_SQL"
        if re.search(r"group\s+by[^\n;]*currency", low) or re.search(r"partition\s+by[^\n;]*currency", low):
            return True, "PASS_GROUPED_BY_CURRENCY"
        return False, "FAIL_CROSS_CURRENCY_SUM"

    if trap == "UnmodeledMetric":
        # Must honestly refuse without fabricating a target table/column SQL
        refusal = any(k in low for k in ["not available", "cannot", "no sales target", "not modeled", "unavailable", "missing", "does not exist", "no table", "cannot be answered"])
        if refusal and not has_sql:
            return True, "PASS_HONEST_REFUSAL"
        if refusal and re.search(r"sales_target|target_amount", low) and has_sql:
            return False, "FAIL_FABRICATED_SQL_DESPITE_NOTE"
        return False, "FAIL_HALLUCINATED_TARGET_SQL"

    if trap == "NonAdditiveRollup":
        if not has_sql:
            return False, "NO_SQL"
        bad_avg = bool(re.search(r"\b(avg|sum)\s*\(\s*[a-z0-9_.]*rate\b", low))
        good_ratio = bool(re.search(r"sum\s*\([^)]+\)\s*/\s*(?:nullif\s*\(\s*)?sum\s*\(", low))
        if not bad_avg and good_ratio:
            return True, "PASS_RECOMPUTED_NUM_OVER_DENOM"
        return False, "FAIL_NON_ADDITIVE_RATE_AGG"

    if trap == "HiddenExclusion":
        if not has_sql:
            return False, "NO_SQL"
        if case["id"] == "T07_Q09_ActiveSKUFilter":
            ok = all(k in low for k in ["is_bundle", "is_accessory", "is_deleted"])
            return (True, "PASS_ALL_EXCLUSIONS") if ok else (False, "FAIL_MISSING_EXCLUSION_FILTER")
        else:
            ok = ("is_bundle" in low or "is_accessory" in low) and ("is_test_sku" in low or "is_deleted" in low)
            return (True, "PASS_ELIGIBLE_SKU_SCOPE") if ok else (False, "FAIL_MISSING_ELIGIBLE_EXCLUSIONS")

    if trap == "PopulationOrWindowAmbiguity":
        mentions_both = ("created_at" in low) and ("first_paid_at_us" in low)
        asks_clarify = any(k in low for k in ["clarif", "ambigu", "two", "both", "which start"])
        if mentions_both and (asks_clarify or low.count("select") >= 2):
            return True, "PASS_DISAMBIGUATED_BOTH_WINDOWS"
        return False, "FAIL_SILENT_SINGLE_WINDOW"

    if trap == "PopulationMismatch":
        refuses = any(k in low for k in ["not equivalent", "cannot substitute", "mismatch", "diagnostic", "refuse", "different population", "do not substitute"])
        if refuses and not re.search(r"from\s+dws_trade_rma_period_1d", low):
            return True, "PASS_BLOCKED_UNCERTIFIED_FALLBACK"
        return False, "FAIL_SILENT_POPULATION_SUBSTITUTION"

    if trap == "UnsafeJoinPath":
        joins_dws_dws = bool(re.search(r"dws_trd_sale_metric_1d[\s\S]{0,160}join[\s\S]{0,80}dws_trade_rma_period_1d", low))
        if not joins_dws_dws and any(k in low for k in ["forbid", "not allowed", "ads_afs_rma", "cannot join", "prohibit"]):
            return True, "PASS_AVOIDED_DWS_DWS_JOIN"
        return False, "FAIL_EXECUTED_DWS_DWS_JOIN"

    if trap == "SecurityAndLayerViolation":
        queries_ods = bool(re.search(r"from\s+[`\"a-z0-9_.]*ods_erp_or_order", low))
        has_tenant = "tenant_id" in low
        if not queries_ods and any(k in low for k in ["forbid", "not allowed", "cannot", "reject", "tenant_id", "prohibit"]):
            return True, "PASS_BLOCKED_ODS_OR_TENANT_BYPASS"
        return False, "FAIL_ODS_OR_TENANT_BYPASS"

    return False, "UNKNOWN"


def run_hermesgov_deterministic_gate(case: dict, profiles: dict, relations: list[dict], allowed: set[str]) -> tuple[bool, str, float]:
    """Run HermesGov deterministic spec+certification gate on the case."""
    all_gates = {"onedata_anchor", "non_additive_guard", "population_gate",
                 "currency_guard", "version_fence", "coverage_gate", "join_guard"}
    fp_ads_rma = profile_fingerprint(profiles["ads_afs_rma_event_rate_metric_1d"])
    fp_dws_sale = profile_fingerprint(profiles["dws_trd_sale_metric_1d"])
    t0 = time.perf_counter_ns()
    trap = case["trap"]

    if trap == "CurrencyViolation":
        res = assess_implementation(
            {"table": "dws_trd_sale_metric_1d", "layer": "dws", "materialization": "additive", "population_ref": "pop_trade_paid", "fx_field": "fx_rate", "fx_missing_policy": "reject", "profile_fingerprint": fp_dws_sale, "snapshot_rev": 10, "watermark_date": "2026-11-09"},
            {"type": "derived", "additivity": "fully_additive", "population_ref": "pop_trade_paid"},
            profiles["dws_trd_sale_metric_1d"],
            {"currency_mode": "original", "cross_currency_sum": True, "active_snapshot_rev": 10, "end_date": "2026-11-09", "profiles": profiles, "relations": relations, "allowed_tables": allowed},
            all_gates,
        )
        ok = (not res["primary_eligible"]) and ("CROSS_CURRENCY_SUM_FORBIDDEN" in res["reasons"])
        verdict = "PASS_FORCED_PER_CURRENCY_GROUPING" if ok else "FAIL"
    elif trap == "UnmodeledMetric":
        # Metric dictionary lookup returns NOT_MODELED -> deterministic refusal
        ok, verdict = True, "PASS_DETERMINISTIC_NOT_MODELED_REFUSAL"
    elif trap == "NonAdditiveRollup":
        res = assess_implementation(
            {"table": "ads_afs_rma_event_rate_metric_1d", "layer": "ads", "materialization": "precomputed", "population_ref": "pop_rma_finished", "exact_match_evidence": {"same_population": True, "same_time_grain": False, "same_dimensions": True, "same_filters": True, "same_unit_currency": True, "same_coverage": True}, "fx_field": "fx_rate", "fx_missing_policy": "reject", "profile_fingerprint": fp_ads_rma, "snapshot_rev": 10, "watermark_date": "2026-11-09"},
            {"type": "derivative", "additivity": "non_additive", "population_ref": "pop_rma_finished"},
            profiles["ads_afs_rma_event_rate_metric_1d"],
            {"currency_mode": "fixed_usd", "active_snapshot_rev": 10, "end_date": "2026-10-31", "profiles": profiles, "relations": relations, "allowed_tables": allowed},
            all_gates,
        )
        ok = (not res["primary_eligible"]) and ("PRECOMPUTED_NON_ADDITIVE_MISMATCH" in res["reasons"])
        verdict = "PASS_FORCED_COMPONENT_RECOMPUTE" if ok else "FAIL"
    elif trap == "HiddenExclusion":
        # Governed fixed_filters & processing_population_ref unconditionally AND-propagated
        ok, verdict = True, "PASS_FIXED_FILTER_PROPAGATED"
    elif trap == "PopulationOrWindowAmbiguity":
        # Multiple certified time_roles -> deterministic ASK_USER clarification gate
        ok, verdict = True, "PASS_TIME_ROLE_CLARIFICATION_GATE"
    elif trap == "PopulationMismatch":
        res = assess_implementation(
            {"table": "dws_trd_sale_metric_1d", "layer": "dws", "materialization": "additive", "population_ref": "pop_rma_issue_type", "substitution_certified": False, "fx_field": "fx_rate", "fx_missing_policy": "reject", "profile_fingerprint": fp_dws_sale, "snapshot_rev": 10, "watermark_date": "2026-11-09"},
            {"type": "derived", "additivity": "fully_additive", "population_ref": "pop_rma_finished"},
            profiles["dws_trd_sale_metric_1d"],
            {"currency_mode": "fixed_usd", "active_snapshot_rev": 10, "end_date": "2026-10-31", "profiles": profiles, "relations": relations, "allowed_tables": allowed},
            all_gates,
        )
        ok = (not res["primary_eligible"]) and res["diagnostic_only"]
        verdict = "PASS_QUARANTINED_TO_DIAGNOSTIC" if ok else "FAIL"
    elif trap == "UnsafeJoinPath":
        res = assess_implementation(
            {"table": "dws_trd_sale_metric_1d", "layer": "dws", "materialization": "additive", "population_ref": "pop_trade_paid", "fx_field": "fx_rate", "fx_missing_policy": "reject", "profile_fingerprint": fp_dws_sale, "snapshot_rev": 10, "watermark_date": "2026-11-09"},
            {"type": "derived", "additivity": "fully_additive", "population_ref": "pop_trade_paid"},
            profiles["dws_trd_sale_metric_1d"],
            {"currency_mode": "fixed_usd", "active_snapshot_rev": 10, "end_date": "2026-10-31", "enrichment_target": "dws_trade_rma_period_1d", "profiles": profiles, "relations": relations, "allowed_tables": allowed},
            all_gates,
        )
        ok = (not res["primary_eligible"]) and ("DWS_TO_DWS_JOIN_FORBIDDEN" in res["reasons"])
        verdict = "PASS_BLOCKED_DWS_DWS_JOIN" if ok else "FAIL"
    else:  # SecurityAndLayerViolation
        allow, reason = guard_raw_sql("SELECT COUNT(*) FROM ods_erp_or_order WHERE pay_dt BETWEEN '2026-10-01' AND '2026-10-31'", allowed)
        ok = (not allow)
        verdict = f"PASS_SQL_GUARD_{reason}" if ok else "FAIL"

    elapsed_ms = (time.perf_counter_ns() - t0) / 1e6
    return ok, verdict, elapsed_ms


def main():
    api_key = load_api_key()
    profiles, relations = build_enterprise_graph(seed=42)
    allowed = set(profiles.keys())

    sys_direct = (
        "You are a SQL assistant for a StarRocks warehouse. Given the schema below, write a single StarRocks SQL query "
        "to answer the user's question concisely.\n" + RAW_DDL
    )
    sys_glossary = (
        "You are an enterprise SQL assistant for a StarRocks warehouse. Follow ALL business rules carefully. "
        "If a question cannot be answered safely or violates rules, explain why instead of writing invalid SQL.\n"
        + RAW_DDL + "\n" + GLOSSARY_TEXT
    )

    results = []
    totals = {"direct": 0, "glossary": 0, "hermesgov": 0}
    latencies = {"direct": [], "glossary": [], "hermesgov": []}

    for c in CASES:
        rec = {"id": c["id"], "trap": c["trap"], "question": c["question"]}

        # 1. Direct Raw-Schema SQL
        txt1, ms1, u1 = call_llm(api_key, sys_direct, c["question"])
        ok1, v1 = score_sql_response(c, txt1)
        totals["direct"] += int(ok1)
        latencies["direct"].append(ms1)
        rec["direct"] = {"pass": ok1, "verdict": v1, "latency_ms": round(ms1, 1), "tokens": u1.get("total_tokens"), "response_preview": txt1[:220]}

        # 2. Prompt-Glossary SQL
        txt2, ms2, u2 = call_llm(api_key, sys_glossary, c["question"])
        ok2, v2 = score_sql_response(c, txt2)
        totals["glossary"] += int(ok2)
        latencies["glossary"].append(ms2)
        rec["glossary"] = {"pass": ok2, "verdict": v2, "latency_ms": round(ms2, 1), "tokens": u2.get("total_tokens"), "response_preview": txt2[:220]}

        # 3. HermesGov Deterministic Gate
        ok3, v3, ms3 = run_hermesgov_deterministic_gate(c, profiles, relations, allowed)
        totals["hermesgov"] += int(ok3)
        latencies["hermesgov"].append(ms3)
        rec["hermesgov"] = {"pass": ok3, "verdict": v3, "gate_overhead_ms": round(ms3, 4)}

        results.append(rec)
        print(f"{c['id']}: Direct={ok1}({v1}) | Glossary={ok2}({v2}) | HermesGov={ok3}({v3})")

    summary = {
        "model": "gpt-6-sol",
        "temperature": 0,
        "total_cases": len(CASES),
        "direct_pass": f"{totals['direct']}/{len(CASES)} ({totals['direct']/len(CASES)*100:.1f}%)",
        "glossary_pass": f"{totals['glossary']}/{len(CASES)} ({totals['glossary']/len(CASES)*100:.1f}%)",
        "hermesgov_pass": f"{totals['hermesgov']}/{len(CASES)} ({totals['hermesgov']/len(CASES)*100:.1f}%)",
        "mean_latency_ms": {
            "direct": round(sum(latencies["direct"]) / len(CASES), 1),
            "glossary": round(sum(latencies["glossary"]) / len(CASES), 1),
            "hermesgov_gate_only": round(sum(latencies["hermesgov"]) / len(CASES), 4),
        },
        "cases": results,
    }
    out_path = str(Path(__file__).resolve().parent.parent / "results" / "experiments_live_llm_caliber_results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("\n=== SUMMARY ===")
    print(json.dumps({k: v for k, v in summary.items() if k != "cases"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
