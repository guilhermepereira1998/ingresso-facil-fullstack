import {q,reply,HttpError,text,id,email,day,number,body} from "../functions/api.mjs";
const resources={
 categorias_evento:["nome","pai_id"],locais:["nome","rua","numero","bairro","cidade","capacidade"],
 organizadores:["nome","email"],evento_organizador:["evento_id","organizador_id","papel"],
 lotes:["evento_id","id","nome","preco"],telefones:["participante_id","telefone"],
 pagamentos:["ingresso_id","forma","valor"],parcelas:["pagamento_id","numero","valor","vencimento","pago"]
};
export async function routes(req,path){
 const g=req.method==="GET",p=req.method==="POST";
 if(g&&path==="/eventos")return reply(await q("SELECT * FROM eventos ORDER BY id LIMIT 1000"));
 if(g&&path==="/participantes")return reply(await q("SELECT * FROM participantes ORDER BY id LIMIT 1000"));
 if(g&&path==="/ingressos")return reply(await q("SELECT * FROM vw_ingressos ORDER BY id LIMIT 5000"));
 if(g&&path==="/indicadores")return reply(await q("SELECT * FROM vw_eventos ORDER BY id"));
 if(p&&path==="/eventos"){const x=await body(req);return reply(await q("INSERT INTO eventos(nome,data,capacidade,categoria_id,local_id) VALUES($1,$2,$3,$4,$5) RETURNING *",[text(x.nome),day(x.data),id(x.capacidade),id(x.categoria_id??1),id(x.local_id??1)],true),201)}
 if(p&&path==="/participantes"){const x=await body(req);return reply(await q("INSERT INTO participantes(nome,email) VALUES($1,$2) RETURNING *",[text(x.nome),email(x.email)],true),201)}
 let m=path.match(/^\/ingressos\/evento\/(\d+)$/);
 if(p&&m){const x=await body(req);const event=id(Number(m[1]));return reply(await q("INSERT INTO ingressos(evento_id,participante_id,lote_id,valor) SELECT $1,$2,l.id,l.preco FROM lotes l WHERE l.evento_id=$1 AND (($3::int IS NULL AND l.nome='Geral') OR l.id=$3) RETURNING *,false utilizado",[event,id(x.participante_id),x.lote_id==null?null:id(x.lote_id)],true),201)}
 m=path.match(/^\/ingressos\/(\d+)\/usar$/);
 if(req.method==="PATCH"&&m)return reply(await q("INSERT INTO checkins(ingresso_id) VALUES($1) RETURNING ingresso_id,registrado_em,true utilizado",[id(Number(m[1]))],true));
 m=path.match(/^\/cadastros\/([a-z_]+)$/);
 if(m&&Object.hasOwn(resources,m[1])){
  const name=m[1];if(g)return reply(await q("SELECT * FROM "+name+" LIMIT 500"));
  if(p){const x=await body(req),allowed=resources[name],cols=allowed.filter(k=>Object.hasOwn(x,k));if(!cols.length||Object.keys(x).some(k=>!allowed.includes(k)))throw new HttpError(422,"Campos invalidos");
   const values=cols.map(k=>{const v=x[k];if(k==="email")return email(v);if(k==="pago"){if(typeof v!=="boolean")throw new HttpError(422,"Booleano invalido");return v}if(k==="vencimento")return day(v);if(k==="valor"||k==="preco")return number(v);if(k==="pai_id"&&v===null)return null;if(k.endsWith("_id")||k==="id"||k==="capacidade"||(k==="numero"&&name==="parcelas"))return id(v);return text(v,120,1)});
   return reply(await q("INSERT INTO "+name+"("+cols.join(",")+") VALUES("+cols.map((_,i)=>"$"+(i+1)).join(",")+") RETURNING *",values,true),201);
  }
 }
 throw new HttpError(404,"Rota inexistente");
}
