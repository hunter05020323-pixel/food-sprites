# 用法: python build_data.py taiwan.osm.pbf 輸出資料夾 資料日期
# 從 OpenStreetMap 台灣資料抽出餐飲店家，切成 0.1 度見方的小檔
import sys, os, json, math, collections, shutil
import osmium
src, out, date = sys.argv[1:4]
AMEN = {'restaurant','fast_food','cafe','food_court','ice_cream'}
KEEP = {'amenity','name','name:zh','name:zh-Hant','name:en','brand','brand:en','cuisine','diet:vegan','diet:vegetarian',
        'opening_hours','addr:full','addr:city','addr:district','addr:street','addr:housenumber'}
els, rels, need = [], [], {}
def keep(t): return {k.k: k.v for k in t if k.k in KEEP}
def add(kind, i, lat, lon, tags):
    els.append({'type':kind,'id':i,'lat':round(lat,6),'lon':round(lon,6),'tags':tags})
def center(locs):
    la=[p[0] for p in locs]; lo=[p[1] for p in locs]
    return (min(la)+max(la))/2,(min(lo)+max(lo))/2
for o in osmium.FileProcessor(src, osmium.osm.RELATION):
    if o.tags.get('amenity') in AMEN:
        ways=[m.ref for m in o.members if m.type=='w']; rels.append((o.id, keep(o.tags), ways))
        for w in ways: need[w]=None
for o in osmium.FileProcessor(src).with_locations():
    if o.is_node():
        if o.tags.get('amenity') in AMEN: add('node', o.id, o.location.lat, o.location.lon, keep(o.tags))
    elif o.is_way():
        hit = o.tags.get('amenity') in AMEN
        if hit or o.id in need:
            locs=[(n.location.lat,n.location.lon) for n in o.nodes if n.location.valid()]
            if not locs: continue
            if o.id in need: need[o.id]=locs
            if hit: add('way', o.id, *center(locs), keep(o.tags))
for i,tags,ways in rels:
    locs=[p for w in ways for p in (need.get(w) or [])]
    if locs: add('relation', i, *center(locs), tags)
tiles=collections.defaultdict(list); unnamed=0
for e in els:
    t=e['tags']
    if not any(t.get(k) for k in ('name','name:zh','name:zh-Hant','name:en','brand')): unnamed+=1; continue
    tiles[f"{math.floor(e['lat']*10+1e-9)}_{math.floor(e['lon']*10+1e-9)}"].append(e)
if os.path.isdir(out): shutil.rmtree(out)
os.makedirs(out)
for k,v in tiles.items():
    with open(f'{out}/{k}.json','w',encoding='utf-8',newline='\n') as f: json.dump(v,f,ensure_ascii=False,separators=(',',':'))
with open(f'{out}/index.json','w',encoding='utf-8',newline='\n') as f:
    json.dump({'date':date,'source':'© OpenStreetMap contributors, ODbL 1.0, via Geofabrik','tiles':sorted(tiles)},f,ensure_ascii=False,separators=(',',':'))
print('elements',len(els),'unnamed',unnamed,'relations',len(rels),'tiles',len(tiles))
