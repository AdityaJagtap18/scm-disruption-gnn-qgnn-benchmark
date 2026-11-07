# Research Validation Prompt Library

This directory is a phase-gated prompt library for completing the remaining
research validation work on the GAT/GCN extension to the classical-GNN vs.
hybrid-QGNN supply-chain risk prediction project. It is a set of
instructions for an AI coding agent (or a human researcher) to follow,
**not** a record of experiments already run — nothing under `prompts/` ran
any model training or evaluation. All experimental results it refers to
either already exist in `experiments/` and `docs/results/`, or are the
target output of a future phase.

## 1. Why this exists

The GAT/GCN extension (`docs/phases/GAT_GCN_EXTENSION_PLAN.md`) has working
models, a determinism fix, and an initial n=30 significance test — but
several research-validity gaps remain open (see
`00_REPOSITORY_AUDIT.md` §6 and §9 for the full list): no severity/OOD
evaluation for GAT/GCN, no linear-probe RQ3 replication, no post-hoc
calibration correction, no multiple-comparisons correction, no effect-size/
CI reporting, and no re-verified GraphSAGE reference under the determinism
fix. Running these ad hoc, one at a time, in a fresh conversation each time,
risks exactly the failure modes this library exists to prevent:
architecture drift, silent test-set leakage, un-traceable statistics, and
overwritten historical results.

This library breaks the remaining work into eight sequential, independently
gated phases, each with its own prompt, so that an agent can be pointed at
one phase at a time and cannot wander into the next one, or into
"improving" something out of scope, without the user explicitly saying so.

## 2. Research objectives

See `00_REPOSITORY_AUDIT.md` for the full repository findings. In short:
establish whether GAT and GCN hold up under severity/out-of-distribution
evaluation, whether the GraphSAGE "linear probe beats downstream head"
finding (RQ3) replicates for GAT/GCN, whether classical-vs-quantum
calibration gaps are correctable post-hoc, whether the existing
significance claims survive multiple-comparisons correction and an
effect-size/CI treatment, and whether the historical GraphSAGE reference
reproduces under the current determinism fix — then consolidate all of it
into one paper-ready results document.

## 3. Folder structure

```
prompts/
├── README.md                              — this file
├── MASTER_EXECUTION_PROMPT.md              — the controller: read this to decide what to run next
├── EXECUTION_PROTOCOL.md                   — the shared Understand→Plan→Implement→Test→Validate→Document→Sign-off workflow every phase follows
├── RESEARCH_EXECUTION_STATUS.md            — the single source of truth for phase status
├── 00_REPOSITORY_AUDIT.md                  — completed audit; read before any phase
├── phases/
│   ├── 01_SEVERITY_OOD_EVALUATION.md
│   ├── 02_LINEAR_PROBE_RQ3.md
│   ├── 03_CALIBRATION_RECALIBRATION.md
│   ├── 04_MULTIPLE_COMPARISONS.md
│   ├── 05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md
│   ├── 06_GRAPHSAGE_REPRODUCIBILITY.md
│   └── 07_RESULTS_CONSOLIDATION.md
└── templates/
    ├── EXPERIMENT_REPORT_TEMPLATE.md
    ├── TEST_REPORT_TEMPLATE.md
    └── PHASE_SIGNOFF_TEMPLATE.md
```

## 4. Phase dependencies

```
00 (audit, COMPLETE)
 └─▶ 01 severity/OOD eval
      ├─▶ 02 linear-probe RQ3        (needs 01's GAT/GCN checkpoints)
      └─▶ 03 calibration/recal.      (needs 01's test predictions)
           ├─▶ 04 multiple comparisons   (needs raw p-values from 01-03)
           └─▶ 05 effect sizes/CIs       (same inputs as 04, parallel OK)
 06 GraphSAGE reproducibility         (independent of 01-05, parallel OK)
 07 consolidation                     (needs ALL of 01-06 COMPLETE)
```

Full rationale for each dependency is in `00_REPOSITORY_AUDIT.md` §11.

