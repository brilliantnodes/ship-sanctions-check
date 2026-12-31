"""O1: rehearsal of the third attack: every lane against the unchanged code, offline, with invented lists that have the real numbers of entries and ships and contain the example numbers.
/root/vt/bin/python -m pytest -q -s -n 4 -p no:cacheprovider attack/offline_v3.py"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "attack"), str(ROOT / "tools")]
import tests.conftest  # noqa: E402,F401
from tests.common import IDN, VRI, uk_entry, uk_index, uk_list, us_entry, us_index, us_list  # noqa: E402
import attack_v3  # noqa: E402
import lanes_v3 as lanes  # noqa: E402

P = lanes.EXAMPLE


@pytest.mark.parametrize("name", list(lanes.LANES))
def test_lane(name, direct_vm, direct_deploy, tmp_path):
    own = [P["US_ONLY"], P["BOTH"], P["SHIP_AS_FIRM"], *P["DPR_SHIPS"]]
    us = us_list(*(us_entry(900000 + i, ids=[(VRI, "IMO " + n)]) for i, n in enumerate(own)), *(us_entry(910000 + i, "Entity", [(IDN, "IMO " + n)]) for i, n in enumerate((P["FIRM"], P["FIRM_AS_SHIP"], P["ZERO_FIRM"], "26348960"))),
                 *(us_entry(920000 + i) for i in range(13)), date="12/18/2026", ships=1543 - len(own), firms=560)
    f = P["UK_FIRMS"]
    uk = uk_list(uk_entry("RUS1", [P["UK_ONLY"]]), uk_entry("RUS2", ["IMO" + P["BOTH"]]), uk_entry("RUS3", ["none"]), uk_entry("RUS3703", kind="Entity", other=[("BusinessRegistrationNumber", f[0] + " (IMO COMPANY NUMBER)"), ("UKStatementofReasons", f"Runs the tanker IMO {P['STORY_SHIP']}")]),
                 uk_entry("DPR0181", kind="Entity", other=[("OtherInformation", f"(IMO) NUMBER: {f[1]}. Runs " + ", ".join(P["DPR_SHIPS"]))]), *(uk_entry(f"DPR0{100 + i}", kind="Entity", other=[("OtherInformation", "IMO NUMBER: " + n)]) for i, n in enumerate(f[2:])),
                 uk_entry("RUS2091", kind="Entity", other=[("BusinessRegistrationNumber", P["BARE_FIRM"])]), date="30/12/2026", ships=691, firms=0, fill=6478)
    base = "https://sanctionslistservice.ofac.treas.gov/"
    site = {base + "api/PublicationPreview/exports/SDN.XML": us, "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml": uk, "https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list": uk_index("2026-12-30")}
    for m in ("2026/10", "2026/11", "2027/01", "2027/02", "2027/03", "2027/04"):
        site[base + "changes/history/" + m] = "[]"
    site[base + "changes/history/2026/12"] = us_index("2026-12-02", "2026-12-18")
    for u, t in site.items():
        direct_vm.mock_web("^" + re.escape(u) + "$", {"status": 200, "body": t})
    b = attack_v3.Direct(direct_vm, direct_deploy, tmp_path)
    lanes.LANES[name](b, dict(P))
    calls = [r for r in b.done if r.get("call") and not r["call"].startswith("VIEW")]
    out = [f"{name} {len(b.done)} steps, {len(calls)} calls, {len({r['case'] for r in b.done})} cases, readings " + str({n: sum(r["call"] == "read_list" and r["args"] == [n] for r in calls) for n in ("US", "UK")}) + " " + str({v: sum(r["verdict"] == v for r in b.done) for v in {r["verdict"] for r in b.done}})] + ["    " + str(w) for w in b.wrong]
    Path(f"/tmp/a3/offline-{name}.txt").write_text("\n".join(out))
    assert not b.wrong
