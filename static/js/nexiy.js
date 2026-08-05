"use strict";
const io_socket = io({transports:['websocket','polling']});
let voiceOn=true, camOn=true, logCount=0, t0=Date.now(), miniLogItems=[];

/* ── Connect ── */
io_socket.on('connect',()=>{
  io_socket.emit('start_voice');
  io_socket.emit('start_cam');
  setHealth('v','Online',100,'cyan');
});
io_socket.on('init',(d)=>{
  if(d.log) d.log.slice().reverse().forEach(addLog);
  if(d.stats) updateStats(d.stats);
  if(d.cache) updateCache(d.cache);
  if(d.uptime) t0 = Date.now() - d.uptime*1000;
});

/* ── Voice ── */
io_socket.on('voice_status',(d)=>{
  const vstat=document.getElementById('vof-status');
  const orb  =document.getElementById('vof-orb');
  const dot  =document.getElementById('nsd-v');
  if(vstat) vstat.textContent=d.msg;
  orb?.classList.toggle('on', d.state==='listening');
  if(d.state==='listening'){
    setDot(dot,'on'); setNSB('ns-voice','Live');
    setHealth('v','Live',100,'cyan');
  } else if(d.state==='error'){
    setDot(dot,'err'); setNSB('ns-voice','Error');
    setHealth('v','Error',20,'violet');
  } else if(d.state==='processing'){
    setHealth('v','Processing',70,'cyan');
  } else if(d.state==='calibrating'){
    setHealth('v','Calibrating',40,'cyan');
  }
});
io_socket.on('voice_heard',(d)=>{
  const el=document.getElementById('vof-heard');
  if(el){el.textContent=`"${d.text}"`;el.className='vof-heard k';}
  highlight(d.text);
});
io_socket.on('voice_unknown',(d)=>{
  const el=document.getElementById('vof-heard');
  if(el){el.textContent=`"${d.text}"`;el.className='vof-heard u';}
  addToast(`Fallback search: "${d.text}"`, 'info');
});

/* ── Nexiy brain ── */
io_socket.on('nexiy_thinking',(d)=>{
  showBubble(`Thinking: "${d.text.slice(0,60)}${d.text.length>60?'...':''}"`);
  setHealth('exec','Parsing',60,'violet');
});
io_socket.on('nexiy_status',(d)=>{
  showBubble(d.msg);
  setHealth('exec','Running',90,'cyan');
});
io_socket.on('nexiy_speak',(d)=>{
  showBubble(d.text);
  setHealth('tts','Speaking',100,'violet');
  setTimeout(()=>setHealth('tts','Online',90,'violet'),4000);
});
io_socket.on('instant_answer',(d)=>{
  const panel=document.getElementById('answer-panel');
  const body =document.getElementById('ap-body');
  if(panel && body){
    body.textContent=d.answer;
    panel.style.opacity='1'; panel.style.pointerEvents='auto';
    clearTimeout(panel._t);
    panel._t=setTimeout(()=>{panel.style.opacity='0';panel.style.pointerEvents='none';},14000);
  }
});

/* ── Camera ── */
io_socket.on('cam_status',(d)=>{
  const dot=document.getElementById('nsd-c');
  const empty=document.getElementById('cam-empty');
  if(d.state==='active'){
    setDot(dot,'on'); setNSB('ns-cam','Live');
    setHealth('cam','Live',100,'violet');
    document.getElementById('nbc')?.classList.add('on');
  } else if(d.state==='error'){
    setDot(dot,'err'); setNSB('ns-cam','Error');
    setHealth('cam','Error',15,'violet');
    addToast(d.msg,'error');
  }
});
io_socket.on('cam_frame',(d)=>{
  const img=document.getElementById('camimg');
  const ph =document.getElementById('cam-empty');
  if(!img) return;
  img.src='data:image/jpeg;base64,'+d.d;
  if(img.style.display==='none'){img.style.display='block'; if(ph) ph.style.display='none';}
});
io_socket.on('cursor_move',()=>{
  const b=document.getElementById('cursor-badge');
  if(b){b.style.opacity='1'; clearTimeout(b._t); b._t=setTimeout(()=>b.style.opacity='0',900);}
  flashGC('gc-point','cur');
});

