# PocketDex (Gen 1–3) — offline PWA

Static site in `site/` (deployable as-is). No build tools needed to serve it.

Rebuild data:
1. `raw/csv/` — PokeAPI CSV dump (github.com/PokeAPI/pokeapi data/v2/csv); `raw/sprites/` — Gen III sprites (PokeAPI/sprites).
2. `python3 tools/build_data.py` → `site/data/dex.json`, `learn.json`, `enc.json`
3. `python3 tools/bp_fetch.py tools/titles_gapfill.txt` (polite, cached in `raw-bulbapedia/`), then `python3 tools/bp_parse.py` → `site/data/bp.json`
4. `python3 tools/validate.py` (spot checks), `python3 tools/build_sw.py` (regenerates sw.js precache list + cache version)
5. Test: `python3 -m http.server 8765 -d site` and `node tools/test/offline-test.mjs`

Data format (compact keys): pokemon {id,sid,n,t[typeIds],s[HP,Atk,Def,SpA,SpD,Spe],ab[abilityIds],h(dm),w(hg),g,ge(genus),ch(chain),fr(prev species),ev[evo method text],gr(gender rate /8 female, -1 genderless),cr,bh,hc,eg,gw,bx,lg,my,bb,fl{version:text},form?};
moves {id,n,t,c(Gen III category),p,a,pp,pr,e(effect),f(Emerald text),g};
learn {pokemonId:{E|FRLG|RS|XD:[[L|M|T|E, level or TM#(HM=100+n), moveId]]}};
enc.locations [{id,n,r(region),a:[{id,n,e:[[versionId,pokemonId,methodId,minLv,maxLv,rate%|null,[conditionIds]]]}]}].

## v3: location items
- `python3 tools/bp_items.py` — run AFTER `build_data.py` (it adds `items`/`itemDesc` entries to dex.json). Parses `{{itemlist}}` rows from the Items section of each cached Bulbapedia location page → `site/data/litems.json` `{locId: [[itemKey, [versionIds], how, note]]}`. itemKey = PokéAPI item id, `m<moveId>:TMxx Name`, or `n:<name>` (Gen II-only items etc. with no PokéAPI entry). Also writes `raw-maps/annotated.json` / `annotated_pick.json`.
- `python3 tools/maps_annotated.py` then `python3 tools/maps_build.py` — fetches Bulbapedia "E annotated" item-marker maps (Hoenn only exist) → `site/maps/{lid}a.webp`, `maps.json` `a`/`ac`.
- `python3 tools/build_sw.py`; test: `cd tools/test && node design-v3.mjs` (server on :8765 serving site/).

## v4: towns, shops, gyms, NPCs (places.json)

Full rebuild order:

```
python3 tools/build_data.py        # PokéAPI CSV -> site/data (+ EXTRA_LOC towns with no wild encounters)
python3 tools/maps_fetch.py        # Bulbapedia map files (cached, polite)
python3 tools/bp_items.py          # item lists per location (incl. gym / dept-store / game-corner subpages)
python3 tools/maps_annotated.py
python3 tools/maps_build.py
python3 tools/bp_places.py         # shops, gyms, league, tutors/services/trades/gifts, POI -> site/data/places.json
python3 tools/build_sw.py          # regenerate precache list (run after ANY change in site/)
python3 tools/validate.py && python3 tools/validate_places.py
(cd site && python3 -m http.server 8765) & node tools/test/design-v4.mjs   # offline + screenshots
```

New pages are fetched with `tools/bp_fetch.py <titles.txt>` (MediaWiki API, descriptive UA, ~1.2 s delay,
disk cache in raw-bulbapedia/; already-cached titles are never refetched). Shared parsing helpers are in
tools/bp_common.py (version detection, wikitable rowspan/colspan, subpage -> location mapping).

Shop version rules: a shop is kept only when its title, the intro paragraph of its section, or a heading
names a Gen I–III game (or the page is Gen-III-only, e.g. Mauville Game Corner / Trainer Hill; Sevii and Orre
pages default to their games). This keeps ORAS/HGSS/LGPE-only shops out.

## v5: region maps, sortable tables, red header

- `python3 tools/regionmap_fetch.py` — for every place, fetches the Gen-III-era revision of its Bulbagarden Archives
  town-map highlight image (Hoenn RSE 257×159, Johto HGSS, Sevii FRLG; Kanto mainland uses the current HGSS-style
  map because Archives only kept FRLG revisions for ~13 places). Polite: 1.5 s between requests, backoff on 5xx,
  cached in raw-maps/regionrev/ (never refetched).
- `python3 tools/regionmap_build.py` — clusters the highlight images per base map, aligns offset revisions, takes the
  per-pixel most common colour as the clean base map, and turns each place's highlight (diff vs base) into hotspot
  rectangles. Writes site/maps/region-*.webp and site/data/rmaps.json. Run after maps_build, before build_sw.
  Verify with the overlay images (screenshots-review/design-v5/overlay-*.png).
- Tables: every `table.wt` gets tap-to-sort headers automatically (asc → desc → default); type columns sort in
  type-chart order, category Phys → Spec → Status, '—' always last.
- Service worker now precaches with `cache: 'reload'` and the page reloads once when an update takes over.
- Tests: `node tools/test/design-v5.mjs` (local, offline), `node tools/test/live-offline.mjs` (live URL).

## v6: Pokémon page order, slimmer card, learnset Compare, search select-all

- Pokémon page order: card → Stats → Type effectiveness → Evolution → Game locations → Held items → Learnset → Pokédex entries.
- Card drops Height/Weight/Shape/Pokédex color; Leveling rate, Base friendship and Base exp. are one "Training" cell next to Breeding.
- Learnset "Compare" toggle (off by default, remembered for the session via sessionStorage): one column per evolution-family
  member (branched families included), union of moves, levels / ✓ / —; tables stay sortable and scroll sideways.
- Search inputs select their text on focus/tap (setTimeout + setSelectionRange, reapplied on the focusing tap's mouseup/touchend for iOS).
- Test: `node tools/test/design-v6.mjs`.

## Deploy / update (GitHub Pages)

Live: https://scubrah.github.io/pocketdex/ — repo: https://github.com/Scubrah/pocketdex

Only `site/` is published, by `.github/workflows/pages.yml` (upload-pages-artifact `path: site` → deploy-pages)
on every push to `main`. All app paths are relative, so it works under the `/pocketdex/` subpath;
`site/.nojekyll` disables Jekyll. Raw caches, reference images and screenshots are git-ignored.

To update:

1. Rebuild whatever changed (see pipeline above), then **always** `python3 tools/build_sw.py`.
   The cache name is a content hash, so any change to site/ gives a new cache and phones pick it up.
2. `python3 tools/validate.py && python3 tools/validate_places.py` (optionally the local offline tests).
3. `git add -A && git commit -m "..." && git push` — the Pages workflow deploys in ~30 s
   (`gh run watch -R Scubrah/pocketdex`).
4. Check live: `node tools/test/live-offline.mjs` (loads live URL, waits for the SW, goes offline, browses).

On the iPhone: open the app from the Home Screen icon while online once after an update; the new service
worker installs in the background and takes over on the next launch.

## v7 — Cheats tab (Pokémon Emerald)
- New 6th bottom tab **Cheats** (`#/cheats`), data in `site/data/cheats.json` (loaded on demand, precached by the service worker).
- Sources (fetched once with a descriptive UA, cached in gitignored `raw-cheats/`):
  [PokemonCoders](https://www.pokemoncoders.com/pokemon-emerald-cheats/) and
  [SuperCheats](https://www.supercheats.com/gameboyadvance/pokemon-emerald/13884/important-pokemon-emerald-game/).
- Build: `python3 tools/cheats_build.py` (uses `tools/cheats_parse_pc.py`). Codes are copied verbatim; nothing is corrected.
  Identical code blocks on both sites are listed once with both sources credited.
  Device type = what the source states, else inferred from the code format (marked *).
- Check: `python3 tools/validate_cheats.py` (every code line must appear verbatim in its credited source).
- UI test/screenshots: `node tools/test/design-v7.mjs` → `screenshots-review/design-v7/`.

## v8 — Natures, merged Moves/Abilities, Items tab
- The Types tab now has a Natures section under the type chart: all 25 Gen 3 natures, +10%/−10% stats, liked/disliked Pokéblock flavors, a compact 5×5 grid, and a sortable table. Neutral natures are marked. Data from PokéAPI, checked against [Bulbapedia's Nature page](https://bulbapedia.bulbagarden.net/wiki/Nature) (`python3 tools/validate_natures.py`).
- Moves and Abilities share one tab with a Moves | Abilities switch at the top (remembered for the session). `#/moves`, `#/abilities`, `#/m/…` and `#/a/…` still work.
- New **Items** tab (`#/items`) lists the Gen 1–3 catalog (name, category, price, game badges), with search and category filters. Each row opens the existing item page.
- Build the catalog with `python3 tools/build_catalog.py` (adds `natures` and `itemMeta` to `dex.json` from cached PokéAPI CSVs).
- UI test/screenshots: `node tools/test/design-v8.mjs` → `screenshots-review/design-v8/`.
