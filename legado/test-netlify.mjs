import assert from "node:assert/strict";
import handler from "./netlify/functions/api.mjs";
const kind=process.argv[2];
async function req(path,method="GET",body){
 const r=await handler(new Request("https://demo.invalid/api"+path,{method,body:body===undefined?undefined:JSON.stringify(body)}));
 return {status:r.status,data:await r.json()};
}
const tag=Date.now().toString().slice(-9);
assert.equal((await req("/status")).status,200);
const qs=await req("/consultas");assert(qs.data.length>=15);
for(const x of qs.data){const r=await req("/consultas/"+x.id);assert.equal(r.status,200,JSON.stringify(r))}
assert.equal((await req("/consultas/999")).status,404);
assert.equal((await req("/indicadores")).status,200);
if(kind==="cineluz-t10"){
 assert.equal((await req("/programacao")).status,200);
 assert.equal((await req("/clientes","POST",{cpf:"98"+tag,nome:"QA",email:"real@other.com",nascimento:"1990-01-01"})).status,422);
 const c=await req("/clientes","POST",{cpf:"98"+tag,nome:"QA Serverless",email:"serverless"+tag+"@example.test",nascimento:"1990-01-01"});assert.equal(c.status,201,JSON.stringify(c));
 const x={cliente_id:c.data.id,sessao_id:2,assento:"QS"+tag,tipo:"MEIA"};
 assert.equal((await req("/vendas","POST",x)).status,201);
 assert.equal((await req("/vendas","POST",x)).status,409);
}else{
 assert.equal((await req("/eventos/")).status,200);
 assert.equal((await req("/participantes/","POST",{nome:"QA",email:"real@other.com"})).status,422);
 const e=await req("/eventos/","POST",{nome:"QA Serverless",data:"2026-12-15",capacidade:1});assert.equal(e.status,201,JSON.stringify(e));
 const p=await req("/participantes/","POST",{nome:"QA Serverless",email:"serverless"+tag+"@example.test"});assert.equal(p.status,201,JSON.stringify(p));
 const x={participante_id:p.data.id};
 const t=await req("/ingressos/evento/"+e.data.id,"POST",x);assert.equal(t.status,201,JSON.stringify(t));
 assert.equal((await req("/ingressos/evento/"+e.data.id,"POST",x)).status,409);
 assert.equal((await req("/ingressos/"+t.data.id+"/usar","PATCH")).status,200);
 assert.equal((await req("/ingressos/"+t.data.id+"/usar","PATCH")).status,409);
}
console.log(kind,"serverless API: status, all SQL queries, validation and business flows PASS");
process.exit(0);
