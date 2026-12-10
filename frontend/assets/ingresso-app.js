'use strict';
const $=id=>document.getElementById(id);
const api=Api.request;
let user=null,events=[],participants=[],tickets=[],selectedEvent=null,filter='todos',selectedTicket=null,saleEventId=null,toastTimer;
let loadState='loading',loadSeq=0,viewSeq=0; // loadSeq descarta cargas antigas; viewSeq descarta respostas de diálogo ou sessão antigos
const busy=new Set();
const DIALOGS=['ticket-dialog','sale-dialog','event-dialog','participant-dialog','login-dialog','register-dialog'];

const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const normalize=s=>String(s??'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const dateLabel=date=>new Intl.DateTimeFormat('pt-BR',{day:'2-digit',month:'long',year:'numeric'}).format(new Date(date+'T12:00:00'));
const today=()=>new Date().toLocaleDateString('sv-SE',{timeZone:'America/Sao_Paulo'});
const money=value=>/^0*(\.0*)?$/.test(String(value??''))?'Gratuito':'R$ '+String(value).replace('.',',');
const statusMarkup=status=>`<span class="pill ${status==='VALIDO'?'':'done'}">${status==='UTILIZADO'?'Utilizado':status==='CANCELADO'?'Cancelado':'Não utilizado'}</span>`;
const isAdmin=()=>!!user?.admin;
const currentEvent=()=>events.find(e=>e.id===selectedEvent);
const eventTickets=()=>tickets.filter(t=>t.evento_id===selectedEvent);
const icon=name=>`<img class="icon" src="assets/icons/${name}.svg" alt="">`;
const emptyRow=(title,hint='')=>`<tr><td colspan="5" id="empty-state"><p>${esc(title)}</p><small>${esc(hint)}</small></td></tr>`;
function notify(message){window.dispatchEvent(new CustomEvent('ingresso:notice',{detail:message}));$('toast').textContent=message;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').textContent='',4200)}

// ---------- dados ----------
async function refreshData(){
 const seq=++loadSeq;
 $('reset').disabled=true;
 try{
  const me=Api.hasToken()?await api('/auth/me'):null;
  if(seq!==loadSeq)return false;
  const [e,t,p]=await Promise.all([api('/eventos'),me?api('/ingressos'):[],me?.admin?api('/participantes'):[]]);
  if(seq!==loadSeq)return false;
  user=me;events=e.filter(x=>x.ativo!==false);tickets=t;participants=p;loadState='ok';
  if(!events.some(x=>x.id===selectedEvent))selectedEvent=events[0]?.id??null;
  render();
  if($('ticket-dialog').open&&selectedTicket){if(tickets.some(x=>x.id===selectedTicket.id))showTicket(selectedTicket.id);else $('ticket-dialog').close()}
  window.dispatchEvent(new CustomEvent('ingresso:catalog',{detail:{events:[...events],admin:isAdmin()}}));
  return true;
 }catch(error){
  if(seq!==loadSeq)return false;
  events=[];tickets=[];participants=[];loadState='error';
  if($('ticket-dialog').open)$('ticket-dialog').close();
  render();notify(error.message);
  window.dispatchEvent(new CustomEvent('ingresso:catalog-error'));
  return false;
 }finally{if(seq===loadSeq)$('reset').disabled=false}
}
// Troca de sessão: apaga tudo que pertence ao usuário anterior antes de carregar de novo.
function resetSession(){
 loadSeq++;viewSeq++;
 user=null;participants=[];tickets=[];selectedTicket=null;saleEventId=null;filter='todos';loadState='loading';
 DIALOGS.forEach(id=>{if($(id).open)$(id).close()});
 ['dialog-id','dialog-title','dialog-status','dialog-event','dialog-email','dialog-value','dialog-code','dialog-rule','sale-participant'].forEach(id=>$(id).textContent='');
 $('search').value='';
 document.querySelectorAll('.filter').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.filter==='todos')));
 render();
}

