# Stage 4: Quantum Resource Comparison

Determines whether amplitude encoding offers a genuine resource-
efficiency benefit, distinguishing predictive performance from quantum
resource cost -- and, per Section 7.3, whether that benefit is specific
to amplitude's smaller NATIVE qubit count or a property of the encoding
strategy itself.

## 1. Native configuration comparison (Section 7.1-7.2, reused unchanged)

Reuses the Quantum Encoding extension's own, already-computed circuit-
costing (`qml.specs`) and Qiskit transpilation artifacts
(`experiments/quantum_encoding/circuit_metrics/`, `.../transpilation/`)
-- not recomputed. Per that extension's own established convention,
PennyLane and Qiskit measurements are reported in separate columns, never
combined as though produced by the same backend.

| Config | Qubits | PennyLane gates (device-level) | PennyLane depth | Qiskit transpiled 2-qubit gates | Qiskit transpiled depth | Qiskit transpiled total gates |
|---|---:|---:|---:|---:|---:|---:|
| Angle (native) | 6 | 30 | 12 | 38 | 47 | 98 |
| Amplitude (native) | 3 | 13 | 9 | 20 | 38 | 63 |

At their respective NATIVE qubit counts, amplitude encoding is cheaper
on every resource axis measured -- fewer qubits, fewer gates, shallower
circuits, both before and after transpilation. This reproduces and
confirms the earlier Quantum Encoding extension's own finding.

## 2. Controlled qubit-budget comparison (Section 7.3, new this stage)

Per the master prompt's own instruction not to "simply add unused
qubits... and call that a fair experiment," a genuinely NEW
configuration was built and trained: amplitude encoding padded from its
native 3 qubits (8 amplitude slots) out to **6 qubits (64 amplitude
slots)** -- the SAME qubit budget angle encoding uses, with the same 6
real features, the other 58 slots zero-padded. Trained at the full
30-seed protocol, all 3 encoders, 90 new runs
(`qgnn_research_validation/controlled_qubit_budget.py`, isolated from
and never modifying the native 3-qubit implementation).

### Resource cost

| Config | Qubits | PennyLane gates | PennyLane depth | Qiskit transpiled 2-qubit gates | Qiskit transpiled depth | Qiskit transpiled total gates |
|---|---:|---:|---:|---:|---:|---:|
| Angle (native, 6q) | 6 | 30 | 12 | 38 | 47 | 98 |
| Amplitude (native, 3q) | 3 | 13 | 9 | 20 | 38 | 63 |
| **Amplitude (controlled, 6q)** | **6** | 25 | 12 | **217** | **392** | **501** |

**At the SAME qubit budget as angle encoding (6 qubits), amplitude
encoding's transpiled cost explodes**: 217 two-qubit gates (vs. angle's
38, a ~5.7x increase), depth 392 (vs. angle's 47, a ~8.3x increase),
501 total gates (vs. angle's 98, a ~5.1x increase). PennyLane's own
device-level gate count stays deceptively similar (25 vs. 30, since
`AmplitudeEmbedding` remains an opaque, undecomposed operation at the
PennyLane level regardless of qubit count -- the same gap the original
Quantum Encoding extension already found and flagged) -- **only Qiskit's
actual transpilation reveals the true cost**, confirming the
theoretical expectation that general amplitude-encoding state
preparation scales with `O(2^n)` gates: going from 3 to 6 qubits
multiplies the amplitude slot count from 8 to 64 (8x), and the realized
transpiled two-qubit gate count grows by a roughly comparable factor
(20 -> 217, ~11x).

### Predictive performance at matched qubit budget

| Config | GraphSAGE PR-AUC | GAT PR-AUC | GCN PR-AUC |
|---|---:|---:|---:|
| Angle (native, 6q) | 0.825 | 0.892 | 0.785 |
| Amplitude (native, 3q) | 0.860 | 0.889 | 0.827 |
| **Amplitude (controlled, 6q)** | 0.851 | 0.882 | 0.820 |

**Using MORE qubits (6 instead of amplitude's native 3) does not improve
predictive performance** -- the controlled 6-qubit amplitude variant is
statistically indistinguishable from, and if anything slightly below,
the native 3-qubit amplitude variant for every encoder (GraphSAGE 0.851
vs. 0.860; GAT 0.882 vs. 0.889; GCN 0.820 vs. 0.827). All 58 additional,
zero-padded amplitude slots add resource cost without adding
information or predictive power -- unsurprising given they encode no
real features, but confirmed empirically rather than assumed.

## 3. Performance-resource trade-off (Section 7.4)

`experiments/qgnn_research_validation/stage4_resource_comparison/plots/
01_performance_resource_tradeoff.png`: mean PR-AUC (across all 3
encoders) plotted against transpiled two-qubit gate count, transpiled
depth, and transpiled total gate count. Native amplitude sits in the
strictly best quadrant (highest PR-AUC, lowest resource cost on every
axis) of all three configurations tested; the controlled 6-qubit
amplitude variant sits far to the right (highest resource cost by a wide
margin) with PR-AUC statistically no better than, and numerically
slightly below, native amplitude -- the single clearest illustration in
this entire validation effort of "more resources spent, no benefit
gained."

## 4. Finding, stated precisely

**Amplitude encoding's resource-efficiency advantage over angle encoding
is NOT a general property of the encoding strategy -- it is a direct
and inseparable consequence of amplitude encoding's smaller NATIVE
qubit count for this project's 6-feature reduced embedding.** At equal
qubit budget, amplitude encoding is substantially MORE
resource-expensive than angle encoding (5-8x more two-qubit gates and
circuit depth after transpilation), for no measurable predictive
benefit. The practical resource advantage amplitude encoding enjoys in
this project comes specifically from `ceil(log2(6))=3` being smaller
than 6, not from amplitude encoding being an inherently more
gate-efficient way to process a given number of qubits -- quite the
opposite, per the exponential state-preparation cost confirmed here.

This directly answers the master prompt's own Section 9.1 question 9
("Does its performance-resource trade-off remain favorable?"): **yes,
at amplitude encoding's NATIVE qubit count -- but this finding does not
generalize to "amplitude encoding is resource-efficient at any qubit
count."** Any future application of amplitude encoding to more features
(requiring more qubits to avoid heavy padding, or requiring padding
that scales the same way this stage's controlled experiment does)
should expect the SAME exponential transpiled-cost growth found here,
not an extension of the native-3-qubit configuration's favorable
profile.

## 5. Limitations

- The controlled 6-qubit configuration's Qiskit transpilation used one
  representative, seeded parameter set (not pooled across 30 seeds) --
  the circuit STRUCTURE (and therefore its gate/depth counts) does not
  depend on the specific trained weights, only on the encoding/ansatz
  choice, so this is not expected to vary meaningfully across seeds (the
  native angle/amplitude configurations' own transpilation results,
  reused from the Quantum Encoding extension, were likewise computed
  once per configuration, not per seed).
- This stage did not explore intermediate qubit counts (4 or 5) between
  amplitude's native 3 and the controlled 6 -- the exponential-growth
  expectation this stage confirms at the endpoints would predict a
  smooth, monotonic increase, but that was not independently verified at
  intermediate points.
- As in Stage 3, actual process memory (vs. the theoretical statevector
  memory bound already reported in the Quantum Encoding extension) was
  not independently re-measured for the controlled configuration.
