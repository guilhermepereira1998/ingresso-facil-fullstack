'use strict';
const $=id=>document.getElementById(id);
let events=[],participants=[],tickets=[],selectedEvent=null,filter='todos',selectedTicket=null,toastTimer;
const apiBase=(window.INGRESSO_API_BASE || '/api').replace(/\/$/,'');
async function api(path,method='GET',data){
 let response; try { response=await fetch(apiBase+path,{method,headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined,cache:'no-store',signal:AbortSignal.timeout(15000)}); } catch {throw new Error('Não foi possível conectar à API. Verifique se o servidor está ligado.');}
 let result; try {result=await response.json()} catch {throw new Error('A API retornou uma resposta inválida.');}
 if(!response.ok){let detail=result.detail;throw new Error(typeof detail==='string'?detail:'Não foi possível concluir a operação.');}return result;
}
const isolatedPreview=location.hostname.endsWith('--ingressofacil.netlify.app');
async function refreshData(){
 if(isolatedPreview){
  $('event-date').textContent='Modo de avaliação visual — gestão disponível na versão oficial.';
  $('event-select').innerHTML='<option>Prévia visual</option>';
  for(const id of ['event-select','new-ticket','new-event','new-participant','reset','search'])$(id).disabled=true;
  $('tickets').innerHTML='<tr><td colspan="5">A gestão de dados está desativada nesta prévia.</td></tr>';
  document.querySelectorAll('.filter').forEach(b=>b.disabled=true);
  return false;
 }

 try {const [e,p,t]=await Promise.all([api('/eventos/'),api('/participantes/'),api('/ingressos/')]); events=e;participants=p;tickets=t;if(!events.some(x=>x.id===selectedEvent))selectedEvent=events[0]?.id??null;render();window.dispatchEvent(new CustomEvent("ingresso:catalog",{detail:{events:[...events],tickets:[...tickets]}}));return true;}
 catch(e){$('event-date').textContent='Servidor indisponível';$('new-ticket').disabled=true;$('tickets').innerHTML='<tr><td colspan="5">Não foi possível carregar os dados. Confira a conexão com a API.</td></tr>';notify(e.message);window.dispatchEvent(new CustomEvent('ingresso:catalog-error'));return false;}
}
const esc=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const normalize=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const statusMarkup=used=>`<span class="pill ${used?'done':''}">${used?'Utilizado':'Não utilizado'}</span>`;
const currentEvent=()=>events.find(e=>e.id===selectedEvent);
const eventTickets=()=>tickets.filter(t=>t.evento_id===selectedEvent);
const participantOf=t=>participants.find(p=>p.id===t.participante_id)||{nome:'Participante não encontrado',email:''};
const dateLabel=date=>new Intl.DateTimeFormat('pt-BR',{day:'2-digit',month:'long',year:'numeric'}).format(new Date(date+'T12:00:00'));
function notify(message){window.dispatchEvent(new CustomEvent('ingresso:notice',{detail:message}));$('toast').textContent=message;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').textContent='',4200)}
function nextId(items){return Math.max(0,...items.map(x=>x.id))+1}
function createCode(){const a=crypto.getRandomValues(new Uint8Array(16));a[6]=(a[6]&15)|64;a[8]=(a[8]&63)|128;const h=Array.from(a,x=>x.toString(16).padStart(2,'0')).join('');return `${h.slice(0,8)}-${h.slice(8,12)}-${h.slice(12,16)}-${h.slice(16,20)}-${h.slice(20)}`}
function render(){
 updatePremiumMetrics();
 const event=currentEvent();
 if(!event){$('event-select').innerHTML='<option>Nenhum evento cadastrado</option>';$('event-date').textContent='Cadastre um evento para começar';['stat-capacity','stat-sold','stat-available','stat-used','count-all','count-open','count-done'].forEach(id=>$(id).textContent='0');$('tickets').innerHTML='<tr><td colspan="5">Nenhum evento cadastrado.</td></tr>';$('new-ticket').disabled=true;$('result-summary').textContent='0 ingressos';$('capacity-summary').textContent='';return;}
 const all=eventTickets(),available=event.capacidade-all.length,used=all.filter(t=>t.utilizado).length,term=normalize($('search').value.trim());
 $('event-select').innerHTML=events.map(e=>`<option value="${e.id}">${esc(e.nome)}</option>`).join('');$('event-select').value=selectedEvent;$('event-date').textContent=dateLabel(event.data);
 for(const [id,value] of [['stat-capacity',event.capacidade],['stat-sold',all.length],['stat-available',available],['stat-used',used]])$(id).textContent=String(value).padStart(2,'0');
 $('count-all').textContent=all.length;$('count-open').textContent=all.length-used;$('count-done').textContent=used;
 const shown=all.filter(t=>(filter==='todos'||(filter==='utilizado'?t.utilizado:!t.utilizado))&&normalize(`${participantOf(t).nome} ${participantOf(t).email} ${t.codigo}`).includes(term));
 $('tickets').innerHTML=shown.map(t=>{const p=participantOf(t);return `<tr><td class="ticket-id">#${String(t.id).padStart(3,'0')}</td><td><span class="ticket-title">${esc(p.nome)}</span><span class="ticket-person">${esc(p.email)}</span></td><td class="code-short" title="${esc(t.codigo)}">${esc(t.codigo.slice(0,8))}…</td><td>${statusMarkup(t.utilizado)}</td><td><button class="detail-btn" data-ticket-id="${t.id}" aria-label="Ver ingresso de ${esc(p.nome)}"><img class="icon" src="assets/icons/arrow-up-right.svg" alt=""></button></td></tr>`}).join('')||`<tr><td colspan="5" id="empty-state"><p>${all.length?'Nenhum ingresso corresponde à busca ou ao filtro.':'Este evento ainda não tem ingressos emitidos.'}</p><small>${all.length?'Ajuste a busca ou selecione outro filtro.':'Cadastre um participante e use Emitir ingresso para começar.'}</small></td></tr>`;
 $('result-summary').textContent=`${shown.length} de ${all.length} ingressos`;$('capacity-summary').textContent=available>0?`${available} ${available===1?'lugar disponível':'lugares disponíveis'}`:'Capacidade esgotada';
 $('new-ticket').disabled=available<=0;$('new-ticket').innerHTML=`${available<=0?'Evento lotado':'Emitir ingresso'} <img class="icon" src="assets/icons/arrow-up-right.svg" alt="">`;
}
function showTicket(id){selectedTicket=tickets.find(t=>t.id===id);if(!selectedTicket)return;const p=participantOf(selectedTicket),event=events.find(e=>e.id===selectedTicket.evento_id);$('dialog-id').textContent=`INGRESSO #${String(id).padStart(3,'0')}`;$('dialog-title').textContent=p.nome;$('dialog-status').innerHTML=statusMarkup(selectedTicket.utilizado);$('dialog-event').textContent=`${event.nome} · ${dateLabel(event.data)}`;$('dialog-email').textContent=p.email;$('dialog-code').textContent=selectedTicket.codigo;$('use-ticket').disabled=selectedTicket.utilizado;$('dialog-rule').textContent=selectedTicket.utilizado?'Entrada já registrada. Este ingresso não pode ser reutilizado ou reativado.':'Ao registrar a entrada, este ingresso será marcado como utilizado.';if(!$('ticket-dialog').open)$('ticket-dialog').showModal()}
function openSale(){if(eventTickets().length>=currentEvent().capacidade){notify('Evento lotado. Não há mais ingressos disponíveis.');return}$('sale-error').textContent='';$('sale-event').textContent=`${currentEvent().nome} · ${dateLabel(currentEvent().data)}`;const owned=new Set(eventTickets().map(t=>t.participante_id));$('sale-participant').innerHTML='<option value="">Selecione um participante</option>'+participants.map(p=>`<option value="${p.id}" ${owned.has(p.id)?'disabled':''}>${esc(p.nome)}${owned.has(p.id)?' — já possui ingresso':''}</option>`).join('');$('confirm-sale').disabled=participants.every(p=>owned.has(p.id));$('sale-dialog').showModal()}
$('event-select').addEventListener('change',()=>{selectedEvent=Number($('event-select').value);filter='todos';$('search').value='';document.querySelectorAll('.filter').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter==='todos')));render()});
document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{filter=b.dataset.filter;document.querySelectorAll('.filter').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render()}));$('search').addEventListener('input',render);
$('tickets').addEventListener('click',event=>{const b=event.target.closest('[data-ticket-id]');if(b)showTicket(Number(b.dataset.ticketId))});
document.querySelector('#ticket-dialog .close').addEventListener('click',()=>$('ticket-dialog').close());$('ticket-dialog').addEventListener('close',()=>selectedTicket=null);
$('use-ticket').addEventListener('click',async()=>{if(!selectedTicket||$('use-ticket').disabled)return;$('use-ticket').disabled=true;const id=selectedTicket.id;try{await api(`/ingressos/${id}/usar`,'PATCH');await refreshData();showTicket(id);notify('Entrada registrada.')}catch(e){notify(e.message);await refreshData();if($('ticket-dialog').open)showTicket(id);}});
$('new-ticket').addEventListener('click',openSale);$('new-event').addEventListener('click',()=>{$('event-form').reset();$('event-error').textContent='';$('event-dialog').showModal()});$('new-participant').addEventListener('click',()=>{$('participant-form').reset();$('participant-error').textContent='';$('participant-dialog').showModal()});
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>$(b.dataset.close).close()));
$('event-form').addEventListener('submit',async event=>{event.preventDefault();const submit=event.currentTarget.querySelector('button[type=submit]');if(submit.disabled)return;submit.disabled=true;try{const nome=$('event-name').value.trim(),data=$('event-day').value,capacidade=Number($('event-capacity').value);if(nome.length<2||!data||!Number.isSafeInteger(capacidade)||capacidade<1){$('event-error').textContent='Informe nome, data e capacidade inteira maior que zero.';return}try{const item=await api('/eventos/','POST',{nome,data,capacidade});selectedEvent=item.id;$('event-dialog').close();await refreshData();notify('Evento criado.')}catch(e){$('event-error').textContent=e.message}}finally{submit.disabled=false}});
$('participant-form').addEventListener('submit',async event=>{event.preventDefault();const submit=event.currentTarget.querySelector('button[type=submit]');if(submit.disabled)return;submit.disabled=true;try{const nome=$('participant-name').value.trim(),email=$('participant-email').value.trim().toLowerCase();try{await api('/participantes/','POST',{nome,email});$('participant-dialog').close();await refreshData();notify('Participante cadastrado.')}catch(e){$('participant-error').textContent=e.message}}finally{submit.disabled=false}});
$('sale-form').addEventListener('submit',async event=>{event.preventDefault();const submit=event.currentTarget.querySelector('button[type=submit]');if(submit.disabled)return;submit.disabled=true;try{const id=Number($('sale-participant').value);if(!id){$('sale-error').textContent='Selecione um participante.';return}try{const ticket=await api(`/ingressos/evento/${selectedEvent}`,'POST',{participante_id:id});$('sale-dialog').close();await refreshData();showTicket(ticket.id);notify('Ingresso emitido.')}catch(e){$('sale-error').textContent=e.message;await refreshData()}}finally{submit.disabled=false}});
$('reset').addEventListener('click',async()=>{if(await refreshData())notify('Consulta ao servidor concluída.');});
const menu=document.querySelector('.menu-toggle');menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')==='true';menu.setAttribute('aria-expanded',String(!open));$('navigation').classList.toggle('open',!open)});document.querySelectorAll('.navlinks a').forEach(link=>link.addEventListener('click',()=>{menu.setAttribute('aria-expanded','false');$('navigation').classList.remove('open')}));document.addEventListener('keydown',event=>{if(event.key==='Escape'&&menu.getAttribute('aria-expanded')==='true'){menu.setAttribute('aria-expanded','false');$('navigation').classList.remove('open');menu.focus()}});refreshData();

