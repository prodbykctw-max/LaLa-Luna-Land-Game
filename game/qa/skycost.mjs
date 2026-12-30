/* what the trees cost the sky-light bake and the load. One island; per case: ms in the bake, ms to first frame, one stills frame at the spawn.
   node qa/skycost.mjs <island>  -> qa/out/skycost_<island>.json, skycost_<island>_<case>.jpg */
import { open, argIslands, OUT } from './_harness.mjs';
import { writeFileSync, mkdirSync } from 'fs';
mkdirSync(OUT, { recursive: true });
for (const isl of argIslands(['hub'])) { const res = {};
  for (const [name, q, occ] of [['A', 'trees=A', 1], ['C_near', 'trees=C', 0], ['C_far', 'trees=C', 1], ['C_none', 'trees=C', 9], ['A2', 'trees=A', 1]]) {
    const t0 = Date.now();
    const H = await open({ island: isl, query: 'guide=off&seed=moonlight&' + q, wait: 1000, init: `window.__TREEOCC=${occ}` });
    await H.page.waitForFunction(() => window.__T.CUR && window.__T.CUR.skyLight && !window.__T.CUR.skyBusy, null, { timeout: 900000, polling: 500 }).catch(() => { });
    const d = await H.page.evaluate(() => ({ skyMs: window.__T.CUR.skyMs, occ: (window.__T.CUR._skyOcc || []).length, occTris: (window.__T.CUR._skyOcc || []).reduce((a, m) => a + (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3 * (m.isInstancedMesh ? Math.max(1, m.instanceMatrix.count) : 1), 0) }));
    res[name] = { ...d, wallMs: Date.now() - t0 };
    await H.page.waitForTimeout(8000);
    await H.page.screenshot({ path: `${OUT}/skycost_${isl}_${name}.jpg`, type: 'jpeg', quality: 90, timeout: 600000 }).catch(e => console.error(e.message));
    console.error('[skycost]', isl, name, JSON.stringify(res[name])); await H.close(); }
  writeFileSync(`${OUT}/skycost_${isl}.json`, JSON.stringify(res, null, 1)); }
