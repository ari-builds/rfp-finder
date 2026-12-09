"""All-50-states + Canada permit pull. Socrata catalog + ArcGIS Hub + Vancouver/Toronto direct. Last 30 days. NVIDIA maps each source to a state/province. No Base44 credits."""
import requests,json,re,collections,time,datetime,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import retry_patch;os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data'))
S=requests.Session();S.headers['User-Agent']='Mozilla/5.0'
SINCE=(datetime.date.today()-datetime.timedelta(days=30)).isoformat()
T={'pool':r'\bpool\b','hot tub/spa':r'\b(hot tub|spa)\b','deck':r'\bdeck\b','fence':r'\bfenc','kitchen/bath':r'kitchen|bath','addition':r'\baddition\b','basement':r'basement','new home':r'new (single|one|two|1|2)[- ]?famil|new (house|dwelling|home)|\bsfd\b','townhome/rowhouse':r'townho|row ?house','multi-family':r'multi[- ]?famil|apartment|duplex|triplex|fourplex','garage':r'garage','roof':r'\broof','solar':r'solar|photovoltaic|\bpv\b','ev charger':r'\bev\b|electric vehicle','hvac':r'hvac|furnace|heat pump|air condition|mechanical','plumbing':r'plumb|water heater','electrical':r'electri','remodel/reno':r'remodel|renovat|alteration|interior','demolition':r'demoli','landscaping/retaining':r'retaining|landscap','commercial':r'commercial|retail|office|restaurant|tenant'}
OUT=[];LOG=open('permits_log.txt','a')
def log(*a): print(*a,flush=True);LOG.write(' '.join(map(str,a))+'\n');LOG.flush()
def summarize(src,name,rows,vc=None,cc=None,dc=None):
    stats=collections.defaultdict(lambda:[0,0.0,collections.Counter()]);contr=collections.Counter();arch=collections.Counter()
    for row in rows:
        txt=' '.join(str(v) for k,v in row.items() if isinstance(v,str)).lower()
        c=str(row.get(cc) or '').strip().upper()[:60] if cc else ''
        if c: contr[c]+=1
        for k,v in row.items():
            if isinstance(v,str) and re.search(r'architect|designer|engineer_name|design_prof',k,re.I) and v.strip(): arch[v.strip().upper()[:60]]+=1
        for t,p in T.items():
            if re.search(p,txt):
                s=stats[t];s[0]+=1
                try:s[1]+=float(re.sub(r'[^\d.]','',str(row.get(vc,'0')) or '0') or 0)
                except:pass
                if c:s[2][c]+=1
    OUT.append(dict(source=src,dataset=name,total=len(rows),contractor_field=cc,top_contractors=contr.most_common(15),top_architects=arch.most_common(15),triggers={t:dict(n=s[0],value=round(s[1]),top=s[2].most_common(5)) for t,s in stats.items()}))
    json.dump(OUT,open('permits.json','w'),indent=1);log('OK',src,name[:50],len(rows))
CF=r'contractor|applicant|company|builder|business_name|contr'
# 1. Socrata
seen=set()
for q in ['building permits','permits issued','construction permits','residential permits','permit']:
    off=0
    while off<1500:
        try:r=S.get('https://api.us.socrata.com/api/catalog/v1',params={'q':q,'only':'dataset','limit':100,'offset':off},timeout=60).json()
        except Exception as e: log('cat err',e);break
        res=r.get('results',[]);off+=100
        if not res:break
        for x in res:
            R=x['resource'];d=x['metadata']['domain'];cols=R.get('columns_field_name',[])
            if 'permit' not in R['name'].lower() or (d,R['id']) in seen:continue
            if (R.get('data_updated_at') or '')<'2026-10-15':continue
            dc=[c for c in cols if re.search(r'issu',c) and re.search(r'date|dt|_d$|ed$',c)] or [c for c in cols if re.search(r'(applied|application|permit|status|file)_?date|^date',c)]
            if not dc:continue
            seen.add((d,R['id']))
            try:
                rows=S.get(f'https://{d}/resource/{R["id"]}.json',params={'$where':f"{dc[0]} >= '{SINCE}'",'$limit':50000},timeout=120).json()
                if not isinstance(rows,list) or not rows: continue
            except Exception as e: log('ERR',d,str(e)[:80]);continue
            vc=next((c for c in cols if re.search(r'valu|cost|valuation',c)),None);cc=next((c for c in cols if re.search(CF,c)),None)
            summarize(d,R['name'],rows,vc,cc,dc[0])
