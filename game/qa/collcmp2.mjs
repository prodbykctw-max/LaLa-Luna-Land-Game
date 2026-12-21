/* collcmp detail: A, A again, C: which colliders/moons differ. node qa/collcmp2.mjs <island> */
import { open, argIslands } from './_harness.mjs';
const dump = async (isl, q) => { const H = await open({ island: isl, query: 'guide=off&seed=moonlight&' + q, noRender: true, wait: 8000 });
  const d = await H.page.evaluate(() => { const I = window.__T.CUR, r = v => Math.round(v * 1000) / 1000;
    return { colliders: I.colliders.map(c => [r(c.x), r(c.z), r(c.r || 0), r(c.camR || 0), c.kind || '']), moons: (I.moons || []).map(m => [r(m.x || 0), r(m.y || 0), r(m.z || 0)]) }; });
  await H.close(); return d; };
const df = (x, y, k) => { const sx = new Set(x[k].map(String)), sy = new Set(y[k].map(String));
  return { onlyX: [...sx].filter(v => !sy.has(v)).slice(0, 8), onlyY: [...sy].filter(v => !sx.has(v)).slice(0, 8), nx: x[k].length, ny: y[k].length }; };
for (const isl of argIslands(['hub'])) {
  const a = await dump(isl, 'trees=A'), a2 = await dump(isl, 'trees=A'), c = await dump(isl, 'trees=C');
  for (const k of ['colliders', 'moons']) { console.log(isl, k, 'A vs A2', JSON.stringify(df(a, a2, k))); console.log(isl, k, 'A vs C', JSON.stringify(df(a, c, k))); } }
