// Locked minutes are a user-specified sensitivity. Default weights mirror model.rotation.
function rotation(ps, lock=null){
  if(ps.length<5 || new Set(ps.map(p=>p.id)).size!==ps.length)throw Error('Invalid rotation');
  const result=ps.map(p=>({...p,mp:lock?.id===p.id?lock.mp:null}));
  let free=result.filter(p=>p.mp===null), budget=240;
  if(free.length<ps.length){
    if(!Number.isFinite(lock.mp)||lock.mp<0||lock.mp>48)throw Error('Invalid minutes');
    budget-=lock.mp;
  }
  if(free.length*48<budget)throw Error('Not enough available minutes');
  while(free.length){
    const total=free.reduce((s,p)=>s+Math.max(.1,p.mpg),0);
    const proposed=p=>Math.max(.1,p.mpg)*budget/total;
    const capped=free.filter(p=>proposed(p)>48);
    if(!capped.length){free.forEach(p=>p.mp=proposed(p));break}
    capped.forEach(p=>p.mp=48);
    budget-=48*capped.length;
    free=free.filter(p=>p.mp===null);
  }
  return result;
}
// Give the incoming player a specified role without changing his old team.
// Start with the active post-trade teammates playing all 240 minutes. Use
// the chosen group first, then take any shortfall proportionally elsewhere.
function roleRotation(ps,lock){
  if(!lock.first)return rotation(ps,lock.mp==null?null:lock);
  const base=rotation(ps);
  const incoming=base.find(p=>p.id===lock.id);
  if(!incoming)return base;
  const mp=lock.mp??incoming.mp;
  if(!Number.isFinite(mp)||mp<0||mp>48)throw Error('Invalid minutes');
  if(ps.length===5)return rotation(ps,{id:lock.id,mp});
  const rest=rotation(ps.filter(p=>p.id!==lock.id)).sort((a,b)=>b.mp-a.mp||a.id-b.id);
  const preferred=rest.filter((p,i)=>lock.first==='bench'?i>=5:
    lock.first==='guards'?p.pos.includes('G'):p.id===Number(lock.first)||p.id===Number(lock.second));
  let take=mp;
  for(const group of [preferred,rest.filter(p=>!preferred.includes(p))]){
    const available=group.reduce((s,p)=>s+p.mp,0);
    if(!available||!take)continue;
    const used=Math.min(take,available);
    for(const p of group)p.mp*=1-used/available;
    take-=used;
  }
  incoming.mp=mp;
  return [...rest,incoming];
}
function points(ps){return ps.reduce((s,p)=>s+p.mp*p.impact/48,0)}
function rate(code,ps,lock=null){
  const club=DATA.teams[code], players=lock?roleRotation(ps,lock):rotation(ps);
  const entrant=lock&&players.find(p=>p.id===lock.id);
  if(entrant&&lock.shift){
    if(!Number.isFinite(lock.shift))throw Error('Invalid impact adjustment');
    entrant.shift=lock.shift;
    entrant.impact+=lock.shift;
  }
  return {players,net:club.net+points(players)-points(rotation(club.players))};
}
function interval(before,after) {
  const diffs=new Float64Array(200);
  let offset=0;
  for(const [team,dir] of [[before,-1],[after,1]])for(const p of team.players){
    const arr=DATA.draws[p.id];
    offset+=dir*p.mp*(p.shift||0)/48;
    for(let i=0;i<200;i++)diffs[i]+=dir*p.mp*arr[i]/4800;
  }
  diffs.sort();
  return [diffs[20]+offset,diffs[179]+offset];
}

// Recreate the deadline blend with a new, league-centered rotation component.
// The source snapshot and frozen evaluations are immutable.
function adjustDeadline(source,evidence,additions){
 const removed=new Set(evidence.map(row=>row.pid));
 const transfers=evidence.filter(r=>r.dst).map(r=>[r.dst,source.teams[r.team].players.find(p=>p.id===r.pid)]);
 const draws={...source.draws};
 for(const row of additions){
   transfers.push([row.team,row.player]);
   draws[row.pid]=row.draws;
 }
 const teams={};
 let sum=0;
 for(const [code,club] of Object.entries(source.teams)){
   const players=club.players.filter(p=>!removed.has(p.id));
   for(const [dst,p] of transfers)if(dst===code)players.push(p);
   players.sort((a,b)=>b.mpg-a.mpg);
   const diff=points(rotation(players))-points(rotation(club.players));
   sum+=diff;
   teams[code]={players,net:club.net+0.35*diff};
 }
 for(const club of Object.values(teams))club.net-=0.35*sum/Object.keys(teams).length;
 return {...source,teams,draws};
}

