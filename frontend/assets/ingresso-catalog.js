'use strict';
// Desenhos gerados no navegador. Só números entram no SVG: nada vindo da API é interpretado como HTML.
window.Passe=(()=>{
 const MAX=200,COLS=40;
 // Um ponto por vaga; acima de 200 lugares cada ponto passa a representar vários.
 function seats(capacity,sold){
  const cap=Math.max(0,Math.floor(Number(capacity))||0),used=Math.max(0,Number(sold)||0),dots=Math.min(MAX,cap);
  const part=used>0?Math.max(1,Math.round(used*dots/(cap||1))):0;
  return {dots,lit:!cap?0:used>=cap?dots:Math.min(dots-1,part),scale:cap>MAX?cap/MAX:1};
 }
 function map(capacity,sold){
  const {dots,lit}=seats(capacity,sold);let on='',off='';
  for(let i=0;i<dots;i++){const d=`M${i%COLS*10+5} ${Math.floor(i/COLS)*10+5}h0`;if(i<lit)on+=d;else off+=d}
  return `<svg class="seatmap" viewBox="0 0 ${COLS*10} ${Math.max(1,Math.ceil(dots/COLS))*10}" preserveAspectRatio="xMinYMin meet" aria-hidden="true"><path class="free" d="${off}"/><path class="sold" d="${on}"/></svg>`;
 }
 // Anéis segmentados derivados da semente (id ou código). Enfeite, não é código legível.
 function art(seed){
  let h=2166136261;for(const c of String(seed))h=Math.imul(h^c.codePointAt(0),16777619)>>>0;
  const rand=()=>{h=(h+0x6D2B79F5)>>>0;let t=Math.imul(h^(h>>>15),h|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296};
  let rings='';
  for(let ring=0;ring<6;ring++){
   const dash=[];let total=0;
   while(total<100){const on=2+Math.floor(rand()*17),off=1+Math.floor(rand()*7);dash.push(on,off);total+=on+off}
   rings+=`<circle class="a${Math.floor(rand()*3)}" r="${30+ring*13}" pathLength="${total}" stroke-width="${rand()<.3?8:3}" stroke-dasharray="${dash.join(' ')}" transform="rotate(${Math.floor(rand()*360)})"/>`;
  }
  return `<svg class="art" viewBox="-100 -100 200 200" aria-hidden="true"><path class="guide" d="M-100 0H100M0-100V100"/>${rings}<path class="core" d="M0-12 12 0 0 12-12 0Z"/></svg>`;
 }
 return {seats,map,art};
})();
(()=>{
 const el=id=>document.getElementById(id),board=el('catalog-grid'),dialog=el('preview-dialog'),video=el('preview-player');
 const media=[{"key":"encontro","source":"https://www.pexels.com/video/people-having-an-event-inside-the-multi-purpose-hall-4122166/","author":"Waqas Ahmad Wicky","license":"https://www.pexels.com/license/","video":"/assets/previews/encontro.mp4","poster":"/assets/previews/encontro.webp","seconds":8,"audio":{"title":"Chill Wave","artist":"Kevin MacLeod","source":"https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1600048","license":"https://creativecommons.org/licenses/by/4.0/","changes":"Trecho recortado, sincronizado, volume normalizado e fades aplicados.","start_seconds":24}},{"key":"show","source":"https://www.pexels.com/video/energetic-live-concert-with-vibrant-lighting-31540266/","author":"Milan Kiro","license":"https://www.pexels.com/license/","video":"/assets/previews/show.mp4","poster":"/assets/previews/show.webp","seconds":8,"audio":{"title":"EDM Detection Mode","artist":"Kevin MacLeod","source":"https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1500026","license":"https://creativecommons.org/licenses/by/4.0/","changes":"Trecho recortado, sincronizado, volume normalizado e fades aplicados.","start_seconds":48}},{"key":"esporte","source":"https://www.pexels.com/video/exciting-marathon-event-with-diverse-participants-28681764/","author":"Miguel Guerra","license":"https://www.pexels.com/license/","video":"/assets/previews/esporte.mp4","poster":"/assets/previews/esporte.webp","seconds":6,"audio":{"title":"Electrodoodle","artist":"Kevin MacLeod","source":"https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1200079","license":"https://creativecommons.org/licenses/by/4.0/","changes":"Trecho recortado, sincronizado, volume normalizado e fades aplicados.","start_seconds":32}},{"key":"palestra","source":"https://www.pexels.com/video/public-speaker-17017674/","author":"Max Medyk","license":"https://www.pexels.com/license/","video":"/assets/previews/palestra.mp4","poster":"/assets/previews/palestra.webp","seconds":6,"audio":{"title":"Tech Live","artist":"Kevin MacLeod","source":"https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1700030","license":"https://creativecommons.org/licenses/by/4.0/","changes":"Trecho recortado, sincronizado, volume normalizado e fades aplicados.","start_seconds":18}}];
 let data=[],admin=false,period='all',limit=6,active=null,opener=null,failed=false,loaded=false;
 const make=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
 const norm=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
 const dateOf=(s,options)=>new Date(s+'T12:00:00').toLocaleDateString('pt-BR',options);
 const today=()=>new Date().toLocaleDateString('sv-SE',{timeZone:'America/Sao_Paulo'});
 const count=n=>Number(n).toLocaleString('pt-BR');
 const serial=e=>'Nº '+String(e.id).padStart(4,'0');
 function pick(e){
  const n=norm(e.nome);
  const key=/show|musica|festival|concert|rock|festa/.test(n)?'show':/esporte|corrida|maratona/.test(n)?'esporte':/tecnologia|palestra|conferencia|seminario|workshop/.test(n)?'palestra':/encontro|networking|estudantes/.test(n)?'encontro':null;
  return media.find(x=>x.key===key)||media[(Math.max(0,Number(e.id||0)-1))%media.length]||media[0];
 }
 function manage(e){
  const sel=el('event-select');
  if(![...sel.options].some(x=>x.value===String(e.id)))return;
  sel.value=e.id;sel.dispatchEvent(new Event('change'));el('central').scrollIntoView({behavior:'auto'});sel.focus({preventScroll:true});
 }
 function open(e,m,button){
  active=e;opener=button;el('preview-title').textContent=e.nome;el('preview-error').textContent='';
  el('preview-source').href=m.source;el('preview-source').textContent=m.author+' / Pexels';
  video.poster=m.poster;video.src=m.video+'?v=music4';
  el('music-source').href=m.audio.source;el('music-source').textContent=m.audio.title+' — '+m.audio.artist;
  video.muted=false;video.volume=.55;dialog.showModal();
  video.play().catch(()=>{el('preview-error').textContent='Toque em reproduzir para iniciar o vídeo.'});
 }
 function meter(e){
  const cap=Number(e.capacidade)||0,sold=Number(e.vendidos)||0,ratio=cap?Math.min(100,Math.max(0,100*sold/cap)):0;
  const full=cap>0&&sold>=cap,ended=e.data<today(),free=Math.max(0,cap-sold);
  const box=make('div','lotacao'+(full?' cheia':ratio>=80?' quase':''));
  box.setAttribute('role','meter');box.setAttribute('aria-label','Lotação de '+e.nome);
  box.setAttribute('aria-valuemin','0');box.setAttribute('aria-valuemax','100');box.setAttribute('aria-valuenow',String(Math.floor(ratio)));
  box.setAttribute('aria-valuetext',sold+' de '+cap+' vendidos');
  const text=make('div','lotacao-texto');
  text.append(make('strong','',count(sold)+' de '+count(cap)+' vendidos'),make('span','',ended?'Encerrado':full?'Lotado':free===1?'Última vaga':count(free)+' livres'));
  const map=make('div');map.innerHTML=window.Passe.map(cap,sold);
  box.append(text,map);
  const {scale}=window.Passe.seats(cap,sold);
  if(scale>1)box.append(make('small','lotacao-escala','1 ponto ≈ '+scale.toLocaleString('pt-BR',{maximumFractionDigits:1})+' lugares'));
  return box;
 }
 function pass(){
  const e=data.filter(x=>x.ativo!==false&&x.data>=today()).sort((a,b)=>a.data.localeCompare(b.data))[0];
  el('next-number').textContent=e?serial(e):'Nº —';
  el('next-name').textContent=e?e.nome:failed?'Servidor indisponível':loaded?'Nenhum evento futuro':'Carregando…';
  el('next-date').textContent=e?dateOf(e.data,{day:'2-digit',month:'long',year:'numeric'}):'';
  el('next-art').innerHTML=window.Passe.art(e?'evento-'+e.id:'vazio');
  el('next-meter').replaceChildren(...(e?[meter(e)]:[]));
 }
 // Leitura geral: somas dos mesmos eventos listados no painel.
 function hud(){
  const ok=loaded&&!failed,list=data.filter(e=>e.ativo!==false),sum=key=>list.reduce((total,e)=>total+(Number(e[key])||0),0);
  const seats=sum('capacidade'),sold=sum('vendidos');
  el('hud-events').textContent=ok?count(list.length):'—';
  el('hud-seats').textContent=ok?count(seats):'—';
  el('hud-sold').textContent=ok?count(sold):'—';
  el('hud-free').textContent=ok?count(Math.max(0,seats-sold)):'—';
  el('hud-time').textContent=ok?new Date().toLocaleTimeString('pt-BR',{timeZone:'America/Sao_Paulo'}):'—';
 }
 function row(e){
  const m=pick(e),item=make('article','row');
  const when=make('div','row-when');
  when.append(make('strong','',dateOf(e.data,{day:'2-digit'})),make('span','',dateOf(e.data,{month:'short'}).replace('.','')+' '+String(e.data).slice(0,4)));
  const cover=make('button','event-cover');cover.type='button';cover.setAttribute('aria-label','Assistir prévia ilustrativa de '+e.nome);
  const img=make('img');img.src=m.poster;img.alt='';img.loading='lazy';cover.append(img,make('span','event-play'));
  cover.addEventListener('click',()=>open(e,m,cover));
  const name=make('div','row-name'),info=make('p');
  info.append(make('span','event-serial',serial(e)));
  if(e.local)info.append(make('span','',e.local));
  if(e.preco!==undefined&&e.preco!==null)info.append(make('span','',Number(e.preco)>0?'R$ '+String(e.preco).replace('.',','):'Gratuito'));
  name.append(make('h3','',e.nome),info);
  const act=make('div','row-act'),button=make('button','',admin?'Gerenciar':'Ver ingresso');
  button.type='button';button.setAttribute('aria-label',(admin?'Gerenciar ':'Ver ingresso de ')+e.nome);button.addEventListener('click',()=>manage(e));act.append(button);
  item.append(when,cover,name,meter(e),act);
  return item;
 }
 function render(){
  pass();hud();board.replaceChildren();
  if(!loaded&&!failed){board.append(make('p','','Carregando eventos…'));return}
  if(failed){board.append(make('p','','Não foi possível carregar os eventos. Atualize a página para tentar novamente.'));el('catalog-more').hidden=true;return}
  const q=norm(el('catalog-search').value);
  const list=data.filter(e=>e.ativo!==false&&norm(e.nome).includes(q)&&(period==='all'||(e.data&&e.data>=today())));
  for(const e of list.slice(0,limit))board.append(row(e));
  el('preview-manage').textContent=admin?'Abrir evento na central':'Comprar ou ver ingresso';
  if(!list.length)board.append(make('p','','Nenhum evento encontrado.'));
  el('catalog-more').hidden=list.length<=limit;
 }
 window.addEventListener('ingresso:catalog',e=>{data=e.detail.events;admin=e.detail.admin;loaded=true;failed=false;render()});
 window.addEventListener('ingresso:catalog-error',()=>{data=[];failed=true;render()});
 render();
 el('catalog-search').addEventListener('input',()=>{limit=6;render()});
 document.querySelectorAll('[data-period]').forEach(b=>b.addEventListener('click',()=>{period=b.dataset.period;limit=6;document.querySelectorAll('[data-period]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render()}));
 el('catalog-more').addEventListener('click',()=>{limit+=6;render()});
 el('preview-close').addEventListener('click',()=>dialog.close());
 el('preview-manage').addEventListener('click',()=>{const e=active;dialog.close();manage(e)});
 dialog.addEventListener('close',()=>{video.pause();video.removeAttribute('src');video.load();if(opener?.isConnected)opener.focus({preventScroll:true})});
 video.addEventListener('error',()=>{if(dialog.open)el('preview-error').textContent='Não foi possível carregar a prévia. Tente novamente.'});
 document.addEventListener('visibilitychange',()=>{if(document.hidden)video.pause()});
})();
