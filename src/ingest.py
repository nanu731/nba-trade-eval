"""Offline ESPN summary import. Run python ingest.py [--cache PATH].

For a new snapshot, python ingest.py --download uses the event IDs from
data/boxes_manifest.csv. It fetches current summaries into data/espn_recent,
writing its regenerated panel and manifest there as well. This may produce
different hashes. Use --frozen to replay only the exact archived inputs.
The provider's historical revision dates and redistribution rights are unknown.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time
from urllib.request import urlopen
from zoneinfo import ZoneInfo

import pandas as pd
import pyarrow

BASE = Path(__file__).resolve().parent / "data"
CACHE = Path("~/Documents/GitHub/nba-match-predictor/data/cache").expanduser()
MANIFEST = BASE / "boxes_manifest.csv"
URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event="
ET = ZoneInfo("America/New_York")
SEASONS = range(2021, 2026)


def download():
    target = BASE / "espn_recent"
    target.mkdir(exist_ok=True)
    with MANIFEST.open() as handle:
        for row in csv.DictReader(handle):
            game = row["game"]
            if not game.isdigit():
                raise ValueError("Invalid event identifier")
            out = target / f"basketball_espn_{game}.json"
            if out.exists():
                continue
            time.sleep(1)
            with urlopen(URL + game, timeout=45) as response:
                payload = json.load(response)
            if payload["header"]["id"] != game:
                raise ValueError(game)
            wrapper = dict(payload=payload, source_url=URL + game,
                           retrieved_at=datetime.now(timezone.utc).isoformat())
            tmp = out.with_suffix(".tmp")
            tmp.write_text(json.dumps(wrapper))
            tmp.replace(out)
    return target


def possessions(team):
    s = {x["name"]: x["displayValue"] for x in team["statistics"]}
    attempts = int(s["fieldGoalsMade-fieldGoalsAttempted"].split("-")[1])
    free = int(s["freeThrowsMade-freeThrowsAttempted"].split("-")[1])
    return attempts + .44 * free - int(s["offensiveRebounds"]) + int(s["totalTurnovers"])


def player_rows(box, competitors, season):
    team = box["team"]["abbreviation"]
    here = competitors[team]
    opp, away = next((k, v) for k, v in competitors.items() if k != team)
    stats = box["statistics"][0]
    rows = []
    for athlete in stats["athletes"]:
        bio = athlete["athlete"]
        # CHI uses a bare surname in some 2025–26 games. The complete ESPN
        # identity is present in game 401810908. Never infer a generic ID.
        linked = "id" not in bio
        if linked and (season, team, bio.get("shortName")) == (2025, "CHI", "Olbrich"):
            bio = {"id": "5107156", "displayName": "Lachlan Olbrich",
                   "position": {"abbreviation": "C"}}
        dnp = athlete["didNotPlay"]
        if dnp and not athlete["stats"]:
            values = [0] * 14
        else:
            s = dict(zip(stats["labels"], athlete["stats"], strict=True))
            shots = [int(v) for key in ("FG", "3PT", "FT") for v in s[key].split("-")]
            counts = [int(s[k]) for k in ("OREB", "DREB", "AST", "TO", "STL", "BLK")]
            values = [None if s["MIN"] == "--" else int(s["MIN"]), int(s["PTS"]), *shots, *counts]
        fields = "minutes_raw pts fgm fga fg3m fg3a ftm fta oreb dreb ast tov stl blk".split()
        rows.append(dict(team=team, opp=opp, home=here["homeAway"] == "home",
                         pid=int(bio["id"]), name=bio["displayName"],
                         pos=bio.get("position", {}).get("abbreviation"),
                         score=int(here["score"]), against=int(away["score"]),
                         did_not_play=dnp, linked_id=linked, **dict(zip(fields, values, strict=True))))
    total = sum((row["minutes_raw"] or 0) for row in rows)
    # CHI's surname-only placeholder has no valid line even in games
    # where Olbrich played. Attribute the residual only when one line is
    # unknown. Estimated minutes are uncertain because ESPN rounds minutes.
    for row in rows:
        row["estimated_line"] = row["linked_id"] and not row["did_not_play"]
        row["minutes"] = row["minutes_raw"] or 0
        if row["estimated_line"]:
            if sum(r["minutes_raw"] is None for r in rows) != 1:
                raise ValueError("Ambiguous unresolved lines")
            totals = dict(zip(stats["labels"], stats["totals"], strict=True))
            vector = [int(totals["PTS"]),
                      *[int(v) for k in ("FG", "3PT", "FT") for v in totals[k].split("-")],
                      *[int(totals[k]) for k in ("OREB", "DREB", "AST", "TO", "STL", "BLK")]]
            for key, value in zip(fields[1:], vector, strict=True):
                row[key] = value - sum(r[key] for r in rows if r is not row)
                if row[key] < 0:
                    raise ValueError("Invalid residual")
            row["minutes"] = max(0, 240 + 25 * (len(here["linescores"]) - 4) - total)
            total += row["minutes"]
    for row in rows:
        row["minutes"] = 240 * row["minutes"] / total
    return rows


def read_game(path):
    raw = path.read_bytes()
    wrapper = json.loads(raw)
    payload = wrapper["payload"]
    h = payload["header"]
    season = h["season"]["year"] - 1
    c = h["competitions"][0]
    if season not in SEASONS or h["season"]["type"] != 2 or not c["status"]["type"]["completed"]:
        return "outside_scope"
    game = h["id"]
    date = datetime.fromisoformat(c["date"]).astimezone(ET).date().isoformat()
    if date in ("2023-12-09", "2024-12-17", "2025-12-16"):
        return "cup_final"
    box = payload["boxscore"]
    competitors = {x["team"]["abbreviation"]: x for x in c["competitors"]}
    if len(competitors) != 2 or len(box["teams"]) != 2 or len(box["players"]) != 2:
        raise ValueError(f"Incomplete game {game}")
    poss = sum(map(possessions, box["teams"])) / 2
    rows = [r for t in box["players"] for r in player_rows(t, competitors, season)]
    for r in rows:
        r.update(season=season, date=date, game=game, poss=poss)
    if URL + game != wrapper["source_url"] or not path.stem.endswith(game):
        raise ValueError(f"Source ID does not match file or URL for {game}")
    meta = dict(game=game, season=season, date=date, source_url=wrapper["source_url"],
                retrieved_at=wrapper["retrieved_at"], sha256=hashlib.sha256(raw).hexdigest())
    return meta, rows


def main():
    from concurrent.futures import ThreadPoolExecutor
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--download", action="store_true")
    mode.add_argument("--frozen", action="store_true",
                      help="Require the original manifest and all source digests")
    args = parser.parse_args()
    cache = download() if args.download else args.cache
    if args.frozen:
        with MANIFEST.open() as stream:
            expected = list(csv.DictReader(stream))
        paths = [cache / row["path"] for row in expected]
        if any(not p.resolve().is_relative_to(cache.resolve()) for p in paths):
            raise ValueError("Manifest contains a path outside the cache")
    else:
        paths = sorted(p for pattern in ("upset_pregame/boxes/basketball_espn_*.json",
                       "basketball_espn_*.json", "rotation_espn_*.json") for p in cache.glob(pattern))
    if not paths:
        raise FileNotFoundError(f"No source summaries found in {cache}")
    manifest, records, excluded = [], [], Counter()
    errors = []
    with ThreadPoolExecutor(12) as pool:
        jobs = [(p, pool.submit(read_game, p)) for p in paths]
        for index, (path, job) in enumerate(jobs):
            try:
                item = job.result()
            except Exception as exc:
                errors.append([path.name, repr(exc)])
                print(errors[-1], flush=True)
                continue
            if isinstance(item, str):
                if args.frozen:
                    raise ValueError(f"Archived game no longer in scope: {path.name}")
                excluded[item] += 1
                continue
            meta, rows = item
            meta["path"] = str(path.relative_to(cache))
            if args.frozen and {k:str(v) for k,v in meta.items()} != expected[index]:
                raise ValueError(f"Archived source or metadata changed: {path.name}")
            manifest.append(meta)
            records.extend(rows)
            if index % 1000 == 0:
                print(index, flush=True)
    if errors:
        raise ValueError(errors[:10])
    df = pd.DataFrame(records).sort_values(["season", "date", "game", "team", "pid"])
    BASE.mkdir(exist_ok=True)
    sources = pd.DataFrame(manifest).sort_values(["season", "date", "game"])
    summarize(df, sources, excluded, cache if args.download else BASE, args.frozen)


def summarize(df, sources, excluded, directory=BASE, frozen=False):
    group = df.groupby(["game", "team"])
    games = df.groupby("season").game.nunique()
    counts = df.groupby(["season", "team"]).game.nunique()
    score_diff = group.pts.sum() - group.score.first()
    checks = {
        "games": games.to_dict(),
        "excluded": dict(excluded),
        "rows": len(df),
        "players": df.pid.nunique(),
        "missing_position": int(df.pos.isna().sum()),
        "missing_minutes_raw": int(df.minutes_raw.isna().sum()),
        "missing_minutes_allocated_zero": int((df.minutes_raw.isna() & df.minutes.eq(0)).sum()),
        "scored_at_zero_minutes": int((df.minutes.eq(0) & df.pts.gt(0)).sum()),
        "estimated_lines": int(df.estimated_line.sum()),
        "residual_rule": "Olbrich unnamed stat lines estimated from CHI totals minus all other players. Minutes use remaining regulation and OT time before normalization.",
        "crosswalk_olbrich": int(df.linked_id.sum()),
        "invalid_shooting": int(((df.fgm > df.fga) | (df.fg3m > df.fg3a)
            | (df.fg3a > df.fga) | (df.fg3m > df.fgm) | (df.ftm > df.fta)
            | (df.pts != 2*df.fgm + df.fg3m + df.ftm)).sum()),
        "dnp": int(df.did_not_play.sum()),
        "duplicate_player_game": int(df.duplicated(["game", "pid"]).sum()),
        "team_seasons": len(counts),
        "team_seasons_not_82": int((counts != 82).sum()),
        "score_mismatch": int((score_diff != 0).sum()),
        "invalid_minutes": int(((group.minutes.sum() - 240).abs() > 1e-8).sum()),
        "invalid_sides": int(((group.home.first().groupby(level=0).sum() != 1)
            | (df.groupby("game").team.nunique() != 2)).sum()),
        "invalid_possessions": int((df.poss.isna() | (df.poss <= 0)).sum()),
        "python": platform.python_version(), "pandas": pd.__version__, "pyarrow": pyarrow.__version__,
        "retrieval_first": str(pd.to_datetime(sources.retrieved_at, format="ISO8601", utc=True).min()),
        "retrieval_last": str(pd.to_datetime(sources.retrieved_at, format="ISO8601", utc=True).max()),
        "vintage": "Retrospective snapshots. Historical knowledge times and redistribution rights unknown.",
        "minutes": "240 * recorded minutes / team total. Missing minutes receive no allocation except flagged residual estimates.",
        "poss": "Mean of both teams' FGA + 0.44 FTA - OREB + totalTurnovers, including OT.",
    }
    print(json.dumps(checks, indent=2))
    if (games.to_dict() != {year: 1230 for year in SEASONS}
            or len(counts) != 150 or sources.game.duplicated().any()
            or any(checks[k] for k in ("team_seasons_not_82", "duplicate_player_game",
                    "score_mismatch", "invalid_shooting", "invalid_minutes", "invalid_sides", "invalid_possessions"))):
        raise ValueError("Failed box checks")
    columns = ("season date game team opp home pid name pos minutes pts fgm fga fg3m fg3a "
               "ftm fta oreb dreb ast tov stl blk score against poss did_not_play minutes_raw linked_id estimated_line").split()
    out = directory / "boxes.parquet"
    tmp = out.with_suffix(".tmp")
    df[columns].to_parquet(tmp, index=False)
    tmp.replace(out)
    manifest = directory / "boxes_manifest.csv"
    if not frozen:
        sources.to_csv(manifest, index=False)
    for path in (manifest, out):
        checks[path.name + "_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (directory / "boxes_qa.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    main()
