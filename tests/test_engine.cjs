// Run against the final embedded snapshot. Numeric parity with Python at full precision.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync('TradeLab.html','utf8');
const archive=JSON.parse(html.split('const ARCHIVE=')[1].split(';\nlet DATA=')[0]);
const engine=fs.readFileSync('engine.js','utf8');
assert(html.includes(engine));
const ctx=vm.createContext({});
vm.runInContext(engine,ctx);
const {rate,rotation,interval}=ctx;
const near=(x,y,tol=1e-8)=>assert(Math.abs(x-y)<tol, x+' vs '+y);
let cases=0;
for(const [key,snap] of Object.entries(archive.snapshots)){
 ctx.DATA=snap;
 const teams=Object.keys(snap.teams);
 assert.equal(teams.length,30);
 for(const [c,club] of Object.entries(snap.teams)){
  const keep=rate(c,club.players);
  near(keep.net,club.net);
  near(keep.players.reduce((a,b)=>a+b.mp,0),240);
  for(const v of interval(keep,keep))near(v,0);
  const p=club.players[0];
  for(const lock of [0,8,24,40,48]){
   const out=rate(c,club.players,{id:p.id,mp:lock});
   near(out.players[0].mp,lock);
   near(out.players.reduce((a,b)=>a+b.mp,0),240);
   assert(out.players.every(q=>q.mp<=48.000001&&q.mp>=0));
  }
  assert.throws(()=>rotation(club.players.slice(0,4)));
  assert.throws(()=>rotation([...club.players,p]));
  assert.throws(()=>rotation(club.players.slice(0,5),{id:p.id,mp:30}));
  if(key==='deadline')continue;
  for(const other of teams.filter(k=>k!==c)){
   const latter=snap.teams[other].players;
   const q=latter[0];
   const changed=rate(c,[...club.players.slice(1),q]);
   const reverse=rate(c,[...changed.players.filter(x=>x.id!==q.id),p]);
   near(reverse.net,keep.net);cases++;
  }
 }
}
ctx.DATA=archive.snapshots.deadline;
const snapshot=ctx.DATA.teams;
for(const d of archive.packages){
 for(const row of d.teams){
  const roster=snapshot[row.team].players.filter(p=>!d.players.some(x=>x.pid===p.id));
  for(const x of d.players.filter(q=>q.dst===row.team)){
   roster.push(snapshot[x.src].players.find(p=>p.id===x.pid));
  }
  near(rate(row.team,roster).net,row.after);
 }
}
const lines=fs.readFileSync('results/destinations.csv','utf8').trim().split('\n').slice(1);
let scored=0;
for(const line of lines){
 const columns=line.split(','), c=columns[0],id=+columns[1];
 const [loss,k,gain,minutes]=columns.slice(-4);
 const ps=snapshot[c].players,p=ps.find(q=>q.id===id);
 const after=rate(k,[...snapshot[k].players,p]);
 near(after.net-snapshot[k].net,+gain);
 near(after.players.at(-1).mp,+minutes);
 near(snapshot[c].net-rate(c,ps.filter(q=>q!==p)).net,+loss);
 scored++;
}
assert.equal(scored,547*29);
console.log('PASS',cases,'round trips,',scored,'destination comparisons,',archive.packages.length,'deals');

