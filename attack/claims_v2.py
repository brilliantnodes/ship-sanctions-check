"""O3: sentences of the README and the rules about a list that is 'whole', tried offline with the unchanged reader. /root/vt/bin/python attack/claims_v2.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from tests.common import MANAGER, OWNER, SHIP, SHIP2, VRI, firm_no, look, ship_no, site, uk_entry, uk_list, us_entry, us_list  # noqa: E402

say = lambda what, s, **k: print(f"{what}: {(lambda r: (r['state'], r['why']))(look(s, **k))}")
full = uk_list(uk_entry("RUSX", [SHIP]), fill=6478, ships=693, firms=16)
blocks = re.findall(r"  <Designation>.*?</Designation>\n", full, re.S)
say(f"UK file of {len(blocks)} entries, ship listed", site(uk=full))
cut = full.replace("".join(blocks[:340]), "")
say(f"the same file with {340} entries lost in the middle, the ship among them ({cut.count('<Designation>')} left, right end)", site(uk=cut))
cut = full.replace("".join(blocks[:340]), "").replace("".join(blocks[-3100:]), "")
say(f"{cut.count('<Designation>')} of {len(blocks)} entries left", site(uk=cut))
say("UK file without its first two lines", site(uk=full.split("\n", 2)[2]))
say("UK file with a foreign page glued in front", site(uk="<html>another page</html>" + full))
us = us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP2)]))
say("US file without its first two lines", site(us=us.split("\r\n", 2)[2]))
say("US file that says one entry more than it has", site(us=us.replace("<Record_Count>10000<", "<Record_Count>10001<")))
ships = " ".join(ship_no(f"{860000 + 13 * i:06d}") for i in range(22))
dpr = uk_entry("DPR0181", kind="Entity", other=[("OtherInformation", f"(IMO) NUMBER: {firm_no('179018')}. VESSELS: {ships}")])
moved = [uk_entry(f"RUS{i}", kind="Entity", other=[("CompanyNumber", n)]) for i, n in enumerate([OWNER, MANAGER] + [firm_no(f"{590000 + 7 * i}") for i in range(13)])]
say("UK file in which 15 of the 16 companies lost the letters IMO (number moved to a field of its own); the entry with 22 ships alone passes the least count of 5; owner and manager are listed", site(uk=uk_list(dpr, *moved, firms=0)))
say("the same with IMOCompanyNumber as the name of the field", site(uk=uk_list(dpr, *[m.replace("CompanyNumber", "IMOCompanyNumber") for m in moved], firms=0)))
