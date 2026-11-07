# Experiment Report

> Copy this template into the relevant `docs/results/` or `experiments/<run_dir>/` location
> and fill every section. Do not delete sections that don't apply — write "N/A" and say why.

## Experiment ID
<!-- e.g. PHASE01-GAT-SEVERITY-SEED42, matches the run directory / log name -->

## Research Question
<!-- The specific question this experiment answers. One or two sentences. -->

## Hypothesis
<!-- Stated BEFORE looking at results. If this report is written after the fact,
     say so explicitly and label the hypothesis as post-hoc (exploratory, not confirmatory). -->

## Dataset and Split
- Dataset variant / seed(s): 
- Split file(s) used (exact path): 
- Split type: temporal / severity-OOD / scenario / other
- Train / validation / test sample counts: 
- Class balance per split: 
- Confirmation that split logic was reused from existing code (cite file:function) rather than reimplemented: 

## Model Configuration
- Architecture: GraphSAGE / GAT / GCN / Hybrid-QGNN / linear probe / other
- Config file used (exact path): 
- Classical or quantum head: 
- Hyperparameters (link to config, don't restate exhaustively unless deviating from config): 
- Any deviation from the established config for this architecture, and why: 

## Random Seeds
- Seed(s) used: 
- Determinism settings confirmed (cudnn deterministic flags, PYTHONHASHSEED, etc.): 
- Number of independent seeds run: 

## Implementation Details
- Files modified: 
- Files created: 
- Functions reused (file:function): 
- Functions newly written, and justification for why reuse wasn't possible: 

## Evaluation Methodology
- Metrics computed: 
- Evaluation script / command used (exact invocation): 
- Whether validation data was used anywhere in fitting/selection (must be "no" unless this is explicitly a validation-set step): 
- Whether test data was touched before final evaluation (must be "no"): 

## Results
<!-- Raw numbers. Table of per-seed results, then mean ± std. Link to the raw artifact file(s). -->

| Seed | Metric 1 | Metric 2 | ... |
|---|---|---|---|
|   |   |   |   |

Mean ± std:

Artifact file(s): 

## Statistical Analysis
<!-- Only if this phase includes significance testing / effect sizes. Otherwise write N/A. -->
- Test(s) used: 
- Comparison family this result belongs to: 
- Raw p-value: 
- Corrected p-value (method, e.g. Holm-Bonferroni): 
- Effect size and CI: 

## Validation Checks
<!-- Each check from the phase prompt's "Testing" section, with explicit pass/fail. -->

| Check | Result |
|---|---|
| Sample counts correct | |
| Split assignment correct | |
| No train/test leakage | |
| Metric values cross-checked independently | |
| Reproducibility across repeated runs confirmed | |

## Limitations
<!-- What this experiment does NOT show. Be specific. -->

## Conclusion
<!-- Proportional to the evidence. Do not claim more than the numbers support.
     If the result is negative or null, say so plainly — do not bury it. -->

## Artifact References
<!-- Exact paths to every file this report depends on: configs, raw predictions,
     metrics.json, plots, logs. -->