const frozen=JSON.stringify(archive.snapshots.deadline);
const ref=JSON.parse(fs.readFileSync('results/adjusted.json','utf8'));
const adjusted=ctx.DATA=ctx.adjustDeadline(archive.snapshots.deadline,archive.departures,archive.additions);
const ids=new Set();
const moves=archive.packages.flatMap(d=>d.players);
let checked=0;
for(const [c,t] of Object.entries(adjusted.teams)){
 const expected=ref.teams[c],keep=rate(c,t.players);
 near(keep.net,expected.net);
 assert.deepEqual(Array.from(t.players,p=>p.id).sort((a,b)=>a-b),expected.ids);
 for(const p of t.players){
  assert(!ids.has(p.id));ids.add(p.id);
  assert.equal(adjusted.draws[p.id].length,200);
 }
 for(const d of [...archive.packages,{id:'full',players:moves}]){
  const active=t.players.filter(p=>!d.players.some(x=>x.pid===p.id));
  for(const m of d.players.filter(m=>m.dst===c)){
   active.push(adjusted.teams[m.src].players.find(p=>p.id===m.pid));
  }
  const next=rate(c,active),change=next.net-keep.net;
  near(change,d.id==='full'?expected.delta:ref.cases[d.id]?.[c]??0);
  const parts=ctx.components(keep,next);
  near(parts.incoming+parts.outgoing+parts.retained,change);
  const arriving=next.players.filter(p=>!expected.ids.includes(p.id));
  const m=arriving.reduce((s,p)=>s+p.mp,0);
  if(m>0){
   const needed=-(parts.outgoing+parts.retained)*48/m;
   near(ctx.points(next.players.map(p=>arriving.includes(p)?{...p,impact:needed}:p)),ctx.points(keep.players));
  }
  checked++;
 }
}
assert.equal(ids.size,525);
for(const [c,id,mp] of [['NY',3062679,null],['CLE',4065733,32]]){
 const source=adjusted.teams[c].players,p=source.find(p=>p.id===id);
 const lock=mp?{id,mp}:null;
 const swaps=ctx.allSwaps(c,p,lock);
 assert.equal(swaps.length,ids.size-source.length);
 assert.equal(new Set(swaps.map(s=>s.team)).size,29);
 const ok=ctx.qualify(swaps,-2,-2),robust=ctx.qualify(swaps,-2,-2,true);
 assert(robust.length>0&&ok.length>robust.length);
 for(const s of swaps){
  const buyer=adjusted.teams[s.team].players;
  const after=rate(s.team,[...buyer.filter(q=>q.id!==s.players[0].id),p],lock);
  if(mp)near(after.players.at(-1).mp,mp);
  near(s.away,after.net-adjusted.teams[s.team].net);
  near(s.home,rate(c,[...source.filter(q=>q.id!==id),s.players[0]]).net-adjusted.teams[c].net);
  const eligible=s.players[0].minutes>0&&s.away>=-2&&s.home>=-2;
  assert.equal(ok.includes(s),eligible);
  assert.equal(robust.includes(s),eligible&&s.homeRange[0]>=-2&&s.awayRange[0]>=-2);
  for(const r of [s.homeRange,s.awayRange])assert(r[0]<=r[1]);
 }
 console.log(p.name,'at zero minimum',ctx.qualify(swaps,0,0).length,ctx.qualify(swaps,0,0,true).length,'strict');
}
assert.equal(JSON.stringify(archive.snapshots.deadline),frozen);
console.log('PASS',ids.size,'unique players,',checked,'adjusted team comparisons, thresholds and ranges');

const examples=JSON.parse(fs.readFileSync('results/returns.json','utf8'));
let returnChecks=0;
for(const r of examples.records){
 const club=adjusted.teams[r.source],p=club.players.find(q=>q.id===r.pid);
 const lock=r.mp?{id:r.pid,mp:r.mp}:null;
 const keep=rate(r.source,club.players),removed=rate(r.source,club.players.filter(q=>q.id!==r.pid));
 const checkTriple=(arr,d,range)=>{near(arr[0],d);near(arr[1],range[0]);near(arr[2],range[1])};
 checkTriple(r.retention,keep.net-removed.net,interval(removed,keep));
 for(const [c,triple] of Object.entries(r.destinations)){
  const ids=adjusted.teams[c].players;
  const before=rate(c,ids),after=rate(c,[...ids,p],lock);
  checkTriple(triple,after.net-before.net,interval(before,after));
 }
 const swaps=ctx.allSwaps(r.source,p,lock).filter(s=>s.known);
 assert.equal(swaps.length,Object.keys(r.swaps).length);
 for(const s of swaps){
  const row=r.swaps[s.players[0].id];
  assert.equal(s.team,row.team);
  checkTriple(row.home,s.home,s.homeRange);
  checkTriple(row.away,s.away,s.awayRange);
  returnChecks++;
 }
 for(const strict of [false,true]){
  const hits=ctx.qualify(swaps,0,0,strict);
  assert.deepEqual(Array.from(hits,s=>s.players[0].id).sort(),(strict?r.strict:r.passing).sort());
 }
}
console.log('PASS',returnChecks,'independent two-team comparisons and',examples.records.length*29,'additions with refit ranges');

