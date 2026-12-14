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
 const key=$('snapshot').value,source=ARCHIVE.snapshots[key];
 DATA=source;
 if(adjusted)DATA=key==='deadline'?adjustDeadline(source,ARCHIVE.departures,ARCHIVE.additions):
    expandOpening(source,ARCHIVE.openings[key]);
 $('rosterMode').value=adjusted?'adjusted':'original';
 const ids=new Set(pair.flatMap(c=>DATA.teams[c].players.map(p=>p.id)));
 const lost=[];
 for(const set of [...trades,absent])for(const id of set)if(!ids.has(id)||(set!==absent&&!DATA.teams[pair[trades.indexOf(set)]].players.some(p=>p.id===id))){
   set.delete(id);lost.push(id);
   if(lock?.id===id)lock=null;
 }
 $('rosterNotice').textContent=lost.length?'Removed unavailable selections from the scenario.':'';
 if(source.cut){
  $('caution').textContent=(adjusted?
   'Added '+ARCHIVE.openings[key].additions.length+' possible roster members from pregame reports across the league. All start available. Team membership is uncertain.':
   'First-game lists can omit inactive players.')+' Ranges vary historical game weights only. Trade legality is unknown.';
  return;
 }
 $('rosterNote').textContent=adjusted?
  'Applied '+ARCHIVE.departures.length+' documented departures, including '+ARCHIVE.departures.filter(r=>r.dst).length+' transfers, and restored '+ARCHIVE.additions.length+' omitted players. Other gaps may remain.':
  'The original replay includes '+ARCHIVE.departures.length+' players with documented departures. Use the adjusted list to exclude them.';
 $('caution').textContent=(adjusted?'Dated roster changes applied. Other roster gaps may remain.':'Original box listings include departed players.')+
   ' Ranges vary historical game weights only. Trade legality is unknown.';
}
function rosterSetup(){
 $('rosterMode').onchange=()=>{
   setRoster($('rosterMode').value==='adjusted');
   render();choose(true);
 };
 $('ledger').innerHTML=table('Pre-deadline roster evidence',['Last club','Player','Date','New club','Evidence'],
   [...ARCHIVE.departures,...ARCHIVE.additions.map(r=>({...r,event:'restored',dst:r.team,team:'—'}))].sort((a,b)=>(a.dst||a.team).localeCompare(b.dst||b.team)).map(r=>[esc(r.team),esc(r.name),esc(r.date),esc(r.dst||'—'),'<a rel="noopener noreferrer" target="_blank" href="'+esc(r.url)+'">'+esc(r.event)+'</a>']));
}
// Each point is a complete exchange. Use the same scale for both teams.
function drawOffers(code,offers,matches,a,b,zoom=false){
 const panel=$('scatter');
 panel.replaceChildren();
 if(!offers.length)return;
 const extent=list=>Math.ceil(2*Math.max(.5,Math.abs(a),Math.abs(b),...list.map(s=>Math.max(Math.abs(s.home),Math.abs(s.away)))))/2;
 const full=extent(offers),close=extent(matches);
 const bound=zoom?close:full;
 const x=v=>204+v*139/bound,y=v=>163-v*139/bound;
 const canvas=document.createElement('canvas');
 canvas.width=740;canvas.height=710;
 canvas.setAttribute('role','img');
 canvas.setAttribute('aria-label',matches.length+' of '+offers.length+' packages pass. Horizontal axis shows '+code+' gain. Vertical axis shows buyer gain. Passing packages are listed in the table.');
 const ctx=canvas.getContext('2d');
 ctx.scale(2,2);
 ctx.fillStyle='#faf4e2';ctx.fillRect(65,24,278,278);
 ctx.fillStyle='#dce4c5';ctx.fillRect(x(a),24,343-x(a),y(b)-24);
 ctx.font='13px monospace';ctx.fillStyle='#485944';
 for(const v of [-bound,-bound/2,0,bound/2,bound]){
   ctx.strokeStyle=v?'#e0d5b9':'#7e896a';
   ctx.beginPath();ctx.moveTo(x(v),24);ctx.lineTo(x(v),302);ctx.moveTo(65,y(v));ctx.lineTo(343,y(v));ctx.stroke();
   ctx.textAlign='center';ctx.fillText(String(v),x(v),323);
   ctx.textAlign='right';ctx.fillText(String(v),57,y(v)+4);
 }
 ctx.textAlign='center';ctx.fillText(code+' change / 100',204,346);
 ctx.save();ctx.translate(14,163);ctx.rotate(-Math.PI/2);ctx.fillText('Buyer change / 100',0,0);ctx.restore();
 ctx.strokeStyle='#14532d';ctx.setLineDash([4,4]);
 ctx.beginPath();ctx.moveTo(x(a),24);ctx.lineTo(x(a),302);ctx.moveTo(65,y(b));ctx.lineTo(343,y(b));ctx.stroke();
 function plot(s,r,color){
  ctx.beginPath();ctx.arc(x(s.home),y(s.away),r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
 }
 const passing=new Set(matches);
 for(const s of offers)if(!passing.has(s)&&Math.max(Math.abs(s.home),Math.abs(s.away))<=bound)plot(s,2.4,'#62685359');
 for(const s of matches)plot(s,3.5,'#9c3d1e');
 panel.append(canvas);
 const key=document.createElement('p');
 key.className='note';
 key.textContent='Shading marks both minimums. Larger rust dots pass all selected filters.';
 panel.append(key);
 if(matches.length&&close<full){
   const toggle=document.createElement('button');
   toggle.type='button';
   toggle.className='link';
   toggle.textContent=zoom?'Show full range':'Zoom to matches';
   toggle.onclick=()=>{
     drawOffers(code,offers,matches,a,b,!zoom);
     panel.querySelector('button').focus({preventScroll:true});
   };
   panel.append(toggle);
 }
}
function leagueSearch(code,p,workload){
 const panel=$('league'),cache=new Map();
 $('searchTitle').textContent='Find returns for '+p.name;
 let matches=[],page=0;
 const perPage=30;
 options('partner',[['all','All teams'],...codes.filter(c=>c!==code).map(c=>[c,title(c)])],$('partner').value);
 function showPage(){
   const start=page*perPage,end=Math.min(matches.length,start+perPage);
   $('matches').innerHTML=matches.length?table('Returns meeting both minimums',
     ['Return','From',code+' Δ','Buyer Δ'],matches.slice(start,end).map((s,i)=>[
       '<button class="link" data-index="'+(i+start)+'">'+s.players.map(q=>esc(playerLabel(q))).join(' + ')+'</button>'+
        (DATA.cut?'':'<small>'+esc(code)+' cost '+changeUSD(s.cost)+'</small>'),s.team,
       changeCell(s.home)+'<small>'+rangeLabel(s.homeRange)+'</small>',
       changeCell(s.away)+'<small>'+rangeLabel(s.awayRange)+'</small>'])):'';
   $('pages').hidden=matches.length<=perPage;
   $('pageNumber').textContent=(start+1)+'–'+end+' of '+matches.length;
   $('prev').disabled=!page;
   $('next').disabled=end===matches.length;
 }
 function renderResults(){
   if(!panel.open)return;
   const size=+$('packageSize').value;
   if(!cache.has(size))cache.set(size,allSwaps(code,p,workload,size));
   const partner=$('partner').value;
   const pool=cache.get(size).filter(s=>partner==='all'||s.team===partner);
   const prior=pool.filter(s=>s.known);
   const budget=$('budget').value,buyerBudget=$('buyerBudget').value;
   if(!DATA.cut)for(const s of prior)s.cost=exchangeCost(ARCHIVE.charges,[p.id],s.players.map(q=>q.id)).delta;
   const priced=prior.filter(s=>s.cost!=null);
   const eligible=prior.filter(s=>withinBudget(s.cost,budget,buyerBudget));
   $('budgetNote').textContent=DATA.cut?'':'Annual charges are known for '+priced.length.toLocaleString('en-US')+' of '+prior.length.toLocaleString('en-US')+
    ' packages with prior minutes. Setting either limit excludes missing amounts.';
   const a=+$('homeMin').value,b=+$('awayMin').value;
   const strict=$('stress').checked;
   matches=qualify(eligible,a,b,strict);
   const order=$('sortOffers').value;
   if(order==='away')matches.sort((u,v)=>v.away-u.away);
   if(order==='both')matches.sort((u,v)=>Math.min(v.home,v.away)-Math.min(u.home,u.away));
   const stable=qualify(matches,a,b,true).length;
   const count=new Set(matches.map(x=>x.team)).size;
   $('matchCount').textContent=matches.length.toLocaleString('en-US')+' of '+eligible.length.toLocaleString('en-US')+
     ' eligible packages pass'+(count?' across '+count+(count===1?' team':' teams'):'')+'. '+
     (pool.length-prior.length)+' excluded for missing prior minutes.';
   $('matchSummary').textContent=!prior.length?'Choose a player and return with prior minutes.':!eligible.length?'No priced returns meet this cost limit. Try another limit or remove the filter.':!matches.length?
     (strict?'No returns pass. Uncheck the range requirement or lower a minimum.':'No returns pass. Lower a minimum or try another partner.'):
     strict?'Every listed return clears both minimums at the lower ends of its ranges.':
     !stable?'None clear both minimums at the lower ends of their ranges.':
     stable+' of '+matches.length+' clear both minimums at the lower ends of their ranges.';
   page=0;
   showPage();
   drawOffers(code,eligible,matches,a,b);
 }
 $('matches').onclick=e=>{
   const swap=matches[e.target.dataset.index];
   if(swap)openSwap(code,swap.team,[p.id],swap.players.map(q=>q.id),workload?{...workload,destination:swap.team}:null);
 };
 $('next').onclick=()=>{page++;showPage();$('matches').querySelector('button').focus()};
 $('prev').onclick=()=>{page--;showPage();$('matches').querySelector('button').focus()};
 $('homeLabel').textContent=code+' minimum';
 $('priceLabel').firstChild.textContent=code+' cost limit';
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
 const m=ARCHIVE.continuity,r=ARCHIVE.openingSummary.pooled;
 $('continuityText').textContent='We tested whether teammates who logged similar workloads in the same games improved forecasts. Across 60 team-seasons, adding this measure changed error from '+m.controls.rmse.toFixed(3)+' to '+m.continuity.rmse.toFixed(3)+'. Playing in the same game does not establish shared court time. We kept the original forecast.';
 $('openingText').textContent='Pregame reports identified 93 possible additions across 46 opening rosters in 2023–24 and 2024–25. Adding every candidate at full availability changed error from '+r.original.toFixed(3)+' to '+r.expanded.toFixed(3)+'. The largest team estimate shifted by '+r.max_change.toFixed(2)+' per 100. Try both roster bases on those opening dates.';
 const control=ARCHIVE.placebo;
 $('placeboText').textContent='In '+control.shuffled+' of '+control.n.toLocaleString('en-US')+' trials, shuffling the same 46 players across destinations matched or beat the recorded improvement. The improvement reversed in '+control.reversals+' of 17 checks that omitted the teams in one deal. Both involved Utah.';
 $('gaffordSources').innerHTML=Object.entries(g.sources).map(([name,url])=>
   '<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(name.replaceAll('_',' '))+'</a>').join(' · ');
}
function setupComparisons(){
 for(const id of ['homeMin','awayMin']){
  options(id,[-2,-1,-.5,-.25,0,.25,.5,1,2].map(v=>[v,signed(v)]),0);
 }
 for(const id of ['budget','buyerBudget']){
  options(id,[['any','No filter'],[0,'No added cost'],[1000000,'Up to $1M'],[5000000,'Up to $5M'],[10000000,'Up to $10M'],[25000000,'Up to $25M']],'any');
 }
 rosterSetup();
 evidencePanels();
}
