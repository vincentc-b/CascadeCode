# Comment design

Purpose: store accountable, section-addressed review comments and route acknowledgements/escalations. Interfaces are the comment store, `Comment`, section slugs, and handoff/hold helpers. Owns `REQ-COMMENT-001` (comments retain accountable routing) and `DEC-COMMENT-001` (comment identity is durable outside chat).

Evidence: `cascade/comments/` and `tests/comments/` at baseline `d932f48764cc0ceb2f4810cdd4487bef0c9ef084`; inventory digest `d86a5977ca42a2fd7da1ca80dc7b3251a8522f1a427e836c0abed741a816f1b6`.

Known gaps: unavailable review descriptions limit intent reconstruction.

## Discussion handoff on team closure

Workspace retirement holds the task lifecycle lock while it transfers the team's threads to the surviving Epic or product checkout. Retiring an Epic also carries its child Feature discussions to the product. The transcript move owns the room switch. Its callback preserves comments before removing the checkout and registration.

`preserve_comment_history` keeps the destination IDs, matches previously copied comments by creation time, author, body and section, and assigns new IDs to incoming collisions. Replies follow their remapped parents. Before replacing the destination sidecar atomically, it archives the original bytes under `.cascade/comment-handoffs/<work-id>/<digest>.jsonl` so earlier decisions can still be traced. Invalid identities, broken reply references or a failed write stop retirement and leave the checkout available for retry.
