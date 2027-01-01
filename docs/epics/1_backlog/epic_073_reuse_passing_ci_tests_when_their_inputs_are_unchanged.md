---
id: epic_073
title: Reuse passing CI tests when their inputs are unchanged
tier: epic
status: backlog
parent: null
children: []
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2027-01-01'
updated: '2027-01-01'
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: true
---
# Reuse passing CI tests when their inputs are unchanged

## Intent

A reviewer should get feedback on a backlog brief in minutes. [PR #408](https://github.com/vincentc-b/CascadeCode/pull/408) added one Markdown file, yet [Tests (3)](https://github.com/vincentc-b/CascadeCode/actions/runs/53075583075/job/164353059900) took over 21 minutes. Six parallel jobs ran the full regression suite.

Use content hashes to reuse successful test results across pull requests. A brief edit should still exercise the checks that read the brief or the board. An unrelated change should be able to reuse the same passing test results even when the commit, branch or shard assignment differs.

### Success criteria

1. **Account for every required test.** Determine the existing test scope for the proposed merge before looking up results. Each selected test must run or have a verified pass for its exact inputs. Keep brief and board validation, Epic delivery history checks and other checks tied to the current merge fresh. Preserve the required Recovery contract check, including retargeted PRs and shards where every eligible test hits the cache.
2. **Reuse results by content.** Fingerprint a test or a group of tests together with its transitive code dependencies, fixtures, data and other files it reads, configuration, resolved dependencies, relevant runtime and tool versions, and the cache logic itself. Account for added and removed files. Run tests with uncertain inputs or external state. A changed path list or a partial key match alone cannot establish a pass.
3. **Share a trusted baseline.** Populate compact result records from successful full runs on `main`. Today's post-merge smoke tests cannot establish that baseline. Provide a way to seed and refresh it without delaying ordinary smoke checks. PRs may consume trusted results but cannot supply or overwrite the shared evidence. Never reuse failures, skips or incomplete runs. Missing, incompatible, corrupt or evicted entries cause the affected tests to run. A cache outage must leave CI usable.
4. **Avoid unnecessary setup.** Cache dependency downloads separately from test results. Provision Chromium and Structurizr only for jobs that still need them. Keep the combined caches within the included 10 GB per repository and tolerate normal eviction.
5. **Demonstrate speed and correctness.** Compare cold, warm and forced uncached runs on the same brief-only change as #408. Target under five minutes from first job start to the required check on a warm cache. Report wall time, setup time, cache size, tests executed and reused, and reasons for misses. Show that a broken brief still fails, a changed shared fixture or indirect dependency reruns its consumers, and a new test runs. Exercise retargeting, untrusted entries and cache loss. Compare outcomes against uncached runs before enabling reuse and retain a manual bypass.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Use GitHub Actions on standard hosted runners with native cache storage. Require no paid services or external cache server. Keep test selection in `tests/ci.py` consistent with the Recovery contract workflow. Preserve local uncached execution, existing failure diagnostics and repository permissions. Keep secrets, raw logs and workspace contents out of shared result records.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2027-01-01 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
