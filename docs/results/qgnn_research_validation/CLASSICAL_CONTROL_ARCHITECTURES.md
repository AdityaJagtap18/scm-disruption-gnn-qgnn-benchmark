# Stage 2: Classical Control Architectures

Documents every classical control used in this validation effort's
comparisons, per the master prompt's Section 5.2's instruction to
"document unavoidable differences" rather than silently picking one
configuration.

## 1. Existing controls (Stage 1, unchanged)

- **Classical (full)**: each encoder's own, native end-to-end classifier
  (`experiments/classical_gnn/`) -- a fundamentally different-scale
  architecture (the full GraphSAGE/GAT/GCN model, not a small head on a
  frozen embedding), included for completeness but not parameter-matched
  to anything.
- **Matched classical** (`quantum.heads.MatchedCapacityClassicalHead`):
  `Linear(128, 6) -> ReLU -> Linear(6, 1)`, 781 trainable parameters.
  Matches the quantum heads' BOTTLENECK WIDTH (6, same as angle
  encoding's qubit count) but has zero parameters in its "core"
  (`ReLU` has none) and no nonlinear capacity beyond one activation.

## 2. New control (Stage 2): parameter-matched nonlinear classical control

`qgnn_research_validation.nonlinear_control.NonlinearClassicalControl`:

```
Linear(128, 6) -> Linear(6, hidden_dim) -> GELU -> Linear(hidden_dim, output_dim) -> Linear(output_dim, 1)
```

`output_dim` matches the quantum arm being compared against (its
measurement/qubit count); `hidden_dim` is chosen to make the TOTAL
parameter count as close as achievable to that same arm's own total.
Three configurations were built and trained (all three, not just the
single closest one, since two are equally close in opposite directions
-- see Section 3):

| Config | hidden_dim | output_dim | Total params | Compares to | Target params | Signed discrepancy |
|---|---:|---:|---:|---|---:|---:|
| `nonlinear3_h1` | 1 | 3 | 791 | amplitude_quantum | 796 | -5 |
| `nonlinear3_h2` | 2 | 3 | 801 | amplitude_quantum | 796 | +5 |
| `nonlinear6_h2` | 2 | 6 | 813 | angle_quantum | 817 | -4 |

Full breakdown (reduce/core/out parameter split) for every model type
compared in this stage: `PARAMETER_COUNT_REPORT.csv`.

## 3. Why exact parameter matching was impossible, and what was done instead

The quantum circuits' own trainable parameters are remarkably small (18
for amplitude's 3-qubit, 2-layer `strongly_entangling` ansatz; 36 for
angle's 6-qubit version) -- matching 18 or 36 parameters with any
integer-width classical hidden layer lands on a small, discrete set of
achievable totals, not a continuum. For the amplitude comparison, the
two nearest achievable configurations (`hidden_dim=1` -> 791, `hidden_
dim=2` -> 801) are EQUALLY close to the target 796 (5 parameters in
either direction) -- there is no principled reason to prefer one over
the other, so **both were trained and both are reported** (Section 4 of
`CLASSICAL_VS_QUANTUM_REPORT.md`), rather than picking one and hiding
the ambiguity. For the angle comparison, `hidden_dim=2` (813, -4) is
unambiguously closer than `hidden_dim=3` (826, +9), so only the closer
configuration was trained.

## 4. Architectural differences that remain, even at matched parameter count

Stated explicitly, per the master prompt's own instruction:

- The quantum circuits apply an entangling two-qubit gate structure
  (`strongly_entangling` ansatz) that has no classical nonlinear
  analogue of identical form -- `GELU` is a different nonlinearity with
  different inductive biases, not a "classical equivalent" of
  entanglement. Parameter-count matching controls for CAPACITY (how
  many numbers the optimizer can adjust), not for the specific
  FUNCTIONAL FORM available to the model.
- The quantum circuits' parameters all sit in one layer (a single
  `(n_layers, n_qubits, 3)`-shaped weight tensor); the nonlinear
  control's parameters are split across two `Linear` layers with
  different effective per-parameter expressiveness.
- Both controls share the EXACT same `Linear(128, 6)` reduce stage and
  EXACT same training budget (Section 5.3 below) as every quantum arm
  -- these two factors are controlled for identically, not merely
  approximately.
