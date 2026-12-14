function options(id,items,active){
 $(id).innerHTML=items.map(([v,label])=>'<option value="'+esc(v)+'" '+(String(active)===String(v)?'selected':'')+'>'+esc(label)+'</option>').join('');
}
function table(label,h,rs){
 return '<div class="scrolling" tabindex="0" role="region" aria-label="'+esc(label)+'"><table><thead><tr>'+h.map(t=>'<th scope="col">'+esc(t)+'</th>').join('')+'</tr></thead><tbody>'+rs.map(row=>'<tr>'+row.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
const changeCell=v=>'<span class="'+tone(v)+'">'+signed(v)+'</span>';
const playerLabel=p=>p.name+(p.candidate?' · Pregame candidate':'');
let chosenBuyer;
function destinations(){
 const c=$('origin').value,ps=DATA.teams[c].players,p=ps.find(q=>q.id===+$('target').value);
 const remaining=ps.filter(q=>q!==p), keep=DATA.teams[c].net;
 const loss=keep-rate(c,remaining).net;
 const fixed=$('workload').value;
 const workload=fixed==='auto'?null:{id:p.id,mp:+fixed,name:p.name};
 leagueSearch(c,p,workload);
 const list=codes.filter(k=>k!==c).map(k=>{
   const r=rate(k,[...DATA.teams[k].players,p],workload);
   return [k,r.net-DATA.teams[k].net,r.players.at(-1).mp];
 }).sort((a,b)=>b[1]-a[1]);
 const max=Math.max(.01,...list.map(r=>Math.abs(r[1])));
 const current=rotation(ps).find(r=>r.id===p.id);
 $('loss').textContent=p.name+' · '+c+' at '+current.mp.toFixed(1)+' min · Estimated change from keeping him '+signed(loss)+' per 100 versus internal replacement.';
 $('noPrior').textContent=p.minutes?'':'No prior minutes. This player has neutral impact in every refit.';
 $('playerNote').textContent='Changing minutes shifts playing time while holding individual impact fixed. This cannot predict adaptation to a bigger role.';
 if(!chosenBuyer||chosenBuyer===c)chosenBuyer=list[0][0];
 $('market').innerHTML=table('All destinations',['Team','Gain / 100','Min'],list.map(([k,v,m])=>[
  '<button class="link" data-team="'+k+'" aria-pressed="'+(chosenBuyer===k)+'">'+title(k)+'</button>',
  '<span class="spark" aria-hidden="true"><i class="'+tone(v)+'" style="left:'+(50+Math.min(0,50*v/max))+'%;width:'+Math.abs(50*v/max)+'%"></i></span>'+changeCell(v),m.toFixed(1)]));
 $('market').onclick=e=>{
  if(!e.target.dataset.team)return;
  chosenBuyer=e.target.dataset.team;
  $('market').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.team===chosenBuyer)));
  offers();
  if(matchMedia('(max-width:800px)').matches){$('buyer').tabIndex=-1;$('buyer').focus()}
 };
 function offers(){
  const k=chosenBuyer,club=DATA.teams[k];
  const destMinutes=list.find(r=>r[0]===k)[2];
  const before=rate(k,club.players),added=rate(k,[...club.players,p],workload);
  const gain=added.net-before.net;
  $('addition').textContent='Adding '+p.name+' alone at '+destMinutes.toFixed(1)+' minutes projects '+signed(gain)+' per 100 for '+k+
    '. Middle 80% of refits · '+rangeLabel(interval(before,added))+'.';
  $('testAddition').textContent='Test '+p.name+' on '+k+' without a return';
  $('testAddition').onclick=()=>{
    openSwap(k,c,[],[p.id],workload?{...workload,destination:k}:null);
    $('rolePanel').open=true;
    $('roleTitle').focus({preventScroll:true});
  };
  const sample=DATA.cut?'previous regular season':'2023–24 before February 7';
  if(p.line){
    const [min,points,assists]=p.line;
    const line=(team,m)=>[team,m.toFixed(1),(m*points/min).toFixed(1),(m*assists/min).toFixed(1)];
    $('profile').innerHTML='<p>'+esc(p.name)+' recorded '+points+' points and '+assists+' assists in '+min.toFixed(1)+' normalized minutes ('+sample+'). At those same rates, playing time alone would imply the following per game.</p>'+
      table('Fixed-rate personal production',['Team','Minutes','Points','Assists'],[line(title(c),current.mp),line(title(k),destMinutes)])+
      '<p>Destination minutes assume a straight addition. This illustration holds per-minute production constant, even for small samples. These personal totals do not enter the team forecast.</p>';
  }else $('profile').textContent='No recorded minutes for this player in the '+sample+'.';
  const swaps=club.players.map(q=>{
    const a=rate(c,[...remaining,q]).net-keep;
    const b=rate(k,[...club.players.filter(r=>r!==q),p],workload).net-club.net;
    return [q,a,b];
  }).sort((a,b)=>b[1]-a[1]);
  const eligible=swaps.filter(([q])=>p.minutes>0&&q.minutes>0);
  const count=eligible.filter(([,a,b])=>a>=0&&b>=0).length;
  $('buyer').textContent='Returns from '+k;
  $('threshold').textContent=eligible.length?
   count+' of '+eligible.length+' swaps with prior minutes project neither team to lose ground. Counts use unrounded values. Select a return to test it.':
   'No swaps have prior minutes for both players. Missing impact is set to zero.';
  $('offers').innerHTML=table('One-for-one changes',['Return',c+' Δ',k+' Δ'],swaps.map(([q,a,b])=>[
    '<button class="link" data-pid="'+q.id+'">'+esc(playerLabel(q))+'</button>'+(q.minutes?'':'<small>No prior minutes</small>'),changeCell(a),changeCell(b)]));
  $('offers').onclick=e=>{
   if(e.target.dataset.pid)openSwap(c,k,[p.id],[+e.target.dataset.pid],workload?{...workload,destination:k}:null);
  };
 }
 offers();
}
function choose(announce=false){
 const old=$('target').selectedOptions[0]?.textContent;
 $('playerChange').textContent='';
 const players=DATA.teams[$('origin').value].players;
 const previous=$('target').value;
 options('target',players.map(p=>[p.id,playerLabel(p)]),previous||'3062679');
 if(previous!==$('target').value){
  $('workload').value='auto';
  if(announce&&old)$('playerChange').textContent=old+' is absent from this roster. Now showing '+$('target').selectedOptions[0].textContent+' at projected minutes.';
 }
 chosenBuyer=null;destinations();
}
function following(){
 const source=$('from').value,k=$('third').value,i=pair.indexOf(source);
 const original=DATA.teams[source].players.filter(p=>!absent.has(p.id));
 const retained=original.filter(p=>!trades[i].has(p.id));
 const acquired=DATA.teams[pair[1-i]].players.filter(p=>!absent.has(p.id)&&trades[1-i].has(p.id));
 const other=DATA.teams[k].players;
 for(const [id,players] of [['out',retained],['inc',other]]){
  const previous=$(id).value;
  const choices=players.map(p=>[p.id,playerLabel(p)]);
  if($(id).options.length&&!players.some(p=>String(p.id)===previous))choices.unshift(['','Choose player']);
  options(id,choices,previous);
 }
 const x=retained.find(p=>p.id===+$('out').value),y=other.find(p=>p.id===+$('inc').value);
 const first=retained.concat(acquired);
 const delay=+$('delay').value/100;
 $('wait').textContent=$('delay').value+'%';
 if(!x||!y||!$('warning').hidden||!trades.some(s=>s.size)){$('scenarios').textContent='Build a valid first deal and choose both players for the second trade.';return}
 const resetCuts=lock?.destination===source&&[+lock.first,+lock.second].includes(x.id);
 const nextRole=resetCuts?{...lock,first:'',second:''}:lock;
 const a=project(source,original).net,b=project(source,first).net,d=project(source,first.filter(p=>p!==x).concat(y),nextRole).net;
 const v=DATA.teams[k].net,u=rate(k,other.filter(p=>p!==y).concat(x)).net;
 const code=pair[1-i],second=DATA.teams[code].players;
 const h=project(code,second).net, j=project(code,second.filter(p=>!trades[1-i].has(p.id)).concat(original.filter(p=>trades[i].has(p.id)))).net;
 const row=(t,o,f,g)=>[t,signed(o),signed(f),signed(f*delay+g*(1-delay)),changeCell((g-f)*(1-delay))];
 $('scenarios').innerHTML=table('Linked transaction changes',['Team','Keep','First only','Combined','Step 2 Δ'],[row(source,a,b,d),row(code,h,j,j),row(k,v,v,u)])+
   (resetCuts?'<p>The follow-up sends away a named teammate. Step 2 takes minutes from the full rotation.</p>':'');
}
function linkSetup(){
 options('from',pair.map(c=>[c,title(c)]),$('from').value);
 options('third',codes.filter(c=>!pair.includes(c)).map(c=>[c,title(c)]),$('third').value);
 following();
}
function deals(){
 const deal=ARCHIVE.packages.find(d=>d.id===$('package').value);
 const rows=deal.teams.map(t=>[title(t.team),signed(t.keep),signed(t.after),changeCell(t.delta),changeCell(t.fullDelta)]);
 const moves=deal.teams.map(t=>'<li><strong>'+title(t.team)+'</strong> receives '+(t.incoming.map(esc).join(', ')||'no signed players')+'.</li>').join('');
 const assets=deal.assets.map(a=>'<li>'+esc(a.src)+' → '+esc(a.dst)+' · '+esc(a.assets)+'</li>').join('');
 const links=deal.sources.filter(u=>u.startsWith('https://')).map((u,i)=>'<a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">Source '+(i+1)+'</a>').join(' · ');
 const editable=deal.teams.length===2&&deal.players.length;
 $('historyResult').innerHTML='<h2>'+esc(deal.title)+'</h2><p>'+esc(deal.date)+' · Historical terms. Independent trade legality remains unknown.</p>'+
  table('Team changes for this transaction',['Team','Keep','Deal','Deal Δ','All moves Δ'],rows)+
  '<p>Deal Δ isolates the selected players. All moves Δ includes every player traded at the deadline, before waivers. The two columns overlap. Picks and cash have no effect on projected minutes.</p>'+
  (editable?'<button class="control" id="editDeal">Open in trade lab</button>':'')+
  (deal.players.length?'<h3>Players</h3><ul>'+moves+'</ul>':'')+
  (assets?'<h3>Other assets</h3><ul>'+assets+'</ul>':'')+
  (deal.linked.length?'<p>The first-round pick routed through Dallas ends in Washington. Count it once across both transactions.</p>':'')+
  '<p>'+links+'</p>';
 if(editable)$('editDeal').onclick=()=>{
  const [a,b]=deal.teams.map(t=>t.team);
  loadSnapshot('deadline',false,false);
  const sent=c=>deal.players.filter(p=>p.src===c).map(p=>p.pid);
  openSwap(a,b,sent(a),sent(b));
 };
 $('dealCost').hidden=!deal.players.length;
 $('dealPrices').innerHTML=deal.players.length?moneyTable(deal.teams.map(t=>t.team),deal.players):'';
 $('terms').hidden=deal.id!=='bogdanovic';
 $('gafford').hidden=deal.id!=='gafford';
}
function picks(){
 const a=+$('p1').value,b=+$('p2').value;
 const war=i=>ARCHIVE.draft[i-1].war;
 $('pick').textContent='#'+a+' ('+war(a).toFixed(2)+') and #'+b+' ('+war(b).toFixed(2)+') yield an estimated '+(war(a)+war(b)).toFixed(2)+' combined WAR across both rookie windows.';
}
function backtest(){
 const rows=ARCHIVE.scores;
 const check=ARCHIVE.checks.scores;
 $('boxScores').textContent='On 90 development team-seasons, adding prior individual box stats to the six-month fit changed opening forecast error from '+check.direct.rmse.toFixed(3)+' to '+check.alternative.rmse.toFixed(3)+'. This exploratory result has no new-season confirmation. It cannot validate individual trades.';
 const rmse=k=>Math.sqrt(rows.reduce((sum,r)=>sum+(r[k]-r.actual)**2,0)/rows.length);
 const base=rmse('baseline'),keep=rmse('keep'),fit=rmse('forecast');
 $('metrics').innerHTML=[['Prior net',base],['Keep roster',keep],['With moves',fit]].map(([k,v])=>'<div class="stat"><span class="tiny">'+k+' RMSE</span><strong class="value">'+v.toFixed(3)+'</strong></div>').join('');
 $('verdict').textContent='Adding the trades reduced error by '+(keep-fit).toFixed(3)+' relative to the same model with unchanged rosters. Much of the improvement over prior net was already present before accounting for moves.';
 $('scores').innerHTML=table('Team forecast accuracy',['Team','Prior','Keep','Forecast','Actual','Error'],[...rows].sort((a,b)=>title(a.team).localeCompare(title(b.team))).map(r=>[badge(r.team)+'<span class="long">'+title(r.team)+'</span>',signed(r.baseline),signed(r.keep),signed(r.forecast),signed(r.actual),signed(r.forecast-r.actual)]));
 const models={'regressed':'65% of prior net','ridge_0.5':'Six-month player model','prior':'Prior season','zero':'League average','joint':'Offense + defense','blend':'Roster blend','roles':'Blend + role terms','ridge_1':'One-year player model','ridge_2':'Two-year player model','ridge_inf':'Equal history'};
 const scores=ARCHIVE.metrics;
 const diff=scores['ridge_0.5']['2025']-scores.regressed['2025'];
 $('seasonVerdict').textContent='The six-month player model led in development. In 2025–26, the simple baseline of 65% of prior net rating had '+diff.toFixed(3)+' less error. The role terms did not improve the blend in development.';
 $('seasonMetrics').innerHTML=table('Season RMSE by model',['Model','Development','2025–26'],Object.entries(models).map(([k,v])=>[v,scores[k].development.toFixed(3),scores[k]['2025'].toFixed(3)]));
 const playoffModels={home_only:'Home advantage only',raw_margin:'Prior margins + home',adjusted:'Schedule-adjusted + home'};
 $('postseason').innerHTML=table('Playoff margin RMSE',['Model','2024','2025','Pooled'],Object.entries(playoffModels).map(([k,v])=>[v,...['2024','2025','pooled'].map(y=>ARCHIVE.playoffs.find(r=>r.model===k&&r.year===y).rmse.toFixed(3))]));
}
function start(){
 setupComparisons();
 options('origin',codes.map(c=>[c,title(c)]),'NY');
 options('workload',[['auto','Projected'],...[8,12,16,20,24,28,32,36,40].map(n=>[n,n+' minutes'])],'auto');
 $('origin').onchange=()=>{$('workload').value='auto';choose()};
 $('target').onchange=()=>{$('playerChange').textContent='';chosenBuyer=null;$('workload').value='auto';destinations()};
 $('workload').onchange=()=>{$('playerChange').textContent='';destinations()};
 $('linkbar').onchange=following;
 $('delay').oninput=following;
 options('package',ARCHIVE.packages.map(d=>[d.id,d.title]),'bogdanovic');
 $('package').onchange=deals;
 const dollars=x=>signed(x/1e6)+'M';
 $('money').innerHTML=table('2024–25 salary scenarios',['Bogdanovic','Fournier','NY Δ ($)','DET Δ ($)'],ARCHIVE.finance.cap_2024_scenarios.map(r=>[esc(r.bogdanovic),esc(r.fournier),dollars(r.NYK.change_usd),dollars(r.DET.change_usd)]))+
 table('Contract control',['Player','2023–24 cap','2024–25 control','Protected base'],ARCHIVE.finance.players.map(p=>[esc(p.name),'$'+p.cap_2023_usd.toLocaleString('en-US'),esc(p.control_2024),'$'+p.guaranteed_2024_usd.toLocaleString('en-US')]));
 $('p1').oninput=$('p2').oninput=picks;
 loadSnapshot('deadline',true);
 deals();picks();backtest();
}
