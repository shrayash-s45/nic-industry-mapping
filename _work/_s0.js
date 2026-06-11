
const R = window.NIC_RECORDS, IND = window.CRISIL_INDUSTRIES, SEC = window.CRISIL_SECTORS, ST = window.NIC_STATS;
const state = { q:'', vers:new Set(), tiers:new Set(), industry:null };

// stats line
document.getElementById('stats').innerHTML =
  `<b>${ST.codes.toLocaleString()}</b> NIC codes · <b>${ST.total.toLocaleString()}</b> version-rows · `+
  `<b>${ST.pct}%</b> mapped · <b>${ST.industries}</b> industries / ${ST.sectors} sectors`;

// group records by code
const byCode = new Map();
for (const r of R){ if(!byCode.has(r.c)) byCode.set(r.c, []); byCode.get(r.c).push(r); }
for (const [,rs] of byCode) rs.sort((a,b)=>b.v.localeCompare(a.v)); // 2025 first
// precompute weighted search fields per code (industry > description > section)
const SI = new Map();
for (const [c,rs] of byCode){
  let prim='', sec='', desc='', secn='';
  for (const r of rs){
    const I=IND[r.pi];
    prim += ' ' + (I ? I.name+' '+r.pi+' '+I.sectorName : r.pi);
    (r.si||[]).forEach(s=>{ const J=IND[s]; sec += ' ' + (J ? J.name+' '+s : s); });
    desc += ' ' + r.d; secn += ' ' + (r.s||'');
  }
  prim=prim.toLowerCase(); sec=sec.toLowerCase(); desc=desc.toLowerCase(); secn=secn.toLowerCase();
  SI.set(c, {prim, sec, desc, secn, all:(c+' '+prim+' '+sec+' '+desc+' '+secn)});
}
const codeCount = new Map(); // industry -> #codes (for sidebar counts)
for (const [c,rs] of byCode){ const s=new Set(); rs.forEach(r=>s.add(r.pi)); s.forEach(i=>codeCount.set(i,(codeCount.get(i)||0)+1)); }

// build sidebar
const sectorsEl = document.getElementById('sectors');
for (const [sk, sv] of Object.entries(SEC)){
  const d = document.createElement('details'); d.className='sector';
  const tot = sv.industries.reduce((n,i)=>n+(codeCount.get(i)||0),0);
  d.innerHTML = `<summary>${sv.name} <span class="pill">· ${tot}</span></summary>`;
  for (const ind of sv.industries){
    const row = document.createElement('div'); row.className='ind'; row.dataset.ind=ind;
    row.innerHTML = `<span>${IND[ind].name}</span><span class="n">${codeCount.get(ind)||0}</span>`;
    row.onclick = ()=>{ state.industry = state.industry===ind?null:ind; state.q=''; document.getElementById('q').value=''; render(); };
    d.appendChild(row);
  }
  sectorsEl.appendChild(d);
}

// chips
document.querySelectorAll('#verchips .chip').forEach(ch=>ch.onclick=()=>{
  const v=ch.dataset.ver; state.vers.has(v)?state.vers.delete(v):state.vers.add(v); ch.classList.toggle('active'); render(); });
document.querySelectorAll('#tierchips .chip.tier').forEach(ch=>ch.onclick=()=>{
  const t=ch.dataset.tier; state.tiers.has(t)?state.tiers.delete(t):state.tiers.add(t); ch.classList.toggle('active'); render(); });
document.getElementById('clearf').onclick=()=>{
  state.vers.clear(); state.tiers.clear(); state.industry=null;
  document.querySelectorAll('.chip.active').forEach(c=>c.classList.remove('active')); render(); };

// search input (debounced)
let tmr; const qEl=document.getElementById('q');
qEl.oninput=()=>{ clearTimeout(tmr); tmr=setTimeout(()=>{ state.q=qEl.value.trim(); state.industry=null; render(); },120); };