/* ── Gestures ── */
io_socket.on('gesture_event',(d)=>{
  const G1={
    point:['☝️','Air cursor','1 hand'],pinch:['🤏','Left click','1 hand'],
    mid_pinch:['🤌','Right click','1 hand'],peace:['✌️','Switch tab','1 hand'],
    three:['🤟','New tab','1 hand'],open_palm:['🖐','Scroll down','1 hand'],
    fist:['✊','Play/pause','1 hand'],thumbs_up:['👍','Confirm','1 hand'],
    thumbs_down:['👎','Close tab','1 hand'],shaka:['🤙','Launcher','1 hand'],
    rock:['🤘','Volume up','1 hand'],ok:['👌','Screenshot','1 hand'],
  };
  const G2={
    both_open:['🙌','Fullscreen','2 hands'],both_fist:['✊✊','STOP ALL','2 hands'],
    both_peace:['✌️✌️','Split screen','2 hands'],both_pinch:['🤏🤏','Drag & drop','2 hands'],
    two_points:['☝️☝️','Resize','2 hands'],point_fist:['☝️✊','Right click','2 hands'],
    palm_fist:['🖐✊','Show desktop','2 hands'],both_thumbs:['👍👍','Confirm all','2 hands'],
    fist_wave:['✊👋','Close app','2 hands'],stop_three:['🤚🤟','Task view','2 hands'],
  };
  const g = d.two ? G2[d.g] : G1[d.g];
  if(!g) return;

  // Floating overlay on camera
  const fl=document.getElementById('g-float');
  if(fl){
    document.getElementById('gf-ico').textContent=g[0];
    document.getElementById('gf-lbl').textContent=g[1];
    document.getElementById('gf-type').textContent=g[2];
    fl.style.opacity='1';
    clearTimeout(fl._t); fl._t=setTimeout(()=>fl.style.opacity='0',2500);
  }
  const tb=document.getElementById('two-badge');
  if(tb){tb.style.opacity=d.two?'1':'0'; if(d.two){clearTimeout(tb._t);tb._t=setTimeout(()=>tb.style.opacity='0',2500);}}

  flashGC('gc-'+d.g, d.two?'fired':'fired');
  addToast(`${g[0]} ${g[1]}`,'info');
});

io_socket.on('emergency_stop',()=>{
  const ov=document.getElementById('emergency-ov');
  if(ov){ov.style.opacity='1'; setTimeout(()=>ov.style.opacity='0',2800);}
  addToast('⚠ Emergency stop','error');
});

/* ── Log ── */
io_socket.on('task',(e)=>{addLog(e); addMiniLog(e);});
io_socket.on('stats', updateStats);
io_socket.on('cache', updateCache);
io_socket.on('notify',(d)=>addToast(d.msg, d.type||'success'));

function addLog(e){
  // Analytics page
  const body=document.getElementById('log-body');
  if(body){
    body.querySelector('.log-zero')?.remove();
    logCount++;
    const div=document.createElement('div');
    div.className='logitem';
    div.style.borderLeftColor=e.color||'#8B5CF6';
    div.innerHTML=`
      <div class="li-top">
        <span class="li-ico">${esc(e.icon)}</span>
        <span class="li-cmd">${esc(e.command)}</span>
        <span class="li-time">${esc(e.time)}</span>
      </div>
      <div class="li-act">${esc(e.action)}</div>
      <div class="li-ft">
        <span class="li-src src-${e.source}">${esc(e.source)}</span>
        <span class="li-ok">✓</span>
      </div>`;
    body.insertBefore(div, body.firstChild);
  }
}

function addMiniLog(e){
  const ml=document.getElementById('mini-log');
  if(!ml) return;
  const item=document.createElement('div');
  item.className='ml-item';
  item.style.borderLeft=`2px solid ${e.color||'#8B5CF6'}`;
  item.innerHTML=`<span class="ml-ico">${esc(e.icon)}</span><span class="ml-cmd">${esc(e.command)}</span><span class="ml-src src-${e.source}">${e.source}</span>`;
  ml.appendChild(item);
  miniLogItems.push(item);
  if(miniLogItems.length>4){miniLogItems[0].remove(); miniLogItems.shift();}
  // Fade after 4s
  setTimeout(()=>{item.style.transition='opacity .4s'; item.style.opacity='0'; setTimeout(()=>{item.remove(); miniLogItems=miniLogItems.filter(x=>x!==item);},500);},4000);
}

function updateStats(s){
  set('sb-total',  s.total||0);  set('b-total',   s.total||0);
  set('sb-voice',  s.voice||0);  set('b-voice',   s.voice||0);
  set('sb-gesture',s.gesture||0);set('b-gesture', s.gesture||0);
  set('sb-manual', s.manual||0);
}
function updateCache(c){
  if(!c) return;
  const r=c.hit_rate||0;
  set('sb-cache', r+'%'); set('b-cache', r+'%');
  const fill=document.getElementById('hf-cache');
  if(fill) fill.style.width=r+'%';
  set('hv-cache', r+'%');
  setHealth('cache', r+'%', r, 'green');
}
function set(id,v){const el=document.getElementById(id);if(el)el.textContent=v;}

