from lab.canary import StickyRouter


def test_sessions_keep_cohort_across_ramp_up_and_down():
    router = StickyRouter(salt="2A202603655")
    router.set_percent(5)
    sessions = [f"ticket-{n}" for n in range(300)]
    initial = {sid: router.assign(sid) for sid in sessions}
    assert set(initial.values()) == {"stable", "canary"}
    for percent in (25, 50, 100, 0):
        router.set_percent(percent)
        assert {sid: router.assign(sid) for sid in sessions} == initial


def test_abort_drains_existing_canaries_and_blocks_new_ones():
    router = StickyRouter()
    router.set_percent(100)
    for sid in ("z-ticket", "a-ticket"):
        assert router.assign(sid) == "canary"
    assert router.abort() == ["a-ticket", "z-ticket"]
    assert router.canary_percent == 0 and router.aborted
    router.set_percent(100)
    assert router.assign("new-ticket") == "stable"
    assert router.assign("a-ticket") == "canary"
    router.end_session("a-ticket")
    assert router.assign("a-ticket") == "stable"
    assert router.abort() == ["z-ticket"]


def test_ending_session_allows_assignment_using_new_percentage():
    router = StickyRouter()
    assert router.assign("reopened-ticket") == "stable"
    router.set_percent(100)
    assert router.assign("reopened-ticket") == "stable"
    router.end_session("reopened-ticket")
    assert router.assign("reopened-ticket") == "canary"