const limit={known:true,home:.5,away:-.25,homeRange:[.5,1],awayRange:[-.25,1]};
const qualifies=(patch,strict=true)=>ctx.qualify([{...limit,...patch}],.5,-.25,strict).length===1;
assert(qualifies({}));
assert(qualifies({home:.50001,away:-.24999}));
for(const patch of [{known:false},{home:.49999},{away:-.25001}]){
 assert(!qualifies(patch,false));assert(!qualifies(patch));
}
for(const patch of [{homeRange:[.49999,1]},{awayRange:[-.25001,1]}]){
 assert(qualifies(patch,false));assert(!qualifies(patch));
}
console.log('PASS unequal minimums, exact endpoints and missing history');

const pairs=JSON.parse(fs.readFileSync('results/pairs.json','utf8'));
let checkedPairs=0;
for(const r of pairs.records){
 const p=adjusted.teams[r.source].players.find(q=>q.id===r.pid);
 const offers=ctx.allSwaps(r.source,p,r.mp?{id:r.pid,mp:r.mp}:null,2);
 assert.equal(offers.length,r.total);
 const eligible=offers.filter(s=>s.known);
 assert.equal(eligible.length,r.eligible);
 const pass=ctx.qualify(offers,0,0);
 assert.equal(pass.length,r.passing);
 assert.equal(ctx.qualify(offers,0,0,true).length,r.strict);
 const index=new Map();
 for(const s of eligible){
  const [a,b]=s.players;
  assert(a.id<b.id&&s.team!==r.source);
  assert(s.players.every(q=>adjusted.teams[s.team].players.includes(q)&&q.minutes>0));
  index.set(a.id+'-'+b.id,s);
 }
 assert.equal(index.size,r.eligible);
 for(const entry of [...r.samples,...r.top]){
  const s=index.get(entry.ids.join('-'));
  assert.equal(s.team,entry.team);
  for(const key of ['home','away']){
   near(s[key],entry[key][0]);
   near(s[key+'Range'][0],entry[key][1]);near(s[key+'Range'][1],entry[key][2]);
  }
 }
 r.top.forEach((entry,i)=>assert.equal(index.get(entry.ids.join('-')),pass[i]));
 checkedPairs+=eligible.length;
}
assert.throws(()=>ctx.allSwaps('NY',adjusted.teams.NY.players[0],null,3));
console.log('PASS',checkedPairs,'eligible pairs, 261 sampled returns, qualifying counts and top rankings');

const costs=(out,inc)=>ctx.exchangeCost(archive.charges,out,inc);
assert.equal(Object.keys(archive.charges).length,86);
assert.equal(costs([3062679],[4066648]).delta,2780741);
assert.equal(costs([6589],[3213,3995]).delta,24540278);
assert.equal(costs([6589],[3213,-1]).delta,null);
assert.equal(costs([],[]).delta,0);
let totalUSD=0;
for(const d of archive.packages){
 let net=0;
 for(const {team} of d.teams){
  const list=field=>d.players.filter(p=>p[field]===team).map(p=>p.pid);
  const {sent,delta}=costs(list('src'),list('dst'));
  assert(Number.isSafeInteger(delta));
  net+=delta;totalUSD+=sent;
  if(team==='NY'&&d.id==='bogdanovic')assert.equal(delta,3354006);
  if(team==='DAL'&&d.id==='gafford')assert.equal(delta,355980);
 }
 assert.equal(net,0);
}
assert.equal(totalUSD,365051637);
console.log('PASS annual charge accounting, missing values and all recorded transfers');

