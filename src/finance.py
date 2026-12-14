"""Rebuild a historical contract ledger offline. No player forecasts enter this module."""
import hashlib
import json
from itertools import product
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "NBA deal, 2024-02-08": "https://www.nba.com/news/pistons-trade-bojan-bogdanovic-alec-burks-knicks",
    "SalarySwish trade ledger": "https://www.salaryswish.com/trades/312",
    "RealGM picks": "https://basketball.realgm.com/nba/teams/New-York-Knicks/20/trade-deadline",
    "Toronto, 2023-12-30": "https://www.nba.com/raptors/news/raptors-complete-trade-with-new-york",
    "NBA apron, 2023-06-30": "https://pr.nba.com/nba-salary-cap-for-2023-24-season-set-at-136-021-million/",
    "2023 CBA, Article VII (mirror)": "https://atlhawksfanatic.github.io/research/CBA/2023-NBA-NBPA-Collective-Bargaining-Agreement.pdf",
}
# Annual cap hit, protected base, then next-year scheduled hit and protected floor.
TERMS = [
    ("Bojan Bogdanovic", "DET", 20_000_000, 20_000_000, 19_032_850, 2_000_000, "partial guarantee"),
    ("Alec Burks", "DET", 10_489_600, 10_489_600, 0, 0, "expires"),
    ("Evan Fournier", "NYK", 18_857_143, 18_857_143, 19_000_000, 0, "team option"),
    ("Quentin Grimes", "NYK", 2_385_720, 2_335_720, 4_296_682, 4_206_632, "exercised 2023-10-30"),
    ("Ryan Arcidiacono", "NYK", 2_019_706, 2_528_233, 0, 0, "expires"),
    ("Malachi Flynn", "NYK", 3_873_025, 3_873_025, 0, 0, "expires"),
]


