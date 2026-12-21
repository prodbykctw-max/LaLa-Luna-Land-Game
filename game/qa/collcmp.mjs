/* COLLIDERS A vs C: the same island, same seed, ?trees=A and the default (C); every collider and moon/objective position must be identical.
   node qa/collcmp.mjs [island ...]  -> qa/out/collcmp.json */
import { open, argIslands, OUT } from './_harness.mjs';
import { writeFileSync, mkdirSync } from 'fs';
const res = {}; let bad = 0;
const dump = async (isl, q) => { const H = await open({ island: isl, query: 'guide=off&seed=moonlight&' + q, noRender: true, wait: 8000 });
  const d = await H.page.evaluate(() => { const I = window.__T.CUR, r = v => Math.round(v * 1000) / 1000;
    return { colliders: I.colliders.map(c => [r(c.x), r(c.z), r(c.r || 0), r(c.camR || 0), c.kind || '']), moons: (I.moons || []).map(m => [r(m.x || 0), r(m.y || 0), r(m.z || 0)]) }; });
  await H.close(); return d; };
for (const isl of argIslands(['hub', 'green', 'gr', 'sanity', 'town'])) {
  const a = await dump(isl, 'trees=A'), c = await dump(isl, 'trees=C'), d = await dump(isl, '');
  const sa = JSON.stringify(a), sc = JSON.stringify(c), sd = JSON.stringify(d);
  res[isl] = { colliders: a.colliders.length, moons: a.moons.length, A_eq_C: sa === sc, A_eq_default: sa === sd };
  if (sa !== sc || sa !== sd) bad++; console.error('[collcmp]', isl, JSON.stringify(res[isl])); }
mkdirSync(OUT, { recursive: true }); writeFileSync(`${OUT}/collcmp.json`, JSON.stringify(res, null, 1)); process.exit(bad ? 1 : 0);
