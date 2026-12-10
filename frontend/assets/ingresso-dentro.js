'use strict';
// "Por dentro do sistema": chama a API de verdade e mostra status, tempo e um trecho da resposta.
(()=>{
 const button=document.getElementById('probe-run'),base=String(window.INGRESSO_API_BASE||'').replace(/\/$/,'');
 async function probe(path,id){
  const status=document.getElementById(id+'-status'),body=document.getElementById(id+'-body');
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
  button.disabled=true;
  await Promise.all([probe('/saude','probe-health'),probe('/eventos','probe-events')]);
  button.disabled=false;
 });
})();
