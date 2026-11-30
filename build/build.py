#!/usr/bin/env python3
"""Build the goal dataset for the Messi goals site.

Reads raw_goals.txt (one goal per line, career numbering from
messivsronaldo.app) and intl.txt (Wikipedia's list of Argentina goals with
venue and running score), derives running counts, and writes data.json.
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime

HERE = __import__("os").path.dirname(__file__)

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def parse_date(s):
    s = s.strip()
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(s)


STAGES = ["Round of 32", "Round of 16", "Quarter-final", "Semi-final", "Final", "Group"]


def split_stage(comp):
    for st in STAGES:
        if comp.endswith(" " + st):
            return comp[: -len(st) - 1].strip(), st
    return comp.strip(), None


def team_for(base, d):
    if base.startswith(("World Cup", "Copa America", "International Friendly")):
        return "ARG"
    if d < date(2021, 8, 1):
        return "BAR"
    if d < date(2023, 7, 1):
        return "PSG"
    return "MIA"


def minute_sort(m):
    # "90+4" -> 94.0 ; "45+2" -> 47
    if "+" in m:
        a, b = m.split("+")
        return int(a) + int(b) * 0.01 + 0.001
    return float(m)


rows = []
for line in open(f"{HERE}/raw_goals.txt", encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    p = line.split("|")
    assert len(p) == 11, line
    n, mi, fs, opp, han, wdl, body, typ, ast, ds, comp = [x.strip() for x in p]
    rows.append(dict(
        n=int(n), m=mi.replace("'", ""), fs=fs.replace(" ", ""), opp=opp, v=han, r=wdl,
        body=body, type=typ, ast=None if ast in ("-", "") else ast,
        d=parse_date(ds), comp_raw=comp))

rows.sort(key=lambda r: r["n"])
nums = [r["n"] for r in rows]
assert nums == list(range(1, len(rows) + 1)), "career numbering has gaps"

# ---------------------------------------------------------------- normalise
BODY = {"Left foot": "L", "Right foot": "R", "Header": "H", "Other": "O"}
TYPE = {"Inside box": "IB", "Outside box": "OB", "Free kick": "FK", "Penalty": "PK"}

for r in rows:
    base, stage = split_stage(r["comp_raw"])
    r["team"] = team_for(base, r["d"])
    r["stage"] = stage
    r["b"] = BODY[r["body"]]
    r["t"] = TYPE[r["type"]]
    # Competition display names
    if r["team"] == "ARG":
        r["base"] = base  # replaced below from the Wikipedia list
    else:
        mapping = {
            "La Liga": "La Liga",
            "Copa del Rey": "Copa del Rey",
            "Champions League": "UEFA Champions League",
            "Supercopa de Espana": "Supercopa de España",
            "UEFA Super Cup": "UEFA Super Cup",
            "Club World Cup": "FIFA Club World Cup",
            "Ligue 1": "Ligue 1",
            "Trophée des Champions": "Trophée des Champions",
            "MLS": "MLS",
            "MLS Cup": "MLS Cup Playoffs",
            "Leagues Cup": "Leagues Cup",
            "Champions Cup": "Concacaf Champions Cup",
            "Campeones Cup": "Campeones Cup",
        }
        assert base in mapping, (r["n"], base)
        r["base"] = mapping[base]
        if r["base"] == "MLS Cup Playoffs":
            r["stage"] = {"Round of 16": "Round One", "Quarter-final": "Conference semifinal",
                          "Semi-final": "Conference final", "Final": "MLS Cup final"}.get(stage, stage)

# --------------------------------------------- align Argentina goals with Wikipedia
intl = []
for line in open(f"{HERE}/intl.txt", encoding="utf-8"):
    p = [x.strip() for x in line.strip().split("|")]
    if len(p) != 7:
        continue
    k, ds, venue, opp, after, final, comp = p
    intl.append(dict(k=int(k), d=parse_date(ds), venue=venue, opp=opp, after=after, final=final, comp=comp))

arg = [r for r in rows if r["team"] == "ARG"]
if len(arg) != len(intl):
    sys.exit(f"Argentina goals: {len(arg)} in career list vs {len(intl)} in international list")
problems = []
for r, w in zip(arg, intl):
    dd = abs((r["d"] - w["d"]).days)
    if dd > 1:
        problems.append((r["n"], r["d"], w["k"], w["d"], r["opp"], w["opp"]))
    r["d"] = w["d"]  # local match date
    r["venue"] = w["venue"]
    r["after"] = w["after"]
    fn = None
    if "pens" in w["final"]:
        fn = "after extra time; won " + re.search(r"won (\S+) on pens", w["final"]).group(1) + " on penalties"
    elif "a.e.t." in w["final"]:
        fn = "after extra time"
    r["final_note"] = fn
    c = w["comp"]
    m = re.match(r"(\d{4}) FIFA World Cup", c)
    if m:
        r["base"] = f"FIFA World Cup {m.group(1)}"
    elif "World Cup qualifying" in c:
        r["base"] = f"World Cup qualifier ({c[:4]})"
    elif "Copa América" in c:
        r["base"] = "Copa América Centenario" if "Centenario" in c else f"Copa América {c[:4]}"
    elif c.startswith("Superclásico"):
        r["base"] = "Superclásico de las Américas"
    else:
        r["base"] = "International friendly"
        r["stage"] = None
if problems:
    print("DATE MISMATCHES:", *problems, sep="\n  ")
    sys.exit(1)

# Club penalty-shootout and aggregate notes (club games only)
NOTES = {
    813: "won on penalties", 814: "won on penalties", 817: "won on penalties, Leagues Cup winners",
    900: "Miami out on away goals",
}
for r in rows:
    if r["n"] in NOTES:
        r["final_note"] = NOTES[r["n"]]

# ---------------------------------------------------------------- derived counts
team_count = defaultdict(int)
year_count = defaultdict(int)
comp_count = defaultdict(int)
wc_count = 0
firsts = {}
for r in rows:
    team_count[r["team"]] += 1
    r["tn"] = team_count[r["team"]]
    year_count[r["d"].year] += 1
    r["yn"] = year_count[r["d"].year]
    fam = r["base"]
    if fam.startswith("FIFA World Cup"):
        wc_count += 1
        r["wcn"] = wc_count
        fam = "FIFA World Cup"
    elif fam.startswith("Copa América"):
        fam = "Copa América"
    elif fam.startswith("World Cup qualifier"):
        fam = "World Cup qualifiers"
    comp_count[(r["team"], fam)] += 1
    r["cn"] = comp_count[(r["team"], fam)]
    r["fam"] = fam

# goals within the same match
matches = defaultdict(list)
for r in rows:
    matches[(r["d"], r["opp"], r["team"])].append(r)
for ms in matches.values():
    ms.sort(key=lambda r: r["n"])
    for i, r in enumerate(ms, 1):
        r["mi"], r["mt"] = i, len(ms)

TEAM_NAME = {"BAR": "Barcelona", "ARG": "Argentina", "PSG": "Paris Saint-Germain", "MIA": "Inter Miami"}
totals = dict(team_count)

# milestones that the data itself proves
for r in rows:
    ms = []
    if r["n"] == 1:
        ms.append("First senior goal")
    elif r["n"] % 100 == 0:
        ms.append(f"{r['n']}th career goal")
    if r["tn"] == 1:
        ms.append(f"First goal for {TEAM_NAME[r['team']]}")
    elif r["tn"] % 100 == 0:
        ms.append(f"{r['tn']}th goal for {TEAM_NAME[r['team']]}")
    if r["tn"] == totals[r["team"]] and r["team"] != "MIA":
        ms.append(f"Last goal for {TEAM_NAME[r['team']]}")
    if r["cn"] == 1 and r["fam"] in ("La Liga", "UEFA Champions League", "FIFA World Cup", "Copa América",
                                      "Ligue 1", "MLS", "World Cup qualifiers", "Copa del Rey"):
        ms.append(f"First {r['fam']} goal")
    r["ms"] = ms

# ---------------------------------------------------------------- sanity checks
def g(n):
    return rows[n - 1]

checks = {
    "totals": totals,
    "2012 count at #313/#314": (g(313)["yn"], g(314)["yn"]),
    "Barca count #558 #665 #714 #715 #743": [g(x)["tn"] for x in (558, 665, 714, 715, 743)],
    "ARG count #508 #801 #932": [g(x)["tn"] for x in (508, 801, 932)],
    "WC count #11 #912-#919": [g(x).get("wcn") for x in (11, 912, 913, 914, 915, 916, 917, 918, 919)],
    "MIA count #929": g(929)["tn"],
    "UCL count at #416": g(416)["cn"],
    "La Liga count at #413": g(413)["cn"],
    "goals in 2012": year_count[2012],
}
for k, v in checks.items():
    print(f"{k}: {v}")

# ---------------------------------------------------------------- output
out = []
for r in rows:
    o = {
        "n": r["n"], "d": r["d"].isoformat(), "m": r["m"], "opp": r["opp"], "v": r["v"], "r": r["r"],
        "fs": r["fs"], "b": r["b"], "t": r["t"], "team": r["team"], "comp": r["base"], "tn": r["tn"],
        "yn": r["yn"], "mi": r["mi"], "mt": r["mt"],
    }
    if r["stage"]:
        o["st"] = r["stage"]
    if r["ast"]:
        o["a"] = r["ast"]
    if r.get("venue"):
        o["ven"] = r["venue"]
    if r.get("after"):
        o["af"] = r["after"]
    if r.get("final_note"):
        o["fn"] = r["final_note"]
    if r.get("wcn"):
        o["wc"] = r["wcn"]
    if r["ms"]:
        o["ms"] = r["ms"]
    out.append(o)

meta = {
    "total": len(out), "totals": totals, "through": rows[-1]["d"].isoformat(),
    "years": {str(y): c for y, c in sorted(year_count.items())},
}
json.dump({"meta": meta, "goals": out}, open(f"{HERE}/data.json", "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
print("wrote", len(out), "goals;", "data.json bytes:", len(open(f"{HERE}/data.json", encoding="utf-8").read()))
