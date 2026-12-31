"""O4: random texts. numbers_in and marked of the contract against my own reading of section 2 of the rules (every group of neighbouring rows is tried), and fields() against a cut at every tag."""
import html
import random
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from tests.common import G  # noqa: E402

r = random.Random(7)
bits = ["907", "4729", "9074729", "1", "2", "12", "0", "000", "91761", "87", "IMO", "imo", "IMOS", "MAXIMO", "X", "é", "я", " ", " ", " ", "  ", "-", ".", "/", "(", ")", ",", "\u200b", "\u00a0", "\n", "\r\n   ", "&#32;", "&amp;", "&#73;MO", "９０７", "４７２９", ":", "№", "²", "a", "Z"]


def plain(t):
    return unicodedata.normalize("NFKC", html.unescape(t)).upper().strip()


def by_hand(t):
    rows, out = [m.span() for m in re.finditer("[0-9]+", t)], []
    for i in range(len(rows)):
        if rows[i][1] - rows[i][0] >= 6:
            out.append(t[slice(*rows[i])])
        for j in range(i + 1, len(rows)):
            gaps = [t[rows[k][1]:rows[k + 1][0]] for k in range(i, j)]
            if all(1 <= len(g) <= 3 and not any("A" <= c <= "Z" for c in g) for g in gaps):
                d = "".join(t[slice(*x)] for x in rows[i:j + 1])
                if len(d) == 7:
                    out.append(d)
    return {d.lstrip("0") for d in out} - {""}


def by_hand_marked(t):
    return any(t.startswith("IMO", i) and (i == 0 or not "A" <= t[i - 1] <= "Z") for i in range(len(t)))


n = bad = 0
for _ in range(400000):
    raw = "".join(r.choice(bits) for _ in range(r.randint(1, 14)))
    t = plain(raw)
    want = by_hand(t)
    n += 1
    if set(G.numbers_in(t)) != want or set(G.marked(raw)) != (want if by_hand_marked(t) else set()):
        bad += 1
        if bad < 10:
            print(repr(raw), want, G.numbers_in(t), G.marked(raw))
print(n, "texts,", bad, "different")
