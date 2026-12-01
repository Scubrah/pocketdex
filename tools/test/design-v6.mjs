// v6: search select-all, Pokémon page reorder + slimmer card, learnset Compare. Offline after first load.
import { chromium } from 'playwright-core';
const BASE = process.env.BASE || 'http://localhost:8765/';
const OUT = process.env.OUT || '/workspace/pokedex-app/screenshots-review/design-v6/';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark', isMobile: true, hasTouch: true,
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1' });
const page = await ctx.newPage();
const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
await page.goto(BASE);
await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 180000, polling: 500 });
await ctx.setOffline(true); const failed = []; page.on('requestfailed', r => failed.push(r.url()));
await page.reload(); await page.waitForSelector('#pl li');
const go = async (h, sel) => { await page.evaluate(h => location.hash = h, h); await page.waitForSelector(sel, { timeout: 10000 }); await page.waitForTimeout(250); };
// 1 search select-all (real touch tap)
await page.locator('#q').fill('vibrava'); await page.waitForTimeout(150);
await page.evaluate(() => document.activeElement.blur());
const bb = await page.locator('#q').boundingBox(); await page.touchscreen.tap(bb.x + bb.width - 40, bb.y + bb.height / 2); await page.waitForTimeout(400);
const sel = await page.evaluate(() => { const q = document.querySelector('#q'); return [q.selectionStart, q.selectionEnd, q.value.length, document.activeElement === q]; });
console.log('search tap selection [start,end,len,focused]:', sel, sel[0] === 0 && sel[1] === sel[2] ? 'SELECTED' : 'NOT SELECTED');
await page.screenshot({ path: OUT + '01-search-focused-text-selected.png' });
await page.keyboard.type('fly'); await page.waitForTimeout(200);
console.log('after typing:', await page.locator('#q').inputValue(), '| rows:', await page.locator('#pl li').count());
// moves search too
await go('#/moves', '#ml table'); await page.locator('#q').fill('thunder'); await page.evaluate(() => document.activeElement.blur());
const mb = await page.locator('#q').boundingBox(); await page.touchscreen.tap(mb.x + 60, mb.y + mb.height / 2); await page.waitForTimeout(400);
console.log('moves search selected:', await page.evaluate(() => { const q = document.querySelector('#q'); return q.selectionStart === 0 && q.selectionEnd === q.value.length; }));
await page.locator('#q').fill(''); await page.evaluate(() => document.activeElement.blur());
await go('#/', '#pl li'); await page.locator('#q').fill(''); await page.evaluate(() => document.activeElement.blur());
// 2 Flygon card + order
await go('#/p/330', '#lt table');
const cells = await page.evaluate(() => [...document.querySelectorAll('#ibox .grid .cell')].map(c => { const r = c.getBoundingClientRect(); return [c.querySelector('b').textContent, Math.round(r.x), Math.round(r.width)]; }));
console.log('card cells:', cells.map(c => c[0]).join(' | '));
const order = await page.evaluate(() => [...document.querySelectorAll('#app > h2')].map(h => h.firstChild.textContent.trim()));
console.log('section order:', order.join(' > '));
console.log('toc:', (await page.locator('.toc > ol > li > a').allTextContents()).join(' > '));
await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '02-flygon-card.png' });
await page.evaluate(() => document.querySelector('.toc').scrollIntoView({ block: 'start' })); await page.evaluate(() => window.scrollBy(0, -70)); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '03-flygon-section-order-toc.png' });
await page.evaluate(() => document.getElementById('s-stats').scrollIntoView()); await page.evaluate(() => window.scrollBy(0, -60)); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '03b-flygon-stats-first.png' });
// 3 Vibrava compare off/on
await go('#/p/329', '#lt table');
console.log('compare default checked:', await page.locator('#cmp').isChecked());
await page.evaluate(() => { document.getElementById('s-learn').scrollIntoView(); window.scrollBy(0, -60); }); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '04-vibrava-learnset-compare-off.png' });
await page.locator('#cmp').check(); await page.waitForSelector('table.cmpt');
const hdr = await page.locator('#s-lv + .cmpwrap th').allTextContents();
console.log('compare lv headers:', hdr.join(' | '));
const lvRows = await page.evaluate(() => [...document.querySelectorAll('#s-lv + .cmpwrap tbody tr')].map(tr => [...tr.cells].slice(0, 4).map(td => td.textContent.trim()).join(' ')));
console.log('lv rows (Trap Vib Fly Move):', lvRows.slice(0, 14).join(' / '));
console.log('tm rows:', await page.locator('#s-tm + .cmpwrap tbody tr').count(), '| egg rows:', await page.locator('#s-egg + .cmpwrap tbody tr').count(), '| tutor rows:', await page.locator('#s-tut + .cmpwrap tbody tr').count());
const fit = await page.evaluate(() => { const w = document.querySelector('.cmpwrap'); return [w.clientWidth, w.scrollWidth, document.documentElement.scrollWidth]; });
console.log('cmpwrap client/scroll width, page width:', fit);
await page.evaluate(() => { document.getElementById('s-learn').scrollIntoView(); window.scrollBy(0, -60); }); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '05-vibrava-learnset-compare-on.png' });
// sort the compare table by Flygon column
await page.locator('#s-lv + .cmpwrap th', { hasText: 'Flygon' }).click(); await page.waitForTimeout(150);
console.log('sorted by Flygon col:', (await page.evaluate(() => [...document.querySelectorAll('#s-lv + .cmpwrap tbody tr')].map(tr => tr.cells[2].textContent.trim()))).slice(0, 12).join(','));
await page.evaluate(() => { document.getElementById('s-tm').scrollIntoView(); window.scrollBy(0, -60); }); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '06-vibrava-tm-compare-on.png' });
// session memory -> Gloom (branched)
await go('#/p/44', '#lt table');
console.log('gloom compare remembered:', await page.locator('#cmp').isChecked(), '| headers:', (await page.locator('#s-lv + .cmpwrap th.fc').allTextContents()).join(' | '));
await page.evaluate(() => { document.getElementById('s-learn').scrollIntoView(); window.scrollBy(0, -60); }); await page.waitForTimeout(300);
await page.screenshot({ path: OUT + '07-gloom-branched-compare-on.png' });
await go('#/p/133', '#lt table'); console.log('eevee family:', (await page.locator('#s-lv + .cmpwrap th.fc').allTextContents()).join(' | '));
await go('#/p/128', '#lt table'); console.log('tauros (single stage) toggle disabled:', await page.locator('#cmp').isDisabled(), '| plain tables:', await page.locator('#lt table.cmpt').count() === 0);
// Pokémon pages render for all species with compare on, no errors
const bad = [];
for (const id of [1, 25, 74, 129, 133, 151, 172, 236, 265, 290, 292, 328, 351, 366, 386]) { await page.evaluate(h => location.hash = h, '#/p/' + id); try { await page.waitForSelector('#lt h3', { timeout: 4000 }); } catch { bad.push(id); } }
console.log('spot pages failing:', bad.length ? bad : 'none');
await page.locator('#cmp').uncheck().catch(() => {});
console.log('errors:', errors.length ? errors : 'none'); console.log('failed offline:', failed.length ? failed : 'none');
await browser.close();
