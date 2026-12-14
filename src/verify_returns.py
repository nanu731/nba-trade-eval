"""Independent checks of the February example searches. Pure Python, no outcomes."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import platform

def read_csv(path):
    with open(path,encoding='utf8',newline='') as stream:
        return list(csv.DictReader(stream))

def check():
    inputs=['results/rosters.csv','results/sensitivity.csv','data/roster_evidence.csv',
            'results/adjusted.json','verify_returns.py']
    players={int(p['id']):p for p in read_csv(inputs[0])}
    draws={int(r['id']):[int(round(float(r[str(i)])*100)) for i in range(200)]
           for r in read_csv(inputs[1])}
    for row in read_csv(inputs[2]):
        pid=int(row['pid'])
        assert players[pid]['team']==row['team']
        if row['dst']:
            players[pid]['team']=row['dst']
        else:
            del players[pid]
    for row in json.loads(Path(inputs[3]).read_text())['additions']:
        players[row['pid']]=dict(row['player'],team=row['team'])
        draws[row['pid']]=row['draws']
    assert len(players)==525
    clubs={p['team'] for p in players.values()}
    assert len(clubs)==30
    squads={c:sorted(i for i,p in players.items() if p['team']==c) for c in sorted(clubs)}

    # Closed-form normalization for these rosters. Fail if a cap would bind.
    def projection(ids,fixed=None):
        weights={i:max(.1,float(players[i]['mpg'])) for i in ids if i!=fixed}
        factor=(240 if fixed is None else 208)/sum(weights.values())
        minutes={i:w*factor for i,w in weights.items()}
        if fixed is not None:
            assert fixed in ids
            minutes[fixed]=32
        assert max(minutes.values())<=48 and abs(sum(minutes.values())-240)<1e-8
        return [sum(m*float(players[i]['impact']) for i,m in minutes.items())/48]+[
            sum(m*draws[i][r] for i,m in minutes.items())/4800 for r in range(200)]

    keep={c:projection(s) for c,s in squads.items()}
    def delta(c,ids,fixed=None):
        d=[v-k for v,k in zip(projection(ids,fixed),keep[c])]
        ranks=sorted(d[1:])
        return [d[0],ranks[20],ranks[179]]

    records=[]
    for pid,lock in [(3062679,None),(6589,None),(4065733,None),(4065733,4065733)]:
        source=players[pid]['team']
        remaining=[i for i in squads[source] if i!=pid]
        retained=delta(source,remaining)
        retention=[-retained[0],-retained[2],-retained[1]]
        destinations={}
        swaps={}
        for c,ids in squads.items():
            if c==source: continue
            destinations[c]=delta(c,ids+[pid],lock)
            for q in ids:
                if not float(players[q]['minutes']): continue
                a=delta(source,remaining+[q])
                b=delta(c,[i for i in ids if i!=q]+[pid],lock)
                swaps[q]=dict(name=players[q]['name'],team=c,home=a,away=b)
        passing=[q for q,v in swaps.items() if min(v['home'][0],v['away'][0])>=0]
        strict=[q for q in passing if min(swaps[q]['home'][1],swaps[q]['away'][1])>=0]
        best=max(destinations,key=lambda c:destinations[c][0])
        print(players[pid]['name'],32 if lock else 'auto',retention,best,destinations[best],
              len(swaps),len(passing),len(strict),[swaps[q]['name'] for q in passing][:6])
        records.append(dict(pid=pid,mp=32 if lock else None,source=source,retention=retention,
                            destinations=destinations,swaps=swaps,passing=passing,strict=strict))
    out=dict(cutoff='2024-02-07 ET exclusive',refit_seed=20240207,python=platform.python_version(),
             inputs={p:sha256(Path(p).read_bytes()).hexdigest() for p in inputs},records=records)
    Path('results/returns.json').write_text(json.dumps(out,allow_nan=False)+'\n')

if __name__=='__main__':
    check()