function components(keep,deal){
 const before=new Map(keep.players.map(p=>[p.id,p]));
 const after=new Map(deal.players.map(p=>[p.id,p]));
 const parts={incoming:0,outgoing:0,retained:0};
 for(const p of before.values()){
   if(!after.has(p.id))parts.outgoing-=p.impact*p.mp/48;
   else parts.retained+=p.impact*(after.get(p.id).mp-p.mp)/48;
 }
 for(const p of after.values())if(!before.has(p.id))parts.incoming+=p.impact*p.mp/48;
 return parts;
}

// Both teams must clear their own user-defined change in net rating.
// A shared weekly refit is one sensitivity scenario, not one simulated future.
function allSwaps(code,player,workload,size=1){
 if(size!==1&&size!==2)throw Error('Choose one or two return players');
 const source=DATA.teams[code];
 const remaining=source.players.filter(q=>q.id!==player.id);
 if(remaining.length!==source.players.length-1)throw Error('Unknown source player');
 const a0=rate(code,source.players);
 const swaps=[];
 for(const [team,buyer] of Object.entries(DATA.teams)){
   if(team===code)continue;
   const b0=rate(team,buyer.players);
   function offer(players){
    const a=rate(code,[...remaining,...players]);
    const b=rate(team,[...buyer.players.filter(q=>!players.includes(q)),player],workload);
    swaps.push({team,players,home:a.net-a0.net,away:b.net-b0.net,
      known:player.minutes>0&&players.every(q=>q.minutes>0),
      homeRange:interval(a0,a),awayRange:interval(b0,b)});
   }
   const pool=[...buyer.players].sort((a,b)=>a.id-b.id);
   for(let i=0;i<pool.length;i++){
    if(size===1)offer([pool[i]]);
    else for(let j=i+1;j<pool.length;j++)offer([pool[i],pool[j]]);
   }
 }
 return swaps.sort((a,b)=>b.home-a.home||b.away-a.away||a.players[0].id-b.players[0].id||
   (size===2?a.players[1].id-b.players[1].id:0));
}
function qualify(swaps,homeMin,awayMin,stress=false){
 return swaps.filter(s=>s.known && s.home>=homeMin && s.away>=awayMin &&
   (!stress||(s.homeRange[0]>=homeMin&&s.awayRange[0]>=awayMin)));
}

function exchangeCost(charges,sent,received){
 function sum(ids){
   let total=0;
   for(const id of ids){
     const amount=charges[id]?.usd;
     if(!Number.isSafeInteger(amount)||amount<0)return null;
     total+=amount;
   }
   return total;
 }
 const a=sum(sent),b=sum(received);
 return {sent:a,received:b,delta:a===null||b===null?null:b-a};
}

function expandOpening(source,change){
 const draws={...source.draws},teams={};
 for(const [code,club] of Object.entries(source.teams)){
   teams[code]={net:change.net[code],players:club.players.slice()};
 }
 for(const {player,team,draws:values} of change.additions){
   teams[team].players.push(player);
   draws[player.id]=values;
 }
 for(const t of Object.values(teams))t.players.sort((a,b)=>b.mpg-a.mpg);
 return {...source,teams,draws};
}

// The buyer's change is the opposite of the seller's before adjustments.
function withinBudget(delta,seller,buyer){
 if(seller==='any'&&buyer==='any')return true;
 return Number.isFinite(delta)&&(seller==='any'||delta<=+seller)&&(buyer==='any'||-delta<=+buyer);
}

// Compare specifications at identical minutes. All players change basis together.
function compareFits(keep,deal,id,alternatives){
 const player=deal.players.find(p=>p.id===id);
 const fits=[['Original fit',null],...Object.entries(alternatives)];
 return fits.map(([name,values])=>{
   const coefficient=p=>values?values[p.id]:p.impact-(p.shift||0);
   const total=side=>side.players.reduce((sum,p)=>sum+p.mp*coefficient(p)/48,0);
   const impact=coefficient(player);
   const delta=total(deal)-total(keep);
   const needed=player.mp>0?impact-48*delta/player.mp:null;
   return {name,impact,needed,delta};
 });
}
