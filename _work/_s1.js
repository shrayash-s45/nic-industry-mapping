
/* ---------- layout height + tab switching ---------- */
const headerEl = document.querySelector('header');
function setContentH(){
  document.documentElement.style.setProperty('--content-h', (window.innerHeight - headerEl.offsetHeight) + 'px');
}
setContentH(); window.addEventListener('resize', ()=>{ setContentH(); if(graphReady) GR.resize(); });

let graphReady = false;
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
  t.classList.add('active');
  const g = t.dataset.tab==='graph';
  document.querySelectorAll('.search-only').forEach(e=>e.style.display = g?'none':'');
  document.getElementById('view-search').style.display = g?'none':'flex';
  document.getElementById('view-graph').style.display = g?'block':'none';
  setContentH();
  if(g){ if(!graphReady){ GR.init(); graphReady=true; } GR.resize(); GR.focusReset(); }
});

/* ---------- force-directed graph: NIC codes <-> CRISIL industries ---------- */
const GR = (function(){
  let cv, ctx, tip, W=800, H=600, dpr=1;
  let tx=0, ty=0, scale=0.85;
  let nodes=[], links=[], byNid=new Map(), expanded=new Set();
  let hover=null, drag=null, panning=false, downX=0, downY=0, moved=false, raf=null, alpha=0;
  const PAL=['#e8590c','#1971c2','#2f9e44','#9c36b5','#c2255c','#0c8599','#f08c00','#5f3dc4',
             '#37b24d','#1098ad','#d6336c','#4263eb','#74b816','#ae3ec9','#0ca678','#e67700'];
  const sectorList=Object.keys(SEC), scolor={};
  sectorList.forEach((s,i)=>scolor[s]=PAL[i%PAL.length]);
  const indCodes=new Map();           // industry -> [{c,v,d,l,t}], primary of latest version
  for(const [c,rs] of byCode){ const r=rs[0]; if(r.pi==='none')continue;
    (indCodes.get(r.pi)||indCodes.set(r.pi,[]).get(r.pi)).push({c,v:r.v,d:r.d,l:r.l,t:r.t}); }
  for(const [,a] of indCodes) a.sort((x,y)=>(x.l==='cla'?0:1)-(y.l==='cla'?0:1)||x.c.localeCompare(y.c));
  const CAP=42;

  function add(n){ n.x=n.x??(W/2+(Math.random()-.5)*260); n.y=n.y??(H/2+(Math.random()-.5)*260);
                  n.vx=0; n.vy=0; nodes.push(n); byNid.set(n.id,n); return n; }
  function rebuildLinks(){
    links=[];
    for(const [ik,iv] of Object.entries(IND)) if(byNid.has('i:'+ik)) links.push({a:'s:'+iv.sector,b:'i:'+ik});
    for(const ik of expanded) for(const n of nodes) if(n.type==='code'&&n.ind===ik) links.push({a:'i:'+ik,b:n.id});
  }
  function buildBase(){
    nodes=[]; byNid.clear(); expanded.clear();
    for(const s of sectorList) add({id:'s:'+s,type:'sector',label:SEC[s].name,sector:s,r:16});
    for(const [ik,iv] of Object.entries(IND)){
      const n=(indCodes.get(ik)||[]).length;
      add({id:'i:'+ik,type:'industry',ind:ik,label:iv.name,sector:iv.sector,n,r:7+Math.min(15,Math.sqrt(n))});
    }
    rebuildLinks(); alpha=1;
  }
  function expand(ik){
    if(expanded.has(ik)||!byNid.has('i:'+ik)) return;
    expanded.add(ik);
    const hub=byNid.get('i:'+ik), arr=indCodes.get(ik)||[];
    arr.slice(0,CAP).forEach(cc=>{
      const id='c:'+ik+':'+cc.c+':'+cc.v;
      if(!byNid.has(id)) add({id,type:'code',ind:ik,code:cc.c,ver:cc.v,desc:cc.d,lvl:cc.l,tier:cc.t,
        sector:IND[ik].sector,r:4.2,x:hub.x+(Math.random()-.5)*90,y:hub.y+(Math.random()-.5)*90});
    });
    hub.more=Math.max(0,arr.length-CAP);
    rebuildLinks(); alpha=1;
  }
  function collapse(ik){
    expanded.delete(ik);
    nodes=nodes.filter(n=>!(n.type==='code'&&n.ind===ik));
    byNid.clear(); nodes.forEach(n=>byNid.set(n.id,n));
    const hub=byNid.get('i:'+ik); if(hub) hub.more=0;
    rebuildLinks(); alpha=1;
  }

  function tick(){
    if(alpha<0.004) return; alpha*=0.986;
    const cx=W/2, cy=H/2, n=nodes.length;
    for(let i=0;i<n;i++){ const a=nodes[i];
      for(let j=i+1;j<n;j++){ const b=nodes[j];
        let dx=a.x-b.x, dy=a.y-b.y, d2=dx*dx+dy*dy+0.01;
        if(d2>140000) continue;
        const d=Math.sqrt(d2), rep=((a.type==='code'&&b.type==='code')?220:1700)/d2;
        const fx=dx/d*rep, fy=dy/d*rep; a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;
      }
      a.vx+=(cx-a.x)*0.0016; a.vy+=(cy-a.y)*0.0016;
    }
    for(const L of links){ const a=byNid.get(L.a), b=byNid.get(L.b); if(!a||!b)continue;
      let dx=b.x-a.x, dy=b.y-a.y, d=Math.sqrt(dx*dx+dy*dy)+0.01;
      const tgt=(a.type==='sector'||b.type==='sector')?110:54, f=(d-tgt)*0.022;
      const fx=dx/d*f, fy=dy/d*f; a.vx+=fx;a.vy+=fy;b.vx-=fx;b.vy-=fy;
    }
    const dt=Math.min(1,alpha+0.35);
    for(const nd of nodes){ if(nd===drag){nd.vx=0;nd.vy=0;continue;}
      nd.vx*=0.85; nd.vy*=0.85; nd.x+=nd.vx*dt; nd.y+=nd.vy*dt; }
  }
  function lighten(hex){ const c=parseInt(hex.slice(1),16); const r=(c>>16)+90,g=((c>>8)&255)+90,b=(c&255)+90;
    return 'rgb('+Math.min(255,r)+','+Math.min(255,g)+','+Math.min(255,b)+')'; }
  function draw(){
    ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,W,H);
    ctx.translate(tx,ty); ctx.scale(scale,scale);
    ctx.lineWidth=1/scale; ctx.strokeStyle='rgba(120,130,160,0.22)'; ctx.beginPath();
    for(const L of links){ const a=byNid.get(L.a),b=byNid.get(L.b); if(!a||!b)continue; ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); }
    ctx.stroke();
    for(const nd of nodes){
      ctx.beginPath(); ctx.arc(nd.x,nd.y,nd.r,0,6.2832);
      ctx.fillStyle = nd.type==='code'?lighten(scolor[nd.sector]):scolor[nd.sector]; ctx.fill();
      if(nd===hover){ ctx.lineWidth=2.5/scale; ctx.strokeStyle='#1b2030'; ctx.stroke(); }
      else if(nd.type!=='code'){ ctx.lineWidth=1.5/scale; ctx.strokeStyle='#fff'; ctx.stroke(); }
    }
    ctx.fillStyle='#1b2030'; ctx.textBaseline='middle';
    for(const nd of nodes){ if(nd.type==='sector'){ ctx.font='700 '+(13/scale)+'px -apple-system,sans-serif';
      ctx.fillText(nd.label, nd.x+nd.r+4/scale, nd.y); } }
    if(scale>0.5) for(const nd of nodes){ if(nd.type==='industry'){ ctx.font=(10.5/scale)+'px -apple-system,sans-serif';
      ctx.fillStyle='#3b4256'; ctx.fillText(nd.label+(nd.more?' (+'+nd.more+')':''), nd.x+nd.r+3/scale, nd.y); } }
    if(scale>1.25) for(const nd of nodes){ if(nd.type==='code'){ ctx.font=(8.5/scale)+'px ui-monospace,monospace';
      ctx.fillStyle='#566677'; ctx.fillText(nd.code, nd.x+nd.r+2/scale, nd.y); } }
  }
  function frame(){ tick(); draw(); raf=requestAnimationFrame(frame); }

  function toWorld(mx,my){ return {x:(mx-tx)/scale, y:(my-ty)/scale}; }
  function pick(mx,my){ const w=toWorld(mx,my); let best=null,bd=1e9;
    for(const nd of nodes){ const dx=nd.x-w.x,dy=nd.y-w.y,d=Math.sqrt(dx*dx+dy*dy); const rr=nd.r+6/scale;
      if(d<rr && d<bd){bd=d;best=nd;} } return best; }
  function showTip(nd,mx,my){
    if(!nd){ tip.style.display='none'; return; }
    let html;
    if(nd.type==='code') html='<div class="gt-code">'+nd.code+' · NIC-'+nd.ver+'</div>'+
      '<div class="gt-d">'+nd.desc+'</div><div style="margin-top:4px">→ <span class="gt-ind" style="color:'+
      scolor[nd.sector]+'">'+IND[nd.ind].name+'</span> · '+nd.tier+'</div>';
    else if(nd.type==='industry') html='<div class="gt-ind" style="color:'+scolor[nd.sector]+'">'+nd.label+'</div>'+
      '<div class="gt-d">'+IND[nd.ind].sectorName+' sector · '+nd.n+' NIC codes</div>'+
      '<div style="margin-top:3px;color:var(--muted)">click to '+(expanded.has(nd.ind)?'hide':'show')+' codes</div>';
    else html='<div class="gt-ind" style="color:'+scolor[nd.sector]+'">'+nd.label+'</div><div class="gt-d">sector</div>';
    tip.innerHTML=html; tip.style.display='block';
    const r=cv.getBoundingClientRect(); let x=mx+14, y=my+14;
    if(x+330>r.width) x=mx-330; tip.style.left=x+'px'; tip.style.top=y+'px';
  }
  function focusNode(nd,z){ if(!nd)return; scale=z||1.3; tx=W/2-nd.x*scale; ty=H/2-nd.y*scale; hover=nd; alpha=Math.max(alpha,0.15); }

  function bind(){
    cv.addEventListener('mousedown',e=>{ const r=cv.getBoundingClientRect(); downX=e.clientX-r.left; downY=e.clientY-r.top; moved=false;
      const nd=pick(downX,downY); if(nd){drag=nd;} else {panning=true;} });
    window.addEventListener('mousemove',e=>{ const r=cv.getBoundingClientRect(); const mx=e.clientX-r.left,my=e.clientY-r.top;
      if(Math.abs(mx-downX)+Math.abs(my-downY)>4) moved=true;
      if(drag){ const w=toWorld(mx,my); drag.x=w.x; drag.y=w.y; drag.vx=0;drag.vy=0; alpha=Math.max(alpha,0.3); }
      else if(panning){ tx+=(mx-downX); ty+=(my-downY); downX=mx; downY=my; }
      else { const nd=pick(mx,my); hover=nd; showTip(nd,mx,my); } });
    window.addEventListener('mouseup',e=>{
      if(!moved && (drag||true)){ const r=cv.getBoundingClientRect(); const nd=pick(e.clientX-r.left,e.clientY-r.top);
        if(nd&&nd.type==='industry'){ expanded.has(nd.ind)?collapse(nd.ind):expand(nd.ind); }
        else if(nd&&nd.type==='sector'){ focusNode(nd,0.95); } }
      drag=null; panning=false; });
    cv.addEventListener('wheel',e=>{ e.preventDefault(); const r=cv.getBoundingClientRect(); const mx=e.clientX-r.left,my=e.clientY-r.top;
      const f=e.deltaY<0?1.12:0.89, ns=Math.max(0.2,Math.min(4,scale*f));
      tx=mx-(mx-tx)*(ns/scale); ty=my-(my-ty)*(ns/scale); scale=ns; },{passive:false});
  }
  function legend(){ const el=document.getElementById('glegend');
    el.innerHTML='<h4>Sectors</h4>'+sectorList.map(s=>'<div class="lg" data-s="'+s+'"><span class="dot" style="background:'+
      scolor[s]+'"></span>'+SEC[s].name+'</div>').join('');
    el.querySelectorAll('.lg').forEach(d=>d.onclick=()=>{ const nd=byNid.get('s:'+d.dataset.s); focusNode(nd,0.95); }); }

  return {
    init(){ cv=document.getElementById('gcanvas'); ctx=cv.getContext('2d'); tip=document.getElementById('gtip');
      this.resize(); buildBase(); legend(); bind(); cancelAnimationFrame(raf); frame();
      document.getElementById('gzin').onclick=()=>{scale=Math.min(4,scale*1.2);};
      document.getElementById('gzout').onclick=()=>{scale=Math.max(0.2,scale*0.83);};
      document.getElementById('gfit').onclick=()=>this.focusReset();
      document.getElementById('gcollapse').onclick=()=>{ [...expanded].forEach(collapse); };
      const gs=document.getElementById('gsearch');
      gs.oninput=()=>{ const q=gs.value.trim().toLowerCase(); if(!q)return;
        // industry match
        let hit=Object.entries(IND).find(([k,v])=>v.name.toLowerCase().includes(q)||k.includes(q));
        if(hit){ expand(hit[0]); focusNode(byNid.get('i:'+hit[0]),1.0); return; }
        // code match
        if(/^[0-9]+$/.test(q)){ const rs=byCode.get(q); if(rs){ const ik=rs[0].pi; if(ik!=='none'){ expand(ik);
          const cn=byNid.get('c:'+ik+':'+q+':'+rs[0].v)||byNid.get('i:'+ik); focusNode(cn,1.5);} } } };
    },
    resize(){ dpr=window.devicePixelRatio||1; W=cv.clientWidth; H=cv.clientHeight;
      cv.width=W*dpr; cv.height=H*dpr; },
    focusReset(){ scale=0.85; tx=0; ty=0;
      // center the cloud
      let mnx=1e9,mny=1e9,mxx=-1e9,mxy=-1e9; for(const n of nodes){mnx=Math.min(mnx,n.x);mny=Math.min(mny,n.y);mxx=Math.max(mxx,n.x);mxy=Math.max(mxy,n.y);}
      if(isFinite(mnx)){ const gw=mxx-mnx+120, gh=mxy-mny+120; scale=Math.max(0.3,Math.min(1.1,Math.min(W/gw,H/gh)));
        tx=W/2-((mnx+mxx)/2)*scale; ty=H/2-((mny+mxy)/2)*scale; } alpha=Math.max(alpha,0.1); },
  };
})();