// ---------- tela ----------
function render(){
 const admin=isAdmin();
 $('new-event').hidden=!admin;$('new-participant').hidden=!admin;
 $('login-open').hidden=!!user;$('register-open').hidden=!!user;$('logout').hidden=!user&&!Api.hasToken();
 $('user-name').textContent=user?user.nome+(admin?' (admin)':''):'';
 updateMetrics();
 const event=currentEvent();
 $('event-select').disabled=!event;
 if(!event){
  const text=loadState==='loading'?'Carregando…':loadState==='error'?'Servidor indisponível':'Nenhum evento cadastrado';
  $('event-select').innerHTML=`<option>${text}</option>`;
  $('event-date').textContent=loadState==='ok'&&admin?'Cadastre um evento para começar':'';
  ['stat-capacity','stat-sold','stat-available','stat-used','count-all','count-open','count-done'].forEach(id=>$(id).textContent='—');
  $('tickets').innerHTML=emptyRow(text,loadState==='error'?'Confira a conexão e use Atualizar.':'');
  $('new-ticket').disabled=true;$('result-summary').textContent='';$('capacity-summary').textContent='';
  return;
 }
 $('event-select').innerHTML=events.map(e=>`<option value="${esc(e.id)}">${esc(e.nome)}${e.ativo?'':' (inativo)'}</option>`).join('');
 $('event-select').value=String(event.id);
 $('event-date').textContent=[dateLabel(event.data),event.local,money(event.preco)].filter(Boolean).join(' · ');
 const all=eventTickets(),open=all.filter(t=>t.status==='VALIDO').length,used=all.filter(t=>t.status==='UTILIZADO').length,term=normalize($('search').value.trim());
 const values={'stat-capacity':event.capacidade,'stat-sold':event.vendidos,'stat-available':event.disponiveis,'stat-used':admin?used:null};
 for(const [id,value] of Object.entries(values))$(id).textContent=value===null?'—':String(value).padStart(2,'0');
 $('count-all').textContent=all.length;$('count-open').textContent=open;$('count-done').textContent=used;
 const shown=all.filter(t=>(filter==='todos'||t.status===(filter==='utilizado'?'UTILIZADO':'VALIDO'))&&normalize(`${t.participante_nome} ${t.participante_email} ${t.codigo}`).includes(term));
 $('tickets').innerHTML=!user?emptyRow('Entre para comprar e ver seus ingressos.','O catálogo de eventos é aberto a visitantes.')
  :shown.map(t=>`<tr><td class="ticket-id">#${esc(String(t.id).padStart(3,'0'))}</td><td><span class="ticket-title">${esc(t.participante_nome)}</span><span class="ticket-person">${esc(t.participante_email)}</span></td><td class="code-short" title="${esc(t.codigo)}">${esc(String(t.codigo).slice(0,8))}…</td><td>${statusMarkup(t.status)}</td><td><button class="detail-btn" data-ticket-id="${esc(t.id)}" aria-label="Ver ingresso de ${esc(t.participante_nome)}">${icon('arrow-up-right')}</button></td></tr>`).join('')
  ||(all.length?emptyRow('Nenhum ingresso corresponde à busca ou ao filtro.','Ajuste a busca ou selecione outro filtro.')
   :emptyRow(admin?'Este evento ainda não tem ingressos emitidos.':'Você não tem ingresso para este evento.',admin?'Cadastre um participante e use Emitir ingresso.':'Use Comprar ingresso para garantir seu lugar.'));
 $('result-summary').textContent=user?`${shown.length} de ${all.length} ingressos`:'';
 $('capacity-summary').textContent=event.disponiveis>0?`${event.disponiveis} ${event.disponiveis===1?'lugar disponível':'lugares disponíveis'}`:'Capacidade esgotada';
 const blocked=!event.ativo?'Evento inativo':event.data<today()?'Evento encerrado':event.disponiveis<=0?'Evento lotado':user&&!admin&&all.some(t=>t.status!=='CANCELADO')?'Você já tem ingresso':'';
 $('new-ticket').disabled=!!blocked;
 $('new-ticket').innerHTML=`${blocked||(!user?'Entrar para comprar':admin?'Emitir ingresso':'Comprar ingresso')} ${icon('arrow-up-right')}`;
}
function updateMetrics(){
 const event=currentEvent(),ok=loadState==='ok',count=n=>Number(n).toLocaleString('pt-BR');
 $('global-events').textContent=ok?count(events.length):'—';
 $('global-participants').textContent=ok&&isAdmin()?count(participants.length):'—';
 $('global-tickets').textContent=ok?count(events.reduce((sum,e)=>sum+Number(e.vendidos),0)):'—';
 $('global-checkins').textContent=ok&&isAdmin()?count(tickets.filter(t=>t.status==='UTILIZADO').length):'—';
 const ratio=event?.capacidade?Math.min(100,Math.max(0,100*event.vendidos/event.capacidade)):0;
 $('occupancy-value').textContent=event?ratio.toLocaleString('pt-BR',{maximumFractionDigits:1})+'%':'—';
 $('occupancy-fill').style.width=ratio+'%';
 $('occupancy-track').setAttribute('aria-valuenow',String(Math.round(ratio)));
}

