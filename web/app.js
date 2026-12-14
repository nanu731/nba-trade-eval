const $=id=>document.getElementById(id), esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const clubs={
ATL:['Atlanta Hawks','ba2938'],BOS:['Boston Celtics','007452'],BKN:['Brooklyn Nets','424a58'],CHA:['Charlotte Hornets','006b78'],CHI:['Chicago Bulls','bc1e42'],CLE:['Cleveland Cavaliers','872344'],DAL:['Dallas Mavericks','0864a0'],DEN:['Denver Nuggets','225196'],DET:['Detroit Pistons','c32442'],GS:['Golden State Warriors','1953a6'],HOU:['Houston Rockets','c8204a'],IND:['Indiana Pacers','174574'],LAC:['LA Clippers','b72b3e'],LAL:['Los Angeles Lakers','623992'],MEM:['Memphis Grizzlies','4c639c'],MIA:['Miami Heat','a41a44'],MIL:['Milwaukee Bucks','1c663b'],MIN:['Minnesota Timberwolves','285386'],NO:['New Orleans Pelicans','264672'],NY:['New York Knicks','1261bf'],OKC:['Oklahoma City Thunder','006eab'],ORL:['Orlando Magic','0872ab'],PHI:['Philadelphia 76ers','1164b6'],PHX:['Phoenix Suns','553592'],POR:['Portland Trail Blazers','bc3241'],SAC:['Sacramento Kings','674099'],SA:['San Antonio Spurs','535e70'],TOR:['Toronto Raptors','bb213f'],UTAH:['Utah Jazz','385069'],WSH:['Washington Wizards','ad2342']};
for(const [k,v] of Object.entries({GSW:'GS',NYK:'NY',NOP:'NO',SAS:'SA',UTA:'UTAH',WAS:'WSH',BRK:'BKN',PHO:'PHX'})) clubs[k]=clubs[v];
const title=c=>clubs[c]?.[0]||esc(c), badge=c=>`<span class="badge">${esc(c)}</span>`;
const codes=Object.keys(DATA.teams).sort((a,b)=>title(a).localeCompare(title(b)));
const signed=(n,d=2)=>!Number.isFinite(n)?'—':Math.abs(n)<.5*10**(-d)?(0).toFixed(d):(n>0?'+':'−')+Math.abs(n).toFixed(d);
const tone=(n,d=2)=>!Number.isFinite(n)||Math.abs(n)<.5*10**(-d)?'':n>0?'up':'down';
let pair=['NY','DET'], lock=null, trades=[new Set(),new Set()], absent=new Set(), minutes=false;
const court=`<svg class="court" viewBox="0 0 200 195" fill="none" stroke="white" stroke-width="1.6" aria-hidden="true"><path d="M4 1h192v190H4zM14 1v57a92 92 0 0 0 172 0V1M68 1v77h64V1M88 17h24M79 191a21 21 0 0 1 42 0"/><circle cx="100" cy="78" r="23"/><circle cx="100" cy="24" r="6"/><path d="M84 24a16 16 0 0 0 32 0"/></svg>`;
// Examples select players only. They use the same estimates and rules as any other deal.
const presets=[...DATA.cases,...[[4432166,'Cade Cunningham'],[6429,'Alec Burks']].map(
 ([id,name])=>({title:'What if · '+name+' to NY',a:'NY',b:'DET',receive:[id],example:true}))];
