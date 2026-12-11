(()=>{
const root=document.getElementById('gp-hpanel');if(!root)return;
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const KEY='gp-holiday-off';let off=false;try{off=localStorage.getItem(KEY)==='1'}catch(e){}
const layer=document.createElement('div');layer.id='gp-holiday';layer.setAttribute('aria-hidden','true');document.body.appendChild(layer);
const cnt=root.querySelector('[data-count]'),tog=root.querySelector('button');
const COLORS=['#e30613','#c4121c','#f0b54a','#1f9d55','#2b6fd6','#e8e9ee','#2a2d34','#ff7a59'];
const MAX=innerWidth<700?7:12;let popped=0,live=0,timer=null,ac=null;
const rnd=(a,b)=>a+Math.random()*(b-a);

function spawn(){
  if(off||document.hidden||live>=MAX||reduce)return;
  const b=document.createElement('button');b.type='button';b.className='hb';b.tabIndex=-1;b.setAttribute('aria-label','Pop balloon');
  const s=rnd(46,78),c=COLORS[Math.floor(Math.random()*COLORS.length)];
  b.style.cssText=`left:${rnd(2,94)}vw;--s:${s};--c:${c};--d:${rnd(9,17).toFixed(1)}s;--w:${rnd(1.6,3.2).toFixed(1)}s;--dx:${Math.round(rnd(-70,70))}px`;
  b.innerHTML='<span class="hb-b"></span>';
  b.addEventListener('pointerdown',e=>{e.preventDefault();pop(b)});
  b.addEventListener('animationend',e=>{if(e.animationName==='hb-rise'){b.remove();live--}});
  layer.appendChild(b);live++;
}
function sound(){
  try{
    ac=ac||new (window.AudioContext||window.webkitAudioContext)();
    const n=ac.sampleRate*0.09,buf=ac.createBuffer(1,n,ac.sampleRate),d=buf.getChannelData(0);
    for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*Math.pow(1-i/n,3);
    const src=ac.createBufferSource(),g=ac.createGain(),f=ac.createBiquadFilter();
    f.type='highpass';f.frequency.value=700;g.gain.value=.35;src.buffer=buf;src.connect(f);f.connect(g);g.connect(ac.destination);src.start();
  }catch(e){}
}
function burst(x,y,color,count,spread){
  for(let i=0;i<count;i++){
    const p=document.createElement('i');p.className='hp';p.style.left=x+'px';p.style.top=y+'px';
    p.style.background=Math.random()<.6?color:COLORS[Math.floor(Math.random()*COLORS.length)];document.body.appendChild(p);
    const a=Math.random()*Math.PI*2,r=rnd(spread*.4,spread);
    const an=p.animate([{transform:'translate(0,0) rotate(0)',opacity:1},{transform:`translate(${Math.cos(a)*r}px,${Math.sin(a)*r+rnd(20,80)}px) rotate(${rnd(-540,540)}deg)`,opacity:0}],{duration:rnd(600,1100),easing:'cubic-bezier(.2,.7,.3,1)'});
    an.onfinish=()=>p.remove();
  }
}
function pop(b){
  if(!b.isConnected)return;
  const r=b.querySelector('.hb-b').getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,c=b.style.getPropertyValue('--c');
  b.remove();live--;sound();
  const ring=document.createElement('i');ring.className='hring';ring.style.cssText=`left:${x-10}px;top:${y-10}px;width:20px;height:20px`;document.body.appendChild(ring);
  ring.animate([{transform:'scale(.5)',opacity:.9},{transform:'scale(4)',opacity:0}],{duration:380,easing:'ease-out'}).onfinish=()=>ring.remove();
  burst(x,y,c,16,90);
  popped++;cnt.textContent=popped;
  if(popped%10===0)celebrate();
  setTimeout(spawn,350);
}
function celebrate(){
  const m=document.createElement('div');m.id='gp-hmsg';m.textContent=popped>=30?'Wow, '+popped+' popped!':'Season’s greetings!';document.body.appendChild(m);setTimeout(()=>m.remove(),2500);
  for(let i=0;i<5;i++)setTimeout(()=>burst(rnd(innerWidth*.15,innerWidth*.85),rnd(innerHeight*.2,innerHeight*.6),COLORS[i%COLORS.length],26,170),i*140);
}
function start(){clearInterval(timer);if(off||reduce)return;for(let i=0;i<Math.min(5,MAX);i++)setTimeout(spawn,i*500);timer=setInterval(spawn,1300)}
function sync(){document.body.classList.toggle('hol-off',off);tog.textContent=off?'Balloons: off':'Balloons: on';tog.setAttribute('aria-pressed',String(!off));
  if(off){layer.replaceChildren();live=0;clearInterval(timer)}else start()}
tog.addEventListener('click',()=>{off=!off;try{localStorage.setItem(KEY,off?'1':'0')}catch(e){}sync()});
if(reduce){tog.hidden=true;root.querySelector('[data-hint]').hidden=true}
sync();
})();
