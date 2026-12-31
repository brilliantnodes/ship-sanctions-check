"""Rehearsal build: the same contract with two test switches, for things that nobody can make happen on demand.

No real ship can be put on a sanctions list for a demonstration, and nobody wants to wait weeks for an end date. So this copy still loads the two real,
whole lists, and then (only if somebody has set a switch) adds invented entries to the text, gives the text another date, or treats it as missing. The second
switch moves the clock forward. Every rule, waiting time and least count stays as it is in the real contract. Never use this build for real payments."""
from pathlib import Path

HELPERS = '''
def shifted(stamp: str, seconds: int) -> str:
    """Test switch 1: the clock, moved forward."""
    import datetime
    return (datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ") + datetime.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def with_switch(switch: dict):
    """Test switch 2: the real files, with invented entries, another date, another day of publication, cut in half, or missing."""

    def changed(url: str) -> tuple:
        name = "US" if url == US_LIST or url.startswith(US_INDEX) else "UK"
        w = switch.get(name) or {}
        if url not in (US_LIST, UK_LIST):
            if not w.get("published"):
                return load(url)
            if name == "UK":
                return 200, json.dumps({"base_path": "/government/publications/the-uk-sanctions-list", "public_updated_at": w["published"] + "T10:00:00+00:00"})
            return 200, json.dumps([{"publicationID": 1, "datePublished": w["published"] + "T10:00:00"}])
        status, text = (503, "") if w.get("missing") else load(url)
        add = w.get("add") or []
        if status == 200 and name == "US":
            rows = "".join(f"<sdnEntry><uid>{99000001 + i}</uid><lastName>TEST ENTRY</lastName><sdnType>{kind}</sdnType><idList><id><uid>1</uid><idType>{SHIP_ID}</idType><idNumber>{number}</idNumber></id></idList></sdnEntry>" for i, (kind, number) in enumerate(add))
            text = text.replace("</sdnList>", rows + "</sdnList>")
            text = re.sub(r"<Record_Count>([0-9]+)<", lambda m: f"<Record_Count>{int(m[1]) + len(add)}<", text, count=1)
            if w.get("date"):
                text = re.sub(r"<Publish_Date>[^<]*<", f"<Publish_Date>{w['date'][5:7]}/{w['date'][8:]}/{w['date'][:4]}<", text, count=1)
        elif status == 200:
            rows = "".join(f"<Designation><UniqueID>TEST{i + 1:04d}</UniqueID><IndividualEntityShip>{kind}</IndividualEntityShip><IMONumber>{number}</IMONumber></Designation>" for i, (kind, number) in enumerate(add))
            text = text.replace("</Designations>", rows + "</Designations>")
            if w.get("date"):
                text = re.sub(r"<DateGenerated>[^<]*<", f"<DateGenerated>{w['date'][8:]}/{w['date'][5:7]}/{w['date'][:4]}<", text, count=1)
        return status, text[:len(text) // 2] if w.get("half") else text

    return changed

'''
METHODS = '''
    # ---- the two test switches of the rehearsal build: anyone can set them

    @gl.public.write
    def test_clock(self, forward_seconds: int) -> dict:
        """Move the clock forward. It never goes back."""
        if type(forward_seconds) is not int or not 0 <= forward_seconds <= 10 ** 8:
            refuse("a whole number of seconds")
        self.test_shift = u256(int(self.test_shift) + forward_seconds)
        return {"now": self._now()}

    @gl.public.write
    def test_lists(self, us: dict, uk: dict) -> dict:
        """{} is the real file. Keys: add ([[kind, text of the number field], ...]), date and published (YYYY-MM-DD), missing (true), half (true)."""
        self.test_switch = json.dumps({"US": us, "UK": uk})
        return json.loads(self.test_switch)

    @gl.public.view
    def test_state(self) -> dict:
        return {"forward_seconds": int(self.test_shift), "lists": json.loads(self.test_switch or "{}")}

    # ---- the deal
'''


def build() -> str:
    s = (Path(__file__).resolve().parents[1] / "contracts" / "ship_sanctions_check.py").read_text()
    for old, new in (('"""Ship Sanctions Check: ', '"""REHEARSAL BUILD WITH TEST SWITCHES, not for real payments. Ship Sanctions Check: '),
                     ("\ndef agreed(read)", HELPERS + "\ndef agreed(read)"),
                     ("    held: u256\n\n", "    held: u256\n    test_shift: u256\n    test_switch: str\n\n"),
                     ("        self.held = u256(0)\n\n", "        self.held = u256(0)\n        self.test_shift = u256(0)\n        self.test_switch = \"\"\n\n"),
                     ('        return clean_stamp(gl.message_raw["datetime"])', '        return shifted(clean_stamp(gl.message_raw["datetime"]), int(self.test_shift))'),
                     ("        r = agreed(lambda: read_whole(load, name, now, before))", "        switch = json.loads(self.test_switch or \"{}\")\n        r = agreed(lambda: read_whole(with_switch(switch), name, now, before))"),
                     ("        published = agreed(lambda: published_now(load, now))", "        switch = json.loads(self.test_switch or \"{}\")\n        published = agreed(lambda: published_now(with_switch(switch), now))"),
                     ("\n    # ---- the deal\n", METHODS)):
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    return s


if __name__ == "__main__":
    print(build(), end="")
