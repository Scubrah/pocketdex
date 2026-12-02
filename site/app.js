'use strict';
// PocketDex — dark Bulbapedia-style offline Pokédex (Gen 1–3). All data local; no network beyond this origin.
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const TC = {Normal:'#A8A878',Fire:'#F08030',Water:'#6890F0',Electric:'#F8D030',Grass:'#78C850',Ice:'#98D8D8',Fighting:'#C03028',Poison:'#A040A0',Ground:'#E0C068',Flying:'#A890F0',Psychic:'#F85888',Bug:'#A8B820',Rock:'#B8A038',Ghost:'#705898',Dragon:'#7038F8',Dark:'#705848',Steel:'#B8B8D0','???':'#68A090'};
// darker tints for large surfaces (Bulbapedia "dark" type colors)
const TD = {Normal:'#6D6D4E',Fire:'#9C531F',Water:'#445E9C',Electric:'#A1871F',Grass:'#4E8234',Ice:'#638D8D',Fighting:'#7D1F1A',Poison:'#682A68',Ground:'#927D44',Flying:'#6D5E9C',Psychic:'#A13959',Bug:'#6D7815',Rock:'#786824',Ghost:'#493963',Dragon:'#4924A1',Dark:'#49392F',Steel:'#787887','???':'#44685E'};
const STATN = ['HP','Attack','Defense','Sp. Atk','Sp. Def','Speed'], STATS = ['HP','Atk','Def','SpA','SpD','Spe'];
const STATC = ['#FF5959','#F5AC78','#FAE078','#9DB7F5','#A7DB8D','#FA92B2'];
const GV = { // version id -> [abbr, color, dark text?]
  1:['R','#FF1111'],2:['B','#1111FF'],3:['Y','#FFD733',1],4:['G','#DAA520'],5:['S','#C0C0C0',1],6:['C','#4FD9FF',1],
  7:['R','#A00000'],8:['S','#0000A0'],9:['E','#00A000'],10:['FR','#FF7327'],11:['LG','#00DD00',1],19:['Colo','#604E82'],20:['XD','#3E3E6E']};
const GEN_OF_V = {1:1,2:1,3:1,4:2,5:2,6:2,7:3,8:3,9:3,10:3,11:3};
const MAIN_V = [1,2,3,4,5,6,7,8,9,10,11], SIDE_V = [19,20];
const VKEY = {red:1,blue:2,yellow:3,gold:4,silver:5,crystal:6,ruby:7,sapphire:8,emerald:9,firered:10,leafgreen:11,colosseum:19,xd:20};
const LGAME = {E:'Emerald',FRLG:'FireRed/LeafGreen',RS:'Ruby/Sapphire'};
const REG = {1:['Kanto','#B03A2E'],2:['Johto','#A8862A'],3:['Hoenn','#2E7D4F'],11:['Orre','#7A5A3A']};
const ROMAN = ['', 'I', 'II', 'III'];
let PL = {shops:{}, gyms:{}, league:{}, npcs:{}, poi:{}}, TUTORS = {}, NPCBYPOKE = {}, SHOPITEM = {}, LI = {}, ITEMLOC = {}, MAPS = {}, D, L, E, B, P = {}, MV = {}, AB = {}, TY = {}, LOC = {}, encByPoke = {}, learnIdx = null;
const scrollPos = {}, state = {q:'', type:'', gen:'', mq:'', mtype:'', mcat:'', iq:'', icat:'', lreg:'1', lver:null, lgame:'E', spr:'e', ma: (() => { try { return sessionStorage.getItem('pdx-ma') === 'abilities' ? 'abilities' : 'moves'; } catch { return 'moves'; } })(), cmp: (() => { try { return !!sessionStorage.getItem('pdx-cmp'); } catch { return false; } })()};

let RMAPS = [];
async function load() {
  const j = u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
  [D, L, E, B, MAPS, LI, PL, RMAPS] = await Promise.all(['data/dex.json','data/learn.json','data/enc.json','data/bp.json','data/maps.json','data/litems.json','data/places.json','data/rmaps.json'].map(j));
  Object.entries(PL.npcs).forEach(([lid, ns]) => ns.forEach(n => { if (n.m) (TUTORS[n.m] ||= []).push([+lid, n]); [n.p, n.p2].forEach(x => x && (NPCBYPOKE[x] ||= []).push([+lid, n])); }));
  Object.entries(PL.shops).forEach(([lid, ss]) => ss.forEach(sh => sh.it.forEach(r => (SHOPITEM[r[0]] ||= []).push([+lid, sh, r]))));
  Object.entries(LI).forEach(([lid, rows]) => rows.forEach(r => (ITEMLOC[r[0]] ||= []).push([+lid, ...r.slice(1)])));
  D.pokemon.forEach(p => P[p.id] = p); D.moves.forEach(m => MV[m.id] = m); D.abilities.forEach(a => AB[a.id] = a);
  D.types.forEach(t => TY[t.id] = t); TY[0] = {id:0, n:'???'};
  E.locations.forEach(l => { LOC[l.id] = l; l.a.forEach(a => a.e.forEach(e => (encByPoke[e[1]] ||= []).push([l, a, e]))); });
  indexItems();
}
let ITEMVERS = {};
function indexItems() {
  const byTm = {};
  Object.entries(D.itemMeta || {}).forEach(([id, m]) => { if (m.tm) byTm[m.tm.toUpperCase()] = id; });
  const aliasKey = k => {
    const m = String(k).match(/(?:^m\d+:)?(?:n:)?\s*(TM|HM)\s*0*(\d+)/i);
    return m ? byTm[m[1].toUpperCase() + String(m[2]).padStart(2, '0')] : null;
  };
  const addLoc = (id, row) => {
    const list = (ITEMLOC[id] ||= []);
    if (!list.some(x => x[0] === row[0] && String(x[2]||'') === String(row[2]||'') && String(x[3]||'') === String(row[3]||''))) list.push(row);
  };
  for (const [k, rows] of Object.entries({...ITEMLOC})) {
    const id = aliasKey(k); if (!id || String(k) === String(id)) continue;
    rows.forEach(r => addLoc(id, r));
  }
  for (const [k, rows] of Object.entries({...SHOPITEM})) {
    const id = aliasKey(k); if (!id || String(k) === String(id)) continue;
    (SHOPITEM[id] ||= []).push(...rows.filter(r => !(SHOPITEM[id]||[]).some(x => x[0]===r[0] && x[1]===r[1])));
  }
  ITEMVERS = {};
  const addV = (id, vs) => { const s = (ITEMVERS[id] ||= new Set()); (vs||[]).forEach(v => s.add(+v)); };
  Object.entries(ITEMLOC).forEach(([id, rows]) => rows.forEach(r => addV(id, r[1])));
  Object.entries(SHOPITEM).forEach(([id, rows]) => rows.forEach(([, sh]) => addV(id, sh.v)));
  D.pokemon.forEach(p => Object.entries(p.hi || {}).forEach(([v, xs]) => xs.forEach(([i]) => addV(String(i), [+v]))));
}
const itemName = id => {
  const m = (D.itemMeta || {})[id], n = D.items[id] ?? 'Item ' + id;
  return m?.tm && m.move && MV[m.move] ? `${m.tm} ${MV[m.move].n}` : n;
};
const syncSearchH = () => document.documentElement.style.setProperty('--search-h', (($('.search')?.offsetHeight) || 112) + 'px');

// ---------- helpers ----------
const tname = id => TY[id]?.n ?? '???';
const tbadge = (id, sm) => `<a class="t${sm ? ' sm' : ''}" style="background:${TC[tname(id)]}" href="#/t/${id}">${esc(tname(id))}</a>`;
const catb = c => `<span class="cat ${c}">${c === 'physical' ? 'Phys' : c === 'special' ? 'Spec' : 'Stat'}</span>`;
const gbadge = v => { const g = GV[v]; return `<span class="g" style="background:${g[1]};${g[2] ? 'color:#111;text-shadow:none' : ''}" title="${esc(D.versions[v]?.n)}">${g[0]}</span>`; };
const pname = id => { const p = P[id]; return p ? p.n + (p.form ? ` (${p.form})` : '') : '#' + id; };
const plink = id => `<a href="#/p/${id}">${esc(pname(id))}</a>`;
const mlink = id => `<a href="#/m/${id}">${esc(MV[id]?.n)}</a>`;
const alink = id => `<a href="#/a/${id}">${esc(AB[id]?.n)}</a>`;
const llink = l => `<a href="#/l/${l.id}">${esc(l.n)}</a>`;
const eglink = g => `<a href="#/eg/${encodeURIComponent(g)}">${esc(g)}</a>`;
const ilink = id => `<a href="#/i/${id}">${esc(D.items[id] ?? 'Item ' + id)}</a>`;
// location-item keys: PokeAPI item id | 'm<moveId>:TMxx Name' | 'n:<name>' (no PokeAPI entry)
const ikName = k => k.startsWith('m') ? k.split(':')[1] : k.startsWith('n:') ? k.slice(2) : (D.items[k] ?? 'Item ' + k);
const iklink = k => k.startsWith('m') ? `<a href="#/m/${k.slice(1).split(':')[0]}"><span class="tmb">${esc(k.split(':')[1].split(' ')[0])}</span> ${esc(k.split(':')[1].split(' ').slice(1).join(' '))}</a>` : `<a href="#/i/${encodeURIComponent(k)}">${esc(ikName(k))}</a>`;
const HOWC = {Hidden:'#7a5cc2', 'Berry tree':'#3f8f4a', 'Rock Smash':'#8a6a3a', 'Gift / NPC':'#b0782a', 'Underwater (Dive)':'#2a6fb0', Visible:'#4a5568'};
const howchip = h => `<span class="how" style="background:${HOWC[h.split(' · ')[0]] || '#4a5568'}">${esc(h)}</span>`;
let ITEMBYNAME = null, MOVEBYNAME = null;
function linkify(text) { // wiki-style links inside evolution-method text: items + moves
  ITEMBYNAME ||= Object.entries(D.items).sort((a, b) => b[1].length - a[1].length);
  MOVEBYNAME ||= D.moves.map(m => [m.id, m.n]).sort((a, b) => b[1].length - a[1].length);
  let s = esc(text);
  for (const [id, n] of ITEMBYNAME) { const e = esc(n); if (s.includes(e)) s = s.replace(e, `<a href="#/i/${id}">${e}</a>`); }
  s = s.replace(/knowing ([^<]+)$/, (m, n) => { const mv = MOVEBYNAME.find(x => x[1] === n.trim()); return mv ? `knowing <a href="#/m/${mv[0]}">${esc(n)}</a>` : m; });
  return s;
}
const evtxt = (ev, lc) => ev.map(t => linkify(lc ? lcfirst(t) : t)).join(' or ');
const pad = n => String(n).padStart(3, '0');
const vname = v => D.versions[v]?.n ?? v;
function sprite(id, size = 40, set = 'e') {
  let sid = P[id]?.sid ?? id; if (set === 'f' && sid > 151) set = 'e';
  const k = size / 64, i = sid - 1;
  return `<span class="spr" style="width:${size}px;height:${size}px;background-image:url(img/${set}.webp);background-size:${1280 * k}px auto;background-position:${-(i % 20) * 64 * k}px ${-Math.floor(i / 20) * 64 * k}px"></span>`;
}
const tIdx = id => D.types.findIndex(t => t.id == id);
const mult = (atk, defs) => defs.reduce((x, d) => x * D.chart[tIdx(atk)][tIdx(d)] / 2, 1);
const tint = (el, t1, t2) => { el.style.setProperty('--tc', TD[tname(t1)]); el.style.setProperty('--tc2', TD[tname(t2 ?? t1)]); };
const fmtMult = m => m === .5 ? '½' : m === .25 ? '¼' : String(m);
const setTitle = t => { $('#title').textContent = t; document.title = t + ' · PocketDex'; };
const ftin = dm => { const inch = Math.round(dm * 3.93701); return `${Math.floor(inch / 12)}′${String(inch % 12).padStart(2, '0')}″`; };
function wtable(cols, rows, cls = '') {
  return `<table class="wt ${cls}"><thead><tr>${cols.map(c => `<th class="${c[1] || ''}">${c[0]}</th>`).join('')}</tr></thead><tbody>${rows.join('') || `<tr><td colspan="${cols.length}" class="dim">None</td></tr>`}</tbody></table>`;
}
function learnIndex() { // moveId -> game -> pid -> [entries]
  if (learnIdx) return learnIdx; learnIdx = {};
  for (const [pid, g] of Object.entries(L)) for (const [game, rows] of Object.entries(g)) for (const r of rows) (((learnIdx[r[2]] ||= {})[game] ||= {})[pid] ||= []).push(r);
  return learnIdx;
}
const chainOf = sp => { let root = P[sp]; while (root.fr && P[root.fr]) root = P[root.fr]; return root; };
const kidsOf = id => D.pokemon.filter(x => !x.form && x.fr === id);
const familyOf = sid => { const out = []; const walk = s => { out.push(s.id); kidsOf(s.id).forEach(walk); }; walk(chainOf(sid)); return out; };
const lcfirst = s => s ? s[0].toLowerCase() + s.slice(1) : s;

