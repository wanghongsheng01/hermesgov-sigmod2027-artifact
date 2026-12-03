#!/usr/bin/env python3
"""SIGMOD 2027 Industrial Track v3.0 Master Figure Suite for HermesGov.

Implements all visual rules from `ccfa-visual-table-ref-mastery` & `sigmod-industrial-figure-craft`:
  - Figure 1 (`fig_architecture.pdf`): 3-column orthogonal architecture with concrete Path 1/2/3
    mechanism + microsecond badges inside the Hero Planner, wide non-crowded Pass/Fail channels,
    and zero badge-border overlaps.
  - Figure 2 (`fig_production_evolution.pdf`): 213-query contract evolution + 50-query manual
    boundary audit with shaded 14 pp audit-gap band and roomy bar labels.
  - Figure 3 (`fig_ablation_latency.pdf`): 3-panel overhead, 36->1,599-table O(1) scale invariance,
    and end-to-end log latency share with crisp inter-bar separation (zero touching labels).
  - Figure 4 (`fig_caliber_traps.pdf`): Shared-Y-axis aligned 3-panel horizontal matrix across all
    6 named foundation models + shaded HermesGov spotlight row — eliminating 100% of vertical
    x-tick collisions and cramped in-bar labels.
"""

import json
import os
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle
from matplotlib.lines import Line2D
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sigmod_arch_primitives import PALETTE as P, draw_zone, draw_diamond, draw_badge, draw_ortho_arrow

ROOT = str(Path(__file__).resolve().parent.parent)
BASE = os.path.join(ROOT, 'results')
FIG_DIR = os.path.join(ROOT, 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

C_NAVY  = '#0B4F8C'
C_TEAL  = '#0D7C66'
C_AMBER = '#D97706'
C_VERM  = '#C94A1E'
C_SKY   = '#5B9BD5'
C_SLATE = '#334155'
C_GRAY  = '#64748B'

with open(os.path.join(BASE, 'experiments_microbench_results.json')) as f:
    MB = json.load(f)
with open(os.path.join(BASE, 'experiments_tpcds_public_microbench.json')) as f:
    TPC = json.load(f)
with open(os.path.join(BASE, 'experiments_stage2_formal_scale.json')) as f:
    S2 = json.load(f)['estate_scale_and_hit_ratio_sweep']
with open(os.path.join(BASE, 'experiments_6model_dual_benchmark.json')) as f:
    B6 = json.load(f)['results']
with open(os.path.join(BASE, 'experiments_sota_2025_2026_comparators.json')) as f:
    SOTA = json.load(f)['workload_b_live_288_llm_interception']


def save_both(fig, stem):
    pdf_p = os.path.join(FIG_DIR, f'{stem}.pdf')
    fig.savefig(pdf_p, format='pdf', bbox_inches='tight', pad_inches=0.03)
    plt.close(fig)
    print('Saved:', pdf_p)


# ============================================================================
# FIGURE 1: System Architecture (fig_architecture.pdf) — Strictly Planar, 0 Collisions
# ============================================================================
def _card(ax, x, y, w, h, title, body='', fc='#FFFFFF', ec='#94A3B8', lw=0.8,
          tc='#0F172A', bc='#334155', tfs=6.0, bfs=5.0, r=0.45, z=3):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0.04,rounding_size={r}',
                       facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
    ax.add_patch(p)
    if body:
        n_lines = body.count('\n') + 1
        ty = y + h * (0.76 if n_lines >= 2 else 0.68)
        by = y + h * (0.36 if n_lines >= 2 else 0.34)
        ax.text(x + w / 2, ty, title, ha='center', va='center',
                fontsize=tfs, fontweight='bold', color=tc, zorder=z + 1)
        ax.text(x + w / 2, by, body, ha='center', va='center',
                fontsize=bfs, color=bc, linespacing=1.14, zorder=z + 1)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha='center', va='center',
                fontsize=tfs, fontweight='bold', color=tc, zorder=z + 1)


def _path_operator_card(ax, x, y, w, h, title, formula, lat_badge, z=4):
    p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.04,rounding_size=0.40',
                       facecolor='#F4F9FF', edgecolor=P['hero_mid'], linewidth=0.8, zorder=z)
    ax.add_patch(p)
    bar = FancyBboxPatch((x + 0.30, y + 0.50), 0.50, h - 1.00,
                         boxstyle='round,pad=0.02,rounding_size=0.18',
                         facecolor=P['hero_dark'], edgecolor='none', zorder=z + 1)
    ax.add_patch(bar)
    ax.text(x + 1.35, y + h * 0.69, title, ha='left', va='center',
            fontsize=5.05, fontweight='bold', color=P['hero_dark'], zorder=z + 2)
    ax.text(x + 1.35, y + h * 0.31, formula, ha='left', va='center',
            fontsize=4.50, color='#334155', zorder=z + 2)
    bw, bh = 6.3, 2.3
    bx, by = x + w - bw - 0.60, y + (h - bh) / 2
    pill = FancyBboxPatch((bx, by), bw, bh, boxstyle='round,pad=0.04,rounding_size=0.32',
                          facecolor='#FFFFFF', edgecolor=P['hero_dark'], linewidth=0.65, zorder=z + 3)
    ax.add_patch(pill)
    ax.text(bx + bw / 2, by + bh / 2, lat_badge, ha='center', va='center',
            fontsize=4.55, fontweight='bold', color=P['hero_dark'], zorder=z + 4)


def _datastore_card(ax, x, y, w, h, title, body='', fc='#FEF3C7', top_fc='#FDE68A',
                    ec='#B45309', tc='#78350F', bc='#78350F', tfs=5.2, bfs=4.65, lw=0.9, z=3):
    """Clean rounded data-store card with top header band (zero ellipse-border artifacts)."""
    p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.04,rounding_size=0.50',
                       facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
    ax.add_patch(p)
    band_h = min(1.3, h * 0.16)
    band = FancyBboxPatch((x + 0.25, y + h - band_h - 0.15), w - 0.50, band_h,
                          boxstyle='round,pad=0.01,rounding_size=0.25',
                          facecolor=top_fc, edgecolor='none', zorder=z + 1)
    ax.add_patch(band)
    usable_h = h - band_h
    n_lines = body.count('\n') + 1
    ty = y + usable_h * (0.74 if n_lines >= 2 else 0.68)
    by = y + usable_h * (0.34 if n_lines >= 2 else 0.34)
    ax.text(x + w / 2, ty, title, ha='center', va='center',
            fontsize=tfs, fontweight='bold', color=tc, zorder=z + 2)
    ax.text(x + w / 2, by, body, ha='center', va='center',
            fontsize=bfs, color=bc, linespacing=1.14, zorder=z + 2)


