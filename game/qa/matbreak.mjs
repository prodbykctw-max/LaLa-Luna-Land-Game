/* What the scene's standard materials ALREADY have, and which shader hooks a sweep would touch.
   node qa/matbreak.mjs [island...] [--flags=..] */
import { open, enterIsland, argIslands } from './_harness.mjs';
const fl=(process.argv.find(x=>x.startsWith('--flags='))||'').slice(8);
for(const key of argIslands(['town'])){
  const H=await open({viewport:{width:640,height:360},wait:2000,query:'guide=off'+(fl?'&'+fl:'')}); await enterIsland(H.page,key);
  console.log(JSON.stringify(await H.page.evaluate(()=>{ const I=window.__T.CUR, S=new Map();
    I.scene.traverse(o=>{ if(!o.isMesh) return; for(const m of [].concat(o.material)) if(m&&(m.isMeshStandardMaterial)){ const e=S.get(m)||{sk:0,inst:0,n:0}; e.n++; if(o.isSkinnedMesh)e.sk++; if(o.isInstancedMesh)e.inst++; S.set(m,e);} });
    const c={island:I.cfg.key,total:S.size,det:0,skinnedOrInst:0,map:0,normalMap:0,roughMap:0,anyTexture:0,bareColour:0,transparent:0,alphaTest:0,swept:I.detailAllMats}; const keys={};
    S.forEach((e,m)=>{ const d=(m.userData.patches||[]).some(p=>p[0]==='det'); if(d)c.det++; const si=e.sk||e.inst; if(si)c.skinnedOrInst++; if(m.map)c.map++; if(m.normalMap)c.normalMap++; if(m.roughnessMap)c.roughMap++; if(m.map||m.normalMap||m.roughnessMap)c.anyTexture++; if(!d&&!si&&!m.map&&!m.normalMap&&!m.transparent)c.bareColour++; if(m.transparent)c.transparent++; if(m.alphaTest>0)c.alphaTest++;
      const k=String(m.customProgramCacheKey()).replace(/\s+/g,' ').slice(0,60); keys[k]=(keys[k]||0)+1; });
    c.keys=Object.entries(keys).sort((a,b)=>b[1]-a[1]).slice(0,16); return c; }))); await H.close(); }
