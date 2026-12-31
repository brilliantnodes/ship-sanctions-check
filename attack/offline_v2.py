"""Rehearsal of the second attack: every lane against the unchanged code, offline, with invented lists of real length that contain the example numbers.
/root/vt/bin/python -m pytest -q -s -n 7 -p no:cacheprovider attack/offline_v2.py"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "attack"), str(ROOT / "tools")]
import tests.conftest  # noqa: E402,F401
from tests.common import IDN, VRI, uk_entry, uk_index, uk_list, us_entry, us_index, us_list  # noqa: E402
import attack_v2  # noqa: E402
import lanes_v2 as lanes  # noqa: E402

P = lanes.EXAMPLE


@pytest.mark.parametrize("name", list(lanes.LANES))
def test_lane(name, direct_vm, direct_deploy, tmp_path):
    us = us_list(*(us_entry(900000 + i, ids=[(VRI, "IMO " + n)]) for i, n in enumerate((P["US_ONLY"], P["BOTH"], P["SHIP_AS_FIRM"]))), *(us_entry(910000 + i, "Entity", [(IDN, "IMO " + n)]) for i, n in enumerate((P["FIRM"], P["FIRM_AS_SHIP"], P["ZERO_FIRM"][1:]))), date="12/18/2026")
    uk = uk_list(uk_entry("RUS1", [P["UK_ONLY"]]), uk_entry("RUS2", ["IMO" + P["BOTH"]]), uk_entry("RUS3703", kind="Entity", other=[("BusinessRegistrationNumber", P["UK_FIRM"] + " (IMO COMPANY NUMBER)")]),
                 uk_entry("DPR0181", kind="Entity", other=[("OtherInformation", f"(IMO) NUMBER: {P['UK_FIRMS'][1]}. Runs {P['PARTY_SHIP']}, {P['PARTY_SHIP_2']} and {P['PARTY_SHIP_LISTED']}")]), uk_entry("DPR0198", kind="Entity", other=[("OtherInformation", "IMO NUMBER: " + P["UK_FIRMS"][2])]), date="30/12/2026")
    base = "https://sanctionslistservice.ofac.treas.gov/"
    site = {base + "api/PublicationPreview/exports/SDN.XML": us, "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml": uk, "https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list": uk_index("2026-12-30")}
    for m in ("2026/10", "2026/11", "2027/01", "2027/02", "2027/03", "2027/04"):
        site[base + "changes/history/" + m] = "[]"
    site[base + "changes/history/2026/12"] = us_index("2026-12-02", "2026-12-18")
    for u, t in site.items():
        direct_vm.mock_web("^" + re.escape(u) + "$", {"status": 200, "body": t})
    b = attack_v2.Direct(direct_vm, direct_deploy, tmp_path)
    lanes.LANES[name](b, dict(P))
    out = [f"{name} {len(b.done)} steps, {sum(1 for r in b.done if r.get('call') and not r['call'].startswith('VIEW'))} calls, readings {sum(r.get('call') == 'read_list' and isinstance(r.get('args'), list) and r['args'] in (['US'], ['UK']) for r in b.done)}, " + str({v: sum(r["verdict"] == v for r in b.done) for v in {r["verdict"] for r in b.done}})] + ["    " + str(w) for w in b.wrong]
    Path(f"/tmp/a2/offline-{name}.txt").write_text("\n".join(out))
    assert not b.wrong
