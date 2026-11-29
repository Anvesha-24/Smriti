'use strict';
const $ = id => document.getElementById(id);
let session = JSON.parse(sessionStorage.getItem('smritiSession') || 'null');
let pending = null, activeRequest = null, recognition = null, lastAnswer = '', seen = new Set(), busy = false, refreshing = false, lastSubject = '';
function error(msg='') { $('error').textContent = msg; }
async function api(path, body, method = body === undefined ? 'GET' : 'POST') {
  const headers = {'Content-Type':'application/json'};
  if(session) headers.Authorization = 'Bearer '+session.token;
  const res = await fetch('/api/'+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)});
  const data = await res.json();
  if(!res.ok) throw new Error(typeof data.detail==='string'?data.detail:'Request failed; check the input.');
  return data;
}
function speak(text) {
  if(!window.speechSynthesis) return;
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  // The response templates are English; use Hindi voice for Devanagari only.
  utterance.lang = /[\u0900-\u097f]/.test(text) ? 'hi-IN':'en-IN';
  utterance.rate=.86;
  speechSynthesis.speak(utterance);
}
function say(text, talk=true) {
  lastAnswer=text; $('response').textContent=text; $('replay').hidden=false;
  if(talk) speak(text);
}
function clearActions(){ $('actions').replaceChildren(); }
function button(label,fn){
  const b=document.createElement('button'); b.textContent=label;
  b.addEventListener('click',()=>guard(fn)); $('actions').append(b);
}
async function guard(fn){
  if(busy) return;
  busy=true; $('send').disabled=true; error();
  try{await fn();}catch(e){error(e.message);}
  finally{busy=false;$('send').disabled=false;}
}
function setSession(data){
  session=data; sessionStorage.setItem('smritiSession',JSON.stringify(data));
  showWorkspace();
}
function showWorkspace(){
  $('setup').hidden=!!session; $('workspace').hidden=!session;
  $('identity').textContent=session?session.role==='patient'?'Personal space':'Family space':'';
  if(!session) return;
  $('greeting').textContent='Hello, '+session.name;
  $('invitePanel').hidden=session.role!=='patient';
  if(session.invite) $('inviteCode').textContent='Share this one-time code: '+session.invite;
  $('voiceTitle').textContent=session.role==='patient'?'What would you like to remember?':'Share a memory or answer a request';
  $('rescueDesc').textContent=session.role==='patient'?'Questions you asked your family to help with.':'Open a request and speak your answer.';
  refresh().catch(e=>error(e.message));
}
$('create').onclick=()=>guard(async()=>setSession(await api('create',{name:$('name').value.trim()})));
$('join').onclick=()=>guard(async()=>setSession(await api('join',{name:$('name').value.trim(),invite:$('inviteInput').value.trim()})));
$('invite').onclick=()=>guard(async()=>{const d=await api('invite',{});$('inviteCode').textContent='Share this one-time code: '+d.invite;});
$('logout').onclick=()=>{sessionStorage.removeItem('smritiSession');session=null;pending=null;activeRequest=null;lastSubject='';seen.clear();clearActions();$('response').textContent='';$('replay').hidden=true;$('inviteCode').textContent='';showWorkspace();};
$('replay').onclick=()=>speak(lastAnswer);
function showEvidence(rows=[]){
  for(const row of rows){const p=document.createElement('p');p.className='meta';p.textContent=`Source: ${row.source} · ${new Date(row.created).toLocaleString()} · “${row.raw}”`;$('actions').append(p);}
}
async function render(result){
  pending=null; clearActions();
  if(result.subject) lastSubject=result.subject;
  if(result.evidence?.length && result.evidence[0].kind!=='event') lastSubject=result.evidence[0].subject;
  if(result.action==='propose'){
    pending={type:'save',memory:result.memory};
    say(`Save this memory: ${result.memory.subject} — ${result.memory.value}? Say yes or no.`);
    button('Yes, save',()=>confirm(true));button('No, cancel',()=>confirm(false));
  }else if(result.action==='clarify'){
    pending={type:'clarify',subject:result.subject};say(result.answer+' Say yes or no.');
    button('Yes',()=>confirm(true));button('No',()=>confirm(false));
  }else if(result.action==='missing' && session.role==='patient'){
    pending={type:'rescue',subject:result.subject,question:result.question};say(result.answer+' Say yes or no.');
    button('Yes, ask family',()=>confirm(true));button('No',()=>confirm(false));
  }else{say(result.answer||'Please try again.');showEvidence(result.evidence);}
}
async function confirm(yes){
  const p=pending;if(!p)return;
  pending=null;clearActions();
  if(!yes){if(p.type==='resolve')activeRequest=null;say('Okay, nothing was saved or sent.');return;}
  if(p.type==='save'){
    await api('memories',p.memory);say('Memory saved.');
  }else if(p.type==='clarify'){
    await render(await api('recall',{subject:p.subject,question:'Where is my '+p.subject+'?'}));
  }else if(p.type==='rescue'){
    const r=await api('rescue',{subject:p.subject,question:p.question});say(r.duplicate?'Your family already has this request.':'Your family can now see your request.');
  }else if(p.type==='resolve'){
    await api(`rescue/${p.id}/resolve`,{value:p.value});activeRequest=null;say('Your answer has been saved and shared.');
  }
  await refresh();
}
async function submit(raw){
  const text=raw.trim();if(!text)return;
  $('text').value='';
  if(pending){
    if(/^(yes|yeah|haan|ha|han|हाँ|हां|ji|जी|okay|ok)[.!। ]*$/i.test(text))return confirm(true);
    if(/^(no|nahi|nahin|नहीं|नही|cancel)[.!। ]*$/i.test(text))return confirm(false);
    say('Please say yes or no, or use the buttons.');return;
  }
  if(activeRequest){
    if(/^(cancel|stop|no)[.! ]*$/i.test(text)){activeRequest=null;clearActions();say('Answer cancelled.');return;}
    pending={type:'resolve',id:activeRequest.id,value:text};clearActions();say('Share this answer with your family member: '+text+'? Say yes or no.');
    button('Yes, share',()=>confirm(true));button('No',()=>confirm(false));return;
  }
  if(lastSubject && /^(?:where (?:was|were) (?:it|they) (?:before that|earlier|previously))[?.! ]*$/i.test(text)) {
    await render(await api('recall',{subject:lastSubject,question:text}));return;
  }
  await render(await api('interpret',{text}));
}
$('send').onclick=()=>guard(()=>submit($('text').value));
$('mic').onclick=()=>{
  if(recognition){recognition.stop();return;}
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){error('Speech recognition is unavailable in this browser. Try Chrome or Edge, or use text.');return;}
  if(busy)return;
  if(window.speechSynthesis)speechSynthesis.cancel();
  const r=new SR();recognition=r;r.lang=$('lang').value;r.interimResults=true;r.continuous=false;
  let final='';
  r.onstart=()=>{$('mic').classList.add('listening');$('voiceStatus').textContent='Listening…';};
  r.onresult=e=>{let interim='';for(let i=e.resultIndex;i<e.results.length;i++){const t=e.results[i][0].transcript;if(e.results[i].isFinal)final+=t;else interim+=t;}$('text').value=final+interim;};
  r.onerror=e=>{error('Voice recognition: '+e.error+'. You can try again or type.');};
  r.onend=()=>{recognition=null;$('mic').classList.remove('listening');$('voiceStatus').textContent='Tap to speak';if(final.trim())guard(()=>submit(final));};
  try{r.start();}catch(e){recognition=null;error(e.message);}
};
function entry(title,meta){
  const box=document.createElement('div');box.className='entry';const strong=document.createElement('strong');strong.textContent=title;box.append(strong);const p=document.createElement('p');p.className='meta';p.textContent=meta;box.append(p);return box;
}
async function refresh(){
  if(!session||refreshing)return;
  refreshing=true;const current=session.token;
  try {
  const [requests,memories]=await Promise.all([api('rescue'),api('memories')]);
  if(!session||session.token!==current)return;
  $('requests').replaceChildren();$('memories').replaceChildren();
  if(!requests.length)$('requests').textContent='No requests yet.';
  for(const r of requests){
    const node=entry(r.question,r.status==='pending'?'Waiting for family':`Answered by ${r.responder}: ${r.answer}`);
    if(session.role==='caregiver'&&r.status==='pending'){
      const b=document.createElement('button');b.textContent='Answer by voice';b.onclick=()=>{activeRequest=r;pending=null;clearActions();say('Please tell me the answer for '+r.subject+'.');button('Cancel answer',()=>{activeRequest=null;clearActions();say('Answer cancelled.');});$('mic').focus();};node.append(b);
    }
    if(session.role==='patient'&&r.status==='resolved'&&!seen.has(r.id)){
      seen.add(r.id);if(!pending&&!busy&&!recognition)say(`${r.responder} replied: ${r.answer}.`,false);
    }
    $('requests').append(node);
  }
  for(const m of memories)$('memories').append(entry(`${m.subject}: ${m.value}`,`${m.source} · ${m.certainty} · ${new Date(m.created).toLocaleString()}`));
  } finally { refreshing=false; }
}
$('manual').onsubmit=e=>{e.preventDefault();guard(async()=>{const subject=$('subject').value,value=$('value').value;await api('memories',{kind:$('kind').value,subject,value,raw:subject+': '+value,certainty:$('certainty').value});$('manual').reset();say('Memory saved.');await refresh();});};
setInterval(()=>{if(session&&!busy)refresh().catch(()=>{});},3500);
showWorkspace();