# 2. ArcGIS Hub
for q in ['building permits','permits issued','construction permits']:
    for start in range(1,800,100):
        try:j=S.get('https://hub.arcgis.com/api/search/v1/collections/dataset/items',params={'q':q,'limit':100,'startindex':start},timeout=60).json()
        except Exception as e: log('hub err',e);break
        F=j.get('features',[])
        if not F:break
        for f in F:
            p=f.get('properties',{});u=p.get('url') or '';nm=p.get('title') or p.get('name') or ''
            if 'permit' not in nm.lower() or 'FeatureServer' not in u and 'MapServer' not in u or u in seen:continue
            seen.add(u)
            try:
                if not re.search(r'/\d+$',u):u=u.rstrip('/')+'/0'
                meta=S.get(u,params={'f':'json'},timeout=40).json();flds=meta.get('fields') or []
                dates=[x['name'] for x in flds if x.get('type')=='esriFieldTypeDate']
                dcol=next((x for x in dates if re.search(r'issu',x,re.I)),None) or next((x for x in dates if re.search(r'appl|date',x,re.I)),None)
                if not dcol:continue
                rows=[];off=0
                while off<20000:
                    jj=S.get(u+'/query',params={'where':f"{dcol} >= DATE '{SINCE}'",'outFields':'*','f':'json','resultOffset':off,'resultRecordCount':2000,'returnGeometry':'false'},timeout=90).json()
                    fe=jj.get('features') or [];rows+=[x['attributes'] for x in fe];off+=2000
                    if len(fe)<2000 or not jj.get('exceededTransferLimit',len(fe)==2000):break
                if not rows:continue
                names=[x['name'] for x in flds]
                vc=next((c for c in names if re.search(r'valu|cost',c,re.I)),None);cc=next((c for c in names if re.search(CF,c,re.I)),None)
                summarize(u.split('/rest/')[0],nm,rows,vc,cc,dcol)
            except Exception as e: log('arc err',nm[:40],str(e)[:60])
# 3. Canada direct
try:
    rows=[];off=0
    while off<10000:
        j=S.get('https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/issued-building-permits/records',params={'where':f"issuedate>='{SINCE}'",'limit':100,'offset':off},timeout=60).json()
        rs=j.get('results',[]);rows+=rs;off+=100
        if len(rs)<100:break
    summarize('opendata.vancouver.ca','Issued building permits',rows,'projectvalue','applicant')
except Exception as e: log('van err',e)
try:
    pk=S.get('https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show',params={'id':'building-permits-active-permits'},timeout=60).json()['result']
    res=[r for r in pk['resources'] if r.get('datastore_active')][0]
    rows=S.get('https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/datastore_search_sql',params={'sql':f'SELECT * FROM "{res["id"]}" WHERE "ISSUED_DATE" >= \'{SINCE}\''},timeout=120).json()['result']['records']
    summarize('open.toronto.ca','Building permits active',rows,'EST_CONST_COST','BUILDER_NAME')
except Exception as e: log('tor err',e)
# 4. NVIDIA maps each source to state/province
import requests as rq
names='\n'.join(f"{i}|{o['source']}|{o['dataset']}" for i,o in enumerate(OUT))
loc={}
for chunk in [names.split('\n')[i:i+60] for i in range(0,len(OUT),60)]:
    r=rq.post('https://integrate.api.nvidia.com/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['NVIDIA_API_KEY']},json={'model':'nvidia/nemotron-3.5-super-vl-120b-a12b','messages':[{'role':'user','content':'For each line (index|domain|dataset name) give the city/county and US state or Canadian province code. Return ONLY JSON object {"index":{"place":"...","region":"MA"}}. Use "?" if unknown.\n'+'\n'.join(chunk)}],'temperature':0,'max_tokens':6000,'chat_template_kwargs':{'enable_thinking':False}},timeout=300)
    try:
        c=re.sub(r'(?s)<think>.*?</think>','',r.json()['choices'][0]['message']['content'] or '')
        import json_repair;loc.update(json_repair.loads(re.search(r'(?s)\{.*\}',c).group(0)))
    except Exception as e: log('map err',e)
for i,o in enumerate(OUT): o.update(loc.get(str(i)) or {})
json.dump(OUT,open('permits.json','w'),indent=1)
cov=collections.defaultdict(int)
for o in OUT: cov[o.get('region','?')]+=o['total']
json.dump(dict(sorted(cov.items())),open('coverage.json','w'),indent=1)
log('DONE',len(OUT),'sources,',len(cov),'regions',sum(cov.values()),'permits')
