(()=>{
const CSRF=document.querySelector('meta[name=csrf]').content,BASE=document.body.dataset.base;
const PERMS=new Set((document.body.dataset.perms||'').split(','));const can=p=>PERMS.has(p);
const $=(s,r=document)=>r.querySelector(s);
function el(tag,a={},...kids){const e=document.createElement(tag);let val;
  for(const[k,v]of Object.entries(a)){if(v==null||v===false)continue;
    if(k==='class')e.className=v;else if(k==='value')val=v;else if(k.startsWith('on'))e[k]=v;else e.setAttribute(k,v===true?'':v)}
  kids.flat().forEach(c=>{if(c!=null&&c!==false)e.append(c.nodeType?c:document.createTextNode(c))});
  if(val!==undefined)e.value=val;return e}
let tt;function toast(m,bad){const t=$('#toast');t.textContent=m;t.className='on'+(bad?' bad':'');clearTimeout(tt);tt=setTimeout(()=>t.className='',3200)}
async function api(path,method='GET',body){
  const r=await fetch(BASE+'/api'+path,{method,headers:{'Content-Type':'application/json','X-CSRF':CSRF},body:body?JSON.stringify(body):undefined});
  const j=await r.json().catch(()=>({}));
  if(r.status===401||/Session expired/.test(j.error||'')){toast(j.error||'Please sign in again',1);setTimeout(()=>location.reload(),1200);throw new Error(j.error)}
  if(!r.ok||j.ok===false)throw new Error(j.error||'Request failed');return j}
const guard=fn=>async(...a)=>{try{await fn(...a)}catch(e){toast(e.message,1)}};
const KES=n=>'KES '+Number(n||0).toLocaleString();
const ic=d=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.innerHTML=d;return s};
const I={home:'<path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',inbox:'<path d="M3 13l3-8h12l3 8v6H3z"/><path d="M3 13h5l1 3h6l1-3h5"/>',pay:'<rect x="2" y="6" width="20" height="13" rx="2"/><path d="M2 10h20M6 15h4"/>',chart:'<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',text:'<path d="M4 6h16M4 12h16M4 18h10"/>',grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',pin:'<path d="M12 22s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',blocks:'<path d="M4 4h16v6H4zM4 14h9v6H4zM17 14h3v6h-3z"/>',plus:'<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',tag:'<path d="M20 12l-8 8-9-9V3h8z"/><circle cx="7.5" cy="7.5" r="1.3"/>',mega:'<path d="M3 11v3l14 5V6L3 11z"/><path d="M7 15v4"/>',cal:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',spark:'<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/>',link:'<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',db:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17.5" cy="9" r="2.5"/><path d="M16 14.2a5 5 0 0 1 6 4.8"/>',list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',lock:'<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'};
const PRESETS={
 balloons:`<style>.gpb{position:fixed;bottom:-140px;width:44px;height:56px;border-radius:50% 50% 48% 48%;opacity:.88;animation:gpb linear infinite}.gpb:after{content:"";position:absolute;left:50%;top:100%;height:46px;border-left:1px solid rgba(0,0,0,.3)}@keyframes gpb{to{transform:translate(28px,-130vh)}}</style>\n<script>(function(){var c=['#e30613','#f0b54a','#25d366','#3b82f6','#a855f7','#ec4899'],h='';for(var i=0;i<18;i++)h+='<i class="gpb" style="left:'+(Math.random()*94)+'%;background:'+c[i%6]+';animation-duration:'+(9+Math.random()*10)+'s;animation-delay:-'+(Math.random()*12)+'s"></i>';document.currentScript.insertAdjacentHTML('afterend',h)})()<\/script>`,
 snow:`<style>.gps{position:fixed;top:-30px;color:#d6ecff;text-shadow:0 0 4px rgba(0,0,0,.4);animation:gps linear infinite}@keyframes gps{to{transform:translate(40px,110vh) rotate(360deg)}}</style>\n<script>(function(){var h='';for(var i=0;i<40;i++)h+='<i class="gps" style="left:'+(Math.random()*100)+'%;font-size:'+(10+Math.random()*16)+'px;animation-duration:'+(7+Math.random()*9)+'s;animation-delay:-'+(Math.random()*12)+'s">❄</i>';document.currentScript.insertAdjacentHTML('afterend',h)})()<\/script>`,
 confetti:`<style>.gpc{position:fixed;top:-20px;width:9px;height:14px;opacity:.9;animation:gpc linear infinite}@keyframes gpc{to{transform:translate(60px,110vh) rotate(720deg)}}</style>\n<script>(function(){var c=['#e30613','#f0b54a','#25d366','#3b82f6','#a855f7','#ec4899'],h='';for(var i=0;i<60;i++)h+='<i class="gpc" style="left:'+(Math.random()*100)+'%;background:'+c[i%6]+';animation-duration:'+(4+Math.random()*6)+'s;animation-delay:-'+(Math.random()*8)+'s"></i>';document.currentScript.insertAdjacentHTML('afterend',h)})()<\/script>`};

let S,badge=0;const view=$('#view');
const NAV=[
 [null,[['overview','Overview','home']]],
 ['Work',[['inbox','Inbox','inbox','inbox'],['payments','M-Pesa payments','pay','payments'],['analytics','Visitors','chart','analytics']]],
 ['Content',[['texts','Page text','text','content'],['services','Services & steps','grid','content'],['projects','Projects','pin','content'],['blocks','News, reviews, FAQs','blocks','content'],['sections','Extra sections','plus','content'],['ads','Ads & offers','tag','content']]],
 ['Site-wide',[['announce','Announcement bar','mega','content'],['holidays','Holiday scheduler','cal','content'],['overlays','Custom effects','spark','content'],['links','Menu & footer links','link','content'],['versions','Version history','clock','publish']]],
 ['Safety',[['backups','Backups','db','backup'],['team','Team & roles','users','team'],['activity','Activity log','list','team'],['security','Login security','lock']]]];
const TITLES={};NAV.forEach(([,xs])=>xs.forEach(x=>TITLES[x[0]]=x[1]));
function drawNav(){const cur=(location.hash||'#overview').slice(1),kids=[];
  NAV.forEach(([g,xs])=>{const ok=xs.filter(x=>!x[3]||can(x[3]));if(!ok.length)return;if(g)kids.push(el('h6',{},g));
    ok.forEach(([k,l,i])=>kids.push(el('a',{href:'#'+k,class:k===cur?'on':'',onclick:()=>closeMenu()},ic(I[i]),l,k==='inbox'&&badge?el('span',{class:'dot'},badge):null)))});
  $('#nav').replaceChildren(...kids);$('#ttl').textContent=TITLES[cur]||'Overview'}
const closeMenu=()=>{$('#side').classList.remove('open');$('#scrim').classList.remove('on')};
const sub=t=>el('p',{class:'sub'},t);

// ---------- draft bar + preview + publish
function drawDraft(){const b=$('#draftbar');if(!can('content')){b.replaceChildren();return}
  const d=S.draft||{};const n=(d.changed||[]).length;
  const prev=el('button',{class:'btn sm',onclick:openPreview},'Preview');
  if(!d.exists){b.replaceChildren(el('div',{class:'dbar clean'},'All changes published',prev));return}
  b.replaceChildren(el('div',{class:'dbar'},'● '+(n?n+' unpublished change'+(n>1?'s':''):'Draft saved'),prev,
    el('button',{class:'btn sm ghost',onclick:guard(async()=>{if(!confirm('Throw away all unpublished changes?'))return;const j=await api('/discard','POST');S.site=j.site;S.draft=j.draft;drawDraft();toast(j.msg);route()})},'Discard'),
    can('publish')?el('button',{class:'btn sm red',onclick:publish},'Publish'):null))}
const publish=guard(async()=>{const j=await api('/publish','POST');S.site=j.site;S.draft=j.draft;drawDraft();toast(j.msg);route()});
function openPreview(){
  const f=el('iframe',{src:'/?preview=1',title:'Preview'});let w=el('div',{class:'pvwrap'});
  const size=x=>{f.style.width=x;f.style.maxWidth='100%'};
  w.append(el('div',{class:'pvtop'},el('b',{},'Preview'),el('span',{class:'muted'},'This is your draft. Visitors can’t see it yet.'),el('span',{class:'sp'}),
    el('button',{class:'btn sm',onclick:()=>size('100%')},'Desktop'),el('button',{class:'btn sm',onclick:()=>size('820px')},'Tablet'),el('button',{class:'btn sm',onclick:()=>size('390px')},'Phone'),
    el('button',{class:'btn sm',onclick:()=>{f.src='/?preview=1&t='+Date.now()}},'Refresh'),
    can('publish')&&S.draft.exists?el('button',{class:'btn sm red',onclick:async()=>{await publish();w.remove()}},'Publish'):null,
    el('button',{class:'btn sm',onclick:()=>w.remove()},'Close')),el('div',{class:'pvbody'},f));
  document.body.append(w)}

// ---------- generic list editor with drag-to-reorder
function field(it,[k,l,t,o]){
  const wide=(t==='l'||t==='c')?'wide':'';
  if(t==='b')return el('label',{class:'chk'},el('span',{class:'sw'},el('input',{type:'checkbox',checked:!!it[k],onchange:e=>it[k]=e.target.checked}),el('i')),l);
  if(t==='sel')return el('label',{class:wide},l,el('select',{value:it[k],onchange:e=>it[k]=e.target.value},o.map(x=>el('option',{value:x},x))));
  if(t==='l')return el('label',{class:wide},l,el('textarea',{value:it[k],oninput:e=>it[k]=e.target.value}));
  if(t==='c'){
    const ta=el('textarea',{class:'code',spellcheck:'false',value:it[k],oninput:e=>it[k]=e.target.value});
    if(k!=='html')return el('label',{class:wide},l,ta);
    const pv=el('div');
    const sel=el('select',{style:'width:auto',onchange:e=>{if(e.target.value&&(!it.html||confirm('Replace the current code with this template?'))){it.html=ta.value=PRESETS[e.target.value]}e.target.value=''}},el('option',{value:''},'Insert a template…'),...Object.keys(PRESETS).map(x=>el('option',{value:x},x)));
    const prev=el('button',{type:'button',class:'btn sm',onclick:()=>{pv.replaceChildren(el('iframe',{class:'pv',sandbox:'allow-scripts',srcdoc:'<body style="margin:0;font:13px system-ui;color:#888;background:#f3f3f6"><p style="padding:10px">Preview: effects run over your page like this.</p>'+it.html+'</body>'}))}},'Preview');
    return el('div',{class:'wide'},el('label',{},l,ta),el('div',{class:'bar'},sel,prev),pv)}
  return el('label',{class:wide},l,el('input',{type:t==='d'?'date':'text',value:it[k],oninput:e=>it[k]=e.target.value}))}

function listEditor(part,o){
  const schema=S.schemas[part];let items=JSON.parse(JSON.stringify(S.site[part])),dragI=-1;
  const box=el('div');
  const blank=()=>Object.assign(Object.fromEntries(schema.map(f=>[f[0],f[2]==='b'?true:f[2]==='sel'?f[3][0]:''])),o.blank||{});
  const move=(i,d)=>{const j=i+d;if(j<0||j>=items.length)return;[items[i],items[j]]=[items[j],items[i]];draw()};
  function card(it,i){
    const g=el('div',{class:'fgrid'});schema.forEach(f=>g.append(field(it,f)));
    const c=el('div',{class:'item'});
    const grip=el('span',{class:'grip',title:'Drag to reorder',onmousedown:()=>c.draggable=true,onmouseup:()=>c.draggable=false},'⋮⋮');
    c.append(el('div',{class:'ihead'},grip,el('b',{},it[o.title]||'New item'),el('span',{class:'sp'}),
      el('button',{type:'button',class:'btn sm',title:'Move up',onclick:()=>move(i,-1)},'↑'),el('button',{type:'button',class:'btn sm',title:'Move down',onclick:()=>move(i,1)},'↓'),
      el('button',{type:'button',class:'btn sm danger',onclick:()=>{if(confirm('Delete this item?')){items.splice(i,1);draw()}}},'Delete')),g);
    c.ondragstart=e=>{dragI=i;c.classList.add('drag');e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',String(i))};
    c.ondragend=()=>{c.draggable=false;c.classList.remove('drag');dragI=-1;box.querySelectorAll('.over').forEach(x=>x.classList.remove('over'))};
    c.ondragover=e=>{if(dragI<0)return;e.preventDefault();c.classList.add('over')};c.ondragleave=()=>c.classList.remove('over');
    c.ondrop=e=>{e.preventDefault();if(dragI<0||dragI===i)return;const[m]=items.splice(dragI,1);items.splice(i,0,m);dragI=-1;draw()};
    return c}
  function draw(){box.replaceChildren(...(items.length?items.map(card):[el('div',{class:'empty'},o.empty||'Nothing here yet. Use “Add” to create one.')]));o.onItems&&o.onItems(items)}
  draw();
  const save=guard(async()=>{const j=await api('/site/'+part,'PUT',{items});S.site=j.site;S.draft=j.draft;drawDraft();toast('Saved to your draft. Preview it, then Publish.')});
  const reset=guard(async()=>{if(!confirm('Restore the original content for this list? (Saved to your draft, not live yet.)'))return;const j=await api('/site/'+part+'/reset','POST');S.site=j.site;S.draft=j.draft;items=JSON.parse(JSON.stringify(S.site[part]));draw();drawDraft();toast('Defaults restored in your draft')});
  const n=el('div',{class:'panel'},o.heading?el('h2',{},o.heading):null,o.help?el('p',{class:'hint'},o.help):null,box,
    el('div',{class:'bar'},el('button',{type:'button',class:'btn',onclick:()=>{items.push(blank());draw()}},'+ Add'),...(o.templates||[]).map(([l,fn])=>el('button',{type:'button',class:'btn ghost',onclick:()=>{items.push(Object.assign(blank(),fn()));draw()}},l)),el('span',{class:'sp'}),
      el('button',{type:'button',class:'btn ghost',onclick:reset},'Restore defaults'),el('button',{type:'button',class:'btn red',onclick:save},'Save draft')));
  n.add=it=>{items.push(Object.assign(blank(),it));draw()};n.items=()=>items;return n}

// ---------- charts (plain SVG, no libraries)
function barChart(pts,fmt){
  const W=Math.max(300,Math.min(1100,view.clientWidth-72)),H=220,L=44,B=26,T=10,max=Math.max(1,...pts.map(p=>p.v)),bw=(W-L)/pts.length;
  const nice=(x=>{const p=Math.pow(10,Math.floor(Math.log10(x)));return Math.ceil(x/p)*p})(max);
  let h='';for(let i=0;i<=4;i++){const y=T+(H-T-B)*(1-i/4);h+=`<line class="g" x1="${L}" x2="${W}" y1="${y}" y2="${y}"/><text x="${L-6}" y="${y+4}" text-anchor="end">${(nice*i/4).toLocaleString()}</text>`}
  pts.forEach((p,i)=>{const bh=(H-T-B)*p.v/nice,x=L+i*bw+bw*.15;h+=`<rect class="b" rx="3" x="${x}" y="${H-B-bh}" width="${bw*.7}" height="${Math.max(bh,p.v?2:0)}"><title>${p.t}: ${fmt?fmt(p.v):p.v}</title></rect>`;
    if(pts.length<=14||i%Math.ceil(pts.length/8)===0)h+=`<text x="${x+bw*.35}" y="${H-8}" text-anchor="middle">${p.l}</text>`});
  const d=el('div');d.innerHTML=`<svg class="chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMinYMid meet" role="img">${h}</svg>`;return d}
function lineChart(a,b){
  const W=Math.max(300,Math.min(1100,view.clientWidth-72)),H=220,L=40,B=26,T=10,n=a.length,max=Math.max(1,...a.map(p=>p.v),...b.map(p=>p.v));
  const nice=(x=>{const p=Math.pow(10,Math.floor(Math.log10(x)));return Math.ceil(x/p)*p})(max);
  const X=i=>L+(W-L-8)*(n<2?0:i/(n-1)),Y=v=>T+(H-T-B)*(1-v/nice);
  let h='';for(let i=0;i<=4;i++){const y=T+(H-T-B)*(1-i/4);h+=`<line class="g" x1="${L}" x2="${W}" y1="${y}" y2="${y}"/><text x="${L-6}" y="${y+4}" text-anchor="end">${Math.round(nice*i/4)}</text>`}
  const path=s=>s.map((p,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(p.v).toFixed(1)).join('');
  h+=`<path class="area" d="${path(a)}L${X(n-1)} ${H-B}L${X(0)} ${H-B}Z"/><path class="l" d="${path(a)}"/><path class="l2" d="${path(b)}"/>`;
  a.forEach((p,i)=>{h+=`<circle cx="${X(i)}" cy="${Y(p.v)}" r="6" fill="transparent"><title>${p.t}: ${p.v} views, ${b[i].v} visitors</title></circle>`;if(i%Math.ceil(n/7)===0)h+=`<text x="${X(i)}" y="${H-8}" text-anchor="middle">${p.l}</text>`});
  const d=el('div');d.innerHTML=`<svg class="chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMinYMid meet" role="img">${h}</svg>`;return d}
function rank(items,label){if(!items.length)return el('div',{class:'muted'},'Nothing yet.');const m=Math.max(...items.map(x=>x.n));
  return el('div',{class:'rank'},items.map(x=>el('div',{class:'rk'},el('span',{},label?label(x):x.k),el('b',{},x.n.toLocaleString()),el('div',{class:'bar2'},el('i',{style:`width:${Math.max(3,x.n/m*100)}%`})))))}
const delta=(c,p)=>{if(!p)return null;const d=Math.round((c-p)/p*100);return el('em',{class:d>=0?'up':'down'},(d>=0?'▲ ':'▼ ')+Math.abs(d)+'%')};

// ---------- views
const V={};
V.overview=async()=>{
  const s=await api('/stats');badge=s.new||0;drawNav();
  const st=(n,l,x)=>el('div',{class:'stat'},el('b',{},n,x),el('span',{},l));
  const cards=[];
  if(can('inbox'))cards.push(st(s.new,'New messages & requests'),st(s.service,'Service requests'));
  if(can('payments'))cards.push(st(KES(s.raised),'Raised ('+s.donations+' payments)'),st(s.stuck,'Payments waiting 5+ min'));
  if(can('analytics'))cards.push(st(s.views7,'Page views, 7 days'),st(s.uniques7,'Visitors, 7 days'));
  if(can('content'))cards.push(st(s.announcement?'On':'Off','Announcement bar'),st(s.live_holidays,'Holiday effects live'),st(s.ads,'Ads live now'));
  const todo=[];
  if(s.new)todo.push(['inbox',s.new+' new message'+(s.new>1?'s':'')+' to answer']);
  if(s.stuck)todo.push(['payments',s.stuck+' payment'+(s.stuck>1?'s':'')+' may be stuck. Re-check them']);
  if(can('content')&&S.draft.exists)todo.push([null,'You have unpublished changes. Preview them, then Publish']);
  view.replaceChildren(sub('Welcome back, '+s.me.name.split('@')[0]+'. Here is what is happening on your site.'),el('div',{class:'stats'},cards),
    todo.length?el('div',{class:'panel'},el('h2',{},'Needs attention'),...todo.map(([h,t])=>el('p',{style:'margin:6px 0'},h?el('a',{href:'#'+h,style:'font-weight:600'},t+' →'):t))):null,
    can('inbox')?el('div',{class:'panel'},el('h2',{},'Latest messages'),s.recent.length?inboxTable(s.recent,()=>V.overview()):el('div',{class:'muted'},'No messages yet.')):null)};

function inboxTable(items,reload){
  const t=el('table'),tb=el('tbody');
  t.append(el('thead',{},el('tr',{},...['Type','From','When','Status'].map(h=>el('th',{},h)))),tb);
  items.forEach(it=>{
    const detail=el('tr',{class:'detail',hidden:true});
    const kv=el('div',{class:'kv'});Object.entries(it).filter(([k])=>!['id','type','status','created','ip'].includes(k)).forEach(([k,v])=>kv.append(el('b',{},k),el('span',{},v||'—')));
    const set=st=>guard(async()=>{await api('/inbox/'+it.id,'PATCH',{status:st});reload()});
    const phone=(it.phone||'').replace(/\D/g,'');
    detail.append(el('td',{colspan:4},kv,el('div',{class:'bar',style:'margin:0'},
      el('a',{class:'btn sm',href:'mailto:'+it.email+'?subject='+encodeURIComponent('Re: your '+(it.type==='service'?'service request':'message')+' to GEOPRAM')},'Reply by email'),
      phone?el('a',{class:'btn sm',target:'_blank',rel:'noopener',href:'https://wa.me/'+phone},'WhatsApp'):null,
      el('button',{class:'btn sm',onclick:set('read')},'Mark read'),el('button',{class:'btn sm',onclick:set('done')},'Mark done'),el('span',{class:'sp'}),
      el('button',{class:'btn sm danger',onclick:guard(async()=>{if(confirm('Delete permanently?')){await api('/inbox/'+it.id,'DELETE');reload()}})},'Delete'))));
    const chip=el('span',{class:'chip '+it.status},it.status);
    const row=el('tr',{class:'row',onclick:()=>{detail.hidden=!detail.hidden;if(!detail.hidden&&it.status==='new'){it.status='read';chip.className='chip read';chip.textContent='read';api('/inbox/'+it.id,'PATCH',{status:'read'}).catch(()=>{})}}},
      el('td',{},it.type==='service'?'Service request':'Message'),el('td',{},el('b',{},it.name),el('br'),el('small',{class:'muted'},it.email)),el('td',{},it.created),el('td',{},chip));
    tb.append(row,detail)});
  return el('div',{class:'tw'},t)}

V.inbox=async()=>{
  const ty=el('select',{style:'width:auto'},...[['','All types'],['contact','Messages'],['service','Service requests']].map(([v,l])=>el('option',{value:v},l)));
  const stt=el('select',{style:'width:auto'},...[['','Any status'],['new','New'],['read','Read'],['done','Done']].map(([v,l])=>el('option',{value:v},l)));
  const out=el('div');
  const load=guard(async()=>{const j=await api('/inbox?type='+ty.value+'&status='+stt.value);out.replaceChildren(j.items.length?inboxTable(j.items,load):el('div',{class:'empty'},'No messages match.'))});
  ty.onchange=stt.onchange=load;
  view.replaceChildren(sub('Contact messages and service requests. Each one is also emailed to you. Click a row to open it.'),el('div',{class:'bar',style:'margin-top:0'},ty,stt),out);load()};

// ----- M-Pesa
V.payments=async()=>{
  let page=1,mode='daily';
  const q=el('input',{placeholder:'Search phone, receipt, name, email…',style:'min-width:230px'}),
    st=el('select',{style:'width:auto'},...[['','Any status'],['success','Paid'],['pending','Waiting'],['failed','Failed'],['cancelled','Cancelled']].map(([v,l])=>el('option',{value:v},l))),
    from=el('input',{type:'date',style:'width:auto','aria-label':'From'}),to=el('input',{type:'date',style:'width:auto','aria-label':'To'});
  const qs=()=>new URLSearchParams({q:q.value,status:st.value,from:from.value,to:to.value}).toString();
  const sum=el('div',{class:'stats'}),tbl=el('div'),pager=el('div',{class:'pager'}),chartBox=el('div'),exp=el('span');
  const drawExport=()=>exp.replaceChildren(el('a',{class:'btn sm',href:BASE+'/api/payments/export?fmt=csv&'+qs()},'⬇ CSV'),' ',el('a',{class:'btn sm',href:BASE+'/api/payments/export?fmt=xlsx&'+qs()},'⬇ Excel'));
  const loadChart=guard(async()=>{const j=await api('/revenue?mode='+mode);
    const pts=j.points.map(p=>({v:p.amt,l:mode==='daily'?p.k.slice(8):new Date(p.k+'-01').toLocaleString('en',{month:'short'}),t:p.k}));
    chartBox.replaceChildren(el('div',{class:'bar',style:'margin:0 0 6px'},el('b',{},KES(j.total)),el('span',{class:'muted'},' from '+j.count+' payments, '+(mode==='daily'?'last 30 days':'last 12 months')),el('span',{class:'sp'}),
      el('div',{class:'tabs',style:'margin:0'},...[['daily','Daily'],['monthly','Monthly']].map(([k,l])=>el('button',{class:mode===k?'on':'',onclick:()=>{mode=k;loadChart()}},l)))),barChart(pts,KES))});
  const act=(p,what)=>guard(async()=>{
    if(what==='retry'&&!confirm('Send a NEW M-Pesa prompt to '+p.phone+' for '+KES(p.amount)+'?\n\nTip: Re-check first. If the customer already paid, a retry could charge them twice.'))return;
    const j=await api('/payments/'+p.pid+'/'+what,'POST');toast(j.msg||'Done');load()});
  const load=guard(async()=>{const j=await api('/payments?page='+page+'&'+qs());drawExport();
    const by=j.by,n=k=>(by[k]||{}).n||0;
    sum.replaceChildren(...[[KES((by.success||{}).amt),'Paid ('+n('success')+')'],[n('pending'),'Waiting'],[n('failed')+n('cancelled'),'Failed / cancelled'],[j.total,'Matching payments']].map(([a,b])=>el('div',{class:'stat'},el('b',{},a),el('span',{},b))));
    const t=el('table'),tb=el('tbody');t.append(el('thead',{},el('tr',{},...['When','Donor','Phone','Amount','Status','M-Pesa ref',''].map(h=>el('th',{},h)))),tb);
    j.items.forEach(p=>{const stuck=p.status==='pending'&&p.age_min>=5;
      tb.append(el('tr',{},el('td',{},p.created),el('td',{},p.name+(p.anonymous?' (private)':''),el('br'),el('small',{class:'muted'},p.email)),el('td',{},p.phone),el('td',{},KES(p.amount)),
        el('td',{},el('span',{class:'chip '+p.status},stuck?'stuck?':p.status),p.status!=='success'&&p.result_desc?el('br'):null,p.status!=='success'?el('small',{class:'muted'},p.result_desc||''):null,p.retry_of?el('br'):null,p.retry_of?el('small',{class:'muted'},'retry'):null,p.retried?el('br'):null,p.retried?el('small',{class:'muted'},'retried'):null),
        el('td',{},p.receipt||'—'),
        el('td',{style:'white-space:nowrap'},can('payments')&&p.status!=='success'?[p.checkout_id?el('button',{class:'btn sm',onclick:act(p,'recheck')},'Re-check'):null,' ',el('button',{class:'btn sm',onclick:act(p,'retry')},'Retry')]:null)))});
    tbl.replaceChildren(j.items.length?el('div',{class:'tw'},t):el('div',{class:'empty'},'No payments match these filters.'));
    pager.replaceChildren(el('span',{},'Page '+j.page+' of '+j.pages),el('button',{class:'btn sm',disabled:j.page<=1,onclick:()=>{page--;load()}},'← Prev'),el('button',{class:'btn sm',disabled:j.page>=j.pages,onclick:()=>{page++;load()}},'Next →'))});
  const go=()=>{page=1;load()};let dt;q.oninput=()=>{clearTimeout(dt);dt=setTimeout(go,350)};st.onchange=from.onchange=to.onchange=go;
  view.replaceChildren(sub('Every M-Pesa payment, with filters, a revenue chart, and tools for payments that are stuck. “Re-check” asks Safaricom what really happened. “Retry” sends a fresh prompt to the customer.'),
    el('div',{class:'panel'},el('h2',{},'Revenue'),chartBox),sum,
    el('div',{class:'bar',style:'margin-top:0'},q,st,from,to,el('span',{class:'sp'}),exp),tbl,pager);
  loadChart();load()};

// ----- Visitors
V.analytics=async()=>{
  let days=30;const out=el('div');
  const load=guard(async()=>{const j=await api('/analytics?days='+days);
    const st=(n,l,x)=>el('div',{class:'stat'},el('b',{},n.toLocaleString(),x),el('span',{},l));
    const clicks=j.clicks.reduce((a,c)=>a+c.n,0);
    const lab=d=>new Date(d+'T00:00').toLocaleDateString('en',{day:'numeric',month:'short'});
    out.replaceChildren(el('div',{class:'stats'},st(j.views,'Page views',delta(j.views,j.prev_views)),st(j.uniques,'Visitors',delta(j.uniques,j.prev_uniques)),st(clicks,'Button clicks'),st(j.uniques?Math.round(j.views/j.uniques*10)/10:0,'Views per visitor')),
      el('div',{class:'panel'},el('h2',{},'Traffic'),el('p',{class:'hint'},'Solid line: page views. Dashed line: visitors. Hover a point for the numbers.'),
        lineChart(j.series.map(p=>({v:p.v,l:lab(p.d),t:lab(p.d)})),j.series.map(p=>({v:p.u})))),
      el('div',{class:'cols'},
        el('div',{class:'panel'},el('h2',{},'Which buttons get clicked'),rank(j.clicks,x=>x.label)),
        el('div',{class:'panel'},el('h2',{},'Where visitors come from'),rank(j.refs,x=>x.k==='direct'?'Direct / unknown':x.k)),
        el('div',{class:'panel'},el('h2',{},'Parts of the page people reach'),rank(j.sections,x=>x.k)),
        el('div',{class:'panel'},el('h2',{},'Countries'),rank(j.countries,x=>x.k==='xx'?'Unknown':x.k.toUpperCase())),
        el('div',{class:'panel'},el('h2',{},'Devices'),rank(j.devices)),
        el('div',{class:'panel'},el('h2',{},'Top pages'),rank(j.pages))),
      el('p',{class:'muted',style:'font-size:12.5px'},'Private by design: no cookies, no outside tracker, no IP addresses stored. Visitors are counted with a daily scrambled code that cannot be reversed. Visitors who send “Do Not Track” and your own admin visits are not counted.'))});
  const r=el('select',{style:'width:auto',onchange:e=>{days=+e.target.value;load()}},...[7,30,90].map(d=>el('option',{value:d,selected:d===30},'Last '+d+' days')));
  view.replaceChildren(el('div',{class:'bar',style:'margin-top:0'},r),out);load()};

// ----- text / content
V.texts=async()=>{
  const vals={...S.site.texts};
  const panels=S.texts.map((g,gi)=>el('details',{class:'panel',open:gi===0},el('summary',{},g.group),el('div',{class:'fgrid'},...g.fields.map(f=>{
    const w=f.t==='l'?'wide':'';return el('label',{class:w},f.l,f.t==='l'?el('textarea',{value:vals[f.k],oninput:e=>vals[f.k]=e.target.value}):el('input',{value:vals[f.k],oninput:e=>vals[f.k]=e.target.value}))}))));
  view.replaceChildren(sub('Edit any heading, paragraph or contact detail. Changes are saved as a draft: use Preview to check them, then Publish.'),...panels,
    el('div',{class:'bar'},el('span',{class:'sp'}),el('button',{class:'btn ghost',onclick:guard(async()=>{if(!confirm('Restore ALL page text to the original wording in your draft?'))return;const j=await api('/site/texts/reset','POST');S.site=j.site;S.draft=j.draft;drawDraft();toast('Restored in draft');V.texts()})},'Restore defaults'),
      el('button',{class:'btn red',onclick:guard(async()=>{const j=await api('/site/texts','PUT',{texts:vals});S.site=j.site;S.draft=j.draft;drawDraft();toast('Saved to your draft. Preview it, then Publish.')})},'Save draft')))};
V.services=()=>view.replaceChildren(sub('The six service cards and the four “how we work” steps. Drag the ⋮⋮ handle to reorder.'),listEditor('services',{heading:'Service cards',title:'title'}),listEditor('steps',{heading:'How we work steps',title:'title'}));
V.projects=()=>view.replaceChildren(sub('Set a project to “live” to show a working link, “soon” to show it without a link, or “hidden” to remove it from the site.'),listEditor('projects',{heading:'Project cards',title:'title'}));
V.blocks=()=>{
  const defs=[['news','News & updates','Short updates shown as cards (newest first when every item has a date).',{heading:'',title:'title',empty:'No news yet. Add your first update.'}],
    ['testimonials','Testimonials','What clients say about you.',{title:'name',empty:'No testimonials yet.'}],
    ['logos','Client logos','A “Trusted by” strip under the top of the page. Use transparent PNG or SVG logos.',{title:'name',empty:'No logos yet.'}],
    ['faqs','FAQs','Questions and answers. Google can show these directly in search results.',{title:'q',empty:'No questions yet.'}]];
  const eds=defs.map(([k,,h,o])=>{const e=listEditor(k,{...o,help:h});e.hidden=true;return e});let cur=0;
  const tabs=el('div',{class:'tabs'});const show=i=>{cur=i;eds.forEach((e,j)=>e.hidden=j!==i);[...tabs.children].forEach((b,j)=>b.className=j===i?'on':'')};
  defs.forEach(([,l],i)=>tabs.append(el('button',{onclick:()=>show(i)},l)));
  view.replaceChildren(sub('Add and edit the blocks that appear on your page. A block only shows once it has at least one item that is switched on. Edit each block’s headings in Page text.'),tabs,...eds);show(0)};
V.sections=()=>view.replaceChildren(sub('Add your own sections (partners, a team intro…). HTML is allowed in the content box.'),listEditor('sections',{heading:'Custom sections',title:'title',empty:'No extra sections. Add one to show new content on the page.'}));
V.ads=()=>view.replaceChildren(sub('Banner = a slim bar at the top. Card = a tile in a “News & offers” section. Pop-up = shown once per visit. Use direct image links (https://…).'),listEditor('ads',{heading:'Ads',title:'title',empty:'No ads yet. Add one to promote something.'}));
V.announce=()=>{
  const nextXmas=()=>{const d=new Date();const y=d.getMonth()===11&&d.getDate()>25?d.getFullYear()+1:d.getFullYear();return y};
  view.replaceChildren(sub('A message across the very top of your site, for example “We’re closed 25 Dec to 2 Jan”. Set “Show from” and “Hide after” dates and it switches itself on and off. The first live message is shown.'),
    listEditor('announcements',{heading:'Announcements',title:'text',empty:'No announcements. Add one, or start from a template.',
      templates:[['+ Closed for holidays',()=>{const y=nextXmas();return{text:'We’re closed 25 Dec to 2 Jan. We’ll reply as soon as we’re back.',style:'notice',start:y+'-12-15',end:(y+1)+'-01-02',dismissible:true}}],
                 ['+ New offer',()=>({text:'New: survey equipment hire is open for bookings.',link_text:'Book now',url:'#hire',style:'promo',dismissible:true})]]}))};
V.overlays=()=>view.replaceChildren(sub('Advanced: paste your own HTML/CSS/JS to float over the whole page between two dates. For ready-made holiday effects use the Holiday scheduler. Only paste code you trust: it runs on your public site.'),listEditor('overlays',{heading:'Custom effects',title:'name',empty:'No effects yet. Add one and insert a template.'}));
V.links=()=>view.replaceChildren(sub('Switch a link off to remove it from the site.'),listEditor('nav_links',{heading:'Top menu',title:'label'}),listEditor('footer_links',{heading:'Footer “Explore” list',title:'label'}));

// ----- holiday scheduler
const EFF={pop:'Pop-the-balloons game',balloons:'Floating balloons',snow:'Snow',confetti:'Confetti',greeting:'Greeting only'};
V.holidays=()=>{
  let year=new Date().getFullYear();const calBox=el('div',{class:'cal'}),preBox=el('div',{class:'pre'}),pyr=el('div',{class:'tabs'});let ed;
  const active=(h,iso)=>{if(!h.enabled||!h.start||!h.end)return false;if(!h.yearly)return h.start<=iso&&iso<=h.end;const a=h.start.slice(5),b=h.end.slice(5),c=iso.slice(5);return a<=b?(a<=c&&c<=b):(c>=a||c<=b)};
  const drawCal=items=>{const today=new Date().toISOString().slice(0,10);
    calBox.replaceChildren(...Array.from({length:12},(_,m)=>{const first=new Date(year,m,1),n=new Date(year,m+1,0).getDate(),g=el('div',{class:'dg'});
      'MTWTFSS'.split('').forEach(c=>g.append(el('span',{class:'h'},c)));for(let i=0;i<(first.getDay()+6)%7;i++)g.append(el('span'));
      for(let d=1;d<=n;d++){const iso=`${year}-${String(m+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`,h=items.find(x=>active(x,iso));g.append(el('span',{class:(h?'on ':'')+(iso===today?'tdy':''),title:h?h.name+' ('+EFF[h.effect]+')':''},d))}
      return el('div',{class:'mon'},el('h4',{},first.toLocaleString('en',{month:'long'})+' '+year),g)}))};
  const drawPre=()=>{const P=S.presets[year]||[];preBox.replaceChildren(...P.map(p=>el('div',{class:'pc'},el('b',{},p.name),el('small',{},p.start+' → '+p.end),el('small',{},EFF[p.effect]+' · '+p.note),
      el('button',{class:'btn sm',onclick:()=>{const {note,...it}=p;ed.add({...it,enabled:true});toast('Added below. Press Save draft to keep it.')}},'+ Add to calendar'))))};
  const setYear=y=>{year=y;[...pyr.children].forEach(b=>b.className=+b.dataset.y===y?'on':'');drawCal(ed.items());drawPre()};
  ed=listEditor('holidays',{heading:'Your scheduled effects',help:'Switch a holiday on or off, change its dates or effect. “Repeat every year” runs it on the same dates each year (use it for fixed days like Christmas or Madaraka Day). Eid dates move each year, so those are added for one year at a time.',title:'name',empty:'Nothing scheduled. Add a preset above.',onItems:i=>calBox.isConnected&&drawCal(i)});
  Object.keys(S.presets).forEach(y=>pyr.append(el('button',{'data-y':y,onclick:()=>setYear(+y)},y)));
  view.replaceChildren(sub('Pick a holiday, choose an effect, and it switches itself on and off. Red days on the calendar are when an effect is running.'),
    el('div',{class:'panel'},el('h2',{},'Calendar'),calBox),
    el('div',{class:'panel'},el('h2',{},'Presets'),el('p',{class:'hint'},'Kenyan and religious holidays with dates filled in. Eid dates are estimates: change them if the moon sighting differs.'),pyr,preBox),ed);
  setYear(year)};

// ----- version history
V.versions=async()=>{
  const j=await api('/versions');
  const t=el('table'),tb=el('tbody');t.append(el('thead',{},el('tr',{},...['When','By','What happened',''].map(h=>el('th',{},h)))),tb);
  j.items.forEach((v,i)=>tb.append(el('tr',{},el('td',{},v.when),el('td',{},v.by),el('td',{},v.note,i===0?el('span',{class:'chip ok',style:'margin-left:8px'},'live now'):null),
    el('td',{},i===0?null:el('button',{class:'btn sm',onclick:guard(async()=>{if(!confirm('Make this older version live now? Your current live version stays in the list so you can undo this.'))return;const r=await api('/versions/'+v.id+'/restore','POST');S.site=r.site;S.draft=r.draft;drawDraft();toast(r.msg);V.versions()})},'Restore')))));
  view.replaceChildren(sub('Every time you publish, a copy is kept (the last 40). Made a mistake? Restore an earlier version in one click.'),j.items.length?el('div',{class:'tw'},t):el('div',{class:'empty'},'Nothing published yet. Versions appear after your first publish.'))};

// ----- backups
V.backups=async()=>{
  const j=await api('/backup');let st=j.settings;const out=el('div');
  const fmts=new Set(st.formats);
  function draw(){
    const emailIn=el('input',{type:'email',placeholder:'new@email.com'}),codeIn=el('input',{inputmode:'numeric',maxlength:6,placeholder:'6-digit code',hidden:true,style:'max-width:160px'});let sent=false;
    const chg=el('button',{class:'btn sm',onclick:guard(async()=>{
      if(!sent){await api('/backup/email/send','POST',{email:emailIn.value});sent=true;codeIn.hidden=false;chg.textContent='Confirm code';toast('We sent a code to '+emailIn.value);return}
      await api('/backup/email/verify','POST',{email:emailIn.value,code:codeIn.value});toast('Backup email changed');V.backups()})},'Send code');
    const freq=el('select',{style:'width:auto',onchange:e=>st.freq=e.target.value},...[['weekly','Every week'],['daily','Every day'],['monthly','Every month'],['off','Off']].map(([v,l])=>el('option',{value:v,selected:st.freq===v},l)));
    const chk=(k,l)=>el('label',{class:'chk',style:'grid-column:auto'},el('span',{class:'sw'},el('input',{type:'checkbox',checked:fmts.has(k),onchange:e=>e.target.checked?fmts.add(k):fmts.delete(k)}),el('i')),l);
    out.replaceChildren(
      el('div',{class:'panel'},el('h2',{},'Download a backup now'),el('p',{class:'hint'},'Contains your page content, messages ('+j.counts.messages+'), payments ('+j.counts.payments+'), team and daily visitor numbers. Two formats, both complete:'),
        el('div',{class:'bar',style:'margin:0'},el('a',{class:'btn red',href:BASE+'/api/backup/download?fmt=json'},'⬇ JSON (complete copy, can be restored)'),el('a',{class:'btn',href:BASE+'/api/backup/download?fmt=xlsx'},'⬇ Excel (easy to read and filter)'))),
      el('div',{class:'panel'},el('h2',{},'Automatic backup by email'),el('p',{class:'hint'},'Sent to '+(st.email||'(no email set)')+(j.settings.last?'. Last one: '+j.settings.last+' ('+(st.last_status||'sent')+')':'. None sent yet')+'. The email contains customer details, so use an address only you can read.'),
        el('div',{class:'fgrid'},el('label',{},'How often',freq),el('div',{},el('label',{},'Files to attach'),el('div',{class:'bar',style:'margin:6px 0 0'},chk('json','JSON'),chk('xlsx','Excel')))),
        el('div',{class:'bar'},el('button',{class:'btn red',onclick:guard(async()=>{await api('/backup/settings','PUT',{freq:st.freq,formats:[...fmts]});toast('Backup settings saved')})},'Save'),
          el('button',{class:'btn',onclick:guard(async e=>{const b=e.target;b.disabled=true;try{const r=await api('/backup/send-now','POST');toast(r.msg)}finally{b.disabled=false}})},'Email me a backup now'))),
      el('div',{class:'panel'},el('h2',{},'Change the backup email'),el('p',{class:'hint'},'We email a code to the new address first, so nobody can redirect your backups by mistake.'),el('div',{class:'bar',style:'margin:0'},emailIn,codeIn,chg)),
      can('content')?el('div',{class:'panel'},el('h2',{},'Restore page content from a backup'),el('p',{class:'hint'},'Choose a JSON backup. Its page content loads into your draft (nothing goes live) so you can preview it first. Messages and payments are never overwritten.'),
        el('input',{type:'file',accept:'.json,application/json',onchange:guard(async e=>{const f=e.target.files[0];if(!f)return;let d;try{d=JSON.parse(await f.text())}catch(_){throw new Error('That file isn’t valid JSON.')}
          if(!confirm('Load page content from '+f.name+' into your draft?'))return;const r=await api('/backup/restore','POST',{content:d.content});S.site=r.site;S.draft=r.draft;drawDraft();toast(r.msg)})})):null)}
  draw();view.replaceChildren(sub('Keep a safe copy of everything. JSON is the complete copy used for restoring; Excel is for reading and sharing with your accountant.'),out)};

// ----- team
V.team=async()=>{
  const j=await api('/team');const roleSel=(v,on)=>el('select',{style:'width:auto',onchange:on},...Object.entries(j.roles).map(([k,r])=>el('option',{value:k,selected:k===v},r.label)));
  const t=el('table'),tb=el('tbody');t.append(el('thead',{},el('tr',{},...['Person','Role','Active','Added',''].map(h=>el('th',{},h)))),tb);
  j.owners.forEach(o=>tb.append(el('tr',{},el('td',{},el('b',{},o)),el('td',{},el('span',{class:'chip blue'},'Owner')),el('td',{},'—'),el('td',{},'Set in server settings'),el('td',{}))));
  j.items.forEach(a=>tb.append(el('tr',{},el('td',{},el('b',{},a.name||a.email),el('br'),el('small',{class:'muted'},a.email)),
    el('td',{},roleSel(a.role,guard(async e=>{await api('/team/'+a.id,'PATCH',{role:e.target.value});toast('Role changed. They were signed out.')}))),
    el('td',{},el('span',{class:'sw'},el('input',{type:'checkbox',checked:a.active!==false,onchange:guard(async e=>{await api('/team/'+a.id,'PATCH',{active:e.target.checked});toast(e.target.checked?'Access restored':'Access paused')})}),el('i'))),
    el('td',{},a.created),el('td',{style:'white-space:nowrap'},el('button',{class:'btn sm',onclick:guard(async()=>{await api('/team/'+a.id+'/signout','POST');toast('Signed out everywhere')})},'Sign out'),' ',
      el('button',{class:'btn sm danger',onclick:guard(async()=>{if(confirm('Remove '+a.email+'?')){await api('/team/'+a.id,'DELETE');V.team()}})},'Remove')))));
  const em=el('input',{type:'email',placeholder:'name@email.com'}),nm=el('input',{placeholder:'Name'}),rs=roleSel('support',()=>{});
  view.replaceChildren(sub('Give staff only the access they need. They sign in with their own email and a 6-digit code.'),
    el('div',{class:'panel'},el('h2',{},'Add someone'),el('div',{class:'fgrid'},el('label',{},'Name',nm),el('label',{},'Email',em),el('label',{},'Role',rs)),
      el('div',{class:'bar'},el('button',{class:'btn red',onclick:guard(async()=>{await api('/team','POST',{name:nm.value,email:em.value,role:rs.value});toast('Added. We emailed them how to sign in.');V.team()})},'Add'))),
    el('div',{class:'tw'},t),
    el('div',{class:'panel',style:'margin-top:16px'},el('h2',{},'What each role can do'),...Object.values(j.roles).map(r=>el('p',{style:'margin:6px 0'},el('b',{},r.label+': '),r.desc))))};
V.activity=async()=>{const j=await api('/activity');
  const t=el('table'),tb=el('tbody');t.append(el('thead',{},el('tr',{},...['When','Who','Did what','Details'].map(h=>el('th',{},h)))),tb);
  j.items.forEach(x=>tb.append(el('tr',{},el('td',{},x.time),el('td',{},x.who,x.role?el('small',{class:'muted'},' · '+x.role):null),el('td',{},x.action),el('td',{class:'muted'},x.detail||''))));
  view.replaceChildren(sub('Who changed what, newest first (kept for a year).'),j.items.length?el('div',{class:'tw'},t):el('div',{class:'empty'},'Nothing recorded yet.'))};
V.security=async()=>{const j=await api('/security');
  const t=el('table'),tb=el('tbody');t.append(el('thead',{},el('tr',{},...['When','Who','Result','From'].map(h=>el('th',{},h)))),tb);
  j.logins.forEach(x=>tb.append(el('tr',{},el('td',{},x.time),el('td',{},x.email),el('td',{},el('span',{class:'chip '+(x.ok?'ok':'bad')},x.ok?'signed in':'failed'),x.note?el('small',{class:'muted'},' '+x.note):null),el('td',{},el('small',{class:'muted'},x.ip+' · '+(x.ua||'').slice(0,60))))));
  view.replaceChildren(sub('Protection is on: '+j.lock_after+' wrong codes in 15 minutes locks sign-in for '+j.lock_minutes+' minutes (and you get an email). Sessions end after '+j.session_hours+' hours.'),
    el('div',{class:'panel'},el('h2',{},'Sign out of all devices'),el('p',{class:'hint'},'Use this if you lost a phone or think someone else got in. You will be signed out here too.'),
      el('button',{class:'btn red',onclick:guard(async()=>{if(!confirm('Sign out of every device, including this one?'))return;await api('/signout-all','POST');location.reload()})},'Sign out everywhere')),
    el('h2',{style:'font-size:15.5px;margin:18px 0 10px'},'Recent sign-ins'),j.logins.length?el('div',{class:'tw'},t):el('div',{class:'empty'},'No sign-ins recorded yet.'))};

async function route(){
  let k=(location.hash||'#overview').slice(1);const nav=NAV.flatMap(x=>x[1]).find(x=>x[0]===k);
  if(!nav||(nav[3]&&!can(nav[3]))){k='overview';history.replaceState(null,'','#overview')}
  drawNav();view.replaceChildren(el('p',{class:'muted'},'Loading…'));
  try{await V[k]()}catch(e){toast(e.message,1)}scrollTo(0,0)}
$('#out').onclick=guard(async()=>{await api('/logout','POST');location.reload()});
$('#menu').onclick=()=>{$('#side').classList.toggle('open');$('#scrim').classList.toggle('on')};$('#scrim').onclick=closeMenu;
addEventListener('hashchange',route);
(async()=>{try{S=await api('/site');drawDraft()}catch(e){if(/role/.test(e.message)){S={site:{},draft:{},schemas:{},texts:[],presets:{}}}else{toast(e.message,1);return}}route()})();
})();
