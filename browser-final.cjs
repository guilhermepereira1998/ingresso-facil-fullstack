const { chromium } = require('/opt/web/node_modules/playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
(async()=>{
 const kind=process.argv[2], url='http://web:8000', browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const p=await browser.newPage({viewport:{width:1440,height:900}}); const errors=[],bad=[],steps=[];
 p.on('pageerror',e=>errors.push(e.message)); p.on('response',r=>{if(r.status()>=400&&!r.url().includes('/api/'))bad.push(r.status()+' '+r.url())});
 const tag=Date.now().toString().slice(-9);
 const capture=async(n)=>{await p.screenshot({path:'/qa/'+kind+'-'+n+'.png',fullPage:true})};
 try{
  await p.goto(url,{waitUntil:'domcontentloaded'}); await p.waitForLoadState('networkidle');
  if(kind==='cineluz-t10'){
   await p.waitForFunction(()=>document.querySelector('#session').options.length>0);
   await p.locator('#name').fill('QA Browser '+tag); await p.locator('#cpf').fill('98'+tag); await p.locator('#email').fill('qa'+tag+'@example.test'); await p.locator('#birth').fill('1990-01-01');
   await p.locator('#new-customer button').click(); await p.waitForFunction(()=>document.querySelector('#message').textContent.includes('concluida'));
   await p.locator('#customer').selectOption({label:'QA Browser '+tag}); await p.locator('#session').selectOption('2'); await p.locator('#seat').fill('QA'+tag);
   const sale=p.waitForResponse(r=>r.url().endsWith('/api/vendas')&&r.request().method()==='POST'); await p.locator('#sale button').click(); assert.equal((await sale).status(),201); steps.push('cadastro e venda');
   await p.locator('#sale button').waitFor({state:'visible'}); const dup=p.waitForResponse(r=>r.url().endsWith('/api/vendas')&&r.request().method()==='POST'); await p.locator('#sale button').click(); assert.equal((await dup).status(),409);steps.push('assento duplicado rejeitado');
  }else{
   await p.waitForFunction(()=>document.querySelector('#event-select')?.options.length>0);
   await p.locator('#new-event').click(); await p.locator('#event-name').fill('QA Browser '+tag); await p.locator('#event-day').fill('2026-12-15'); await p.locator('#event-capacity').fill('1');
   let req=p.waitForResponse(r=>r.url().endsWith('/api/eventos/')&&r.request().method()==='POST'); await p.locator('#event-form button[type=submit]').click(); assert.equal((await req).status(),201); await p.waitForFunction(x=>document.querySelector('#event-select').selectedOptions[0]?.textContent.includes(x),tag);
   await p.locator('#new-participant').click(); await p.locator('#participant-name').fill('QA Browser '+tag); await p.locator('#participant-email').fill('qa'+tag+'@example.test');
   req=p.waitForResponse(r=>r.url().endsWith('/api/participantes/')&&r.request().method()==='POST'); await p.locator('#participant-form button[type=submit]').click(); assert.equal((await req).status(),201); await p.waitForFunction(()=>!document.querySelector('#participant-dialog').open);
   await p.locator('#new-ticket').click(); await p.locator('#sale-participant').selectOption({label:'QA Browser '+tag});
   req=p.waitForResponse(r=>r.url().includes('/api/ingressos/evento/')&&r.request().method()==='POST');await p.locator('#confirm-sale').click(); assert.equal((await req).status(),201);await p.waitForFunction(()=>document.querySelector('#ticket-dialog').open);
   req=p.waitForResponse(r=>r.url().endsWith('/usar')&&r.request().method()==='PATCH');await p.locator('#use-ticket').click();assert.equal((await req).status(),200); await p.waitForFunction(()=>document.querySelector('#use-ticket').disabled);steps.push('evento, participante, emissao e checkin');
   await capture('original');await p.goto(url+'/academico.html',{waitUntil:'networkidle'});
  }
  await p.waitForFunction(()=>document.querySelector('#query').options.length>=15);
  await p.locator('#query').selectOption('1');await p.locator('#run-query').click();await p.waitForFunction(()=>document.querySelector('#sql').textContent.includes('SELECT'));steps.push('consulta real');
  for(const f of ['01_der.pdf','02_normalizacao.pdf','03_ddl.sql','04_dml.sql','05_consultas.sql','entrega.zip']){const r=await p.request.get(url+'/entrega/'+f);assert.equal(r.status(),200,f)}steps.push('seis arquivos para download');
  await capture('desktop');await p.setViewportSize({width:390,height:844});await p.waitForTimeout(300);await capture('mobile');
  const overflow=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2); if(overflow)throw Error('Overflow horizontal');
  assert.deepEqual(errors,[]);assert.deepEqual(bad,[]);steps.push('desktop/mobile sem erros de pagina ou assets');
  fs.writeFileSync('/qa/'+kind+'-browser.json',JSON.stringify({status:'PASS',steps,errors,bad},null,2)); console.log(kind,JSON.stringify(steps));
 }catch(e){console.error(kind,e,errors,bad);await capture('failure').catch(()=>{});fs.writeFileSync('/qa/'+kind+'-browser.json',JSON.stringify({status:'FAIL',steps,error:String(e),errors,bad},null,2));process.exitCode=1}
 finally{await browser.close()}
})();