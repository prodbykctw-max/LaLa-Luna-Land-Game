/* Ride pose: node qa/ridepose.mjs <island> <type> <tag> [query]
   Puts her on the nearest animal of <type> exactly as the Interact press does (then lets the hop finish), and measures
   where she sits on it: her hips against the animal's back right under them, how far her feet hang below the back,
   whether her legs are either side of the body (straddle) or out in front (a chair), and where along the body she sits.
   Renders a side view and a three-quarter view to qa/out/ride_<tag>_side.jpg / _34.jpg. */
import { open, OUT } from './_harness.mjs';
import { writeFileSync } from 'fs';
const [isl = 'town', type = 'cow', tag = isl + '_' + type, q = ''] = process.argv.slice(2);
const H = await open({ island: isl, query: 'guide=off' + (q ? '&' + q : ''), viewport: { width: 800, height: 800 }, wait: 20000, noRender: true });
await H.page.waitForFunction(t => (window.__T.CUR.creatures || []).some(h => h.userData.type === t && h.userData.R), type, { timeout: 90000 }).catch(() => console.log('no real', type));
const RIG = process.env.RIG || '';   /* RIG=bull picks that model of a mixed herd (the cow herd is cows and bulls) */
if(RIG) await H.page.waitForFunction(r => (window.__T.CUR.creatures || []).some(h => h.userData.R && h.userData.R.rigName === r && h.userData.R.model), RIG, { timeout: 120000 }).catch(() => console.log('no', RIG));
const ok = await H.page.evaluate(([type, RIG]) => { const T = window.__T, I = T.CUR, W = I.W;
  const hs = I.creatures.filter(h => h.userData.type === type && (!RIG || (h.userData.R && h.userData.R.rigName === RIG))); if(!hs.length) return 'none';
  hs.sort((a, b) => Math.hypot(a.position.x - W.x, a.position.z - W.z) - Math.hypot(b.position.x - W.x, b.position.z - W.z));
  const h = hs[0]; W.x = h.position.x + 1.5; W.z = h.position.z; W.y = I.height(W.x, W.z);
  W.active = true; W.target = { kind: 'mount', obj: h }; T.interactNow(); return W.mount ? 'ok' : 'failed'; }, [type, RIG]);
