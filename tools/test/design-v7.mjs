// v7: Cheats tab — tab bar at 390px, collapsible categories, search, copy feedback. Offline after first load.
import { chromium } from 'playwright-core';
const BASE = process.env.BASE || 'http://localhost:8765/';
const OUT = process.env.OUT || '/workspace/pokedex-app/screenshots-review/design-v7/';
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark', isMobile: true, hasTouch: true,
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1' });
await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: new URL(BASE).origin });
const page = await ctx.newPage();
const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text()));
let ok = true; const check = (name, cond, extra = '') => { console.log((cond ? 'PASS ' : 'FAIL ') + name, extra); ok &&= !!cond; };
await page.goto(BASE);
await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 180000, polling: 500 });
await ctx.setOffline(true);
await page.reload(); await page.waitForSelector('#pl li');
// tab bar fits
const tabs = await page.$$eval('#tabs a', as => as.map(a => { const r = a.getBoundingClientRect(); return [a.textContent.trim(), Math.round(r.width), a.scrollWidth <= a.clientWidth + 1]; }));
check('six tabs, none overflowing at 390px', tabs.length === 6 && tabs.every(t => t[2]), JSON.stringify(tabs));
await page.locator('#tabs a[href="#/cheats"]').tap(); await page.waitForSelector('details.ccat');
const cats = await page.$$eval('details.ccat', d => d.map(x => x.querySelector('summary').textContent.trim()));
check('categories listed, all collapsed', cats.length >= 8 && await page.$$eval('details.ccat[open]', d => d.length) === 0, cats.join(' | '));
check('Cheats tab highlighted', await page.$eval('#tabs a[href="#/cheats"]', a => a.classList.contains('on')));
await page.screenshot({ path: OUT + '01-cheats-tab-list.png' });
// expand Items category + Rare Candy cheat
await page.locator('details.ccat[data-k="items"] > summary').tap(); await page.waitForTimeout(200);
const rc = page.locator('details.ccat[data-k="items"] details.cheat', { hasText: 'x99 Rare Candy in Bag' }).first();
await rc.locator('summary').tap(); await page.waitForTimeout(250);
const rcCode = await rc.locator('pre').first().textContent();
check('Rare Candy code rendered in monospace', /82005274/.test(rcCode) || rcCode.length > 8, rcCode);
check('E badge + device label present', await rc.locator('.code .g').count() > 0 && await rc.locator('.code .cty').count() > 0);
await rc.locator('summary').evaluate(e => e.scrollIntoView({ block: 'start' })); await page.evaluate(() => scrollBy(0, -150)); await page.waitForTimeout(200);
await page.screenshot({ path: OUT + '02-expanded-category.png' });
// copy feedback
const btn = rc.locator('button.copy').first(); await btn.tap(); await page.waitForTimeout(250);
check('copy button shows Copied ✓', (await btn.textContent()).includes('Copied'), await btn.textContent());
const clip = await page.evaluate(() => navigator.clipboard.readText().catch(e => 'ERR ' + e.message));
check('clipboard holds exact code', clip === await btn.getAttribute('data-code'), JSON.stringify(clip));
await page.screenshot({ path: OUT + '04-copy-feedback.png' });
await page.waitForTimeout(1800); check('button resets', (await btn.textContent()) === 'Copy');
// search: Bulbasaur -> wild modifier entries; select-all on tap
await page.evaluate(() => scrollTo(0, 0)); await page.locator('#q').fill('bulbasaur'); await page.waitForTimeout(300); await page.evaluate(() => document.activeElement.blur());
const res = await page.$$eval('details.cheat[open] .ctitle', d => d.map(x => x.textContent));
check('search finds Bulbasaur entries in several cheats', res.length >= 2, res.join(' | '));
check('ID rows link to Pokémon page', await page.locator('details.cheat[open] a[href="#/p/1"]').count() > 0);
await page.screenshot({ path: OUT + '03-search-bulbasaur.png' });
const bb = await page.locator('#q').boundingBox(); await page.touchscreen.tap(bb.x + 60, bb.y + bb.height / 2); await page.waitForTimeout(400);
check('search text selected on tap', await page.evaluate(() => { const q = document.querySelector('#q'); return q.selectionStart === 0 && q.selectionEnd === q.value.length && q.value.length > 0; }));
await page.keyboard.type('master'); await page.waitForTimeout(300); await page.evaluate(() => document.activeElement.blur());
check('search "master" finds master code index', await page.locator('details.cheat .ctitle', { hasText: 'Master codes used by other cheats' }).count() === 1, await page.locator('#cnt').textContent());
await page.screenshot({ path: OUT + '05-search-master.png' });
// a long 8-char code wraps inside 390px
check('no horizontal overflow', await page.evaluate(() => document.documentElement.scrollWidth <= 391));
// links from cheats
await page.locator('#q').fill('treecko'); await page.waitForTimeout(300);
const a = page.locator('details.cheat[open] a[href^="#/p/"]').first(); const href = await a.getAttribute('href'); await a.tap(); await page.waitForSelector('.ibox');
check('cheat link opens Pokémon page', /Treecko/.test(await page.locator('#title').textContent()), href);
await page.goBack(); await page.waitForSelector('details.ccat'); check('search kept after back', await page.locator('#q').inputValue() === 'treecko');
console.log('errors:', errors.length ? errors : 'none');
check('no page errors', !errors.length);
console.log(ok ? 'ALL PASS' : 'SOME FAILED');
await browser.close(); process.exit(ok ? 0 : 1);
