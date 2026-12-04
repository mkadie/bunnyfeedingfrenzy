"""
Sponsor / donor list loaded from Sponsors.txt.

Each non-blank, non-'#' line is one tier:

    Amount, Tier, {name1, name2, ..., namen}

e.g.  500, Gold, {Alice Johnson, The Doe Family}

Tiers are returned sorted by Amount descending (most expensive first).
"""

import _compat

_FILE = _compat.bundled_path("Sponsors.txt")


def load():
    """Return [{'amount': int, 'tier': str, 'names': [str, ...]}, ...], sorted
    most-expensive first."""
    tiers = []
    try:
        with open(_FILE, "r") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(",", 2)
                if len(parts) < 3:
                    continue
                digits = "".join(c for c in parts[0] if c.isdigit())
                amount = int(digits) if digits else 0
                tier = parts[1].strip()
                names_str = parts[2].strip().strip("{}").strip()
                names = [n.strip() for n in names_str.split(",") if n.strip()]
                if names:
                    tiers.append({"amount": amount, "tier": tier, "names": names})
    except Exception:
        pass
    tiers.sort(key=lambda t: t["amount"], reverse=True)
    return tiers


DONATE = "GET YOUR NAME IN THE NEXT VERSION - DONATE!"
DONATE_WHERE = "TSSFAA.com"


def _and_list(names):
    """'A', 'A and B', 'A, B, and C'."""
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def marquee_text(tiers):
    """A single looping line for the end-screen scroller."""
    segs = ["%s: %s" % (t["tier"].upper(), _and_list(t["names"])) for t in tiers]
    donate = "%s  %s" % (DONATE, DONATE_WHERE)
    if not segs:
        return "THANK YOU FOR PLAYING!       " + donate + "       "
    return ("THANK YOU TO " + "       ".join(segs) + "       " + donate
            + "       ")


def credit_lines(tiers):
    """(kind, text) rows for the vertical credits scroll.
    kind in {'title','tier','name','donate','blank'} drives styling."""
    out = [("title", "THANK YOU"), ("blank", "")]
    for t in tiers:
        out.append(("tier", t["tier"].upper()))
        for n in t["names"]:
            out.append(("name", n))
        out.append(("blank", ""))
    out += [("donate", "GET YOUR NAME IN"), ("donate", "THE NEXT VERSION -"),
            ("donate", "DONATE!"), ("name", DONATE_WHERE)]
    return out
