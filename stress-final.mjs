import assert from 'node:assert/strict';
import pg from 'pg';
import handler from './netlify/functions/api.mjs';
import fs from 'node:fs';
const cine=process.argv[2]==='cineluz-t10';
const db=new pg.Pool({connectionString:process.env.DATABASE_URL,max:4});
const query=async(s,p=[]) => (await db.query(s,p)).rows;
const tag=Date.now().toString().slice(-8);
const times=[];const counts={};let unexpected=0;
async function request(path,method='GET',body,expected=[200]){
 const t=performance.now();
 const r=await handler(new Request('https://local-qa.invalid/api'+path,{method,body:body===undefined?undefined:JSON.stringify(body)}));
 const data=await r.json();times.push(performance.now()-t);counts[r.status]=(counts[r.status]||0)+1;
 if(!expected.includes(r.status)){unexpected++;throw Error(path+' unexpected '+r.status+' '+JSON.stringify(data))}
 return {status:r.status,data};
}
async function batch(n,concurrency,fn){let next=0;return Promise.all(Array.from({length:concurrency},async()=>{while(next<n){const i=next++;await fn(i)}}))}
const start=performance.now();
try {
 // Fresh fixture in dedicated QA database only.
 let sid,pids;
 if(cine){
  sid=(await query("INSERT INTO sessao(filme_id,cinema_id,sala_numero,data,hora,preco_base) VALUES(1,1,2,current_date+100,'22:15',20) RETURNING id"))[0].id;
  await query("UPDATE sala SET capacidade=25 WHERE cinema_id=1 AND numero=2");
  pids=(await query("SELECT id FROM cliente ORDER BY id")).map(x=>x.id);
 }else{
  sid=(await request('/eventos/','POST',{nome:'Stress '+tag,data:'2027-12-01',capacidade:25},[201])).data.id;
  pids=(await query("INSERT INTO participantes(nome,email) SELECT 'Stress '||g,'stress'||g||$1||'@example.test' FROM generate_series(1,150)g RETURNING id",[tag])).map(x=>x.id);
 }
 let accepted=0,conflict=0;
 await batch(160,32,async i=>{
  const r=await request(cine?'/vendas':'/ingressos/evento/'+sid,'POST',cine?{cliente_id:pids[i%pids.length],sessao_id:sid,assento:'S'+(i+1),tipo:'INTEIRA'}:{participante_id:pids[i%pids.length]},[201,409]);
  if(r.status===201)accepted++;else conflict++;
 });
 assert.equal(accepted,25);assert.equal(conflict,135);
 const rows=await query(cine?'SELECT id,assento FROM ingresso WHERE sessao_id=$1':'SELECT id,participante_id FROM ingressos WHERE evento_id=$1',[sid]);
 assert.equal(rows.length,25);
 assert.equal(new Set(rows.map(x=>cine?x.assento:x.participante_id)).size,25);
 // Same ticket/seat targeted concurrently.
 let one=0;
 if(cine){
  const sid2=(await query("INSERT INTO sessao(filme_id,cinema_id,sala_numero,data,hora,preco_base) VALUES(1,1,2,current_date+101,'22:15',20) RETURNING id"))[0].id;
  await batch(80,32,async i=>{const r=await request('/vendas','POST',{cliente_id:pids[i],sessao_id:sid2,assento:'A1',tipo:'MEIA'},[201,409]);if(r.status===201)one++});
 }else{
  await batch(80,32,async()=>{const r=await request('/ingressos/'+rows[0].id+'/usar','PATCH',undefined,[200,409]);if(r.status===200)one++});
 }
 assert.equal(one,1);
 // Mixed read load, all predefined SQL routes exercised repeatedly.
 const qs=(await request('/consultas')).data;
 const paths=['/status','/indicadores','/consultas',cine?'/programacao':'/eventos/',...qs.map(q=>'/consultas/'+q.id)];
 await batch(1000,32,i=>request(paths[i%paths.length]));
 // Invalid inputs, malformed types, SQL injection-like text rejected or safely parameterized.
 const invalid=cine?[
 ['/vendas',{cliente_id:0,sessao_id:sid,assento:'A1'}],['/vendas',{cliente_id:1,sessao_id:sid,assento:"A1'; DROP TABLE ingresso;--"}],
 ['/clientes',{cpf:'bad',nome:'QA',email:'x@example.test',nascimento:'1990-01-01'}],['/clientes',{cpf:'99999999999',nome:'QA',email:'real@other.com',nascimento:'1990-01-01'}]
 ]:[
 ['/eventos/',{nome:'QA',data:'2027-01-01',capacidade:0}],['/eventos/',{nome:'QA',data:'invalid',capacidade:1}],['/participantes/',{nome:'QA',email:'real@other.com'}],['/ingressos/evento/'+sid,{participante_id:0}]
 ];
 await batch(160,32,i=>request(invalid[i%invalid.length][0],'POST',invalid[i%invalid.length][1],[422]));
 const sorted=times.sort((a,b)=>a-b);
 const result={project:process.argv[2],environment:'Docker PostgreSQL 16 isolated, direct serverless handler',requests:times.length,concurrency:32,statusCounts:counts,unexpected,capacity:{attempts:160,sales:accepted,blocked:conflict},sameSeatOrCheckin:{attempts:80,accepted:one},p95ms:Math.round(sorted[Math.floor(sorted.length*.95)]),maxMs:Math.round(sorted.at(-1)),durationSeconds:Math.round((performance.now()-start)/100)/10,status:'PASS'};
 console.log(JSON.stringify(result));fs.writeFileSync('qa_stress_final.json',JSON.stringify(result,null,2));
}catch(e){console.error(e);process.exitCode=1}finally{await db.end();setTimeout(()=>process.exit(process.exitCode||0),50)}
