// Also runnable as a single Playwright MCP page check via smoke.toString().
async function smoke(page,url,widths=[320,375,768,1280]){
 const errors=[];
 const collect=e=>errors.push(e.message);
 page.on('pageerror',collect);
 page.setDefaultTimeout(4500);
 const result=[];
 function check(ok,note){if(!ok)throw Error(note)}
 const val=id=>page.locator('#'+id).textContent();
 const click=id=>page.locator('#'+id).click();
 const select=(id,v)=>page.locator('#'+id).selectOption(v);
 const count=sel=>page.locator(sel).count();
 async function clean(note){
   const flags=await page.evaluate(()=>[document.documentElement.scrollWidth-innerWidth,
      /undefined|NaN|Infinity|\[object Object\]/.test(document.body.innerText),
      [...document.querySelectorAll('select,input')].filter(e=>!e.labels?.length&&!e.hasAttribute('aria-label')).length,
      [...document.querySelectorAll('.card,.sheet')].some(e=>e.offsetWidth&&e.scrollWidth>e.clientWidth+1)]);
   check(flags.every(x=>!x),note+' '+JSON.stringify(flags));
   check(!errors.length,errors.join(','));
 }
 try{
 for(const width of widths){
   await page.setViewportSize({width,height:830});
   await page.goto(url);
   await clean('lab '+width);
   check(await val('delta0')==='+1.39'&&await val('delta1')==='−1.29','default projections');
   check(await count('#scores tbody tr')===30&&!(await val('scores')).includes('undefined'),'backtest labels');
   check(await count('#market tbody tr')===29,'destinations');
   await page.locator('#costPanel summary').click();
   check((await val('costTitle')).includes('3,354,006')&&await count('#costResult a')===6,'default costs');
   await clean('cost');await page.locator('#costPanel summary').click();
   await page.locator('#explain summary').click();
   check(await count('#breakEven tbody tr')===2&&await count('#parts tbody tr')===4,'break-even');
   await clean('explanation');
   await page.locator('#rosterAudit summary').click();
   check(await count('#ledger tbody tr')===39,'roster evidence');
   await clean('evidence');
   await select('rosterMode','original');check(await val('delta0')==='+1.34','original');
   await select('rosterMode','adjusted');check(await val('delta0')==='+1.39','adjusted');
   await click('reset');check(await val('delta0')==='0.00','reset');
   await page.locator('#send-3062679').press('Space');
   check(await val('delta0')!=='0.00','send Hart');
   await click('active-3062679');check(await val('delta0')==='0.00','unavailable Hart');
   await click('minutesTab');await clean('minutes');await click('buildTab');
   await select('preset','0');
   await page.locator('#follow summary').click();
   check(await count('#scenarios tbody tr')===3,'follow-up');
   await select('from','NY');await select('out','3062679');
   await click('active-3062679');
   check((await page.locator('#out').inputValue())===''&&await count('#scenarios table')===0,'no silent linked replacement');
   await click('active-3062679');await select('out','3062679');
   check(await count('#scenarios tbody tr')===3,'reselect second player');
   await page.locator('#delay').press('End');
   check(await page.locator('#scenarios tr td:last-child').evaluateAll(ts=>ts.every(t=>t.textContent==='0.00')),'delayed followup');
   await clean('follow-up');
   await click('scoutTab');
   await select('origin','DET');await select('target','4432166');
   await page.locator('#market [data-team="NY"]').click();
   check((await val('addition')).includes('−1.24'),'add-only gain');
   await click('testAddition');
   check(await val('delta0')==='−1.24'&&await count('#roleEvidence tbody tr')===4,'add-only parity');
   check((await val('roleEvidence')).includes('+0.14')&&await count('#roleFlag')===1,'team context warning');
   await select('roleFirst','4066668');await select('roleSecond','6588');
   check(await val('delta0')==='+0.31','two explicit replacements');
   check((await val('roleCuts')).includes('Evan Fournier 11.0')&&(await val('roleCuts')).includes('Malachi Flynn 8.1'),'minutes from both guards');
   await select('from','NY');await select('out','4066668');
   check((await val('scenarios')).includes('full rotation'),'linked trade resets named cuts');
   await select('roleMinutes','24');
   check(await val('delta0')==='+0.10','24-minute role');
   await select('roleShift','3');
   check(await val('delta0')==='+1.60'&&(await val('roleResult')).includes('+0.10'),'manual scenario separate');
   await clean('role scenarios');
   await click('active-6588');
   check(await page.locator('#roleFirst').inputValue()===''&&await page.locator('#otherCut').isHidden(),'removed teammate clears cuts');
   check((await val('cutNotice')).includes('full rotation'),'notice for missing cuts');
   await select('roleFirst','bench');
   check(!(await val('cutNotice')),'clear role notice on change');
   await click('active-6588');await click('clearLock');
   check(await val('delta0')==='−1.24','restore role');
   await click('send-6429');await select('rolePlayer','6429');await select('roleShift','-2');
   await select('rolePlayer','4432166');
   check(await page.locator('#roleShift').inputValue()==='0','switch clears adjustment');
   await click('send-4432166');
   check(await val('delta0')==='+0.55'&&(await val('roleEvidence')).includes('−0.01'),'Burks method check');
   await select('preset',{label:'What if · Cade Cunningham to NY'});
   check(await val('delta0')==='−1.24'&&await page.locator('#roleFirst').inputValue()==='','Cade shortcut');
   await select('preset',{label:'What if · Alec Burks to NY'});
   check(await val('delta0')==='+0.55','Burks shortcut');
   await page.locator('#rolePanel summary').click();
   await click('scoutTab');await select('origin','NY');await select('target','3062679');
   await page.locator('#league summary').click();
   await page.waitForSelector('#matches button');
   check(await count('#matches button')===1,'Hart at zero');
   await select('budget','0');check(await count('#matches button')===0,'no added cost');
   await select('budget','5000000');check((await val('matches')).includes('2,780,741'),'verified price');
   await select('budget','any');
   await click('stress');check(await count('#matches button')===0,'strict at zero');
   await select('homeMin','-2');await select('awayMin','-2');
   const strict=parseInt((await val('matchCount')).replaceAll(',',''));
   await click('stress');check(strict>0&&parseInt((await val('matchCount')).replaceAll(',',''))>strict,'both minimums');
   await clean('league search');
   await click('next');check((await val('pageNumber')).startsWith('31'),'next page');
   await click('prev');check((await val('pageNumber')).startsWith('1–'),'previous page');
   await select('homeMin','0');await select('awayMin','0');await select('packageSize','2');
   check(await count('#matches button')===0,'Hart pairs');
   await select('origin','GS');await select('target','6589');
   check(await count('#matches button')===17&&await count('#scatter canvas')===1,'Green pairs');
   await page.locator('#scatter button').click();
   check((await val('scatter')).includes('Show full range'),'zoom to matches');
   await page.locator('#scatter button').click();
   await select('partner','BOS');
   await select('budget','10000000');await select('buyerBudget','0');
   check(!(await val('matches')).includes('24,540,278')&&(await val('matches')).includes('6,535,714'),'two-sided budgets');
   await select('budget','any');await select('buyerBudget','any');
   check(await page.locator('#matches tbody tr').evaluateAll(rows=>rows.length>0&&rows.every(r=>r.cells[1].textContent==='BOS')),'partner filter');
   for(const [order,names] of [['both','Jrue Holiday + Kristaps Porzingis'],['away','Jrue Holiday + Jaylen Brown'],['home','Al Horford + Jrue Holiday']]){
     await select('sortOffers',order);
     check(await page.locator('#matches button').first().textContent()===names,'ranking '+order);
   }
   await click('stress');check(await count('#matches button')===0,'pair strict');await click('stress');
   check((await val('matches')).includes('24,540,278'),'Green pair charges');
   await clean('two-player packages');
   const offer=page.locator('#matches tbody tr').first();
   const values=await offer.locator('td span').allTextContents();
   await offer.locator('button').click();
   check(await val('delta0')===values[0]&&await val('delta1')===values[1],'league parity');
   check((await val('costTitle')).includes('24,540,278')&&await count('.sheet input:checked')===3,'opened pair');
   await click('scoutTab');await page.locator('#league summary').click();
   await select('origin','CLE');await select('target','4065733');
   await select('workload','32');
   await page.locator('#production summary').click();
   check((await val('profile')).includes('32.0'),'individual minutes');
   await page.locator('#market [data-team="NY"]').click();
   await clean('player');
   const row=page.locator('#offers tbody tr').first();
   const deltas=await row.locator('td').allTextContents();
   await row.locator('button').click();
   check(await val('delta0')===deltas[1]&&await val('delta1')===deltas[2],'swap parity');
   await click('minutesTab');
   check((await val('sheets')).includes('32.0'),'transfer minutes');
   await click('clearLock');await click('historyTab');await clean('deals');
   await page.locator('#terms summary').click();
   const old=await val('pick');await page.locator('#p1').press('ArrowRight');
   check(old!==await val('pick'),'pick slider');
   check(await count('#package option')===19,'deal count');
   await clean('terms');
   await page.locator('#dealCost summary').click();
   check((await val('dealPrices')).includes('3,354,006'),'archived charges');
   await select('package','gafford');await page.locator('#gafford summary').click();
   check((await val('capTotal')).includes('14,903,700'),'exercise');
   await select('optionHolmes','decline');
   check((await val('capTotal')).includes('27,780,480'),'decline');await clean('options');
   await click('testTab');
   for(const key of ['calibration','fitCheck','placebos','continuity','openingCheck'])await page.locator('#'+key+' summary').click();
   check((await val('calResult')).includes('76.7%')&&(await val('fitResult')).includes('4.3574')
      &&(await val('placeboText')).includes('137 of 2,000'),'evidence');
   await page.locator('#test summary').last().click();
   await clean('test');
   check((await val('postseason')).includes('15.094'),'playoffs');
   check((await val('seasonMetrics')).includes('5.165'),'season');
   if(width===375||width===1280){
     await click('labTab');
     for(const key of ['2022','2023','2024','2025','deadline']){
       await select('snapshot',key);await clean('snapshot '+key);
       if(['2023','2024'].includes(key)){
         await select('rosterMode','adjusted');check((await val('caution')).includes('possible roster members'),'opening candidates');
         await select('team0',key==='2023'?'CHI':'ATL');
         check((await val('sheets')).includes('Pregame candidate'),'opening roster');
         if(key==='2023'){
          await click('scoutTab');await select('origin','GS');await select('target','6589');await select('workload','32');
          check((await page.locator('#target option:checked').innerText()).includes('Pregame candidate'),'candidate disclosure');
          await select('rosterMode','original');
          check((await val('playerChange')).includes('Draymond Green')&&await page.locator('#workload').inputValue()==='auto','roster identity');
          await click('labTab');
         }
         await select('rosterMode','original');check(!(await val('sheets')).includes('Pregame candidate'),'back to opening');
       }
       await click('scoutTab');await clean('player '+key);await click('labTab');
     }
     await select('rosterMode','original');await select('preset','0');
     await page.locator('#send-3913220').press('Space');
     await select('rosterMode','adjusted');
     check(await page.locator('#rosterNotice').isVisible()&&(await val('rosterNotice')).includes('Removed'),'roster notice restored');
     await select('rosterMode','original');await click('scoutTab');
     await select('origin','ATL');await select('target','4397104');await select('workload','32');
     await select('rosterMode','adjusted');
     check(await page.locator('#workload').inputValue()==='auto','workload must follow player identity');
     await select('workload','28');await select('rosterMode','original');
     check(await page.locator('#workload').inputValue()==='28','keep workload for same player');
     await select('rosterMode','adjusted');await click('labTab');
     const presets=await count('#preset option')-1;
     for(let i=0;i<presets;i++){
       await select('preset',String(i));
       check(await page.locator('#warning').isHidden(),'preset '+i);
       await clean('preset '+i);
     }
     await click('historyTab');
     for(let i=0;i<19;i++){
       await select('package',{index:i});await clean('deal '+i);
     }
     await select('package','bogdanovic');await click('editDeal');
     check(await val('delta0')==='−1.29'&&await val('delta1')==='+1.34','reopen deal');
     await click('reset');
     await page.evaluate(()=>{
       const buttons=[...document.querySelectorAll('#sheets article:first-child .status')];
       for(const btn of buttons.slice(4))document.getElementById(btn.id).click();
     });
     check(await page.locator('#warning').isVisible()&&await val('delta0')==='—','insufficient rotation');
     await click('reset');check(await page.locator('#warning').isHidden(),'reset invalid state');
   }
   result.push(width);
 }
 return {widths:result,errors};
 }finally{page.off('pageerror',collect)}
}
module.exports=smoke;
if(require.main===module){
 const {chromium}=require('playwright');
 (async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.BROWSER});
  try{
   const url=process.argv[2]||require('node:url').pathToFileURL(require('path').resolve('TradeLab.html')).href;
   console.log(await smoke(await browser.newPage(),url));
  }finally{await browser.close()}
 })().catch(e=>{console.error(e);process.exitCode=1});
}
