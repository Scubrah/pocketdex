// v5: region maps w/ hotspots, pinned bottom bar, sortable tables, red header. Offline after first load.
import { chromium } from 'playwright-core';
const BASE = process.env.BASE || 'http://localhost:8765/';
const OUT = '/workspace/pokedex-app/screenshots-review/design-v5/';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark', isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
await page.goto(BASE);
await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 180000, polling: 500 });
await ctx.setOffline(true);
const failed = []; page.on('requestfailed', r => failed.push(r.url()));
await page.reload(); await page.waitForSelector('#pl li');
const go = async (h, sel) => { await page.evaluate(h => location.hash = h, h); await page.waitForSelector(sel, { timeout: 10000 }); await page.waitForTimeout(250); };
// 1 red header at top
await page.screenshot({ path: OUT + '01-red-header-top.png' });
const hdrColor = await page.evaluate(() => getComputedStyle(document.querySelector('header')).backgroundImage);
console.log('header bg:', hdrColor.slice(0, 60), '| h1 font:', await page.evaluate(() => getComputedStyle(document.querySelector('header h1')).fontFamily.slice(0, 40)));
// 2 header faded after scroll
await page.mouse.wheel(0, 900); await page.waitForTimeout(150); await page.mouse.wheel(0, 300); await page.waitForTimeout(500);
console.log('hdr-off after scroll:', await page.evaluate(() => document.body.classList.contains('hdr-off')));
await page.screenshot({ path: OUT + '02-header-faded-after-scroll.png' });
await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(400);
console.log('hdr back at top:', !(await page.evaluate(() => document.body.classList.contains('hdr-off'))));
// 3 Hoenn map with hotspots
await go('#/locations', '#ll li');
await page.evaluate(() => document.querySelector('#rg [data-r="3"]').click()); await page.waitForSelector('.rmap .hs');
const counts = {};
for (const r of ['1', '2', '3', '11']) { await page.evaluate(r => document.querySelector(`#rg [data-r="${r}"]`).click(), r); await page.waitForTimeout(150);
  counts[r] = await page.evaluate(() => ({maps: document.querySelectorAll('.rmap .rmtabs button').length || document.querySelectorAll('.rmap').length, hs: new Set([...document.querySelectorAll('.rmap .hs')].map(a => a.dataset.l)).size, img: !!document.querySelector('.rmap img')?.naturalWidth})); }
console.log('region maps (Kanto,Johto,Hoenn,Orre):', JSON.stringify(counts));
await page.evaluate(() => document.querySelector('#rg [data-r="3"]').click()); await page.waitForTimeout(300);
await page.evaluate(() => document.querySelector('.rmap button[data-z="1"]').click()); await page.waitForTimeout(300);
await page.evaluate(() => { const s = document.querySelector('.rmscroll'); s.scrollLeft = 0; });
await page.screenshot({ path: OUT + '03-hoenn-map-hotspots.png' });
// filter dims
await page.evaluate(() => document.querySelector('#pf [data-f="gym"]').click()); await page.waitForTimeout(200);
console.log('gym filter: lit hotspots', await page.evaluate(() => new Set([...document.querySelectorAll('.rmap .hs:not(.dim)')].map(a => a.dataset.l)).size));
await page.screenshot({ path: OUT + '04-hoenn-map-gym-filter.png' });
await page.evaluate(() => document.querySelector('#pf [data-f=""]').click()); await page.waitForTimeout(200);
// 5 tap Lilycove hotspot (real tap at its centre)
const box = await page.evaluate(() => { const a = [...document.querySelectorAll('.rmap .hs')].find(a => a.getAttribute('aria-label').startsWith('Lilycove City')); a.scrollIntoView({block: 'center', inline: 'center'}); const r = a.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, a.getAttribute('aria-label')]; });
await page.waitForTimeout(300);
const box2 = await page.evaluate(() => { const a = [...document.querySelectorAll('.rmap .hs')].find(a => a.getAttribute('aria-label').startsWith('Lilycove City')); const r = a.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
await page.touchscreen.tap(box2[0], box2[1]); await page.waitForTimeout(500);
let title = await page.locator('#title').textContent();
if (await page.locator('.rmpop').count()) { await page.screenshot({ path: OUT + '05a-hotspot-chooser.png' }); await page.locator('.rmpop a').first().click(); await page.waitForTimeout(400); title = await page.locator('#title').textContent(); }
console.log('tapped', box[2], '->', title, await page.evaluate(() => location.hash));
await page.screenshot({ path: OUT + '05-tapped-hotspot-opens-place.png' });
// all hotspots resolve to existing places (sample-check every link)
// 6 short type chart page, bar at bottom
await go('#/types', '.chart');
const nav = await page.evaluate(() => { const r = document.querySelector('#tabs').getBoundingClientRect(); return {bottom: r.bottom, vh: innerHeight, docH: document.documentElement.scrollHeight}; });
console.log('type chart nav:', JSON.stringify(nav), nav.bottom === nav.vh ? 'PINNED' : 'NOT PINNED');
await page.screenshot({ path: OUT + '06-type-chart-bar-pinned.png' });
// 7 TM table sorted by type (Flygon)
await go('#/p/330', '#lt table');
await page.evaluate(() => document.getElementById('s-tm').scrollIntoView()); await page.waitForTimeout(200);
await page.locator('#s-tm + table th', { hasText: 'Type' }).click(); await page.waitForTimeout(200);
const tmTypes = await page.locator('#s-tm + table tbody tr td:nth-child(3)').allTextContents();
console.log('TM by type:', tmTypes.join(', '));
await page.evaluate(() => { document.getElementById('s-tm').scrollIntoView(); window.scrollBy(0, -60); }); await page.waitForTimeout(500);
await page.screenshot({ path: OUT + '07-tm-table-sorted-by-type.png' });
await page.locator('#s-tm + table th', { hasText: 'Cat' }).click();
console.log('TM by cat (desc? first tap asc):', (await page.locator('#s-tm + table tbody tr td:nth-child(4)').allTextContents()).join(','));
await page.locator('#s-tm + table th', { hasText: 'Pwr' }).click(); await page.locator('#s-tm + table th', { hasText: 'Pwr' }).click();
console.log('TM by pwr desc:', (await page.locator('#s-tm + table tbody tr td:nth-child(5)').allTextContents()).join(','));
// sortable counts on a few pages
const sortables = {};
for (const [h, s] of [['#/moves', '#ml table'], ['#/i/1', 'h2'], ['#/l/434', '#lt'], ['#/eg/Monster', 'table']]) { await go(h, s); sortables[h] = await page.evaluate(() => document.querySelectorAll('th.sortable').length); }
console.log('sortable headers:', JSON.stringify(sortables));
await go('#/moves', '#ml table'); await page.locator('#ml th', { hasText: 'Pwr' }).click(); await page.locator('#ml th', { hasText: 'Pwr' }).click();
console.log('moves by power desc top:', (await page.locator('#ml tbody tr td:first-child').allTextContents()).slice(0, 4).join(', '));
// Pokédex sort
await go('#/', '#pl li'); await page.selectOption('#fs', 'bst'); await page.waitForTimeout(150);
console.log('dex by BST:', (await page.locator('#pl .nm').allTextContents()).slice(0, 3).join(', '));
await page.selectOption('#fs', '');
console.log('errors:', errors.length ? errors : 'none'); console.log('failed offline:', failed.length ? failed : 'none');
await browser.close();
