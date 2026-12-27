# Short-clean journey observation overhead

`short-clean-overhead.json` is the measurement receipt for the supported
journey-observation setting. The setting defaults to `enabled`; an isolated
measurement worker can set `CASCADE_TASK_JOURNEY_OBSERVATIONS=disabled` to
remove only additive journey observation work.

No matched full Task deliveries were run. This Task execution has one assigned
Task/worktree and its supervised MCP tools are bound to that attempt. No
sanctioned pair of isolated Task IDs/worktrees or forge destinations was
provided, so creating and dispatching shadow delivery attempts would change
unassigned lifecycle and forge state. The current delivery itself also cannot
form an enabled/disabled pair at one revision. The median overhead and the 5%
threshold therefore remain unverified.

The earlier local ledger fixture remains `fixture_only` and is not reused as
full-delivery evidence. Focused tests verify that disabled observation still
executes registered Task tools and preserves failure, validation state,
restart, immutable attempt identity, and late-completion fencing.
