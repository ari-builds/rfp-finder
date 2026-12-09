"""Free web research: Scrapling searches + fetches pages, NVIDIA model reads them. No Base44 credits.
usage: python3 websearch.py "search query" "what to extract" [n_pages]"""
import sys,os,json,re,urllib.parse,requests
from scrapling.fetchers import Fetcher, StealthyFetcher
MODEL=os.environ.get('NV_MODEL','nvidia/nemotron-3.5-super-vl-120b-a12b')
def _bing_url(h):
    import base64
    m=re.search(r'[?&]u=a1([^&]+)',h)
    if not m: return h
    b=m.group(1); b+='='*(-len(b)%4)
    try: return base64.urlsafe_b64decode(b).decode()
    except Exception: return h
STOP=set('the and for with of in on at to a an by from sponsors sponsor site official website near me reviews llc inc co'.split())
GENERIC=set('filipino filipina pinoy cuisine restaurant food kitchen bay area grill cafe bakery store market services sponsors youth the and'.split())
BAD=('bing.com','yahoo.com','brave.com','google.com','duckduckgo.com','microsoft.com','msn.com','chatgpt.com','openai.com','bestbuy.com','weather.com','accuweather.com','wunderground.com','slickdeals.net','classlink.com')
def _tokens(q): return [t for t in re.findall(r'[a-z0-9]+',q.lower()) if len(t)>2 and t not in STOP]
def _clean(pairs,q,n):
    toks=_tokens(q);dist=[t for t in toks if t not in GENERIC];need=min(2,len(dist));out=[]
    for u,title in pairs:
        if not u.startswith('http'): continue
        host=urllib.parse.urlparse(u).netloc.lower()
        if any(b in host for b in BAD) or u in [x for x,_ in out]: continue
        if dist:
            path=(urllib.parse.urlparse(u).path or '').lower().replace('-','')
            uhost=host.replace('-','');tl=title.lower();hits=0
            for t in dist:
                if re.search(r'\b'+re.escape(t)+r'\b',tl) or t in uhost or t in path: hits+=1
            if hits<need: continue
        else:
            hay=(u+' '+title).lower().replace('-','').replace('_','')
            hits=sum(1 for t in toks if t in hay)
            if toks and hits==0: continue
        out.append((u,hits))
    out.sort(key=lambda x:-x[1]); return [u for u,_ in out][:n]
def bing(q,n=8):
    p=StealthyFetcher.fetch('https://www.bing.com/search?setlang=en&cc=US&q='+urllib.parse.quote(q),headless=True,network_idle=True,timeout=60000)
    return [(_bing_url(a.attrib.get('href','')),' '.join(a.get_all_text().split())) for a in p.css('li.b_algo h2 a')]
def yahoo(q,n=8):
    p=StealthyFetcher.fetch('https://search.yahoo.com/search?p='+urllib.parse.quote(q),headless=True,timeout=45000)
    return [(a.attrib.get('href',''),' '.join(a.get_all_text().split())) for a in p.css('#web h3 a, #web .compTitle a')]
def search(q,n=8):
    pairs=[]
    for eng in (bing,yahoo):
        try: pairs+=eng(q,n)
        except Exception as e: print('search err',eng.__name__,str(e)[:80],file=sys.stderr)
        if len(_clean(pairs,q,n))>=n: break
    return _clean(pairs,q,n)
def fetch(u,limit=6000):
    try:
        p=Fetcher.get(u,timeout=25,stealthy_headers=True)
        t=' '.join(p.get_all_text(ignore_tags=('script','style')).split())
    except Exception as e: t=''
    return t[:limit]
def ask(prompt,maxtok=1500):
    r=requests.post('https://integrate.api.nvidia.com/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['NVIDIA_API_KEY']},
      json={'model':MODEL,'messages':[{'role':'user','content':prompt}],'temperature':0.1,'max_tokens':maxtok,'chat_template_kwargs':{'enable_thinking':False}},timeout=180)
    r.raise_for_status();c=r.json()['choices'][0]['message']['content'] or '';return re.sub(r'(?s)<think>.*?</think>','',c).strip()
def research(q,task,n=6):
    urls=search(q,n);docs=[]
    for u in urls:
        t=fetch(u)
        if len(t)>200: docs.append(f'SOURCE {u}\n{t}')
    if not docs: return {'query':q,'urls':urls,'answer':'no pages fetched'}
    a=ask(f"{task}\nUse ONLY the sources below. Every fact must cite its SOURCE url. If nothing fits, say NONE. Do not invent.\n\n"+'\n\n'.join(docs)[:28000])
    return {'query':q,'urls':urls,'answer':a}
if __name__=='__main__':
    print(json.dumps(research(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 6),indent=1))
