// Annual exchanged contracts only. A missing price never contributes a zero.
function dollars(n){
 return n===null?'Unknown':'$'+n.toLocaleString('en-US');
}
function changeUSD(n){
 return n===null?'Unknown':(n<0?'−':n>0?'+':'')+dollars(Math.abs(n));
}
function moneyTable(teams,moves){
 const rows=teams.map(team=>{
  const sent=moves.filter(m=>m.src===team).map(m=>m.pid);
  const received=moves.filter(m=>m.dst===team).map(m=>m.pid);
  const totals=exchangeCost(ARCHIVE.charges,sent,received);
  return [team,dollars(totals.sent),dollars(totals.received),changeUSD(totals.delta)];
 });
 const entries=moves.map(m=>{
  const item=ARCHIVE.charges[m.pid];
  return [esc(m.name),m.src+' → '+m.dst,dollars(item?.usd??null),item?
   '<a target="_blank" rel="noopener noreferrer" href="'+esc(item.url)+'">'+esc(item.note)+'</a>':'No verified figure'];
 });
 return table('2023–24 annual charge changes',['Team','Sent','Received','Change'],rows)+
  '<p>These estimates cover the exchanged contracts for the full 2023–24 season. Missing figures stay unknown. Incentives, trade adjustments, cash, taxes, roster limits and other obligations can change the cost. Salary matching and legality are unverified.</p>'+
  table('Salary evidence',['Player','Move','Charge','Source and notes'],entries);
}
function costPanel(moving){
 const moves=moving.flatMap((ps,i)=>ps.map(p=>({pid:p.id,name:p.name,src:pair[i],dst:pair[1-i]})));
 $('costPanel').hidden=Boolean(DATA.cut)||!moves.length;
 if($('costPanel').hidden){$('costResult').replaceChildren();return}
 const cost=exchangeCost(ARCHIVE.charges,...moving.map(side=>side.map(p=>p.id)));
 $('costTitle').textContent=cost.delta===null?'Annual charges · Incomplete coverage':
    'Annual charges · '+pair[0]+' '+changeUSD(cost.delta)+' / '+pair[1]+' '+changeUSD(-cost.delta);
 $('costResult').innerHTML=moneyTable(pair,moves);
}
