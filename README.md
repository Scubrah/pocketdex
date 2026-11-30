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
