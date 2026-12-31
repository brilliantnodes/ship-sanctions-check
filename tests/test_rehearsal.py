"""The rehearsal build: without a switch it is the same contract; with one it can show a ship that is listed in the middle of the voyage."""
from .common import *  # noqa


@pytest.fixture
def trial(direct_vm, direct_deploy, direct_owner, direct_alice, direct_bob, direct_charlie, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("rehearsal", ROOT / "tools" / "rehearsal.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    (tmp_path / "r.py").write_text(m.build())
    direct_vm.warp("2026-12-31T10:00:00.000000Z")
    direct_vm.sender = direct_owner
    return Desk(direct_vm, direct_deploy(str(tmp_path / "r.py")), direct_owner, direct_alice, direct_bob, direct_charlie)


def test_listed_in_the_middle_of_the_voyage(trial):
    n = trial.active(end="2027-02-20")
    trial.done(n, 1)
    assert trial.as_("stranger", "pay", n, 1)["stage_state"] == "PAID"
    trial.done(n, 2)
    trial.as_("stranger", "test_lists", {"add": [["Vessel", "IMO " + SHIP]], "date": "2026-12-31"}, {})
    r = trial.as_("stranger", "pay", n, 2)
    assert (r["state"], r["hits"][0]["entry"], r["dates"]["US"]) == ("FROZEN", "99000001", "2026-12-31")
    trial.as_("stranger", "test_lists", {}, {})
    assert trial.as_("stranger", "check", n)["result"] == "HIT" and trial.why == {"US": "OLD"}                 # the older file is refused, the one the contract has still counts
    trial.as_("stranger", "test_lists", {"date": "2027-01-01"}, {})
    assert trial.as_("stranger", "check", n)["counts_towards_reopening"] is True
    trial.as_("stranger", "test_clock", 86400)
    assert trial.as_("stranger", "check", n)["state"] == "ACTIVE" and trial.as_("stranger", "pay", n, 2)["stage_state"] == "PAID"
    trial.as_("stranger", "test_lists", {}, {"add": [["Ship", "IMO" + SHIP]], "missing": True})
    assert trial.read() == {"US": "OLD", "UK": "FETCH"}
    trial.as_("stranger", "test_lists", {"date": "2027-01-01"}, {"half": True})
    assert trial.read() == {"UK": "LAYOUT"}
    trial.as_("stranger", "test_lists", {"date": "2027-01-01"}, {"published": "2026-12-31"})
    assert trial.read() == {"UK": "OLD"}
    refused(lambda: trial.as_("stranger", "check", n), "UK list: CHANGED")
    trial.as_("stranger", "test_clock", 50 * 86400)
    trial.as_("stranger", "test_lists", {"date": "2027-02-20", "published": "2027-02-19"}, {"date": "2027-02-20", "add": [["Ship", "IMO" + SHIP]]})
    assert trial.as_("stranger", "check", n)["state"] == "FROZEN"