const expectedOpen=JSON.parse(fs.readFileSync('results/opening_sensitivity.json','utf8'));
for(const year of ['2023','2024']){
 const orig=archive.snapshots[year],before=JSON.stringify(orig);
 const expanded=ctx.DATA=ctx.expandOpening(orig,archive.openings[year]);
 const clubs=Object.values(expanded.teams);
 const mean=clubs.reduce((s,c)=>s+ctx.points(rotation(c.players)),0)/30;
 const added=clubs.flatMap(t=>t.players.filter(p=>p.candidate));
 assert.equal(added.length,year==='2023'?44:49);
 assert(!added.some(p=>p.id===3136485&&year==='2023'));
 assert.equal(new Set(clubs.flatMap(t=>t.players.map(p=>p.id))).size,Object.keys(expanded.draws).length);
 for(const [code,t] of Object.entries(expanded.teams)){
  near(ctx.points(rotation(t.players))-mean,expectedOpen.changes[year].net[code]);
  near(t.net,expectedOpen.changes[year].net[code]);
  const team=rate(code,t.players);
  interval(team,team).forEach(v=>near(v,0));
 }
 assert.equal(JSON.stringify(orig),before);
}
console.log('PASS independent opening calculations for 60 team-seasons and 93 restored candidates');
for(const [change,a,b,pass] of [
 [null,'any','any',true],[null,'any','0',false],[undefined,'1000000','any',false],
 [0,'0','0',true],[1,'0','any',false],[-1,'any','0',false],
 [1000000,'1000000','0',true],[-1000001,'0','1000000',false],
 [24540278,'25000000','0',true],[24540278,'10000000','0',false]
])assert.equal(ctx.withinBudget(change,a,b),pass);
console.log('PASS two-sided cost limits, exact dollar boundaries and unknown amounts');

// Reproduce the February NY examples with player values held fixed.
{
 const data=ctx.DATA=ctx.adjustDeadline(archive.snapshots.deadline,archive.departures,archive.additions);
 const fits=archive.checks.fits,ny=data.teams.NY.players,keep=rate('NY',ny);
 const add=id=>[...ny,data.teams.DET.players.find(p=>p.id===id)];
 const id=4432166,ps=add(id),first='4066668',second='6588';
 const left=keep.players.filter(p=>[+first,+second].includes(p.id));
 const remaining=keep.players.filter(p=>![+first,+second].includes(p.id));
 const room=left.reduce((s,p)=>s+p.mp,0);
 const paired={id,first,second,mp:null};
 const normal=rate('NY',ps),changed=rate('NY',ps,paired);
 const player=changed.players.find(p=>p.id===id);
 near(player.mp,20.779383922620575);
 const unassigned=player.mp-room;
 const expected=player.mp*player.impact/48-ctx.points(left)-ctx.points(remaining)*unassigned/(240-room);
 near(changed.net-keep.net,expected);
 near(expected,.3127,.0001);
 for(const [pid,target] of [[id,[-1.238,-1.461,-1.090,.1415]],[6429,[.547,-.012,.311,1.303]]]){
   const rows=ctx.compareFits(keep,rate('NY',add(pid)),pid,fits);
   assert.equal(rows.length,4);
   rows.forEach((r,i)=>near(r.delta,target[i],.0006));
 }
 const before=JSON.stringify(ps);
 const edits=[0,8,18,room,24,48];
 for(const mp of edits)for(const how of ['','bench','guards',first]){
   const settings={...paired,mp,first:how};
   const trial=rate('NY',ps,settings);
   near(trial.players.reduce((s,p)=>s+p.mp,0),240);
   assert(trial.players.every(p=>p.mp>=0&&p.mp<=48));
   near(trial.players.find(p=>p.id===id).mp,mp);
   const shifted=rate('NY',ps,{...settings,shift:3});
   const bump=mp*3/48;
   near(shifted.net-trial.net,bump);
   const bounds=interval(keep,trial);
   interval(keep,shifted).forEach((n,i)=>near(n-bounds[i],bump));
   const c=ctx.components(keep,shifted);
   near(c.incoming+c.outgoing+c.retained,shifted.net-keep.net);
   const rows=ctx.compareFits(keep,shifted,id,fits);
   near(rows[0].delta,trial.net-keep.net);
   if(!mp)assert(rows.every(r=>r.needed===null));
   else for(const r of rows)near((r.impact-r.needed)*mp/48,r.delta);
 }
 assert.equal(JSON.stringify(ps),before);
 assert.throws(()=>rate('NY',ps,{...paired,mp:49}));
 assert.throws(()=>rate('NY',ps.slice(-5),{...paired,mp:47}));
 near(rate('NY',ps.slice(-5),paired).players.at(-1).mp,48);
 near(rate('NY',ny,paired).net,keep.net);
 console.log('PASS NY case study, model checks, role minutes, thresholds, paired shifts and snapshots');
}