$('preset').innerHTML='<option value="-1">Custom deal</option>'+presets.map((x,i)=>`<option value="${i}">${esc(x.title)}</option>`).join('');
function project(c,ps,role=lock){
 const active=ps.filter(p=>!absent.has(p.id)).map(p=>({...p}));
 if(active.length<5)return null;
 if(role && c===role.destination && active.length===5 && active.some(p=>p.id===role.id) && role.mp!=null && role.mp<48)return null;
 const v=rate(c,active,role && c===role.destination?role:null);
 return v&&Number.isFinite(v.net)&&Array.isArray(v.players)?v:null;
}
function render(){
 const focused=document.activeElement.id;
 const roster=pair.map(c=>DATA.teams[c].players);
 const moving=roster.map((ps,i)=>ps.filter(p=>trades[i].has(p.id)));
 const after=roster.map((ps,i)=>ps.filter(p=>!trades[i].has(p.id)).concat(moving[1-i]));
 const incoming=moving.flatMap((players,side)=>players.map(p=>({...p,destination:pair[1-side]})));
 const selected=incoming.find(p=>p.id===(lock?.id??+$('rolePlayer').value))||incoming[0];
 $('cutNotice').textContent='';
 if(lock&&[lock.first,lock.second].some(id=>Number(id)&&
    (!after[pair.indexOf(lock.destination)].some(p=>p.id===+id)||absent.has(+id)))){
   lock.second='';
   lock.first='';
   $('cutNotice').textContent='The selected teammate is unavailable. Minutes now come from the full rotation.';
 }
 const projections=pair.map((c,i)=>[project(c,roster[i]),project(c,after[i])]);
 const invalid=projections.some(r=>r.some(x=>!x));
 $('warning').hidden=!invalid;
 $('warning').textContent=invalid?'A projection is unavailable. Keep at least five active players per team. A minutes override below 48 requires six.':'';
 $('cards').innerHTML=pair.map((c,i)=>{
  const [old,newTeam]=projections[i], change=newTeam?.net-old?.net;
  const options=codes.map(k=>`<option value="${esc(k)}" ${k===c?'selected':''} ${k===pair[1-i]?'disabled':''}>${title(k)}</option>`).join('');
  const names=moving[1-i].map(p=>esc(p.name)+(absent.has(p.id)?' (out)':'')).join(', ');
  return `<article class="card" id="card${i}">${court}
    <div class="team">${badge(c)}<div class="pick"><select id="team${i}" aria-label="Team ${i+1}">${options}</select></div></div>
    <div class="numbers" >
      <div><div class="label">Keep</div><div class="value before">${signed(old?.net)}</div></div><span class="arrow" aria-hidden="true">→</span>
      <div><div class="label">After deal</div><div class="value">${signed(newTeam?.net)}</div></div>
      <div class="change"><div class="label">Net change</div><div class="value ${tone(change)}" id="delta${i}">${signed(change)}</div></div>
    </div><div class="receives"><span class="label">Receives</span><span>${names||'No players'}</span></div><div class="range">${old&&newTeam && (moving[0].length+moving[1].length) ? "Middle 80% of refits &nbsp; "+interval(old,newTeam).map(v=>signed(v)).join(" to "):" "}</div></article>`;
 }).join('');
 $('hint').textContent=minutes?'Projected minutes per game. A player leaving this team falls to zero.':'Min shows the keep rotation. Rating estimates a player’s contribution to scoring margin per 100 while playing. Team context can affect it.';
 $('sheets').innerHTML=pair.map((c,i)=>{
  const [old,newTeam]=projections[i], ps=roster[i];
  const head=minutes?['Player','Keep','After','Change']:['Send player','Min','Rating','Status'];
  let rows='';
  if(minutes){
   if(!old||!newTeam) rows='<tr><td colspan="4">No rotation available.</td></tr>';
   else{
    const mapping=v=>new Map(v.players.map(p=>[p.id,p.mp]));
    const a=mapping(old), b=mapping(newTeam);
    const stats=ps.concat(moving[1-i]).map(p=>({p,x:a.get(p.id)??0,y:b.get(p.id)??0}));
    stats.sort((u,v)=>Math.abs(v.y-v.x)-Math.abs(u.y-u.x)||v.y-u.y);
    rows=stats.map(({p,x,y})=>`<tr><td>${esc(p.name)}<small>${trades[i].has(p.id)?'Sent':trades[1-i].has(p.id)?'In':''}${absent.has(p.id)?' · Out':''}</small></td><td>${x.toFixed(1)}</td><td>${y.toFixed(1)}</td><td class="${tone(y-x,1)}">${signed(y-x,1)}</td></tr>`).join('');
   }
  }else {
   const keepMinutes=new Map(old?.players.map(q=>[q.id,q.mp]));
   rows=ps.map(p=>{
   const selected=trades[i].has(p.id), active=!absent.has(p.id);
   return `<tr class="${selected?'chosen':''}"><td><label><input type="checkbox" id="send-${p.id}" data-side="${i}" data-id="${p.id}" ${selected?'checked':''}><span>${esc(p.name)} <small>${esc(p.pos)}${p.candidate?' · Pregame candidate':p.priorOnly?' · Prior seasons only':''}${p.last && p.last<'2024-01-10'?' · Last listed '+esc(p.last):''}</small></span></label></td><td>${keepMinutes.get(p.id)?.toFixed(1)??'—'}</td><td class="${tone(p.impact)}">${p.minutes?signed(p.impact):'—'}</td><td><button class="status" id="active-${p.id}" data-id="${p.id}" aria-pressed="${active}" aria-label="${esc(p.name)} active">${active?'Active':'Out'}</button></td></tr>`;
  }).join('');
  }
  return `<article class="sheet"><div class="row"><h3>${title(c)}</h3><div class="tiny">${minutes?'Minutes':moving[i].length+' selected'}</div></div><table aria-label="${title(c)} ${minutes?'rotation':'roster'}"><thead><tr>${head.map(h=>'<th scope="col">'+h+'</th>').join('')}</tr></thead><tbody>${rows}</tbody></table></article>`;
 }).join('');
 $('announce').textContent=pair.map((c,i)=>title(c)+' change '+$('delta'+i).textContent).join(', ');
 $('jump').textContent=pair.map((c,i)=>c+' '+$('delta'+i).textContent).join('   /   ')+'   ↑ Summary';
 explain(projections);
 costPanel(moving);
 linkSetup();
 rolePanel(incoming,selected,projections,after);
 if(focused)$(focused)?.focus({preventScroll:true});
}
function preset(index){
 $('rosterNotice').textContent='';
 $('rolePlayer').replaceChildren();
 lock=null;
 const selected=DATA.cut?null:presets[index];
 if(selected?.example)$('rolePanel').open=true;
 if(selected)pair=[selected.a,selected.b];
 trades=[new Set(selected?.send||[]),new Set(selected?.receive||[])];
 $('delay').value=0;absent.clear();$('preset').value=String(selected?index:-1);render();
}
$('cards').onchange=e=>{pair[Number(e.target.id.at(-1))]=e.target.value;preset(-1)};
$('preset').onchange=e=>preset(Number(e.target.value));
$('reset').onclick=()=>preset(-1);
function toggle(set,id){if(set!==absent&&lock?.id===id)lock=null;if(set.has(id))set.delete(id);else set.add(id);$('preset').value='-1';render()}
$('sheets').onchange=e=>{if(e.target.type==='checkbox')toggle(trades[e.target.dataset.side],Number(e.target.dataset.id))};
$('sheets').onclick=e=>{if(e.target.matches('button.status'))toggle(absent,Number(e.target.dataset.id))};
$('clearLock').onclick=()=>{lock=null;render()};
$('jump').onclick=()=>{window.scrollTo(0,0);$('team0').focus({preventScroll:true})};
function ticker(){
 const bounds=$('sheets').getBoundingClientRect();
 $('ticker').hidden=$('lab').hidden||bounds.top>0||bounds.bottom<90||window.innerHeight<360;
}
window.addEventListener('scroll',ticker,{passive:true});
window.addEventListener('resize',ticker);
function mode(value){
 minutes=value;
 $('buildTab').setAttribute('aria-pressed',String(!value));
 $('minutesTab').setAttribute('aria-pressed',String(value));
}
$('buildTab').onclick=()=>{mode(false);render()};
$('minutesTab').onclick=()=>{mode(true);render()};
const views=['lab','scout','history','test'];
function show(view,focus=false){
 views.forEach(id=>{
  $(id).hidden=id!==view;
  $(id+'Tab').setAttribute('aria-pressed',String(id===view));
 });
 $('context').hidden=!['lab','scout'].includes(view);
 $('rosterAudit').hidden=$('context').hidden||!!DATA.cut;
 $('rosterNotice').hidden=$('context').hidden||$('modeLabel').hidden;
 ticker();
 if(focus){
  $(view+'Tab').focus({preventScroll:true});
  window.scrollTo(0,0);
 }
}
views.forEach(id=>$(id+'Tab').onclick=()=>show(id));
function loadSnapshot(key,defaultDeal=false,adjusted=true){
 DATA=ARCHIVE.snapshots[key];
 const deadline=key==='deadline';
 $('snapshot').value=key;
 $('costLimits').hidden=!deadline;
 $('budget').value=$('buyerBudget').value='any';
 $('preset').hidden=!deadline;
 $('window').textContent=deadline?'Rest of 2023–24 · Regular season':'Full regular season · Historical';
 $('caution').textContent=(deadline?
   'Rosters use each player’s last listing, which can be stale.':
   'First-game lists can omit inactive players. The simple baseline did slightly better in 2025–26.')+
   ' Ranges vary historical game weights only. Trade legality is unknown.';
 $('method').textContent=deadline?
  'The deadline forecast uses games before February 7, 2024. It combines 65% of prior team net rating with 35% of a centered rotation estimate from offensive and defensive regressions. We apply the full change from the proposed rotation.':
  'The six-month model uses game margins and player minutes from seasons before October 1, '+key+'. Older games lose half their weight every six months. We center the original 30 team ratings at zero and keep that reference fixed after a swap.';
 $('modeLabel').hidden=!deadline&&!ARCHIVE.openings[key];
 $('rosterAudit').hidden=!deadline||$('context').hidden;
 $('rosterNotice').hidden=$('modeLabel').hidden||$('context').hidden;
 options('rosterMode',deadline?[['adjusted','Dated adjustments'],['original','Original replay']]:
  [['original','Opening listings'],['adjusted','Add pregame candidates']],'original');
 $('rosterNotice').textContent='';
 if(deadline){trades=[new Set(),new Set()];absent.clear();setRoster(adjusted)}
 $('workload').value='auto';
 $('delay').value=0;
 mode(false);
 preset(defaultDeal&&deadline?0:-1);
 choose();
}
$('snapshot').onchange=e=>loadSnapshot(e.target.value);
function openSwap(c,k,send,receive,minutesLock=null){
 $('rosterNotice').textContent='';
 pair=[c,k];
 $('rolePlayer').replaceChildren();
 trades=[new Set(send),new Set(receive)];
 $('preset').value='-1';
 absent.clear();
 lock=minutesLock;
 $('delay').value=0;
 mode(false);
 render();
 show('lab',true);
}

