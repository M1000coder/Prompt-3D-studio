const $=s=>document.querySelector(s), canvas=$('#view'), ctx=canvas.getContext('2d');
let scene=null, yaw=-.65, pitch=.42, zoom=1, dragging=false,last=null,spin=true,animOn=true,wire=false,t0=performance.now();

function mesh(kind,params={}){
  const seg=18; let v=[],f=[];
  if(kind==='box'){v=[[-.5,-.5,-.5],[.5,-.5,-.5],[.5,.5,-.5],[-.5,.5,-.5],[-.5,-.5,.5],[.5,-.5,.5],[.5,.5,.5],[-.5,.5,.5]];f=[[0,1,2],[0,2,3],[5,4,7],[5,7,6],[4,0,3],[4,3,7],[1,5,6],[1,6,2],[3,2,6],[3,6,7],[4,5,1],[4,1,0]];}
  else if(kind==='plane'){v=[[-.5,0,-.5],[.5,0,-.5],[.5,0,.5],[-.5,0,.5]];f=[[0,2,1],[0,3,2]];}
  else if(kind==='pyramid'){v=[[-.5,-.5,-.5],[.5,-.5,-.5],[.5,-.5,.5],[-.5,-.5,.5],[0,.5,0]];f=[[0,1,4],[1,2,4],[2,3,4],[3,0,4],[0,3,2],[0,2,1]];}
  else if(kind==='sphere'||kind==='capsule'){
    const rings=12; for(let i=0;i<=rings;i++){const p=Math.PI*i/rings;for(let j=0;j<seg;j++){const t=2*Math.PI*j/seg;v.push([Math.sin(p)*Math.cos(t),Math.cos(p)*(kind==='capsule'?1.25:1),Math.sin(p)*Math.sin(t)]);}}
    for(let i=0;i<rings;i++)for(let j=0;j<seg;j++){const a=i*seg+j,b=i*seg+(j+1)%seg,c=(i+1)*seg+j,d=(i+1)*seg+(j+1)%seg;f.push([a,c,b],[b,c,d]);}
  } else if(kind==='torus'){
    const tube=params.tube||.3,ts=10; for(let i=0;i<seg;i++){const u=2*Math.PI*i/seg;for(let j=0;j<ts;j++){const w=2*Math.PI*j/ts,r=1+tube*Math.cos(w);v.push([r*Math.cos(u),tube*Math.sin(w),r*Math.sin(u)]);}}
    for(let i=0;i<seg;i++)for(let j=0;j<ts;j++){const a=i*ts+j,b=((i+1)%seg)*ts+j,c=i*ts+(j+1)%ts,d=((i+1)%seg)*ts+(j+1)%ts;f.push([a,b,c],[b,d,c]);}
  } else if(kind==='star'){
    const poly=[];for(let i=0;i<10;i++){const r=i%2?.48:1,a=Math.PI/2+i*Math.PI/5;poly.push([r*Math.cos(a),r*Math.sin(a)]);}
    v=[...poly.map(p=>[p[0],p[1],-.14]),...poly.map(p=>[p[0],p[1],.14])];
    for(let i=1;i<9;i++)f.push([0,i+1,i],[10,10+i,10+i+1]);
    for(let i=0;i<10;i++){const j=(i+1)%10;f.push([i,j,10+j],[i,10+j,10+i]);}
  } else if(kind==='gear'||kind==='disc'||kind==='icosphere'||kind==='rounded_box'){
    return mesh(kind==='gear'?'star':'sphere',params);
  } else if(kind==='arch'||kind==='helix'||kind==='tube'){
    return mesh('torus',{tube:.16});
  } else if(kind==='terrain'){
    const n=12;for(let iz=0;iz<=n;iz++)for(let ix=0;ix<=n;ix++){const x=ix/n-.5,z=iz/n-.5;v.push([x,.18*Math.sin(x*7)*Math.cos(z*6),z]);}
    for(let iz=0;iz<n;iz++)for(let ix=0;ix<n;ix++){const a=iz*(n+1)+ix,b=a+1,c=a+n+1,d=c+1;f.push([a,c,b],[b,c,d]);}
  } else if(kind==='prism'){v=[[-.5,-.5,-.5],[.5,-.5,-.5],[0,.5,-.5],[-.5,-.5,.5],[.5,-.5,.5],[0,.5,.5]];f=[[0,2,1],[3,4,5],[0,1,4],[0,4,3],[1,2,5],[1,5,4],[2,0,3],[2,3,5]];
  } else { // cylinder, cone, vase, lathe
    const cone=kind==='cone', vase=kind==='vase';
    const profile=vase?[[.01,-.5],[.55,-.48],[.8,-.15],[.62,.22],[.38,.42],[.48,.5]]:[[.01,-.5],[1,-.5],[cone?.01:1,.5],[.01,.5]];
    profile.forEach(([r,y])=>{for(let j=0;j<seg;j++){const t=2*Math.PI*j/seg;v.push([r*Math.cos(t),y,r*Math.sin(t)]);}});
    for(let i=0;i<profile.length-1;i++)for(let j=0;j<seg;j++){const n=(j+1)%seg,a=i*seg+j,b=i*seg+n,c=(i+1)*seg+j,d=(i+1)*seg+n;f.push([a,c,b],[b,c,d]);}
  }
  return {v,f};
}
function transform(o,p){
  let [x,y,z]=[p[0]*o.scale[0],p[1]*o.scale[1],p[2]*o.scale[2]];
  const [rx,ry,rz]=o.rotation_deg.map(a=>a*Math.PI/180);
  [y,z]=[y*Math.cos(rx)-z*Math.sin(rx),y*Math.sin(rx)+z*Math.cos(rx)];
  [x,z]=[x*Math.cos(ry)+z*Math.sin(ry),-x*Math.sin(ry)+z*Math.cos(ry)];
  [x,y]=[x*Math.cos(rz)-y*Math.sin(rz),x*Math.sin(rz)+y*Math.cos(rz)];
  return [x+o.position[0],y+o.position[1],z+o.position[2]];
}
function draw(){
  const W=canvas.width,H=canvas.height;ctx.clearRect(0,0,W,H);
  const grad=ctx.createLinearGradient(0,0,0,H);grad.addColorStop(0,scene?.environment?.sky_top||'#1e3a8a');grad.addColorStop(.62,'#111827');grad.addColorStop(1,scene?.environment?.sky_bottom||'#030712');ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);
  ctx.fillStyle='#ffffffaa';for(let i=0;i<70;i++){ctx.fillRect((i*173)%W,(i*97)%(H*.55),2,2);}
  if(!scene)return;
  const size=Math.max(...scene.bounds.size,3), scale=Math.min(W,H)*.78/size*zoom;
  const cy=scene.bounds.min[1]+scene.bounds.size[1]/2;
  const polys=[];
  const t=(performance.now()-t0)/1000;
  for(const [oi,o] of scene.objects.entries()){
    const oo={...o,position:[...o.position],rotation_deg:[...o.rotation_deg],scale:[...o.scale]};
    if(animOn&&o.group!=='environment')for(const a of scene.animations||[]){
      const ph=Math.sin(t*2*Math.PI/(a.duration||4)+oi*.35);
      if(a.type==='spin')oo.rotation_deg[1]+=t*90;
      if(a.type==='bounce')oo.position[1]+=Math.abs(ph)*.38;
      if(a.type==='float')oo.position[1]+=ph*.18;
      if(a.type==='wave')oo.rotation_deg[2]+=ph*8;
      if(a.type==='pulse')oo.scale=oo.scale.map(v=>v*(1+ph*.05));
    }
    const m=mesh(o.kind,o.params), pts=m.v.map(p=>transform(oo,p));
    for(const face of m.f){
      const world=face.map(i=>pts[i]);
      const cam=world.map(([x,y,z])=>{
        let yy=y-cy;
        [x,z]=[x*Math.cos(yaw)-z*Math.sin(yaw),x*Math.sin(yaw)+z*Math.cos(yaw)];
        [yy,z]=[yy*Math.cos(pitch)-z*Math.sin(pitch),yy*Math.sin(pitch)+z*Math.cos(pitch)];
        const persp=1/(1+Math.max(-.6,z/(size*3.2)));
        return [W/2+x*scale*persp,H/2-yy*scale*persp,z];
      });
      const [a,b,c]=world,u=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],v=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
      let n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
      const l=Math.hypot(...n)||1;n=n.map(x=>x/l);
      const light=.38+.62*Math.abs(n[0]*-.45+n[1]*.8+n[2]*.4);
      polys.push({cam,depth:cam.reduce((s,p)=>s+p[2],0)/3,color:o.color,light,alpha:o.material?.alpha??1,emissive:o.material?.emissive||[0,0,0]});
    }
  }
  polys.sort((a,b)=>a.depth-b.depth);
  for(const p of polys){
    const rgb=p.color.map((c,i)=>Math.min(255,Math.round(255*(c*p.light+p.emissive[i]*.7))));
    ctx.beginPath();p.cam.forEach((pt,i)=>i?ctx.lineTo(pt[0],pt[1]):ctx.moveTo(pt[0],pt[1]));ctx.closePath();
    ctx.fillStyle=`rgba(${rgb[0]},${rgb[1]},${rgb[2]},${p.alpha})`;if(!wire)ctx.fill();
    ctx.strokeStyle='rgba(255,255,255,.10)';ctx.stroke();
  }
}
async function generate(){
  $('#status').textContent='Generating locally…';
  const r=await fetch('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({prompt:$('#prompt').value,detail:+$('#detail').value})});
  scene=await r.json();
  $('#objects').innerHTML=scene.objects.map(o=>`<li><b>${o.group}</b> — ${o.name} <small>(${o.kind})</small></li>`).join('');
  $('#status').textContent=`${scene.object_count} objects · ${scene.triangle_estimate.toLocaleString()} triangles · ${scene.bounds.size.map(x=>x.toFixed(1)).join(' × ')} m`;
  $('#envinfo').textContent=`Lighting: ${scene.environment.preset} three-point rig · Animation: ${(scene.animations||[]).map(a=>a.type).join(', ')||'none — add “qui tourne”, “danse”, “flotte”…'} · exported to GLB + Blender.`;
  draw();
}
async function download(format){
  const r=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({prompt:$('#prompt').value,detail:+$('#detail').value,format})});
  const blob=await r.blob(),a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download='prompt-3d-scene.'+({blender:'py'}[format]||format);a.click();URL.revokeObjectURL(a.href);
}
$('#generate').onclick=generate;
document.querySelectorAll('[data-format]').forEach(b=>b.onclick=()=>download(b.dataset.format));
fetch('/api/examples').then(r=>r.json()).then(({examples})=>{
  $('#examples').innerHTML=examples.map(e=>`<button>${e}</button>`).join('');
  [...$('#examples').children].forEach((b,i)=>b.onclick=()=>{$('#prompt').value=examples[i];$('#animtoggle').onclick=e=>{animOn=!animOn;e.target.textContent=animOn?'⏸ Animation':'▶ Animation';draw();};
$('#wiretoggle').onclick=()=>{wire=!wire;draw();};
$('#spintoggle').onclick=()=>{spin=!spin;};
$('#shot').onclick=()=>{draw();const a=document.createElement('a');a.href=canvas.toDataURL('image/png');a.download='prompt-3d-scene.png';a.click();};
$('#copyjson').onclick=async e=>{await navigator.clipboard.writeText(JSON.stringify(scene,null,2));e.target.textContent='Copied ✓';setTimeout(()=>e.target.textContent='Copy scene JSON',1500);};
$('#random').onclick=()=>{const ideas=['Un phare rouge qui tourne au coucher de soleil','A neon spaceship floating over a crystal island at night','Une grande roue dorée dans un parc qui danse','A gear and helix sculpture in a forest','Un volcan avec un dragon violet qui flotte','A lighthouse, a boat and three palm trees at sunset','Une fontaine cyan devant un château doré qui pulse','A train crossing a bridge in the snow'];$('#prompt').value=ideas[Math.floor(Math.random()*ideas.length)];generate();};
setInterval(()=>{if(animOn&&scene&&(scene.animations||[]).length)draw();},50);
generate();});
});
canvas.addEventListener('pointerdown',e=>{dragging=true;spin=false;last=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!dragging)return;yaw+=(e.clientX-last[0])*.01;pitch=Math.max(-1.2,Math.min(1.2,pitch+(e.clientY-last[1])*.01));last=[e.clientX,e.clientY];draw();});
canvas.addEventListener('pointerup',()=>dragging=false);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.35,Math.min(3,zoom*(e.deltaY<0?1.1:.9)));draw();},{passive:false});
canvas.addEventListener('dblclick',()=>{yaw=-.65;pitch=.42;zoom=1;spin=true;draw();});
setInterval(()=>{if(spin&&scene){yaw+=.004;draw();}},40);
generate();
