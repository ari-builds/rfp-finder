"""Nationwide Filipino business pull from OpenStreetMap: every US state + Canadian province, not just Little Manilas."""
import json,requests,time,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')
US="AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
CA="AB BC MB NB NL NS ON PE QC SK NT NU YT".split()
RX="pinoy|filipin|manila|kabayan|pilipin|mabuhay|lechon|sari-sari|sari sari|turo-turo|ihaw|kusina|lutong|balikbayan|pera padala|cebu|ilocos|pampanga|bicol|ilonggo|bisaya|adobo|sinigang|halo-halo|ube|pancit|lumpia|kamayan|kainan|bahay|tindahan|salo-salo|masarap|sarap|jollibee|red ribbon|goldilocks|max's|seafood city|island pacific|valerio|chowking|manam"
CHAINS=("jollibee","red ribbon","goldilocks","max's","seafood city","island pacific","valerio","chowking","manam")
Q='''[out:json][timeout:170];area["ISO3166-2"="{iso}"]->.a;(
nwr["cuisine"~"filipino",i](area.a);
nwr["origin"~"filipin",i](area.a);
nwr["name"~"{rx}",i]["shop"](area.a);
nwr["name"~"{rx}",i]["amenity"~"restaurant|cafe|fast_food|bakery|money_transfer|dentist|clinic|doctors",i](area.a);
nwr["name"~"{rx}",i]["craft"](area.a);
nwr["name"~"{rx}",i]["office"](area.a);
);out center tags;'''
EP=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
OUT=D+'/filipino_osm_all.json';res=json.load(open(OUT)) if os.path.exists(OUT) else {}
for iso in [f'US-{s}' for s in US]+[f'CA-{p}' for p in CA]:
    if iso in res and res[iso] is not None: continue
    got=None
    for tr in range(3):
        for ep in EP:
            try:
                r=requests.post(ep,data={'data':Q.format(iso=iso,rx=RX)},timeout=200,headers={'User-Agent':'netclicks-research/1.0'})
                if r.ok: got=r.json(); break
            except Exception: pass
        if got: break
        time.sleep(30)
    rows=[]
    for el in (got or {}).get('elements',[]):
        t=el.get('tags',{}); n=t.get('name')
        if not n or any(c in n.lower() for c in CHAINS): continue
        rows.append({'name':n,'type':t.get('shop') or t.get('amenity') or t.get('craft') or t.get('office'),'cuisine':t.get('cuisine'),
          'website':t.get('website') or t.get('contact:website'),'phone':t.get('phone') or t.get('contact:phone'),'email':t.get('email') or t.get('contact:email'),
          'facebook':t.get('contact:facebook'),'addr':' '.join(filter(None,[t.get('addr:housenumber'),t.get('addr:street'),t.get('addr:city'),t.get('addr:postcode')])),
          'lat':el.get('lat') or el.get('center',{}).get('lat'),'lon':el.get('lon') or el.get('center',{}).get('lon')})
    res[iso]=rows if got else None
    json.dump(res,open(OUT,'w'),indent=1); print(iso,len(rows) if got else 'FAIL',flush=True); time.sleep(5)
allr=[dict(r,region=k) for k,v in res.items() if v for r in v]
print('DONE',len(allr),'businesses;',sum(1 for x in allr if not x['website']),'no website listed')
