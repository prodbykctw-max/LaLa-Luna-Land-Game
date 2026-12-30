/* Lala mid-run, seen from the side, to check how her elbows and knees bend: node qa/jogshot.mjs [tag]
   Holds W (run) and turns the chase camera with E until it looks at her side, then takes three frames a moment apart.
   qa/out/jog_<tag>.jpg */
import { open, OUT } from './_harness.mjs';
import { execFileSync } from 'child_process';
const tag = process.argv[2] || 'now';
const H = await open({ island: 'hub', query: 'guide=off&weather=clear', wait: 20000, viewport: { width: 800, height: 800 } });
const p = H.page;
await p.addStyleTag({ content: '#hud,.topbtn,#toast,#khint,#build,#cueLine,#stick,#cstick,.rbtn{display:none!important}' });
await p.waitForFunction(() => { const T = window.__T; return T.CUR && T.CUR.W.model; }, null, { timeout: 180000 }).catch(() => {});
await p.waitForTimeout(4000);
const key = (c, d) => p.evaluate(([c, d]) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { code: c, bubbles: true })), [c, d]);
await p.evaluate(() => { window.__T.CUR.W.active = true; });
await key('KeyD', true);
const files = [];
for (let i = 0; i < 40; i++) {
  await p.waitForTimeout(500);
  const side = await p.evaluate(() => { const T = window.__T, W = T.CUR.W, c = T.camera; const dx = c.position.x - W.group.position.x, dz = c.position.z - W.group.position.z;
    const face = W.group.rotation.y, a = Math.atan2(dx, dz); let d = a - face; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return Math.abs(Math.abs(d) - Math.PI / 2); });
  if (side < .5 && i > 3) { const f = `${OUT}/jog_${tag}_${files.length}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 90, timeout: 240000 }); files.push(f); if (files.length >= 3) break; }
}
await key('KeyD', false);
if (files.length) execFileSync('python3', ['-c', `
import sys
from PIL import Image
fs=sys.argv[2:]; ims=[Image.open(f) for f in fs]; w,h=ims[0].size
s=Image.new('RGB',(w*len(ims),h))
for i,im in enumerate(ims): s.paste(im,(i*w,0))
s.save(sys.argv[1],quality=88)`, `${OUT}/jog_${tag}.jpg`, ...files]);
console.log(JSON.stringify({ shots: files.length, out: `${OUT}/jog_${tag}.jpg`, errors: H.log.errors.slice(0, 3) }));
await H.close(); process.exit(0);
