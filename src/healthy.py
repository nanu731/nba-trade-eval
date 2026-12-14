"""Post-forecast sensitivity check. No report or game-day observation enters training."""
import argparse
import hashlib
from io import StringIO
from pathlib import Path
import platform
import re
import unicodedata
import unittest

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
HISTORY = Path("~/Documents/GitHub/nba-match-predictor/data/availability_history.csv").expanduser()
KEYS = ["game", "team", "date"]
TEAMS = dict(GSW="GS", NYK="NY", SAS="SA", WAS="WSH", UTA="UTAH", NOP="NO")
START, END = "2024-02-09", "2024-04-14"


def normalize(name):
    if "," in name:
        last, first = name.split(",", 1)
        name = first + " " + last
    plain = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    plain = re.sub(r"\s+(jr|sr|ii|iii|iv)\.?$", "", plain.strip())
    key = re.sub("[^a-z]", "", plain)
    return {"herbjones": "herbertjones", "camjohnson": "cameronjohnson"}.get(key, key)


def rotation(path, transactions):
    roster = pd.read_csv(path)
    moves = pd.read_csv(transactions).dropna(subset=["pid"]).astype({"pid": int}).set_index("pid")
    assert moves.index.is_unique and roster.id.is_unique
    assert roster.set_index("id").loc[moves.index, "team"].eq(moves.src).all()
    roster["team"] = roster.id.map(moves.dst).fillna(roster.team)
    top = roster.sort_values(["mpg", "id"], ascending=[False, True]).groupby("team").head(5).copy()
    top["key"] = top.name.map(normalize)
    assert len(top) == 150 and top.key.is_unique
    return top


def screen(history, top):
    raw = pd.read_csv(history, dtype=str)
    r = raw[raw.forecast_game_date.between(START, END)].copy()
    r = r.rename(columns=dict(forecast_game_id="game", forecast_game_date="date"))
    r["team"] = r.team_code.replace(TEAMS)
    reported, cutoff, tip = [pd.to_datetime(r[c], utc=True) for c in
                             ["report_at_utc", "forecast_cutoff_utc", "scheduled_tipoff_utc"]]
    assert (tip-cutoff == pd.Timedelta(hours=2)).all()
    assert (cutoff-reported).between(pd.Timedelta(0), pd.Timedelta(hours=24)).all()
    assert (r.game_date == r.date).all() and r.groupby(KEYS).report_at_utc.nunique().eq(1).all()
    r["hours"] = (tip-reported).dt.total_seconds()/3600
    r["covered"] = r.coverage_state.eq("listed")
    assert r.groupby(KEYS).covered.nunique().eq(1).all()
    assert r.loc[r.covered, "status"].isin(["Available", "Probable", "Questionable", "Doubtful", "Out"]).all()
    r["key"] = r.report_player_name.fillna("").map(normalize)
    assert r[r.covered].groupby(["team", "key"]).report_player_name.nunique().max() == 1
    r = r.merge(top[["team", "key", "id"]], how="left", on=["team", "key"], validate="m:1")
    r["flag"] = r.id.notna() & r.status.ne("Available")
    r["uncertain"] = r.id.notna() & ~r.status.isin(["Available", "Probable"])
    flags = r.groupby(KEYS)[["covered", "flag", "uncertain"]].any()
    flags["clear"] = flags.covered & ~flags.flag
    flags["lenient"] = flags.covered & ~flags.uncertain
    flags["both"] = flags.groupby(level="game").clear.transform("all")
    return flags, r


def net(frame):
    totals = frame.groupby("team")[["score", "against", "poss"]].sum()
    return 100 * (totals.score-totals.against) / totals.poss


def metrics(frame, predictions, selected):
    team_net = net(frame.loc[selected])
    if team_net.empty:
        return "0 | 0 | — | — | — | —"
    def rmse(col, actual):
        return np.sqrt(((predictions.loc[actual.index, col]-actual)**2).mean())
    a, b = [rmse(col, team_net) for col in ("baseline", "forecast")]
    matched = rmse("forecast", predictions.loc[team_net.index, "actual"])
    return f"{selected.sum()} | {len(team_net)} | {a:.2f} | {b:.2f} | {b-a:+.2f} | {matched:.2f}"


