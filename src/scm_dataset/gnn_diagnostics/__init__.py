"""GNN diagnostics: measuring (not assuming) whether oversmoothing and
oversquashing affect this project's heterogeneous GNN encoders.

This package is read-only with respect to model behavior: every function
here either (a) runs an existing, unmodified `encode()` under
`torch.no_grad()`/autograd for measurement, or (b) computes structural
properties of a `GraphTopology` that already exists. Nothing in this
package changes what a model computes. Mitigation architectures (Phase 3+)
live in `modeling/graphsage_variants.py` etc., not here.

Terminology used consistently across this package's reports:
- "measured": a quantity computed directly from the model's actual
  forward/backward computation (embedding statistics, Jacobian-based
  sensitivity).
- "structural_proxy": a quantity computed from graph structure alone
  (degree, diameter, algebraic connectivity, effective resistance) that
  the literature associates with oversquashing risk, but which is NOT
  itself a measurement of information loss in this model. Report
  consumers must not conflate the two.
"""
