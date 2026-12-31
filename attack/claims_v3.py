"""Attack 3, O4: least counts at their limits, both readers with their real least counts; get_rules() against the rules; '1 in 10'. /root/vt/bin/python attack/claims_v3.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "attack")]
from tests.common import G, uk_entry, uk_list, us_entry, us_list  # noqa: E402
import rules_v3 as R  # noqa: E402

bad = 0


def say(what, which, text, want):
    global bad
    a, b = (G.read_us if which == "US" else G.read_uk)(text) is not None, R.r_list(which, text) is not None
    bad += a != want or b != want
    print("ok " if a == b == want else "DIFFERENT", what, "taken" if a else "refused")


for ships, firms, fill, want in ((1200, 400, 15000, True), (1199, 400, 15000, False), (1200, 399, 15000, False), (1200, 400, 14999, False)):
    say(f"US {ships} ships, {firms} companies, {fill} entries", "US", us_list(ships=ships, firms=firms, fill=fill), want)
for ships, firms, fill, want in ((500, 8, 5000, True), (499, 8, 5000, False), (500, 7, 5000, False), (500, 8, 4999, False)):
    say(f"UK {ships} ships, {firms} companies, {fill} entries", "UK", uk_list(ships=ships, firms=firms, fill=fill), want)
say("US 1,235 ships with a number, 65 without: 1 in 20", "US", us_list(*(us_entry(i + 9 * 10 ** 6) for i in range(65)), ships=1235), True)
say("US 1,235 ships with a number, 66 without", "US", us_list(*(us_entry(i + 9 * 10 ** 6) for i in range(66)), ships=1235), False)
say("UK 570 ships with a number, 30 without: 1 in 20", "UK", uk_list(*(uk_entry(f"Q{i}") for i in range(30)), ships=570), True)
say("UK 570 ships with a number, 31 without", "UK", uk_list(*(uk_entry(f"Q{i}") for i in range(31)), ships=570), False)
u = us_list()
say("US, one more <sdnEntry x> inside a text", "US", u.replace("INVENTED", 'A <sdnEntry x="1"> B', 1), False)
say("US, white space after the end", "US", u + "\n\n  ", True)
say("US, a note after the end", "US", u + "<!-- x -->", False)
say("US, date printed day first (18/12)", "US", u.replace("12/30/2026", "30/12/2026"), False)
say("US, 29 February 2027", "US", u.replace("12/30/2026", "02/29/2027"), False)
say("US, a second date in the first 5,000 characters", "US", u.replace("</publshInformation>", "<Publish_Date>12/30/2026</Publish_Date></publshInformation>"), False)
print(json.dumps({k: v for k, v in zip(("ships", "also right as a company"), (lambda ns: (len(ns), sum(R.r_right(n, "company") for n in ns)))([s for s in (f"{k}" + str(sum(int(a) * b for a, b in zip(str(k), (7, 6, 5, 4, 3, 2))) % 10) for k in range(100000, 1000000))]))}))
print("different:", bad)
