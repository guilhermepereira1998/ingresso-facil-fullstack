'use strict';
// "Por dentro do sistema": traçado animado, leituras reais da API, simulação da última vaga e o passe 3D.
(()=>{
 const $=id=>document.getElementById(id);
 const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 const later=(timers,ms,work)=>{if(reduced)work();else timers.push(setTimeout(work,ms))};

 // ---------- traçado ----------
 const nodes=[...document.querySelectorAll('#rota li')];
 let traceTimers=[];
 // Leituras (GET) não passam pela regra de venda: o nó fica tracejado.
 function trace(reading){
  traceTimers.forEach(clearTimeout);traceTimers=[];
  nodes.forEach(n=>n.classList.remove('on','skipped'));
  nodes.forEach((n,i)=>later(traceTimers,i*220,()=>n.classList.add(reading&&n.dataset.node==='regra'?'skipped':'on')));
 }
 if('IntersectionObserver' in window&&!reduced){
  const seen=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){seen.disconnect();trace(false)}},{threshold:.5});
  seen.observe($('rota'));
 }

 // ---------- chamadas reais ----------
 const button=$('probe-run'),base=String(window.INGRESSO_API_BASE||'').replace(/\/$/,'');
 async function probe(path,id){
  const status=$(id+'-status'),body=$(id+'-body');
  status.textContent='Consultando…';body.textContent='';
  const start=performance.now(),elapsed=()=>Math.round(performance.now()-start)+' ms';
  try{
   const response=await fetch(base+path,{cache:'no-store',signal:AbortSignal.timeout(15000)});
   const text=await response.text();
   status.textContent=`HTTP ${response.status} em ${elapsed()}`;
   let shown=text;
   try{shown=JSON.stringify(JSON.parse(text),null,2)}catch{}
   // textContent: o conteúdo da API nunca é interpretado como HTML.
   body.textContent=shown.length>600?shown.slice(0,600)+'\n…':shown;
  }catch{status.textContent=`Sem resposta após ${elapsed()}`;body.textContent='Não foi possível conectar à API.'}
 }
 button.addEventListener('click',async()=>{
  if(button.disabled)return;
  button.disabled=true;trace(true);
  await Promise.all([probe('/saude','probe-health'),probe('/eventos','probe-events')]);
  button.disabled=false;
 });

 // ---------- disputa da última vaga (simulação, sem rede) ----------
 const run=$('race-run'),race=$('race');
 let raceTimers=[],first='a';
 function buyer(id,state,code,text){
  $('buyer-'+id).className='buyer'+(state?' '+state:'');
  $('race-'+id+'-status').textContent=code;$('race-'+id+'-text').textContent=text;
 }
 run.addEventListener('click',()=>{
  if(run.disabled)return;
  const winner=first,loser=winner==='a'?'b':'a';first=loser;
  raceTimers.forEach(clearTimeout);raceTimers=[];
  run.disabled=true;race.dataset.step='0';$('race-seat').classList.remove('taken');
  $('race-count').textContent='vendidos 99 de capacidade 100';
  $('race-log').textContent='Os dois pedidos saem juntos.';
  ['a','b'].forEach(id=>buyer(id,'','...','Aguardando.'));
  later(raceTimers,150,()=>{race.dataset.step='1';['a','b'].forEach(id=>buyer(id,'','...','Pedido enviado.'))});
  later(raceTimers,1100,()=>{
   race.dataset.step='2';$('race-seat').classList.add('taken');$('race-count').textContent='vendidos 100 de capacidade 100';
   buyer(winner,'win','201','Ingresso emitido. O UPDATE mudou 1 linha.');
   $('race-log').textContent=`O banco atendeu o comprador ${winner.toUpperCase()} primeiro.`;
  });
  later(raceTimers,2100,()=>{
   race.dataset.step='3';buyer(loser,'lose','400','Ingressos esgotados. O UPDATE mudou 0 linhas.');
   $('race-log').textContent=`Comprador ${winner.toUpperCase()} recebeu 201 e comprador ${loser.toUpperCase()} recebeu 400. A lotação continua em 100.`;
   run.disabled=false;run.textContent='Rodar de novo';
  });
 });

 // ---------- passe 3D acompanha o ponteiro ----------
 const pass=$('pass'),hero=pass.closest('.hero');
 if(!reduced&&window.matchMedia('(pointer: fine)').matches){
  hero.addEventListener('pointermove',e=>{
   const box=pass.parentElement.getBoundingClientRect(),clamp=v=>Math.max(-1,Math.min(1,v));
   const x=clamp((e.clientX-box.left-box.width/2)/box.width),y=clamp((e.clientY-box.top-box.height/2)/box.height);
   pass.style.setProperty('--ry',(x*11).toFixed(2)+'deg');pass.style.setProperty('--rx',(-y*9).toFixed(2)+'deg');
  });
  hero.addEventListener('pointerleave',()=>{pass.style.setProperty('--ry','0deg');pass.style.setProperty('--rx','0deg')});
 }
})();
