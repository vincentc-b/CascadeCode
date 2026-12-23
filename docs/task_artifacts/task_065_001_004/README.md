# Shared design link correction

## Candidate, authority and fix

Epic 065 authorized the single shared design link correction in `epic065-task003-audit-disposition-link-scope`. The delivered Task 003 candidate `f0cb1115aa9b7c49838b8553bf7d4bfd8692a3c5` contains the broken link at `cascade/DESIGN.md:1105`. Its Feature integration merge is `f8860244760eb0613c677cf7f50ccac78934488c`.

- Before: `feature/DESIGN.md#feature-repair-admission`.
- After: `feature/DESIGN.md#generation-bound-late-repair`.
- Owning heading: `## Generation-bound late repair` at `cascade/feature/DESIGN.md:102`.
- Fix revision: `8b4f7d37d0a7e768dfd07b9478e265f7d9f970fa`.

An independent Python check read the delivered candidate with `git show`, verified exactly one original link occurrence, and compared the corrected shared design byte-for-byte (UTF-8 text) to the candidate with that single substitution. It resolved the relative file from the source document's parent and derived slugs from the target's actual Markdown headings. The old slug is absent and the corrected slug matches exactly one heading. The [corrected link](../../../cascade/feature/DESIGN.md#generation-bound-late-repair) resolves to the owning requirement and admission flow.

## Design and scope review

Reviewed the affected shared design passage and the Feature owning section against Task 003's independent design and architecture review. The link refers to the existing generation-bound admission and classification contract. The one-line diff retains the link label, surrounding rationale, requirement ownership and behavior diagram, with no delivery history added to design prose.

The source and architecture diff from the delivered Task 003 candidate contains only this link. The Feature, Watchdog and Epic designs, model, views, source contract and tests are byte-identical to the independently verified candidate. The landscape/context actor and external dependency boundaries, containers and persistent state, supervisor/team components, native Code symbols and edges (`cascade-feature-code`, `cascade-watchdog-code`, `cascade-teams-code`, `cascade-epic-code`), and normal/refusal/restart diagrams remain applicable because the correction changes only Markdown navigation. Task 003's measured render, Level up, deep-link and pinned-source evidence retains its original revision attribution. No new rendered navigation check was required for this scoped fragment correction.

## Verification and handoff

- Independent relative path and heading-slug check passed.
- `git diff --check` and `git diff --check 740c8d8ae HEAD` passed. The fix commit contains one insertion and one deletion in `cascade/DESIGN.md`; the remaining delivery change is this Task evidence record.
- `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_c4_source.py` passed: 150 tests in 20.86 seconds on the clean fix revision. The same scoped command will be run through Cascade's supervised validation on the final committed delivery tree.

The [Task 003 evidence](../task_065_001_003/README.md) is preserved. The two baseline/candidate stacked-closeout failures and the split-root Watchdog dispatch failure (baseline attribution unknown, broad run interrupted) retain their routing to Feature 004 as recorded in [Feature architecture planning](../../feature_artifacts/feat_065_001/architecture-planning.md). Independent Feature Lead and Architect review and final revision-pinned architecture republication remain with their respective owners.
