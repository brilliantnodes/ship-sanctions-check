"""Attack 3, O2: random entries, written as awkwardly as I can, in short lists: the unchanged readers of the contract (only their least counts lowered) against rules_v3.py.
/root/vt/bin/python attack/fuzz_v3.py <number of lists> <seed>"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "attack")]
from tests.common import G  # noqa: E402
import rules_v3 as R  # noqa: E402

count, seed = int(sys.argv[1]), int(sys.argv[2])
g = G.look_globals
g.update(US_LEAST=1, UK_LEAST=1, US_SHIPS=0, US_FIRMS=0, UK_SHIPS=0, UK_FIRMS=0)
r = random.Random(seed)


def ship_no(six):
    return six + str(sum(int(a) * b for a, b in zip(six, (7, 6, 5, 4, 3, 2))) % 10)


def firm_no(six):
    return six + str((11 - sum(int(a) * b for a, b in zip(six, (8, 6, 4, 2, 9, 7))) % 11) % 10)


TAGS = ["remarks", "OtherInformation", "UKStatementofReasons", "IMONumber", "imoNo", "CompanyIMONumber", "title", "BusinessRegistrationNumber", "Maximo", "ns:IMO", "Note", "idCountry"]
TYPES = ["Vessel Registration Identification", "vessel registration  identification", "IMO Number", "MMSI", "Tax ID No.", "VesselIMO", "", "Vessel Registration Identification No.", "<b>Vessel</b> Registration Identification", "Vessel Registration <x>Identification</x>", "Vessel&#32;Registration&nbsp;Identification", "Company IMO 2"]
SHAPE = ["<br/>", "<BR>", "<b>", "</b>", "<!-- 7 -->", "<!---->", "<x/>", "<x></x>", "<y a='1'/>", "<i class='q'>", "</i>", "<p >", "<bx>", "</bx>", "<!--", "-->", "<![CDATA[", "]]>", "< 5", "<li/>", "<Num>", "</Num>", "<z> </z>"]
WORDS = ["IMO", "imo", "I.M.O.", "I.M.O", "IMOs", "VesselIMO", "ShipOwnerIMO", "OWNERSHIPIMO", "FlagshipIMO", "MAXIMO", "LR/IMO", "LRIMO", "NoIMO", "&#73;MO", "I&#77;O", "ＩＭＯ", "ІMO", "I MO", "I. M. O.", "éIMO", "№IMO", "IMO No.", "operatorimo"]
GAPS = [" ", " ", "", "-", ".", ", ", " - ", " -- ", "/", "&#32;", "&nbsp;", "&amp;nbsp;", "\u2011", "\u200b", "\n", "\r\n    ", "x", "é", "&#8239;", "_", "\u00ad", "  ", "\t", "&", "; "]


def number():
    six = f"{r.randint(0, 999999):06d}" if r.random() < 0.6 else f"{r.randint(0, 99999):06d}"
    n = r.choice((ship_no, firm_no))(six) if r.random() < 0.85 else six + str(r.randint(0, 9))
    if r.random() < 0.15:
        n = n.lstrip("0") or "0"
    if r.random() < 0.08:
        n = r.choice(["0", "00", "1", ""]) + n + r.choice(["", "0", "7"])
    if r.random() < 0.1:
        n = "".join(chr(0xFF10 + int(c)) for c in n)
    if r.random() < 0.02:
        n = "".join(chr(0x0660 + ord(c) % 16) if c.isascii() else c for c in n)
    k = r.random()
    if k < 0.45:
        cuts = sorted(r.sample(range(1, len(n)), min(len(n) - 1, r.choice([1, 1, 2, 3, 6])))) if len(n) > 1 else []
        n = "".join(n[a:b] + (r.choice(GAPS) if b < len(n) else "") for a, b in zip([0] + cuts, cuts + [len(n)]))
    return n


def text(deep=0):
    out = []
    for _ in range(r.randint(0, 6)):
        x = r.random()
        out.append(r.choice(WORDS) if x < 0.3 else number() if x < 0.62 else r.choice(GAPS) if x < 0.86 else r.choice(SHAPE) if x < 0.96 else str(r.randint(0, 99)))
    if deep < 2 and r.random() < 0.08:
        t = r.choice(TAGS)
        out.insert(r.randint(0, len(out)), f"<{t}>{text(deep + 1)}</{t}>")
    return "".join(out)


def field(t=None):
    t = t or r.choice(TAGS)
    return f"<{t}{r.choice(['', '', '', ' a=' + chr(34) + '1' + chr(34), ' '])}>{text()}</{t}{r.choice(['', '', '', ' ']) if r.random() < 0.05 else ''}>"


def us():
    kind = r.choice(["Vessel", "Vessel", "Entity", "Entity", "Individual", "Aircraft"])
    ids = ""
    for _ in range(r.randint(0, 3)):
        ids += "<id><uid>1</uid>" + "".join(f"<idType>{r.choice(TYPES)}</idType>" for _ in range(r.choice([1, 1, 1, 0, 2]))) + "".join(f"<idNumber>{text()}</idNumber>" for _ in range(r.choice([1, 1, 1, 2, 0]))) + r.choice(["", field()]) + "</id>"
    return f"<sdnEntry><uid>{r.randint(1, 9)}</uid>{''.join(field() for _ in range(r.randint(0, 2)))}<sdnType>{kind}</sdnType><idList>{ids}</idList></sdnEntry>"


def uk():
    kind = r.choice(["Ship", "Ship", "Entity", "Entity", "Individual"])
    return f"<Designation><UniqueID>T{r.randint(1, 9)}</UniqueID><IndividualEntityShip>{kind}</IndividualEntityShip>{''.join(field() for _ in range(r.randint(0, 4)))}</Designation>"


def norm(x):
    return x and (x[0], {k: {n: sorted(v) for n, v in x[1][k].items()} for k in ("ship", "company")}, x[2])


bad = refused = numbers = 0
for i in range(count):
    n = r.randint(1, 3)
    which = r.choice(["US", "UK"])
    if which == "US":
        t = f"<sdnList><Publish_Date>12/18/2026</Publish_Date><Record_Count>{n + 25}</Record_Count>" + "".join(us() for _ in range(n)) + "".join(f"<sdnEntry><uid>{50 + k}</uid><sdnType>Vessel</sdnType><imo>9074729</imo></sdnEntry>" for k in range(25)) + "</sdnList>\r\n"
        a, b = G.read_us(t), R.r_list("US", t, (1, 0, 0))
    else:
        t = "<Designations><DateGenerated>30/12/2026</DateGenerated>" + "".join(uk() for _ in range(n)) + "".join(f"<Designation><UniqueID>F{k}</UniqueID><IndividualEntityShip>Ship</IndividualEntityShip><IMONumber>9074729</IMONumber></Designation>" for k in range(25)) + "</Designations>"
        a, b = G.read_uk(t), R.r_list("UK", t, (1, 0, 0))
    if norm(a) != norm(b):
        print("DIFFERENT", which, repr(t[:t.find("9074729")]), "\n contract:", a and {k: {n: v for n, v in a[1][k].items() if n != "9074729"} for k in a[1]}, a and a[2], "\n mine:    ", b and {k: {n: v for n, v in b[1][k].items() if n != "9074729"} for k in b[1]}, b and b[2])
        bad += 1
        if bad > 30:
            break
        continue
    refused += a is None
    numbers += 0 if a is None else sum(len(v) for v in a[1].values()) - 1
print(count, "lists; different:", bad, "; refused by both:", refused, "; numbers found in the rest:", numbers)
