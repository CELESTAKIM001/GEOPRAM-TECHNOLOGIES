(()=>{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
document.documentElement.classList.add('js');
// header, menu, reveal, year
const hdr=$('#top'),onScroll=()=>hdr.classList.toggle('scrolled',scrollY>30);addEventListener('scroll',onScroll);onScroll();
const bg=$('#burger'),lk=$('#links');
bg.onclick=()=>{bg.classList.toggle('open');lk.classList.toggle('open')};
$$('a',lk).forEach(a=>a.addEventListener('click',()=>{bg.classList.remove('open');lk.classList.remove('open')}));
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.12});
$$('.reveal').forEach((el,i)=>{el.style.transitionDelay=(i%3)*80+'ms';io.observe(el)});
$('#yr').textContent=new Date().getFullYear();
// top bars (announcement + ad banner)
const fixBars=()=>{const n=$$('.adbar').length;document.body.classList.toggle('has-bar',n===1);document.body.classList.toggle('has-bar-2',n===2);$$('.adbar.second').forEach(b=>{if(n<2)b.classList.remove('second')})};
const ann=$('#annbar');try{if(ann&&ann.dataset.id&&sessionStorage.getItem('ann-'+ann.dataset.id)){ann.remove();fixBars()}}catch(_){}
$$('.adbar-x').forEach(x=>x.onclick=()=>{const b=x.closest('.adbar');try{if(b.id==='annbar')sessionStorage.setItem('ann-'+b.dataset.id,'1')}catch(_){}b.remove();fixBars()});

// private, cookie-free visit counting (skipped in admin preview and when the browser says Do Not Track)
const TRK=!document.body.dataset.preview&&navigator.doNotTrack!=='1';
const track=(k,n,x)=>{if(!TRK)return;const b=JSON.stringify(Object.assign({k,n},x||{}));try{navigator.sendBeacon('/api/t',new Blob([b],{type:'application/json'}))||fetch('/api/t',{method:'POST',headers:{'Content-Type':'application/json'},body:b,keepalive:true})}catch(_){}};
const qs=new URLSearchParams(location.search);
track('view','home',{ref:document.referrer,src:qs.get('utm_source')||qs.get('ref')||''});
if(TRK&&'IntersectionObserver'in window){const seen=new Set(),so=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting&&!seen.has(e.target.id)){seen.add(e.target.id);track('sec',e.target.id);so.unobserve(e.target)}}),{threshold:.35});
  ['home','services','process','projects','offers','news','hire','about','testimonials','faq','contact'].forEach(i=>{const s=document.getElementById(i);s&&so.observe(s)})}
const kind=a=>{const h=a.getAttribute('href')||'',d=a.dataset;if(d.track)return d.track;if(d.open==='m-donate')return'donate';if(d.open==='m-apply')return'apply';
  if(/^https?:\/\/(wa\.me|api\.whatsapp\.com)/i.test(h)||a.classList.contains('wa'))return'whatsapp';if(h.startsWith('mailto:'))return'email';if(h.startsWith('tel:'))return'call';
  if(/hire\./i.test(h))return'hire';if(a.closest('.proj'))return'project';if(a.closest('.offer,.popad'))return'ad';if(a.matches('.btn-red[href="#contact"]'))return'get_in_touch';
  if(/^https?:/i.test(h)&&a.target==='_blank')return'other';return''};
document.addEventListener('click',e=>{const a=e.target.closest('a[href],[data-open]');if(!a)return;const k=kind(a);k&&track('click',k)},true);

// modals
let last,stopPoll=false;
const show=m=>{last=document.activeElement;m.hidden=false;document.body.classList.add('lock');const f=$('input:not(.hp):not([type=hidden]),.x',m);f&&f.focus()};
const hide=m=>{m.hidden=true;if(m.id==='m-result')stopPoll=true;if(m.id==='m-ad')try{sessionStorage.setItem('adp','1')}catch(_){}
  if(!$$('.modal:not([hidden])').length)document.body.classList.remove('lock');last&&last.focus&&last.focus()};