// ---------- diálogos ----------
function openDialog(id){viewSeq++;if(!$(id).open)$(id).showModal()}
function showTicket(id){
 const ticket=tickets.find(t=>t.id===id);if(!ticket)return;
 if(!$('ticket-dialog').open||selectedTicket?.id!==id)$('ticket-error').textContent='';
 selectedTicket=ticket;
 const valid=ticket.status==='VALIDO',working=busy.has('ticket-'+id);
 $('dialog-id').textContent=`INGRESSO #${String(id).padStart(3,'0')}`;
 $('dialog-title').textContent=ticket.participante_nome;
 $('dialog-status').innerHTML=statusMarkup(ticket.status);
 $('dialog-event').textContent=`${ticket.evento_nome} · ${dateLabel(ticket.evento_data)}`;
 $('dialog-email').textContent=ticket.participante_email;
 $('dialog-value').textContent=`Valor: ${money(ticket.valor)}`;
 $('dialog-code').textContent=ticket.codigo;
 $('use-ticket').hidden=!isAdmin();$('use-ticket').disabled=!valid||working;
 $('cancel-ticket').hidden=!valid;$('cancel-ticket').disabled=working;
 $('dialog-rule').textContent=ticket.status==='UTILIZADO'?'Entrada já registrada. Este ingresso não pode ser reutilizado ou reativado.'
  :ticket.status==='CANCELADO'?'Ingresso cancelado. A vaga foi liberada.'
  :isAdmin()?'Ao registrar a entrada, este ingresso será marcado como utilizado.':'Apresente este código na entrada do evento. O cancelamento libera a vaga.';
 if(!$('ticket-dialog').open)openDialog('ticket-dialog');
}
async function ticketAction(action,success){
 const ticket=selectedTicket;if(!ticket)return;
 const id=ticket.id,key='ticket-'+id;if(busy.has(key))return;
 busy.add(key);$('use-ticket').disabled=true;$('cancel-ticket').disabled=true;$('ticket-error').textContent='';
 const seq=viewSeq,same=()=>seq===viewSeq&&$('ticket-dialog').open&&selectedTicket?.id===id;
 let message=success,failed=false;
 try{await api(`/ingressos/${id}/${action}`,'PATCH')}catch(e){message=e.message;failed=true}
 busy.delete(key);
 await refreshData();
 // Resposta atrasada: só mexe no diálogo se ele ainda mostra o mesmo ingresso.
 if(same()){showTicket(id);$('ticket-error').textContent=failed?message:''}
 notify(message);
}
function openSale(){
 const event=currentEvent();if(!event)return;
 if(!user){openLogin();return}
 saleEventId=event.id;
 const admin=isAdmin();
 $('sale-error').textContent='';
 $('sale-event').textContent=`${event.nome} · ${dateLabel(event.data)} · ${money(event.preco)}`;
 $('sale-participant-field').hidden=!admin;$('sale-participant').required=admin;
 let options='',nobody=false;
 if(admin){
  const owned=new Set(eventTickets().filter(t=>t.status!=='CANCELADO').map(t=>t.participante_id));
  const active=participants.filter(p=>p.ativo);
  nobody=active.every(p=>owned.has(p.id));
  options=`<option value="">${active.length?'Selecione um participante':'Nenhum participante cadastrado'}</option>`+active.map(p=>`<option value="${esc(p.id)}" ${owned.has(p.id)?'disabled':''}>${esc(p.nome)}${owned.has(p.id)?' — já possui ingresso':''}</option>`).join('');
 }
 $('sale-participant').innerHTML=options;
 $('confirm-sale').disabled=busy.has('sale-form')||nobody;
 openDialog('sale-dialog');
}
function openLogin(message=''){$('login-form').reset();$('login-error').textContent=message;openDialog('login-dialog')}

