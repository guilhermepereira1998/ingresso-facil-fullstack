'use strict';
(()=>{
 const button=document.getElementById('sound-toggle');let enabled=false,context;
 const Audio=window.AudioContext||window.webkitAudioContext;
 if(!Audio){button.disabled=true;button.textContent='Som indisponível';return}
 function play(kind){
  if(!enabled||!context||context.state!=='running')return;
  const notes=kind==='checkin'?[523.25,659.25,783.99]:kind==='success'?[440,659.25]:[440];
  const start=context.currentTime;
  notes.forEach((hz,i)=>{const o=context.createOscillator(),g=context.createGain(),t=start+i*.075;o.type='sine';o.frequency.value=hz;g.gain.setValueAtTime(.001,t);g.gain.exponentialRampToValueAtTime(.045,t+.025);g.gain.exponentialRampToValueAtTime(.001,t+.17);o.connect(g);g.connect(context.destination);o.start(t);o.stop(t+.18);});
 }
 button.addEventListener('click',async()=>{
  if(enabled){enabled=false;button.setAttribute('aria-pressed','false');button.setAttribute('aria-label','Ativar sons da interface');button.textContent='Som: off';return}
  try{context??=new Audio();await context.resume();enabled=true;button.setAttribute('aria-pressed','true');button.setAttribute('aria-label','Desativar sons da interface');button.textContent='Som: on';play('click')}
  catch{enabled=false;button.textContent='Som indisponível'}
 });
 window.addEventListener('ingresso:notice',e=>{const m=e.detail;if(m==='Entrada registrada.')play('checkin');else if(['Ingresso emitido.','Evento criado.','Participante cadastrado.'].includes(m))play('success')});
})();