function esc(s){return s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function hi(text, toks){ let t=esc(text); for(const tk of toks){ if(tk.length<2)continue;
  t=t.replace(new RegExp('('+tk.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','ig'),'<mark>$1</mark>'); } return t; }

function scoreCode(code, toks, isNum, qfull){
  const f=SI.get(code);
  if(isNum){ if(code===state.q) return 100000; if(code.startsWith(state.q)) return 90000-code.length*100;
             if(f.all.includes(state.q)) return 300; return -1; }
  for(const tk of toks){ if(!f.all.includes(tk)) return -1; }   // AND-match gate
  let s=0;
  for(const tk of toks){
    if(f.prim.includes(tk)) s+=200; else if(f.sec.includes(tk)) s+=80;
    if(f.desc.includes(tk)) s += f.desc.indexOf(tk)<28 ? 70 : 35;
    if(f.secn.includes(tk)) s+=8;
    if(code.startsWith(tk)) s+=400;
  }
  if(f.prim.includes(qfull)) s+=320;     // whole-query matches an industry name
  if(f.desc.includes(qfull)) s+=140;     // whole-query phrase in a description
  return s;
}

function passFilters(rs){
  return rs.filter(r=>{
    if(state.vers.size && !state.vers.has(r.v)) return false;
    if(state.tiers.size && !state.tiers.has(r.t)) return false;
    if(state.industry && r.pi!==state.industry && !(r.si||[]).includes(state.industry)) return false;
    return true;
  });
}

function render(){
  const list=document.getElementById('list'), rc=document.getElementById('rcount');
  document.querySelectorAll('.ind').forEach(e=>e.classList.toggle('active', e.dataset.ind===state.industry));
  let codes;
  const toks = state.q.toLowerCase().split(/\s+/).filter(Boolean);
  const isNum = /^\d+$/.test(state.q);
  if(state.industry && !state.q){
    codes = [...byCode.keys()].filter(c=>byCode.get(c).some(r=>r.pi===state.industry||(r.si||[]).includes(state.industry)));
    codes.sort((a,b)=>a.localeCompare(b));
  } else if(!state.q){
    rc.textContent='';
    list.innerHTML=`<div class="empty"><div class="big">🔎</div>Type a <b>NIC code</b> or a <b>business activity</b> above,<br>or pick a CRISIL industry on the left to see every NIC code mapped to it.</div>`;
    return;
  } else {
    const scored=[];
    const qf=state.q.toLowerCase();
    for(const c of byCode.keys()){ const sc=scoreCode(c,toks,isNum,qf); if(sc>=0) scored.push([c,sc]); }
    scored.sort((a,b)=> b[1]-a[1] || a[0].localeCompare(b[0]));
    codes=scored.map(x=>x[0]);
  }
  // apply filters at record level; drop codes with no surviving rows
  const out=[];
  for(const c of codes){ const rs=passFilters(byCode.get(c)); if(rs.length) out.push([c,rs]); }
  const LIM=400, shown=out.slice(0,LIM);
  rc.innerHTML = state.industry && !state.q
    ? `<b>${out.length}</b> NIC codes mapped to <b>${IND[state.industry].name}</b>${out.length>LIM?` (showing ${LIM})`:''}`
    : `<b>${out.length}</b> match${out.length===1?'':'es'}${out.length>LIM?` (showing first ${LIM})`:''}`;
  if(!out.length){ list.innerHTML=`<div class="empty">No matches. Try fewer words or a different term.</div>`; return; }
  list.innerHTML = shown.map(([c,rs])=>card(c,rs,toks,isNum)).join('');
  // wire secondary/industry chips
  list.querySelectorAll('[data-jump]').forEach(el=>el.onclick=()=>{
    state.industry=el.dataset.jump; state.q=''; qEl.value=''; render();
    document.querySelector('section.results').scrollTop=0;
  });
}

function tierTag(t){ return `<span class="tier t-${t}">${t}</span>`; }
function indBlock(r){
  if(r.pi==='none') return `<div class="ind-block"><div class="ind-label">CRISIL Industry</div>`+
     `<div class="pind" style="color:var(--weak)">— out of coverage ${tierTag('none')}</div></div>`;
  const si=(r.si||[]).filter(s=>s&&s!=='none').map(s=>`<span class="schip" data-jump="${s}">${IND[s]?IND[s].name:s}</span>`).join('');
  return `<div class="ind-block">
     <div class="ind-label">CRISIL Industry</div>
     <div class="pind"><span data-jump="${r.pi}" style="cursor:pointer">${IND[r.pi]?IND[r.pi].name:r.pi}</span> ${tierTag(r.t)}</div>
     <div class="psec">${IND[r.pi]?IND[r.pi].sectorName:''} sector</div>
     ${si?`<div class="si"><span class="ind-label" style="margin:4px 0 0">also relevant</span> ${si}</div>`:''}</div>`;
}
function card(code, rs, toks, isNum){
  const sec = rs[0].s || '';
  const head = `<div class="top"><span class="code">${isNum?hi(code,[state.q]):code}</span>`+
    rs.map(r=>`<span class="vbadge">NIC-${r.v}</span>`).join('')+
    `<span class="secname">${esc(sec)}</span></div>`;
  const lines = rs.map(r=>`<div class="verline"><span class="vtag">${r.v}</span>`+
     `<span class="desc">${isNum?esc(r.d):hi(r.d,toks)} <span class="lvl">· ${({cla:'class',sub:'sub-class',gro:'group',div:'division'}[r.l]||r.l)}</span></span>`+
     indBlock(r)+`</div>`).join('');
  return `<div class="card">${head}${lines}</div>`;
}
render();
