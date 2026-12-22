"""
Sponsor / donor list loaded from Sponsors.txt.

Each non-blank, non-'#' line is one tier:

    Amount, Tier, {name1, name2, ..., namen}

e.g.  500, Gold, {Alice Johnson, The Doe Family}

Tiers are returned sorted by Amount descending (most expensive first).
"""

import os

_FILE = os.path.join(os.path.dirname(__file__), "Sponsors.txt")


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


def marquee_text(tiers):
    """A single looping line for the end-screen scroller."""
    segs = ["%s: %s" % (t["tier"].upper(), ", ".join(t["names"])) for t in tiers]
    if not segs:
        return "THANK YOU FOR PLAYING!  Support us at TSSFAA.com      "
    return "THANK YOU TO OUR SPONSORS!   " + "       ".join(segs) + "       "


def credit_lines(tiers):
    """(kind, text) rows for the vertical credits scroll.
    kind in {'title','tier','name','blank'} drives styling."""
    out = [("title", "THANK YOU"), ("blank", "")]
    # A personal thank-you, always shown.
    out += [("tier", "FOR BEING AMAZING"),
            ("name", "Angel"), ("name", "Nova"), ("name", "Aryana"),
            ("blank", "")]
    for t in tiers:
        out.append(("tier", t["tier"].upper()))
        for n in t["names"]:
            out.append(("name", n))
        out.append(("blank", ""))
    if not tiers:
        out += [("name", "Thank-yous to our supporters"),
                ("name", "are coming with the next update."),
                ("blank", ""),
                ("name", "Support R.O.A.R. at TSSFAA.com")]
    return out
