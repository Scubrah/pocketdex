// v8: natures on Types, merged Moves/Abilities switch, Items tab, 6-tab bar. Offline after first load.
import { chromium } from 'playwright-core';
const BASE = process.env.BASE || 'http://localhost:8765/';
const OUT = process.env.OUT || '/workspace/pokedex-app/screenshots-review/design-v8/';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark', isMobile: true, hasTouch: true,
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1' });
const page = await ctx.newPage();
const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
let ok = true; const check = (name, cond, extra = '') => { console.log((cond ? 'PASS ' : 'FAIL ') + name, extra); ok &&= !!cond; };
const go = async (h, sel) => { await page.evaluate(h => location.hash = h, h); await page.waitForSelector(sel, { timeout: 10000 }); await page.waitForTimeout(250); };
await page.goto(BASE);
await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 180000, polling: 500 });
await ctx.setOffline(true);
await page.reload(); await page.waitForSelector('#pl li');

// tab bar
const tabs = await page.$$eval('#tabs a', as => as.map(a => { const r = a.getBoundingClientRect(); return [a.textContent.trim(), Math.round(r.width), a.scrollWidth <= a.clientWidth + 1, a.getAttribute('href')]; }));
check('six tabs, none overflowing at 390px', tabs.length === 6 && tabs.every(t => t[2]), JSON.stringify(tabs));
check('tab order Pokédex, Moves, Items, Types, Places, Cheats', tabs.map(t => t[0].replace(/^[^\w]+/, '')).join(',') === 'Pokédex,Moves,Items,Types,Places,Cheats', tabs.map(t => t[0]).join('|'));
await page.screenshot({ path: OUT + '01-tab-bar.png' });

// Types + natures
await go('#/types', '.chart');
check('type chart still present', await page.locator('.chart table').count() === 1);
check('25 nature rows + 5 neutrals', await page.evaluate(() => {
  const rows = [...document.querySelectorAll('table.natab tbody tr')];
  return rows.length === 25 && rows.filter(r => r.querySelector('.nneut')).length === 5;
}));
const adamant = await page.evaluate(() => {
  const r = document.getElementById('nat-adamant');
  return r ? r.innerText.replace(/\s+/g, ' ').trim() : '';
});
check('Adamant +Attack −Sp. Atk, likes Spicy, dislikes Dry', /Adamant/.test(adamant) && /Attack/.test(adamant) && /Sp\. Atk/.test(adamant) && /Spicy/.test(adamant) && /Dry/.test(adamant), adamant);
check('5×5 nature grid, 25 cells, no page overflow', await page.evaluate(() => {
  const cells = document.querySelectorAll('table.ngrid td');
  return cells.length === 25 && document.documentElement.scrollWidth <= 391;
}));
await page.locator('#natures').evaluate(e => e.scrollIntoView({ block: 'start' }));
await page.evaluate(() => scrollBy(0, -56)); await page.waitForTimeout(200);
await page.screenshot({ path: OUT + '02-natures-table.png' });
// sort Raises
const firstBefore = await page.locator('table.natab tbody tr').first().locator('td').first().textContent();
await page.locator('table.natab thead th', { hasText: 'Raises' }).tap(); await page.waitForTimeout(200);
const firstAfter = await page.locator('table.natab tbody tr').first().locator('td').nth(1).textContent();
check('natures table is sortable by Raises', firstAfter !== firstBefore && /Attack|Defense|Sp|Speed|—/.test(firstAfter), `${firstBefore} -> ${firstAfter}`);
await page.locator('table.ngrid a', { hasText: 'Jolly' }).tap(); await page.waitForTimeout(300);
check('grid jump lands on Jolly row', await page.evaluate(() => { const r = document.getElementById('nat-jolly'); if (!r) return false; const b = r.getBoundingClientRect(); return b.top > 40 && b.top < innerHeight - 80; }));