def random_reference(frame, predictions, draws=5000):
    """Uniform sampling without replacement per team. Share priorities across opponents."""
    rng = np.random.default_rng(20240207)
    games = frame.index.get_level_values("game").unique().sort_values()
    priority = rng.random((draws, len(games)))
    errors = []
    for team, g in frame.groupby(level="team"):
        count = int(g.clear.sum())
        if not count:
            continue
        ix = games.get_indexer(g.index.get_level_values("game"))
        chosen = np.argsort(priority[:, ix], axis=1)[:, :count]
        margin = (g.score - g.against).to_numpy()[chosen].sum(axis=1)
        poss = g.poss.to_numpy()[chosen].sum(axis=1)
        errors.append((100*margin/poss - predictions.at[team, "forecast"])**2)
    return np.quantile(np.sqrt(np.mean(errors, axis=0)), [.05, .5, .95])


def run(history, boxes):
    paths = [BASE/"results/rosters.csv", BASE/"data/trades.csv", BASE/"results/deadline.csv",
             boxes, history]
    top = rotation(*paths[:2])
    flags, r = screen(history, top)
    predictions = pd.read_csv(paths[2], index_col=0)
    box = pd.read_parquet(paths[3], columns=KEYS+["score", "against", "poss", "pid"],
                          filters=[("season", "=", 2023), ("date", ">=", START), ("date", "<=", END)])
    frame = box.drop_duplicates(KEYS).set_index(KEYS)
    assert frame.index.symmetric_difference(flags.index).empty
    assert frame.groupby(level="game").size().eq(2).all()
    frame = frame.join(flags)
    assert np.allclose(net(frame), predictions.actual.sort_index(), atol=1e-8, rtol=0)
    named = box.merge(top[["team", "id"]], left_on=["team", "pid"], right_on=["team", "id"])
    frame["roster"] = named.groupby(KEYS).pid.nunique().reindex(frame.index, fill_value=0).eq(5)
    sizes = frame.groupby(level="team").clear.agg(["sum", "size"])
    conditions = {
        "All games": frame.poss.gt(0),
        "Report present": frame.covered,
        "Top five clear": frame.clear,
        "Allow Probable": frame.lenient,
        "Both teams clear": frame.both,
        "Clear and all five on game roster": frame.clear & frame.roster,
        "Clear, teams with ≥10 clear games": frame.clear & frame.index.get_level_values("team").isin(
            sizes.index[sizes["sum"] >= 10]),
    }
    rows = "\n".join(f"| {label} | {metrics(frame, predictions, cond)} |" for label, cond in conditions.items())
    lower, middle, upper = random_reference(frame, predictions)
    absent = top.loc[~top.id.isin(named.pid), ["team", "name"]]
    missing = ", ".join(f"{name} ({team})" for team, name in absent.itertuples(index=False, name=None))
    audit = []
    for team, group in top.groupby("team"):
        game = frame.xs(team, level="team")
        names = ", ".join(group.name)
        audit.append(f"| {team} | {game.covered.sum()}/{len(game)} | {game.clear.sum()} | "
                     f"{(game.clear & game.roster).sum()} | {names} |")
    hashes = "\n".join(f"- `{p.name}` · `{hashlib.sha256(p.read_bytes()).hexdigest()}`" for p in paths)
    override = "" if boxes.name == "boxes.parquet" else f" --boxes data/{boxes.name}"
    report = f"""# Availability sensitivity • February 9 to April 14, 2024

Of **{len(frame)} team-games**, {frame.covered.sum()} have a team report and **{frame.clear.sum()} ({frame.clear.mean():.1%})** have no adverse top-five status. {sizes['sum'].eq(0).sum()} teams have no qualifying games. {int((frame.clear & ~frame.roster).sum())} qualifying team-games lack at least one of the five names on that day’s box roster. An unlisted player may be unavailable or have left the team. This screen cannot verify a fully healthy lineup.

## Forecast error per 100 estimated possessions

| Sample | Team-games | Teams | Pre-deadline RMSE | Forecast RMSE | Change | Same teams, all games forecast RMSE |
|---|---:|---:|---:|---:|---:|---:|
{rows}

Each team receives one vote. The target is total point differential divided by total estimated possessions, scaled by 100. Negative change favors the forecast over the unadjusted pre-deadline rating on the same games. The last column holds the team set fixed while restoring all its games. Restricting games changes opponent mix, shortens the measurement window and selects on availability. Changes across rows cannot isolate health effects. The ten-game row checks sensitivity to sparse samples.

### How much does the smaller sample matter?

Drawing the same number of games per team as the top-five screen gives a median forecast RMSE of **{middle:.2f}** and a middle 90% range of **{lower:.2f}–{upper:.2f}**. Each of 5,000 draws randomly orders the full schedule and selects each team’s required number of games without replacement. Opponents share game order but may select different counts. This descriptive range shows variation from game selection alone. It cannot establish the effect of health or quantify forecast uncertainty.

## Who qualified

Rank the projected post-trade roster by minutes per appearance estimated before February 7, breaking ties by ESPN ID. Apply February 7–8 player transfers first. Keep each team’s top five fixed. A team report must exist by two hours before scheduled tip. A listed top-five player must be marked Available. Probable, Questionable, Doubtful and Out all exclude the team-game in the main screen. Unlisted players pass only when the team report exists. No earlier report fills a missing team. The roster check uses game-day names independently of minutes or DNP status. All screens are evaluation only. Players absent from every game roster for their projected team include {missing or "none"}.

| Team | Reports / games | Clear | Clear and named | Five highest projected workloads |
|---|---:|---:|---:|---|
{chr(10).join(audit)}

## Reproduction

Run `python healthy.py{override}` after the deadline replay or specify `--history PATH` to supply the local archived report CSV. Python {platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}. Random draw seed 20240207. The [sportsdataverse archive]({r.source_url.iloc[0]}) was retrieved {r.source_retrieved_at_utc.iloc[0]} according to the local extract. Archive SHA-256 recorded there is `{r.source_sha256.iloc[0]}`. Actual publication timing, historical revisions and redistribution permissions remain unverified. Report ages at the scheduled start range from {r.hours.min():g} to {r.hours.max():g} hours. Match on ESPN game, date, team and normalized full player name, ignoring accents, punctuation and suffixes. Matching by name can miss aliases.

### Input SHA-256

{hashes}
"""
    (BASE/"healthy.md").write_text(report)
    print(rows)


