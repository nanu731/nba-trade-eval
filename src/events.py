"""Retrospective diagnostics. Never use flags or score checks for live features."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, math, platform, re
import pandas as pd
import pyarrow

ROOT = Path.home()/'Documents/GitHub/nba-match-predictor/data/cache'
CUP = {'2023-12-10','2024-12-18','2025-12-17'}  # UTC championship game starts
FIELDS = ['2m','2x','3m','3x','1m','1x','orb','drb','to']


def read(path):
    raw = path.read_bytes()
    d = json.loads(raw)['payload']
    h = d['header']
    c = h['competitions'][0]
    s = h['season']
    if s['year'] not in (2024,2025,2026) or s['type'] != 2 or not c['status']['type']['completed']:
        return
    if c['date'][:10] in CUP:
        return
    return h['id'], s['year']-1, hashlib.sha256(raw).hexdigest(), d if d.get('plays') else None


def seconds(clock):
    m, _, s = clock.rpartition(':')
    return int(m or 0)*60+float(s)


def audit(d):
    c = d['header']['competitions'][0]
    sides = {t['homeAway']:t['id'] for t in c['competitors']}
    home, away = sides['home'], sides['away']
    scores = {t['id']:int(t['score']) for t in c['competitors']}
    counts = {t:Counter() for t in scores}
    last = {t:0 for t in scores}
    rows = []
    triggered = restored = False
    clock_ok = score_ok = True
    prev = (0,0)
    group = 0
    owner = made = None
    for i,e in enumerate(d['plays']):
        q = e['period']['number']
        sec = seconds(e['clock']['displayValue'])
        when = q,-sec
        clock_ok &= when >= prev
        if q != prev[0]:
            owner = made = None
        prev = when
        margin = last[home]-last[away]
        now = {home:e['homeScore'],away:e['awayScore']}
        after = now[home]-now[away]
        if q == 4:
            limit = math.ceil(10+sec/48)
            triggered |= abs(margin)>=limit
            naive = triggered
            triggered |= abs(after)>=limit
            restored |= triggered and abs(after)<limit
        else:
            naive = False
        t = e.get('team',{}).get('id')
        desc = e.get('text','').lower()
        kind = e.get('type',{}).get('text','').lower()
        n = e.get('pointsAttempted',0)
        points = n if e.get('scoringPlay') else 0
        score_ok &= all(now[a]-last[a]==(points if a==t else 0) for a in scores)
        last = now
        if n in (1,2,3):
            label = str(n)+('m' if points else 'x')
        elif e.get('shortDescription')=='Turnover':
            label = 'to'
        elif kind in ('offensive rebound','defensive rebound'):
            label = ('team_' if 'team rebound' in desc else '') + ('orb' if kind[0]=='o' else 'drb')
        elif (kind in ('end period','end of period')
              or (e.get('shortDescription','').startswith('End of ') and kind!='end game')
              or e.get('shortDescription')=='Halftime'):
            label = 'end'
        else:
            continue
        if label != 'end':
            counts[t][label] += 1
        special = n==1 and bool(re.search('technical|flagrant|clear path|transition take|away from play|inbound',desc+' '+kind))
        offense = (away if t==home else home) if label.endswith('drb') else t
        pid = None
        and_one = n==1 and '1 of 1' in desc and made==(when,t) and not special
        if label=='end':
            offense = owner
            pid = group if owner else None
            owner = made = None
        elif special:
            offense = None
        else:
            if not and_one and owner!=offense:
                group += 1
            owner = offense
            pid = group
            made = (when,t) if label in ('2m','3m') else None
            if made or label.endswith('drb') or label=='to' or (label=='1m' and re.search(r'(1 of 1|2 of 2|3 of 3)',desc)):
                owner = None
        rows.append(dict(event_id=e['id'],sequence=i,period=q,seconds_left=sec,
                         team_id=t,offense_id=offense,pre_event_margin=margin if offense==home else -margin if offense else None,
                         type=label,points=points,poss_proxy=pid,special_ft=special,and_one=and_one,
                         naive=naive))
    checks = Counter()
    for side in d['boxscore']['teams']:
        t = side['team']['id']
        v = {x['name']:x['displayValue'] for x in side['statistics']}
        (fg,fga),(three,ta),(ft,fta) = [map(int,v[k].split('-')) for k in
            ('fieldGoalsMade-fieldGoalsAttempted','threePointFieldGoalsMade-threePointFieldGoalsAttempted','freeThrowsMade-freeThrowsAttempted')]
        expected = [fg-three,fga-ta-fg+three,three,ta-three,ft,fta-ft,int(v['offensiveRebounds']),int(v['defensiveRebounds']),int(v['totalTurnovers'])]
        for k,target in zip(FIELDS,expected):
            checks[k] += int(counts[t][k]!=target)
        checks['score'] += int(sum(n*counts[t][str(n)+'m'] for n in (1,2,3))!=scores[t] or last[t]!=scores[t])
    for row in rows:
        row.update(garbage_flag=row['naive'] and not restored,
                   restored=restored,clock_ok=clock_ok,score_path_ok=score_ok,box_ok=not any(checks.values()))
    return rows,checks,triggered


def main():
    paths = sorted(p for prefix in ('basketball','rotation') for p in ROOT.glob(prefix+'_espn_*.json'))
    games = {}
    with ThreadPoolExecutor(10) as pool:
        for result in pool.map(read,paths):
            if result:
                gid,y,digest,d = result
                if gid not in games or d:
                    games[gid] = y,digest,d
    print('coverage',Counter((y,bool(d)) for y,_,d in games.values()),flush=True)
    rows = []
    mismatches = Counter()
    crossings = 0
    for gid,(y,digest,d) in sorted(games.items()):
        if not d:
            continue
        data,issues,hit = audit(d)
        mismatches.update(issues)
        crossings += hit
        for row in data:
            row.update(game_id=gid,season=y,sha256=digest)
        rows.extend(data)
    a = pd.DataFrame(rows)
    for k in ('poss_proxy','pre_event_margin'):
        a[k] = a[k].astype('Int32')
    assert not a.duplicated(['game_id','sequence']).any()
    assert not (a.garbage_flag & (~a.naive | a.restored | (a.period!=4))).any()
    Path('data').mkdir(exist_ok=True)
    a.to_parquet('data/events.parquet',index=False,compression='zstd')
    print(mismatches,crossings,a.type.value_counts(),flush=True)
    report(a,games,mismatches,crossings)


def report(a,games,mismatches,crossings):
    b = a.drop_duplicates('game_id')
    ok = a.clock_ok & a.score_path_ok & a.box_ok
    clean = a.loc[ok].groupby('game_id').agg({'poss_proxy':'max','restored':'first','naive':'max','garbage_flag':'max'})
    assert not (clean.restored & clean.garbage_flag).any()
    game_counts = Counter(y for y,_,_ in games.values())
    out = ['# Retrospective ESPN event audit','',
           'Local diagnostics only. No forecast cutoff, model fitting, seed, tuning or future-use eligibility. Season is starting year. Completed type 2 games only, excluding Cup finals by UTC date. Prefer rotation files with plays when both caches cover an ID.','',
           '| Season | Cached games | With plays | Pass all checks |','|---|---:|---:|---:|']
    for y in range(2023,2026):
        out.append(f'| {y} | {game_counts[y]} | {(b.season==y).sum()} | {a.loc[ok & (a.season==y),"game_id"].nunique()} |')
    out.extend(['','## Reconciliation','',
        f'Across {2*len(b)} team games, mismatches against team totals are listed below. Score compares both reconstructed points and the final play scoreboard with the header. Individual rebounds exclude team rebounds. Turnovers include team turnovers.','',
        '| Field | Team games differing |','|---|---:|'])
    out.extend(f'| {k} | {v} |' for k,v in mismatches.items())
    out.extend(['',f'{(~b.clock_ok).sum()} games have clock reversals, {(~b.score_path_ok).sum()} have scoring differences along the play path and {(~b.box_ok).sum()} have at least one box or final discrepancy. Failures can overlap. All remain flagged in the export.','',
        '## Q4 sensitivity','',
        f'Across all games with plays, {crossings} reached the moving boundary and {b.restored.sum()} later fell below it. At each Q4 play check the pre-event margin against ceil(10 + seconds left / 48). A triggering basket affects subsequent events. Also check every post-event score for a crossing or recovery. Naive drops the tail after the first crossing. Restoration cancels every exclusion in that game, even if the lead grows again. Overtime stays in. These retrospective flags depend on later outcomes.','',
        f'Among {len(clean)} games passing every check, {clean.naive.sum()} have events in the naive tail, {clean.restored.sum()} are restored and {clean.garbage_flag.sum()} still have exclusions. These games average {clean.poss_proxy.mean():.2f} approximate possession groups for both teams combined, including overtime.','',
        'Counts below use only games passing all checks. The threshold changes the mix of retained events. No predictive ranking follows.','',
        '| Retained | 2M | 2 misses | 3M | 3 misses | FTM | FT misses | ORB | DRB | TO | eFG% | FTA/FGA |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for name,keep in [('All',ok),('Naive',ok & ~a.naive),('Restored',ok & ~a.garbage_flag)]:
        counts = Counter(a.loc[keep,'type'])
        fga = sum(counts[k] for k in FIELDS[:4])
        out.append('| '+name+' | '+' | '.join(str(counts[k]) for k in FIELDS)+f' | {100*(counts["2m"]+1.5*counts["3m"])/fga:.3f} | {(counts["1m"]+counts["1x"])/fga:.4f} |')
    inputs = hashlib.sha256(''.join(sorted(b.sha256)).encode()).hexdigest()
    out.extend(['','## Scope and reproduction','',
        'Each row is a selected event, keyed by game_id and source sequence. Shot codes use point value and m for makes or x for misses. Team rebounds are separate because dead balls can occur between free throws. Defensive rebounds identify the preceding offense. Margins are relative to that offense.','',
        'poss_proxy is an approximate within-game grouping for inspection. It joins offensive rebounds and same-clock and-ones, resets on team changes, makes, turnovers, defensive rebounds and period boundaries, and leaves flagged special free throws unassigned. Unmarked retained balls, jump balls, dead-ball rebounds, score corrections and trips without shots or turnovers can cause errors. Do not use these groups as validated possession denominators. Smooth weighting, lineup validation and independent source reconciliation remain open.','',
        f'Run `/opt/anaconda3/bin/python events.py` from the project root. Python {platform.python_version()}, pandas {pd.__version__}, PyArrow {pyarrow.__version__}. Each selected raw file has a SHA-256 in the export. SHA-256 of their sorted concatenated hex digests is `{inputs}`.'])
    Path('events.md').write_text('\n'.join(out)+'\n')


if __name__=='__main__':
    main()
