function rangeLabel(values){
 return values.map(x=>signed(x)).join(' to ');
}
function explain(projections){
 const valid=projections.every(r=>r.every(Boolean));
 $('explain').hidden=!valid||!trades.some(s=>s.size);
 if(!valid){$('parts').replaceChildren();return}
 const parts=projections.map(([a,b])=>components(a,b));
 const rows=[['Incoming players','incoming'],['Outgoing players','outgoing'],['Minutes redistributed','retained']].map(
   ([name,key])=>[name,...parts.map(v=>changeCell(v[key]))]);
 rows.push(['Total change',...projections.map(([a,b])=>changeCell(b.net-a.net))]);
 const breakEven=projections.map(([old,after],i)=>{
   const arrivals=after.players.filter(p=>!old.players.some(q=>q.id===p.id));
   const total=arrivals.reduce((sum,p)=>sum+p.mp,0);
   if(!total)return null;
   const needed=-(parts[i].outgoing+parts[i].retained)*48/total;
   const estimate=parts[i].incoming*48/total;
   return [pair[i],total.toFixed(1),signed(needed),signed(estimate)];
 }).filter(Boolean);
 $('breakEven').innerHTML=breakEven.length?'<h3>What return would break even?</h3><p>At these minutes, compare the incoming group’s weighted impact with what the team needs to match its keep rating. This is a basketball threshold only.</p>'+
   table('Incoming group impact needed to break even',['Team','Incoming min','Needed','Estimated'],breakEven):'';
 $('parts').innerHTML=table('Sources of projected change',['Change / 100',...pair],rows);
 const missing=projections.map(([a,b],i)=>{
  const unknown=t=>t.players.reduce((sum,p)=>sum+(p.minutes?0:p.mp),0);
  return [pair[i],unknown(a),unknown(b)];
 }).filter(([,a,b])=>Math.max(a,b)>0);
 $('exposure').textContent=missing.length?'Minutes assigned to players with no prior playing time in the data (keep → after) · '+missing.map(([c,a,b])=>c+' '+a.toFixed(1)+' → '+b.toFixed(1)).join(' · ')+'. The model fixes their impact at zero in every refit.':'';
}
function setRoster(adjusted){
 const source=ARCHIVE.snapshots.deadline;
 DATA=adjusted?adjustDeadline(source,ARCHIVE.departures,ARCHIVE.additions):source;
 $('rosterMode').value=adjusted?'adjusted':'original';
 const ids=new Set(pair.flatMap(c=>DATA.teams[c].players.map(p=>p.id)));
 const lost=[];
 for(const set of [...trades,absent])for(const id of set)if(!ids.has(id)||(set!==absent&&!DATA.teams[pair[trades.indexOf(set)]].players.some(p=>p.id===id))){
   set.delete(id);lost.push(id);
   if(lock?.id===id)lock=null;
 }
 $('rosterNotice').textContent=lost.length?'Removed unavailable selections from the scenario.':'';
 $('rosterNote').textContent=adjusted?
  'Applied '+ARCHIVE.departures.length+' documented departures, including '+ARCHIVE.departures.filter(r=>r.dst).length+' transfers, and restored '+ARCHIVE.additions.length+' omitted players. Other gaps may remain.':
  'The original replay includes '+ARCHIVE.departures.length+' players with documented departures. Use the adjusted list to exclude them.';
 $('caution').textContent=(adjusted?'Dated roster changes applied. Other roster gaps may remain.':'Original box listings include departed players.')+
   ' Ranges vary historical game weights only. Trade legality is unknown.';
}
function rosterSetup(){
 $('rosterMode').onchange=()=>{
   setRoster($('rosterMode').value==='adjusted');
   render();choose();
 };
 $('ledger').innerHTML=table('Pre-deadline roster evidence',['Last club','Player','Date','New club','Evidence'],
   [...ARCHIVE.departures,...ARCHIVE.additions.map(r=>({...r,event:'restored',dst:r.team,team:'—'}))].sort((a,b)=>(a.dst||a.team).localeCompare(b.dst||b.team)).map(r=>[esc(r.team),esc(r.name),esc(r.date),esc(r.dst||'—'),'<a rel="noopener noreferrer" target="_blank" href="'+esc(r.url)+'">'+esc(r.event)+'</a>']));
}
function leagueSearch(code,p,workload){
 let universe=null;
 const panel=$('league');
 const renderResults=()=>{
   if(!panel.open)return;
   universe??=allSwaps(code,p,workload);
   const a=+$('homeMin').value,b=+$('awayMin').value;
   const matches=qualify(universe,a,b,$('stress').checked);
   const eligible=universe.filter(x=>x.known).length;
   const stable=qualify(matches,a,b,true).length;
   const count=new Set(matches.map(x=>x.team)).size;
   $('matchCount').textContent=eligible?
     'Matching swaps · '+matches.length+' of '+eligible+' across '+count+(count===1?' team. ':' teams. ')+(universe.length-eligible)+' excluded for missing player minutes.':
     'No comparisons have prior playing time for both players. Try another player or season.';
   $('matchSummary').textContent=!eligible?'':!matches.length?
     ($('stress').checked?'No swaps pass this test. Uncheck the range requirement or lower a minimum.':'No swaps meet both minimums. Lower a minimum or try another player.'):
     $('stress').checked?'All listed swaps meet both minimums at the lower ends of their ranges.':
     !stable?'None of these swaps meet both minimums at the lower ends of their ranges.':
     stable+' of '+matches.length+' also clear both minimums at the lower ends of their ranges.';
   $('matches').innerHTML=matches.length?table('Swaps meeting both minimums',
     ['Return','From',code+' Δ','Buyer Δ'],matches.map(s=>[
       '<button class="link" data-pid="'+s.q.id+'">'+esc(s.q.name)+'</button>',s.team,
       changeCell(s.home)+'<small>'+rangeLabel(s.homeRange)+'</small>',
       changeCell(s.away)+'<small>'+rangeLabel(s.awayRange)+'</small>'])):'';
 };
 $('matches').onclick=e=>{
   const swap=universe?.find(s=>s.q.id===+e.target.dataset.pid);
   if(swap)openSwap(code,swap.team,[p.id],[swap.q.id],workload?{...workload,destination:swap.team}:null);
 };
 $('homeLabel').textContent=code+' minimum';
 $('criteria').onchange=renderResults;
 panel.ontoggle=renderResults;
 renderResults();
}
function evidencePanels(){
 const cal=ARCHIVE.calibration;
 $('calTable').innerHTML=table('Forward team forecast intervals',['Season','Model','Inside','Width'],cal.rows.map(
   r=>[esc(r.season),r.model==='regressed'?'65% prior':'Player',r.covered+' / '+r.n,r.width.toFixed(2)]));
 const g=ARCHIVE.gafford;
 const cost=n=>'$'+n.toLocaleString('en-US');
 const diff=n=>n===0?'$0':(n>0?'+':'−')+cost(Math.abs(n));
 function optionCost(){
 const option=$('optionHolmes').value;
 const amount=g.future[option].DAL.change_usd;
 $('capTotal').textContent='Across 2024–25 and 2025–26, Dallas adds '+cost(amount)+' and Washington sheds the same amount in scheduled cap charges.';
 $('gaffordTable').innerHTML=table('Contract scenarios for Dallas and Washington',
   ['Season','Holmes','Gafford','Holmes cap','DAL Δ','WSH Δ'],g.years.filter(r=>!['exercise','decline'].includes(r.holmes)||r.holmes===option).map(
    r=>[esc(r.season),esc(r.holmes),cost(r.gafford_usd),cost(r.holmes_usd),diff(r.DAL.change_usd),diff(r.WSH.change_usd)]));
 }
 $('optionHolmes').onchange=optionCost;
 optionCost();
 $('gaffordNote').textContent=g.note.replace('Read one option row at a time. ','');
 const pooled=model=>cal.rows.find(r=>r.season==='Pooled'&&r.model===model);
 const coverage=r=>r.covered+' of '+r.n+' ('+(r.coverage*100).toFixed(1)+'%)';
 $('calResult').textContent='The player model covered '+coverage(pooled('ridge_0.5'))+' and the baseline covered '+coverage(pooled('regressed'))+'. Both fell short of 80%.';
 const f=ARCHIVE.fit;
 $('fitResult').textContent='Across 60 team-seasons in 2023–24 and 2024–25, adding a passer–shooter interaction raised error from '+f.main.toFixed(4)+' to '+f.interaction.toFixed(4)+'. The simpler player model scored '+f.direct.toFixed(4)+'. We kept it unchanged.';
 const control=ARCHIVE.placebo;
 $('placeboText').textContent='In '+control.shuffled+' of '+control.n.toLocaleString('en-US')+' trials, shuffling the same 46 players across destinations matched or beat the recorded improvement. The improvement reversed in '+control.reversals+' of 17 checks that omitted the teams in one deal. Both involved Utah.';
 $('gaffordSources').innerHTML=Object.entries(g.sources).map(([name,url])=>
   '<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(name.replaceAll('_',' '))+'</a>').join(' · ');
}
function setupComparisons(){
 for(const id of ['homeMin','awayMin']){
  options(id,[-2,-1,-.5,-.25,0,.25,.5,1,2].map(v=>[v,signed(v)]),0);
 }
 rosterSetup();
 evidencePanels();
}
