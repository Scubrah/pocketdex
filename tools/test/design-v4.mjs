import { chromium } from 'playwright-core';
const BASE = 'http://localhost:8765/', OUT = '/workspace/pokedex-app/screenshots-review/design-v4/';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, colorScheme: 'dark', isMobile: true, hasTouch: true });
const page = await ctx.newPage(); const errors = [];
page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
await page.goto(BASE);
await page.waitForFunction(async () => (await navigator.serviceWorker.ready).active?.state === 'activated');
console.log('cached:', await page.evaluate(async () => { const ks = await caches.keys(); return ks.length + ' cache(s), ' + (await (await caches.open(ks[ks.length - 1])).keys()).length + ' entries'; }));
await ctx.setOffline(true); const ext = [], failed = [];
page.on('request', r => !r.url().startsWith(BASE) && ext.push(r.url())); page.on('requestfailed', r => failed.push(r.url()));
await page.reload(); await page.waitForSelector('#pl li');
const go = async (h, sel) => { await page.evaluate(h => location.hash = h, h); await page.waitForSelector(sel); await page.waitForTimeout(300); };
const jump = async id => { await page.evaluate(id => { const el = document.getElementById(id); window.scrollTo(0, el.getBoundingClientRect().top + scrollY - 56); }, id); await page.waitForTimeout(300); };
const lid = n => page.evaluate(n => E.locations.find(l => l.n === n).id, n);
const ver = async v => { await page.click(`#vg [data-v="${v}"]`); await page.waitForTimeout(200); };
// 1 Places browser, Hoenn, Gyms filter
await go('#/locations', '#ll li'); await page.click('#rg [data-r="3"]'); await page.click('#pf [data-f="gym"]'); await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(200);
console.log('Hoenn gyms filter:', await page.evaluate(() => document.querySelector('#cnt').textContent));
await page.screenshot({ path: OUT + '01-places-hoenn-gyms-filter.png' });
await page.click('#pf [data-f="town"]'); await page.click('#rg [data-r="1"]'); console.log('Kanto towns:', await page.evaluate(() => document.querySelector('#cnt').textContent)); await page.click('#pf [data-f=""]');
// 2 Lilycove Emerald dept store
await go('#/l/' + await lid('Lilycove City'), '#vg'); await ver(9); await jump('s-shops'); await page.screenshot({ path: OUT + '02-lilycove-emerald-dept-store.png' });
// 3 Mauville Game Corner + NPCs
await go('#/l/' + await lid('Mauville City'), '#vg'); await ver(9);
await page.evaluate(() => { const h = [...document.querySelectorAll('#lshop h3')].find(x => x.textContent.includes('Prize exchange')); scrollTo(0, h.getBoundingClientRect().top + scrollY - 56); }); await page.waitForTimeout(200);
await page.screenshot({ path: OUT + '03-mauville-emerald-game-corner-prizes.png' });
await jump('s-gym'); await page.screenshot({ path: OUT + '04-mauville-emerald-gym-wattson.png' });
// 5 Petalburg Norman E
await go('#/l/' + await lid('Petalburg City'), '#vg'); await ver(9); await jump('s-gym'); await page.screenshot({ path: OUT + '05-petalburg-gym-norman-emerald.png' });
console.log('Norman E team:', await page.evaluate(() => [...document.querySelector('#lgym .battle').querySelectorAll('tbody tr')].map(r => r.querySelector('a.lnkrow > span:last-child').firstChild.textContent + ' ' + r.querySelector('td.n').textContent).join(', ')));
// 6 Celadon FRLG dept store
await go('#/l/' + await lid('Celadon City'), '#vg'); await ver(10); await jump('s-shops'); await page.screenshot({ path: OUT + '06-celadon-firered-dept-store.png' });
// 7 Goldenrod Crystal NPCs
await go('#/l/' + await lid('Goldenrod City'), '#vg'); await ver(6); await jump('s-npcs'); await page.screenshot({ path: OUT + '07-goldenrod-crystal-npcs-name-rater.png' });
console.log('Goldenrod C NPCs:', await page.evaluate(() => [...document.querySelectorAll('#lnpc tbody tr')].map(r => r.querySelector('.iname').textContent.trim()).join(' | ')));
// 8 FRLG tutors on a move page + learnset tutor link
await go('#/m/' + await page.evaluate(() => D.moves.find(m => m.n === 'Body Slam').id), '#lt'); await jump('tutors'); await page.screenshot({ path: OUT + '08-move-body-slam-tutors.png' });
await go('#/p/143', '#lt'); await page.click('#lg [data-g="FRLG"]'); await jump('s-tut'); await page.screenshot({ path: OUT + '09-snorlax-frlg-tutoring-with-locations.png' });
await page.evaluate(() => document.querySelector('#s-tut ~ table a[href^="#/l/"]').click()); await page.waitForSelector('#vg'); console.log('tutor link ->', await page.evaluate(() => document.querySelector('#ibox .head b').textContent));
// 10 Indigo Plateau FRLG league
await go('#/l/' + await lid('Indigo Plateau'), '#vg'); await ver(10); await jump('s-league'); await page.screenshot({ path: OUT + '10-indigo-plateau-firered-elite-four.png' });
// 11 item where to buy
await go('#/i/' + await page.evaluate(() => Object.keys(D.items).find(k => D.items[k] === 'Fire Stone')), '#where'); await jump('buy'); await page.screenshot({ path: OUT + '11-item-fire-stone-where-to-buy.png' });
// 12 Pokémon gift link (Lapras -> Saffron)
await go('#/p/131', '#lt'); await jump('s-loc'); await page.screenshot({ path: OUT + '12-lapras-locations-gift-link.png' });
// every location in every game renders without errors
const bad = await page.evaluate(async () => { const out = []; for (const l of E.locations) { location.hash = '#/l/' + l.id; await new Promise(r => setTimeout(r, 5));
  for (const b of [...document.querySelectorAll('#vg button')]) { b.click(); if (!document.querySelector('#lt')) out.push(l.n); } } return out; });
console.log('location pages failing:', bad.length ? bad : 'none');
const bad2 = await page.evaluate(async () => { const out = []; for (const k of Object.keys(SHOPITEM).concat(Object.keys(ITEMLOC))) { if (k.startsWith('m') || k.startsWith('p')) continue; location.hash = '#/i/' + encodeURIComponent(k); await new Promise(r => setTimeout(r, 3)); if (!document.querySelector('#where')) out.push(k); } return out; });
console.log('item pages failing:', bad2.length ? bad2.slice(0, 10) : 'none');
for (const x of ['#/moves', '#/m/53', '#/p/151', '#/p/329', '#/about', '#/types']) await go(x, 'main h2, main table, main .ibox, main ul');
const missing = await page.evaluate(() => [...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src));
console.log('errors:', errors.length ? errors.slice(0, 5) : 'none'); console.log('non-origin requests:', ext.length ? ext : 'none'); console.log('failed requests offline:', failed.length ? failed : 'none'); console.log('broken images:', missing.length ? missing : 'none');
await browser.close();
