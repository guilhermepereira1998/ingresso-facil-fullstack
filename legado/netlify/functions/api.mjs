import pg from "pg";
import {getConnectionString} from "@netlify/database";
import {queries} from "../lib/queries.mjs";
import {routes} from "../lib/routes.mjs";
let pool;
pg.types.setTypeParser(1082,v=>v);
pg.types.setTypeParser(1114,v=>v);
function db(){
 if(!pool)pool=new pg.Pool({connectionString:process.env.DATABASE_URL||getConnectionString(),max:3,connectionTimeoutMillis:5000,statement_timeout:8000,idleTimeoutMillis:10000});
 return pool;
}
export class HttpError extends Error{constructor(status,message){super(message);this.status=status}}
export const q=async(sql,params=[],one=false)=>{
 const r=await db().query(sql,params);if(one&&!r.rows.length)throw new HttpError(404,"Registro inexistente");return one?r.rows[0]:r.rows;
};
export function reply(data,status=200){return new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}})}
export function text(v,max=120,min=2){if(typeof v!=="string"||v.trim().length<min||v.trim().length>max)throw new HttpError(422,"Texto invalido");return v.trim()}
export function id(v){if(!Number.isSafeInteger(v)||v<=0||v>2147483647)throw new HttpError(422,"Identificador invalido");return v}
export function email(v){v=text(v,255,3).toLowerCase();if(!/^[a-z0-9._+-]+@example\.(test|com|org|net)$/.test(v))throw new HttpError(422,"Use somente e-mail ficticio @example.test");return v}
export function day(v){if(typeof v!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(v))throw new HttpError(422,"Data invalida");return v}
export function number(v){if(typeof v!=="number"||!Number.isFinite(v)||v<0||v>99999999)throw new HttpError(422,"Valor invalido");return v}
export async function body(req){const t=await req.text();if(t.length>16384)throw new HttpError(413,"Solicitacao muito grande");let v;try{v=JSON.parse(t)}catch{throw new HttpError(422,"JSON invalido")}if(!v||Array.isArray(v)||typeof v!=="object")throw new HttpError(422,"Objeto esperado");return v}
export default async function handler(req){
 try{
  const path=new URL(req.url).pathname.replace(/^\/api/,"").replace(/\/+$/,"")||"/";
  if(req.method==="GET"&&path==="/status")return reply({status:"ok",database:(await q("SELECT version() versao",[],true)).versao});
  if(req.method==="GET"&&path==="/consultas")return reply(queries.map((x,i)=>({id:i+1,...x})));
  const m=path.match(/^\/consultas\/(\d+)$/);
  if(req.method==="GET"&&m){const x=queries[Number(m[1])-1];if(!x)throw new HttpError(404,"Consulta inexistente");return reply({...x,resultado:await q(x.sql)})}
  return await routes(req,path);
 }catch(e){
  if(e instanceof HttpError)return reply({detail:e.message},e.status);
  if(["23505","23503","23514","40001","40P01"].includes(e.code))return reply({detail:"Regra de integridade violada: duplicidade, lotacao ou referencia invalida"},409);
  if(["22007","22008","22P02","23502","22001"].includes(e.code))return reply({detail:"Dados invalidos"},422);
  console.error("API failure",e.code||e.name);return reply({detail:"Servico temporariamente indisponivel"},503);
 }
}
export const config={path:"/api/*"};