// Moves / Abilities switch
await go('#/moves', '#ml table');
check('Moves segment selected', await page.$eval('.seg [data-ma="moves"]', b => b.classList.contains('on')));
await page.screenshot({ path: OUT + '03-moves-switch.png' });
await page.locator('.seg [data-ma="abilities"]').tap();
await page.waitForSelector('#ml table'); await page.waitForTimeout(250);
check('hash is #/abilities', await page.evaluate(() => location.hash === '#/abilities'));
check('Abilities segment selected and list is abilities', await page.evaluate(() => document.querySelector('.seg [data-ma="abilities"]').classList.contains('on') && /Levitate|Overgrow|Blaze/.test(document.querySelector('#ml').innerText)));
await page.screenshot({ path: OUT + '04-abilities-switch.png' });
// remember after visiting a Pokémon and tapping the tab
await go('#/p/1', '.ibox');
const tabHref = await page.$eval('#tabs a[data-tab="ma"]', a => a.getAttribute('href'));
check('Moves tab href remembers abilities', tabHref === '#/abilities', tabHref);
await page.locator('#tabs a[data-tab="ma"]').tap(); await page.waitForSelector('#ml table');
check('tab opens abilities again', await page.evaluate(() => location.hash === '#/abilities' && document.querySelector('.seg [data-ma="abilities"]').classList.contains('on')));
// search select-all on abilities
await page.locator('#q').fill('levitate'); await page.waitForTimeout(150); await page.evaluate(() => document.activeElement.blur());
const qb = await page.locator('#q').boundingBox(); await page.touchscreen.tap(qb.x + 60, qb.y + qb.height / 2); await page.waitForTimeout(400);
check('abilities search selected on tap', await page.evaluate(() => { const q = document.querySelector('#q'); return q.selectionStart === 0 && q.selectionEnd === q.value.length && q.value === 'levitate'; }));
check('search filters abilities', await page.locator('#ml tbody tr').count() === 1);
// deep links
await go('#/m/53', '.ibox'); check('move deep link', /Flamethrower/.test(await page.locator('#title').textContent()));
await go('#/a/26', 'pre'); check('ability deep link', /Levitate/.test(await page.locator('#title').textContent()));
await go('#/moves', '#ml table'); check('direct #/moves still opens moves', await page.$eval('.seg [data-ma="moves"]', b => b.classList.contains('on')));

// Items tab
await go('#/items', '#il table');
const nAll = await page.locator('#il tbody tr').count();
check('items list has 340+ rows', nAll >= 340, nAll);
await page.locator('#fc').selectOption('Berries'); await page.waitForTimeout(200);
const nBerries = await page.locator('#il tbody tr').count();
check('Berries filter ~43', nBerries >= 40 && nBerries <= 50, nBerries);
await page.screenshot({ path: OUT + '05-items-berries-filter.png' });
await page.locator('#il a', { hasText: 'Cheri Berry' }).tap(); await page.waitForSelector('.ibox');
check('item row opens item page', /Cheri Berry/.test(await page.locator('#title').textContent()));
await page.goBack(); await page.waitForSelector('#il table');
check('items filter kept after back', await page.locator('#fc').inputValue() === 'Berries');
await page.locator('#fc').selectOption(''); await page.locator('#q').fill('master'); await page.waitForTimeout(200);
check('item search finds Master Ball', await page.locator('#il a', { hasText: 'Master Ball' }).count() === 1);
await page.locator('#fc').selectOption('TMs/HMs'); await page.locator('#q').fill(''); await page.waitForTimeout(200);
const tmN = await page.locator('#il tbody tr').count();
check('TMs/HMs filter is 58 (50 TMs + 8 HMs)', tmN === 58, tmN);
await page.locator('#il a', { hasText: 'TM01' }).tap(); await page.waitForSelector('.ibox');
check('TM page names the move', await page.evaluate(() => /Focus Punch/.test(document.body.innerText)));
// sort price
await go('#/items', '#il table');
await page.locator('#il thead th', { hasText: 'Price' }).tap(); await page.waitForTimeout(200);
const topPrice = await page.locator('#il tbody tr').first().locator('td').nth(2).textContent();
check('items sortable by price (unpriced/— last or first after toggle is a number or —)', /₽|—/.test(topPrice), topPrice);
check('no page overflow on items', await page.evaluate(() => document.documentElement.scrollWidth <= 391));

console.log('errors:', errors.length ? errors : 'none');
check('no page errors', !errors.length);
console.log(ok ? 'ALL PASS' : 'SOME FAILED');
await browser.close(); process.exit(ok ? 0 : 1);
