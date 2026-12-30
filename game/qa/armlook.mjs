/* Full-body views of Lala to judge her arm proportions: node qa/armlook.mjs [tag]
   Standing idle from the front, three-quarter and side, plus one frame mid-jog.
   Prints her landmark heights (shoulder, elbow, wrist, fingertip, crotch, knee) in world units and as a
   fraction of her standing height, so the bend can be checked against real people, not just looked at.
   qa/out/arms_<tag>.jpg */
import { open, OUT } from './_harness.mjs';
import { execFileSync } from 'child_process';
const tag = process.argv[2] || 'now';
const H = await open({ island: 'hub', query: 'guide=off&weather=clear', wait: 20000, viewport: { width: 700, height: 1000 } });
const p = H.page;
await p.addStyleTag({ content: '#hud,.topbtn,#toast,#khint,#build,#cueLine,#stick,#cstick,.rbtn{display:none!important}' });
await p.waitForFunction(() => { const T = window.__T; return T.CUR && T.CUR.W.model; }, null, { timeout: 180000 }).catch(() => {});
await p.waitForTimeout(8000);
const marks = () => p.evaluate(() => {
  const W = window.__T.CUR.W, out = {}; let foot = 1e9, top = -1e9; const v = new THREE.Vector3();
  W.model.traverse(o => { if (o.isBone) { const n = o.name.replace(/^mixamorig:?/, ''); if (/^(LeftArm|LeftForeArm|LeftHand|LeftHandMiddle4|LeftHandMiddle3|LeftUpLeg|LeftLeg|LeftFoot|Head|HeadTop_End)$/.test(n)) { o.getWorldPosition(v); out[n] = [+v.x.toFixed(3), +v.y.toFixed(3), +v.z.toFixed(3)]; } } });
  const box = new THREE.Box3().setFromObject(W.model); out.box = [+box.min.y.toFixed(3), +box.max.y.toFixed(3)];
  return out; });
const m0 = await marks(); console.log(JSON.stringify(m0));
const files = [];
const a0 = await p.evaluate(() => window.__T.CUR.W.group.rotation.y);
/* the camera stays on the one clear line in front of her; she turns instead, so a tree behind the camera cannot block a side view */
const shot = async (k, ang, h, fov) => {
  await p.evaluate(([ang, h, fov, a0]) => { const T = window.__T, W = T.CUR.W, c = T.camera; W.active = false;
    W.heading = a0 - ang; W.group.rotation.y = a0 - ang; W.group.updateMatrixWorld(true);
    let hd = null, ft = null; W.model.traverse(o => { if(o.isBone){ const n = o.name.replace(/^mixamorig:?/, ''); if(n === 'Head') hd = o; if(n === 'LeftFoot') ft = o; } });
    const vh = new THREE.Vector3(), vf = new THREE.Vector3(); hd.getWorldPosition(vh); ft.getWorldPosition(vf);
    const top = vh.y + .45, bot = Math.max(0, vf.y - .35), cy = bot + (top - bot) * h, g = W.group.position;
    const dist = ((top - bot) * .56) / Math.tan(fov * Math.PI / 360);
    c.fov = fov; c.updateProjectionMatrix(); c.position.set(g.x + Math.sin(a0) * dist, cy, g.z + Math.cos(a0) * dist); c.lookAt(g.x, cy, g.z); }, [ang, h, fov, a0]);
  await p.waitForTimeout(3000);
  const f = `${OUT}/arms_${tag}_${k}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 92, timeout: 240000 }); files.push(f);
};
await shot('front', 0, .5, 16);
await shot('q3', .7, .5, 16);
await shot('side', 1.57, .5, 16);
await shot('back', 3.14, .5, 16);
execFileSync('python3', ['-c', `
import sys
from PIL import Image
fs=sys.argv[2:]; ims=[Image.open(f) for f in fs]; w,h=ims[0].size
s=Image.new('RGB',(w*len(ims),h))
for i,im in enumerate(ims): s.paste(im,(i*w,0))
s.save(sys.argv[1],quality=90)`, `${OUT}/arms_${tag}.jpg`, ...files]);
console.log(JSON.stringify({ out: `${OUT}/arms_${tag}.jpg`, errors: H.log.errors.slice(0, 3) }));
await H.close(); process.exit(0);