// Test one incoming player's destination role. Archived ratings never change.
function rolePanel(incoming,p,projections,after){
 $('rolePanel').hidden=!p;
 $('override').hidden=!lock;
 if(!p)return;
 const code=p.destination,i=pair.indexOf(code);
 const [keep,deal]=projections[i];
 const others=after[i].filter(q=>q.id!==p.id&&!absent.has(q.id));
 const mp=lock?.mp??'auto',shift=lock?.shift||0;
 const cuts=[['','Entire rotation'],['bench','Bench first'],['guards','Guards first'],
   ...others.map(q=>[q.id,q.name+' first'])];
 options('rolePlayer',incoming.map(q=>[q.id,q.name+' · '+q.destination]),p.id);
 options('roleMinutes',[['auto','Projected'],...Array.from({length:49},(_,n)=>[n,n+' min'])],mp);
 options('roleShift',Array.from({length:33},(_,n)=>[(n-16)/2,n===16?'No change':signed((n-16)/2,1)]),shift);
 options('roleFirst',cuts,lock?.first||'');
 $('otherCut').hidden=!Number(lock?.first);
 options('roleSecond',[['','Nobody else'],...others.filter(q=>q.id!==Number(lock?.first)).map(q=>[q.id,q.name])],lock?.second||'');
 $('roleTitle').textContent='Test a player’s role · '+p.name+' → '+code;
 $('roleEvidence').replaceChildren();
 $('roleCuts').textContent='';
 const arrival=deal?.players.find(q=>q.id===p.id);
 const hint=absent.has(p.id)?p.name+' is out. Choose Active to test his role.':'Check available minutes on both rosters.';
 if(lock)$('overrideText').textContent=arrival&&keep?
   'Custom role · '+p.name+' · '+arrival.mp.toFixed(1)+' min · '+$('roleFirst').selectedOptions[0].textContent+(lock.second?' with '+$('roleSecond').selectedOptions[0].textContent:'')+(shift?' · '+signed(shift)+' adjustment':''):hint;
 if(!keep||!arrival){$('roleResult').textContent=hint;return}
 const checks=compareFits(keep,deal,p.id,DATA.cut?{}:ARCHIVE.checks.fits);
 const original=checks[0],gain=deal.net-keep.net;
 const normal=rate(code,after[i].filter(q=>!absent.has(q.id))).net-keep.net;
 const opposite=checks.some(f=>f.delta< -1e-8)&&checks.some(f=>f.delta>1e-8);
 if(opposite)$('roleTitle').textContent+=' · Mixed results';
 const needed=original.needed;
 $('roleResult').textContent=code+' change per 100 · Default '+signed(normal)+(Math.abs(normal-original.delta)>1e-6?' · At these minutes '+signed(original.delta):'')+
   (shift?' · With your adjustment '+signed(gain):'')+'. '+
   (needed==null?'At zero minutes his rating has no effect.':
    p.name+' at '+arrival.mp.toFixed(1)+' minutes needs '+signed(needed)+' to break even on the full deal. His fitted value is '+signed(p.impact)+
    (shift?' and your scenario uses '+signed(arrival.impact):'')+'.');
 const cutsText=$('roleCuts');
 if(others.length>=5&&arrival.mp>0){
  const played=new Map(deal.players.map(q=>[q.id,q.mp]));
  const lost=rotation(others).map(q=>({name:q.name,mp:q.mp-played.get(q.id)}))
    .filter(q=>q.mp>1e-8).sort((a,b)=>b.mp-a.mp);
  const lines=lost.slice(0,2).map(q=>q.name+' '+q.mp.toFixed(1));
  if(lost.length>2)lines.push((lost.length-2)+' others '+lost.slice(2).reduce((s,q)=>s+q.mp,0).toFixed(1));
  cutsText.textContent='Minutes given up to make room · '+lines.join(' · ');
 }
 const refits=[...DATA.draws[p.id]].sort((a,b)=>a-b);
 const uncertainty=p.minutes?'Middle 80% of weekly refits for '+esc(p.name)+' · '+rangeLabel([refits[20]/100,refits[179]/100])+'.':'No earlier playing time. The model uses zero in every refit.';
 const evidence=$('roleEvidence');
 evidence.innerHTML='<p>'+uncertainty+' Game totals cannot fully separate a player from his teammates or coaching.</p>';
 if(!DATA.cut){
  evidence.innerHTML+='<div class="grid"><div>'+table('Model checks at these minutes',['Method','Rating','Needed',code+' Δ'],
    checks.map(f=>[f.name,signed(f.impact),signed(f.needed),changeCell(f.delta)]))+'</div><div>'+
    (opposite?'<p id="roleFlag">The methods disagree on whether this team improves.</p>':'')+
    '<p>These checks use the same minutes and no manual adjustment. Each row re-estimates everyone. Needed is the incoming player’s break-even rating, holding the other pieces fixed.</p>'+
    '<p>The six-month fit weights recent games more. The next row adds earlier box stats to that fit. The last row removes team-season effects from game margins, which can also erase real player value.</p></div></div>';
 }
}
$('rolePlayer').onchange=()=>{lock=null;render()};
for(const field of ['roleMinutes','roleShift','roleFirst','roleSecond'])$(field).onchange=()=>{
 const id=+$('rolePlayer').value,side=trades.findIndex(s=>s.has(id));
 const p=DATA.teams[pair[side]].players.find(q=>q.id===id);
 const mp=$('roleMinutes').value==='auto'?null:+$('roleMinutes').value;
 const shift=+$('roleShift').value,first=$('roleFirst').value;
 const second=field==='roleFirst'?'':$('roleSecond').value;
 lock=mp===null&&!shift&&!first?null:{id,name:p.name,destination:pair[1-side],mp,shift,first,second};
 render();
};