class Checks(unittest.TestCase):
    def test_names(self):
        self.assertEqual(normalize("Dončić, Luka"), normalize("Luka Doncic"))
        self.assertEqual(normalize("Porter Jr., Michael"), normalize("Michael Porter Jr."))
        self.assertNotEqual(normalize("Jalen Williams"), normalize("Jaylin Williams"))

    def test_unlisted_missing_and_probable(self):
        header = ("forecast_game_id,forecast_game_date,game_date,team_code,report_at_utc,"
                  "forecast_cutoff_utc,scheduled_tipoff_utc,coverage_state,report_player_name,status")
        prefix = "1,2024-02-09,2024-02-09,{},2024-02-09T18:00Z,2024-02-09T18:00Z,2024-02-09T20:00Z,"
        rows = [prefix.format("BOS") + "listed,Other,Out",
                prefix.format("NYK") + "team_missing_from_report,,",
                prefix.format("DET") + "listed,Player,Probable"]
        top = pd.DataFrame(dict(team=["BOS", "NY", "DET"], key=["player"]*3, id=[1,2,3]))
        flags, _ = screen(StringIO("\n".join([header]+rows)), top)
        self.assertEqual(flags.clear.tolist(), [True,False,False])
        self.assertEqual(flags.lenient.tolist(), [True,True,False])
        self.assertFalse(flags.both.any())

    def test_full_draw(self):
        g = pd.DataFrame(dict(team=["A","A"], game=["1","2"], score=[100,110],
                              against=[95,120], poss=[90,110], clear=[True,True])).set_index(["game","team"])
        forecast = pd.DataFrame({"forecast": [1.]}, index=["A"])
        self.assertTrue(np.allclose(random_reference(g, forecast, 10), 3.5))

    def test_aggregate(self):
        game = pd.DataFrame(dict(team=["A","A"], score=[100,110], against=[95,120], poss=[90,110]))
        self.assertAlmostEqual(net(game)["A"], -2.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=HISTORY)
    parser.add_argument("--boxes", type=Path, default=BASE/"data/boxes.parquet")
    args = parser.parse_args()
    run(args.history, args.boxes)
