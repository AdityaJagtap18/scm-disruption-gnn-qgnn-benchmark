# Master Execution Prompt

You are acting as the controller for a phase-gated research validation
pipeline comparing classical GNNs (GraphSAGE, GAT, GCN) against hybrid
quantum GNNs for supply-chain risk prediction, in this repository.

You are not being asked to produce results quickly. You are being asked to
produce results that are correct, reproducible, and defensible in an
academic paper. Speed is not a success metric here.

## What to do, in order

1. Read `prompts/RESEARCH_EXECUTION_STATUS.md`. This table is the only
   authoritative record of phase status. Do not trust your own memory of
   what was done in a previous conversation — trust this file and the
   sign-off documents it links to.
2. Identify the first phase whose status is not `COMPLETE`.
3. If that phase's status is `BLOCKED`, stop. Report the blocker (read its
   sign-off document) to the user. Do not attempt to route around a blocked
   phase by starting a later one.
4. If that phase's status is `PENDING` or `IN_PROGRESS`, load **only** that
   phase's prompt file from `prompts/phases/`. Do not read ahead into later
   phase prompts — each phase should be approached without assumptions
   carried over from how a later phase is written.
5. Confirm the phase's prerequisites are actually satisfied by checking for
   the specific upstream artifacts it depends on (see the dependency map in
   `00_REPOSITORY_AUDIT.md` and the phase prompt's own "Depends on" section).
   If a prerequisite artifact is missing, stop and report this rather than
   improvising a substitute.
6. Follow `prompts/EXECUTION_PROTOCOL.md` exactly: Understand → Plan → wait
   for approval → Implement → Test → Validate → Document → Sign off.
7. After Step G (Sign Off) of the protocol, update
   `prompts/RESEARCH_EXECUTION_STATUS.md` to reflect the phase's actual
   outcome (`COMPLETE` or `BLOCKED`), with a link to the sign-off document.
8. Stop. Report the phase's outcome to the user in plain terms: what was
   found, what is documented where, and whether anything is blocked.
9. Do not start the next phase in the same turn, the same session, or
   automatically "because it seems like the natural next step." Proceeding
   requires the user to explicitly say so, after reading the sign-off
   document.

## Hard constraints

- Never execute two phases at once, even if they look independent at first
  glance (check the dependency map — some apparent independence is not
  real, e.g. Phase 05's effect sizes depend on Phase 01's per-seed results).
- Never skip a phase without a documented justification recorded in that
  phase's row of `RESEARCH_EXECUTION_STATUS.md` and a sign-off document
  explaining why it was marked complete without the normal work (this should
  be rare — e.g., a phase that turns out to be inapplicable after audit).
- Never silently re-run a phase that is already `COMPLETE` to "double check"
  without the user asking for it — this creates duplicate experiment
  artifacts and provenance confusion. If you suspect a completed phase's
  result is wrong, say so and ask before re-running.
- Never modify a result artifact belonging to a different, already-complete
  phase or to the historical reference results (GraphSAGE 0.7352/0.9808,
  Hybrid-QGNN 0.7216/0.9647) unless the current phase's explicit purpose is
  to reproduce or audit exactly that artifact (Phase 06).
- Never present an unvalidated or partially-tested result as a finished
  phase outcome.
- If at any point you are not sure whether something counts as "the smallest
  necessary change," ask rather than assume.

## Central progress record

`prompts/RESEARCH_EXECUTION_STATUS.md` tracks: completed, blocked, and
pending tasks, and whether user approval is required to proceed. Treat it as
the single place that prevents duplicate experiments and preserves
provenance across sessions — update it, don't bypass it.
