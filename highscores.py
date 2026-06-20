"""
High score tables -- one per (difficulty, classic/advanced) combination, since
scores aren't comparable across difficulties or between classic and advanced
(power-up) play.

Stored as JSON next to this file: { "d3_reg": [[name, score], ...], ... }.
Names are short, upper-cased, restricted to letters/digits/space, and run
through a small profanity filter.  File I/O is wrapped so a read-only embedded
filesystem just uses the in-memory defaults.
"""

import json
import os

import config as cfg

_FILE = os.path.join(os.path.dirname(__file__), "highscores.json")

VALID_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "

# Seeded so a fresh table isn't empty.
DEFAULTS = [("ROAR", 50), ("REX", 40), ("BUNZ", 30), ("HOP", 20), ("ACE", 10)]

_BAD = [
    "FUCK", "SHIT", "CUNT", "COCK", "DICK", "PISS", "TWAT", "SLUT", "WHORE",
    "BITCH", "FAG", "NIGG", "RAPE", "ANUS", "TITS", "WANK", "PORN", "JIZZ",
    "CUM", "SEX", "NAZI", "KKK", "PUSS", "BOOB", "TURD", "CRAP", "ARSE",
]


def clean_name(name):
    """Upper-case, strip to valid chars, censor profanity, clamp length."""
    name = "".join(c for c in (name or "").upper() if c in VALID_CHARS).strip()
    if not name:
        name = "ROAR"
    for bad in _BAD:
        if bad in name:
            name = name.replace(bad, "*" * len(bad))
    return name[: cfg.HIGHSCORE_NAME_LEN]


def key(difficulty, advanced):
    """Table key for a (difficulty 1-5, advanced bool) combination."""
    return "d%d_%s" % (int(difficulty), "adv" if advanced else "reg")


def _clean_list(rows):
    out = []
    for r in rows:
        try:
            out.append((clean_name(r[0]), int(r[1])))
        except Exception:
            pass
    out.sort(key=lambda t: t[1], reverse=True)
    return out[: cfg.HIGHSCORE_COUNT]


def load():
    """Return { key: [(name, score), ...] }.  Migrates an old flat list."""
    try:
        with open(_FILE, "r") as f:
            data = json.load(f)
    except Exception:
        data = {}
    tables = {}
    if isinstance(data, list):                 # legacy single-table format
        tables[key(3, False)] = _clean_list(data) or list(DEFAULTS)
    elif isinstance(data, dict):
        for k, v in data.items():
            tables[k] = _clean_list(v)
    return tables


def save(tables):
    try:
        with open(_FILE, "w") as f:
            json.dump({k: [[n, s] for n, s in v] for k, v in tables.items()}, f)
    except Exception:
        pass


def get(tables, difficulty, advanced):
    """The table for this combination, seeding defaults the first time."""
    k = key(difficulty, advanced)
    if k not in tables:
        tables[k] = list(DEFAULTS)
    return tables[k]


def put(tables, difficulty, advanced, table):
    tables[key(difficulty, advanced)] = table


def qualifies(table, score):
    if score <= 0:
        return False
    if len(table) < cfg.HIGHSCORE_COUNT:
        return True
    return score > table[-1][1]


def insert(table, name, score):
    out = list(table) + [(clean_name(name), int(score))]
    out.sort(key=lambda t: t[1], reverse=True)
    return out[: cfg.HIGHSCORE_COUNT]
