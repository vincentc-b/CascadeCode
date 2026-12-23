import json
import pytest

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    from cascade import approvals
    from cascade.watchdog import dispatch
    orig = dispatch._activate_epic
    def observed(*args, **kwargs):
        result = orig(*args, **kwargs)
        if not result.ok:
            print("REFUSAL", json.dumps({"node": item.nodeid, "reason": result.reason, "preflight": result.preflight.to_dict() if result.preflight else None, "selections": result.selections.to_dict() if result.selections else None}, sort_keys=True))
        return result
    dispatch._activate_epic = observed
    try:
        outcome = yield
        if outcome.excinfo and isinstance(outcome.excinfo[1], approvals.ApprovalSelectionError):
            print("REFUSAL", json.dumps({"node": item.nodeid, **outcome.excinfo[1].to_dict()}, sort_keys=True))
    finally:
        dispatch._activate_epic = orig