// ---------- Pokédex list ----------
const LSORT = [['', 'Sort: #'], ['name', 'Name A–Z'], ['type', 'Type'], ['bst', 'Base stat total ↓'], ['bstu', 'Base stat total ↑']];
const bst = p => (p.s || []).reduce((a, b) => a + b, 0);
const LSORTF = {name: (a, b) => a.n.localeCompare(b.n), type: (a, b) => a.t[0] - b.t[0] || (a.t[1] ?? -1) - (b.t[1] ?? -1) || a.sid - b.sid,
  bst: (a, b) => bst(b) - bst(a) || a.sid - b.sid, bstu: (a, b) => bst(a) - bst(b) || a.sid - b.sid};
function listView() {
  setTitle('Pokédex');
  $('#app').innerHTML = `<div class="search"><input type="search" id="q" placeholder="Search by name or number" value="${esc(state.q)}" autocomplete="off">
   <div class="row"><select id="ft"><option value="">All types</option>${D.types.map(t => `<option value="${t.id}" ${state.type == t.id ? 'selected' : ''}>${t.n}</option>`).join('')}</select>
   <select id="fg"><option value="">All gens</option>${[1, 2, 3].map(g => `<option ${state.gen == g ? 'selected' : ''} value="${g}">Gen ${ROMAN[g]}</option>`).join('')}</select>
   <select id="fs" aria-label="Sort">${LSORT.map(([k, n]) => `<option value="${k}" ${(state.lsort || '') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
   <div class="count" id="cnt"></div></div><ul class="list" id="pl"></ul>`;
  const draw = () => {
    const q = state.q.trim().toLowerCase(), qn = q.replace(/^#?0*/, '');
    const rows = D.pokemon.filter(p => (!q || p.n.toLowerCase().includes(q) || String(p.sid) === qn) && (!state.type || p.t.includes(+state.type)) && (!state.gen || P[p.sid].g == state.gen));
    const so = state.lsort || ''; if (so) rows.sort(LSORTF[so]);
    $('#cnt').textContent = `${rows.length} Pokémon`;
    $('#pl').innerHTML = rows.map(p => `<li><a href="#/p/${p.id}"><span class="num">${pad(p.sid)}</span>${sprite(p.id, 40)}<span class="nm">${esc(p.n)}${p.form ? `<small>${esc(p.form)}</small>` : ''}</span><span class="types">${p.t.map(t => `<span class="t sm" style="background:${TC[tname(t)]}">${tname(t)}</span>`).join('')}</span></a></li>`).join('') || '<li class="dim" style="padding:12px">No matches</li>';
  };
  $('#q').oninput = e => { state.q = e.target.value; draw(); };
  $('#ft').onchange = e => { state.type = e.target.value; draw(); };
  $('#fg').onchange = e => { state.gen = e.target.value; draw(); };
  $('#fs').onchange = e => { state.lsort = e.target.value; draw(); };
  draw();
}

// ---------- Pokémon page ----------
function introText(p, sp) {
  const ts = p.t.map(tname);
  let s = `<b>${esc(p.n)}</b> is a ${ts.length > 1 ? 'dual-type ' + ts.join('/') : ts[0] + '-type'} Pokémon introduced in Generation ${ROMAN[sp.g]}.`;
  if (sp.lg) s += ' It is a Legendary Pokémon.'; if (sp.my) s += ' It is a Mythical Pokémon.';
  const prev = sp.fr && P[sp.fr], kids = kidsOf(sp.id), root = chainOf(sp.id);
  if (prev) s += ` It evolves from ${plink(prev.id)} (${evtxt(sp.ev, 1)}).`;
  if (kids.length) {
    s += ` It evolves into ${kids.map(k => `${plink(k.id)} (${evtxt(k.ev, 1)})`).join(', or into ')}`;
    const gk = kids.length === 1 ? kidsOf(kids[0].id) : [];
    s += gk.length ? `, which evolves into ${gk.map(k => `${plink(k.id)} (${evtxt(k.ev, 1)})`).join(' or ')}.` : '.';
  }
  if (prev && !kids.length && root.id !== prev.id) s += ` It is the final form of ${plink(root.id)}.`;
  if (!prev && !kids.length) s += ' It is not known to evolve into or from any other Pokémon.';
  return s;
}
function infobox(p, sp) {
  const gr = sp.gr, cr = sp.cr, evt = p.evy.reduce((a, b) => a + b, 0);
  const forms = D.pokemon.filter(x => x.sid === p.sid);
  const gender = gr < 0 ? '<div class="gbar"><i style="width:100%;background:#8a8a8a"></i></div>Gender unknown'
    : `<div class="gbar"><i style="width:${100 - gr * 12.5}%;background:#3b82f6"></i><i style="width:${gr * 12.5}%;background:#f472b6"></i></div>${100 - gr * 12.5}% male, ${gr * 12.5}% female`;
  const cell = (label, html, full) => `<div class="cell${full ? ' full' : ''}"><b>${label}</b><div>${html}</div></div>`;
  return `<div class="ibox" id="ibox">
    <div class="head"><div style="flex:1"><b>${esc(p.n)}</b><br><span>${esc(sp.ge)}</span>${p.form ? `<br><span>${esc(p.form)}</span>` : ''}</div><span class="dex">#${pad(p.sid)}</span></div>
    <div class="art"><div id="bigspr">${sprite(p.id, 192, state.spr)}</div>
      <div class="seg" id="sprseg"><button data-s="e">Emerald</button><button data-s="s">Shiny</button>${p.sid <= 151 ? '<button data-s="f">FireRed/LeafGreen</button>' : ''}</div>
      ${forms.length > 1 ? `<div class="seg">${forms.map(f => `<button class="${f.id === p.id ? 'on' : ''}" onclick="location.replace('#/p/${f.id}')">${esc(f.form || 'Normal')}</button>`).join('')}</div>` : ''}</div>
    <div class="grid">
      ${cell('Type', p.t.map(t => tbadge(t)).join(' '))}
      ${cell(p.ab.length > 1 ? 'Abilities' : 'Ability', p.ab.map(alink).join('<br>') + '<div class="hint">No Hidden Abilities in Gen III</div>')}
      ${cell('Gender ratio', gender, true)}
      ${cell('Breeding', `<span class="hint">Egg Groups</span><br>${sp.eg.map(eglink).join(' and ') || '—'}<br><span class="hint">Hatch time</span><br>${sp.hc} cycles <span class="hint">(~${(sp.hc * 256).toLocaleString()} steps)</span>`)}
      ${cell('Training', `<span class="hint">Leveling rate</span><br>${esc(sp.gw)}<br><span class="hint">Base friendship</span><br>${sp.bh}<br><span class="hint">Base exp. yield</span><br>${sp.bx ?? '—'} <span class="hint">(Gen V+)</span>`)}
      ${cell('EV yield', `<b style="color:#fff">Total: ${evt}</b><div class="evchips">${p.evy.map((v, i) => `<span style="--sc:${STATC[i]}" class="${v ? 'on' : ''}"><i>${v}</i>${STATS[i]}</span>`).join('')}</div>`, true)}
      ${cell('National Pokédex', `#${pad(p.sid)} · Generation ${ROMAN[sp.g]}`, true)}
    </div></div>`;
}
function evoBox(p) {
  const root = chainOf(p.sid);
  const label = d => ['Unevolved', 'First Evolution', 'Second Evolution'][d] || 'Evolution';
  const mon = (s, d) => `<div class="stage"><div class="slabel">${label(d)}</div><a class="mon${s.id === p.sid ? ' cur' : ''}" href="#/p/${s.id}"><span class="ring">${sprite(s.id, 80)}</span>${s.id === p.sid ? `<b>${esc(s.n)}</b>` : `<span class="nm">${esc(s.n)}</span>`}<span>${s.t.map(t => `<span class="t sm" style="background:${TC[tname(t)]}">${tname(t)}</span>`).join('')}</span></a></div>`;
  const node = (s, d) => { const kids = kidsOf(s.id);
    return mon(s, d) + (kids.length ? `<div class="branch">${kids.map(k => `<div class="bcol"><div class="arrow">${evtxt(k.ev)}</div>${node(k, d + 1)}</div>`).join('')}</div>` : ''); };
  if (!kidsOf(root.id).length) return `<div class="evo" style="--tc:${TD[tname(p.t[0])]}">${mon(root, 0)}<div class="dim small" style="margin-top:6px">This Pokémon does not evolve.</div></div>`;
  return `<div class="evo">${node(root, 0)}</div>`;
}
function locationRows(p, sp, versions) {
  const enc = encByPoke[p.id] || [], byV = {};
  enc.forEach(x => (byV[x[2][0]] ||= []).push(x));
  const anyEnc = Object.keys(byV).length > 0;
  const bp = {}; (B.availability[p.sid] || []).forEach(([vs, t]) => vs.forEach(v => bp[VKEY[v]] = t));
  const fallback = v => {
    if (bp[v]) return `<span class="dim">${esc(bp[v])}</span> <span class="src">BP</span>`;
    if (sp.fr && P[sp.fr]) return `Evolve ${plink(sp.fr)}`;
    if (sp.bb) return `Breed ${kidsOf(sp.id).map(k => plink(k.id)).join(' or ')}`;
    if (p.sid <= {1:151,2:151,3:151,4:251,5:251,6:251}[v] || GEN_OF_V[v] === 3) return '<span class="dim">Trade / migrate</span>';
    return '<span class="dim">Unobtainable</span>';
  };
  const rows = []; let lastGen = 0;
  // merge consecutive versions with identical location summary
  const npcAt = v => (NPCBYPOKE[p.id] || []).filter(([, n]) => n.v.includes(v) && (n.k === 'gift' || n.p2 === p.id)).map(([lid, n]) => `${n.k === 'gift' ? 'Gift' : 'Trade'} in ${LOC[lid] ? llink(LOC[lid]) : '?'}`);
  const summ = v => { const x = [...new Set(npcAt(v))].join(', ');
    return byV[v] ? [...new Map(byV[v].map(([l]) => [l.id, l])).values()].map(llink).join(', ') + (x ? ', ' + x : '') : (x || fallback(v)); };
  const groups = [];
  versions.forEach(v => { if (v <= 151 && false) return; const s = summ(v), g = groups[groups.length - 1];
    const dex = GEN_OF_V[v] ? {1:151,2:251,3:386}[GEN_OF_V[v]] : 386;
    if (p.sid > dex) return;
    if (g && g.s === s && (GEN_OF_V[g.v[0]] || 9) === (GEN_OF_V[v] || 9)) g.v.push(v); else groups.push({v: [v], s}); });
  for (const g of groups) {
    const gen = GEN_OF_V[g.v[0]];
    if (gen && gen !== lastGen) { rows.push(`<tr class="sub"><td colspan="2">Generation ${ROMAN[gen]}</td></tr>`); lastGen = gen; }
    const det = g.v.filter(v => byV[v]).map(v => `<div class="dim small" style="margin-top:4px">${gbadge(v)} details</div>` + encTable(byV[v], false)).join('');
    rows.push(`<tr><td class="gcell">${g.v.map(gbadge).join('')}</td><td>${det ? `<details><summary>${g.s}</summary>${det}</details>` : g.s}</td></tr>`);
  }
  return {html: wtable([['Games'], ['Locations']], rows, 'nosticky'), anyEnc};
}
function encTable(list, showPoke) {
  const rows = []; let lastM = null;
  list.slice().sort((a, b) => a[2][2] - b[2][2] || (b[2][5] ?? 0) - (a[2][5] ?? 0)).forEach(([l, a, e]) => {
    if (showPoke && e[2] !== lastM) { rows.push(`<tr class="sub"><td colspan="3">${esc(E.methods[e[2]])}</td></tr>`); lastM = e[2]; }
    const lv = e[3] === e[4] ? e[3] : `${e[3]}–${e[4]}`, cond = e[6].length ? `<div class="dim small">${e[6].map(c => esc(E.conds[c])).join(', ')}</div>` : '';
    rows.push(showPoke
      ? `<tr><td><a class="lnkrow" href="#/p/${e[1]}">${sprite(e[1], 40)}<span>${esc(pname(e[1]))}<br>${P[e[1]].t.map(t => `<span class="t sm" style="background:${TC[tname(t)]}">${tname(t)}</span>`).join('')}</span></a>${cond}</td><td class="n">${lv}</td><td class="n">${e[5] == null ? '—' : e[5] + '%'}</td></tr>`
      : `<tr><td>${MAPS[l.id]?.r ? `<a href="#/l/${l.id}"><img class="rthumb" src="${MAPS[l.id].r}" alt=""></a>` : ''}${llink(l)}${a.n ? ` <span class="dim">· ${esc(a.n)}</span>` : ''}<div class="dim small">${esc(E.methods[e[2]])}</div>${cond}</td><td class="n">${lv}</td><td class="n">${e[5] == null ? '—' : e[5] + '%'}</td></tr>`);
  });
  return wtable(showPoke ? [['Pokémon'], ['Levels', 'n'], ['Rate', 'n']] : [['Location'], ['Lv', 'n'], ['Rate', 'n']], rows, 'nosticky');
}
function statsTable(p) {
  const color = v => v < 30 ? '#f34444' : v < 60 ? '#ff7f0f' : v < 90 ? '#ffdd57' : v < 120 ? '#a0e515' : v < 150 ? '#23cd5e' : '#00c2b8';
  const range = (b, i) => i === 0 ? (p.id === 292 ? [1, 1] : [2 * b + 110, 2 * b + 204]) : [Math.floor((2 * b + 5) * .9), Math.floor((2 * b + 99) * 1.1)];
  const tot = p.s.reduce((a, b) => a + b, 0);
  return `<table class="wt stats nosticky"><thead><tr><th>Stat</th><th class="n">Base</th><th></th><th class="n">Lv. 100</th></tr></thead><tbody>${p.s.map((v, i) => {
    const [lo, hi] = range(v, i);
    return `<tr><td style="color:${STATC[i]}">${STATN[i]}</td><td class="v">${v}</td><td><div class="sbar" style="width:${Math.max(2, v / 255 * 100)}%;background:${color(v)}"></div></td><td class="r">${lo}–${hi}</td></tr>`; }).join('')}
    <tr><td>Total</td><td class="v">${tot}</td><td></td><td class="r"></td></tr></tbody></table>
    <div class="dim small">Lv. 100 ranges: min = 0 IV/0 EV/hindering nature; max = 31 IV/252 EV/beneficial nature.</div>`;
}
function effBox(p) {
  const by = {}; D.types.forEach(t => (by[mult(t.id, p.t)] ||= []).push(t.id));
  const grp = (title, ms) => { const items = ms.flatMap(m => (by[m] || []).map(t => `<span class="effit">${tbadge(t, 1)}<i class="x${String(m).replace('.', '')}">${fmtMult(m)}×</i></span>`));
    return `<div class="effg"><b>${title}</b><div>${items.join('') || '<span class="dim small">None</span>'}</div></div>`; };
  return `<div class="effbox">${grp('Weak to', [4, 2])}${grp('Damaged normally by', [1])}${grp('Resistant to', [.5, .25])}${grp('Immune to', [0])}</div><div class="dim small">Under Generation III type matchups (no Fairy type; Steel resists Ghost and Dark). Abilities such as Levitate or Thick Fat are not applied.</div>`;
}
function learnSection(p, game) {
  const ls = L[p.id] || {}, rows = ls[game] || [];
  const stab = m => MV[m].c !== 'status' && p.t.includes(MV[m].t);
  const mcells = id => { const m = MV[id]; return `<td>${stab(id) ? `<span class="stab">${mlink(id)}</span>` : mlink(id)}</td><td>${tbadge(m.t, 1)}</td><td class="c">${catb(m.c)}</td><td class="n">${m.p ?? '—'}</td><td class="n">${m.a ? m.a + '%' : '—'}</td><td class="n">${m.pp}</td>`; };
  const mcols = [['Move'], ['Type'], ['Cat.', 'c'], ['Pwr.', 'n'], ['Acc.', 'n'], ['PP', 'n']];
  const by = k => rows.filter(r => r[0] === k);
  const tmLabel = x => x > 100 ? 'HM' + String(x - 100).padStart(2, '0') : 'TM' + String(x).padStart(2, '0');
  const fam = familyOf(p.sid).filter(f => f === p.sid || L[f]?.[game]);
  if (state.cmp && fam.length > 1) return learnCompare(p, game, fam, mcells, mcols, tmLabel);
  let h = '';
  h += `<h3 id="s-lv">By leveling up</h3>` + wtable([['Lv.', 'n'], ...mcols], by('L').map(r => `<tr><td class="n">${r[1] || '—'}</td>${mcells(r[2])}</tr>`));
  h += `<h3 id="s-tm">By TM/HM</h3>` + wtable([['TM', ''], ...mcols], by('M').sort((a, b) => a[1] - b[1]).map(r => `<tr><td class="n">${tmLabel(r[1])}</td>${mcells(r[2])}</tr>`));
  h += `<h3 id="s-egg">By breeding</h3>` + wtable(mcols, by('E').map(r => `<tr>${mcells(r[2])}</tr>`));
  const tutAt = (mid, v) => [...new Set((TUTORS[mid] || []).filter(([, n]) => n.v.includes(v)).map(([lid]) => LOC[lid] ? llink(LOC[lid]) : ''))].join(', ') || '<span class="dim">—</span>';
  const tv = game === 'FRLG' ? 10 : 9;
  const tcell = (mid, v) => mcells(mid).replace('</td>', `<div class="inote">Tutor: ${tutAt(mid, v)}</div></td>`);
  const tut = by('T').map(r => `<tr>${tcell(r[2], tv)}<td class="c">${gbadge(tv)}</td></tr>`);
  if (ls.XD) ls.XD.forEach(r => tut.push(`<tr>${tcell(r[2], 20)}<td class="c">${gbadge(20)}</td></tr>`));
  h += `<h3 id="s-tut">By tutoring</h3>` + wtable([...mcols, ['Game', 'c']], tut);
  // prior evolution: moves pre-evolutions learn by level-up in this game that this Pokémon can't learn at all
  const own = new Set(Object.values(ls).flat().map(r => r[2])), prior = []; const seen = new Set();
  let pr = P[p.sid].fr && P[P[p.sid].fr];
  while (pr) { (L[pr.id]?.[game] || []).filter(r => r[0] === 'L' && !own.has(r[2]) && !seen.has(r[2])).forEach(r => { seen.add(r[2]); prior.push([pr.id, r]); }); pr = pr.fr && P[pr.fr]; }
  h += `<h3 id="s-prior">By a prior Evolution</h3>` + wtable([['From'], ...mcols], prior.map(([pid, r]) => `<tr><td><a class="lnkrow" href="#/p/${pid}">${sprite(pid, 32)}<span>${esc(P[pid].n)}<br><span class="dim small">Lv. ${r[1]}</span></span></a></td>${mcells(r[2])}</tr>`));
  return h + `<div class="dim small">Bold = same-type attack bonus (STAB). Category follows Gen III rules (decided by the move's type).</div>`;
}
function learnCompare(p, game, fam, mcells, mcols, tmLabel) {
  const me = p.id, ids = fam.map(f => f === p.sid ? me : f);
  const rowsOf = (id, k) => ((id === me ? L[me] : L[id])?.[game] || []).filter(r => r[0] === k);
  const fh = ids.map(id => [`<span class="fcol${id === me ? ' cur' : ''}" title="${esc(pname(id))}">${sprite(id, 32)}<span>${esc(pname(id))}</span></span>`, 'n fc' + (id === me ? ' cur' : '')]);
  const cellsFor = (map, id) => `<td class="n fc${id === me ? ' cur' : ''}" data-s="${map[id] == null ? '' : map[id] === '✓' ? 1 : map[id] === 'Evo' ? 0 : parseInt(map[id])}">${map[id] ?? '<span class="dim">—</span>'}</td>`;
  const table = (k, label, extra) => {
    const by = {}; // move -> id -> display
    const order = [];
    ids.forEach(id => rowsOf(id, k).forEach(r => { const m = r[2]; if (!by[m]) { by[m] = {}; order.push(m); }
      if (k === 'L') { const lv = r[1] || 0; by[m][id] = by[m][id] == null ? lv : by[m][id] + ', ' + lv; } else by[m][id] = '✓'; }));
    const key = m => k === 'L' ? Math.min(...ids.map(id => by[m][id] == null ? 999 : parseInt(String(by[m][id])))) + (by[m][me] == null ? 0.5 : 0) : k === 'M' ? (rowsOf(ids.find(id => by[m][id]), 'M').find(r => r[2] === m) || [0, 999])[1] : MV[m].n;
    order.sort((a, b) => key(a) > key(b) ? 1 : key(a) < key(b) ? -1 : 0);
    const tmOf = m => { for (const id of ids) { const r = rowsOf(id, 'M').find(r => r[2] === m); if (r) return r[1]; } return 0; };
    const cols = [...(k === 'M' ? [['TM', '']] : []), ...fh, ...mcols];
    const rows = order.map(m => {
      const disp = {}; ids.forEach(id => disp[id] = by[m][id] == null ? null : (k === 'L' && by[m][id] === 0 ? 'Evo' : by[m][id]));
      return `<tr>${k === 'M' ? `<td class="n">${tmLabel(tmOf(m))}</td>` : ''}${ids.map(id => cellsFor(disp, id)).join('')}${extra ? extra(m) : mcells(m)}</tr>`; });
    return `<h3 id="${label[0]}">${label[1]}</h3><div class="cmpwrap">${wtable(cols, rows, 'nosticky cmpt')}</div>`;
  };
  const tv = game === 'FRLG' ? 10 : 9;
  const tutAt = mid => [...new Set((TUTORS[mid] || []).filter(([, n]) => n.v.includes(tv)).map(([lid]) => LOC[lid] ? llink(LOC[lid]) : ''))].join(', ');
  const tcell = mid => { const t = tutAt(mid); return t ? mcells(mid).replace('</td>', `<div class="inote">Tutor: ${t}</div></td>`) : mcells(mid); };
  return `<div class="dim small cmpnote">Comparing ${ids.map(id => id === me ? `<b>${esc(pname(id))}</b>` : `<a href="#/p/${id}">${esc(pname(id))}</a>`).join(' · ')} in ${esc(LGAME[game] || game)}. Numbers are levels; ✓ = can learn; — = can't.</div>`
    + table('L', ['s-lv', 'By leveling up']) + table('M', ['s-tm', 'By TM/HM']) + table('E', ['s-egg', 'By breeding']) + table('T', ['s-tut', 'By tutoring'], tcell)
    + `<h3 id="s-prior">By a prior Evolution</h3><p class="dim small">Shown side by side above while Compare is on.</p>`;
}
function heldItems(p) {
  const hi = p.hi || {}; const vs = Object.keys(hi).map(Number).sort((a, b) => a - b);
  if (!vs.length) return '<p class="dim">This Pokémon is not found holding items in the wild in Generation III games. <span class="small">(Gen I–II held-item data is not included.)</span></p>';
  const groups = []; vs.forEach(v => { const s = hi[v].map(([i, r]) => `${ilink(i)} <span class="dim">(${r}%)</span>`).join('<br>'); const g = groups.find(g => g.s === s); g ? g.v.push(v) : groups.push({v: [v], s}); });
  return wtable([['Games'], ['Item (chance)']], groups.map(g => `<tr><td class="gcell">${g.v.map(gbadge).join('')}</td><td>${g.s}</td></tr>`), 'nosticky');
}
function dexEntries(sp) {
  const m = {}; Object.entries(sp.fl || {}).forEach(([k, t]) => (m[t] ||= []).push(VKEY[k]));
  return wtable([['Games'], ['Entry']], Object.entries(m).map(([t, vs]) => `<tr><td class="gcell">${vs.map(gbadge).join('')}</td><td>${esc(t)}</td></tr>`), 'nosticky dexent');
}
function pokeView(id) {
  id = +id; const p = P[id]; if (!p) return notFound();
  const sp = P[p.sid]; setTitle(`${pname(id)}`);
  const loc = locationRows(p, sp, MAIN_V), side = locationRows(p, sp, SIDE_V);
  const ev = (B.availability[p.sid] || []).filter(([, t]) => /event/i.test(t));
  const games = Object.keys(L[id] || {}).filter(g => g !== 'XD'); if (!games.includes(state.lgame)) state.lgame = games[0];
  const toc = [['s-stats', 'Stats', [['s-base', 'Base stats']]], ['s-eff', 'Type effectiveness'], ['s-evo', 'Evolution'], ['s-loc', 'Game locations', [['s-side', 'In side games'], ['s-ev', 'In events']]], ['s-held', 'Held items'],
    ['s-learn', 'Learnset', [['s-lv', 'By leveling up'], ['s-tm', 'By TM/HM'], ['s-egg', 'By breeding'], ['s-tut', 'By tutoring'], ['s-prior', 'By a prior Evolution']]], ['s-dex', 'Pokédex entries']];
  const fam = familyOf(p.sid);
  $('#app').innerHTML = `${infobox(p, sp)}
   <p class="intro">${introText(p, sp)}</p>
   <details class="toc" open><summary><b>Contents</b></summary><ol>${toc.map(([a, t, sub]) => `<li><a data-jump="${a}">${t}</a>${sub ? `<ol>${sub.map(([a2, t2]) => `<li><a data-jump="${a2}">${t2}</a></li>`).join('')}</ol>` : ''}</li>`).join('')}</ol></details>
   <h2 id="s-stats">Stats</h2><h3 id="s-base">Base stats</h3>${statsTable(p)}
   <h2 id="s-eff">Type effectiveness</h2>${effBox(p)}
   <h2 id="s-evo">Evolution</h2>${evoBox(p)}
   <h2 id="s-loc">Game locations</h2>${loc.html}
   <h3 id="s-side">In side games</h3>${side.html}
   <h3 id="s-ev">In events</h3>${ev.length ? wtable([['Games'], ['Event']], ev.map(([vs, t]) => `<tr><td class="gcell">${vs.map(v => gbadge(VKEY[v])).join('')}</td><td>${esc(t)}</td></tr>`), 'nosticky') + '<div class="dim small">Source: Bulbapedia.</div>' : '<p class="dim">No Generation I–III event data for this Pokémon.</p>'}
   <h2 id="s-held">Held items</h2>${heldItems(p)}
   <h2 id="s-learn" class="lhead">Learnset <label class="cmp${fam.length > 1 ? '' : ' off'}" title="${fam.length > 1 ? 'Show the rest of the evolution family side by side' : 'This Pokémon has no evolution family'}"><input type="checkbox" id="cmp" ${fam.length > 1 && state.cmp ? 'checked' : ''} ${fam.length > 1 ? '' : 'disabled'}><span>Compare</span></label></h2>
   <div class="seg" id="lg">${games.map(g => `<button data-g="${g}" class="${g === state.lgame ? 'on' : ''}">${LGAME[g] || g}</button>`).join('')}</div><div id="lt"></div>
   <h2 id="s-dex">Pokédex entries</h2>${dexEntries(sp)}${sp.fd ? `<p class="note">${esc(sp.fd)}</p>` : ''}
   <div class="foot">Data: PokéAPI · Gen III ability text &amp; event data: Bulbapedia (CC BY-NC-SA)</div>`;
  const ib = $('#ibox'); tint(ib, p.t[0], p.t[1]); tint($('#app'), p.t[0], p.t[1]);
  const showSpr = s => { state.spr = s; $('#bigspr').innerHTML = sprite(id, 192, s); $$('#sprseg button').forEach(b => b.classList.toggle('on', b.dataset.s === s)); };
  $('#sprseg').onclick = e => e.target.dataset.s && showSpr(e.target.dataset.s); showSpr(state.spr === 'f' && p.sid > 151 ? 'e' : state.spr);
  const showL = g => { state.lgame = g; $('#lt').innerHTML = learnSection(p, g); $$('#lg button').forEach(b => b.classList.toggle('on', b.dataset.g === g)); };
  $('#lg').onclick = e => e.target.dataset.g && showL(e.target.dataset.g); if (games.length) showL(state.lgame);
  $('#cmp').onchange = e => { state.cmp = e.target.checked; try { sessionStorage.setItem('pdx-cmp', state.cmp ? '1' : ''); } catch {} if (games.length) showL(state.lgame); };
}

// ---------- moves ----------
function movesView() { maView('moves'); }
function abilitiesView() { maView('abilities'); }
function maView(which) {
  state.ma = which === 'abilities' ? 'abilities' : 'moves';
  try { sessionStorage.setItem('pdx-ma', state.ma); } catch {}
  const tab = document.querySelector('#tabs a[data-tab="ma"]');
  if (tab) tab.setAttribute('href', '#/' + state.ma);
  const isMv = state.ma === 'moves';
  setTitle(isMv ? 'Moves' : 'Abilities');
  $('#app').innerHTML = `<div class="search with-seg"><div class="seg" role="tablist" aria-label="Moves or Abilities">
    <button type="button" role="tab" data-ma="moves" class="${isMv ? 'on' : ''}" aria-selected="${isMv}">Moves</button>
    <button type="button" role="tab" data-ma="abilities" class="${isMv ? '' : 'on'}" aria-selected="${!isMv}">Abilities</button></div>
    <input type="search" id="q" placeholder="${isMv ? 'Search moves' : 'Search abilities'}" value="${esc(state.mq)}" autocomplete="off">
    ${isMv ? `<div class="row"><select id="ft"><option value="">All types</option>${D.types.map(t => `<option value="${t.id}" ${state.mtype == t.id ? 'selected' : ''}>${t.n}</option>`).join('')}</select>
    <select id="fc"><option value="">All categories</option>${['physical', 'special', 'status'].map(c => `<option ${state.mcat === c ? 'selected' : ''} value="${c}">${c[0].toUpperCase() + c.slice(1)}</option>`).join('')}</select></div>` : ''}
    <div class="count" id="cnt"></div></div><div id="ml"></div>`;
  const draw = () => {
    const q = state.mq.toLowerCase();
    if (isMv) {
      const r = D.moves.filter(m => (!q || m.n.toLowerCase().includes(q)) && (!state.mtype || m.t == state.mtype) && (!state.mcat || m.c === state.mcat)).sort((a, b) => a.n.localeCompare(b.n));
      $('#cnt').textContent = `${r.length} moves`;
      $('#ml').innerHTML = wtable([['Move'], ['Type'], ['Cat.', 'c'], ['Pwr.', 'n'], ['Acc.', 'n'], ['PP', 'n']], r.map(m => `<tr><td>${mlink(m.id)}</td><td>${tbadge(m.t, 1)}</td><td class="c">${catb(m.c)}</td><td class="n">${m.p ?? '—'}</td><td class="n">${m.a ? m.a + '%' : '—'}</td><td class="n">${m.pp}</td></tr>`), 'under-search');
    } else {
      const r = [...D.abilities].filter(a => !q || a.n.toLowerCase().includes(q) || (a.f || '').toLowerCase().includes(q)).sort((a, b) => a.n.localeCompare(b.n));
      $('#cnt').textContent = `${r.length} abilities`;
      $('#ml').innerHTML = wtable([['Ability'], ['Description (Emerald)']], r.map(a => `<tr><td style="white-space:nowrap">${alink(a.id)}</td><td>${esc(a.f)}</td></tr>`), 'under-search');
    }
    syncSearchH();
  };
  $('#q').oninput = e => { state.mq = e.target.value; draw(); };
  if (isMv) { $('#ft').onchange = e => { state.mtype = e.target.value; draw(); }; $('#fc').onchange = e => { state.mcat = e.target.value; draw(); }; }
  $$('.seg [data-ma]').forEach(b => b.onclick = () => { if (b.dataset.ma !== state.ma) location.hash = '#/' + b.dataset.ma; });
  draw();
}
function moveView(id) {
  const m = MV[id]; if (!m) return notFound(); setTitle(m.n);
  const idx = learnIndex()[id] || {}, games = ['E', 'FRLG'].filter(g => idx[g]); if (!games.includes(state.lgame)) state.lgame = games[0] || 'E';
  const cell = (l, h, full) => `<div class="cell${full ? ' full' : ''}"><b>${l}</b><div>${h}</div></div>`;
  $('#app').innerHTML = `<div class="ibox" id="ibox"><div class="head"><div style="flex:1"><b>${esc(m.n)}</b><br><span>Generation ${ROMAN[m.g]} move</span></div></div>
   <div class="grid" style="padding-top:8px">${cell('Type', tbadge(m.t))}${cell('Category', catb(m.c) + (m.c !== m.modern && m.c !== 'status' ? `<div class="hint">${m.modern} from Gen IV</div>` : ''))}
   ${cell('Power', `${m.p ?? '—'}${m.id === 237 ? ' <span class="hint">(varies 30–70)</span>' : ''}`)}${cell('Accuracy', m.a ? m.a + '%' : '—')}${cell('PP', `${m.pp} <span class="hint">(max ${Math.floor(m.pp * 1.6)})</span>`)}${cell('Priority', m.pr > 0 ? '+' + m.pr : m.pr)}
   ${cell('Description (Emerald)', esc(m.f) || '—', true)}</div></div>
   <h2>Effect</h2><p>${esc(m.e)}</p><div class="dim small">Effect wording from PokéAPI (modern); stats shown are Gen III values.</div>
   ${moveWhere(+id)}
   <h2>Learnset</h2><div class="seg" id="lg">${games.map(g => `<button data-g="${g}">${LGAME[g]}</button>`).join('')}</div><div id="lt"></div>`;
  tint($('#ibox'), m.t); tint($('#app'), m.t);
  const show = g => { state.lgame = g; $$('#lg button').forEach(b => b.classList.toggle('on', b.dataset.g === g));
    const byK = {L: [], M: [], E: [], T: []}; Object.entries(idx[g] || {}).forEach(([pid, rs]) => rs.forEach(r => byK[r[0]].push([+pid, r])));
    const prow = (pid, extra) => `<tr><td class="n dim">${pad(P[pid].sid)}</td><td><a class="lnkrow" href="#/p/${pid}">${sprite(pid, 40)}<span>${esc(pname(pid))}</span></a></td><td>${P[pid].t.map(t => tbadge(t, 1)).join('<br>')}</td>${extra}</tr>`;
    const sec = (t, k, ex, exh) => `<h3>${t}</h3>` + wtable([['#', 'n'], ['Pokémon'], ['Type'], ...(exh ? [[exh, 'n']] : [])], byK[k].sort((a, b) => P[a[0]].sid - P[b[0]].sid || a[0] - b[0]).map(([pid, r]) => prow(pid, ex ? `<td class="n">${ex(r)}</td>` : '')));
    $('#lt').innerHTML = sec('By leveling up', 'L', r => r[1] || '—', 'Lv.') + sec('By TM/HM', 'M', r => r[1] > 100 ? 'HM' + String(r[1] - 100).padStart(2, '0') : 'TM' + String(r[1]).padStart(2, '0'), 'TM') + sec('By breeding', 'E') + sec('By tutoring', 'T'); };
  $('#lg').onclick = e => e.target.dataset.g && show(e.target.dataset.g); show(state.lgame);
}
function moveWhere(id) {
  const tut = TUTORS[id] || [];
  const tmKeys = Object.keys(ITEMLOC).filter(k => k.startsWith('m' + id + ':')).concat(Object.keys(SHOPITEM).filter(k => k.startsWith('m' + id + ':')));
  const tmRows = [...new Set(tmKeys)].flatMap(k => [...(ITEMLOC[k] || []).map(([lid, vs, how, note]) => [lid, vs, howchip(how) + (note ? ` <span class="inote">${esc(note)}</span>` : '')]),
    ...(SHOPITEM[k] || []).map(([lid, sh, r]) => [lid, sh.v, howchip(sh.k === 'prize' ? 'Prize' : 'Shop') + ` <span class="inote">${esc(sh.n)} · ${price(r)}</span>`])]);
  let h = '';
  if (tut.length) h += `<h2 id="tutors">Move Tutors</h2>` + wtable([['Location'], ['Games', 'gcell']], tut.map(([lid, n]) => `<tr><td><div class="iname">${LOC[lid] ? llink(LOC[lid]) : '?'}</div>${n.d ? `<div class="inote">${esc(n.d)}</div>` : ''}</td><td class="gcell">${n.v.map(gbadge).join('')}</td></tr>`), 'nosticky');
  if (tmRows.length) h += `<h2 id="tmloc">Where to get the TM/HM</h2>` + wtable([['Location'], ['Games', 'gcell']], tmRows.map(([lid, vs, d]) => `<tr><td><div class="iname">${LOC[lid] ? llink(LOC[lid]) : '?'}</div><div>${d}</div></td><td class="gcell">${vs.map(gbadge).join('')}</td></tr>`), 'nosticky');
  return h;
}
const price = r => r[1] == null ? '—' : r[2] === '₽' ? '₽' + r[1].toLocaleString('en-US') : r[2] === 'C' ? r[1].toLocaleString('en-US') + ' Coins' : r[2] === 'BP' ? r[1] + ' BP' : r[1].toLocaleString('en-US') + ' ' + r[2];
// ---------- abilities ----------
function abilityView(id) {
  const a = AB[id]; if (!a) return notFound(); setTitle(a.n);
  const ps = D.pokemon.filter(p => p.ab.includes(+id));
  $('#app').innerHTML = `<div class="ibox" id="ibox"><div class="head"><div style="flex:1"><b>${esc(a.n)}</b><br><span>Ability · Generation III</span></div></div>
   <div class="grid" style="padding-top:8px"><div class="cell full"><b>Description (Emerald)</b><div>${esc(a.f)}</div></div></div></div>
   <h2>Effect</h2><h3>Generation III</h3><pre class="eff-txt">${esc(B.abilityGen3[id] || '—')}</pre><div class="dim small">Source: Bulbapedia (Gen III-relevant sections).</div>
   <details class="card"><summary class="muted">Modern effect (PokéAPI)</summary><p>${esc(a.e)}</p></details>
   <h2>Pokémon with ${esc(a.n)}</h2>${wtable([['#', 'n'], ['Pokémon'], ['Type'], ['Abilities']], ps.map(p => `<tr><td class="n dim">${pad(p.sid)}</td><td><a class="lnkrow" href="#/p/${p.id}">${sprite(p.id, 40)}<span>${esc(pname(p.id))}</span></a></td><td>${p.t.map(t => tbadge(t, 1)).join('<br>')}</td><td class="small">${p.ab.map(x => x == id ? `<b>${esc(AB[x].n)}</b>` : alink(x)).join('<br>')}</td></tr>`))}`;
  $('#ibox').style.setProperty('--tc', '#4a5568'); $('#ibox').style.setProperty('--tc2', '#2d3748');
}
// ---------- types ----------
const NATSTAT = {Atk:'Attack', Def:'Defense', SpA:'Sp. Atk', SpD:'Sp. Def', Spe:'Speed'};
const NATAXIS = ['Atk', 'Def', 'SpA', 'SpD', 'Spe'];
const FLAVC = {Spicy:'#c4502a', Dry:'#4a6fb5', Sweet:'#c56a8e', Bitter:'#3e8a4a', Sour:'#c4a02a'};
const flavchip = f => f ? `<span class="flav" style="--fc:${FLAVC[f]||'#666'}">${esc(f)}</span>` : '—';
function typesView() {
  setTitle('Types');
  const nat = D.natures || [];
  const by = {}; nat.forEach(n => { by[n.up + '-' + n.down] = n; });
  const grid = `<div class="ngridwrap"><table class="ngrid nosort"><thead><tr><th><span class="dim small">+ / −</span></th>${NATAXIS.map(s => `<th>−${s}</th>`).join('')}</tr></thead><tbody>${
    NATAXIS.map(up => `<tr><th>+${up}</th>${NATAXIS.map(down => {
      const n = by[up + '-' + down]; const neu = n?.neu;
      return `<td class="${neu ? 'neu' : ''}">${n ? `<a href="#/types" data-jump="nat-${n.n.toLowerCase()}">${esc(n.n)}</a>` : ''}</td>`;
    }).join('')}</tr>`).join('')}</tbody></table></div>`;
  const rows = nat.map(n => `<tr id="nat-${n.n.toLowerCase()}"><td>${esc(n.n)}${n.neu ? ' <span class="nneut">Neutral</span>' : ''}</td><td data-s="${n.neu ? '' : n.up}">${n.neu ? '—' : `<span class="nup">+${NATSTAT[n.up]}</span>`}</td><td data-s="${n.neu ? '' : n.down}">${n.neu ? '—' : `<span class="ndn">−${NATSTAT[n.down]}</span>`}</td><td data-s="${n.like || ''}">${n.neu ? '—' : flavchip(n.like)}</td><td data-s="${n.hate || ''}">${n.neu ? '—' : flavchip(n.hate)}</td></tr>`);
  $('#app').innerHTML = `<p class="dim small">Generation III type chart. Rows: attacking type · Columns: defending type.</p><div class="chart"><table><thead><tr><th></th>${D.types.map(t => `<th style="background:${TD[t.n]}">${t.n.slice(0, 3)}</th>`).join('')}</tr></thead><tbody>${D.types.map((a, i) => `<tr><th style="background:${TD[a.n]}"><a style="color:#fff" href="#/t/${a.id}">${a.n.slice(0, 3)}</a></th>${D.chart[i].map(v => `<td class="e${v}">${['0', '½', '', '2', '4'][v]}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
  <h2>Types</h2><div style="display:flex;flex-wrap:wrap;gap:4px">${D.types.map(t => tbadge(t.id)).join('')}</div>
  <h2 id="natures">Natures</h2>
  <p class="dim small">A Nature raises one stat by 10% and lowers another by 10%. The five Neutral natures raise and lower the same stat, so they have no effect. Liked and disliked flavors matter for Pokéblocks and contests in Generation III.</p>
  ${grid}
  ${wtable([['Nature'], ['Raises +10%'], ['Lowers −10%'], ['Likes'], ['Dislikes']], rows, 'natab')}`;
}
function typeView(id) {
  const t = TY[id]; if (!t || !+id) return notFound(); setTitle(t.n + ' (type)'); const i = tIdx(id);
  const off = m => D.types.filter((d, j) => D.chart[i][j] === m).map(d => tbadge(d.id, 1)).join('') || '<span class="dim">None</span>';
  const dfn = m => D.types.filter((a, j) => D.chart[j][i] === m).map(a => tbadge(a.id, 1)).join('') || '<span class="dim">None</span>';
  const ps = D.pokemon.filter(p => p.t.includes(+id)), ms = D.moves.filter(m => m.t == id).sort((a, b) => a.n.localeCompare(b.n));
  $('#app').innerHTML = `<div class="ibox" id="ibox"><div class="head"><div style="flex:1"><b>${esc(t.n)}</b><br><span>${['normal','fighting','flying','poison','ground','rock','bug','ghost','steel'].includes(t.n.toLowerCase()) ? 'Physical' : 'Special'} type in Generation III</span></div></div>
   <div class="grid" style="padding-top:8px"><div class="cell"><b>Super effective against</b><div>${off(4)}</div></div><div class="cell"><b>Not very effective against</b><div>${off(1)}</div></div>
   <div class="cell"><b>Weak to</b><div>${dfn(4)}</div></div><div class="cell"><b>Resists</b><div>${dfn(1)}</div></div><div class="cell"><b>No effect against</b><div>${off(0)}</div></div><div class="cell"><b>Immune to</b><div>${dfn(0)}</div></div></div></div>
   <h2>Pokémon (${ps.length})</h2>${wtable([['#', 'n'], ['Pokémon'], ['Type']], ps.map(p => `<tr><td class="n dim">${pad(p.sid)}</td><td><a class="lnkrow" href="#/p/${p.id}">${sprite(p.id, 40)}<span>${esc(pname(p.id))}</span></a></td><td>${p.t.map(x => tbadge(x, 1)).join(' ')}</td></tr>`))}
   <h2>Moves (${ms.length})</h2>${wtable([['Move'], ['Cat.', 'c'], ['Pwr.', 'n'], ['Acc.', 'n'], ['PP', 'n']], ms.map(m => `<tr><td>${mlink(m.id)}</td><td class="c">${catb(m.c)}</td><td class="n">${m.p ?? '—'}</td><td class="n">${m.a ? m.a + '%' : '—'}</td><td class="n">${m.pp}</td></tr>`))}`;
  tint($('#ibox'), +id); tint($('#app'), +id);
}
// ---------- locations ----------
const TOWN_RX = /(Town|City|Village|Plateau|Port|Stand|Battle Frontier)$/;
const placeKinds = l => { const k = new Set(), id = l.id;
  if (PL.gyms[id] || PL.league[id]) k.add('gym');
  if (PL.shops[id]) k.add('shop');
  if (PL.npcs[id]) k.add('npc');
  if (TOWN_RX.test(l.n) || k.has('gym') || (/Island$/.test(l.n) && (PL.shops[id] || PL.npcs[id]))) k.add('town');
  return k; };
const locVersions = l => { const s = new Set(l.a.flatMap(a => a.e.map(e => e[0])));
  (LI[l.id] || []).forEach(r => r[1].forEach(v => s.add(v)));
  (PL.shops[l.id] || []).forEach(x => x.v.forEach(v => s.add(v)));
  (PL.npcs[l.id] || []).forEach(x => x.v.forEach(v => s.add(v)));
  (PL.gyms[l.id] || []).forEach(g => g.b.forEach(b => b.v.forEach(v => s.add(v))));
  (PL.league[l.id] || []).forEach(g => g.b.forEach(b => b.v.forEach(v => s.add(v))));
  return [...s].filter(v => GV[v]).sort((a, b) => a - b); };
const PFILT = [['', 'All'], ['town', 'Towns'], ['gym', 'Gyms'], ['shop', 'Shops'], ['npc', 'NPCs']];
function locationsView() {
  setTitle('Locations');
  $('#app').innerHTML = `<div class="search"><div class="seg" id="rg" style="margin:0">${Object.entries(REG).map(([k, [n]]) => `<button data-r="${k}">${n}</button>`).join('')}</div>
   <div class="seg" id="pf" style="margin:6px 0 0">${PFILT.map(([k, n]) => `<button data-f="${k}">${n}</button>`).join('')}</div><div class="count" id="cnt"></div></div><div id="rmap"></div><ul class="list" id="ll"></ul>`;
  const draw = () => { const f = state.pfilt || ''; drawRegionMap(f);
    const ls = E.locations.filter(l => l.r == state.lreg && !/^Roaming|Pokecenter$/.test(l.n) && (!f || placeKinds(l).has(f)));
    $('#cnt').textContent = `${ls.length} ${f ? PFILT.find(x => x[0] === f)[1].toLowerCase() : 'places'}`;
    $('#ll').innerHTML = ls.map(l => { const k = placeKinds(l), vs = locVersions(l);
      const tags = [k.has('gym') ? '<span class="ptag gym">Gym</span>' : '', k.has('shop') ? '<span class="ptag shop">Shop</span>' : '', k.has('npc') ? '<span class="ptag npc">NPC</span>' : ''].join('');
      return `<li><a href="#/l/${l.id}"><span class="nm">${esc(l.n)}${tags ? `<span class="ptags">${tags}</span>` : ''}</span><span style="text-align:right">${vs.map(gbadge).join('')}</span></a></li>`; }).join('');
    $$('#rg button').forEach(b => b.classList.toggle('on', b.dataset.r === state.lreg)); $$('#pf button').forEach(b => b.classList.toggle('on', b.dataset.f === f)); };
  $('#rg').onclick = e => { if (e.target.dataset.r) { state.lreg = e.target.dataset.r; draw(); } };
  $('#pf').onclick = e => { if (e.target.dataset.f !== undefined) { state.pfilt = e.target.dataset.f; draw(); } }; draw();
}
function drawRegionMap(f) {
  const el = $('#rmap'); const ms = RMAPS.filter(m => m.r == state.lreg);
  if (!ms.length) { el.innerHTML = ''; return; }
  const m = ms.find(x => x.key === state.rmk) || ms[0], z = state.rmz || 1;
  // group locations sharing identical rectangles (e.g. a city and a building inside it)
  const groups = {}; m.hs.forEach(([lid, rs]) => { if (!LOC[lid]) return; const k = JSON.stringify(rs); (groups[k] ||= {rs, ids: []}).ids.push(lid); });
  const area = g => g.rs.reduce((a, r) => a + r[2] * r[3], 0);
  const gl = Object.values(groups).sort((a, b) => area(b) - area(a));
  const hs = gl.map(g => { g.ids.sort((a, b) => (TOWN_RX.test(LOC[b].n) - TOWN_RX.test(LOC[a].n)) || LOC[a].n.length - LOC[b].n.length);
    const on = !f || g.ids.some(id => placeKinds(LOC[id]).has(f)); const label = g.ids.map(id => LOC[id].n).join(' / ');
    return g.rs.map(r => `<a class="hs${on ? '' : ' dim'}" data-l="${g.ids.join(',')}" href="#/l/${g.ids[0]}" aria-label="${esc(label)}" title="${esc(label)}" style="left:${r[0]}%;top:${r[1]}%;width:${r[2]}%;height:${r[3]}%"></a>`).join(''); }).join('');
  el.innerHTML = `<div class="rmap">${ms.length > 1 ? `<div class="rmtabs">${ms.map(x => `<button data-k="${x.key}" class="${x === m ? 'on' : ''}">${esc(x.title)}</button>`).join('')}</div>` : ''}
    <div class="rmscroll"><div class="rmwrap" style="width:${100 * z}%;aspect-ratio:${m.w}/${m.h}"><img src="${m.img}" alt="${esc(m.title)} map">${hs}</div></div>
    <div class="rmbar"><span>Tap a place to open it${f ? ' · dimmed = not in filter' : ''}</span><button data-z="-1" aria-label="Zoom out">−</button><button data-z="1" aria-label="Zoom in">+</button></div></div>`;
  el.onclick = e => {
    const t = e.target.closest('[data-k]'); if (t) { state.rmk = t.dataset.k; drawRegionMap(f); return; }
    const zb = e.target.closest('[data-z]'); if (zb) { const zs = [1, 1.5, 2, 3]; state.rmz = zs[Math.max(0, Math.min(zs.length - 1, zs.indexOf(state.rmz || 1) + +zb.dataset.z))]; drawRegionMap(f); return; }
    const p = e.target.closest('.rmpop a'); if (p) return;
    const h = e.target.closest('.hs'); el.querySelector('.rmpop')?.remove(); el.querySelectorAll('.hs.hl').forEach(x => x.classList.remove('hl'));
    if (!h) return;
    // every hotspot under the finger (overlapping town + building/route) -> chooser if more than one place
    const ids = [...new Set(document.elementsFromPoint(e.clientX, e.clientY).filter(x => x.classList?.contains('hs')).flatMap(x => x.dataset.l.split(',')))]
      .sort((a, b) => (TOWN_RX.test(LOC[b].n) - TOWN_RX.test(LOC[a].n)));
    if (ids.length === 1 && ids[0] !== h.dataset.l.split(',')[0]) { e.preventDefault(); location.hash = '#/l/' + ids[0]; return; }
    if (ids.length > 1) { e.preventDefault(); h.classList.add('hl');
      const pop = document.createElement('div'); pop.className = 'rmpop'; pop.style.left = h.style.left; pop.style.top = `calc(${h.style.top} + ${h.style.height})`;
      pop.innerHTML = ids.map(id => `<a href="#/l/${id}">${esc(LOC[id].n)}</a>`).join(''); h.parentNode.appendChild(pop); }
  };
}
const monRow = m => `<tr><td><a class="lnkrow" href="#/p/${m[0]}">${sprite(m[0], 40)}<span>${esc(pname(m[0]))}${m[3] || m[4] ? `<br><span class="dim small">${[m[4] && AB[m[4]] ? AB[m[4]].n : '', m[3] ? '@ ' + ikName(m[3]) : ''].filter(Boolean).join(' · ')}</span>` : ''}</span></a></td><td class="n">${m[1] ?? '—'}</td><td class="small mvs">${m[2].map(mlink).join('<br>') || '—'}</td></tr>`;
const battleBlock = (b, title) => `<div class="battle"><div class="bhead"><b>${esc(title)}</b>${b.lbl ? ` <span class="how" style="background:#5a4a8a">${esc(b.lbl)}</span>` : ''}${b.prize ? ` <span class="dim small">Prize ${esc(b.prize.startsWith('₽') ? b.prize : '₽' + b.prize)}</span>` : ''}</div>
  ${wtable([['Pokémon'], ['Lv.', 'n'], ['Moves']], b.mons.map(monRow), 'nosticky team')}</div>`;
const shopCell = k => k.startsWith('p') && /^p\d+:/.test(k) ? `<a class="lnkrow" href="#/p/${k.slice(1).split(':')[0]}">${sprite(+k.slice(1).split(':')[0], 32)}<span>${esc(pname(+k.slice(1).split(':')[0]))}${k.split(':')[1] ? ` <span class="dim small">Lv. ${k.split(':')[1]}</span>` : ''}</span></a>`
  : k.startsWith('n:') && !ITEMLOC[k] && (SHOPITEM[k] || []).length < 2 ? esc(k.slice(2)) : iklink(k);
const NPCK = {tutor: ['Move Tutor', '#2a6fb0'], trade: ['Trade', '#b0782a'], gift: ['Gift Pokémon', '#3f8f4a'], service: ['Service', '#7a5cc2']};
function npcRow(n) {
  const chip = `<span class="how" style="background:${NPCK[n.k][1]}">${n.k === 'service' ? esc(n.t) : NPCK[n.k][0]}</span>`;
  let main = '';
  if (n.k === 'tutor') main = `Teaches ${mlink(n.m)}`;
  else if (n.k === 'trade') main = `Give <a href="#/p/${n.p}">${esc(pname(n.p))}</a> → get <a class="lnkrow inl" href="#/p/${n.p2}">${sprite(n.p2, 32)}<span>${esc(pname(n.p2))}</span></a>`;
  else if (n.k === 'gift') main = `<a class="lnkrow inl" href="#/p/${n.p}">${sprite(n.p, 32)}<span>${esc(pname(n.p))}</span></a>`;
  return `<tr><td><div class="iname">${chip} ${main}</div>${n.d ? `<div class="inote">${esc(n.d)}</div>` : ''}</td><td class="gcell">${n.v.filter(v => GV[v]).map(gbadge).join('')}</td></tr>`;
}
function locationView(id) {
  const l = LOC[id]; if (!l) return notFound(); setTitle(l.n);
  const vs = locVersions(l);
  let cur = vs.includes(+state.lver) ? +state.lver : vs[vs.length - 1];
  const [rn, rc] = REG[l.r] || ['', '#4a5568']; const mp = MAPS[l.id];
  const gyms = PL.gyms[l.id] || [], league = PL.league[l.id] || [], shops = PL.shops[l.id] || [], npcs = PL.npcs[l.id] || [], poi = PL.poi[l.id] || [];
  const secs = [gyms.length && ['s-gym', 'Gym'], league.length && ['s-league', 'Pokémon League'], shops.length && ['s-shops', 'Shops'], npcs.length && ['s-npcs', 'NPCs & services'], ['items', 'Items'], ['s-wild', 'Pokémon'], poi.length && ['s-poi', 'About']].filter(Boolean);
  $('#app').innerHTML = `<div class="ibox" id="ibox"><div class="head"><div style="flex:1"><b>${esc(l.n)}</b><br><span>${esc(rn)}</span></div></div>
   ${mp?.m ? `${mp.a ? `<div class="seg mtog" id="mtog"><button data-m="a" class="on">Item map</button><button data-m="m">Plain map</button></div>` : ''}<figure class="lmap" id="lmap" data-full="${mp.a || mp.m}"><img src="${mp.a || mp.m}" alt="Map of ${esc(l.n)}"><figcaption>${esc(mp.a ? mp.ac : mp.mc || '')} · tap to enlarge</figcaption></figure>` : '<div class="nomap dim small">No map available for this location.</div>'}
   <div class="grid"><div class="cell${mp?.r ? '' : ' full'}"><b>Games</b><div>${vs.map(gbadge).join('')}</div></div>
   ${mp?.r ? `<div class="cell"><b>${esc(rn)} map</b><div style="padding:4px"><img class="rmap" data-full="${mp.r}" src="${mp.r}" alt="Location in ${esc(rn)}"></div></div>` : ''}</div>
   ${mp?.src ? `<div class="credit">Maps: Bulbapedia / Bulbagarden Archives (<a href="https://bulbapedia.bulbagarden.net/wiki/${encodeURIComponent(mp.src.replace(/ /g, '_'))}">${esc(mp.src)}</a>)</div>` : ''}</div>
   <div class="seg vsticky" id="vg">${vs.map(v => `<button data-v="${v}">${esc(vname(v))}</button>`).join('')}</div>
   ${secs.length > 2 ? `<div class="jumps">${secs.map(([a, t]) => `<a data-jump="${a}">${t}</a>`).join('')}</div>` : ''}
   <div id="lgym"></div><div id="lshop"></div><div id="lnpc"></div>
   <h2 id="items">Items</h2><div id="li"></div><h2 id="s-wild">Pokémon</h2><div id="lt"></div>
   ${poi.length ? `<h2 id="s-poi">About</h2>${poi.map(([h, t]) => `<h3>${esc(h)}</h3><p class="poi">${esc(t)}</p>`).join('')}<div class="credit">Text abridged from Bulbapedia (<a href="https://bulbapedia.bulbagarden.net/wiki/${encodeURIComponent((mp?.src || l.n).replace(/ /g, '_'))}">${esc(mp?.src || l.n)}</a>), CC BY-NC-SA; Generation I–III passages only.</div>` : ''}`;
  if (mp?.a) $('#mtog').onclick = e => { const k = e.target.dataset.m; if (!k) return; $$('#mtog button').forEach(b => b.classList.toggle('on', b === e.target));
    const f = $('#lmap'); f.dataset.full = mp[k]; f.querySelector('img').src = mp[k]; f.querySelector('figcaption').textContent = (k === 'a' ? mp.ac : mp.mc) + ' · tap to enlarge'; };
  $('#ibox').style.setProperty('--tc', rc); $('#ibox').style.setProperty('--tc2', rc); $('#app').style.setProperty('--tc', rc);
  const items = LI[l.id] || [];
  const bpCredit = what => `<div class="credit">${what}: Bulbapedia, CC BY-NC-SA</div>`;
  const draw = () => { state.lver = cur; $$('#vg button').forEach(b => b.classList.toggle('on', +b.dataset.v === cur));
    // gyms + league
    let g = '';
    gyms.forEach(gy => { const bs = gy.b.filter(b => b.v.includes(cur)); const tms = gy.tm.filter(t => t[1].includes(cur));
      if (!bs.length && !tms.length) return;
      g += `<h2 id="s-gym">${esc(gy.g)}</h2><div class="gymcard"><div class="grid">
        <div class="cell"><b>Leader</b><div>${esc(gy.leader)}</div></div><div class="cell"><b>Type</b><div>${TY[Object.keys(TY).find(k => TY[k].n === gy.type)] ? tbadge(+Object.keys(TY).find(k => TY[k].n === gy.type)) : esc(gy.type)}</div></div>
        <div class="cell"><b>Badge</b><div>${esc(gy.badge)}</div></div><div class="cell"><b>Reward</b><div>${tms.map(t => iklink(t[0])).join(', ') || '—'}</div></div>
        ${gy.eff ? `<div class="cell full"><b>Badge effect</b><div class="small">${esc(gy.eff)}</div></div>` : ''}</div></div>
        ${bs.map(b => battleBlock(b, b.who || gy.leader)).join('')}`; });
    const lg = league.filter(x => x.b.some(b => b.v.includes(cur)));
    if (lg.length) g += `<h2 id="s-league">Pokémon League</h2>` + lg.map(x => x.b.filter(b => b.v.includes(cur)).map(b => battleBlock(b, `${x.who} · ${x.cls}`)).join('')).join('');
    if (g) g += bpCredit('Gym and League teams');
    $('#lgym').innerHTML = g;
    const sh = shops.filter(x => x.v.includes(cur));
    $('#lshop').innerHTML = shops.length ? `<h2 id="s-shops">Shops</h2>` + (sh.length ? sh.map(x => `<h3>${esc(x.n)} <span class="how" style="background:${{mart: '#2a6fb0', dept: '#3f8f4a', prize: '#b0782a', special: '#7a5cc2'}[x.k]}">${{mart: 'Poké Mart', dept: 'Dept. Store', prize: 'Prizes', special: 'Shop'}[x.k]}</span></h3>` +
      wtable([['Item'], ['Price', 'n']], x.it.map(r => `<tr><td>${shopCell(r[0])}${r[3] ? `<div class="inote">${esc(r[3])}</div>` : ''}</td><td class="n nowrap">${price(r)}</td></tr>`), 'nosticky')).join('') + bpCredit('Shop stock')
      : `<p class="dim small pad">No shops listed for ${esc(vname(cur))} here.</p>`) : '';
    const np = npcs.filter(x => x.v.includes(cur)).sort((a, b) => ['service', 'tutor', 'gift', 'trade'].indexOf(a.k) - ['service', 'tutor', 'gift', 'trade'].indexOf(b.k));
    $('#lnpc').innerHTML = npcs.length ? `<h2 id="s-npcs">NPCs &amp; services</h2>` + (np.length ? wtable([['Who / what'], ['Games', 'gcell']], np.map(npcRow), 'nosticky') + bpCredit('NPCs (Move Tutor, In-game trade, Gift Pokémon, Name Rater, Move Deleter, Move Reminder, Day Care pages)')
      : `<p class="dim small pad">No NPC services listed for ${esc(vname(cur))} here.</p>`) : '';
    const its = items.filter(r => r[1].includes(cur));
    $('#li').innerHTML = !items.length ? '<p class="dim small pad">No item list for this location.</p>' : !its.length ? `<p class="dim small pad">No items listed for ${esc(vname(cur))} here.</p>` :
      wtable([['Item'], ['Games', 'gcell']], its.map(r => `<tr><td><div class="iname">${iklink(r[0])} ${howchip(r[2])}</div>${r[3] ? `<div class="inote">${esc(r[3])}</div>` : ''}</td><td class="gcell">${r[1].filter(v => GEN_OF_V[v] === GEN_OF_V[cur] || v === cur).map(gbadge).join('')}</td></tr>`), 'nosticky')
      + `<div class="credit">Items: Bulbapedia (<a href="https://bulbapedia.bulbagarden.net/wiki/${encodeURIComponent((mp?.src || l.n).replace(/ /g, '_'))}#Items">${esc(mp?.src || l.n)}</a>), CC BY-NC-SA</div>`;
    const wild = l.a.filter(a => a.e.some(e => e[0] === cur));
    $('#lt').innerHTML = wild.length ? wild.map(a => `${a.n || l.a.length > 1 ? `<h3>${esc(a.n || l.n)}</h3>` : ''}${encTable(a.e.filter(e => e[0] === cur).map(e => [l, a, e]), true)}`).join('') : `<p class="dim small pad">No wild Pokémon here in ${esc(vname(cur))}.</p>`;
    const on = $('#vg .on'), sg = $('#vg'); if (on) sg.scrollLeft = on.offsetLeft - sg.clientWidth / 2 + on.clientWidth / 2; };
  $('#vg').onclick = e => { if (e.target.dataset.v) { cur = +e.target.dataset.v; draw(); } }; draw();
}
const ICATS = ['Poké Balls','Medicine','Battle items','Berries','Held items','Evolution','TMs/HMs','Key items','Mail','Other'];
function itemsView() {
  setTitle('Items');
  $('#app').innerHTML = `<div class="search"><input type="search" id="q" placeholder="Search items" value="${esc(state.iq)}" autocomplete="off"><div class="row">
    <select id="fc"><option value="">All categories</option>${ICATS.map(c => `<option value="${c}" ${state.icat === c ? 'selected' : ''}>${c}</option>`).join('')}</select></div><div class="count" id="cnt"></div></div><div id="il"></div>`;
  const draw = () => {
    const q = state.iq.toLowerCase(), cat = state.icat;
    const ids = Object.keys(D.items).filter(id => {
      const m = (D.itemMeta || {})[id] || {}, n = itemName(id).toLowerCase();
      return (!q || n.includes(q) || (D.items[id]||'').toLowerCase().includes(q) || (m.tm||'').toLowerCase().includes(q)) && (!cat || (m.cat || 'Other') === cat);
    }).sort((a, b) => itemName(a).localeCompare(itemName(b)));
    $('#cnt').textContent = `${ids.length} items`;
    const yen = n => n ? '₽' + n.toLocaleString('en-US') : '—';
    $('#il').innerHTML = wtable([['Item'], ['Category'], ['Price', 'n'], ['Games']], ids.map(id => {
      const m = (D.itemMeta || {})[id] || {}, vs = [...(ITEMVERS[id] || [])].sort((a, b) => a - b);
      const move = m.move && MV[m.move] ? ` <span class="dim small">${tbadge(MV[m.move].t, 1)}</span>` : '';
      return `<tr><td><a href="#/i/${encodeURIComponent(id)}">${esc(itemName(id))}</a>${move}</td><td>${esc(m.cat || 'Other')}</td><td class="n" data-s="${m.cost ?? ''}">${yen(m.cost)}</td><td class="gcell">${vs.length ? vs.map(gbadge).join('') : '<span class="dim">—</span>'}</td></tr>`;
    }), 'under-search');
    syncSearchH();
  };
  $('#q').oninput = e => { state.iq = e.target.value; draw(); };
  $('#fc').onchange = e => { state.icat = e.target.value; draw(); };
  draw();
}
function itemView(id) {
  id = decodeURIComponent(id); const n = id.startsWith('n:') ? id.slice(2) : D.items[id];
  const where = ITEMLOC[id] || [], buy = SHOPITEM[id] || []; if (!n || (id.startsWith('n:') && !where.length && !buy.length)) return notFound(); const title = itemName(id); setTitle(title);
  const holders = []; D.pokemon.forEach(p => Object.entries(p.hi || {}).forEach(([v, xs]) => xs.forEach(([i, r]) => { if (i == id) holders.push([p, +v, r]); })));
  const byP = {}; holders.forEach(([p, v, r]) => ((byP[p.id] ||= {})[r] ||= []).push(v));
  const evo = D.pokemon.filter(p => (p.ev || []).some(t => t.includes(n)));
  const desc = D.itemDesc?.[id];
  const lname = lid => LOC[lid] ? llink(LOC[lid]) : esc(MAPS[lid]?.src || '#' + lid);
  where.sort((a, b) => Math.min(...a[1]) - Math.min(...b[1]) || (LOC[a[0]]?.n || '').localeCompare(LOC[b[0]]?.n || ''));
  $('#app').innerHTML = `<div class="ibox" id="ibox" style="--tc:#4a5568;--tc2:#2d3748"><div class="head"><div style="flex:1"><b>${esc(title)}</b><br><span>${((D.itemMeta||{})[id]||{}).tm && MV[(D.itemMeta||{})[id].move] ? 'TM/HM · ' + esc(D.itemMeta[id].tm) : 'Item'}</span></div></div>${(() => { const m = (D.itemMeta||{})[id] || {}; const bits = [];
      if (m.cat) bits.push(esc(m.cat));
      if (m.cost) bits.push('₽' + m.cost.toLocaleString('en-US'));
      if (m.tm && m.move && MV[m.move]) bits.push('Teaches ' + mlink(m.move) + (MV[m.move].t != null ? ' ' + tbadge(MV[m.move].t, 1) : ''));
      return `${bits.length ? `<div class="pad small">${bits.join(' · ')}</div>` : ''}${desc ? `<div class="pad small">${esc(desc)}</div>` : ''}`;
    })()}</div>
   <h2 id="where">Where to find</h2>${where.length ? wtable([['Location'], ['Games', 'gcell']], where.map(([lid, vs, how, note]) => `<tr><td><div class="iname">${lname(lid)} ${howchip(how)}</div>${note ? `<div class="inote">${esc(note)}</div>` : ''}</td><td class="gcell">${vs.map(gbadge).join('')}</td></tr>`), 'nosticky') : (buy.length ? '<p class="dim small pad">Not found lying around; see shops below.</p>' : '<p class="dim small pad">Not found lying around in any listed location (may be held or event-only).</p>')}
   ${buy.length ? `<h2 id="buy">Where to buy</h2>` + wtable([['Shop'], ['Price', 'n'], ['Games', 'gcell']], buy.map(([lid, sh, r]) => `<tr><td><div class="iname">${lname(lid)}</div><div class="inote">${esc(sh.n)}${r[3] ? ' · ' + esc(r[3]) : ''}</div></td><td class="n nowrap">${price(r)}</td><td class="gcell">${sh.v.map(gbadge).join('')}</td></tr>`), 'nosticky') : ''}
   ${holders.length ? `<h2>Held by wild Pokémon</h2>${wtable([['Pokémon'], ['Games'], ['Chance', 'n']], Object.entries(byP).flatMap(([pid, rs]) => Object.entries(rs).map(([r, vs]) => `<tr><td><a class="lnkrow" href="#/p/${pid}">${sprite(+pid, 40)}<span>${esc(pname(+pid))}</span></a></td><td>${vs.sort((a, b) => a - b).map(gbadge).join('')}</td><td class="n">${r}%</td></tr>`)), 'nosticky')}` : ''}
   ${evo.length ? `<h2>Used in evolution</h2>${wtable([['Pokémon'], ['Method']], evo.map(p => `<tr><td><a class="lnkrow" href="#/p/${p.id}">${sprite(p.id, 40)}<span>${esc(p.n)}</span></a></td><td>${p.fr ? `From ${plink(p.fr)}: ` : ''}${evtxt(p.ev)}</td></tr>`), 'nosticky')}` : ''}`;
}
function eggView(g) {
  g = decodeURIComponent(g); const ps = D.pokemon.filter(p => !p.form && (p.eg || []).includes(g)); if (!ps.length) return notFound(); setTitle(g + ' Egg Group');
  $('#app').innerHTML = `<div class="ibox" id="ibox" style="--tc:#5b4a8a;--tc2:#2d3748"><div class="head"><div style="flex:1"><b>${esc(g)}</b><br><span>Egg Group · ${ps.length} Pokémon</span></div></div></div>
   ${wtable([['#', 'n'], ['Pokémon'], ['Type'], ['Egg Groups']], ps.map(p => `<tr><td class="n dim">${pad(p.sid)}</td><td><a class="lnkrow" href="#/p/${p.id}">${sprite(p.id, 40)}<span>${esc(p.n)}</span></a></td><td>${p.t.map(t => tbadge(t, 1)).join('<br>')}</td><td class="small">${p.eg.map(x => x === g ? `<b>${esc(x)}</b>` : eglink(x)).join('<br>')}</td></tr>`))}`;
}
function openViewer(src) {
  const v = document.createElement('div'); v.className = 'viewer';
  v.innerHTML = `<div class="vbar"><button data-z="-1">−</button><button data-z="1">+</button><button data-x>Close</button></div><div class="vscroll"><img src="${src}" alt=""></div>`;
  document.body.appendChild(v); document.body.style.overflow = 'hidden';
  const img = v.querySelector('img'); let z = 1;
  const apply = () => { img.style.width = img.naturalWidth ? (Math.min(innerWidth, img.naturalWidth * 2) * z) + 'px' : (100 * z) + '%'; };
  img.onload = apply; apply();
  const close = () => { v.remove(); document.body.style.overflow = ''; if (history.state?.viewer) history.back(); };
  v.onclick = e => { if (e.target.dataset.z) { z = Math.max(1, Math.min(6, z * (e.target.dataset.z > 0 ? 1.6 : 1 / 1.6))); apply(); } else if ('x' in e.target.dataset) close(); };
  img.ondblclick = () => { z = z > 1 ? 1 : 2.5; apply(); };
  history.pushState({viewer: 1}, ''); window.addEventListener('popstate', () => { v.remove(); document.body.style.overflow = ''; }, {once: true});
}
document.addEventListener('click', e => { const f = e.target.closest('[data-full]'); if (f) openViewer(f.dataset.full); });
function aboutView() {
  setTitle('About');
  $('#app').innerHTML = `<div class="ibox" id="ibox" style="--tc:#7a2b2b;--tc2:#3b3f4a"><div class="head"><div style="flex:1"><b>PocketDex</b><br><span>Offline Pokémon reference · Generations I–III</span></div></div>
  <div class="grid" style="padding-top:8px"><div class="cell full"><b>Coverage</b><div>${D.pokemon.filter(p => !p.form).length} Pokémon (+${D.pokemon.filter(p => p.form).length} forms), ${D.moves.length} moves, ${D.abilities.length} Abilities, ${Object.keys(D.items).length} items, ${(D.natures||[]).length} natures, ${E.locations.length} locations · Red/Blue/Yellow → Emerald, FireRed/LeafGreen, Colosseum/XD</div></div></div></div>
  <h2>Sources &amp; credits</h2>
  <p><b>PokéAPI</b> (<a href="https://pokeapi.co">pokeapi.co</a>, CSV data dump, BSD-3-Clause) — primary source: species, forms, Gen III types/stats/abilities/EV yields, moves (Gen III values), learnsets, evolutions, Pokédex entries, encounters, wild held items, type chart. Sprites: <a href="https://github.com/PokeAPI/sprites">PokeAPI/sprites</a> (Emerald and FireRed/LeafGreen).</p>
  <p><b>Bulbapedia</b> (<a href="https://bulbapedia.bulbagarden.net">bulbapedia.bulbagarden.net</a>, text under <a href="https://creativecommons.org/licenses/by-nc-sa/2.5/">CC BY-NC-SA 2.5</a>) — Generation III Ability effects, location item lists, shop stock, Gym Leader / Elite Four teams, Move Tutors, in-game trades, gift Pokémon, NPC services and abridged location text, event availability (Mew, Celebi, Jirachi, Deoxys, Lugia, Ho-Oh, Latias, Latios) and location maps (Bulbagarden Archives). Layout inspired by Bulbapedia.</p>
  <p class="dim small">Pokémon and all related names are trademarks of Nintendo, Game Freak and Creatures. Personal, non-commercial use.</p>
  <p class="dim small" id="swst">Works offline once installed.</p>`;
  if (navigator.serviceWorker?.controller) $('#swst').textContent = 'Offline cache active — works in airplane mode.';
}
// ---------- cheats (Pokémon Emerald; codes copied verbatim from the credited sites) ----------
let CH = null; const chOpen = new Set(); state.chq = '';
const chType = t => { const by = /\(by format\)/.test(t), base = t.replace(/ \(by format\)/, '');
  if (base === 'Unknown') return `<span class="cty warn" title="Code length doesn't match a standard format — copied exactly as published">⚠ Unusual length</span>`;
  const cb = /CodeBreaker/.test(base); return `<span class="cty ${cb ? 'cb' : 'gs'}" title="${by ? 'Not stated by the source; inferred from the code format' : 'Device type as stated by the source'}">${cb ? 'CodeBreaker' : 'GameShark v3 / AR'}${by ? '<sup>*</sup>' : ''}</span>`; };
const chLink = (n, k) => k.p ? `<a href="#/p/${k.p}">${esc(n)}</a>` : k.i ? `<a href="#/i/${k.i}">${esc(n)}</a>` : k.m ? `<a href="#/m/${k.m}">${esc(n)}</a>` : k.l ? `<a href="#/l/${k.l}">${esc(n)}</a>` : esc(n);
function chEntries(c, es) {
  let h = '', ids = [];
  const flush = () => { if (!ids.length) return; const pk = ids.some(e => e[3].p);
    h += (pk ? `<p class="dim small idnote">IDs are the game's internal Gen III index (hex) as listed by the source — not the National Pokédex number (they differ from Treecko on).</p>` : '')
      + wtable([[pk ? 'Index (hex)' : 'ID (hex)', 'mono'], ['Name'], ...(pk ? [['Nat. №', 'n']] : [])], ids.map(e => `<tr><td class="mono">${esc(e[1])}</td><td>${chLink(e[2], e[3])}</td>${pk ? `<td class="n dim">${e[3].p ? pad(e[3].p) : '—'}</td>` : ''}</tr>`), 'idt nosticky'); ids = []; };
  for (const e of es) {
    if (e[0] === 'i') { ids.push(e); continue; } flush();
    if (e[0] === 't') h += `<p class="ctext">${esc(e[1])}</p>`;
    else h += `<div class="code"><div class="chd">${e[1] ? `<b>${chLink(e[1], e[4])}</b>` : ''}<span class="cmeta"><span class="g" style="background:${GV[9][1]}" title="Pokémon Emerald">E</span>${chType(e[3])}</span></div><div class="cbody"><pre>${e[2].map(esc).join('\n')}</pre><button class="copy" data-code="${esc(e[2].join('\n'))}">Copy</button></div></div>`;
  }
  flush(); return h;
}
function chMatch(c, q) {
  if (!q) return null;
  if (c.t.toLowerCase().includes(q)) return 'all';
  const qq = q.replace(/\s/g, '');
  const hit = c.e.filter(e => e[0] === 'c' ? e[1].toLowerCase().includes(q) || e[2].some(l => l.replace(/\s/g, '').toLowerCase().includes(qq)) : e[0] === 'i' ? e[2].toLowerCase().includes(q) || e[1].toLowerCase() === q : false);
  if (!hit.length) return false;
  // keep the master code(s) and the template code (with YYY placeholders) visible so a matching ID row is usable
  return c.e.filter(e => hit.includes(e) || (e[0] === 'c' && (/master/i.test(e[1]) || e[2].some(l => /[XYZ]/i.test(l)))));
}
function chCard(c, q, m) {
  const src = c.src.map(s => `<a href="${CH.sources[s].url}" target="_blank" rel="noopener">${esc(CH.sources[s].name)}</a>`).join(' · ');
  const tag = c.st === 'community' ? '<span class="ctag com">Community-shared · unverified</span>' : c.st === 'verified' ? '<span class="ctag ver">Marked verified by source</span>' : c.derived ? '<span class="ctag">Index</span>' : '';
  const n = c.e.filter(e => e[0] !== 't').length, open = chOpen.has(c.id) || (q && Array.isArray(m));
  const body = !open ? '' : Array.isArray(m) && m.length < n && !chOpen.has(c.id) ? `<p class="dim small">${m.length} of ${n} entries match${m.length > 60 ? ' (first 60 shown)' : ''} · <button class="lnk" data-all="${c.id}">Show all</button></p>${chEntries(c, m.slice(0, 60))}` : chEntries(c, c.e);
  return `<details class="cheat" data-id="${c.id}" ${open ? 'open' : ''}><summary><span class="ctitle">${esc(c.t)}</span>${c.ty ? chType(c.ty) : ''}${tag}</summary><div class="cin">${body}<p class="dim small csrc">Source: ${src}</p></div></details>`;
}
async function cheatsView() {
  setTitle('Cheats');
  if (!CH) { $('#app').innerHTML = '<p class="muted">Loading…</p>'; CH = await fetch('data/cheats.json').then(r => r.json()); if (location.hash.split('/')[1] !== 'cheats') return; }
  const S = CH.sources;
  $('#app').innerHTML = `<div class="search"><input type="search" id="q" placeholder="Search cheats, Pokémon, items, codes" value="${esc(state.chq)}" autocomplete="off"><div class="count" id="cnt"></div></div>
  <div class="cwarn"><b>Pokémon Emerald (GBA) cheats.</b> Codes are copied exactly as published by <a href="${S.pc.url}" target="_blank" rel="noopener">PokemonCoders</a> and <a href="${S.sc.url}" target="_blank" rel="noopener">SuperCheats</a>; PocketDex hasn't tested them. Cheats can corrupt your save — <b>back up your .sav first</b>.<details class="cbefore"><summary>Before you use any cheat (from PokemonCoders)</summary><ul>${CH.warn.map(w => `<li>${esc(w)}</li>`).join('')}</ul></details></div>
  <div id="cl"></div>
  <h2>Sources</h2><p class="small"><a href="${S.pc.url}" target="_blank" rel="noopener">PokemonCoders — Pokémon Emerald Cheats</a>${S.pc.verified ? ` <span class="dim">(${esc(S.pc.verified)})</span>` : ''}<br><a href="${S.sc.url}" target="_blank" rel="noopener">SuperCheats — Important Pokémon Emerald GameShark Codes</a><br><span class="dim">Codes appearing on both sites are listed once, crediting both. <sup>*</sup> Device type not stated by the source, inferred from the code's format.</span></p>`;
  const draw = () => {
    const q = state.chq.trim().toLowerCase(); let tot = 0;
    $('#cl').innerHTML = CH.cats.map(cat => {
      const cs = cat.ids.map(i => CH.cheats[i]).map(c => [c, chMatch(c, q)]).filter(([, m]) => !q || m); tot += cs.length;
      if (!cs.length) return '';
      return `<details class="ccat" data-k="${cat.k}" ${q || chOpen.has(cat.k) ? 'open' : ''}><summary>${esc(cat.n)} <span class="dim">${cs.length}</span></summary>${cs.map(([c, m]) => chCard(c, q, m)).join('')}</details>`;
    }).join('') || '<p class="dim">No matches</p>';
    $('#cnt').textContent = q ? `${tot} matching cheats` : `${CH.cheats.length} cheats in ${CH.cats.filter(c => c.ids.length).length} categories`;
  };
  $('#q').oninput = e => { state.chq = e.target.value; draw(); };
  $('#cl').addEventListener('toggle', e => { const d = e.target;
    if (d.classList.contains('ccat') && !state.chq) d.open ? chOpen.add(d.dataset.k) : chOpen.delete(d.dataset.k);
    if (d.classList.contains('cheat')) { const id = +d.dataset.id;
      if (d.open && !d.querySelector('.code,.ctext,table')) { chOpen.add(id); const c = CH.cheats[id]; d.querySelector('.cin').insertAdjacentHTML('afterbegin', chEntries(c, c.e)); }
      else if (!d.open && !state.chq) chOpen.delete(id); } }, true);
  $('#cl').onclick = e => {
    const a = e.target.closest('[data-all]'); if (a) { const id = +a.dataset.all, d = a.closest('details'); chOpen.add(id); d.outerHTML = chCard(CH.cheats[id], '', null); return; }
    const b = e.target.closest('button.copy'); if (b) copyCode(b);
  };
  draw();
}
function copyCode(b) {
  const t = b.dataset.code, done = ok => { b.textContent = ok ? 'Copied ✓' : 'Select & copy'; b.classList.toggle('ok', ok); clearTimeout(b._t); b._t = setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('ok'); }, 1600);
    if (!ok) { const r = document.createRange(); r.selectNodeContents(b.parentNode.querySelector('pre')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); } };
  const legacy = () => { const ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0'; document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, t.length); let ok = false; try { ok = document.execCommand('copy'); } catch {} ta.remove(); return ok; };
  if (navigator.clipboard?.writeText) navigator.clipboard.writeText(t).then(() => done(true), () => done(legacy())); else done(legacy());
}
function notFound() { setTitle('Not found'); $('#app').innerHTML = '<p>Not found.</p>'; }

// ---------- router ----------
let lastHash = location.hash;
function route() {
  scrollPos[lastHash] = window.scrollY; lastHash = location.hash;
  const [, view = '', id] = (location.hash || '#/').split('/');
  $('#app').removeAttribute('style');
  const R = {'': listView, p: pokeView, moves: movesView, m: moveView, abilities: abilitiesView, a: abilityView, types: typesView, t: typeView, locations: locationsView, l: locationView, about: aboutView, i: itemView, items: itemsView, eg: eggView, cheats: cheatsView};
  (R[view] || notFound)(id && decodeURIComponent(id));
  const tab = {'': '#/', p: '#/', moves: '#/moves', m: '#/moves', abilities: '#/abilities', a: '#/abilities', types: '#/types', t: '#/types', locations: '#/locations', l: '#/locations', cheats: '#/cheats', items: '#/items', i: '#/items'}[view];
  const ma = document.querySelector('#tabs a[data-tab="ma"]');
  if (ma && (view === 'moves' || view === 'm' || view === 'abilities' || view === 'a')) ma.setAttribute('href', '#/' + (view === 'abilities' || view === 'a' ? 'abilities' : 'moves'));
  $$('#tabs a').forEach(a => a.classList.toggle('on', a.getAttribute('href') === tab || (a.dataset.tab === 'ma' && (view === 'moves' || view === 'm' || view === 'abilities' || view === 'a')) || (a.getAttribute('href') === '#/items' && (view === 'items' || view === 'i'))));

  $('#back').style.visibility = id || view === 'about' ? 'visible' : 'hidden';
  window.scrollTo(0, scrollPos[location.hash] || 0);
}
document.addEventListener('click', e => { const j = e.target.closest('[data-jump]'); if (j) { e.preventDefault(); document.getElementById(j.dataset.jump)?.scrollIntoView({behavior: 'smooth'}); } });
$('#back').onclick = () => history.length > 1 ? history.back() : (location.hash = '#/');
window.addEventListener('hashchange', route);
load().then(route).catch(e => { $('#app').innerHTML = `<p>Failed to load data: ${esc(e.message)}</p>`; });
if ('serviceWorker' in navigator) {
  const hadSW = !!navigator.serviceWorker.controller; let reloaded = false;
  // after an update finishes downloading, reload once so the new version shows (not on first install)
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (hadSW && !reloaded) { reloaded = true; location.reload(); } });
  navigator.serviceWorker.register('sw.js');
}

// ---------- sortable tables (tap a column header: asc → desc → default) ----------
const TORDER = () => Object.fromEntries(D.types.map((t, i) => [t.n.toLowerCase(), i]));
const CATO = {phys: 0, spec: 1, stat: 2};
function cellKey(td) {
  if (!td) return null;
  if (td.dataset.s !== undefined) return td.dataset.s === '' ? null : isNaN(+td.dataset.s) ? td.dataset.s : +td.dataset.s;
  const t = td.querySelector('.t'); if (t) { const o = TORDER()[t.textContent.trim().toLowerCase()]; if (o !== undefined) return o; }
  const c = td.querySelector('.cat'); if (c) return CATO[c.textContent.trim().toLowerCase()] ?? 9;
  const g = td.querySelector('.gb, .gbadge, [class*="gb"]');
  let x = td.textContent.replace(/\s+/g, ' ').trim();
  if (!x || /^[—–-]$/.test(x) || x === 'None') return null;
  let m = x.match(/^(TM|HM)\s?(\d+)/); if (m) return (m[1] === 'HM' ? 100 : 0) + +m[2];
  m = x.replace(/^(Lv\.?|₽)\s*/, '').match(/^(\d[\d,]*(?:\.\d+)?)/); if (m && /^[₽\d]|^Lv/.test(x)) return parseFloat(m[1].replace(/,/g, ''));
  return x.toLowerCase();
}
function sortTable(table, col, dir) {
  const tb = table.tBodies[0]; if (!tb) return;
  const rows = [...tb.rows];
  rows.forEach((r, i) => { if (r.dataset.o === undefined) r.dataset.o = i; });
  // group rows under section-header rows (single cell spanning the table)
  const groups = []; let cur = {head: null, rows: []}; groups.push(cur);
  rows.forEach(r => { if (r.cells.length === 1 && r.cells[0].colSpan > 1) { cur = {head: r, rows: []}; groups.push(cur); } else cur.rows.push(r); });
  const numeric = rows.every(r => { const k = r.cells.length > col ? cellKey(r.cells[col]) : null; return k === null || typeof k === 'number'; });
  groups.forEach(gp => {
    gp.rows.sort((a, b) => {
      if (!dir) return a.dataset.o - b.dataset.o;
      const ka = cellKey(a.cells[col]), kb = cellKey(b.cells[col]);
      if (ka === null && kb === null) return a.dataset.o - b.dataset.o;
      if (ka === null) return 1; if (kb === null) return -1;
      const r = numeric ? ka - kb : String(ka).localeCompare(String(kb), undefined, {numeric: true});
      return (dir === 'asc' ? r : -r) || a.dataset.o - b.dataset.o;
    });
  });
  const frag = document.createDocumentFragment();
  groups.forEach(gp => { if (gp.head) frag.appendChild(gp.head); gp.rows.forEach(r => frag.appendChild(r)); });
  tb.appendChild(frag);
}
function enhanceTables(root) {
  root.querySelectorAll('table.wt:not([data-st])').forEach(t => {
    t.dataset.st = '1';
    if (t.classList.contains('stats') || t.classList.contains('nosort') || t.querySelector('[rowspan]')) return;
    const tb = t.tBodies[0]; if (!tb || tb.rows.length < 2 || !t.tHead) return;
    [...t.tHead.rows[0].cells].forEach(th => { if (th.textContent.trim()) th.classList.add('sortable'); });
  });
}
document.addEventListener('click', e => {
  const th = e.target.closest('th.sortable'); if (!th) return;
  const table = th.closest('table'), col = th.cellIndex;
  const next = {'': 'asc', asc: 'desc', desc: ''}[th.dataset.dir || ''];
  table.tHead.querySelectorAll('th').forEach(x => { x.dataset.dir = ''; x.classList.remove('asc', 'desc'); });
  th.dataset.dir = next; if (next) th.classList.add(next);
  sortTable(table, col, next);
});
new MutationObserver(() => enhanceTables($('#app'))).observe($('#app'), {childList: true, subtree: true});

// ---------- red header: collapse on scroll down, back on scroll up / at top ----------
{ let lastY = 0, ticking = false;
  const upd = () => { const y = window.scrollY, d = y - lastY;
    if (y < 30) document.body.classList.remove('hdr-off');
    else if (d > 6) document.body.classList.add('hdr-off');
    else if (d < -10) document.body.classList.remove('hdr-off');
    lastY = y; ticking = false; };
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(upd); } }, {passive: true});
  window.addEventListener('hashchange', () => document.body.classList.remove('hdr-off'));
}

// ---------- search boxes: tapping in selects the previous text so typing replaces it ----------
{ const selAll = el => { if (!el.value) return; setTimeout(() => { try { el.setSelectionRange(0, el.value.length); } catch { el.select(); } }, 10); };
  document.addEventListener('focusin', e => { const t = e.target; if (t.matches?.('input[type=search]')) { t.dataset.fresh = '1'; selAll(t); } });
  // iOS can drop the selection when the tap's mouseup lands; reapply once for the focusing tap only
  document.addEventListener('mouseup', e => { const t = e.target; if (t.matches?.('input[type=search]') && t.dataset.fresh) { e.preventDefault(); selAll(t); delete t.dataset.fresh; } });
  document.addEventListener('touchend', e => { const t = e.target; if (t.matches?.('input[type=search]') && t.dataset.fresh) { selAll(t); setTimeout(() => delete t.dataset.fresh, 400); } }, {passive: true});
  document.addEventListener('focusout', e => { if (e.target.dataset) delete e.target.dataset.fresh; });
}
