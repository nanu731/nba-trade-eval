"""Development-only rotation challenge. See METHODOLOGY.md before interpreting scores."""
import hashlib
import itertools
import json
import platform
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow
import scipy
import sklearn

from model import build, center, games, net, rotation

YEARS = (2022, 2023, 2024)
OUT = Path("results")
TOL = 1e-8
MODELS = ("regressed", "proportional", "concentrated")


def concentrated(players):
    """Redistribute only above-cap minutes, without cutting the end of the bench."""
    if len(players) < 5:
        raise ValueError("A rotation needs five players")
    cap = max(38, 240 / len(players))
    weights = np.array([p["mpg"] for p in players], dtype=float) ** 1.5
    if not np.all(np.isfinite(weights) & (weights > 0)):
        raise ValueError("Expected positive finite shrunk workloads")
    minutes = np.zeros_like(weights)
    while (minutes == 0).any():
        free = minutes == 0
        tentative = (240 - minutes.sum()) * weights[free] / weights[free].sum()
        if tentative.max() <= cap + TOL:
            minutes[free] = tentative
        else:
            minutes[free] = np.where(tentative > cap, cap, 0)
    return minutes


def stints(minutes):
    """Return (start, end, indices) proving the allocations can be scheduled."""
    m = np.asarray(minutes, dtype=float)
    if (m.ndim != 1 or np.any(m < 0) or np.any(m > 48 + TOL)
            or not np.isfinite(m).all() or abs(m.sum() - 240) > TOL):
        raise ValueError("Infeasible minutes")
    ends = m.cumsum()
    breaks = np.unique(np.r_[0., ends[:-1] % 48, 48.])
    actual = np.zeros_like(m)
    slots = 48 * np.arange(5)
    result = []
    for start, end in zip(breaks[:-1], breaks[1:]):
        if end - start < 1e-11:
            continue
        lineup = ends.searchsorted(slots + (start + end) / 2, side="right")
        if len(set(lineup)) != 5:
            raise ValueError("Player in more than one slot")
        actual[lineup] += end - start
        result.append((float(start), float(end), lineup))
    np.testing.assert_allclose(actual, m, atol=TOL, rtol=0)
    return result


def forecast(past, listing, year):
    """The only current-season input is the opening list of clubs and player IDs."""
    cutoff = f"{year}-10-01"
    if (year not in YEARS or past.date.max() >= cutoff or past.season.max() >= year
            or set(listing) != {"team", "pid"} or listing.pid.duplicated().any()
            or listing.team.nunique() != 30):
        raise ValueError("Invalid forecast snapshot")
    clubs = build(past, cutoff, listing.assign(name="", pos=""), halves=(.5,))
    previous = past[past.season == year - 1]
    last = (previous[previous.minutes > 0].sort_values(["date", "game"])
            .drop_duplicates("pid", keep="last").set_index("pid").team)
    predictions = pd.DataFrame({"regressed": .65 * net(previous)})
    workloads, schedules = {}, []
    for team, players in clubs.items():
        ids = np.array([p["id"] for p in players], dtype=int)
        ability = np.array([p["0.5"] for p in players])
        origin = last.reindex(ids)
        base = rotation(players)
        arrivals = origin.notna() & origin.ne(team)
        predictions.loc[team, "incoming_share"] = base[arrivals].sum() / 240
        predictions.loc[team, "unknown_share"] = base[origin.isna()].sum() / 240
        for label, minutes in [("proportional", base), ("concentrated", concentrated(players))]:
            predictions.loc[team, label] = minutes @ ability / 48
            workloads[team, label] = pd.Series(minutes, index=ids)
            for start, end, active in stints(minutes):
                schedules.append([year, team, label, start, end, *ids[active]])
    for label in MODELS[1:]:
        predictions[label] = center(predictions[label])
    predictions["movement"] = np.where(predictions.incoming_share >= .2, "high", "low")
    return predictions, workloads, schedules


def score(pred, workloads, current):
    """Realized workloads are for error reporting only."""
    result = pred.copy()
    result["actual"] = net(current)
    counts = games(current).groupby("team").size()
    if len(counts) != 30 or not counts.eq(82).all():
        raise ValueError("Incomplete target season")
    played = current.groupby(["team", "pid"]).minutes.sum()
    for (team, model), projected in workloads.items():
        realized = played.loc[team] / counts[team]
        result.loc[team, model + "_minutes_moved"] = (
            projected.subtract(realized, fill_value=0).abs().sum() / 2
        )
    if result.isna().any().any():
        raise ValueError("Missing targets or predictions")
    return result


def summarize(rows):
    metrics = []
    for year, season in [*rows.groupby("season"), ("pooled", rows)]:
        for movement, group in [("all", season), *season.groupby("movement")]:
            for name in MODELS:
                err = group[name] - group.actual
                metrics.append(dict(season=year, movement=movement, teams=len(group), model=name,
                                    rmse=np.sqrt((err ** 2).mean()), mae=err.abs().mean(),
                                    bias=err.mean(), minutes_moved=group[name + "_minutes_moved"].mean()
                                    if name != "regressed" else None))
    return pd.DataFrame(metrics)


