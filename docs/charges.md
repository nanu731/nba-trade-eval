# Annual charges at the February 2024 deadline

New York would add **$2,780,741** in the hypothetical [Josh Hart](https://www.salaryswish.com/players/josh-hart) for [Rui Hachimura](https://www.salaryswish.com/players/rui-hachimura) exchange. The Lakers would shed the same amount. The calculation subtracts Hart’s $12,960,000 from Hachimura’s $15,740,741. This compares just the two contracts.

For the [two-player return study](pairs.md), exchanging [Draymond Green](https://www.salaryswish.com/players/draymond-green) for [Al Horford](https://www.salaryswish.com/players/al-horford) and [Jrue Holiday](https://www.salaryswish.com/trades/celtics) adds **$24,540,278** for Golden State and saves the same for Boston. That uses $10,000,000 plus $36,861,707 less $22,321,429. The alternate Holiday figure below raises Golden State’s change to $25,298,918. Neither example establishes that a trade could go through.

## What the amounts measure

[charges.csv](../data/charges.csv) contains 86 players from the 525-player adjusted roster immediately before February 7, 2024 Eastern. All 46 players across 17 [deadline transactions](../data/trades.csv) have a figure. Their contracts total $365,051,637 counting each once. The other two transactions contain no player moves. Draft rights and cash have no assigned value here.

Each row has a project player ID (`pid`), display name, estimated 2023–24 cap hit in whole US dollars (`usd`), source URL and a note on the selected deal. For a proposed exchange, sum the incoming figures and subtract the outgoing figures. Missing amounts make the affected total and change unknown. An empty side contributes zero.

Use the 2023–24 **Cap Hit** column for the contract in force before the exchange. Exclude prior waived deals, declined options, cap holds, later signings and changes triggered by the proposed move. For example, [Kevin Knox II](https://www.salaryswish.com/players/kevin-knox-ii) carries Detroit’s prorated $1,845,594 in-season charge. Several veteran charges fall below base pay. Some contracts include incentives. Historical tables may reflect later incentive decisions.

A single figure travels with each player in both directions. The resulting changes balance by construction. Actual team charges can differ because of bonuses, subsequent waivers and other adjustments. These figures cannot establish remaining cash, full payroll, tax costs, apron exposure, matching eligibility, available exceptions or trade legality. For later seasons see the separate [Dallas–Washington study](gafford.md).

## Source choices and disagreements

The CSV links each row to its evidence. SalarySwish player histories supply 81 values. Four rows use historical trade entries and one uses Salary Sport. The sources were reviewed December 13, 2026 Eastern. Source publication times and redistribution rights remain unverified. The analysis is private and retrospective. It does not enter training, affect forecasts or change prediction errors.

| Player | Selected charge | Why the choice matters |
|---|---:|---|
| Gordon Hayward | $31,500,000 | The [February 8 Charlotte entry](https://www.salaryswish.com/trades/hornets) excludes the $1,819,397 trade bonus in his [contract history](https://www.salaryswish.com/players/gordon-hayward). The resulting $33,319,397 is outside the comparison. |
| Buddy Hield | $19,845,098 | The [February 8 Indiana trade](https://www.salaryswish.com/trades/pacers) agrees with [Fanspo](https://fanspo.com/nba/players/buddy-hield/1627741/contract). The [player history](https://www.salaryswish.com/players/buddy-hield) shows $19,321,859 including $753,676 in likely incentives. |
| Doug McDermott | $13,750,000 | The [same Indiana entry](https://www.salaryswish.com/trades/pacers) omits the $250,000 incentive in the [player history](https://www.salaryswish.com/players/doug-mcdermott). Its inclusion would raise the charge to $14,000,000. |
| Jrue Holiday | $36,861,707 | [Boston’s October 1, 2023 acquisition](https://www.salaryswish.com/trades/celtics) agrees with [Fanspo](https://fanspo.com/nba/players/jrue-holiday/201950/contract). The [player history](https://www.salaryswish.com/players/jrue-holiday) has $37,620,347 including $2,665,680 in likely incentives. Exact incentive treatment on February 7 remains uncertain. |
| Cameron Payne | $2,019,706 | The [Milwaukee trade log](https://www.salaryswish.com/trades/bucks) lists $6,500,000, the amount of an earlier waived deal. His [October 2023 Milwaukee contract](https://www.salaryswish.com/players/cam-payne) shows a $2,019,706 charge against $2,891,467 base pay. |
| Julius Randle | $26,943,840 | [Salary Sport’s Knicks archive](https://salarysport.com/basketball/nba/new-york-knicks/2023/) agrees with $25,660,800 base plus $1,283,040 likely incentives. [SalarySwish](https://www.salaryswish.com/players/julius-randle) shows those components but reports $26,346,666 as the total. |

## Gaps

The 40 additional contracts cover selected comparisons including Green, Hart, Ty Jerome, Hachimura and all three Holidays. The 439 remaining adjusted players are unpriced. Two-way and short-term arrangements in the three focus clubs were left out because their terms do not support a comparable standard contract exchange.

| Adjusted team | Covered | Unpriced players |
|---|---:|---|
| Boston | 14 of 17 | Neemias Queta, Drew Peterson, JD Davison |
| Los Angeles Lakers | 14 of 17 | Dylan Windler, Skylar Mays, Colin Castleton |
| New York | 14 of 18 | Taj Gibson, Charlie Brown Jr., Duane Washington Jr., Jacob Toppin |

## Reproduction

From the repository root after the [portable build](../README.md), these checks compare all eight amounts from the two detailed finance studies, verify player IDs, and balance the 17 exchanges. Tested with Python 3.9.6 using the standard library. No random seed is involved.

```sh
shasum -a 256 data/charges.csv data/trades.csv
python3 - <<'PY'
import csv, json
from collections import defaultdict, Counter
from pathlib import Path

def read(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

rows = read("data/charges.csv")
assert list(rows[0]) == ["pid", "name", "usd", "url", "note"]
assert all(r["url"].startswith("https://") and r["note"] and int(r["usd"]) > 0 for r in rows)
charges = {r["pid"]: int(r["usd"]) for r in rows}
names = {r["pid"]: r["name"] for r in rows}
values = {r["name"]: int(r["usd"]) for r in rows}
assert len(rows) == len(charges) == len(values) == 86
moves = [r for r in read("data/trades.csv") if r["pid"]]
assert len(moves) == len({r["pid"] for r in moves}) == 46
deltas = defaultdict(Counter)
for r in moves:
    assert names[r["pid"]] == r["name"]
    deltas[r["deal"]][r["dst"]] += charges[r["pid"]]
    deltas[r["deal"]][r["src"]] -= charges[r["pid"]]
assert len(deltas) == 17 and all(sum(v.values()) == 0 for v in deltas.values())
for p in json.loads(Path("build/data/finance.json").read_text())["players"]:
    assert values[p["name"]] == p["cap_2023_usd"]
year = json.loads(Path("build/data/gafford.json").read_text())["years"][0]
assert values["Daniel Gafford"] == year["gafford_usd"]
assert values["Richaun Holmes"] == year["holmes_usd"]
assert values["Rui Hachimura"] - values["Josh Hart"] == 2780741
assert values["Al Horford"] - values["Draymond Green"] == -12321429
roster = read("build/results/rosters.csv")
assert set(names.items()) <= {(r["id"], r["name"]) for r in roster}
teams = json.loads(Path("build/results/adjusted.json").read_text())["teams"]
pools = {k: set(map(str, v["ids"])) for k, v in teams.items()}
players = set.union(*pools.values())
assert len(players) == 525 and charges.keys() <= players
assert sum(charges[r["pid"]] for r in moves) == 365051637
assert values["Jrue Holiday"] + values["Al Horford"] - values["Draymond Green"] == 24540278
for team in ("BOS", "NY", "LAL"):
    print(team, len(charges.keys() & pools[team]), len(pools[team]))
PY
```

| SHA-256 | Digest |
|---|---|
| data/charges.csv | `0caefe321a1ac07b3243843ca001d74c14e9ad7eb4f62f45a299b518bd63b1e1` |
| data/trades.csv | `810f60d941c3ff188792749c1f2124c9a6872ab30ad25ac7524d5c1a98b630ae` |
