/* The title card and its Credits card, on a phone upright, a phone on its side and a desktop: node qa/creditscard.mjs [tag]
   Checks no credit text shows during loading, the Credits button opens the card, Back and Escape return to the title,
   and the hub finishing its load behind the card does not throw the player out of it. qa/out/credits_<tag>.jpg */
import { open, OUT } from './_harness.mjs';
import { execFileSync } from 'child_process';
const tag = process.argv[2] || 'now', files = [], res = {};
for (const [k, vp, mobile] of [['phone', { width: 390, height: 844 }, true], ['side', { width: 844, height: 390 }, true], ['desk', { width: 1280, height: 720 }, false]]) {
  const H = await open({ navigate: false, viewport: vp, mobile });
  const p = H.page; const r = res[k] = {};
  await p.goto(`http://localhost:${H.port}/index_test.html?steady=0`, { waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(1500);
  r.splashGone = await p.evaluate(() => !document.getElementById('creditSplash') && !/Sketchfab/.test([...document.body.querySelectorAll('*')].filter(e => e.offsetParent && !e.closest('#ovCredits')).map(e => e.childNodes.length && [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('')).join(' ')));
  let f = `${OUT}/credits_${tag}_${k}_title.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 88 }); files.push(f);
  await p.click('#bTitleCredits'); await p.waitForTimeout(700);
  r.open = await p.evaluate(() => !document.getElementById('ovCredits').classList.contains('hide'));
  r.rows = await p.evaluate(() => document.querySelectorAll('#creditsList li').length);
  f = `${OUT}/credits_${tag}_${k}_card.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 88 }); files.push(f);
  /* still open once the hub has finished loading behind it */
  await p.waitForFunction(() => { const b = document.getElementById('bBegin'); return b && !b.disabled; }, null, { timeout: 900000 }).catch(() => {});
  await p.waitForTimeout(1200);
  r.openAfterLoad = await p.evaluate(() => !document.getElementById('ovCredits').classList.contains('hide'));
  await p.keyboard.press('Escape'); await p.waitForTimeout(600);
  r.escBack = await p.evaluate(() => !document.getElementById('ovTitle').classList.contains('hide') && document.getElementById('ovCredits').classList.contains('hide'));
  await p.click('#bTitleCredits'); await p.waitForTimeout(500); await p.click('#bCredits'); await p.waitForTimeout(600);
  r.backBack = await p.evaluate(() => !document.getElementById('ovTitle').classList.contains('hide'));
  f = `${OUT}/credits_${tag}_${k}_ready.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 88 }); files.push(f);
  r.errors = H.log.errors.slice(0, 3);
  await H.close();
}
console.log(JSON.stringify(res));
process.exit(0);