console.log('mount', ok);
await H.page.waitForFunction(() => { const W = window.__T.CUR.W; return !!W.model && !W.arrive && !W.hop && W.model.scale.x > .5*(W.model.userData.s0 || W.model.scale.x); }, null, { timeout: 120000 }).catch(() => console.log('NO HER MODEL'));
await H.page.waitForTimeout(4000);
if(process.env.MOVE){ await H.page.evaluate(() => window.__T.setJoy(0, -1)); await H.page.waitForTimeout(2500); }
const r = await H.page.evaluate(() => { const T = window.__T, I = T.CUR, W = I.W, h = W.mount, U = 2.95/1.70;
  if(!h) return { err: 'not mounted' };
  W.model.updateMatrixWorld(true); h.updateMatrixWorld(true);
  const bone = n => { let b = null; W.model.traverse(o => { if(!b && o.isBone && o.name.replace(/[^a-z]/gi, '').toLowerCase().endsWith(n)) b = o; }); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
  const hips = bone('hips'), lf = bone('leftfoot'), rf = bone('rightfoot'), lk = bone('leftleg'), rk = bone('rightleg');
  const fwd = new THREE.Vector3(Math.sin(W.group.rotation.y), 0, Math.cos(W.group.rotation.y)), side = new THREE.Vector3(fwd.z, 0, -fwd.x);
  /* the animal's back under her: highest point of the animal's skinned surface in a 0.3 u column under her hips */
  const top = (x, z) => { let best = -1e9; const v = new THREE.Vector3();
    h.traverse(o => { if(!o.isMesh || !o.geometry) return; const p = o.geometry.attributes.position; if(!p) return;
      for(let i = 0; i < p.count; i += 1){ v.fromBufferAttribute(p, i); if(o.isSkinnedMesh) o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld);
        if(Math.hypot(v.x - x, v.z - z) < .3 && v.y > best) best = v.y; } }); return best; };
  const backY = top(hips.x, hips.z);
  /* along the body: where her hips are between the animal's nose and tail (0 = tail, 1 = nose) */
  const box = new THREE.Box3(), v = new THREE.Vector3(); let lo = 1e9, hi = -1e9;
  h.traverse(o => { if(!o.isMesh) return; const p = o.geometry.attributes.position; for(let i = 0; i < p.count; i += 7){ v.fromBufferAttribute(p, i); if(o.isSkinnedMesh) o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld); const s = v.x*fwd.x + v.z*fwd.z; lo = Math.min(lo, s); hi = Math.max(hi, s); } });
  const along = ((hips.x*fwd.x + hips.z*fwd.z) - lo)/(hi - lo);
  const rel = p => p && { up_m: +((p.y - backY)/U).toFixed(2), side_m: +((p.clone().sub(hips)).dot(side)/U).toFixed(2), fwd_m: +((p.clone().sub(hips)).dot(fwd)/U).toFixed(2) };
  const shots = {}, rd = T.renderer, cam = new THREE.PerspectiveCamera(40, 1, .1, 2000);
  rd.setSize(800, 800, false);
  const c = hips.clone(); c.y -= .3;
  cam.position.copy(c).addScaledVector(side, 11).add(new THREE.Vector3(0, 2.5, 0)); cam.lookAt(c); rd.render(I.scene, cam); shots.side = rd.domElement.toDataURL('image/jpeg', .88);
  cam.position.copy(c).addScaledVector(side, -7).addScaledVector(fwd, -8).add(new THREE.Vector3(0, 3, 0)); cam.lookAt(c); rd.render(I.scene, cam); shots['34'] = rd.domElement.toDataURL('image/jpeg', .88);
  cam.position.copy(c).addScaledVector(fwd, 10).add(new THREE.Vector3(0, 1, 0)); cam.lookAt(c); rd.render(I.scene, cam); shots.front = rd.domElement.toDataURL('image/jpeg', .88);
  /* her legs inside the animal: the animal's half-width in 0.1 u slices along it and 0.05 u steps down, against every
     sampled point of her skinned body below the hips. Positive = that far inside its side (an inner thigh pressed on the
     hide reads a little; a shin through the ribs reads a lot) */
  const shown = o => { for(let q = o; q && q !== h.parent; q = q.parent) if(!q.visible) return false; return true; };
  const grid = new Map(), key = (a, y) => Math.round(a/.1) + ':' + Math.round(y/.05), cen = new THREE.Vector3(h.position.x, 0, h.position.z);
  h.traverse(o => { if(!o.isMesh || !o.geometry || !shown(o) || (o.material && o.material.userData && o.material.userData.isInk)) return; const p = o.geometry.attributes.position; for(let i = 0; i < p.count; i += 2){ v.fromBufferAttribute(p, i); if(o.isSkinnedMesh) o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld);
    const rel_ = v.clone().sub(cen), a = rel_.dot(fwd), lat = Math.abs(rel_.dot(side)), k = key(a, v.y); if(lat > (grid.get(k) || 0)){ grid.set(k, lat); (W.__who = W.__who || {})[k] = o.name + '|' + (o.material && o.material.name) + '|' + o.type; } } });
  const pens = []; W.model.traverse(o => { if(!o.isSkinnedMesh) return; const p = o.geometry.attributes.position; for(let i = 0; i < p.count; i += 5){ v.fromBufferAttribute(p, i); o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld);
    if(v.y > hips.y - .05) continue; const rel_ = v.clone().sub(cen), lat = Math.abs(rel_.dot(side)); if(lat < .10) continue; const hw = grid.get(key(rel_.dot(fwd), v.y)); if(hw) pens.push((hw - lat)/U*100); if(hw && (hw - lat)/U*100 > (W.__pw || -1e9)){ W.__pw = (hw - lat)/U*100; W.__pp = v.clone(); } } });
  pens.sort((a, b) => b - a);
  const legInside = { worst_cm: +(pens[0] || 0).toFixed(1), p98_cm: +(pens[Math.floor(pens.length*.02)] || 0).toFixed(1), over3cm: pens.filter(x => x > 3).length, of: pens.length, worstAt: W.__pp ? rel(W.__pp) : null, fitSays: (() => { const F = h.userData.seatFit, p = W.__pp; if(!F || !p || !F.halfAt2) return null; const dep = F.top + h.position.y - p.y, a = p.clone().sub(h.position).dot(fwd) - (F.seatA || 0); return { dep_m: +(dep/U).toFixed(2), a_m: +(a/U).toFixed(2), fitHalf_m: +(F.halfAt2(dep, a)/U).toFixed(2), testHalf_m: +((grid.get(key(p.clone().sub(cen).dot(fwd), p.y)) || 0)/U).toFixed(2), who: W.__who && W.__who[key(p.clone().sub(cen).dot(fwd), p.y)], pLat_m: +(Math.abs(p.clone().sub(cen).dot(side))/U).toFixed(2) }; })() }; delete W.__pw;
  const meshes = []; h.traverse(o => { if(!o.isMesh) return; const bb = new THREE.Box3().setFromObject(o); meshes.push([o.name || '-', o.type, o.visible, 'mv=' + (o.material && o.material.visible) + ',op=' + (o.material && o.material.opacity) + ',cw=' + (o.material && o.material.colorWrite) + ',par=' + (o.parent && o.parent.visible), o.material && o.material.type, o.material && o.material.userData && Object.keys(o.material.userData).join('/'), o.geometry.type, +(bb.max.x - bb.min.x).toFixed(2), +(bb.max.y - bb.min.y).toFixed(2), +(bb.max.z - bb.min.z).toFixed(2), +(bb.min.y - h.position.y).toFixed(2)].join(' ')); }); W.__meshes = meshes.join(' ;; ');
  const names = []; W.model.traverse(o => { if(o.isBone) names.push(o.name); });
  return { bones: names.slice(0, 30).join(','), rig: h.userData.R && h.userData.R.rigName, hipsAboveBack_m: +((hips.y - backY)/U).toFixed(2), alongBody: +along.toFixed(2), bodyLen_m: +((hi - lo)/U).toFixed(2),
    leftFoot: rel(lf), rightFoot: rel(rf), leftKnee: rel(lk), rightKnee: rel(rk), legInside, legDbg: W.legDbg, shinProbe: (() => { const F = h.userData.seatFit; if(!F || !F.solid) return null; const ry = h.rotation.y, nose = new THREE.Vector3(Math.cos(ry), 0, -Math.sin(ry)), latv = new THREE.Vector3(Math.sin(ry), 0, Math.cos(ry)), n = new THREE.Vector3(), o = []; const l2 = lk.distanceTo(lf);
    for(const t of [0, .4, .8, 1.2, 1.6]){ const dir = new THREE.Vector3(-.27, -1, -.2).normalize(); const d3 = side.clone().multiplyScalar(dir.x).addScaledVector(new THREE.Vector3(0,1,0), dir.y).addScaledVector(fwd, dir.z).addScaledVector(side, t).normalize(); const r = ['t' + t];
      for(const f of [.35, .62, .92]){ const p = lk.clone().addScaledVector(d3, l2*f), lp = p.clone().sub(h.position); const x = lp.dot(latv), y = lp.y, z = lp.dot(nose); r.push([(x/U).toFixed(2), ((F.top - y)/U).toFixed(2), (z/U).toFixed(2), (F.solid(x, y, z, n)/U).toFixed(3)].join('/')); } o.push(r.join(' ')); } return o.join(' | '); })(), solidAtKnee: (() => { const F = h.userData.seatFit; if(!F || !F.solid) return null; const ry = h.rotation.y, nose = new THREE.Vector3(Math.cos(ry), 0, -Math.sin(ry)); const n = new THREE.Vector3(), o = []; for(const P of [lk, lf, lf.clone().addScaledVector(nose, .3*U)]){ const z = P.clone().sub(h.position).dot(nose); o.push('|'); for(let dd = 0; dd <= .81; dd += .1){ const y = F.top - dd*U; let x = 0; while(x < 1.5*U && F.solid(x, y, z, n) < 0) x += .01; o.push(dd.toFixed(1) + ':' + (x/U).toFixed(2)); } o.push('z=' + (z/U).toFixed(2)); } return o.join(' '); })(), animalBones: (() => { const n = []; h.traverse(o => { if(o.isBone) n.push(o.name); }); return n.join(','); })(), meshes: W.__meshes, thighDir: (() => { const a = bone('leftupleg'), k = lk; const d = k.clone().sub(a).normalize(); return [+d.dot(side).toFixed(2), +d.dot(fwd).toFixed(2), +d.y.toFixed(2), +((hips.y - a.y)/U).toFixed(2), +((a.clone().sub(hips)).dot(side)/U).toFixed(2), +(k.distanceTo(a)/U).toFixed(2)]; })(), widthAlong: (() => { const o = []; for(let a = -1.2; a <= 1.21; a += .2){ let m3 = 0, m5 = 0; for(let dy = -.05; dy <= .05; dy += .05){ m3 = Math.max(m3, grid.get(key(a, backY - .3*U + dy)) || 0); m5 = Math.max(m5, grid.get(key(a, backY - .5*U + dy)) || 0); } o.push(a.toFixed(1) + ':' + (m3/U).toFixed(2) + '/' + (m5/U).toFixed(2)); } return o.join(' ') + ' hipsAlong:' + ((hips.clone().sub(cen)).dot(fwd)).toFixed(2); })(), barrelHalf_m: (() => { const F = h.userData.seatFit; if(!F || !F.halfAt) return null; const o = []; for(let d = 0; d < .8; d += .1) o.push(+(F.halfAt(d*U)/U).toFixed(2)); return o.join(' '); })(), shots }; });
if(r.shots) for(const [k, v] of Object.entries(r.shots)) writeFileSync(`${OUT}/ride_${tag}_${k}.jpg`, Buffer.from(v.split(',')[1], 'base64'));
delete r.shots; console.log(JSON.stringify(r)); process.exit(0);