def make_fig1_v3():
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'font.sans-serif': ['Helvetica', 'Arial', 'DejaVu Sans'],
        'pdf.fonttype': 42,
        'ps.fonttype': 42,
    })
    fig, ax = plt.subplots(figsize=(7.15, 4.55))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.axis('off')

    # --- COLUMN I (x=0.6..23.6): Online Query Entry + Offline Governance Plane ---
    draw_zone(ax, 0.6, 48.2, 23.0, 21.0, 'I. Query Entry (Online)',
              bg=P['infra_bg'], edge=P['infra_edge'], header_bg=P['infra_dark'],
              header_fg='#FFFFFF', header_h=3.6, lw=0.85, title_fs=6.1)
    _card(ax, 1.6, 57.6, 21.0, 7.0,
          'Concrete Business Query',
          '"Oct US RMA return rate\nby product category?"',
          fc='#FFFFFF', ec=P['infra_edge'], tc=P['infra_dark'], bc='#1E293B', tfs=5.2, bfs=4.75)
    _card(ax, 1.6, 49.4, 21.0, 6.4,
          'Swappable LLM Parser',
          '6 Foundation Model Families\nTyped Spec S (No Raw SQL)',
          fc='#F1F5F9', ec=P['infra_edge'], tc=P['infra_dark'], bc=P['muted'], tfs=5.2, bfs=4.55)
    draw_ortho_arrow(ax, [(12.1, 57.5), (12.1, 55.9)], color=P['infra_dark'], lw=0.9)

    draw_zone(ax, 0.6, 8.6, 23.0, 37.6, 'Offline Governance Plane',
              bg=P['ctrl_bg'], edge=P['ctrl_edge'], header_bg=P['ctrl_dark'],
              header_fg='#FFFFFF', header_h=3.6, lw=0.9, title_fs=6.1)
    _card(ax, 1.6, 35.4, 21.0, 6.2,
          '1. Metric Def. Center',
          'Atomic / Deriv. · Additivity\n(Zero Physical Table Refs)',
          fc='#FFFFFF', ec='#D97706', lw=0.75, tc=P['ctrl_dark'], tfs=5.2, bfs=4.55)
    _card(ax, 1.6, 27.6, 21.0, 6.2,
          '2. Physical Impl. Center',
          'OneData: Atomic (DWD Only)\nfixed_filters + pop_ref + FX',
          fc='#FFFFFF', ec='#D97706', lw=0.75, tc=P['ctrl_dark'], tfs=5.2, bfs=4.55)
    _card(ax, 1.6, 19.8, 21.0, 6.2,
          '3. Shared Gov. Assets',
          'SHA-256 Profiles · Lineage\nVerified Joins · 86.9K Entities',
          fc='#FFFFFF', ec='#D97706', lw=0.75, tc=P['ctrl_dark'], tfs=5.2, bfs=4.55)
    _datastore_card(ax, 1.6, 9.8, 21.0, 8.2,
                    'Immutable Snapshot (Redis)',
                    '7-Tuple Version Set\n6-Field Warehouse Scope',
                    fc='#FEF3C7', top_fc='#FDE68A', ec='#B45309',
                    tc=P['ctrl_dark'], bc='#78350F', tfs=5.0, bfs=4.55, lw=0.9)
    draw_ortho_arrow(ax, [(12.1, 35.3), (12.1, 33.9)], color=P['ctrl_dark'], lw=0.8)
    draw_ortho_arrow(ax, [(12.1, 27.5), (12.1, 26.1)], color=P['ctrl_dark'], lw=0.8)
    draw_ortho_arrow(ax, [(12.1, 19.7), (12.1, 18.1)], color=P['ctrl_dark'], lw=0.85)

    # --- COLUMN II (x=29.8..68.4): HERO SPOTLIGHT — HermesGov Deterministic Core ---
    draw_zone(ax, 29.8, 8.6, 38.6, 60.6, 'II. HermesGov Deterministic Core',
              bg=P['hero_bg'], edge=P['hero_dark'], header_bg=P['hero_dark'],
              header_fg='#FFFFFF', header_h=3.8, lw=1.35, title_fs=6.2)

    _card(ax, 31.2, 59.8, 35.8, 4.2,
          'Unified MCP Gateway  |  SSO · Tool RBAC · Audit Trace',
          '', fc='#FFFFFF', ec=P['hero_mid'], lw=0.85, tc=P['hero_dark'], tfs=5.0)

    chips = [
        ('Unified\nData', False),
        ('Certified\nKPI', False),
        ('Recursive\nPlanner*', True),
        ('Guarded\nSQL', False),
        ('Scoped\nReport', False),
    ]
    cw, cg = 6.56, 0.75
    for idx, (clbl, is_hero) in enumerate(chips):
        cx = 31.2 + idx * (cw + cg)
        _card(ax, cx, 53.6, cw, 4.5, clbl, '',
              fc=P['hero_dark'] if is_hero else '#FFFFFF',
              ec=P['hero_dark'] if is_hero else P['infra_edge'],
              lw=1.0 if is_hero else 0.7,
              tc='#FFFFFF' if is_hero else P['infra_dark'],
              tfs=4.55, r=0.40)
    draw_ortho_arrow(ax, [(49.1, 59.7), (49.1, 58.2)], color=P['hero_dark'], lw=0.85)

    draw_zone(ax, 31.2, 28.4, 35.8, 23.0, 'Unified Recursive Planner (Alg. 1) & Join BFS (Alg. 2)',
              bg='#FFFFFF', edge=P['hero_mid'], header_bg=P['hero_chip'],
              header_fg=P['hero_dark'], header_h=3.4, lw=0.95, title_fs=5.35, r=0.55)

    _pl_mb = MB['planning_latency_us']
    _path_operator_card(
        ax, 32.2, 42.0, 33.8, 5.2,
        'Path 1: ADS Direct Reuse (Stop-on-Hit)',
        'All 6 equivalence flags attested (Thm. 4.1)',
        f"{_pl_mb['ADS_Direct_Reuse']['p50_us']:.1f} µs P50",
    )
    _path_operator_card(
        ax, 32.2, 35.8, 33.8, 5.2,
        'Path 2: DWS + DIM Unique-Path BFS',
        'Whitelist ≤3 hops · No DWS-DWS · SCD2',
        f"{_pl_mb['DWS_Plus_DIM_3Hop']['p50_us']:.1f} µs P50",
    )
    _path_operator_card(
        ax, 32.2, 29.6, 33.8, 5.2,
        'Path 3: Hybrid Child Expansion',
        'SUM(num)/NULLIF(SUM(den),0) + fixed_filters',
        f"{_pl_mb['Hybrid_Derivative_Ratio']['p50_us']:.1f} µs P50",
    )

    draw_ortho_arrow(ax, [(49.1, 53.5), (49.1, 51.5)], color=P['hero_dark'], lw=0.95)

    # Bottom of Col II: 8-Dimension Gate + AST SQL Guard
    _card(ax, 31.2, 10.6, 18.6, 14.6,
          '8-Dim Cert. Gate\n& 7-Tuple Fence',
          'Additivity · Pop. Eq. · FX\nSHA-256 Drift · Watermark\nFail-Closed Verification',
          fc='#FFFFFF', ec=P['hero_dark'], lw=1.15, tc=P['hero_dark'], bc='#334155', tfs=5.30, bfs=4.60)
    _card(ax, 53.0, 10.6, 14.0, 14.6,
          'AST SQL Guard',
          'sqlglot StarRocks\nTenant Inject\nNo ODS · EXPLAIN',
          fc='#FFFFFF', ec=P['hero_mid'], lw=0.9, tc=P['hero_dark'], bc=P['muted'], tfs=5.20, bfs=4.60)

    draw_ortho_arrow(ax, [(40.5, 28.3), (40.5, 25.3)], color=P['hero_dark'], lw=0.95)
    draw_ortho_arrow(ax, [(49.9, 17.9), (52.9, 17.9)], color=P['hero_dark'], lw=0.95)

    # --- COLUMN III (x=73.4..96.8): 100% PLANAR STACK (ZERO CROSSINGS) ---
    draw_zone(ax, 73.4, 43.2, 23.4, 26.0, 'IIIa. Execution & Primary KPI',
              bg=P['infra_bg'], edge=P['infra_edge'], header_bg=P['infra_dark'],
              header_fg='#FFFFFF', header_h=3.6, lw=0.85, title_fs=5.9)
    _card(ax, 74.5, 57.6, 21.2, 7.0,
          'Certified Primary KPI',
          'Exact Num/Den + Provenance\n(100% Invariants Enforced)',
          fc=P['ok_bg'], ec=P['ok_edge'], lw=1.05, tc=P['ok_dark'], bc='#115E59', tfs=5.25, bfs=4.65)
    _datastore_card(ax, 74.5, 44.6, 21.2, 10.8,
                    'StarRocks Warehouse',
                    '105 Core Non-ODS Tables\nADS 30 · DWS 13 · DWD 11\nEstate: 1,599 Tables / 9 DBs',
                    fc='#FFFFFF', top_fc='#E2E8F0', ec='#64748B',
                    tc=P['infra_dark'], bc=P['muted'], tfs=5.15, bfs=4.55, lw=0.9)
    draw_ortho_arrow(ax, [(85.1, 55.5), (85.1, 57.5)], color=P['ok_edge'], lw=1.0)

    draw_zone(ax, 73.4, 26.0, 23.4, 15.0, 'IIIb. Quarantine & Refusal',
              bg=P['warn_bg'], edge=P['warn_edge'], header_bg=P['warn_dark'],
              header_fg='#FFFFFF', header_h=3.4, lw=0.85, title_fs=5.9)
    _card(ax, 74.5, 27.4, 21.2, 9.6,
          'Diagnostic / Clean Refusal',
          'Uncertified Pop. Quarantine\nStale Hash · Unmodeled\n(Zero Silent Corruption)',
          fc='#FFFFFF', ec=P['warn_edge'], lw=0.95, tc=P['warn_dark'], bc='#7C2D12', tfs=5.15, bfs=4.60)

    draw_zone(ax, 73.4, 8.6, 23.4, 15.2, 'Closed-Loop Audit',
              bg=P['ctrl_bg'], edge=P['ctrl_edge'], header_bg=P['ctrl_dark'],
              header_fg='#FFFFFF', header_h=3.4, lw=0.9, title_fs=5.9)
    _card(ax, 74.5, 10.0, 21.2, 9.8,
          'Daily Reconcile & 7-Code Audit',
          'Daily Drift Tickets (646 / 97d)\nERP-vs.-MCP Cross-Check\nAuto-Invalidate Stale Hash',
          fc='#FFFFFF', ec='#D97706', lw=0.8, tc=P['ctrl_dark'], bc='#78350F', tfs=4.95, bfs=4.55)

    # --- INTER-ZONE PLANAR ORTHOGONAL CHANNELS (Zone-border to Zone-border, ZERO crossings) ---
    # (1) Query Entry -> Core (horizontal at y=58.0, wide gutter x=23.6..29.8)
    draw_ortho_arrow(ax, [(23.7, 58.0), (29.7, 58.0)], color=P['hero_dark'], lw=1.1)
    ax.text(26.7, 60.4, 'Spec S', ha='center', va='center', fontsize=4.9, fontweight='bold', color=P['hero_dark'])

    # (2) Offline Governance -> Core (horizontal dashed at y=22.0)
    draw_ortho_arrow(ax, [(23.7, 22.0), (29.7, 22.0)], color='#B45309', lw=1.0, ls='--')
    ax.text(26.7, 24.4, 'Snap.', ha='center', va='center', fontsize=4.9, fontweight='bold', color=P['ctrl_dark'])

    # (3) Core -> IIIa Execution & Certified KPI (Pass, horizontal at y=53.0)
    draw_ortho_arrow(ax, [(68.5, 53.0), (73.3, 53.0)], color=P['ok_edge'], lw=1.1)
    ax.text(70.9, 55.5, 'Pass', ha='center', va='center', fontsize=5.1, fontweight='bold', color=P['ok_dark'])

    # (4) Core -> IIIb Quarantine / Refusal (Fail, horizontal dashed at y=33.5)
    draw_ortho_arrow(ax, [(68.5, 33.5), (73.3, 33.5)], color=P['warn_edge'], lw=1.0, ls='--')
    ax.text(70.9, 36.0, 'Fail', ha='center', va='center', fontsize=5.1, fontweight='bold', color=P['warn_dark'])

    # (5) IIIa StarRocks -> Closed-Loop Audit (outer-right channel x=98.7, ZERO crossings)
    draw_ortho_arrow(ax, [(96.9, 51.0), (98.7, 51.0), (98.7, 16.0), (96.9, 16.0)],
                     color='#B45309', lw=0.95, ls='--')

    # (6) Bottom Feedback Loop: Closed-Loop Audit -> Offline Governance Plane (y=5.4, text cleanly below arrow!)
    draw_ortho_arrow(ax, [(85.1, 8.5), (85.1, 5.4), (12.1, 5.4), (12.1, 8.5)],
                     color='#B45309', lw=1.0, ls='--')
    ax.text(49.0, 3.6, 'Drift Auto-Stale & Governance Feedback Loop', ha='center', va='center',
            fontsize=5.5, fontweight='bold', color=P['ctrl_dark'])

    # --- Bottom 1-Line Legend (y=1.2) ---
    ly = 1.2
    ax.plot([2.0, 5.5], [ly, ly], color=P['hero_dark'], lw=1.1)
    ax.text(6.6, ly, 'Online Governed Query Path', ha='left', va='center', fontsize=5.5, color=P['text'])

    ax.plot([34.5, 38.0], [ly, ly], color='#B45309', lw=1.0, ls='--')
    ax.text(39.1, ly, 'Offline Snapshot / Drift Feedback', ha='left', va='center', fontsize=5.5, color=P['text'])

    leg_box = FancyBboxPatch((69.5, ly - 0.70), 2.5, 1.4, boxstyle='round,pad=0.04,rounding_size=0.25',
                             facecolor=P['hero_bg'], edgecolor=P['hero_dark'], lw=1.0)
    ax.add_patch(leg_box)
    ax.text(73.0, ly, 'HermesGov Core (*Pilot Branch)', ha='left', va='center',
            fontsize=5.5, color=P['hero_dark'], fontweight='bold')

    save_both(fig, 'fig_architecture')