/* ── Controls ── */
function run(cmd){
  io_socket.emit('cmd',{text:cmd});
  highlight(cmd);
}
function dockSend(){
  const inp=document.getElementById('dock-inp');
  const v=inp.value.trim(); if(!v) return;
  run(v); inp.value='';
}
function highlight(text){
  const el=document.getElementById('vof-heard');
  if(el){el.textContent=`"${text}"`;el.className='vof-heard k';}
}
function toggleVoice(){
  voiceOn=!voiceOn;
  const btn=document.getElementById('nbv');
  if(voiceOn){io_socket.emit('start_voice');btn.classList.add('on');addToast('Voice started','info');}
  else{io_socket.emit('stop_voice');btn.classList.remove('on');addToast('Voice paused','error');}
}
function toggleCam(){
  camOn=!camOn;
  const btn=document.getElementById('nbc');
  if(camOn){io_socket.emit('start_cam');btn.classList.add('on');addToast('Camera started','info');}
  else{io_socket.emit('stop_cam');btn.classList.remove('on');
    const img=document.getElementById('camimg'); if(img) img.style.display='none';
    const ph=document.getElementById('cam-empty'); if(ph) ph.style.display='flex';}
}
function goPage(p){
  document.getElementById('page-workspace').style.display=p==='workspace'?'flex':'none';
  document.getElementById('page-analytics').style.display=p==='analytics'?'flex':'none';
  document.getElementById('nl-workspace').className='nl'+(p==='workspace'?' active':'');
  document.getElementById('nl-analytics').className='nl'+(p==='analytics'?' active':'');
}
function showGTab(n){
  document.getElementById('gd1').style.display=n===1?'grid':'none';
  document.getElementById('gd2').style.display=n===2?'grid':'none';
  document.getElementById('gds1').className='gds'+(n===1?' active':'');
  document.getElementById('gds2').className='gds'+(n===2?' active':'');
}
function filterG(q){
  const all=document.querySelectorAll('.gc');
  q=q.toLowerCase();
  all.forEach(el=>{
    const n=(el.getAttribute('data-n')||'').toLowerCase();
    el.classList.toggle('hidden',q.length>0 && !n.includes(q));
  });
}
function clearLog(){
  const b=document.getElementById('log-body');
  if(b) b.innerHTML='<div class="log-zero"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg><p>Cleared</p></div>';
  logCount=0;
}

/* ── Helpers ── */
function flashGC(id, cls){
  const el=document.getElementById(id);
  if(!el) return;
  document.querySelectorAll('.gc.cur').forEach(c=>c.classList.remove('cur'));
  el.classList.add(cls);
  clearTimeout(el._ft); el._ft=setTimeout(()=>el.classList.remove(cls),1400);
}
function showBubble(text){
  const b=document.getElementById('nexiy-bubble');
  const t=document.getElementById('nxb-text');
  if(!b||!t) return;
  t.textContent=text.slice(0,80)+(text.length>80?'...':'');
  b.style.opacity='1';
  clearTimeout(b._t); b._t=setTimeout(()=>b.style.opacity='0',5000);
}
function addToast(msg, type='info'){
  const feed=document.getElementById('toast-feed');
  if(!feed) return;
  const t=document.createElement('div');
  t.className=`toast ${type}`;
  t.textContent=msg;
  feed.appendChild(t);
  setTimeout(()=>{t.style.transition='opacity .3s'; t.style.opacity='0'; setTimeout(()=>t.remove(),350);},3500);
}
function setDot(el, cls){
  if(!el) return;
  el.className='nsb-dot';
  if(cls) el.classList.add(cls);
}
function setNSB(id, text){
  const row=document.getElementById(id);
  if(!row) return;
  const span=row.querySelector('span');
  if(span) span.textContent=text;
}
function setHealth(key, val, pct, col){
  const fill=document.getElementById('hf-'+key);
  const vEl =document.getElementById('hv-'+key);
  if(fill){fill.style.width=pct+'%'; fill.className='hg-fill'+(col?' '+col:'');}
  if(vEl) vEl.textContent=val;
}
function esc(s){return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}

/* ── Uptime ── */
setInterval(()=>{
  const s=Math.floor((Date.now()-t0)/1000),m=Math.floor(s/60),h=Math.floor(m/60);
  const p=n=>String(n).padStart(2,'0');
  const v=h>0?`${p(h)}:${p(m%60)}:${p(s%60)}`:`${p(m)}:${p(s%60)}`;
  set('sb-uptime',v); set('b-uptime',v);
},1000);

/* ── Keyboard ── */
document.addEventListener('keydown',e=>{
  if(e.target.tagName==='INPUT') return;
  if((e.ctrlKey||e.metaKey) && e.key==='k'){
    e.preventDefault();
    document.getElementById('dock-inp')?.focus();
  }
  if(e.key==='1') goPage('workspace');
  if(e.key==='2') goPage('analytics');
});
document.getElementById('dock-inp')?.addEventListener('keydown',e=>{
  if(e.key==='Escape') e.target.blur();
});