## 5. How to execute a phase

1. Read `MASTER_EXECUTION_PROMPT.md`.
2. It will point you to `RESEARCH_EXECUTION_STATUS.md` to find the first
   non-`COMPLETE` phase.
3. Load **only** that phase's file from `phases/` — do not read ahead.
4. Follow `EXECUTION_PROTOCOL.md` step by step: Understand, Plan (then stop
   for approval), Implement, Test, Validate, Document, Sign off.
5. Fill `templates/EXPERIMENT_REPORT_TEMPLATE.md` and
   `templates/TEST_REPORT_TEMPLATE.md` as you go — not retroactively from
   memory after the fact.
6. Produce a `templates/PHASE_SIGNOFF_TEMPLATE.md` instance at the end.

Example instruction to give an AI coding agent:

> Read `prompts/MASTER_EXECUTION_PROMPT.md` and
> `prompts/RESEARCH_EXECUTION_STATUS.md`. Determine the first pending phase.
> Load only its corresponding prompt from `prompts/phases/`. Follow the
> audit→plan→approval→implementation→testing→validation→documentation→
> sign-off workflow in `prompts/EXECUTION_PROTOCOL.md`. Do not execute
> future phases.

## 6. How to approve progression

Every phase prompt ends with an explicit instruction not to proceed
automatically. After a phase's sign-off document says `COMPLETE`, the agent
updates `RESEARCH_EXECUTION_STATUS.md` and stops. The user reviews the
sign-off document (and, ideally, spot-checks a result or two against the
cited artifact files) and then tells the agent, in a new message, to start
the next phase. There is no flag or setting that causes auto-progression —
this is intentional.

## 7. Testing expectations

Every phase has its own "Testing requirements" section covering, at minimum:
leakage checks, split-construction checks, metric-validation against an
independently computed reference, and reproducibility checks. A test is
only ever reported as passing if it was actually executed in that session —
`EXECUTION_PROTOCOL.md` Step D is explicit about this, and
`templates/TEST_REPORT_TEMPLATE.md`'s "Log Reference" column exists
specifically to make that checkable later.

## 8. How to interpret phase reports

Each phase produces two documents: an experiment report (what was done, what
was found) and a phase sign-off (whether the phase counts as finished). The
sign-off's `Final Status` field is the only thing that should ever change
`RESEARCH_EXECUTION_STATUS.md`. If a report's prose says something is "done"
but the sign-off says `BLOCKED`, trust the sign-off — it exists precisely to
prevent an optimistic narrative from papering over an unresolved test
failure or missing artifact.

## 9. How to recover from a blocked phase

A `BLOCKED` sign-off names the specific blocker (a failed test, a missing
prerequisite artifact, an unresolved provenance gap — e.g. Phase 04's
opening requirement to either find or recreate the untraceable n=30
significance script). Do not route around a blocked phase by skipping to a
later one; later phases depend on exactly the artifacts the blocked phase
was supposed to produce. Resolve the named blocker, re-run Steps D-G of
`EXECUTION_PROTOCOL.md` for that phase, and produce a new sign-off. Only
once it says `COMPLETE` does the pipeline move on.

## 10. How to maintain reproducibility

- Every run goes in a new timestamped experiment directory; nothing is ever
  overwritten (`00_REPOSITORY_AUDIT.md` §1, §9).
- Every config, seed, and command actually run is recorded in the
  experiment report — not summarized or paraphrased.
- Every reusable function cited in `00_REPOSITORY_AUDIT.md` §5 must be
  reused, not reimplemented, to avoid two slightly-different metric or
  calibration computations silently drifting apart across phases.
- Historical and reproduced values are always labeled separately
  (`phases/07_RESULTS_CONSOLIDATION.md`) — never blended.
- The entire GAT/GCN extension was uncommitted at the time of the audit
  (`00_REPOSITORY_AUDIT.md` §7) — Phase 01 raises this with the user before
  building further on top of an unsaved baseline.