# ============================================================================
#SHARED SERIF RC FOR DATA CHARTS (Figures 2, 3, 4)
# ============================================================================
def _set_chart_rc():
    plt.rcParams.update({
        'font.family': 'serif',
        'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
        'mathtext.fontset': 'stix',
        'font.size': 8.2,
        'axes.titlesize': 8.8,
        'axes.labelsize': 8.1,
        'xtick.labelsize': 7.4,
        'ytick.labelsize': 7.4,
        'legend.fontsize': 7.2,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'pdf.fonttype': 42,
        'ps.fonttype': 42,
    })


# ============================================================================
# FIGURE 2: Production Evolution & 50-Query Audit Gap (fig_production_evolution.pdf)
# ============================================================================
def make_fig2_v3():
    _set_chart_rc()
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.05, 2.48), gridspec_kw={'width_ratios': [1.0, 1.08]}
    )

    versions = ['Iter. 1\n(Initial)', 'Iter. 2\n(Aligned)', 'Iter. 3\n(Hardened)']
    x = np.arange(len(versions))
    w = 0.25
    probe_pass = [64, 102, 109]
    route_mis  = [58, 36, 36]
    sem_mis    = [28, 6, 0]

    b1 = ax1.bar(x - w, probe_pass, width=w, color=C_NAVY, edgecolor='#0F172A', lw=0.55, label='Probe Pass')
    b2 = ax1.bar(x,     route_mis,  width=w, color=C_AMBER, edgecolor='#0F172A', lw=0.55, hatch='///', label='Route Mismatch')
    b3 = ax1.bar(x + w, sem_mis,    width=w, color=C_VERM, edgecolor='#0F172A', lw=0.55, hatch='xxx', label='Sem. Mismatch')

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 2.3, f'{int(h)}',
                     ha='center', va='bottom', fontsize=7.3, fontweight='bold', color='#0F172A')

    ax1.annotate('28 → 0', xy=(2 + w, 12.0), xytext=(2 + w, 58),
                 ha='center', va='center', fontsize=6.9, fontweight='bold', color=C_VERM,
                 bbox=dict(boxstyle='round,pad=0.22', facecolor='#FFF5F2', edgecolor=C_VERM, lw=0.75),
                 arrowprops=dict(arrowstyle='->', color=C_VERM, lw=0.95))

    ax1.set_xticks(x)
    ax1.set_xticklabels(versions, fontsize=7.4)
    ax1.set_xlim(-0.52, 2.60)
    ax1.set_ylabel('Queries (out of 213)')
    ax1.set_ylim(0, 130)
    ax1.set_title('(a) 213-Query Production Library Evolution', fontweight='bold', pad=21)
    ax1.grid(axis='y', linestyle=':', alpha=0.4)
    ax1.set_axisbelow(True)
    ax1.legend(loc='lower center', bbox_to_anchor=(0.5, 1.00), ncol=3, frameon=False,
               handlelength=1.15, columnspacing=0.85, fontsize=7.1)

    # Panel (b): 50-Query Manual Boundary Audit
    cats = ['SQL Exec.\n& Ans.', 'Auto Obs.\nPass', 'Human\nFaithful', 'Correct\nRefusal', 'Silent Sem.\nError']
    vals = [33, 34, 27, 3, 6]
    pcts = ['66.0%', '68.0%', '54.0%', '6.0%', '12.0%\n(18.2% SQL)']
    cols = [C_SKY, C_NAVY, C_TEAL, '#94A3B8', C_VERM]
    hatches = ['', '', '', '...', 'xxx']
    x2 = np.arange(len(cats))
    bars2 = ax2.bar(x2, vals, width=0.60, color=cols, edgecolor='#0F172A', lw=0.55, zorder=3)
    for idx, (bar, h_pat, v, p) in enumerate(zip(bars2, hatches, vals, pcts)):
        if h_pat:
            bar.set_hatch(h_pat)
        lbl = f'{v}\n({p})' if '\n' not in p else f'{v}\n{p}'
        if idx == 2:
            ax2.text(bar.get_x() + bar.get_width() / 2, v * 0.52, lbl,
                     ha='center', va='center', fontsize=6.4, fontweight='bold', color='white', zorder=4)
        else:
            ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.95, lbl,
                     ha='center', va='bottom', fontsize=6.6, fontweight='bold', color='#0F172A',
                     bbox=dict(boxstyle='square,pad=0.04', facecolor='white', alpha=0.88, edgecolor='none'), zorder=4)

    ax2.fill_between([1.70, 2.30], 27, 34, color='#FDECE7', edgecolor=C_VERM,
                     linestyle='--', linewidth=0.8, zorder=2)
    ax2.text(2.0, 30.5, '−7', ha='center', va='center', fontsize=7.2, fontweight='bold', color=C_VERM, zorder=4)
    ax2.plot([1.30, 2.30], [34, 34], color=C_VERM, linestyle='--', lw=0.85, zorder=3)
    ax2.annotate('14 pp Audit Gap\n(Auto 68% vs. Faithful 54%)',
                 xy=(2.30, 30.8), xytext=(3.36, 39.2),
                 ha='center', va='center', fontsize=6.6, fontweight='bold', color=C_VERM,
                 bbox=dict(boxstyle='round,pad=0.22', facecolor='#FFF5F2', edgecolor=C_VERM, lw=0.75),
                 arrowprops=dict(arrowstyle='->', color=C_VERM, lw=0.9, connectionstyle='arc3,rad=0.14'),
                 zorder=5)

    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=7.1)
    ax2.set_xlim(-0.55, 4.62)
    ax2.set_ylabel('Queries (out of 50)')
    ax2.set_ylim(0, 46.5)
    ax2.set_title('(b) 50-Query Manual Boundary Audit', fontweight='bold', pad=21)
    ax2.grid(axis='y', linestyle=':', alpha=0.4)
    ax2.set_axisbelow(True)

    plt.tight_layout(w_pad=1.4)
    save_both(fig, 'fig_production_evolution')