// Fundo decorativo: sem áudio, loop nativo e pausa disponível ao visitante.
const backgroundVideo = document.getElementById('background-video');
const motionToggle = document.getElementById('motion-toggle');
const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
let motionAllowed = !motionPreference.matches;
backgroundVideo.muted = true;
function updateMotionControl() {
  const playing = !backgroundVideo.paused && !backgroundVideo.ended;
  document.body.classList.toggle('motion-paused',!playing);
  document.getElementById('motion-label').textContent = playing ? 'Pausar fundo' : 'Animar fundo';
  document.getElementById('motion-icon').src = playing ? 'assets/icons/pause.svg' : 'assets/icons/play.svg';
  motionToggle.setAttribute('aria-label', playing ? 'Pausar animação de fundo' : 'Reproduzir animação de fundo');
}
async function applyMotion() {
  if (!motionAllowed || document.hidden) {
    backgroundVideo.pause();
  } else {
    try { await backgroundVideo.play(); } catch { /* O pôster permanece visível se autoplay for bloqueado. */ }
  }
  updateMotionControl();
}
motionToggle.addEventListener('click', () => { motionAllowed = backgroundVideo.paused; applyMotion(); });
backgroundVideo.addEventListener('play', updateMotionControl);
backgroundVideo.addEventListener('pause', updateMotionControl);
motionPreference.addEventListener('change', event => { motionAllowed = !event.matches; applyMotion(); });
document.addEventListener('visibilitychange', applyMotion);
applyMotion();

function updatePremiumMetrics(){
 const selected=currentEvent(), all=selected?eventTickets():[],cap=Number(selected?.capacidade||0);
 for(const [id,n] of [['global-events',events.length],['global-participants',participants.length],['global-tickets',tickets.length],['global-checkins',tickets.filter(x=>x.utilizado).length]])$(id).textContent=n.toLocaleString('pt-BR');
 const ratio=cap?Math.min(100,Math.max(0,100*all.length/cap)):0;
 $('occupancy-value').textContent=ratio.toLocaleString('pt-BR',{maximumFractionDigits:1})+'%';
 $('occupancy-fill').style.width=ratio+'%';
 $('occupancy-track').setAttribute('aria-valuenow',String(Math.round(ratio)));
}

