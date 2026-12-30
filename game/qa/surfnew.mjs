/* Old/new surface pass, SAME frame: flips SURFN.on through the page's own #lookSwap button and compares.
   Pinned clock, no sim step between the two. node qa/surfnew.mjs <island> [--phone] -> qa/out/look12/new_<island>.png */
import { open, OUT, enterIsland } from './_harness.mjs'; import { mkdirSync, writeFileSync } from 'fs';
const key=process.argv[2]||'town', ph=process.argv.includes('--phone'); mkdirSync(OUT+'/look12',{recursive:true});
const H=await open({viewport:ph?{width:390,height:760}:{width:960,height:540},wait:2000,query:'guide=off&surface=new'}); await enterIsland(H.page,key); await H.page.waitForTimeout(3000);
const r=await H.page.evaluate(()=>{ const T=window.__T,R=T.renderer,I=T.CUR,c=R.domElement; const P=(I.buildings||[]).map(b=>{b=b.isObject3D?b:b.group; const v=new THREE.Vector3(); b.getWorldPosition(v); return v;}).sort((a,b)=>a.distanceTo(I.W.group.position)-b.distanceTo(I.W.group.position))[0];
  const tree=(I.camBlobs||[])[0]; const cam=T.camera; const views={here:null}; if(P) views.house=[P.x+17,P.y+5,P.z+15,P.x,P.y+4,P.z]; if(I.gateMeshes[0]){const g=I.gateMeshes[0].position; views.gate=[g.x+5,g.y+2,g.z+6,g.x,g.y,g.z];}
  const out={surfNew:I.surfNew,shots:{},diff:{}}; const btn=document.getElementById('lookSwap');
  const grab=()=>{ R.info.autoReset=true; T.composer.render(); const k=document.createElement('canvas'); k.width=c.width;k.height=c.height; const x=k.getContext('2d'); x.drawImage(c,0,0); return [k.toDataURL('image/png'),x.getImageData(0,0,k.width,k.height).data]; };
  for(const [n,v] of Object.entries(views)){ if(v){cam.position.set(v[0],v[1],v[2]); cam.lookAt(v[3],v[4],v[5]); cam.updateMatrixWorld(true);} const a=grab(),a2=grab(); btn.click(); const b=grab(); btn.click(); const d=(p,q)=>{let k=0;for(let i=0;i<p.length;i+=4)if(Math.max(Math.abs(p[i]-q[i]),Math.abs(p[i+1]-q[i+1]),Math.abs(p[i+2]-q[i+2]))>8)k++;return +(400*k/p.length).toFixed(2);};
    out.diff[n]={noisePct:d(a[1],a2[1]),changedPct:d(a[1],b[1])}; out.shots[n]=[b[0],a[0]]; } return out; });
for(const [n,[o,w]] of Object.entries(r.shots)){ writeFileSync(`${OUT}/look12/new_${key}_${n}_old.png`,Buffer.from(o.split(',')[1],'base64')); writeFileSync(`${OUT}/look12/new_${key}_${n}_new.png`,Buffer.from(w.split(',')[1],'base64')); }
if(ph) writeFileSync(`${OUT}/look12/new_${key}_phone.png`,await H.page.screenshot());
console.log(JSON.stringify({key,surfNew:r.surfNew,diff:r.diff,errors:H.log.errors.slice(0,4)})); await H.close();