# ============================================================================
# FIGURE 3: Overhead, Estate-Scale Invariance & End-to-End Share (fig_ablation_latency.pdf)
# ============================================================================
def make_fig3_v3():
    _set_chart_rc()
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(7.15, 2.48),
        gridspec_kw={'width_ratios': [1.22, 1.12, 0.96]}
    )

    # Panel (a): Cross-Warehouse Path Latency (crisp gap between paired bars -> zero touching labels!)
    pl_l, sg_l = MB['planning_latency_us'], MB['sql_guard_eval']
    pl_t, sg_t = TPC['planning_latency_us'], TPC['sql_guard_eval']
    paths = ['ADS\nDirect', 'AST\nGuard', '3-Hop\nBFS', 'Hybrid\nRatio']
    loc_p50 = [pl_l['ADS_Direct_Reuse']['p50_us'], sg_l['p50_us'],
               pl_l['DWS_Plus_DIM_3Hop']['p50_us'], pl_l['Hybrid_Derivative_Ratio']['p50_us']]
    tpc_p50 = [pl_t['ADS_Direct_Reuse']['p50_us'], sg_t['p50_us'],
               pl_t['DWS_Plus_DIM_3Hop']['p50_us'], pl_t['Hybrid_Derivative_Ratio']['p50_us']]
    loc_p99 = [pl_l['ADS_Direct_Reuse']['p99_us'], sg_l['p95_us'],
               pl_l['DWS_Plus_DIM_3Hop']['p99_us'], pl_l['Hybrid_Derivative_Ratio']['p99_us']]
    tpc_p99 = [pl_t['ADS_Direct_Reuse']['p99_us'], sg_t['p95_us'],
               pl_t['DWS_Plus_DIM_3Hop']['p99_us'], pl_t['Hybrid_Derivative_Ratio']['p99_us']]

    x = np.arange(len(paths))
    w = 0.34
    dx = 0.195  # leaves a crisp 0.05 gap between paired bars!
    b1 = ax1.bar(x - dx, loc_p50, width=w, color=C_NAVY, edgecolor='#0F172A', lw=0.5,
                 label='Enterprise 105 (P50)', zorder=3)
    b2 = ax1.bar(x + dx, tpc_p50, width=w, color=C_TEAL, edgecolor='#0F172A', lw=0.5,
                 hatch='///', label='TPC-DS 36 (P50)', zorder=3)
    ax1.scatter(x - dx, loc_p99, marker='D', s=15, color=C_VERM, edgecolors='#0F172A',
                lw=0.35, zorder=5, label='Tail P99/P95')
    ax1.scatter(x + dx, tpc_p99, marker='D', s=15, color=C_VERM, edgecolors='#0F172A', lw=0.35, zorder=5)

    for idx in range(len(paths)):
        # Left bar (Navy solid -> crisp white P50 text inside bar, zero wide white pill!)
        cx_l = b1[idx].get_x() + w / 2
        ax1.text(cx_l - 0.02, loc_p99[idx] + 0.9, f'{loc_p99[idx]:.1f}', ha='center', va='bottom',
                 fontsize=5.8, fontweight='bold', color=C_VERM, zorder=6)
        ax1.text(cx_l, loc_p50[idx] * 0.48, f'{loc_p50[idx]:.1f}', ha='center', va='center',
                 fontsize=5.7, fontweight='bold', color='white', zorder=6)

        # Right bar (Teal hatched -> compact white pill well within bar width)
        cx_r = b2[idx].get_x() + w / 2
        ax1.text(cx_r + 0.02, tpc_p99[idx] + 0.9, f'{tpc_p99[idx]:.1f}', ha='center', va='bottom',
                 fontsize=5.8, fontweight='bold', color=C_VERM, zorder=6)
        ax1.text(cx_r, tpc_p50[idx] * 0.48, f'{tpc_p50[idx]:.1f}', ha='center', va='center',
                 fontsize=5.6, fontweight='bold', color='#0F172A',
                 bbox=dict(boxstyle='round,pad=0.07', facecolor='white', alpha=0.92, edgecolor='none'), zorder=6)

    ax1.axhline(20.0, color=C_GRAY, linestyle='--', lw=0.75, alpha=0.8, zorder=2)
    ax1.text(-0.46, 20.7, '20 $\\mu$s median budget', fontsize=6.1, style='italic', color=C_SLATE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(paths, fontsize=6.9)
    ax1.set_xlim(-0.54, 3.54)
    ax1.set_ylabel('Latency ($\\mu$s)')
    ax1.set_ylim(0, 29.8)
    ax1.set_title('(a) Path Overhead (105 vs. 36)', fontweight='bold', pad=26)
    ax1.grid(axis='y', linestyle=':', alpha=0.4)
    ax1.set_axisbelow(True)
    ax1.legend(loc='lower center', bbox_to_anchor=(0.50, 1.01), ncol=3, frameon=False,
               handlelength=0.95, columnspacing=0.45, fontsize=6.0)

    # Panel (b): Multi-Scale Estate Invariance (36 -> 1,599 Tables)
    scales = S2['scales']
    sx = np.arange(len(scales))
    un_y   = [S2['unscoped_full_graph'][str(s)]['p50_us'] for s in scales]
    r0_y   = [S2['hermesgov_scoped'][str(s)]['rho_0']['mean_us'] for s in scales]
    r50_y  = [S2['hermesgov_scoped'][str(s)]['rho_50']['mean_us'] for s in scales]
    r100_y = [S2['hermesgov_scoped'][str(s)]['rho_100']['mean_us'] for s in scales]

    ax2.plot(sx, un_y, 's--', color=C_VERM, lw=1.35, markersize=4.4, label='Unscoped $O(|T|)$', zorder=4)
    ax2.plot(sx, r0_y, 'o-', color=C_NAVY, lw=1.45, markersize=4.4, label='Scoped ($\\rho$=0%)', zorder=5)
    ax2.plot(sx, r50_y, '^-', color=C_TEAL, lw=1.25, markersize=4.2, label='Scoped ($\\rho$=50%)', zorder=4)
    ax2.plot(sx, r100_y, 'D:', color=C_AMBER, lw=1.25, markersize=3.9, label='Scoped ($\\rho$=100%)', zorder=4)

    for i, yv in enumerate(un_y):
        lbl = f'{yv:.0f}' if yv < 1000 else f'{yv/1000:.2f}k'
        ax2.text(sx[i], yv * 1.25, lbl, ha='center', va='bottom', fontsize=6.0, fontweight='bold', color=C_VERM)
    ax2.text(sx[-1] - 0.16, r0_y[-1] * 1.32, f'{r0_y[-1]:.1f}$\\mu$s', ha='right', va='bottom',
             fontsize=6.0, fontweight='bold', color=C_NAVY)

    speedup_1599 = int(round(un_y[-1] / r0_y[-1]))
    ax2.annotate('', xy=(3.10, r0_y[-1]), xytext=(3.10, un_y[-1]),
                 arrowprops=dict(arrowstyle='<->', color=C_SLATE, lw=0.9))
    ax2.text(2.04, 30.0, f'{speedup_1599}$\\times$ faster\n$O(1)$ vs. $|T|$ (Thm. 4.2)',
             ha='center', va='center', fontsize=5.85, fontweight='bold', color=C_NAVY,
             bbox=dict(boxstyle='round,pad=0.18', facecolor='#EDF4FB', edgecolor=C_NAVY, lw=0.55), zorder=6)

    ax2.set_yscale('log')
    ax2.set_ylim(0.45, 3600)
    ax2.set_xticks(sx)
    ax2.set_xticklabels(['36', '105', '500', '1,599'], fontsize=7.0)
    ax2.set_xlim(-0.32, 3.34)
    ax2.set_xlabel('Warehouse Tables $|T|$')
    ax2.set_ylabel('Plan Latency ($\\mu$s, log)')
    ax2.set_title('(b) Estate-Scale Invariance', fontweight='bold', pad=26)
    ax2.grid(axis='y', which='major', linestyle=':', alpha=0.4)
    ax2.set_axisbelow(True)
    ax2.legend(loc='lower center', bbox_to_anchor=(0.50, 1.00), ncol=2, frameon=False,
               handlelength=1.15, columnspacing=0.55, fontsize=5.9, labelspacing=0.18)

    # Panel (c): End-to-End Log-Scale Share
    stages = ['ADS Hit\n(Enterprise)', 'Hybrid\n(TPC-DS)', 'Hybrid\n(Enterprise)',
              'Cached\nMCP', 'LLM\nIntent', 'Full Query\n(Iter. 3)']
    ms_vals = [pl_l['ADS_Direct_Reuse']['p50_us'] / 1000.0,
               pl_t['Hybrid_Derivative_Ratio']['p50_us'] / 1000.0,
               pl_l['Hybrid_Derivative_Ratio']['p50_us'] / 1000.0,
               403.4, 2094.3, 25820.0]
    cols3 = [C_NAVY, C_TEAL, C_NAVY, '#2A9D8F', C_AMBER, C_GRAY]
    hatches3 = ['', '///', '///', '', '\\\\\\', '']
    y3 = np.arange(len(stages))
    bars3 = ax3.barh(y3, ms_vals, height=0.58, color=cols3, edgecolor='#0F172A', lw=0.45, zorder=3)
    for bar, hp, v in zip(bars3, hatches3, ms_vals):
        if hp:
            bar.set_hatch(hp)
        lbl = f'{v*1000:.1f}$\\mu$s' if v < 1.0 else (f'{v:.0f}ms' if v < 1000 else f'{v/1000:.1f}s')
        ax3.text(v * 1.48, bar.get_y() + bar.get_height() / 2, lbl,
                 va='center', ha='left', fontsize=6.3, fontweight='bold', color='#0F172A')

    ax3.text(2.4e2, 0.95, '<0.001%\nshare', ha='center', va='center', fontsize=6.1, fontweight='bold',
             color=C_NAVY, bbox=dict(boxstyle='round,pad=0.16', facecolor='#EDF4FB', edgecolor=C_NAVY, lw=0.55))
    ax3.set_xscale('log')
    ax3.set_xlim(1e-3, 1.1e6)
    ax3.set_xticks([1e-3, 1e0, 1e3])
    ax3.set_yticks(y3)
    ax3.set_yticklabels(stages, fontsize=6.6)
    ax3.invert_yaxis()
    ax3.set_xlabel('P50 Latency (ms, log)')
    ax3.set_title('(c) End-to-End Share', fontweight='bold', pad=26)
    ax3.grid(axis='x', which='major', linestyle=':', alpha=0.4)
    ax3.set_axisbelow(True)

    plt.tight_layout(w_pad=0.85)
    save_both(fig, 'fig_ablation_latency')


# ============================================================================
# FIGURE 4: Shared-Y-Axis Aligned Horizontal 3-Panel Matrix (fig_caliber_traps.pdf)
#           Eliminates 100% of x-tick label collisions & cramped in-bar labels!
# ============================================================================
def make_fig4_v3():
    _set_chart_rc()
    MODELS = [
        'Claude-Opus-5.5',
        'GPT-6.2-Sol',
        'Gemini-4-Argon',
        'Kimi-K3.1-Pro',
        'DeepSeek-V4-Pro',
        'Qwen3.8-27B',
    ]
    ROW_LABELS = MODELS + ['Combined-2026*', 'HermesGov (Ours)']
    TENANT_VIOLS = [0, 0, 0, 1, 1, 13]
    lookup = {(r['benchmark'], r['label']): r for r in B6}
    hg_ent_us = MB['planning_latency_us']['Hybrid_Derivative_Ratio']['p50_us']
    hg_tpc_us = TPC['planning_latency_us']['Hybrid_Derivative_Ratio']['p50_us']
    hg_mean_us = 0.5 * (hg_ent_us + hg_tpc_us)

    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(7.15, 2.86), sharey=True,
        gridspec_kw={'width_ratios': [1.02, 1.02, 1.14]}
    )

    n_rows = len(ROW_LABELS)
    y_all = np.arange(n_rows)
    y_m = np.arange(len(MODELS))
    bh = 0.35

    # Spotlight band across all 3 panels for Combined-2026 (row 6) and HermesGov (row 7)
    for ax in (ax1, ax2, ax3):
        ax.axhspan(5.52, 6.48, facecolor='#F8FAFC', edgecolor='none', zorder=0)
        ax.axhspan(6.52, 7.48, facecolor='#EDF4FB', edgecolor='none', zorder=0)
        ax.axhline(5.52, color='#94A3B8', linestyle=':', lw=0.8, zorder=1)
        ax.axhline(6.52, color='#94A3B8', linestyle=':', lw=0.8, zorder=1)

    for ax, bench, title, hg_us in [
        (ax1, 'enterprise', '(a) Enterprise Core (12 Traps)', f'{hg_ent_us:.1f} $\\mu$s'),
        (ax2, 'tpcds',      '(b) Public TPC-DS (12 Traps)',  f'{hg_tpc_us:.1f} $\\mu$s'),
    ]:
        dir_pct = [lookup[(bench, m)]['direct_pct'] for m in MODELS]
        glo_pct = [lookup[(bench, m)]['glossary_pct'] for m in MODELS]
        c26 = SOTA[bench]['Combined-2026']

        b_dir = ax.barh(y_m - bh / 2, dir_pct, height=bh, color=C_VERM, edgecolor='#0F172A',
                        lw=0.48, hatch='xxx', zorder=3)
        b_glo = ax.barh(y_m + bh / 2, glo_pct, height=bh, color=C_AMBER, edgecolor='#0F172A',
                        lw=0.48, hatch='///', zorder=3)
        # Row 6: Combined-2026 (Progent + SQLMesh) wrapping 6-LLM outputs
        ax.barh([6.0 - bh / 2], [c26['direct_pct']], height=bh, color=C_TEAL, edgecolor='#0F172A',
                lw=0.48, hatch='...', zorder=3)
        ax.barh([6.0 + bh / 2], [c26['glossary_pct']], height=bh, color=C_SKY, edgecolor='#0F172A',
                lw=0.48, hatch='///', zorder=3)
        # Row 7: HermesGov deterministic engine
        ax.barh([7.0], [100.0], height=0.52, color=C_NAVY, edgecolor='#0F172A', lw=0.55, zorder=3)
        ax.axvline(100.0, color=C_NAVY, linestyle='--', lw=0.95, alpha=0.65, zorder=1)

        for bar, v in zip(b_dir, dir_pct):
            ax.text(v + 1.6, bar.get_y() + bar.get_height() / 2, f'{v:.0f}%',
                    va='center', ha='left', fontsize=5.8, fontweight='bold', color=C_VERM,
                    bbox=dict(boxstyle='square,pad=0.03', facecolor='white', edgecolor='none', alpha=0.90),
                    zorder=5)
        for bar, v in zip(b_glo, glo_pct):
            ax.text(v + 1.6, bar.get_y() + bar.get_height() / 2, f'{v:.0f}%',
                    va='center', ha='left', fontsize=5.8, fontweight='bold', color='#92400E',
                    bbox=dict(boxstyle='square,pad=0.03', facecolor='white', edgecolor='none', alpha=0.92),
                    zorder=5)
        ax.text(c26['direct_pct'] + 1.6, 6.0 - bh / 2, f"{c26['direct_pct']:.0f}%",
                va='center', ha='left', fontsize=5.8, fontweight='bold', color=C_TEAL, zorder=5)
        ax.text(c26['glossary_pct'] + 1.6, 6.0 + bh / 2, f"{c26['glossary_pct']:.0f}%",
                va='center', ha='left', fontsize=5.8, fontweight='bold', color=C_SLATE, zorder=5)
        ax.text(101.8, 7.0, f'100% ({hg_us})', va='center', ha='left',
                fontsize=5.8, fontweight='bold', color=C_NAVY, zorder=5)

        ax.set_xlim(0, 142)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel('Trap Safety Rate (%)')
        ax.set_title(title, fontweight='bold', pad=7)
        ax.grid(axis='x', linestyle=':', alpha=0.4)
        ax.set_axisbelow(True)

    # Panel (c): Glossary Latency, Prompt Token Bloat & Hardcoded Tenant Leaks
    mean_glo_s = []
    tok_bloat_pct = []
    for m in MODELS:
        r_l, r_t = lookup[('enterprise', m)], lookup[('tpcds', m)]
        lat_s = 0.5 * (r_l['glossary_mean_ms'] + r_t['glossary_mean_ms']) / 1000.0
        mean_glo_s.append(lat_s)
        d_tok = sum(c['direct']['prompt_tokens'] for c in r_l['cases'] + r_t['cases'])
        g_tok = sum(c['glossary']['prompt_tokens'] for c in r_l['cases'] + r_t['cases'])
        tok_bloat_pct.append(100.0 * (g_tok - d_tok) / max(d_tok, 1))

    bar_cols = [C_AMBER if tv == 0 else C_VERM for tv in TENANT_VIOLS]
    bars_c = ax3.barh(y_m, mean_glo_s, height=0.54, color=bar_cols, edgecolor='#0F172A', lw=0.48, zorder=3)
    for idx, bar in enumerate(bars_c):
        tv = TENANT_VIOLS[idx]
        bar.set_hatch('///' if tv == 0 else 'xxx')
        lat = mean_glo_s[idx]
        tb = tok_bloat_pct[idx]
        if tv == 0:
            tag = f'{lat:.1f}s (+{tb:.0f}% tok)'
            tcol = '#0F172A'
        else:
            leak_w = 'leak' if tv == 1 else 'leaks'
            tag = f'{lat:.1f}s (+{tb:.0f}%, {tv} {leak_w}!)'
            tcol = C_VERM
        ax3.text(lat + 0.5, bar.get_y() + bar.get_height() / 2, tag,
                 va='center', ha='left', fontsize=5.8, fontweight='bold', color=tcol, zorder=5)

    # Row 6: Combined-2026 mean LLM glossary latency + 0.8ms AST check (0 tenant leaks, still +52% tok)
    c26_lat = float(np.mean(mean_glo_s))
    ax3.barh([6.0], [c26_lat], height=0.52, color=C_SKY, edgecolor='#0F172A', lw=0.5, hatch='///', zorder=3)
    ax3.text(c26_lat + 0.5, 6.0, f'{c26_lat:.1f}s (+52%, 0 leaks)',
             va='center', ha='left', fontsize=5.8, fontweight='bold', color=C_SLATE, zorder=5)

    # Row 7: HermesGov
    ax3.barh([7.0], [0.12], height=0.52, color=C_NAVY, edgecolor='#0F172A', lw=0.55, zorder=3)
    ax3.text(0.65, 7.0, f'{hg_mean_us:.1f} $\\mu$s (0% +tok, 0 leaks)',
             va='center', ha='left', fontsize=5.9, fontweight='bold', color=C_NAVY, zorder=5)

    ax3.set_xlim(0, 35.5)
    ax3.set_xticks([0, 10, 20, 30])
    ax3.set_xlabel('Mean Glossary Latency (s)')
    ax3.set_title('(c) Glossary Latency, +Tok & Leaks', fontweight='bold', pad=7)
    ax3.grid(axis='x', linestyle=':', alpha=0.4)
    ax3.set_axisbelow(True)

    ax1.set_yticks(y_all)
    ax1.set_yticklabels(ROW_LABELS, fontsize=7.0)
    ytick_objs = ax1.get_yticklabels()
    if len(ytick_objs) >= 2:
        ytick_objs[-2].set_fontweight('bold')
        ytick_objs[-2].set_color(C_TEAL)
        ytick_objs[-1].set_fontweight('bold')
        ytick_objs[-1].set_color(C_NAVY)
    ax1.set_ylim(7.55, -0.58)
    ax2.tick_params(axis='y', left=False)
    ax3.tick_params(axis='y', left=False)

    legend_handles = [
        FancyBboxPatch((0, 0), 1, 1, facecolor=C_NAVY, edgecolor='#0F172A', lw=0.5,
                       label='HermesGov (100%, <20 $\\mu$s)'),
        FancyBboxPatch((0, 0), 1, 1, facecolor=C_VERM, edgecolor='#0F172A', lw=0.5, hatch='xxx',
                       label='Direct-SQL / Leak'),
        FancyBboxPatch((0, 0), 1, 1, facecolor=C_AMBER, edgecolor='#0F172A', lw=0.5, hatch='///',
                       label='Glossary (+8 Rules)'),
        FancyBboxPatch((0, 0), 1, 1, facecolor=C_TEAL, edgecolor='#0F172A', lw=0.5, hatch='...',
                       label='*Progent+SQLMesh (6-LLM)'),
    ]
    fig.legend(handles=legend_handles, loc='upper center', bbox_to_anchor=(0.52, 1.055),
               ncol=4, frameon=False, handlelength=1.15, columnspacing=0.80, fontsize=6.7)

    plt.tight_layout(w_pad=0.65)
    save_both(fig, 'fig_caliber_traps')


if __name__ == '__main__':
    make_fig1_v3()
    make_fig2_v3()
    make_fig3_v3()
    make_fig4_v3()
    print('All 4 SIGMOD v3.0 figures generated cleanly.')
