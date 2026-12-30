/* Town's far fans: a hidden rig must stop animating, and when it comes back it must stand where the fan stands, in a live pose. node qa/hidstop.mjs ; HID=0 runs the old way */
import {open} from './_harness.mjs'; import {writeFileSync} from 'fs';
const old = process.env.HID === '0';
const H = await open({island:'town', query: old ? 'hidstop=0' : '', wait:15000}); const p = H.page;
await p.waitForFunction(() => window.__T.CUR && window.__T.CUR.cfg.key === 'town' && (window.__T.CUR.npcs||[]).some(g => g.userData.crowd && !g.visible), null, {timeout:240000});
const r = await p.evaluate(async () => { const T = window.__T, I = T.CUR, F = I.npcs.filter(g => g.userData.crowd), M = new Map(), fr = n => new Promise(d => { const k = () => n-- > 0 ? requestAnimationFrame(k) : d(); k(); });
  const P = Object.getPrototypeOf(F[0].userData.R.mixer), u0 = P.update; let calls = 0, ms = 0, hid = 0; const owner = new Map(F.map(g => [g.userData.R.mixer, g]));
  P.update = function(dt){ const t = performance.now(), v = u0.call(this, dt), g = owner.get(this); ms += performance.now() - t; calls++; if(g && !g.visible) hid++; return v; };
  await fr(20); const still = {frames:20, calls, hiddenCalls:hid, ms:+(ms/20).toFixed(2), hidden:F.filter(g => !g.visible).length, fans:F.length};
  /* walk her to six far fans in turn; on every drawn frame check each visible rig against its own fan */
  let bad = [], back = 0, checks = 0, nan = 0; const was = new Map(F.map(g => [g, g.visible])), v = F[0].position.clone(), R0 = T.renderer.render;
  const look = () => { for(const g of F){ if(g.visible && !was.get(g)) back++; was.set(g, g.visible); if(!g.visible) continue; const m = g.userData.R.model; let hips = null; m.traverse(o => { if(!hips && o.isBone && /hips/i.test(o.name)) hips = o; }); if(!hips) continue; checks++;
      const e = hips.matrixWorld.elements, d = Math.hypot(e[12]-g.position.x, e[14]-g.position.z); if(!Number.isFinite(d)) nan++; else if(d > 1.2) bad.push([g.userData.crowd, +d.toFixed(2)]); } };
  const far = F.filter(g => !g.visible).slice(0, 6);
  for(const g of far){ for(let i = 0; i < 9; i++){ const W = I.W, a = g.rotation.y; W.x = g.position.x + 3*Math.sin(a); W.z = g.position.z + 3*Math.cos(a); W.y = I.height(W.x, W.z); if(W.group) W.group.position.set(W.x, W.y, W.z); await fr(1); look(); } }
  P.update = u0; const stuck = F.filter(g => g.visible && g.userData.R.owed != null).length, lost = F.filter(g => g.visible && Object.hasOwn(g.userData.R.model, 'updateMatrixWorld')).length;
  return {still, visited:far.length, back, checks, nan, bad:bad.slice(0,6), badN:bad.length, stuck, lost}; });
r.errors = H.log.errors.filter(e => !/interactive-widget/.test(e)).slice(0,5);   /* Safari's engine notes a viewport key it does not know */ console.log(JSON.stringify(r)); await H.close(); process.exit(r.badN || r.nan || r.stuck || r.lost || r.errors.length || (!old && r.still.hiddenCalls) ? 1 : 0);
