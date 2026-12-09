"""Find every local business sponsoring Westford / Tyngsborough youth orgs and the Academy of Notre Dame, then grade their sites. NVIDIA + Scrapling only."""
import json,os,sys,re,time,requests,urllib.parse
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.argv=['x'];import retry_patch,websearch as W
D=H+'/data';OUT=D+'/sponsors_found.json';res=json.load(open(OUT)) if os.path.exists(OUT) else {}
ORGS=["Tyngsboro Youth Football","Tyngsborough Youth Soccer","Tyngsboro Little League","Tyngsborough Youth Basketball","Tyngsboro Youth Hockey","Tyngsborough cheerleading","Tyngsborough PTO","Tyngsborough Lions Club","Tyngsborough Old Home Day","Academy of Notre Dame Tyngsboro gala","Academy of Notre Dame Tyngsboro golf tournament","Westford Youth Soccer","Westford Little League","Westford Youth Basketball","Westford Youth Hockey","Westford Youth Lacrosse","Westford Youth Football","Westford Academy Boosters","Westford Rotary Club","Westford Lions Club","Westford Apple Blossom Festival","Westford PTO","Westford Parks and Recreation","Westford Education Foundation","Westford Chamber of Commerce members","Tyngsborough business association"]
TASK='''List every local business named as a sponsor, donor, partner or advertiser of {o} on these pages. Reply ONLY JSON list of objects: name, website (if shown), town (if shown), sponsor_level (if shown), source (the URL). Skip national chains and the organization itself. If none, reply [].'''
STOP=W.STOP|W.GENERIC
def _direct(o):
    words=[t for t in re.findall(r'[a-z0-9]+',o.lower()) if len(t)>2 and t not in STOP]
    try: hits=W.search(f'"{o}"',5)
    except Exception: return None
    site=None
    for u in hits:
        if not u.startswith('http'): continue
        h=urllib.parse.urlparse(u).netloc.lower()
        if h and any(w in h for w in words): site=u; break
    if not site: return None
    p=urllib.parse.urlparse(site);base=f'{p.scheme}://{p.netloc}'
    urls=[base,base+'/sponsors',base+'/sponsor',base+'/our-sponsors',base+'/partners'];docs=[];used=[]
    for u in urls:
        t=W.fetch(u)
        if len(t)>300: docs.append(f'SOURCE {u}\n{t}'); used.append(u)
    if not docs: return None
    a=W.ask(f"{TASK.format(o=o)}\nUse ONLY the sources below. Every fact must cite its SOURCE url. If nothing fits, say NONE. Do not invent.\n\n"+'\n\n'.join(docs)[:28000])
    return {'query':f'"{o}" sponsors','urls':used,'answer':a}
for o in ORGS:
    if o in res and res[o].get('ok'): continue
    out={'ok':False}
    for a in range(3):
        try:
            try: r=_direct(o)
            except Exception: r=None
            if not r: r=W.research(f'"{o}" sponsors',TASK.format(o=o),5)
            out={'ok':True,'raw':r}; break
        except Exception as e: out={'ok':False,'error':str(e)}; time.sleep(40*(a+1))
    res[o]=out; json.dump(res,open(OUT,'w'),indent=1); print(o,'ok' if out['ok'] else 'ERR',flush=True); time.sleep(5)
# flatten + quick site check
biz={}
for o,v in res.items():
    a=(v.get('raw') or {}).get('answer','') if v.get('ok') else ''
    m=re.search(r'\[.*\]',a,re.S)
    try: L=json.loads(m.group(0)) if m else []
    except Exception: L=[]
    for b in L:
        if not isinstance(b,dict) or not b.get('name'): continue
        k=b['name'].strip().lower(); e=biz.setdefault(k,dict(b,orgs=[]))
        e['orgs'].append(o)
UA={'User-Agent':'Mozilla/5.0'}
for b in biz.values():
    u=b.get('website')
    if not u: b['site_check']='no website shown'; continue
    if not u.startswith('http'): u='http://'+u
    try:
        r=requests.get(u,headers=UA,timeout=15); h=r.text.lower(); iss=[]
        if r.status_code>=400: iss.append(f'error {r.status_code}')
        if not r.url.startswith('https'): iss.append('no https')
        if 'name="viewport"' not in h: iss.append('not mobile-friendly')
        y=re.findall(r'(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})',h)
        if y and int(max(y))<2023: iss.append('copyright '+max(y))
        if 'tel:' not in h: iss.append('no tap-to-call')
        b['site_check']=iss or 'fine'
    except Exception as e: b['site_check']='site down'
json.dump(sorted(biz.values(),key=lambda b:-len(b['site_check']) if isinstance(b['site_check'],list) else 0),open(D+'/sponsor_businesses.json','w'),indent=1)
print('DONE',len(biz),'sponsor businesses')