document.addEventListener('click',e=>{
  const o=e.target.closest('[data-open]');if(o){e.preventDefault();show(document.getElementById(o.dataset.open));return}
  if(e.target.closest('[data-close]')||(e.target.classList.contains('modal')&&e.target.id!=='m-result'))hide(e.target.closest('.modal'));
  const a=e.target.closest('[data-amt]');if(a){$('[name=amount]',a.closest('form')).value=a.dataset.amt}
});
addEventListener('keydown',e=>{if(e.key==='Escape'){const m=$$('.modal:not([hidden])').pop();m&&hide(m)}});
if(/^#(donate|support)$/.test(location.hash))show($('#m-donate'));if(location.hash==='#apply')show($('#m-apply'));
const pop=$('#m-ad');if(pop){let seen=0;try{seen=sessionStorage.getItem('adp')}catch(_){}if(!seen)setTimeout(()=>{if(!$('.modal:not([hidden])'))show(pop)},3000)}

// result pop-up
const ICON={
 success:'<svg viewBox="0 0 52 52"><circle class="c" cx="26" cy="26" r="24"/><path class="p" d="M14 27l8 8 16-17"/></svg>',
 failed:'<svg viewBox="0 0 52 52"><circle class="c" cx="26" cy="26" r="24"/><path class="p" d="M17 17l18 18M35 17L17 35"/></svg>',
 cancelled:'<svg viewBox="0 0 52 52"><circle class="c" cx="26" cy="26" r="24"/><path class="p" d="M26 14v15M26 37v.5"/></svg>',
 info:'<svg viewBox="0 0 52 52"><circle class="c" cx="26" cy="26" r="24"/><path class="p" d="M26 23v15M26 15v.5"/></svg>',
 pending:'<div class="spin" role="status" aria-label="Waiting"></div>'};
function result(kind,title,msg,retry){
  const m=$('#m-result');m.dataset.kind=kind;$('#r-ic').innerHTML=ICON[kind]||ICON.info;$('#r-t').textContent=title;$('#r-m').textContent=msg;
  const r=$('#r-retry');r.hidden=!retry;r.onclick=()=>{hide(m);show(document.getElementById(retry))};
  if(m.hidden)show(m);
}
const api=async(url,body,method='POST')=>{
  const r=await fetch(url,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
  let j={};try{j=await r.json()}catch(_){}
  if(!r.ok||j.ok===false)throw new Error(j.error||'Something went wrong. Please try again.');return j};

// email verification widgets
$$('.verify').forEach(v=>{
  const em=$('[name=email]',v),tk=$('[name=token]',v),msg=$('.vmsg',v),otp=$('.otp',v),code=$('[name=code]',v),send=$('[data-send]',v),chk=$('[data-check]',v);
  const say=(t,bad)=>{msg.textContent=t;msg.className='vmsg'+(bad?' bad':'')};
  const cool=s=>{send.disabled=true;const t=setInterval(()=>{send.textContent=s>0?'Resend in '+s--+'s':'Resend code';if(s<0){clearInterval(t);send.disabled=false}},1000)};
  send.onclick=async()=>{if(!em.value||!em.validity.valid){em.reportValidity();return}
    send.disabled=true;say('Sending code…');
    try{await api('/api/otp/send',{email:em.value});otp.hidden=false;code.focus();say('Code sent to '+em.value+'. It expires in 10 minutes. Check spam if you can’t see it.');cool(45)}
    catch(e){say(e.message,1);send.disabled=false}};
  chk.onclick=async()=>{chk.disabled=true;
    try{const j=await api('/api/otp/verify',{email:em.value,code:code.value.trim()});tk.value=j.token;em.readOnly=true;otp.hidden=true;send.hidden=true;v.classList.add('ok');say('Email verified ✓')}
    catch(e){say(e.message,1)}chk.disabled=false};
  v.reset=()=>{tk.value='';em.readOnly=false;otp.hidden=true;send.hidden=false;send.disabled=false;send.textContent='Send code';v.classList.remove('ok');say('We’ll email you a 6-digit code to confirm it’s really you.')};
});

// forms
$$('form[data-form]').forEach(f=>f.addEventListener('submit',async e=>{
  e.preventDefault();const v=$('.verify',f),btn=$('[type=submit]',f);
  if(!$('[name=token]',f).value){const m=$('.vmsg',v);m.textContent='Please verify your email with the code first.';m.className='vmsg bad';v.scrollIntoView({block:'center',behavior:'smooth'});return}
  const d=Object.fromEntries(new FormData(f));d.anonymous=!!d.anonymous;btn.disabled=true;
  try{
    const j=await api(f.dataset.endpoint,d);
    if(f.dataset.form==='pay'){await pay(j.pid,f);return}
    const modal=f.closest('.modal');if(modal)hide(modal);
    if(f.dataset.form==='contact')track('click','contact_form');f.reset();v.reset();result('success',f.dataset.okTitle,f.dataset.okMsg);
  }catch(err){result('failed','Couldn’t complete that',err.message,f.closest('.modal')?f.closest('.modal').id:null)}
  finally{btn.disabled=false}
}));

const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function pay(pid,f){
  stopPoll=false;const modal=f.closest('.modal');if(modal)hide(modal);
  result('pending','Check your phone','An M-Pesa prompt is on its way. Enter your PIN to complete the payment. Please keep this window open.');
  stopPoll=false;const t0=Date.now();
  while(!stopPoll&&Date.now()-t0<110000){
    await sleep(3000);if(stopPoll)return;
    let s;try{s=await api('/api/pay/status/'+pid,null,'GET')}catch(_){continue}
    if(s.status==='success'){f.reset();$('.verify',f).reset();result('success','Payment successful','Thank you! KES '+s.amount+' received'+(s.receipt?' (M-Pesa ref '+s.receipt+')':'')+'. A receipt was emailed to you.');return}
    if(s.status==='cancelled'){result('cancelled','Payment cancelled','You cancelled the M-Pesa request. No money was taken.','m-donate');return}
    if(s.status==='failed'){result('failed','Payment failed',(s.message||'The payment did not go through')+' No money was taken.','m-donate');return}
  }
  if(!stopPoll)result('info','Still waiting','We haven’t had a confirmation yet. If you completed the payment, you’ll get an email receipt shortly. Otherwise please try again.','m-donate');
}
})();