def paired(rows):
    """Use grouped totals and counts, preserving weights for unequal subgroup sizes."""
    for movement, group in [("all", rows), *rows.groupby("movement")]:
        errors = group[list(MODELS)].sub(group.actual, axis=0).pow(2)
        by_year = errors.groupby(group.season)
        counts = by_year.size().reindex(YEARS, fill_value=0).to_numpy()
        if counts.min() == 0:
            raise ValueError("Cannot resample an empty season")
        sums = by_year.sum().reindex(YEARS)
        years = range(len(YEARS))
        for model, reference in [("proportional", "regressed"),
                                 ("concentrated", "regressed"),
                                 ("concentrated", "proportional")]:
            values = sums[[model, reference]].to_numpy()

            def rmse_change(indices):
                idx = list(indices)
                first, second = np.sqrt(values[idx].sum(axis=0) / counts[idx].sum())
                return first - second

            draws = [rmse_change(sample) for sample in itertools.product(years, repeat=3)]
            omit = [rmse_change([j for j in years if i != j]) for i in years]
            delta = rmse_change(years)
            wins = int((sums[model] < sums[reference]).sum())
            yield dict(movement=movement, model=model, reference=reference,
                       teams=len(group), seasons_better=wins,
                       delta_mse=(errors[model] - errors[reference]).mean(), delta_rmse=delta,
                       omit_one_min=min(omit), omit_one_max=max(omit),
                       season_draw_min=min(draws), season_draw_max=max(draws))


def run():
    # No switch to open the temporal check. Fingerprint only the development slice.
    df = pd.read_parquet("data/boxes.parquet", filters=[("season", "<=", max(YEARS))])
    if sorted(df.season.unique()) != [2021, *YEARS]:
        raise ValueError("Expected the development panel only")
    records, schedules = [], []
    for year in YEARS:
        current = df[df.season == year]
        roster = current.loc[current.date == current.groupby("team").date.transform("min"),
                             ["team", "pid"]]
        pred, workloads, st = forecast(df[df.season < year], roster, year)
        schedules.extend(st)
        records.append(score(pred, workloads, current).assign(season=year).reset_index())
    rows = pd.concat(records, ignore_index=True)
    metrics = summarize(rows)
    comparisons = pd.DataFrame(paired(rows))
    challenge = comparisons.query("movement == 'all' and model == 'concentrated'")
    passed = (challenge.delta_rmse <= -.10) & (challenge.seasons_better >= 2)
    columns = "season team model start end pid1 pid2 pid3 pid4 pid5".split()
    tables = dict(teams=rows, metrics=metrics, paired=comparisons,
                  stints=pd.DataFrame(schedules, columns=columns))
    OUT.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT / f"rotation_{name}.csv", index=False)
    files = ["rotation_study.py", "model.py", "METHODOLOGY.md",
             *(f"results/rotation_{name}.csv" for name in tables)]
    manifest = {
        "seasons": YEARS, "evidence_before": [f"{y}-10-01" for y in YEARS],
        "rosters": "Opening game listed IDs only", "seed": None,
        "season_resamples": 27, "meets_exploratory_gate": bool(passed.all()),
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "pandas": pd.__version__, "pyarrow": pyarrow.__version__,
                        "scipy": scipy.__version__, "scikit-learn": sklearn.__version__},
        "development_csv_sha256": hashlib.sha256(df.to_csv(index=False).encode()).hexdigest(),
        "sha256": {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in files},
    }
    (OUT / "rotation_run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(metrics.round(4).to_string(index=False))
    print(comparisons.round(4).to_string(index=False))
    print("Passes both development comparisons:", manifest["meets_exploratory_gate"])


class RotationChecks(unittest.TestCase):
    def test_feasible(self):
        for n in (5, 6, 7, 15, 20):
            players = [{"mpg": 40 / (i + 1)} for i in range(n)]
            minutes = concentrated(players)
            self.assertAlmostEqual(sum(minutes), 240)
            self.assertLessEqual(max(minutes), max(38, 240 / n) + TOL)
            lineups = stints(minutes)
            self.assertAlmostEqual(sum(b - a for a, b, _ in lineups), 48)
            self.assertTrue(all(len(set(ids)) == 5 for _, _, ids in lineups))
            np.testing.assert_allclose(minutes, concentrated(players[::-1])[::-1])

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            concentrated([{"mpg": 30}] * 4)
        for m in ([47] * 5, [49, 47, 48, 48, 48], [float("nan")] * 6):
            with self.assertRaises(ValueError):
                stints(m)
        for year, date in ((2022, "2022-10-01"), (2025, "2023-01-01")):
            with self.assertRaises(ValueError):
                forecast(pd.DataFrame({"date": [date], "season": [2021]}),
                         pd.DataFrame({"pid": range(30), "team": range(30)}), year)

    def test_paired_sign_and_order(self):
        rows = pd.DataFrame({"season": YEARS, "movement": "low", "actual": 0,
                             "proportional": 1, "regressed": 2, "concentrated": [0, 1, 2]})
        first, _, third, *_ = paired(rows)
        self.assertEqual(first["delta_rmse"], -1)
        self.assertEqual(first["delta_mse"], -3)
        self.assertEqual(third["seasons_better"], 1)
        self.assertEqual(third["season_draw_min"], -1)
        self.assertEqual(third["season_draw_max"], 1)


if __name__ == "__main__":
    run()