// Envio único por formulário; "stale" indica que um diálogo foi reaberto ou a sessão mudou.
function onSubmit(formId,errorId,work){
 $(formId).addEventListener('submit',async event=>{
  event.preventDefault();
  if(busy.has(formId))return;
  const button=event.currentTarget.querySelector('button[type=submit]');
  busy.add(formId);button.disabled=true;$(errorId).textContent='';
  const seq=viewSeq,stale=()=>seq!==viewSeq;
  try{await work(stale)}catch(e){if(stale())notify(e.message);else $(errorId).textContent=e.message}
  finally{busy.delete(formId);button.disabled=false}
 });
}
async function startSession(email,senha,stale){
 const result=await api('/auth/login','POST',{email,senha});
 if(stale())return;
 Api.setToken(result.access_token);
 resetSession();
 if(await refreshData())notify('Sessão iniciada.');
}
onSubmit('login-form','login-error',stale=>startSession($('login-email').value.trim().toLowerCase(),$('login-password').value,stale));
onSubmit('register-form','register-error',async stale=>{
 const nome=$('register-name').value.trim(),email=$('register-email').value.trim().toLowerCase(),senha=$('register-password').value;
 if(nome.length<2||senha.length<8||senha.length>72)throw new Error('Informe o nome e uma senha de 8 a 72 caracteres.');
 await api('/auth/criar_conta','POST',{nome,email,senha});
 try{await startSession(email,senha,stale)}catch(e){throw new Error('Conta criada. Use Entrar para acessar. '+e.message)}
});
onSubmit('event-form','event-error',async stale=>{
 const nome=$('event-name').value.trim(),data=$('event-day').value,capacidade=Number($('event-capacity').value),preco=$('event-price').value.trim(),local=$('event-place').value.trim();
 if(nome.length<2||!data||!Number.isSafeInteger(capacidade)||capacidade<1)throw new Error('Informe nome, data e capacidade inteira maior que zero.');
 if(preco&&!/^\d{1,8}(\.\d{1,2})?$/.test(preco))throw new Error('Informe o preço com até duas casas decimais.');
 const body={nome,data,capacidade};if(preco)body.preco=preco;if(local)body.local=local;
 const item=await api('/eventos','POST',body);
 if(!stale()){selectedEvent=item.id;$('event-dialog').close()}
 await refreshData();notify('Evento criado.');
});
onSubmit('participant-form','participant-error',async stale=>{
 const nome=$('participant-name').value.trim(),email=$('participant-email').value.trim().toLowerCase();
 await api('/participantes','POST',{nome,email});
 if(!stale())$('participant-dialog').close();
 await refreshData();notify('Participante cadastrado.');
});
onSubmit('sale-form','sale-error',async stale=>{
 const eventId=saleEventId,body={};
 if(isAdmin()){body.participante_id=Number($('sale-participant').value);if(!body.participante_id)throw new Error('Selecione um participante.')}
 let ticket;
 try{ticket=await api(`/eventos/${eventId}/ingressos`,'POST',body)}catch(e){await refreshData();throw e}
 const open=!stale();
 if(open)$('sale-dialog').close();
 await refreshData();
 if(open&&selectedEvent===eventId)showTicket(ticket.id);
 notify('Ingresso emitido.');
});

// ---------- eventos da página ----------
$('event-select').addEventListener('change',()=>{selectedEvent=Number($('event-select').value);filter='todos';$('search').value='';document.querySelectorAll('.filter').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter==='todos')));render()});
document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{filter=b.dataset.filter;document.querySelectorAll('.filter').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render()}));
$('search').addEventListener('input',render);
$('tickets').addEventListener('click',event=>{const b=event.target.closest('[data-ticket-id]');if(b)showTicket(Number(b.dataset.ticketId))});
document.querySelector('#ticket-dialog .close').addEventListener('click',()=>$('ticket-dialog').close());
$('ticket-dialog').addEventListener('close',()=>{if(!$('ticket-dialog').open)selectedTicket=null});
$('use-ticket').addEventListener('click',()=>{if(!$('use-ticket').disabled)ticketAction('usar','Entrada registrada.')});
$('cancel-ticket').addEventListener('click',()=>{if(!$('cancel-ticket').disabled&&window.confirm('Cancelar este ingresso? A vaga será liberada.'))ticketAction('cancelar','Ingresso cancelado.')});
$('new-ticket').addEventListener('click',openSale);
$('new-event').addEventListener('click',()=>{$('event-form').reset();$('event-error').textContent='';openDialog('event-dialog')});
$('new-participant').addEventListener('click',()=>{$('participant-form').reset();$('participant-error').textContent='';openDialog('participant-dialog')});
$('login-open').addEventListener('click',()=>openLogin());
$('register-open').addEventListener('click',()=>{$('register-form').reset();$('register-error').textContent='';openDialog('register-dialog')});
$('logout').addEventListener('click',()=>{Api.clear();resetSession();notify('Você saiu.');refreshData()});
['login-dialog','register-dialog'].forEach(id=>$(id).addEventListener('close',()=>{$('login-password').value='';$('register-password').value=''}));
window.addEventListener('ingresso:session-expired',()=>{resetSession();openLogin('Sua sessão expirou. Entre novamente.');refreshData()});
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>$(b.dataset.close).close()));
$('reset').addEventListener('click',async()=>{if(await refreshData())notify('Consulta ao servidor concluída.')});
const menu=document.querySelector('.menu-toggle');
const closeMenu=()=>{menu.setAttribute('aria-expanded','false');$('navigation').classList.remove('open')};
menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')==='true';menu.setAttribute('aria-expanded',String(!open));$('navigation').classList.toggle('open',!open)});
document.querySelectorAll('.navlinks a, .navlinks button').forEach(item=>item.addEventListener('click',closeMenu));
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&menu.getAttribute('aria-expanded')==='true'){closeMenu();menu.focus()}});
render();refreshData();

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
