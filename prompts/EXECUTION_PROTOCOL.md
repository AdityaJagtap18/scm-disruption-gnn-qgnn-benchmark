# Mandatory Execution Protocol

Every phase prompt in `prompts/phases/` requires this exact workflow. Follow it
in order. Do not skip a step. Do not merge steps. Do not start the next phase
without explicit user approval, regardless of how confident you are.

## Step A — Understand

- Read the relevant existing code before writing anything.
- Identify dependencies: what upstream artifacts (splits, embeddings, prior
  phase outputs) does this phase need, and do they exist yet?
- Identify reusable functions. Prefer `scripts/_analysis_common.py` and
  existing evaluation/metric functions over new implementations. If you
  believe no reusable function exists, say so explicitly and justify writing
  a new one.
- Identify expected inputs and outputs for every script you will touch.
- Identify the experimental assumptions already baked into the existing code
  (split definitions, seed handling, preprocessing) and do not silently
  change them.

Do not start coding in this step.

## Step B — Plan

Produce a concise implementation plan containing:

- Files to inspect.
- Files to modify.
- Files to create.
- Functions to reuse (file:function).
- Tests to add.
- Expected outputs (exact file paths).
- Potential risks (leakage, non-determinism, split contamination, etc.).

Present this plan and **wait for explicit user approval** before making any
change to research code, configs, or data. "Approval" means the user said
yes in chat to this specific plan — not a general earlier go-ahead.

## Step C — Implement

- Make the smallest necessary change that satisfies the phase's requirements.
- Follow existing repository conventions (naming, config schema, experiment
  directory layout, logging format).
- Do not refactor code that isn't in scope for this phase.
- Do not change existing experiment configs that have already produced
  accepted results, unless the phase prompt explicitly calls for it.
- Add logging sufficient to reconstruct what ran, with what config, on what
  data, with what seed.
- Make every output reproducible from a documented command.

## Step D — Test

Execute, in this order, and record actual output (not a prediction of what
the output would be):

1. Static checks (lint / type-check if the repo has them configured).
2. Unit tests.
3. Integration tests.
4. Data validation tests (split sizes, label alignment, feature schema).
5. Leakage checks (train/val/test independence, calibration-fit-on-val-only,
   etc., as applicable to the phase).
6. Reproducibility checks (same seed → same result; different seeds →
   recorded variance).
7. Metric validation (cross-check at least one computed metric against an
   independently computed reference value).
8. Relevant regression tests (confirm this phase's changes did not alter the
   output of any previously accepted experiment).

Never report a test as passing unless you actually ran it in this session.
Use `prompts/templates/TEST_REPORT_TEMPLATE.md`.

## Step E — Validate

Compare outputs against independently calculated or previously established
reference values. Check:

- Correct sample counts per split.
- Correct split assignments (no overlap, no leakage).
- Correct labels.
- Correct predictions (shape, range, alignment with labels).
- Correct metric values.
- Correct random seeds recorded.
- Correct statistical assumptions (pairing, independence, distributional
  assumptions behind any test used).

## Step F — Document

Produce an experiment report using
`prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, containing: objective,
methodology, implementation changes, exact commands executed, tests executed
and their results, experiment configuration, results, interpretation,
limitations, and unresolved issues.

## Step G — Sign Off

Produce a phase sign-off document using
`prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

A phase is `COMPLETE` only when:

- All mandatory tests pass.
- All required outputs exist.
- All validation checks pass.
- Results are documented.
- No unresolved critical issues remain.

If any of the above is not true, mark the phase `BLOCKED` and name the exact
blocker. Never silently skip a failed test. Never automatically start the
next phase — update `prompts/RESEARCH_EXECUTION_STATUS.md` to reflect the new
status and stop. The next phase begins only when the user explicitly says to
proceed.

## Standing rules that apply to every phase (do not restate, just obey)

- Preserve existing dataset generation logic, split definitions, and model
  architectures unless the phase explicitly requires a change.
- Never use test data for model selection, calibration fitting, threshold
  selection, or hyperparameter tuning.
- Never tune one model's architecture/hyperparameters more carefully than
  another's when the comparison depends on parity.
- Never overwrite a previous experiment's result directory. New runs get new
  timestamped directories, following the existing
  `experiments/classical_gnn/<timestamp>_<run_name>/` convention.
- Record seeds and determinism settings for every run.
- Never fabricate, round favorably, or omit an inconvenient result.
- Distinguish exploratory analysis from confirmatory analysis explicitly in
  every report.
- Report limitations, negative findings, and failed experiments with the
  same visibility as positive ones.
