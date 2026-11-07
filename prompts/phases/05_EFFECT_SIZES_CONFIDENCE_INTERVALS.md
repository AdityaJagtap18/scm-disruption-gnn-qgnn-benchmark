# Phase 05 — Effect Sizes and Confidence Intervals

**Depends on:** at least one of Phases 01-03 COMPLETE (same raw per-seed
metrics Phase 04 uses). Per the audit (§4), no effect-size or
bootstrap-CI code exists anywhere — this phase builds it.
**May run in parallel with Phase 04** once the raw per-seed artifacts it
needs exist — they are independent computations over the same inputs.
**Blocks:** Phase 07.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly.

## Purpose

Strengthen the interpretation of model differences beyond p-values, by
reporting effect size and uncertainty for every primary comparison
established in Phases 01-04.

## Scope

1. For each primary comparison (the same comparison list Phase 04 used,
   reuse that family definition rather than re-deriving a different one),
   determine whether the experimental design is **paired** or **unpaired**:
   - Paired: the same seed produces one GraphSAGE/GAT/GCN run and one
     corresponding quantum-head run, i.e. seed-for-seed correspondence is
     real and intentional (confirm this by checking that both runs used the
     same `--seeds` list and the same data split, not just the same count
     of seeds).
   - Unpaired: no such correspondence exists.
   Do not assume one or the other — verify from the actual run metadata
   (`run_metadata.json` / `config.yaml` seed fields) before choosing.
2. Calculate the appropriate effect-size estimator:
   - Paired samples: Cohen's d for paired differences (or Hedges' g if
     sample size is small, n < 20 — state which was used and why).
   - Unpaired samples: Cohen's d for independent samples, or an appropriate
     alternative (e.g. Cliff's delta) if normality is doubtful — justify the
     choice in the report, don't default silently.
3. Calculate 95% confidence intervals:
   - Use bootstrap CIs (percentile or BCa) when the seed count is small
     (which it is, typically 5) and parametric assumptions are shaky — this
     is likely the default choice here; say so.
   - Use analytic (t-distribution-based) CIs if you can justify the
     normality assumption instead — again, justify, don't default.
4. Report, per primary comparison:
   - Mean performance (both arms).
   - Standard deviation (both arms).
   - Mean difference.
   - Effect size (with the estimator named).
   - 95% confidence interval (with the method named).
   - Corrected p-value (pulled from Phase 04 — do not recompute a different
     p-value here; these two phases must agree on the raw numbers they
     share).
   - Practical interpretation in one or two plain sentences — explicitly
     distinguishing "statistically significant" from "practically
     meaningful" (e.g. a tiny but consistent PR-AUC difference across seeds
     can be statistically significant due to low variance, yet practically
     negligible for the end application — call this out if it applies).

## Non-negotiables

- Do not assume independent samples, and do not use a paired test, without
  first verifying the pairing from run metadata as described above.
- Do not confuse seed-level variability (the thing Phases 01-04 measure —
  uncertainty in "how much does this architecture's performance vary across
  random initializations/seeds") with prediction-level variability
  (uncertainty in "how much does this model's prediction vary across
  individual examples," e.g. a per-example bootstrap over the test set).
  These answer different questions; state explicitly, every time a CI is
  reported, which kind it is.
- Preserve every raw per-seed measurement used in each calculation —
  someone must be able to recompute the effect size and CI from what you
  save, without re-running the original experiments.

## Testing requirements

- Independently validate at least one effect-size calculation against a
  known closed-form example (e.g. a textbook Cohen's d worked example) or a
  second library implementation (`pingouin`, if available, or a manual
  formula check).
- Validate the bootstrap CI construction: run it on a synthetic dataset with
  a known true mean and confirm the interval has approximately the expected
  coverage behavior (e.g. widens with fewer samples, narrows with more).
- Verify the pairing assumption explicitly for every comparison marked
  "paired" — assert the seed lists match element-for-element, not just in
  count.
- Test on a synthetic example where the true effect size is known (simulate
  two groups with a specified mean difference and SD, confirm the computed
  Cohen's d is close to the specified value).
- Verify reproducibility: re-run the bootstrap with the same random seed and
  confirm identical CI bounds.

## Deliverables

- Effect-size and CI computation module (co-locate with or extend Phase 04's
  statistics module rather than duplicating comparison-family logic).
- Full comparison table (mean, SD, mean difference, effect size, CI,
  corrected p-value, interpretation) for every primary comparison.
- Explicit notes on which comparisons used paired vs. unpaired methods and
  why.

## Exit criteria

Every primary comparison established in Phases 01-04 has an appropriate
effect-size estimate and uncertainty interval, independently validated per
the Testing section. Experiment report + phase sign-off produced. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval
before Phase 07.
