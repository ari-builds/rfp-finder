import json,re,sys,concurrent.futures as cf,urllib.parse as up,requests,dns.resolver
import os;D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data');src=D+'/ranked_final.json'
d=json.load(open(src))
live=[x for x in d if x['verdict'] not in ('dead domain','site down','no website','parked or spam domain')]
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
SKIP=('yelp.','facebook.','westfield.','instagram.','google.','doordash','ubereats','grubhub','tripadvisor','linktr.ee')
ER=re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
BAD=('example.','sentry','wixpress','.png','.jpg','.webp','.gif','domain.com','yourname','email.com','godaddy','squarespace','@2x')
mxc={}
def mx(dom):
    if dom in mxc: return mxc[dom]
    try: mxc[dom]=bool(dns.resolver.resolve(dom,'MX',lifetime=6))
    except Exception: mxc[dom]=False
    return mxc[dom]
def get(u):
    try:
        r=requests.get(u,headers=UA,timeout=12,allow_redirects=True); return r.text if r.status_code<400 else ''
    except Exception: return ''
def one(x):
    u=x['url']; p=up.urlparse(u); root=f'{p.scheme}://{p.netloc}'
    out={'name':x['name'],'url':u,'list':x['list'],'city':x.get('city'),'phone':x.get('phone'),'final_score':x['final_score'],'look':x.get('look'),'verdict':x['verdict'],'issues':x['issues'][:6],'emails':[],'on_platform':any(s in p.netloc for s in SKIP)}
    if out['on_platform']: return out
    pages=[u,root+'/']; html=''.join(get(q) for q in dict.fromkeys(pages))
    links=set(re.findall(r'href=["\']([^"\']+)',html))
    for l in links:
        if re.search(r'contact|about|reach|location',l,re.I):
            pages.append(up.urljoin(root+'/',l))
    for q in list(dict.fromkeys(pages))[2:6]: html+=get(q)
    em=set(e.strip('.').lower() for e in ER.findall(html.replace('%40','@').replace('&#64;','@')))
    em=[e for e in em if not any(b in e for b in BAD)]
    out['emails']=[e for e in sorted(em) if mx(e.split('@')[1])]
    return out
res=[]
with cf.ThreadPoolExecutor(16) as ex:
    for i,r in enumerate(ex.map(one,live)):
        res.append(r)
        if i%25==0: print(i,len(live),flush=True)
json.dump(res,open(D+'/leads_with_emails.json','w'),indent=1)
print('DONE',sum(1 for r in res if r['emails']),'with email of',len(res))
