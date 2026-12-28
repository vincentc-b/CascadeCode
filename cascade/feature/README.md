# Reviewing an integrated Feature

Use the full assignment, the Architect's decisions, the integrated branch diff
and existing check results to assess how the delivered Tasks work together.
The [Feature design](DESIGN.md#task-receipts-and-publication-boundary) describes
the delivery and publication boundaries. The running supervisor supplies the
Lead review workflow; this checkout's publication helpers are not a replacement
for that review.

1. Inspect the actual combined diff against the current target, including
   interfaces changed by different Tasks. Reuse the Architect's findings and
   relevant test evidence. A passing Task check can establish its own outcome
   while leaving an interaction untested. Explain a concrete gap when more
   evidence is needed; old headings or missing criterion IDs alone are not gaps.
2. Return an actionable interaction finding through the existing Feature/Task
   feedback and recovery path. Name the owning Task, conflicting source symbols
   or contract, observed failure, expected behavior and a focused reproduction.
   Preserve the original assertion when it represents the approved contract.
   The Task owner implements the correction on its own branch.
3. Review the corrected combined diff and the new committed validation pair.
   Reuse still-applicable evidence and check the failing scenario again.
   Failed or stale checks cannot authorize delivery. A changed source or target
   requires the existing revalidation path; a narrative review cannot replace
   supervised validation, required verifier work, CI or human approval.
4. Publish through the existing Feature publication and review tools. On repair,
   refresh the original open review with its existing branch/forge identity.
   Re-read the registry and forge facts on replay; do not create another PR to
   escape a failed check or changed review identity. A changed remote head or
   lease must be reconciled before publication.

For example, if one Task supplies a four-character value and another consumer
requires `good`, a producer test checking only length passes for `bad1`. The
Lead's finding should identify the consumer contract and request the producer
correction to `good`, then examine and validate the corrected combined result.
The existing real-Git red/correction regression in
[test_review_publication_safeguards.py](../../tests/test_review_publication_safeguards.py)
exercises that interaction. The publication and original-review replay checks
in [test_publication.py](../../tests/feature/test_publication.py) and
[test_review_generations.py](../../tests/feature/test_review_generations.py)
cover the surrounding safeguards. These checks support review; they do not
execute or prove a live Lead's judgment.
