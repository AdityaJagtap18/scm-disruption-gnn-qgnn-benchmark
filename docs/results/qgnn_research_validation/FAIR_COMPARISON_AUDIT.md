# Stage 2: Fair Comparison Audit

## 1. Training-budget fairness, verified

Every Stage 2 nonlinear-control run uses the IDENTICAL training
configuration already verified identical across all four Stage 1 arms
(`EXPERIMENTAL_INTEGRITY_REPORT.md` Section 1): `epochs: 100, learning_
rate: 0.001, weight_decay: 0.0001, early_stopping_patience: 10, class_
weighting: balanced`. Confirmed directly from every new run's own saved
`config.yaml`, not assumed from the training script's defaults. No
hyperparameter search of any kind was run for the nonlinear control or
any other arm -- every model uses the SAME, single, pre-declared
configuration; this project's established rule ("do not tune
hyperparameters using test data," carried over from Stage 0/1)
therefore trivially holds, since no tuning loop exists for any arm.

- **Optimizer opportunities**: identical (`torch.optim.Adam`, same
  learning rate/weight decay) for every arm -- confirmed via `qgnn_v2.
  train_v2_head`'s single, unconditional optimizer construction, reused
  unmodified by every arm's training call.
- **Training duration**: identical epoch budget and early-stopping
  patience for every arm; actual stopping epoch varies per run (as
  expected under early stopping), not a source of unfairness since the
  stopping RULE, not the outcome, is what must be held constant.
- **Validation-based selection**: identical (`evaluate_v2`'s
  checkpoint-selection-by-validation-PR-AUC) for every arm.
- **Initialization**: `torch.nn.init`'s PyTorch defaults for every
  classical `Linear`/`GELU` layer, no custom initialization scheme
  introduced for the new nonlinear control (consistent with every other
  classical layer in this project's heads, e.g. `quantum.heads.
  MatchedCapacityClassicalHead`'s own `Linear` layers, which also use
  PyTorch's defaults).
- **No hyperparameter search budget was given to any arm** -- quantum or
  classical -- beyond the single, shared configuration above.

## 2. Parameter-count verification

Every number in `PARAMETER_COUNT_REPORT.csv`/`CLASSICAL_CONTROL_
ARCHITECTURES.md` Section 2 was computed PROGRAMMATICALLY
(`sum(p.numel() for p in model.parameters())`), never hand-estimated,
and cross-checked by a dedicated test
(`tests/test_qgnn_research_validation_nonlinear_control.py::test_
candidate_configs_parameter_counts_match_hand_derivation`) that also
confirms (`test_candidate_configs_are_as_close_as_possible_to_their_
targets`) no untried integer `hidden_dim` in a small neighborhood would
have matched more closely than the ones actually trained.

## 3. Required comparisons, all run at the full n=30 protocol

Per Section 5.4's instruction, for every architecture:

- Full classical vs. quantum: already completed, Stage 1.
- Matched classical vs. quantum: already completed, Stage 1.
- **Nonlinear parameter-matched classical vs. quantum: NEW this stage**,
  see `CLASSICAL_VS_QUANTUM_REPORT.md`/`.csv`.
- Angle vs. amplitude: already completed, Stage 1 (not re-run here,
  since nothing about either arm changed).

## 4. Acceptance criteria

- **Parameter counts independently verified**: confirmed (Section 2).
- **All control models have documented architectures**: confirmed
  (`CLASSICAL_CONTROL_ARCHITECTURES.md`).
- **Training-budget differences documented**: none found (Section 1) --
  explicitly stated as "none," not silently omitted.
- **Same primary split and paired seed protocol**: confirmed -- the
  SAME 30-seed, SAME primary-split data as Stage 1, loaded via the
  identical frozen-encoder-reuse pipeline.
- **All metrics reproducible**: `scripts/run_stage2_nonlinear_control_
  experiment.py` and `scripts/run_stage2_statistical_analysis.py` are
  both fully rerunnable from saved artifacts/checkpoints.