def expanded_2023(out):
    """Illustrative expanded exception assuming first apron compliance."""
    return max(min(2*out + 250_000, out + 7_500_000), 5*out//4 + 250_000)


def build():
    players = []
    for name, team, cap, base, future, floor, control in TERMS:
        players.append(dict(name=name, from_team=team, to_team="NYK" if team == "DET" else "DET",
                            cap_2023_usd=cap, guaranteed_2023_usd=base,
                            scheduled_cap_2024_usd=future, guaranteed_2024_usd=floor,
                            control_2024=control,
                            source="https://www.salaryswish.com/players/" + name.lower().replace(" ", "-")))
    picks = [dict(year=y, round=2, origin="NYK", from_team="NYK", to_team="DET",
                  protections=None, value_usd=None) for y in (2028, 2029)]
    inputs = dict(players=players, picks=picks, cash=dict(from_team="NYK", to_team="DET", usd=None),
                  first_apron_usd=172_346_000, sources=SOURCES)
    digest = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()

    def comparison(charges):
        rows = {}
        for team in ("NYK", "DET"):
            keep, trade = [sum(charges[p["name"]] for p in players if p[key] == team)
                           for key in ("from_team", "to_team")]
            rows[team] = dict(keep_usd=keep, trade_usd=trade, change_usd=trade-keep)
        return rows

    annual = {p["name"]: p["cap_2023_usd"] for p in players}
    current = comparison(annual)
    group = current["NYK"]["keep_usd"] - annual["Malachi Flynn"]
    screen = dict(matched_out_usd=group, excluded="Malachi Flynn",
                  ceiling_usd=expanded_2023(group), margin_usd=expanded_2023(group)-current["NYK"]["trade_usd"],
                  assumption="Cap-hit proxy, expanded exception, compliant first apron")
    scenarios = []
    for bojan, evan in product(("waive early", "retain"), ("decline", "exercise")):
        exits = {"partial guarantee": bojan == "waive early", "team option": evan == "decline"}
        charges = {p["name"]: p["guaranteed_2024_usd"] if exits.get(p["control_2024"])
                   else p["scheduled_cap_2024_usd"] for p in players}
        scenarios.append(dict(bogdanovic=bojan, fournier=evan, **comparison(charges)))
    return dict(package_id="2024-02-08-NYK-DET", effective_date="2024-02-08",
                retrieved_utc="2026-12-14T00:16:28Z", historical_ledger_available_at=None,
                use="Retrospective terms only. Excluded from forecast features.",
                rights="Redistribution unverified", inputs_sha256=digest, **inputs,
                legality_status="unknown", observed_completed=True, nyk_screen=screen,
                cap_2023=current, protected_base_2024=comparison({p["name"]: p["guaranteed_2024_usd"]
                                                                for p in players}),
                cap_2024_scenarios=scenarios)


def usd(n):
    return ("−" if n < 0 else "") + f"${abs(n):,}"


def report(d):
    contracts = "\n".join(
        f"| [{p['name']}]({p['source']}) | {p['to_team']} | {usd(p['cap_2023_usd'])} | "
        f"{usd(p['guaranteed_2023_usd'])} | {p['control_2024']} | "
        f"{usd(p['guaranteed_2024_usd'])} | {usd(p['scheduled_cap_2024_usd'])} |"
        for p in d["players"])
    rows = "\n".join(
        f"| {s['bogdanovic']} | {s['fournier']} | {usd(s['NYK']['keep_usd'])} | "
        f"{usd(s['NYK']['trade_usd'])} | {usd(s['NYK']['change_usd'])} | {usd(s['DET']['change_usd'])} |"
        for s in d["cap_2024_scenarios"])
    references = " · ".join(f"[{k}]({v})" for k, v in SOURCES.items())
    now, floor, screen = d["cap_2023"]["NYK"], d["protected_base_2024"]["NYK"], d["nyk_screen"]
    return f"""# New York and Detroit • 8 February 2024

New York took on **{usd(now['change_usd'])} more** in annual cap charges, receiving {usd(now['trade_usd'])} and sending {usd(now['keep_usd'])}. Detroit shed the same amount. These are full-season figures for the exchanged contracts only. Remaining checks, tax, cap room, replacement signings and transaction cash require separate accounting.

Detroit also received **New York’s own 2028 and 2029 second-round picks** and cash. Two transaction histories identify both picks. Neither lists protection terms or an exact cash amount. Leave these fields and pick values unknown. Later re-trades are excluded. The package documents one accepted price, with no allocation between Burks and Bogdanovic.

## Contract terms at the deadline

| Player and source | To | 2023–24 cap | Protected base | 2024–25 control | Protected base | Scheduled cap |
|---|---|---:|---:|---|---:|---:|
{contracts}

Grimes has listed likely incentives of $50,000 and $90,050 in successive years. Arcidiacono’s contract shows a lower cap hit than base pay. New York’s 2024–25 protected base falls from {usd(floor['keep_usd'])} to {usd(floor['trade_usd'])}. Bogdanovic’s partial protection confers no guaranteed playing time. Retention through the reported June 28 trigger adds $17,032,850 in protection. Fournier’s team option is a separate decision.

## 2024–25 salary sensitivity

Use the same choices for whichever club holds each contract. Change equals trade minus keep. Detroit’s keep and trade amounts reverse New York’s.

| Bogdanovic | Fournier | NYK keep | NYK trade | NYK change | DET change |
|---|---|---:|---:|---:|---:|
{rows}

An early waiver leaves $2 million charged with no offset or stretch. Holding Bogdanovic while declining Fournier increases New York’s scheduled burden despite the lower guaranteed floor. Three contracts expire this summer and the other three end by summer 2025. Assume no new deals. Zero scheduled salary after expiry excludes cap holds and possible qualifying offers. Future bonus classifications may change. No production or win value is assigned to additional years.

## Transaction checks

The NBA confirmed completion. Independent legality remains **unknown**. Toronto sent Flynn to New York on December 30. Article VII §6(j)(4) restricts aggregation within two months for exception acquisitions. SalarySwish lists a separate Flynn exception. Excluding him from matching leaves {usd(screen['matched_out_usd'])} outgoing. Using cap charges as proxies, §6(j)(1)(iv) yields a {usd(screen['ceiling_usd'])} ceiling and {usd(screen['margin_usd'])} margin, conditional on compliance with the {usd(d['first_apron_usd'])} first apron under §2(e). This calculation cannot establish legal execution.

Reconstruct both clubs’ exception usage, matching adjustments, apron payrolls, cash limits (§8), pick encumbrances and ordered roster changes before recommending an alternative. The exchange alone moves two additional players to Detroit and opens two spots in New York.

## Evidence and rebuild

{references}

SalarySwish player links above are retrospective. Exact historical publication times and redistribution rights remain unverified. The February 8 intervention stays separate from February 7 forecast features. No later option decisions enter the scenarios.

Run `python3 finance.py` and `python3 -m unittest finance` offline with Python 3.9+ (tested on 3.9.6). No random seed or prediction errors apply. The normalized input SHA-256 is `{d['inputs_sha256']}`. It covers transcribed facts and URLs only. Retrieval checkpoint {d['retrieved_utc']}.
"""


class LedgerTests(unittest.TestCase):
    def test_balance(self):
        data = build()
        self.assertEqual(len({p['name'] for p in data['players']}), 6)
        self.assertEqual(data["cap_2023"]["NYK"]["change_usd"], 3_354_006)
        for row in [data["cap_2023"], *data["cap_2024_scenarios"]]:
            self.assertEqual(row["NYK"]["change_usd"], -row["DET"]["change_usd"])

    def test_control(self):
        data = build()
        self.assertEqual(data['protected_base_2024']['NYK']['change_usd'], -2_206_632)
        self.assertEqual([r['NYK']['change_usd'] for r in data['cap_2024_scenarios']],
                         [-2_296_682, -21_296_682, 14_736_168, -4_263_832])

    def test_screen(self):
        d = build()
        self.assertEqual(d["nyk_screen"]["margin_usd"], 272_969)
        self.assertEqual(d["legality_status"], "unknown")
        self.assertIsNone(d["cash"]["usd"])
        self.assertEqual([(p["year"], p["round"], p["origin"]) for p in d["picks"]],
                         [(2028, 2, "NYK"), (2029, 2, "NYK")])


if __name__ == "__main__":
    ledger = build()
    (ROOT/"data").mkdir(exist_ok=True)
    (ROOT/"data"/"finance.json").write_text(json.dumps(ledger, indent=2)+"\n", encoding="utf-8")
    (ROOT/"financial.md").write_text(report(ledger), encoding="utf-8")
